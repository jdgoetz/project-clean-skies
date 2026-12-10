"""Fit the same calibrated classifier with four matched path features from flat or moving parcels."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone

from plume3d.trajectory import FEATURES
from replay import logit, top_observed

ROOT = Path("plume3d")


def fit(name):
    model_path = Path("feature_tests/fits/cloud_ice.joblib")
    if not model_path.exists():
        model_path = Path("reference/fits/cloud_ice.joblib")
    cols, tree, cal = joblib.load(model_path)
    keys = ["lat", "lng", "altitude"]
    prepared = Path("feature_tests/prepared_training.parquet")
    if prepared.exists():
        base = pd.read_parquet(prepared, columns=[*cols, "match", "fold"])
        folds = base.pop("fold")
    else:
        keys = ["timestamp", *keys]
        fields = [c for c in cols if c not in ["ice", "coarse_above", "coarse_below"]]
        base = pd.read_parquet(
            "full28/matched.parquet",
            columns=list(dict.fromkeys([*keys, "window", "match", *fields])),
        )
        for path, extra in [
            ("humidity/humidity_features.parquet", ["coarse_above", "coarse_below"]),
            ("feature_tests/training_features.parquet", ["ice"]),
        ]:
            part = pd.read_parquet(path, columns=keys + extra)
            assert base[keys].equals(part[keys])
            base = base.join(part[extra])
        manifest = (
            pd.read_csv("full28/split_manifest.csv")
            .query("model=='all_28_windows'")
            .set_index("window")
        )
        folds = base.window.map(manifest.calibration_fold)
    extra = [name + "_" + c for c in FEATURES]
    part = pd.read_parquet(ROOT / "train_features.parquet", columns=keys + extra)
    assert base[keys].equals(part[keys])
    base = base.join(part[extra])
    assert len(base) == 1738307 and set(folds) == {1, 2, 3, 4}
    x = base[cols + [name + "_" + c for c in FEATURES]]
    y = base.match.to_numpy()
    del base
    pred = np.full(len(y), np.nan)
    fold_scores = []
    for f in sorted(folds.unique()):
        held = (folds == f).to_numpy()
        pred[held] = (
            clone(tree).fit(x.loc[~held], y[~held]).predict_proba(x.loc[held])[:, 1]
        )
        fold_scores.append(
            dict(
                fold=int(f),
                matches=int(y[held].sum()),
                capture=float(top_observed(y[held], pred[held])),
            )
        )
    assert np.isfinite(pred).all()
    calibrator = clone(cal).fit(logit(pred), y)
    assert calibrator.coef_.item() > 0
    model = clone(tree).fit(x, y)
    joblib.dump((list(x), model, calibrator), ROOT / (name + ".joblib"), compress=3)
    (ROOT / (name + "_folds.json")).write_text(json.dumps(fold_scores, indent=2) + "\n")
    print("Fitted", name, "on", len(y), "segments", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        fit(sys.argv[1])
    else:
        with ThreadPoolExecutor(2) as pool:
            list(
                pool.map(
                    lambda n: subprocess.run([sys.executable, __file__, n], check=True),
                    ["flat", "moving"],
                )
            )
