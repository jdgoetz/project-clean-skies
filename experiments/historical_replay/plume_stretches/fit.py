"""Fit the stretch-feature and positive-class-weight comparisons on the same 28 windows."""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from replay import logit, top_observed

ROOT = Path("plume_stretches")
MINIMUM = "minimum_rh"
DURATION = "near_saturated_minutes"
SATURATED = "saturated_minutes"
CONFIGS = {
    "baseline": ([], False),
    "balanced": ([], True),
    "minimum": ([MINIMUM], False),
    "duration": ([DURATION], False),
    "both": ([MINIMUM, DURATION], False),
    "both_balanced": ([MINIMUM, DURATION], True),
    "at_ceiling": ([MINIMUM, SATURATED], False),
    "upsampled": ([], False),
    "both_upsampled": ([MINIMUM, DURATION], False),
}


def balanced_indices(labels, seed):
    """Keep all original segments and sample extra matching segments within this training fold."""
    positive = np.flatnonzero(labels)
    extra = len(labels) - 2 * len(positive)
    assert len(positive) and extra > 0
    rng = np.random.default_rng(seed)
    indices = np.concatenate(
        [np.arange(len(labels)), rng.choice(positive, size=extra, replace=True)]
    )
    rng.shuffle(indices)
    assert np.sum(labels[indices]) * 2 == len(indices)
    return indices


def fit_variant(name):
    old_cols, reference, calibrator = joblib.load("plume3d/flat.joblib")
    additions, balanced = CONFIGS[name]
    keys = ["lat", "lng", "altitude"]
    flat_cols = [c for c in old_cols if c.startswith("flat_")]
    base = pd.read_parquet(
        "feature_tests/prepared_training.parquet",
        columns=[c for c in old_cols if c not in flat_cols]
        + ["fold", "window", "match"],
    )
    flat = pd.read_parquet(
        "plume3d/train_features.parquet", columns=["timestamp", *keys, *flat_cols]
    )
    assert (
        base[keys].equals(flat[keys])
        and base.window.nunique() == 28
        and base.groupby("window").fold.nunique().eq(1).all()
    )
    if additions:
        path = pd.read_parquet(
            ROOT / "train.parquet", columns=["timestamp", *keys, *additions]
        )
        assert flat[["timestamp", *keys]].equals(path[["timestamp", *keys]])
        base = base.join(path[additions])
    columns = old_cols + additions
    x = base.join(flat[flat_cols])[columns]
    y, folds = base.match.to_numpy(), base.fold.to_numpy()
    assert len(y) == 1738307 and y.sum() == 44501 and set(folds) == {1, 2, 3, 4}

    def fit_tree(xx, yy, seed):
        if name in {"upsampled", "both_upsampled"}:
            indices = balanced_indices(yy, seed)
            xx, yy = xx.iloc[indices], yy[indices]
        return (
            clone(reference)
            .set_params(class_weight="balanced" if balanced else None)
            .fit(xx, yy)
        )

    scores = np.empty(len(y))
    stats = []
    for fold in sorted(np.unique(folds)):
        held = folds == fold
        scores[held] = fit_tree(x.loc[~held], y[~held], 42 + int(fold)).predict_proba(
            x.loc[held]
        )[:, 1]
        stats.append(
            {
                "fold": int(fold),
                "positives": int(y[held].sum()),
                "capture": float(top_observed(y[held], scores[held])),
            }
        )
    cal = clone(calibrator).fit(logit(scores), y)
    assert cal.coef_.item() > 0
    model = fit_tree(x, y, 42)
    joblib.dump((columns, model, cal), ROOT / f"{name}.joblib", compress=3)
    (ROOT / f"{name}_folds.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(
        name,
        "fold capture:",
        np.average(
            [s["capture"] for s in stats], weights=[s["positives"] for s in stats]
        ),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=[n for n in CONFIGS if n != "baseline"])
    fit_variant(parser.parse_args().variant)
