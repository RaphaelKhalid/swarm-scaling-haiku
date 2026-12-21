"""Fetch BrowseComp-Plus (public, Hugging Face, Tevatron).
  queries: only the query_id, query and answer columns, read by HTTP range (a few MB, not 2.8 GB)
  corpus:  the 100,195 documents, about 1.8 GB, resumable
Sources: https://huggingface.co/datasets/Tevatron/browsecomp-plus
         https://huggingface.co/datasets/Tevatron/browsecomp-plus-corpus
"""
import io, json, sys, time
from pathlib import Path
import httpx
import pyarrow.parquet as pq

OUT = Path(__file__).parent / "data" / "bcp"
API = "https://huggingface.co/api/datasets/{}/parquet/default"
C = httpx.Client(timeout=120, follow_redirects=True, headers={"User-Agent": "swarm-runner"})


class HttpFile(io.RawIOBase):
    """Just enough of a file for pyarrow to read a remote parquet by byte range."""
    def __init__(self, url):
        r = C.get(url, headers={"Range": "bytes=0-0"})
        self.url = str(r.url)
        self.size = int(r.headers["Content-Range"].split("/")[1])
        self.pos = 0
        self.fetched = 0
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos
    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        if n == 0 or self.pos >= self.size:
            return b""
        end = min(self.size, self.pos + n) - 1
        b = C.get(self.url, headers={"Range": f"bytes={self.pos}-{end}"}).content
        self.pos += len(b); self.fetched += len(b)
        return b
    def readinto(self, buf):
        b = self.read(len(buf)); buf[:len(b)] = b; return len(b)


def queries():
    dst = OUT / "queries.json"
    if dst.exists():
        print("queries already present:", len(json.loads(dst.read_text(encoding="utf-8")))); return
    rows, got = [], 0
    for url in C.get(API.format("Tevatron/browsecomp-plus")).json()["test"]:
        f = HttpFile(url)
        t = pq.ParquetFile(f).read(columns=["query_id", "query", "answer"]).to_pylist()
        rows += t; got += f.fetched
        print(f"  {url.rsplit('/', 1)[1]}: {len(t)} rows, {f.fetched / 1e6:.1f} MB read of {f.size / 1e6:.0f} MB", flush=True)
    dst.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("queries:", len(rows), f"({got / 1e6:.1f} MB transferred)")


def corpus():
    urls = C.get(API.format("Tevatron/browsecomp-plus-corpus")).json()["train"]
    for i, url in enumerate(urls):
        dst = OUT / "corpus" / f"{i}.parquet"
        part = dst.with_suffix(".part")
        if dst.exists():
            print(f"  corpus {i}: present"); continue
        have = part.stat().st_size if part.exists() else 0
        with C.stream("GET", url, headers={"Range": f"bytes={have}-"}) as r:
            total = have + int(r.headers.get("Content-Length", 0))
            with open(part, "ab") as f:
                t0 = time.time()
                for chunk in r.iter_bytes(1 << 20):
                    f.write(chunk); have += len(chunk)
                    if time.time() - t0 > 15:
                        print(f"  corpus {i}: {have / 1e6:.0f} of {total / 1e6:.0f} MB", flush=True); t0 = time.time()
        part.rename(dst)
        print(f"  corpus {i}: done, {have / 1e6:.0f} MB", flush=True)
    print("corpus complete")


if __name__ == "__main__":
    if "queries" in sys.argv or len(sys.argv) == 1: queries()
    if "corpus" in sys.argv or len(sys.argv) == 1: corpus()
