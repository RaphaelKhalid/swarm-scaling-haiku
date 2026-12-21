"""Waits for the live run to end, then retries missing cells, recomputes lambda and builds the reading sheet.

Read-only towards the live server: it only asks for /state. It never starts or stops it.
"""
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results-browse2"
URL = "http://127.0.0.1:8767/state?since="


def state(since=10 ** 9):
    return json.load(urllib.request.urlopen(URL + str(since), timeout=60))


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def wait():
    """Returns the final state, or exits with the reason the run needs a person."""
    last, moved, down, beat = -1, time.time(), 0, 0
    while True:
        try:
            s = state()
            down = 0
        except Exception as e:  # noqa: BLE001
            down += 1
            if down >= 10:
                say("STOPPED: the runner has not answered for 10 minutes:", type(e).__name__)
                sys.exit(3)
            time.sleep(60)
            continue
        if s["total"] != last:
            last, moved = s["total"], time.time()
        if time.time() - beat > 1800:
            beat = time.time()
            say(f"{s['total']} of {s['n'] * 12}, {s['spent']:.2f} USD")
        if not s["running"]:
            return s
        if time.time() - moved > 2700:
            say("STALLED: no new answer for 45 minutes at", s["total"])
            sys.exit(4)
        time.sleep(60)


def failures():
    out, i = [], 0
    while True:
        recs = state(i)["records"]
        if not recs:
            return out
        out += [{k: r[k] for k in ("id", "status", "out_tokens", "turns", "cost", "error")} for r in recs if r["status"] != "ok"]
        i = max(r["idx"] for r in recs) + 1


def main():
    s = wait()
    say(f"run ended: {s['total']} of {s['n'] * 12}, {s['spent']:.2f} USD, stopped={s['stopped']}")
    bad = failures()
    (RES / "failures.json").write_text(json.dumps(bad, indent=1), encoding="utf-8")
    say(len(bad), "runs did not complete")
    if s["stopped"] or s["total"] < s["n"] * 12:
        say("INCOMPLETE: not going on by itself")
        sys.exit(5)
    for cmd in (["tools/retry_cutoffs.py"], ["analyze_browse.py", "results-browse2"], ["tools/reading_sheet.py", "results-browse2"]):
        say("step:", cmd[0])
        r = subprocess.run([sys.executable, *cmd], cwd=ROOT)
        if r.returncode:
            say("FAILED:", cmd[0], "exit", r.returncode)
            sys.exit(6)
    say("ALL DONE")


if __name__ == "__main__":
    main()
