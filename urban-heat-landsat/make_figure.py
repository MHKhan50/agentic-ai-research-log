"""Figure from results/summary.json: within-city vs other-city error."""
import json, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

out = sys.argv[1] if len(sys.argv) > 1 else "results"
s = json.load(open(f"{out}/summary.json"))
C = {"blue": "#1f5fb4", "yellow": "#e8b400", "red": "#c62828", "green": "#7cc96f"}
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw={"width_ratios": [1, 2.2]})

keys = [("random", "Random pixels", C["blue"]), ("block", "2 km blocks", C["yellow"]),
        ("other_cities", "Other cities", C["red"]), ("other_cities_recentred", "Other cities, re-centred*", C["green"])]
x = np.arange(2); w = 0.2
for i, (k, lab, col) in enumerate(keys):
    v = [s["summary"][f"{m}_{k}_mae_c"] for m in ("ridge", "boosting")]
    ax[0].bar(x + (i - 1.5) * w, v, w - 0.02, color=col, label=lab)
ax[0].set_xticks(x, ["Ridge", "Gradient boosting"]); ax[0].set_ylabel("Mean absolute error (°C)")
ax[0].set_title("Average over 8 cities"); ax[0].legend(frameon=False, fontsize=8, loc="upper left"); ax[0].set_ylim(0, 7.2)

cities = list(s["within_city"])
x = np.arange(len(cities)); w = 0.27
bars = [([s["within_city"][c]["ridge_block"]["mae_c"] for c in cities], "Same city, 2 km blocks", C["yellow"]),
        ([s["leave_city_out"][c]["ridge"]["mae_c"] for c in cities], "Trained on other cities", C["red"]),
        ([s["leave_city_out"][c]["ridge_recentred"]["mae_c"] for c in cities], "Other cities, re-centred*", C["green"])]
for i, (v, lab, col) in enumerate(bars):
    ax[1].bar(x + (i - 1) * w, v, w - 0.02, color=col, label=lab)
ax[1].set_xticks(x, cities); ax[1].set_title("Ridge regression, by city")
ax[1].legend(frameon=False, fontsize=8)
for a in ax:
    a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", alpha=0.3); a.set_axisbelow(True)
fig.text(0.01, 0.005, "*Re-centring uses the new city's mean surface temperature, so it needs one known value per city.", fontsize=8)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(f"{out}/urban_heat.png", dpi=150)
