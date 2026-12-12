"""Predict one-hour satellite retention at the third observation."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

ROOT = Path("results/tracking")
KEY = ["date", "family"]
TEST = [20240118, 20240222, 20240304]
FEATURES = [
    "elapsed",
    "log_area",
    "log_length_3",
    "log_aspect",
    "confidence",
    "area_growth",
    "length_growth",
    "confidence_change",
]


def features(obs):
    """Use only the first three footprints, without later track properties."""
    grouped = obs.sort_values(KEY + ["minute"]).groupby(KEY)
    first = grouped.nth(0).set_index(KEY)
    third = grouped.nth(2).set_index(KEY)
    assert first.index.equals(third.index) and first.index.is_unique
    dt = third.minute - first.minute
    assert dt.between(10, 20).all()
    x = pd.DataFrame(index=first.index)
    x["elapsed"] = dt
    x["log_area"] = np.log1p(third.area)
    x["log_length_3"] = np.log1p(third.length)
    x["log_aspect"] = np.log1p(third.aspect)
    x["confidence"] = grouped.head(3).groupby(KEY).score.mean()
    x["area_growth"] = (x.log_area - np.log1p(first.area)) * 10 / dt
    x["length_growth"] = (x.log_length_3 - np.log1p(first.length)) * 10 / dt
    x["confidence_change"] = (third.score - first.score) * 10 / dt
    return x[FEATURES]


def fit(train):
    scale = StandardScaler().fit(train[FEATURES])
    model = LogisticRegression(C=0.1, max_iter=1000)
    model.fit(scale.transform(train[FEATURES]), train.target)
    return {
        "features": FEATURES,
        "mean": scale.mean_.tolist(),
        "sd": scale.scale_.tolist(),
        "coef": model.coef_[0].tolist(),
        "intercept": float(model.intercept_[0]),
        "n": len(train),
        "positives": int(train.target.sum()),
    }


def predict(model, x):
    z = (x[model["features"]].values - model["mean"]) / model["sd"]
    return 1 / (1 + np.exp(-(model["intercept"] + z @ model["coef"])))


def evaluate(data, dates, label):
    outputs = []
    for held in dates:
        train = data[~data.date.isin(held)]
        test = data[data.date.isin(held) & data.screened].copy()
        assert not set(train.date) & set(test.date)
        strict = train[train.screened]
        test["pilot_frequency"] = strict.target.mean()
        test["broad_frequency"] = train.target.mean()
        test["strict_logistic"] = predict(fit(strict), test)
        test["broad_logistic"] = predict(fit(train), test)
        outputs.append(test)
    pred = pd.concat(outputs)
    assert not pred.duplicated(KEY).any()
    rows = []
    for name in [
        "pilot_frequency",
        "broad_frequency",
        "strict_logistic",
        "broad_logistic",
    ]:
        y, p = pred.target, pred[name]
        rows.append(
            {
                "split": label,
                "model": name,
                "n": len(pred),
                "events": y.sum(),
                "predicted": p.mean(),
                "brier": brier_score_loss(y, p),
                "auc": roc_auc_score(y, p),
                "average_precision": average_precision_score(y, p),
            }
        )
    return rows, pred


def main():
    obs = pd.read_csv(ROOT / "observations.csv")
    tracks = pd.read_csv(ROOT / "tracks.csv")
    x = features(obs)
    pd.testing.assert_frame_equal(
        x, features(obs.sort_values(KEY + ["minute"]).groupby(KEY).head(3))
    )
    d = tracks.merge(x.reset_index(), on=KEY, validate="one_to_one")
    assert len(d) == len(tracks)
    assert (d.elapsed == d.entry).all()
    d = d[~d.left & ((d.duration >= 60) | ~d.censored)].copy()
    d["target"] = (d.duration >= 60).astype(int)
    rows, test = evaluate(d, [TEST], "six_to_three")
    cv, oof = evaluate(d, [[day] for day in sorted(d.date.unique())], "leave_date_out")
    result = pd.DataFrame(rows + cv)
    print(result.to_string(index=False))
    result.to_csv(ROOT / "early_scores.csv", index=False, float_format="%.8g")
    daily = []
    for date, day in oof.groupby("date"):
        row = {"date": date, "n": len(day), "events": day.target.sum()}
        for name in result.model.unique():
            row[name] = brier_score_loss(day.target, day[name])
        daily.append(row)
    pd.DataFrame(daily).to_csv(
        ROOT / "early_days.csv", index=False, float_format="%.8g"
    )
    models = {"broad": fit(d), "strict": fit(d[d.screened])}
    path = ROOT / "early_models.json"
    path.write_text(json.dumps(models, indent=2) + "\n")
    for key, model in json.loads(path.read_text()).items():
        np.testing.assert_allclose(predict(model, test), predict(models[key], test))


if __name__ == "__main__":
    main()
