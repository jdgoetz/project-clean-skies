"""Rank forecast risk on blocked dates and compare at exactly 10% distance."""

from pathlib import Path

import numpy as np
import pandas as pd
from duration import duration_weight
from sklearn.linear_model import PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

out = Path("results")
out.mkdir(exist_ok=True)
weather = ["temp", "rhi", "rh_mean", "rh_min", "log_ice", "ice_sd", "shear", "omega"]
formation = ["feet", "dt37", "cold", "supersat"]


# Fixed hinge at the SAC boundary; avoid optimizing parameters on evaluation days.
def predict(df):
    df["cold"] = (-df.dt37).clip(lower=0)
    df["log_ice"] = np.log1p(df.ice_mean * 1e6)
    df["any_match"] = (df.area_h > 0).astype(float)
    df["late"] = (df.a90 + df.a120) > 0
    df["initial"] = df.a20 > 0
    df["long"] = (df.a20 > 0) & (df.a40 > 0) & (df.a60 > 0) & (df.a90 > 0)
    df["control"] = (df.left_area_h + df.right_area_h) / 2
    df["repeat_control"] = (df.left_repeat_h + df.right_repeat_h) / 2
    df["early_repeat"] = df.initial * df.repeat_h
    assert np.allclose(df.early_repeat, df.first_repeat_h)
    df["month"] = df.date.str[4:6].astype(int)
    groups = (df.month - 1) // 2
    models = {
        "first_area": ("a20", weather + formation),
        "detect_weather": ("any_match", weather),
        "detect_full": ("any_match", weather + formation),
        "area_weather": ("area_h", weather),
        "area_altitude": ("area_h", weather + ["feet"]),
        "area_margin": ("area_h", weather + ["dt37", "cold"]),
        "area_full": ("area_h", weather + formation),
        "repeat_full": ("repeat_h", weather + formation),
        "early_full": ("early_repeat", weather + formation),
    }
    for name, (target, cols) in models.items():
        predictions = np.empty(len(df))
        for group in sorted(groups.unique()):
            test = groups == group
            train = ~test
            # Model intensity per km with relative regularization independent of target units.
            y = df.loc[train, target] / df.loc[train, "km"]
            mean = np.average(y, weights=df.loc[train, "km"])
            if mean <= 0:
                raise ValueError(f"No training events in {name}")
            estimator = make_pipeline(
                StandardScaler(), PoissonRegressor(alpha=0.25, max_iter=300)
            )
            estimator.fit(
                df.loc[train, cols],
                y / mean,
                poissonregressor__sample_weight=df.loc[train, "km"],
            )
            predictions[test] = estimator.predict(df.loc[test, cols]) * mean
        df[name] = predictions
    params = []
    df["weibull"] = np.nan
    for group in sorted(groups.unique()):
        test = groups == group
        weight, v = duration_weight(df[~test], df[test])
        df.loc[test, "weibull"] = df.loc[test, "first_area"] * weight
        params.append([group, np.exp(v[0]), np.exp(v[1]), *v[2:]])
    pd.DataFrame(
        params, columns=["fold", "shape", "rate", "dt37", "feet", "rh_mean", "shear"]
    ).to_csv(out / "weibull_folds.csv", index=False)
    return df, list(models) + ["weibull"]


def fraction(scores, km):
    # Share the marginal tie group uniformly.
    _unique, idx = np.unique(-scores, return_inverse=True)
    sums = np.bincount(idx, weights=km)
    prior = np.cumsum(sums) - sums
    selected = np.clip((0.1 * sums.sum() - prior) / sums, 0, 1)[idx]
    assert np.isclose(selected @ km, 0.1 * km.sum())
    return selected


def evaluate(df, models):
    rows, days = [], []
    samples = {
        "all": np.ones(len(df), bool),
        "near340": df.feet.between(33000, 35000) & (df.gap <= 20),
        "level340": df.feet.between(33500, 34500) & (df.gap <= 18),
    }
    targets = [
        "area_h",
        "repeat_h",
        "early_repeat",
        "strict_area_h",
        "strict_repeat_h",
        "control",
        "repeat_control",
    ]
    for sample, mask in samples.items():
        sub = df.loc[mask].reset_index(drop=True)
        scores = models + (["base", "upwind"] if sample != "all" else [])
        for name in scores:
            score = sub[name].to_numpy()
            km = sub.km.to_numpy()
            assert np.isfinite(score).all()
            for budget in ("pooled", "daily"):
                if budget == "pooled":
                    chosen = fraction(score, km)
                else:
                    chosen = np.zeros(len(sub))
                    for idx in sub.groupby("date").indices.values():
                        chosen[idx] = fraction(score[idx], km[idx])
                total = sub[targets].sum()
                hit = sub[targets].mul(chosen, axis=0)
                row = dict(
                    sample=sample,
                    model=name,
                    budget=budget,
                    n=len(sub),
                    dates=sub.date.nunique(),
                    km=km.sum(),
                    flagged=chosen @ km,
                    **(100 * hit.sum() / total).to_dict(),
                )
                rows.append(row)
                contributions = hit.groupby(sub.date).sum()
                contributions["model"] = name
                contributions["budget"] = budget
                contributions["sample"] = sample
                days.append(contributions.reset_index())
        sub.groupby("date")[targets + ["km"]].sum().to_csv(out / f"totals_{sample}.csv")
    pd.DataFrame(rows).to_csv(out / "scores.csv", index=False, float_format="%.6f")
    pd.concat(days).to_csv(out / "captured_by_date.csv", index=False)


def uncertainty():
    results = []
    rng = np.random.default_rng(2451)
    contrib = pd.read_csv(out / "captured_by_date.csv")
    for sample in ("all", "near340", "level340"):
        total = pd.read_csv(out / f"totals_{sample}.csv", index_col=0)
        n = len(total)
        weights = rng.multinomial(n, np.full(n, 1 / n), size=5000)
        # Fixed held-out predictions, daily budget re-established by construction.
        daily = contrib.loc[(contrib["sample"] == sample) & (contrib.budget == "daily")]
        for target in ["area_h", "repeat_h", "early_repeat", "strict_area_h"]:
            table = daily.pivot(index="date", columns="model", values=target).loc[
                total.index
            ]
            for a, b in [
                ("weibull", "first_area"),
                ("weibull", "detect_full"),
                ("area_full", "detect_full"),
                ("area_full", "area_weather"),
                ("area_margin", "area_weather"),
                ("repeat_full", "detect_full"),
                ("area_full", "upwind"),
                ("repeat_full", "upwind"),
                ("area_full", "base"),
            ]:
                if b not in table:
                    continue
                diff = (table[a] - table[b]).to_numpy()
                denom = total[target].to_numpy()
                boot_den = weights @ denom
                good = boot_den > 0
                if not good.any():
                    continue
                boot = 100 * (weights[good] @ diff) / boot_den[good]
                lo, hi = np.quantile(boot, [0.025, 0.975])
                results.append(
                    {
                        "sample": sample,
                        "target": target,
                        "model": a,
                        "reference": b,
                        "delta_pp": 100 * diff.sum() / denom.sum(),
                        "lo": lo,
                        "hi": hi,
                        "valid_draws": len(boot),
                    }
                )
    pd.DataFrame(results).to_csv(
        out / "daily_intervals.csv", index=False, float_format="%.5f"
    )


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        data, models = predict(pd.read_parquet("pilot.parquet"))
        data.to_parquet("predictions.parquet", index=False)
        evaluate(data, models)
        uncertainty()
