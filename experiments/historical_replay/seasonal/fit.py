"""Train the all-season tree and the sample-size control, holding inputs and settings fixed."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from replay import logit

ROOT = Path("seasonal")
data = pd.read_parquet(ROOT / "training_data.parquet")
features, reference, original_cal = joblib.load("run_inputs/weather_only.joblib")
old = data[data.date < "2019-10-01"]
expanded = data[data.date < "2020-03-01"]
cal = data[data.date == "2020-03-03"]
assert len(old) == 473773 and old.date.nunique() == 7
assert expanded.date.nunique() == 12 and cal.date.min() > expanded.date.max()
# Deterministic proportional sampling by date, with the same total rows as the original.
sizes = expanded.groupby("date").size()
targets = sizes * (len(old) / len(expanded))
counts = np.floor(targets).astype(int)
for day in (targets-counts).sort_values(ascending=False).head(len(old) - counts.sum()).index:
    counts[day] += 1
control = pd.concat([group.sample(n=counts[date], random_state=42).sort_index()
                     for date,group in expanded.groupby("date")],ignore_index=True)
assert len(control) == len(old)
models = {}
manifest = []
for name, rows in [("original_7_days", old), ("all_seasons_12_days", expanded), ("all_seasons_same_rows", control)]:
    tree = reference if name == "original_7_days" else clone(reference).fit(rows[features], rows.match)
    calibrator = clone(original_cal).fit(logit(tree.predict_proba(cal[features])[:,1]), cal.match)
    assert calibrator.coef_[0,0] > 0
    assert tree.get_params() == reference.get_params()
    models[name] = (features, tree, calibrator)
    manifest.append(rows.groupby("date").match.agg(segments="size", matches="sum").assign(model=name,role="train").reset_index())
    print(name, len(rows), rows.date.nunique(), flush=True)
manifest.append(cal.groupby("date").match.agg(segments="size", matches="sum").assign(model="all three",role="calibration").reset_index())
pd.concat(manifest).to_csv(ROOT / "split_manifest.csv",index=False)
joblib.dump(models, ROOT / "models.joblib", compress=3)
