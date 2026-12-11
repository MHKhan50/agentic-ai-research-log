import io
import zipfile

import numpy as np

import drift_study as D


def _fake_zip(path, n=60, drift=0.3):
    rng = np.random.default_rng(0)
    centres = rng.normal(0, 3, (6, D.N_FEATURES))
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as z:
        for b in range(1, 11):
            lines = []
            for i in range(n):
                g = i % 6
                x = centres[g] + rng.normal(0, 1, D.N_FEATURES) + drift * b
                lines.append(f"{g + 1};10.0 " + " ".join(f"{k + 1}:{v:.4f}" for k, v in enumerate(x)))
            z.writestr(f"Dataset/batch{b}.dat", "\n".join(lines))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Dataset.zip", inner.getvalue())


def test_parse_and_load(tmp_path):
    X, y = D.parse_dat("1;10.0 1:2.5 3:-1\n6;50 128:7")
    assert X.shape == (2, 128) and list(y) == [1, 6] and X[0, 2] == -1 and X[1, 127] == 7
    p = tmp_path / "g.zip"; _fake_zip(p)
    b = D.load(p)
    assert len(b) == 10 and b[0][0].shape == (60, 128)


def test_run_schemes(tmp_path):
    p = tmp_path / "g.zip"; _fake_zip(p, drift=1.0)
    res = D.run(D.load(p))
    r = {(x["model"], x["scheme"], x["test_batch"]): x["accuracy"] for x in res["results"]}
    assert len(r) == 3 * 4 * 9
    # a constant shift is exactly what re-centring removes
    assert r[("centroid", "frozen_recentred", 10)] >= r[("centroid", "frozen", 10)]
    assert "logistic:expanding-frozen" in res["paired"]
    D.figure(res, tmp_path / "f.png")
