"""Draws figures/swarm-browsecomp.png from results-browse2/analysis.json. Score against tokens, measured and by Ord's method."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
A = json.loads((ROOT / "results-browse2" / "analysis.json").read_text(encoding="utf-8"))
EFF, SIZ = ["none", "low", "medium", "high"], [1, 4, 16]
INK, MUTE, GRID, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
RAMP = {1: "#84b9f3", 4: "#257de0", 16: "#0f4a96"}
nq = A["main"]["questions"]
y = np.array([[A["cells"][f"{e}|{n}"]["score"] for n in SIZ] for e in EFF]) * 100
t = np.array([[A["cells"][f"{e}|{n}"]["mean_tokens"] for n in SIZ] for e in EFF])
err = 1.645 * np.sqrt(y * (100 - y) / nq)
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": INK, "axes.labelcolor": MUTE,
                     "xtick.color": MUTE, "ytick.color": MUTE, "axes.edgecolor": "#bbbbbb"})
fig = plt.figure(figsize=(12, 10.6), dpi=150)
gs = fig.add_gridspec(2, 4, height_ratios=[1.45, 1], left=.065, right=.975, top=.855, bottom=.115, hspace=.38, wspace=.12)


def style(ax):
    ax.set_xscale("log")
    ax.grid(axis="y", color=GRID, lw=.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    ax.minorticks_off()
    ax.set_xticks([1e3, 1e4, 1e5], ["1k", "10k", "100k"])
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")


ax = fig.add_subplot(gs[0, :])
style(ax)
for k, n in enumerate(SIZ):
    ax.errorbar(t[:, k], y[:, k], yerr=err[:, k], fmt="none", ecolor=RAMP[n], elinewidth=1, alpha=.45)
    ax.plot(t[:, k], y[:, k], color=RAMP[n], lw=2, marker="o", ms=9, mec="white", mew=1.5, label=f"{n} agent" + "s" * (n > 1))
for j, e in enumerate(EFF):                      # name the levels once, on the 16-agent line
    ax.annotate(e, (t[j, 2], y[j, 2]), xytext=(9, -14), textcoords="offset points", color=MUTE, fontsize=10)
ax.set_xlim(1200, 260000)
ax.set_ylim(30, 85)
ax.set_ylabel("Questions correct")
ax.set_xlabel("Mean output tokens per question, all agents together (log scale)")
ax.set_title("Score against tokens. Each line is one swarm size, each dot one thinking level", loc="left", fontsize=12.5, color=INK, pad=10)
ax.legend(frameon=False, loc="upper left", ncols=3)
for j, e in enumerate(EFF):
    a = fig.add_subplot(gs[1, j])
    style(a)
    oy, ox = [y[j, 0]], [t[j, 0]]
    for k in (1, 2):
        g, c = np.polyfit(np.log10(t[:, k]), y[:, k], 1)
        ox.append(t[j, 0] * SIZ[k])
        oy.append(g * np.log10(ox[-1]) + c)
    a.plot(ox, oy, color=ORANGE, lw=2, ls=(0, (4, 2)), marker="D", ms=7, mec="white", mew=1.2, label="Ord's method on the same data")
    a.errorbar(t[j], y[j], yerr=err[j], fmt="none", ecolor=BLUE, elinewidth=1, alpha=.45)
    a.plot(t[j], y[j], color=BLUE, lw=2, marker="o", ms=8, mec="white", mew=1.4, label="Measured: 1, 4, 16 agents")
    a.set_xlim(1200, 320000)
    a.set_ylim(30, 85)
    a.set_title(f"Thinking: {e}", loc="left", fontsize=11, color=INK)
    if j:
        a.set_yticklabels([])
    else:
        a.set_ylabel("Questions correct")
        h, lab = a.get_legend_handles_labels()
fig.text(.065, .425, "Swarm lines. Same thinking level, more agents", fontsize=12.5, color=INK)
fig.legend(h[::-1], lab[::-1], frameon=False, loc="lower right", bbox_to_anchor=(.98, .415), ncols=2)
p, c = A["main"]["point"], A["main"]["ci90"]
fig.text(.065, .955, "Real swarms gained less than Ord's method predicts", fontsize=19, weight="semibold")
fig.text(.065, .915, f"λ measured {p['lam']:.2f} [{c['lam'][0]:.2f}, {c['lam'][1]:.2f}].  λ by Ord's method {p['lam_ord']:.2f} "
         f"[{c['lam_ord'][0]:.2f}, {c['lam_ord'][1]:.2f}].  Brackets are 90% intervals.", fontsize=12, color=MUTE)
fig.text(.065, .03, f"Claude Haiku 5.5 on BrowseComp-Plus, {nq} questions, 12 runs each. Every team was forced to use all its subagents. Bars on dots: 90% intervals.\n"
         "Ord's points for medium at 16 agents, and for high at 4 and 16, sit outside the measured token range of their curves.", fontsize=9.5, color=MUTE)
(ROOT / "figures").mkdir(exist_ok=True)
fig.savefig(ROOT / "figures" / "swarm-browsecomp.png", facecolor="white")
