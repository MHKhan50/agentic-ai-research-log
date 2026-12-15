import numpy as np
import pandas as pd

import herding_study as hs


def fake_csv(path, days=6):
    t = pd.date_range("2016-01-01", periods=24 * days, freq="h")
    h = t.hour.to_numpy()
    df = pd.DataFrame({
        "utc_timestamp": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cet_cest_timestamp": t.strftime("%Y-%m-%dT%H:%M:%S+0100"),
        hs.COLS["load"]: 50000 + 15000 * np.sin((h - 6) / 24 * 2 * np.pi),
        hs.COLS["wind"]: 8000.0, hs.COLS["solar"]: np.where((h > 8) & (h < 17), 6000.0, 0.0),
        "DE_AT_LU_price_day_ahead": 30 + 20 * np.sin((h - 6) / 24 * 2 * np.pi)})
    df.to_csv(path, index=False)


def test_load_days_shapes(tmp_path):
    fake_csv(tmp_path / "x.csv")
    net, price, days = hs.load_days(tmp_path / "x.csv")
    assert net.shape == price.shape == (6, 24) and len(days) == 6


def test_schedule_conserves_energy_and_respects_windows():
    rng = np.random.default_rng(0)
    fleet = hs.make_fleet(rng, 50)
    start, length, dur, _ = fleet
    assert ((start >= 0) & (start + length <= 24) & (dur <= length)).all()
    net = 50000 + 10000 * np.sin(np.arange(24) / 24 * 2 * np.pi)
    price = net / 1000
    for pol in hs.POLICIES:
        add = hs.schedule(pol, net, price, fleet, 1000.0)
        assert abs(add.sum() - 1000.0) < 1e-6 and (add >= 0).all()


def test_greedy_is_cheapest_and_coordinated_flattens_at_large_fleet():
    rng = np.random.default_rng(1)
    fleet = hs.make_fleet(rng, 100)
    h = np.arange(24)
    net = 50000 + 15000 * np.sin((h - 6) / 24 * 2 * np.pi)
    price = 30 + 20 * np.sin((h - 6) / 24 * 2 * np.pi)
    total = 0.2 * net.sum()
    add = {p: hs.schedule(p, net, price, fleet, total) for p in hs.POLICIES}
    cost = {p: (add[p] * price).sum() for p in add}
    peak = {p: (net + add[p]).max() for p in add}
    assert cost["greedy"] <= cost["fixed"] + 1e-6
    assert peak["coordinated"] <= peak["greedy"] + 1e-6


def test_main_end_to_end(tmp_path):
    fake_csv(tmp_path / "x.csv")
    hs.main(["--csv", str(tmp_path / "x.csv"), "--out", str(tmp_path / "r"), "--max-days", "4"])
    assert (tmp_path / "r" / "summary.json").exists() and (tmp_path / "r" / "herding.png").exists()
