import numpy as np

import urban_heat_study as U


def _arrays(n=200, seed=0):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n]
    green = (np.sin(xx / 15) + np.cos(yy / 20)) / 2          # smooth, spatially autocorrelated field
    red = 0.08 + 0.05 * (1 - green); nir = 0.25 + 0.15 * green; swir = 0.2 + 0.1 * (1 - green)
    st_c = 35 - 8 * green + rng.normal(0, 0.5, (n, n))
    dn = lambda r: ((r + 0.2) / 0.0000275).astype(np.uint16)
    st_dn = ((st_c + 273.15 - 149.0) / 0.00341802).astype(np.uint16)
    qa = np.full((n, n), 21824, np.uint16)                   # clear land
    qa[:10, :10] = 22280                                     # cloud bits set
    return {"red": dn(red), "nir08": dn(nir), "swir16": dn(swir), "lwir11": st_dn, "qa_pixel": qa}


def test_scaling_and_mask():
    t = U.table_from_arrays(_arrays())
    assert len(t) == 200 * 200 - 100
    assert abs(t[:, 5].mean() - 35) < 1 and np.isfinite(t[:, 2:5]).all()
    assert not U.qa_ok(np.array([22280]))[0] and U.qa_ok(np.array([21824]))[0]


def test_within_and_transfer():
    t1 = U.sample(U.table_from_arrays(_arrays(seed=0)), 8000, 0)
    t2 = U.sample(U.table_from_arrays(_arrays(seed=1)), 8000, 0)
    w = U.within_city(t1, n_rep=2)
    assert w["ridge_random"]["r2"] > 0.8 and set(w) == {"ridge_random", "ridge_block", "boosting_random", "boosting_block"}
    tr = U.leave_city_out({"a": t1, "b": t2})
    s = U.summarise({"a": w, "b": w}, tr)
    assert "boosting_other_cities_recentred_mae_c" in s


def test_bbox():
    b = U.bbox(74.34, 31.55)
    assert b[0] < 74.34 < b[2] and abs((b[3] - b[1]) * 111 - 30) < 0.5
