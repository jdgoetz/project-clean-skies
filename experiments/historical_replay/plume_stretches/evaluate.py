"""Evaluate the frozen fixed-pressure factorial experiment at identical traffic budgets."""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from evaluate_lead import operating_point, summarize, weights
from plume3d.uncertainty import intervals
from plume_stretches.fit import CONFIGS, ROOT
from replay import logit

PRIOR = Path("plume3d")
SCOPES = {18: ("annual_18UTC", "spring_18UTC"), 21: ("spring_21UTC",)}


def load_scores(hour, models, dates):
    parts = []
    for day in dates:
        name = day + ".parquet"
        path = pd.read_parquet(PRIOR / f"cells{hour}" / name)
        keys = ["lat", "lng"]
        if hour == 18:
            base = pd.read_parquet(Path("feature_tests/test_cells") / name)
            assert base[keys].equals(path[keys])
            path = base.join(path.drop(columns=keys))
        stretch = pd.read_parquet(ROOT / f"cells{hour}" / name)
        assert stretch[keys].equals(path[keys])
        frame = path.join(stretch.drop(columns=keys))
        out = frame[weights].copy()
        out["date"] = day
        for model, (cols, tree, cal) in models.items():
            out[model] = cal.predict_proba(
                logit(tree.predict_proba(frame[cols])[:, 1])
            )[:, 1]
        parts.append(out)
    return pd.concat(parts, ignore_index=True)


def compare():
    models = {
        n: joblib.load(
            PRIOR / "flat.joblib" if n == "baseline" else ROOT / (n + ".joblib")
        )
        for n in CONFIGS
    }
    old_scores = pd.read_csv(PRIOR / "scores.csv").set_index(["scope", "model"])
    old_daily = pd.read_csv(PRIOR / "daily.csv", dtype={"date": str}).query(
        "model=='flat'"
    )
    cv = {}
    for n in CONFIGS:
        path = (
            PRIOR / "flat_folds.json" if n == "baseline" else ROOT / (n + "_folds.json")
        )
        folds = json.loads(path.read_text())
        cv[n] = np.average(
            [f["capture"] for f in folds],
            weights=[f.get("positives", f.get("matches")) for f in folds],
        )
    print("Historical CV selection:", max(cv, key=cv.get), flush=True)
    result = []
    daily = []
    for hour, scopes in SCOPES.items():
        dates = sorted(old_daily.loc[old_daily.scope == scopes[0], "date"])
        scored = load_scores(hour, models, dates)
        for scope in scopes:
            previous = (
                old_daily.loc[old_daily.scope == scope].set_index("date").sort_index()
            )
            budget = old_scores.loc[(scope, "flat"), "traffic_share"]
            subset = (
                scored
                if scope == scopes[0]
                else scored[scored.date.isin(previous.index)]
            )
            assert subset.date.nunique() == len(previous)
            for model in models:
                data = subset[["date", *weights, model]].rename(
                    columns={model: "score"}
                )
                op = operating_point(data, budget)
                stats = summarize(data, *op)
                assert np.isclose(stats["traffic_share"], budget)
                if model == "baseline":
                    for metric in ("area_capture", "km_capture"):
                        assert np.isclose(
                            stats[metric],
                            old_scores.loc[(scope, "flat"), metric],
                            rtol=0,
                            atol=1e-10,
                        )
                result.append(
                    dict(
                        scope=scope,
                        model=model,
                        dates=len(previous),
                        cv_capture=cv[model],
                        google_area_capture=old_scores.loc[
                            (scope, "Google"), "area_capture"
                        ],
                        **stats,
                    )
                )
                for day, part in data.groupby("date"):
                    d = summarize(part, *op)
                    daily.append(
                        dict(
                            scope=scope,
                            model=model,
                            date=day,
                            area_weight=part.positive_cell_area_weight.sum(),
                            area_capture=d["area_capture"],
                            flagged_km=d["flagged_km"],
                        )
                    )
                print(scope, model, f"{stats['area_capture']:.6%}", flush=True)
    scores = pd.DataFrame(result)
    scores.to_csv(ROOT / "scores.csv", index=False)
    days = pd.DataFrame(daily)
    days.to_csv(ROOT / "daily.csv", index=False)
    days["date"] = pd.to_datetime(days.date, format="%Y%m%d")
    pairs = [(n, "baseline") for n in CONFIGS if n != "baseline"] + [
        ("both_balanced", "both"),
        ("both_balanced", "balanced"),
        ("both_upsampled", "upsampled"),
        ("both_upsampled", "both"),
    ]
    intervals(days, comparisons=pairs).to_csv(
        ROOT / "weekly_intervals.csv", index=False
    )


if __name__ == "__main__":
    compare()
