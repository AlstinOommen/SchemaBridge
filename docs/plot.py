"""Rebuild the README figure from the saved measurements with Matplotlib 3.8."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = Path(__file__).resolve().parent


def load(filename):
    return json.loads((here.parent / filename).read_text(encoding="utf-8-sig"))


ink = "#192d38"
muted = "#526775"
plt.rcParams.update(
    {
        "font.size": 12,
        "text.color": ink,
        "axes.labelcolor": muted,
        "xtick.color": muted,
        "ytick.color": muted,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "axes.axisbelow": True,
        "grid.color": "#dae2e5",
    }
)
fig, ax = plt.subplots(figsize=(10, 4.65))
data = load("results.json")
names = ["Names only", "Learned", "Learned + cutoff", "Copied ID", "Copied ID + cutoff"]
for i, r in enumerate(data.values()):
    n = len(r["raw"])
    hits = round(r["exact"] * n)
    for j in range(n):
        ax.scatter(
            j,
            i,
            marker="s",
            s=91,
            linewidths=0,
            color="#245ead" if j < hits else "#dce4eb",
        )
    ax.text(n + 0.1, i, f"{hits}/{n}", va="center")
ax.set_yticks(range(len(names)), names)
ax.set_xticks([])
ax.set(xlim=(-1, 44), ylim=(4.55, -0.55))

fig.text(
    0.025,
    0.913,
    "How often was the entire mapping correct?",
    fontsize=19,
    weight="bold",
)
fig.text(
    0.025,
    0.84,
    "Each square represents one synthetic table pair. Blue indicates an exact match. Cutoff = 0.60.",
    color=muted,
    fontsize=11,
)
fig.tight_layout(rect=(0.01, 0.01, 0.99, 0.81))
fig.savefig(here / "results.png", dpi=160, facecolor="white")
