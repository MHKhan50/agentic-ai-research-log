"""Filling a failed PM2.5 sensor: how much do neighbouring stations and a learned model beat carrying the last
reading forward, as the outage gets longer?

Data: UCI Beijing Multi-Site Air Quality (12 stations, hourly, March 2013 - February 2017, CC BY 4.0).
For a station whose PM2.5 sensor has been out for k hours (its last reading is at t - k), the current value at t is
estimated by four methods:

  carry_forward   the last reading, y(t - k)
  climatology     the training-period mean for that station, month and hour of day
  neighbours      the median of the other stations' readings at t (at least six available)
  learned         gradient-boosted trees on log PM2.5, using the three values above, the neighbours' median at t - k,
                  the station's own weather sensors at t and the hour of day (one model per k, all stations pooled)
  learned_no_nbr  the same model without any neighbour information (the whole network is out)

Training uses March 2013 - February 2016 only; everything is evaluated on March 2016 - February 2017, at hours where
the true value and the last reading y(t - k) are both observed. The real gaps in each station's record are counted
too, to show which outage lengths actually occur.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

URL = "https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip"
GAPS = (1, 3, 6, 12, 24, 48)
MET = ["TEMP", "DEWP", "PRES", "WSPM"]
TRAIN_END = pd.Timestamp("2016-02-29 23:00")
MIN_NEIGHBOURS = 6
METHODS = ["carry_forward", "climatology", "neighbours", "learned", "learned_no_nbr"]


def download(dest: Path) -> str:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        urllib.request.urlretrieve(URL, dest)
    return hashlib.sha256(dest.read_bytes()).hexdigest()


def _csvs(zf: zipfile.ZipFile):
    for name in zf.namelist():
        if name.endswith(".zip"):
            yield from _csvs(zipfile.ZipFile(io.BytesIO(zf.read(name))))
        elif name.endswith(".csv") and "PRSA_Data_" in name:
            yield name, zf.read(name)


def load(path: Path) -> pd.DataFrame:
    """Long table: time, station, PM2.5 and the four weather variables."""
    frames = []
    with zipfile.ZipFile(path) as zf:
        for _, raw in _csvs(zf):
            d = pd.read_csv(io.BytesIO(raw))
            d["time"] = pd.to_datetime(d[["year", "month", "day", "hour"]])
            frames.append(d[["time", "station", "PM2.5"] + MET].rename(columns={"PM2.5": "pm25"}))
    if not frames:
        raise ValueError("no PRSA_Data_*.csv files found in the archive")
    return pd.concat(frames, ignore_index=True).sort_values(["station", "time"])


def real_gaps(wide: pd.DataFrame) -> pd.DataFrame:
    """Lengths of every run of consecutive missing hours, per station."""
    rows = []
    for s in wide.columns:
        miss = wide[s].isna().to_numpy()
        run = 0
        for m in np.append(miss, False):
            if m:
                run += 1
            elif run:
                rows.append({"station": s, "length": run}); run = 0
    return pd.DataFrame(rows, columns=["station", "length"])


def features(wide: pd.DataFrame, met: dict, k: int, clim: pd.DataFrame, n_neighbours=None, seed: int = 0) -> pd.DataFrame:
    """One row per (time, station): what is known at t when the station's own sensor has been out for k hours.
    With n_neighbours, each station sees only a fixed random subset of that many other stations (a sparser network),
    and all of them must be reporting."""
    out = []
    for i, s in enumerate(wide.columns):
        others = wide.drop(columns=s)
        need = MIN_NEIGHBOURS
        if n_neighbours:
            cols = np.random.default_rng(seed + i).choice(others.columns.to_numpy(), size=n_neighbours, replace=False)
            others = others[list(cols)]; need = min(MIN_NEIGHBOURS, n_neighbours)
        n_now = others.notna().sum(axis=1)
        nbr_now = others.median(axis=1).where(n_now >= need)
        nbr_then = others.shift(k).median(axis=1).where(others.shift(k).notna().sum(axis=1) >= need)
        f = pd.DataFrame({"time": wide.index, "station": s, "y": wide[s].to_numpy(),
                          "carry_forward": wide[s].shift(k).to_numpy(), "neighbours": nbr_now.to_numpy(),
                          "nbr_then": nbr_then.to_numpy()})
        for v in MET:
            f[v] = met[v][s].to_numpy()
        out.append(f)
    f = pd.concat(out, ignore_index=True)
    f["month"] = f.time.dt.month; f["hour"] = f.time.dt.hour
    f = f.merge(clim, on=["station", "month", "hour"], how="left")
    f["hour_sin"] = np.sin(2 * np.pi * f.hour / 24); f["hour_cos"] = np.cos(2 * np.pi * f.hour / 24)
    return f


def _xy(f: pd.DataFrame, with_neighbours: bool):
    cols = ["carry_forward", "climatology"] + MET + ["hour_sin", "hour_cos"]
    if with_neighbours:
        cols += ["neighbours", "nbr_then"]
    X = f[cols].copy()
    for c in ("carry_forward", "climatology", "neighbours", "nbr_then"):
        if c in X:
            X[c] = np.log1p(X[c])
    return X


def run(path: Path, out: Path, n_boot: int = 200, seed: int = 0, n_neighbours=None, gap_hours=GAPS) -> dict:
    from sklearn.ensemble import HistGradientBoostingRegressor
    out.mkdir(parents=True, exist_ok=True)
    d = load(path)
    wide = d.pivot(index="time", columns="station", values="pm25").asfreq("h")
    met = {v: d.pivot(index="time", columns="station", values=v).reindex(wide.index) for v in MET}
    gaps = real_gaps(wide); gaps.to_csv(out / "real_gaps.csv", index=False)
    tr = d[d.time <= TRAIN_END]
    clim = (tr.assign(month=tr.time.dt.month, hour=tr.time.dt.hour)
              .groupby(["station", "month", "hour"]).pm25.mean().rename("climatology").reset_index())
    rng = np.random.default_rng(seed); rows = []; summary = {"gaps": {}}
    for k in gap_hours:
        f = features(wide, met, k, clim, n_neighbours, seed)
        f = f[f.y.notna() & f.carry_forward.notna() & f.neighbours.notna() & f.climatology.notna()]
        train, test = f[f.time <= TRAIN_END], f[f.time > TRAIN_END + pd.Timedelta(hours=k)].copy()
        for name, nbr in (("learned", True), ("learned_no_nbr", False)):
            m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=seed)
            m.fit(_xy(train, nbr), np.log1p(train.y))
            test[name] = np.expm1(m.predict(_xy(test, nbr))).clip(min=0)
        err = {mth: (test[mth] - test.y).abs().to_numpy() for mth in METHODS}
        days = test.time.dt.floor("D").to_numpy(); ud, inv = np.unique(days, return_inverse=True)
        day_sum = {mth: np.bincount(inv, weights=e) for mth, e in err.items()}; day_n = np.bincount(inv)
        boots = {mth: [] for mth in METHODS}
        for _ in range(n_boot):
            b = rng.integers(0, len(ud), len(ud)); n = day_n[b].sum()
            for mth in METHODS:
                boots[mth].append(day_sum[mth][b].sum() / n)
        res = {"n": int(len(test))}
        for mth in METHODS:
            res[mth] = {"mae": float(err[mth].mean()), "lo": float(np.quantile(boots[mth], .025)),
                        "hi": float(np.quantile(boots[mth], .975))}
            rows.append({"gap_hours": k, "method": mth, **res[mth], "n": len(test)})
        for mth in ("neighbours", "learned"):
            diff = np.array(boots[mth]) - np.array(boots["carry_forward"])
            res[f"{mth}_minus_carry"] = {"mae": res[mth]["mae"] - res["carry_forward"]["mae"],
                                         "lo": float(np.quantile(diff, .025)), "hi": float(np.quantile(diff, .975))}
        summary["gaps"][str(k)] = res
        print(f"gap {k:>2} h  n={len(test):>6}  " + "  ".join(f"{m} {res[m]['mae']:.1f}" for m in METHODS), flush=True)
    by = pd.DataFrame(rows); by.to_csv(out / "mae_by_gap.csv", index=False)
    L = gaps.length
    summary["real_gaps"] = {"stations": int(wide.shape[1]), "hours": int(wide.shape[0]),
                            "missing_share": float(wide.isna().to_numpy().mean()), "n_gaps": int(len(L)),
                            "share_gaps_1h": float((L == 1).mean()), "share_gaps_6h_plus": float((L >= 6).mean()),
                            "share_missing_hours_in_gaps_24h_plus": float(L[L >= 24].sum() / max(L.sum(), 1)),
                            "longest_gap_hours": int(L.max()) if len(L) else 0}
    summary["mean_pm25_test"] = float(wide[wide.index > TRAIN_END].stack().mean())
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    figures(by, gaps, out)
    return summary


def figures(by: pd.DataFrame, gaps: pd.DataFrame, out: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    B, Y, R, G = "#1F4E9C", "#E3A800", "#C8102E", "#5FA65A"
    style = {"carry_forward": (R, "-", "Last reading carried forward"), "climatology": (Y, "-", "Station-month-hour average"),
             "neighbours": (G, "-", "Median of neighbouring stations"), "learned": (B, "-", "Learned model"),
             "learned_no_nbr": (B, "--", "Learned model, no neighbours")}
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for mth, (c, ls, lab) in style.items():
        s = by[by.method == mth].sort_values("gap_hours")
        ax.plot(s.gap_hours, s.mae, ls, color=c, marker="o", ms=4, label=lab)
        ax.fill_between(s.gap_hours, s.lo, s.hi, color=c, alpha=0.12, lw=0)
    ax.set_xscale("log"); ax.set_xticks(GAPS); ax.set_xticklabels([str(g) for g in GAPS])
    ax.set_xlabel("Hours since the station's last PM2.5 reading"); ax.set_ylabel("Mean absolute error (µg/m³)")
    ax.grid(color="#e5e5e5"); ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(out / "mae_by_gap.png", dpi=160); plt.close(fig)
    bins = [1, 2, 6, 24, 10**6]; labels = ["1 h", "2-5 h", "6-23 h", "24 h or more"]
    cut = pd.cut(gaps.length, bins=bins, right=False, labels=labels)
    count = cut.value_counts().reindex(labels); hours = gaps.length.groupby(cut, observed=False).sum().reindex(labels)
    fig, ax = plt.subplots(figsize=(6.0, 3.2)); x = np.arange(len(labels)); w = 0.38
    ax.bar(x - w / 2, count / count.sum(), w, color=B, label="Share of outages")
    ax.bar(x + w / 2, hours / hours.sum(), w, color=Y, label="Share of missing hours")
    ax.set_xticks(x); ax.set_xticklabels(labels); ax.set_ylabel("Share"); ax.set_xlabel("Length of a real outage")
    ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(out / "real_gaps.png", dpi=160); plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default="data/beijing_multisite.zip"); ap.add_argument("--out", default="results")
    ap.add_argument("--n-boot", type=int, default=200)
    ap.add_argument("--n-neighbours", type=int, nargs="*", default=None,
                    help="sparser networks: run once per number of neighbouring stations, e.g. 1 2 3 5")
    a = ap.parse_args(argv)
    print("SHA-256", download(Path(a.data)), flush=True)
    if a.n_neighbours:
        rows = []
        for n in a.n_neighbours:
            print(f"--- {n} neighbouring station(s) ---", flush=True)
            r = run(Path(a.data), Path(a.out) / f"neighbours_{n}", a.n_boot, n_neighbours=n, gap_hours=(1, 6, 24, 48))
            for g, v in r["gaps"].items():
                rows.append({"neighbour_stations": n, "gap_hours": int(g), "n": v["n"],
                             **{m: v[m]["mae"] for m in METHODS}})
        pd.DataFrame(rows).to_csv(Path(a.out) / "sparse_network.csv", index=False)
        print(pd.DataFrame(rows).round(1).to_string(index=False))
        return
    s = run(Path(a.data), Path(a.out), a.n_boot)
    print(json.dumps(s["real_gaps"], indent=1))


if __name__ == "__main__":
    main()
