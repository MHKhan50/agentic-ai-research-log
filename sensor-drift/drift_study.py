"""Sensor drift: does a gas classifier trained early still work three years later, and what keeps it working?

UCI Gas Sensor Array Drift dataset (Vergara et al., 2012; CC BY 4.0): 13,910 measurements from 16 metal-oxide
sensors (128 features), six gases, in 10 batches over 36 months. Batches are in time order.

Three ways to keep a model in service, each tested on every later batch:
  frozen     - trained once on batch 1 and never updated;
  previous   - retrained on the batch just before the test batch (labels from the recent past only);
  expanding  - retrained on all earlier batches.
plus, for the frozen model, unsupervised re-centring of each new batch (no labels needed).
Models: nearest centroid, logistic regression, gradient boosting. Accuracy and macro-F1 per test batch, 95% bootstrap
intervals over test rows, and paired differences between schemes.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.neighbors import NearestCentroid
from sklearn.preprocessing import StandardScaler

URL = "https://archive.ics.uci.edu/static/public/224/gas+sensor+array+drift+dataset.zip"
N_FEATURES = 128


def download(dest: Path) -> str:
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, dest)
    return hashlib.sha256(dest.read_bytes()).hexdigest()


def parse_dat(text: str) -> tuple[np.ndarray, np.ndarray]:
    """Rows like '1;10.000000 1:15596.16 2:1.868 ...' (gas;concentration then sparse index:value)."""
    X, y = [], []
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        y.append(int(parts[0].split(";")[0]))
        row = np.zeros(N_FEATURES)
        for kv in parts[1:]:
            k, v = kv.split(":")
            row[int(k) - 1] = float(v)
        X.append(row)
    return np.asarray(X), np.asarray(y)


def load(zip_path: Path) -> list[tuple[np.ndarray, np.ndarray]]:
    """Batches 1-10 in time order. Handles a zip inside the zip."""
    files = {}

    def walk(zf):
        for name in zf.namelist():
            if name.lower().endswith(".zip"):
                walk(zipfile.ZipFile(io.BytesIO(zf.read(name))))
            m = re.search(r"batch(\d+)\.dat$", name)
            if m:
                files[int(m.group(1))] = zf.read(name).decode()

    with zipfile.ZipFile(zip_path) as zf:
        walk(zf)
    if sorted(files) != list(range(1, 11)):
        raise ValueError(f"expected batch1..batch10, found {sorted(files)}")
    return [parse_dat(files[k]) for k in range(1, 11)]


def models(seed: int):
    return {"centroid": lambda: NearestCentroid(),
            "logistic": lambda: LogisticRegression(C=1.0, max_iter=3000),
            "boosting": lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.1, random_state=seed)}


def prep(X):
    """Sign-preserving log, so a few large raw readings do not dominate."""
    return np.sign(X) * np.log1p(np.abs(X))


def fit_predict(make, Xtr, ytr, Xte, recentre=False):
    sc = StandardScaler().fit(prep(Xtr))
    Ztr, Zte = sc.transform(prep(Xtr)), sc.transform(prep(Xte))
    if recentre:                     # unsupervised: move the new batch's mean onto the training mean (0 after scaling)
        Zte = Zte - Zte.mean(0)
    return make().fit(Ztr, ytr).predict(Zte)


def boot(y, p, rng, n=1000):
    idx = rng.integers(0, len(y), (n, len(y)))
    acc = (p[idx] == y[idx]).mean(1)
    return float(np.quantile(acc, .025)), float(np.quantile(acc, .975))


def run(batches, seed=0) -> dict:
    rng = np.random.default_rng(seed)
    out = {"batches": [{"batch": k + 1, "n": int(len(y)), "gases": int(len(np.unique(y)))} for k, (_, y) in enumerate(batches)],
           "results": [], "paired": {}}
    preds = {}
    for name, make in models(seed).items():
        for t in range(1, 10):
            Xte, yte = batches[t]
            schemes = {"frozen": (batches[0][0], batches[0][1], False),
                       "frozen_recentred": (batches[0][0], batches[0][1], True),
                       "previous": (batches[t - 1][0], batches[t - 1][1], False),
                       "expanding": (np.vstack([b[0] for b in batches[:t]]), np.concatenate([b[1] for b in batches[:t]]), False)}
            for sch, (Xtr, ytr, rc) in schemes.items():
                p = fit_predict(make, Xtr, ytr, Xte, rc)
                lo, hi = boot(yte, p, rng)
                preds[(name, sch, t)] = p
                out["results"].append({"model": name, "scheme": sch, "test_batch": t + 1,
                                       "accuracy": float(accuracy_score(yte, p)), "acc_lo": lo, "acc_hi": hi,
                                       "macro_f1": float(f1_score(yte, p, average="macro"))})
            print(f"  {name}: batch {t + 1} done", flush=True)
    # paired differences pooled over all test rows (batches 2-10), bootstrap over rows
    yall = np.concatenate([batches[t][1] for t in range(1, 10)])
    for name in models(seed):
        get = lambda sch: np.concatenate([preds[(name, sch, t)] for t in range(1, 10)]) == yall
        for a, b in (("expanding", "frozen"), ("previous", "frozen"), ("frozen_recentred", "frozen"), ("expanding", "previous")):
            d = get(a).astype(float) - get(b)
            idx = rng.integers(0, len(d), (1000, len(d)))
            bs = d[idx].mean(1)
            out["paired"][f"{name}:{a}-{b}"] = {"diff": float(d.mean()), "lo": float(np.quantile(bs, .025)),
                                                "hi": float(np.quantile(bs, .975))}
    return out


def figure(res, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = {"frozen": "#C8312B", "frozen_recentred": "#E8B500", "previous": "#7BC86C", "expanding": "#1F5FAD"}
    lab = {"frozen": "Frozen (batch 1)", "frozen_recentred": "Frozen + re-centring (no labels)",
           "previous": "Retrained on previous batch", "expanding": "Retrained on all earlier batches"}
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), sharey=True)
    for ax, m in zip(axes, ("centroid", "logistic", "boosting")):
        for sch, c in col.items():
            r = sorted((x for x in res["results"] if x["model"] == m and x["scheme"] == sch), key=lambda x: x["test_batch"])
            ax.plot([x["test_batch"] for x in r], [x["accuracy"] for x in r], "-o", color=c, ms=4, lw=2, label=lab[sch])
        ax.set_title({"centroid": "Nearest centroid", "logistic": "Logistic regression", "boosting": "Gradient boosting"}[m], fontsize=10)
        ax.set_xlabel("Test batch (about 3-4 months apart)"); ax.set_xticks(range(2, 11)); ax.grid(alpha=.3); ax.set_ylim(0, 1)
    axes[0].set_ylabel("Accuracy (six gases)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(path, dpi=150)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/gas_drift.zip")
    ap.add_argument("--out", default="results")
    a = ap.parse_args(argv)
    sha = download(Path(a.data))
    batches = load(Path(a.data))
    res = run(batches)
    res["source"] = {"url": URL, "sha256": sha}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=1))
    figure(res, out / "drift.png")
    for k, v in res["paired"].items():
        print(k, round(v["diff"], 3), [round(v["lo"], 3), round(v["hi"], 3)])


if __name__ == "__main__":
    main()
