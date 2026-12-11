"""Freeze on six pilot windows, then evaluate on three separate dates."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from calendar_plan import pilot
from track_survival import fit, hazard, losses, out, shape, times, weather

new = ["20240118", "20240222", "20240304"]


def groups(path, days):
    df = pd.read_csv(path, dtype={"date": str})
    a = df[
        df.date.isin(days) & ~df.left & ~(df.censored & (df.duration == df.entry))
    ].copy()
    return {"all": a, "paired": a[a.paired], "screened": a[a.screened]}


def freeze(path):
    frozen = {}
    for group, d in groups(path, pilot).items():
        models = {"published": [], "refit": [], "geometry": shape}
        if group != "all":
            models.update(
                weather=weather,
                weather_bounded=weather,
                combined=weather + shape,
                combined_bounded=weather + shape,
            )
        assert set(d.date) == set(pilot)
        frozen[group] = {}
        for name, cols in models.items():
            if name == "published":
                k, base, beta, mu, sd = (
                    0.63,
                    np.log(1.676),
                    np.array([]),
                    np.array([]),
                    np.array([]),
                )
            else:
                k, base, beta, mu, sd = fit(d, cols)
            frozen[group][name] = {
                "n": len(d),
                "k": k,
                "intercept": base,
                "columns": cols,
                "beta": beta.tolist(),
                "mu": mu.tolist(),
                "sd": sd.tolist(),
                "minimum": d[cols].min().tolist(),
                "maximum": d[cols].max().tolist(),
            }
    (out / "frozen.json").write_text(
        json.dumps({"training": pilot, "test": new, "models": frozen}, indent=2) + "\n"
    )


def score(path):
    frozen = json.loads((out / "frozen.json").read_text())
    assert set(frozen["training"]).isdisjoint(frozen["test"])
    rows = []
    for group, d in groups(path, frozen["test"]).items():
        for name, params in frozen["models"][group].items():
            k = params["k"]
            x = d[params["columns"]].values
            if name.endswith("_bounded"):
                x = np.clip(x, params["minimum"], params["maximum"])
            r = params["intercept"] + ((x - params["mu"]) / params["sd"]) @ np.asarray(
                params["beta"]
            )
            vals = d[["date", "family"]].copy()
            vals["nll"] = losses(times(d), k, r)
            for t in (30, 60, 90):
                prob = np.exp(hazard(d.entry.values, k, r) - hazard(t, k, r))
                known = (d.duration >= t) | ~d.censored
                vals[f"brier{t}"] = np.where(
                    known, (prob - (d.duration >= t).astype(float)) ** 2, np.nan
                )
                if t == 60:
                    vals["prediction60"] = np.where(known, prob, np.nan)
                    vals["observed60"] = np.where(
                        known, (d.duration >= t).astype(float), np.nan
                    )
            for day, sub in [("pooled", vals), *list(vals.groupby("date"))]:
                rows.append(
                    {
                        "date": day,
                        "cohort": group,
                        "model": name,
                        "n": len(sub),
                        "known60": sub.brier60.count(),
                        **sub.drop(columns=["date", "family"]).mean().to_dict(),
                    }
                )
    results = pd.DataFrame(rows)
    results.to_csv(out / "transfer.csv", index=False, float_format="%.7g")
    print(results[results.date == "pooled"].to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--freeze"]:
        freeze(Path(sys.argv[2]))
    else:
        score(out / "tracks.csv")
