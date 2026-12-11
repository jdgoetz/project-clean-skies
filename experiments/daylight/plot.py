"""Generate the report figure from aggregate outputs only."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter
from model import out

ink = "#162f47"
teal = "#02766d"
orange = "#ae4f16"
muted = "#4b6476"
plt.rcParams.update(
    {
        "font.size": 11,
        "text.color": ink,
        "axes.labelcolor": muted,
        "xtick.color": muted,
        "ytick.color": muted,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
    }
)
fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5.3))
fig.subplots_adjust(left=0.07, right=0.97, bottom=0.22, top=0.74, wspace=0.26)
fig.text(
    0.025,
    0.92,
    "Which forecasts help, and how long do matches last?",
    size=19,
    weight="bold",
)
fig.text(
    0.025, 0.85, "Clean Skies   /   2024 retrospective tests", color=muted, size=12
)
for ax in (a, b):
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e1e9ef")
    ax.tick_params(length=0, pad=6)
a.set_title("Change in annual area capture", loc="left", pad=15, weight="bold")
annual = pd.read_csv(out / "formation_intervals.csv")
rows = annual.loc[
    (annual.reference == "upwind") & (annual.target == "positive_cell_area_weight")
].set_index("model")
a.axhline(0, lw=1.2, color=ink)
for i, k in enumerate(["margin", "rhi", "margin+rhi"]):
    r = rows.loc[k]
    color = teal if r.delta_pp > 0 else orange
    a.errorbar(
        i,
        r.delta_pp,
        yerr=[[r.delta_pp - r.lo], [r.hi - r.delta_pp]],
        fmt="o",
        capsize=6,
        color=color,
        ms=8,
        lw=2.4,
    )
    a.text(
        i + 0.10,
        r.delta_pp,
        f"{r.delta_pp:+.2f}",
        color=color,
        va="center",
        weight="bold",
    )
a.set_xticks(range(3), ["Temperature\nmargin", "Ice-relative\nhumidity", "Both"])
a.set_xlim(-0.45, 2.57)
a.set_ylim(-1.38, 1.9)
a.set_ylabel("Percentage points vs. upwind model")
b.set_title("Uninterrupted satellite matches", loc="left", pad=15, weight="bold")
curve = pd.read_csv(out / "survival.csv")
runs = pd.read_csv(out / "runs.csv", index_col=0).values
n = len(runs)
counts = np.random.default_rng(541).multinomial(n, np.full(n, 1 / n), 5000) @ runs
retained = np.cumsum(counts[:, ::-1], axis=1)[:, ::-1] / counts.sum(
    axis=1, keepdims=True
)
low, high = np.quantile(retained, [0.025, 0.975], axis=0)
t = np.linspace(0, 100, 300)
b.plot(
    t,
    np.exp(-((1.676 * t / 60) ** 0.630)),
    color=orange,
    lw=2.1,
    ls="--",
    label="Gierens & Vázquez-Navarro (2018)",
)
b.fill_between(curve.minutes, low, high, color=teal, alpha=0.14)
b.plot(
    curve.minutes, curve.retained, "o-", color=teal, lw=2.4, label="Clean Skies pilot"
)
b.set_ylim(-0.02, 1.04)
b.set_xticks(curve.minutes)
b.set_xlabel("Minutes after first matched scan", labelpad=8)
b.yaxis.set_major_formatter(PercentFormatter(1))
b.legend(frameon=False, fontsize=9.5)
fig.text(
    0.025,
    0.047,
    "95% bootstrap intervals by week (left) and by positive date (right). Different tracking methods limit direct lifetime comparisons.",
    size=10,
    color=muted,
)
fig.savefig(out / "comparison.png", dpi=150)
