import io
import zipfile

import numpy as np
import pandas as pd

import outage_study as S


def _archive(tmp_path, hours=24 * 365 * 4, stations=8, seed=0):
    r = np.random.default_rng(seed)
    t = pd.date_range("2013-03-01", periods=hours, freq="h")
    base = 60 + 40 * np.sin(np.arange(hours) / 200) + r.normal(0, 5, hours).cumsum() % 30
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as z:
        for i in range(stations):
            pm = np.clip(base * (0.8 + 0.05 * i) + r.normal(0, 8, hours), 1, None)
            pm[r.random(hours) < 0.03] = np.nan
            d = pd.DataFrame({"No": range(hours), "year": t.year, "month": t.month, "day": t.day, "hour": t.hour,
                              "PM2.5": pm, "TEMP": r.normal(10, 5, hours), "DEWP": r.normal(0, 5, hours),
                              "PRES": r.normal(1010, 5, hours), "WSPM": r.gamma(2, 1, hours), "station": f"S{i}"})
            z.writestr(f"PRSA_Data_20130301-20170228/PRSA_Data_S{i}_20130301-20170228.csv", d.to_csv(index=False))
    p = tmp_path / "data.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("PRSA2017_Data_20130301-20170228.zip", inner.getvalue())
    return p


def test_real_gaps_counts_runs():
    w = pd.DataFrame({"A": [1, np.nan, np.nan, 2, np.nan], "B": [1, 2, 3, 4, 5]})
    g = S.real_gaps(w)
    assert sorted(g.length.tolist()) == [1, 2]


def test_carry_forward_uses_only_the_past():
    w = pd.DataFrame({f"S{i}": np.arange(10.0) + i for i in range(8)}, index=pd.date_range("2016-01-01", periods=10, freq="h"))
    met = {v: w * 0 for v in S.MET}
    clim = pd.DataFrame({"station": [], "month": [], "hour": [], "climatology": []})
    f = S.features(w, met, 3, clim)
    s0 = f[f.station == "S0"].reset_index(drop=True)
    assert s0.carry_forward[5] == 2.0 and np.isnan(s0.carry_forward[2])


def test_end_to_end(tmp_path):
    s = S.run(_archive(tmp_path), tmp_path / "out", n_boot=20)
    g1, g48 = s["gaps"]["1"], s["gaps"]["48"]
    assert g1["carry_forward"]["mae"] < g48["carry_forward"]["mae"]
    assert g48["learned"]["mae"] < g48["carry_forward"]["mae"]
    assert (tmp_path / "out" / "mae_by_gap.png").exists()


def test_sparse_network_uses_fewer_neighbours(tmp_path):
    s = S.run(_archive(tmp_path), tmp_path / "out2", n_boot=10, n_neighbours=2, gap_hours=(1, 24))
    assert set(s["gaps"]) == {"1", "24"}
