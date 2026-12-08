"""Temporal baseline experiment. Synthetic results demonstrate execution, not skill.

Before real use, enforce source rights, forecast-vintage/label-availability checks,
observation-quality masks, spatial holdouts and the protocol in ML_RESEARCH_PLAN.md.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss

FEATURES = ["forecast_probability", "temperature_k", "relative_humidity_ice",
            "flight_level", "forecast_lead_hours", "cloud_fraction"]


def logit(p):
    p = np.clip(np.asarray(p), 1e-6, 1-1e-6)
    return np.log(p / (1-p)).reshape(-1, 1)


def split_data(df, embargo_days=1):
    """Chronological train/calibration/test with gaps; fail on shared flight IDs."""
    required = {"segment_id", "flight_id", "time", "label", *FEATURES}
    if required - set(df):
        raise ValueError(f"Missing fields: {sorted(required-set(df))}")
    d = df.copy()
    if d[list(required)].isna().any().any() or d.segment_id.duplicated().any():
        raise ValueError("Missing required values or duplicate segments")
    if not d.time.astype(str).str.contains(r"(?:Z|[+-]\d{2}:\d{2})$", regex=True).all():
        raise ValueError("Timezone-aware times required")
    d["time"] = pd.to_datetime(d.time, utc=True, errors="raise")
    if not np.isfinite(d[FEATURES].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite feature")
    if not d.forecast_probability.between(0, 1).all() or not d.cloud_fraction.between(0, 1).all():
        raise ValueError("Probability and cloud_fraction must be fractions, not percentages")
    if not d.label.isin([0, 1]).all():
        raise ValueError("Labels must be observed 0/1; unknown is not zero")
    if (d.forecast_lead_hours < 0).any():
        raise ValueError("Negative forecast lead implies future information")
    days = sorted(d.time.dt.floor("D").unique())
    if len(days) < 15 or embargo_days < 1:
        raise ValueError("Need >=15 distinct days and a positive embargo")
    cal_start, test_start = days[int(len(days)*.6)], days[int(len(days)*.8)]
    gap = pd.Timedelta(days=embargo_days)
    parts = [d[d.time < cal_start-gap], d[(d.time >= cal_start) & (d.time < test_start-gap)], d[d.time >= test_start]]
    for part in parts:
        if len(part) < 10 or part.label.nunique() < 2:
            raise ValueError("Each split needs >=10 samples and both classes")
    flights = [set(x.flight_id) for x in parts]
    if any(flights[i] & flights[j] for i in range(3) for j in range(i+1, 3)):
        raise ValueError("Flight IDs overlap temporal splits")
    return parts


def run_experiment(source, output):
    df = pd.read_csv(source)
    train, cal, test = split_data(df)
    model = HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15, learning_rate=.07,
                                           l2_regularization=3, early_stopping=False, random_state=42)
    model.fit(train[FEATURES], train.label)
    simple = LogisticRegression(C=1., random_state=42).fit(logit(cal.forecast_probability), cal.label)
    correction = LogisticRegression(C=1., random_state=42).fit(logit(model.predict_proba(cal[FEATURES])[:,1]), cal.label)
    probabilities = {
        "raw_forecast": test.forecast_probability.to_numpy(),
        "logistic_recalibration": simple.predict_proba(logit(test.forecast_probability))[:,1],
        "boosted_and_calibrated": correction.predict_proba(logit(model.predict_proba(test[FEATURES])[:,1]))[:,1],
    }
    metrics = {name: {"brier_score": float(brier_score_loss(test.label, p)),
                      "log_loss": float(log_loss(test.label, p)),
                      "average_precision": float(average_precision_score(test.label, p))}
               for name, p in probabilities.items()}
    out = Path(output); out.mkdir(parents=True, exist_ok=True)
    synthetic = "data_kind" in df and set(df.data_kind) == {"synthetic"}
    result = {"data_kind": "synthetic" if synthetic else "user_supplied_unverified",
              "scientific_validation": "not_established", "target": "supplied observable-persistence label",
              "input_sha256": hashlib.sha256(Path(source).read_bytes()).hexdigest(),
              "metrics": metrics, "embargo_days": 1,
              "splits": {name: {"rows": len(part), "from": str(part.time.min()), "to": str(part.time.max())}
                         for name, part in zip(["train", "calibration", "test"], [train, cal, test])}}
    (out / "experiment.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    predictions = test[["segment_id", "flight_id", "time", "label"]].copy()
    for name, p in probabilities.items(): predictions[name] = p
    predictions.to_csv(out / "test_predictions.csv", index=False)
    (out / "MODEL_CARD.md").write_text("# Experimental baseline\n\nData: " + result["data_kind"] +
        ". No operational or scientific performance claim.\n\nTemporal separation and flight-ID isolation are checked. "
        "Feature availability, true negatives, observation bias, spatial generalization, blocked uncertainty, and net warming reduction "
        "are not established by this harness. The richer model architecture is documented separately. No trained model is deployed.\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True); p.add_argument("--output", required=True)
    a = p.parse_args()
    result = run_experiment(a.input, a.output)
    print(json.dumps({"data_kind": result["data_kind"], "output": a.output, "scientific_validation": "not_established"}))
