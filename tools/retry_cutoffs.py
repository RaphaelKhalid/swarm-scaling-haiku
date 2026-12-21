"""Retries the cells that are missing after the live run ends (Amendment 3).

Frozen rule: every missing cell of the planned questions gets up to 3 more tries. The first
try that completes is kept, whatever its score. Extra spend is capped separately.
Prints only ids, statuses and money. Never prints the key or any benchmark text.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import browse as B  # noqa: E402

TRIES = 3
EXTRA_USD = 2.0


def user_env(name):
    if os.environ.get(name):
        return os.environ[name]
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"[Environment]::GetEnvironmentVariable('{name}','User')"], capture_output=True, text=True)
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fake", help="test only: results folder to use with the fake model, no network")
    a = ap.parse_args()
    if a.fake:
        B.MODE, B.RESULTS = "dry", Path(a.fake)
    else:
        for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_WORKSPACE_ID"):
            v = user_env(k)
            if v:
                os.environ[k] = v
    n = json.loads((B.RESULTS / "plan.json").read_text(encoding="utf-8"))["n"]
    for line in (B.RESULTS / "records.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            B.BYID[r["id"]] = r
            B.REC.append(r)
            B.SPEND["spent"] += r.get("cost", 0.0)
    led = B.RESULTS / "spend.json"
    if led.exists():
        B.SPEND["spent"] = max(B.SPEND["spent"], json.loads(led.read_text(encoding="utf-8"))["spent"])
    start = B.SPEND["spent"]
    B.CAP_USD = min(B.CAP_USD, start + EXTRA_USD)
    order = B.load_questions()[:n]
    todo = [(q, e, s) for q in order for e in B.EFFORTS for s in B.SIZES if f"{q['id']}|{e}|{s}" not in B.BYID]
    print(f"planned questions {n}, missing cells {len(todo)}, spent so far {start:.2f}, retry cap {B.CAP_USD - start:.2f} USD")
    if not todo:
        return
    stops = {}

    def call(client, run, agent, force):
        resp = (B.fake_call if a.fake else B.real_call)(client, run, agent, force)
        if resp.stop_reason in ("refusal", "max_tokens"):
            d = getattr(resp, "stop_details", None)
            stops.setdefault(f"{run.q['id']}|{run.effort}|{run.n}", []).append(
                {"agent": agent.path, "stop_reason": resp.stop_reason, "category": getattr(d, "category", None)})
        return resp

    client = None if a.fake else B.make_client()

    def one(u):
        q, e, s = u
        rid = f"{q['id']}|{e}|{s}"
        for t in range(1, TRIES + 1):
            if B.STOP.is_set():
                return
            stops.pop(rid, None)
            B.run_unit(client, call, q, e, s)
            r = B.BYID.get(rid)
            row = {"id": rid, "try": t, "status": r["status"] if r else "none", "cost": r["cost"] if r else 0.0,
                   "out_tokens": r["out_tokens"] if r else 0, "stops": stops.get(rid, []), "ts": time.time()}
            with B.LOCK:
                with open(B.RESULTS / "retries.jsonl", "a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")
                print(rid, "try", t, row["status"], row["stops"][:1], flush=True)
                if r and r["status"] != "ok":
                    B.BYID.pop(rid, None)
            if r and r["status"] == "ok":
                return

    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(one, todo))
    if not a.fake:
        led.write_text(json.dumps({"spent": B.SPEND["spent"], "ts": time.time()}), encoding="utf-8")
    left = sum(1 for q, e, s in todo if f"{q['id']}|{e}|{s}" not in B.BYID)
    print(f"recovered {len(todo) - left} of {len(todo)}, still missing {left}, retries cost {B.SPEND['spent'] - start:.3f} USD")


if __name__ == "__main__":
    main()
