"""Demand-response herding: when many flexible loads each chase the cheapest hours, do they create a new peak?

Real German hourly load, wind, solar and day-ahead prices (Open Power System Data, 2015-2019) and a synthetic fleet of
flexible loads (heat pumps, EV charging, appliances) whose total daily energy is a fraction of the day's net load.
Three scheduling policies:
  fixed        each load starts as early as its window allows (no response to prices)
  greedy       each load independently takes its cheapest feasible block (price-only response)
  coordinated  loads are placed one after another (largest first), each on the block that minimises its price plus a
               penalty for every 1% it would add to the day's peak (a shared scheduler that sees the others)
For every day: the peak of net load plus fleet, relative to the peak of net load alone, and the fleet's energy cost.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

URL = "https://data.open-power-system-data.org/time_series/2020-10-06/time_series_60min_singleindex.csv"
COLS = {"load": "DE_load_actual_entsoe_transparency", "wind": "DE_wind_generation_actual",
        "solar": "DE_solar_generation_actual"}
PRICES = ["DE_LU_price_day_ahead", "DE_AT_LU_price_day_ahead"]
FRACTIONS = (0.005, 0.02, 0.05, 0.10, 0.20)
POLICIES = ("fixed", "greedy", "coordinated")


def load_days(csv: Path, years=(2015, 2019)) -> tuple[np.ndarray, np.ndarray, list]:
    """Complete local days (24 rows) of net load (MW) and day-ahead price (EUR/MWh)."""
    use = ["cet_cest_timestamp"] + list(COLS.values()) + PRICES
    head = pd.read_csv(csv, nrows=0).columns
    d = pd.read_csv(csv, usecols=[c for c in use if c in head])
    t = pd.to_datetime(d.cet_cest_timestamp.str[:19])
    price = d[[c for c in PRICES if c in d]].bfill(axis=1).iloc[:, 0]
    df = pd.DataFrame({"t": t, "net": d[COLS["load"]] - d[COLS["wind"]].fillna(0) - d[COLS["solar"]].fillna(0),
                       "load": d[COLS["load"]], "price": price})
    df = df[df.t.dt.year.between(*years)].dropna()
    df["day"], df["hour"] = df.t.dt.date, df.t.dt.hour
    df = df.drop_duplicates(["day", "hour"])
    ok = df.groupby("day").hour.count() == 24
    df = df[df.day.isin(ok[ok].index)].sort_values(["day", "hour"])
    days = sorted(df.day.unique())
    net = df.net.to_numpy().reshape(len(days), 24)
    price = df.price.to_numpy().reshape(len(days), 24)
    return net, price, days


def make_fleet(rng: np.random.Generator, n: int = 100):
    """Window start, window length, run hours and relative energy of each flexible load."""
    kind = rng.choice(3, n, p=[0.4, 0.4, 0.2])                     # 0 heat pump, 1 EV, 2 appliance
    dur = np.where(kind == 0, rng.integers(2, 5, n), np.where(kind == 1, rng.integers(3, 7, n), rng.integers(1, 3, n)))
    start = np.where(kind == 1, rng.integers(16, 21, n), rng.integers(0, 14, n))  # EVs plug in in the evening
    length = np.where(kind == 1, 12, rng.integers(6, 11, n))       # EV window wraps into the next morning (clipped)
    length = np.maximum(np.minimum(length, 24 - start), dur)
    start = np.minimum(start, 24 - length)
    energy = rng.uniform(0.5, 1.5, n) * np.where(kind == 1, 2.0, 1.0)
    return start, length, dur, energy


def schedule(policy, net, price, fleet, total_mwh, peak_weight=2.0):
    start, length, dur, energy = fleet
    scale = total_mwh / energy.sum()
    add = np.zeros(24)
    p = (price - price.mean()) / (price.std() + 1e-9)
    order = np.argsort(-energy) if policy == "coordinated" else range(len(start))
    for i in order:
        power = energy[i] * scale / dur[i]
        cands = np.arange(start[i], start[i] + length[i] - dur[i] + 1)
        if policy == "fixed":
            s = cands[0]
        else:
            idx = cands[:, None] + np.arange(dur[i])[None, :]
            cost = p[idx].sum(1)
            if policy == "coordinated":  # penalise every 1% the block would add to the day's peak
                level = (net + add)[idx] + power
                new_peak = np.maximum(level.max(1), (net + add).max())
                cost = cost + peak_weight * 100 * (new_peak / net.max() - 1)
            s = cands[np.argmin(cost)]
        add[s:s + dur[i]] += power
    return add


def run(net_days, price_days, seeds=(0, 1, 2), n_agents=100):
    rows = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        for k in range(len(net_days)):
            fleet = make_fleet(rng, n_agents)
            net, price = net_days[k], price_days[k]
            for f in FRACTIONS:
                total = f * net.sum()
                for pol in POLICIES:
                    add = schedule(pol, net, price, fleet, total)
                    rows.append({"seed": seed, "day": k, "fraction": f, "policy": pol,
                                 "peak_rise": float((net + add).max() / net.max() - 1),
                                 "new_peak_hour": int(np.argmax(net + add) != np.argmax(net)),
                                 "unit_cost": float((add * price).sum() / add.sum())})
    return pd.DataFrame(rows)


def summarise(res: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    out = {}
    for f, g in res.groupby("fraction"):
        piv = g.pivot_table(index=["seed", "day"], columns="policy", values=["peak_rise", "unit_cost", "new_peak_hour"])
        day_mean = piv.groupby(level="day").mean()
        days = day_mean.index.to_numpy()
        boot = rng.integers(0, len(days), (n_boot, len(days)))
        entry = {}
        for pol in POLICIES:
            entry[pol] = {m: float(day_mean[(m, pol)].mean()) for m in ("peak_rise", "unit_cost", "new_peak_hour")}
        for a, b in (("greedy", "fixed"), ("coordinated", "fixed"), ("coordinated", "greedy")):
            for m in ("peak_rise", "unit_cost"):
                diff = (day_mean[(m, a)] - day_mean[(m, b)]).to_numpy()
                bm = diff[boot].mean(1)
                entry[f"{a}_minus_{b}_{m}"] = {"mean": float(diff.mean()), "lo": float(np.quantile(bm, .025)),
                                               "hi": float(np.quantile(bm, .975)), "share_positive": float((diff > 0).mean())}
        out[str(f)] = entry
    return out


def figure(summary: dict, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = {"fixed": "#d62728", "greedy": "#f2c12e", "coordinated": "#1f5fbf"}
    fr = sorted(summary, key=float); x = [100 * float(f) for f in fr]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6))
    for pol in POLICIES:
        axes[0].plot(x, [100 * summary[f][pol]["peak_rise"] for f in fr], "o-", color=col[pol], lw=1.8, label=pol)
        axes[1].plot(x, [summary[f][pol]["unit_cost"] for f in fr], "o-", color=col[pol], lw=1.8, label=pol)
    axes[0].set_ylabel("rise of the daily peak (%)"); axes[1].set_ylabel("fleet energy cost (EUR/MWh)")
    for a in axes:
        a.set_xscale("log"); a.set_xticks(x, [f"{v:g}%" for v in x]); a.set_xlabel("flexible energy, share of daily net load")
        a.grid(alpha=.3); a.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False)
    fig.tight_layout(); fig.savefig(out / "herding.png", dpi=150)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="opsd_60min.csv")
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--out", default="results")
    ap.add_argument("--max-days", type=int, default=0, help="for quick tests")
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    csv = Path(a.csv)
    if a.download and not csv.exists():
        import urllib.request
        urllib.request.urlretrieve(URL, csv)
    sha = hashlib.sha256(csv.read_bytes()).hexdigest()
    net, price, days = load_days(csv)
    if a.max_days:
        net, price, days = net[:a.max_days], price[:a.max_days], days[:a.max_days]
    print(f"{len(days)} complete days, {days[0]} to {days[-1]}", flush=True)
    res = run(net, price)
    res.to_csv(out / "day_results.csv.gz", index=False)
    s = summarise(res)
    json.dump({"source": URL, "sha256": sha, "days": len(days), "first_day": str(days[0]), "last_day": str(days[-1]),
               "fractions": list(FRACTIONS), "agents": 100, "seeds": 3, "results": s},
              open(out / "summary.json", "w"), indent=1)
    figure(s, out)
    for f in sorted(s, key=float):
        print(f, {p: round(100 * s[f][p]["peak_rise"], 2) for p in POLICIES},
              {p: round(s[f][p]["unit_cost"], 2) for p in POLICIES})


if __name__ == "__main__":
    main()
