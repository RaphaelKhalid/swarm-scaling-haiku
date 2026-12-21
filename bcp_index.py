"""Build the local search index for BrowseComp-Plus: data/bcp/index.db (SQLite FTS5, BM25).

Run after bcp_fetch.py has the corpus. Safe to re-run: it rebuilds from scratch into a
new file and only then swaps it in. Nothing existing is deleted.
"""
import re
import sqlite3
import sys
import time
from pathlib import Path

import pyarrow.parquet as pq

BCP = Path(__file__).parent / "data" / "bcp"
DB = BCP / "index.db"
TITLE = re.compile(r"^---\s*\ntitle:\s*(.+?)\s*\n", re.S)


def build():
    files = sorted((BCP / "corpus").glob("*.parquet"), key=lambda p: int(p.stem))
    if not files or list((BCP / "corpus").glob("*.part")):
        sys.exit("corpus is not fully downloaded yet")
    tmp = BCP / f"index-build-{int(time.time())}.db"
    con = sqlite3.connect(tmp)
    con.executescript("""
        PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA cache_size=-400000;
        CREATE TABLE doc(docid TEXT PRIMARY KEY, url TEXT, title TEXT, text TEXT);
        CREATE VIRTUAL TABLE fts USING fts5(text, content='doc', content_rowid='rowid',
                                            tokenize='porter unicode61');
    """)
    n, t0 = 0, time.time()
    for f in files:
        for batch in pq.ParquetFile(f).iter_batches(batch_size=400, columns=["docid", "text", "url"]):
            rows = []
            for d in batch.to_pylist():
                text = d["text"] or ""
                m = TITLE.match(text)
                rows.append((str(d["docid"]), d["url"] or "", (m.group(1)[:200] if m else ""), text))
            con.executemany("INSERT OR IGNORE INTO doc VALUES (?,?,?,?)", rows)
            n += len(rows)
        con.commit()
        print(f"  loaded {f.name}: {n} documents, {time.time() - t0:.0f} s", flush=True)
    print("  building the full-text index (several minutes)...", flush=True)
    con.execute("INSERT INTO fts(fts) VALUES('rebuild')")
    con.execute("INSERT INTO fts(fts) VALUES('optimize')")
    con.commit()
    con.close()
    if DB.exists():
        DB.rename(BCP / f"index-old-{int(time.time())}.db")
    tmp.rename(DB)
    print(f"index ready: {n} documents, {DB.stat().st_size / 1e9:.1f} GB, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    build()
