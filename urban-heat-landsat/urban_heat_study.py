"""Urban heat from Landsat: does a random-pixel test overstate how well vegetation and built-up indices predict
land-surface temperature, and does a model from other cities work in a new one?

For each city one clear summer Landsat 8/9 Collection 2 Level-2 scene (USGS; public domain) is read from the
Microsoft Planetary Computer STAC: surface temperature (ST_B10) and red, near-infrared and short-wave infrared
reflectance over a 30 km x 30 km box. Cloud, shadow and water pixels are masked with QA_PIXEL. Per pixel: NDVI,
NDBI, an albedo proxy and the surface temperature in degrees C.

Validation schemes, per city: random pixels (25% test) versus spatial blocks (2 km squares, 25% of blocks held out).
Transfer: leave-one-city-out, with and without re-centring the predictions on the new city's mean temperature.
Models: ridge regression and gradient boosting on NDVI, NDBI and albedo. Metrics: MAE (degrees C) and R^2.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

CITIES = {  # name: (lon, lat)
    "Lahore": (74.34, 31.55), "Faisalabad": (73.08, 31.42), "Karachi": (67.03, 24.88), "Delhi": (77.21, 28.63),
    "Cairo": (31.24, 30.05), "Istanbul": (28.98, 41.04), "Madrid": (-3.70, 40.42), "Phoenix": (-112.07, 33.45),
}
HALF_KM = 15
SUMMER = "2023-06-01/2024-08-31"
QA_BAD = (1, 2, 3, 4, 7)  # dilated cloud, cirrus, cloud, cloud shadow, water


def bbox(lon, lat, half_km=HALF_KM):
    dlat = half_km / 111.0
    dlon = half_km / (111.0 * np.cos(np.radians(lat)))
    return [lon - dlon, lat - dlat, lon + dlon, lat + dlat]


def qa_ok(qa: np.ndarray) -> np.ndarray:
    bad = np.zeros(qa.shape, bool)
    for b in QA_BAD:
        bad |= ((qa.astype(np.int64) >> b) & 1).astype(bool)
    return ~bad & (qa > 1)  # bit 0 = fill


def scale_sr(dn):
    return dn.astype(float) * 0.0000275 - 0.2


def scale_st_c(dn):
    return dn.astype(float) * 0.00341802 + 149.0 - 273.15


def indices(red, nir, swir, st_c, qa):
    """Pixel table (row, col, ndvi, ndbi, albedo, lst_c) for valid land pixels."""
    with np.errstate(divide="ignore", invalid="ignore"):
        ndvi = (nir - red) / (nir + red)
        ndbi = (swir - nir) / (swir + nir)
    albedo = (red + nir + swir) / 3
    ok = qa_ok(qa) & np.isfinite(ndvi) & np.isfinite(ndbi) & (st_c > -20) & (st_c < 80)
    ok &= (red > 0) & (nir > 0) & (swir > 0) & (red < 1) & (nir < 1) & (swir < 1)
    r, c = np.nonzero(ok)
    return np.column_stack([r, c, ndvi[ok], ndbi[ok], albedo[ok], st_c[ok]])


def read_scene(lon, lat):
    """Least-cloudy summer Landsat 8/9 L2 scene covering the point; returns arrays at 30 m and scene metadata."""
    import planetary_computer
    import pystac_client
    import rasterio
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds

    cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",
                                    modifier=planetary_computer.sign_inplace)
    items = list(cat.search(collections=["landsat-c2-l2"], intersects={"type": "Point", "coordinates": [lon, lat]},
                            datetime=SUMMER, query={"eo:cloud_cover": {"lt": 5}, "platform": {"in": ["landsat-8", "landsat-9"]}},
                            max_items=200).items())
    items = [i for i in items if int(i.datetime.strftime("%m")) in (6, 7, 8)]
    if not items:
        raise RuntimeError("no clear summer scene")
    item = min(items, key=lambda i: i.properties["eo:cloud_cover"])
    box = bbox(lon, lat)
    arrays = {}
    for key in ("red", "nir08", "swir16", "lwir11", "qa_pixel"):
        with rasterio.open(item.assets[key].href) as src:
            win = from_bounds(*transform_bounds("EPSG:4326", src.crs, *box), transform=src.transform)
            arrays[key] = src.read(1, window=win, boundless=True, fill_value=0)
    h = min(a.shape[0] for a in arrays.values()); w = min(a.shape[1] for a in arrays.values())
    arrays = {k: v[:h, :w] for k, v in arrays.items()}
    meta = {"scene": item.id, "date": item.datetime.strftime("%Y-%m-%d"), "cloud_cover": item.properties["eo:cloud_cover"]}
    return arrays, meta


def table_from_arrays(a: dict) -> np.ndarray:
    return indices(scale_sr(a["red"]), scale_sr(a["nir08"]), scale_sr(a["swir16"]), scale_st_c(a["lwir11"]), a["qa_pixel"])


def sample(t, n, seed):
    rng = np.random.default_rng(seed)
    return t[rng.choice(len(t), min(n, len(t)), replace=False)]


def _models(seed):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import RidgeCV
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return {"ridge": lambda: make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-3, 3, 13))),
            "boosting": lambda: HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=seed)}


def _score(y, p):
    e = p - y
    return {"mae_c": float(np.abs(e).mean()), "r2": float(1 - (e ** 2).sum() / ((y - y.mean()) ** 2).sum())}


def within_city(t, seed=0, block_px=67, n_rep=5):
    """Random-pixel vs spatial-block hold-out (67 px = 2 km). Repeated n_rep times."""
    X, y = t[:, 2:5], t[:, 5]
    blocks = (t[:, 0] // block_px).astype(int) * 10_000 + (t[:, 1] // block_px).astype(int)
    out = {}
    for name, make in _models(seed).items():
        for scheme in ("random", "block"):
            reps = []
            for r in range(n_rep):
                rng = np.random.default_rng(seed + r)
                if scheme == "random":
                    te = rng.random(len(y)) < 0.25
                else:
                    ub = np.unique(blocks)
                    te = np.isin(blocks, rng.choice(ub, max(1, int(0.25 * len(ub))), replace=False))
                m = make().fit(X[~te], y[~te])
                reps.append(_score(y[te], m.predict(X[te])))
            out[f"{name}_{scheme}"] = {k: float(np.mean([s[k] for s in reps])) for k in ("mae_c", "r2")}
    return out


def leave_city_out(tables: dict, seed=0):
    out = {}
    for city in tables:
        tr = np.vstack([v for k, v in tables.items() if k != city]); te = tables[city]
        res = {}
        for name, make in _models(seed).items():
            p = make().fit(tr[:, 2:5], tr[:, 5]).predict(te[:, 2:5])
            res[name] = _score(te[:, 5], p)
            res[name + "_recentred"] = _score(te[:, 5], p - p.mean() + te[:, 5].mean())   # needs the city's mean only
        out[city] = res
    return out


def summarise(within, transfer):
    def mean(d, key, m):
        return float(np.mean([v[key][m] for v in d.values()]))
    s = {}
    for name in ("ridge", "boosting"):
        for m in ("mae_c", "r2"):
            s[f"{name}_random_{m}"] = mean(within, f"{name}_random", m)
            s[f"{name}_block_{m}"] = mean(within, f"{name}_block", m)
            s[f"{name}_other_cities_{m}"] = mean(transfer, name, m)
            s[f"{name}_other_cities_recentred_{m}"] = mean(transfer, f"{name}_recentred", m)
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results")
    ap.add_argument("--pixels", type=int, default=30000, help="pixels sampled per city")
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tables, scenes = {}, {}
    for city, (lon, lat) in CITIES.items():
        try:
            arr, meta = read_scene(lon, lat)
        except Exception as e:  # report and continue with the other cities
            print(f"{city}: skipped ({e})", flush=True); scenes[city] = {"error": str(e)}; continue
        t = table_from_arrays(arr)
        meta["valid_pixels"] = int(len(t))
        tables[city] = sample(t, a.pixels, 0)
        scenes[city] = meta
        print(f"{city}: {meta['scene']} {meta['date']}, {len(t):,} valid pixels, mean LST {t[:, 5].mean():.1f} C", flush=True)
    within = {c: within_city(t) for c, t in tables.items()}
    transfer = leave_city_out(tables)
    res = {"scenes": scenes, "within_city": within, "leave_city_out": transfer, "summary": summarise(within, transfer),
           "lst_mean_c": {c: float(t[:, 5].mean()) for c, t in tables.items()}}
    (out / "summary.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res["summary"], indent=1))


if __name__ == "__main__":
    main()
