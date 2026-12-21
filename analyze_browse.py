"""Recomputes the swarm-scaling numbers from raw records. Shares no code with the runner or the page.

python analyze_browse.py results-browse2
Writes analysis.json in the results folder and prints it. No network, no benchmark text.
"""
import json
import sys
from pathlib import Path

import numpy as np

EFF, SIZ = ["none", "low", "medium", "high"], [1, 4, 16]
BOOT, SEED = 2000, 7


def load(folder):
    rows = {}
    for line in (folder / "records.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if r["status"] == "ok":
                assert r["id"] not in rows, "duplicate record " + r["id"]
                rows[r["id"]] = r
    return rows


def cube(rows, qids, missing=None):
    """score and tokens as arrays [question, effort, size]."""
    Y, T = np.full((len(qids), 4, 3), np.nan), np.full((len(qids), 4, 3), np.nan)
    for i, q in enumerate(qids):
        for j, e in enumerate(EFF):
            for k, n in enumerate(SIZ):
                r = rows.get(f"{q}|{e}|{n}")
                if r:
                    Y[i, j, k], T[i, j, k] = r["correct"], r["out_tokens"]
                elif missing and f"{q}|{e}|{n}" in missing:
                    Y[i, j, k], T[i, j, k] = 0, missing[f"{q}|{e}|{n}"]
    return Y, T


def common_slope(x, y):
    """One slope, separate intercept per row. x and y are [group, point]."""
    dx, dy = x - x.mean(1, keepdims=True), y - y.mean(1, keepdims=True)
    return float((dx * dy).sum() / (dx * dx).sum())


def numbers(Y, T):
    y, t = Y.mean(0), T.mean(0)                # [effort, size]
    x = np.log10(t)
    b = common_slope(x.T, y.T)                 # within a swarm size, across thinking levels
    s = common_slope(x, y)                     # within a thinking level, across swarm sizes
    ox, oy = x.copy(), y.copy()
    for k in (1, 2):                           # 4 and 16 agents
        g, c = np.polyfit(x[:, k], y[:, k], 1)
        ox[:, k] = x[:, 0] + np.log10(SIZ[k])  # N times the lone agent's tokens
        oy[:, k] = g * ox[:, k] + c
    so = common_slope(ox, oy)
    extrap = [[bool(ox[j, k] < x[:, k].min() or ox[j, k] > x[:, k].max()) for k in (1, 2)] for j in range(4)]
    out = {"b": b, "s": s, "s_ord": so, "lam": s / b, "lam_ord": so / b, "gap": (s - so) / b}
    for j, e in enumerate(EFF):
        out["lam_" + e] = common_slope(x[j:j + 1], y[j:j + 1]) / b
    out["lam_1to4"] = common_slope(x[:, :2], y[:, :2]) / b
    out["lam_4to16"] = common_slope(x[:, 1:], y[:, 1:]) / b
    return out, extrap


def report(Y, T):
    point, extrap = numbers(Y, T)
    rng, n = np.random.default_rng(SEED), len(Y)
    draws = []
    for _ in range(BOOT):
        i = rng.integers(0, n, n)
        draws.append(numbers(Y[i], T[i])[0])
    ci = {k: [float(v) for v in np.percentile([d[k] for d in draws], [5, 95])] for k in point}
    return {"questions": n, "point": point, "ci90": ci, "ord_points_extrapolated": extrap,
            "resamples_with_b_at_or_below_0": int(sum(d["b"] <= 0 for d in draws)),
            "duration_slope_ci_above_zero": ci["b"][0] > 0}


def analyse(folder):
    rows = load(folder)
    qids = list(dict.fromkeys(r["qid"] for r in rows.values()))
    need = [f"{e}|{n}" for e in EFF for n in SIZ]
    full = [q for q in qids if all(f"{q}|{c}" in rows for c in need)]
    Y, T = cube(rows, full)
    out = {"records": len(rows), "questions_touched": len(qids), "main": report(Y, T)}
    out["cells"] = {f"{e}|{n}": {"right": int(Y[:, j, k].sum()), "of": len(full), "score": float(Y[:, j, k].mean()),
                                 "mean_tokens": float(T[:, j, k].mean()),
                                 "tokens_per_agent_vs_lone": float(T[:, j, k].mean() / n / T[:, j, 0].mean())}
                    for j, e in enumerate(EFF) for k, n in enumerate(SIZ)}
    team = [r for r in rows.values() if r["n"] > 1]
    out["team_runs"] = {"n": len(team), "full_team": sum(r["full_team"] for r in team)}
    out["model_graded"] = sum(r["graded_by"] == "model" for r in rows.values())
    out["record_cost_usd"] = sum(r["cost"] for r in rows.values())
    # Sensitivity checks, exploratory.
    f = folder / "failures.json"
    if f.exists():
        first = {r["id"]: r["out_tokens"] for r in json.loads(f.read_text(encoding="utf-8"))}
        kept = {k: v for k, v in rows.items() if k not in first}        # undo the retries
        allq = [q for q in qids if all(f"{q}|{c}" in kept or f"{q}|{c}" in first for c in need)]
        out["if_cut_off_runs_count_as_wrong"] = report(*cube(kept, allq, first))
        noretry = [q for q in qids if all(f"{q}|{c}" in kept for c in need)]
        out["without_retried_questions"] = report(*cube(kept, noretry))
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    res = analyse(folder)
    (folder / "analysis.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
