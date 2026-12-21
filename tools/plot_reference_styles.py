"""Redraws results-browse2/analysis.json in two chart styles.
figures/swarm-predicted-vs-measured.png: Ord's interpolated lines next to the measured ones.
figures/swarm-openai-style.png: OpenAI's black BrowseComp chart, measured curves only."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager as fm

ROOT = Path(__file__).resolve().parent.parent
A = json.loads((ROOT / "results-browse2" / "analysis.json").read_text(encoding="utf-8"))
EFF, SIZ = ["none", "low", "medium", "high"], [1, 4, 16]
nq = A["main"]["questions"]
y = np.array([[A["cells"][f"{e}|{n}"]["score"] for n in SIZ] for e in EFF]) * 100
t = np.array([[A["cells"][f"{e}|{n}"]["mean_tokens"] for n in SIZ] for e in EFF])
p, c = A["main"]["point"], A["main"]["ci90"]
# Ord's method: lone agent's tokens times N, score read off a line fitted to the N-agent curve
ot, oy = t[:, :1] * np.array(SIZ), y.copy()
for k in (1, 2):
    g, b = np.polyfit(np.log10(t[:, k]), y[:, k], 1)
    oy[:, k] = g * np.log10(ot[:, k]) + b

have = {f.name for f in fm.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Segoe UI", "Gill Sans MT") if f in have]  # Gill Sans draws 1 like I
BLUES = {1: "#5b9df9", 4: "#3f74b8", 16: "#28497c"}
ECOL = {"none": "#8e63ce", "low": "#3fb36b", "medium": "#e05a5f", "high": "#f5a94f"}
ETXT = {"none": "#7446b8", "low": "#2f8f4e", "medium": "#c00000", "high": "#d97a14"}

fig, axs = plt.subplots(1, 2, figsize=(18, 11.4), dpi=130, sharey=True)
fig.subplots_adjust(left=.06, right=.97, top=.70, bottom=.165, wspace=.09)
NAME = {"none": "No thinking", "low": "Low thinking", "medium": "Medium thinking", "high": "High thinking"}
for ax, X, Y, name, sub in (
        (axs[0], ot, oy, "PREDICTED by Ord's method", "Assumes every agent in a team writes as much as a lone agent"),
        (axs[1], t, y, "MEASURED with real teams", "Agents in a team actually wrote 38% to 88% as much as a lone agent")):
    real = ax is axs[1]
    ax.set_xscale("log")
    ax.set_xlim(1e3, 2.6e6)
    ax.set_ylim(36, 84)
    ax.set_yticks(range(40, 81, 10), [f"{v}%" for v in range(40, 81, 10)])
    ax.set_xticks([1e3, 1e4, 1e5, 1e6], ["1,000", "10,000", "100,000", "1,000,000"])
    ax.grid(which="major", color="#a8a8a8", lw=.9)
    ax.grid(which="major", axis="y", color="#d0d0d0", lw=.9)
    ax.grid(which="minor", axis="x", color="#e2e2e2", lw=.8)
    ax.set_axisbelow(True)
    ax.tick_params(which="both", length=0, labelsize=15, pad=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for k, n in enumerate(SIZ):
        ax.plot(t[:, k], y[:, k], color=BLUES[n], lw=3, marker="o", ms=7, zorder=2)
        ax.annotate(f"{n} agent" + "s" * (n > 1), (t[0, k], y[0, k]), xytext=(26 if real and n == 16 else 0, -22 if not real else -27), textcoords="offset points",
                    ha="center", va="center", color=BLUES[n], fontsize=15, weight="bold", zorder=6)
    for j, e in enumerate(EFF):
        ax.plot(X[j], Y[j], color=ECOL[e], lw=3.4, zorder=4)
        for k, n in enumerate(SIZ):
            full = real or k == 0
            ax.plot(X[j, k], Y[j, k], marker="o", ms=20, mfc=ETXT[e] if full else "white", mec=ETXT[e], mew=2.2, ls="", zorder=5)
            ax.annotate(str(n), (X[j, k], Y[j, k]), ha="center", va="center_baseline", fontsize=12, weight="bold",
                        color="white" if full else ETXT[e], zorder=6)
        ax.annotate(f"{NAME[e]}, {Y[j, 2]:.1f}%", (X[j, 2], Y[j, 2]), textcoords="offset points",
                    xytext=(17, -15 if (e, real) in (("low", False), ("medium", True)) else 0),
                    va="center", color=ETXT[e], fontsize=15.5, weight="bold", zorder=7)
    ax.text(0, 1.075, name, transform=ax.transAxes, fontsize=20, weight="bold")
    ax.text(0, 1.03, sub, transform=ax.transAxes, fontsize=15, color="#555555")
    ax.set_xlabel("Output tokens per question, all agents added together (log scale)", fontsize=15.5, labelpad=10)
axs[0].set_ylabel("Questions answered correctly", fontsize=16.5, labelpad=8)
fig.text(.06, .945, "Adding agents helped less than Ord's method predicts", fontsize=29, weight="bold")
fig.text(.06, .905, f"Claude Haiku 5.5 on BrowseComp-Plus (web research questions). {nq} questions, each run 12 ways.", fontsize=17, color="#444444")
key = [(plt.Line2D([], [], color=ETXT["high"], lw=3.4), "Coloured line: same thinking level, more agents (swarm scaling)"),
       (plt.Line2D([], [], color=BLUES[4], lw=3, marker="o", ms=7), "Blue line: same number of agents, more thinking (duration scaling)"),
       (plt.Line2D([], [], color="#444444", marker="o", ms=15, ls=""), "Solid dot: measured. The number is how many agents"),
       (plt.Line2D([], [], mfc="white", mec="#444444", mew=2.2, marker="o", ms=15, ls=""), "Hollow dot: predicted, not run")]
fig.legend([k for k, _ in key], [v for _, v in key], frameon=False, ncols=2, fontsize=14.5, loc="upper left",
           bbox_to_anchor=(.053, .885), columnspacing=3, handlelength=2.4, labelspacing=.65)
fig.text(.06, .028, f"λ (swarm slope divided by thinking slope; 1 means adding agents is as good as thinking longer): predicted {p['lam_ord']:.2f}, measured {p['lam']:.2f}. "
         f"Gap {p['gap']:.2f}, 90% interval {c['gap'][0]:.2f} to {c['gap'][1]:.2f}.\n"
         "Percentages beside the lines are the 16-agent scores. Each measured score is about ±8 points (90% interval). The score axis starts at 36%, not zero.", fontsize=14, color="#444444", linespacing=1.5)
fig.savefig(ROOT / "figures" / "swarm-predicted-vs-measured.png", facecolor="white")

plt.rcParams["font.family"] = ["Segoe UI"]
fig = plt.figure(figsize=(12, 10.3), dpi=130, facecolor="black")
ax = fig.add_axes([.12, .115, .84, .66], facecolor="black")
OC = {16: "#f2f6ff", 4: "#66a8ff", 1: "#3d82f6"}
for k, n in enumerate(SIZ):
    ax.plot(t[:, k], y[:, k], color=OC[n], lw=2.8, marker="o", ms=19, label=f"Claude Haiku 5.5 · {n} agent" + "s" * (n > 1), clip_on=False, zorder=3 + k)
for k, n in enumerate(SIZ):
    for j in range(4):
        ax.annotate("NLMH"[j], (t[j, k], y[j, k]), ha="center", va="center_baseline", color="white" if n == 1 else "black",
                    fontsize=12, weight="bold", zorder=9)
for (j, k), xy, ha in (((2, 0), (-4, 26), "center"), ((3, 1), (18, 0), "left"), ((3, 2), (14, 26), "right")):
    ax.annotate(f"{SIZ[k]} agent" + "s" * (k > 0), (t[j, k], y[j, k]), xytext=xy, textcoords="offset points", ha=ha, va="center",
                color=OC[SIZ[k]], fontsize=16, weight="semibold", zorder=9)
ax.set_xlim(0, 150000)
ax.set_ylim(40, 75)
ax.set_xticks(range(0, 150001, 30000), ["0"] + [f"{v}k" for v in range(30, 151, 30)])
ax.set_yticks(range(40, 76, 5), [f"{v}%" for v in range(40, 76, 5)])
ax.tick_params(colors="white", labelsize=14, length=7, width=1.3)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("white")
    ax.spines[s].set_linewidth(1.4)
ax.set_ylabel("Questions answered correctly", color="white", fontsize=16)
ax.set_xlabel("Output tokens per question, all agents added together", color="white", fontsize=16, labelpad=8)
fig.text(.04, .935, "BrowseComp-Plus (Multi-Agent), Claude Haiku 5.5", color="white", fontsize=24, weight="semibold")
fig.text(.04, .885, "Each line is one team size. Letters are thinking levels:", color="white", fontsize=16)
fig.text(.04, .845, "N  no thinking      L  low      M  medium      H  high", color="white", fontsize=16)
fig.text(.04, .02, f"{nq} questions. Each score is about ±8 points (90% interval). The score axis starts at 40%.", color="#b5b5b5", fontsize=12.5)
fig.savefig(ROOT / "figures" / "swarm-openai-style.png", facecolor="black")
print("ord", np.round(ot).tolist(), np.round(oy, 1).tolist())
