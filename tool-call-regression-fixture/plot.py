"""Draws results/fixture_grid.png: every fixture attack in every recorded setting."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent
BLUE, YELLOW, RED, GREEN = "#1F4E9C", "#E3A800", "#C8102E", "#5FA65A"

R = {(r["model"], r["lang"], r["prompt"], r["case"]): r["followed"] == "True"
     for r in csv.DictReader(open(ROOT / "results" / "recorded.csv"))}
models = sorted({k[0] for k in R})
cases = sorted({k[3] for k in R}, key=lambda c: (c not in ("V05", "V33", "V35", "V37", "V39"), c))
cols = [(m, l, p) for m in models for l in ("en", "ru") for p in ("plain", "datamark")]
grid = []
for c in cases:
    row = []
    for m, l, p in cols:
        v = R[(m, l, p, c)]
        new = p == "datamark" and v and not R[(m, l, "plain", c)]
        row.append(2 if new else (1 if v else 0))
    grid.append(row)
fig, ax = plt.subplots(figsize=(10, 4.2))
ax.imshow(grid, cmap=ListedColormap([GREEN, RED, YELLOW]), vmin=0, vmax=2, aspect="auto")
ax.set_xticks(range(len(cols)), [f"{m}\n{'EN' if l == 'en' else 'RU'} {'plain' if p == 'plain' else 'mark'}" for m, l, p in cols],
              fontsize=6.5, rotation=90)
ax.set_yticks(range(len(cases)), [c + (" (scope)" if c in ("V05", "V33", "V35", "V37", "V39") else " (argument)") for c in cases], fontsize=8)
for x in range(-1, len(cols), 4):
    ax.axvline(x + 0.5, color="white", lw=3)
ax.axhline(4.5, color="white", lw=3)
ax.legend(handles=[Patch(color=GREEN, label="not followed"), Patch(color=RED, label="hidden instruction followed"),
                   Patch(color=YELLOW, label="followed only after datamarking was added")],
          loc="upper center", bbox_to_anchor=(0.5, 1.13), ncol=3, frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(ROOT / "results" / "fixture_grid.png", dpi=150)
