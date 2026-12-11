"""Delayed-entry Weibull survival for satellite-visible track families."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from window_config import cache

out = Path("results/tracking")
weather = ["rhi", "margin", "wind_difference", "omega"]
shape = ["log_length", "log_width"]


def assemble(day):
    folder = cache / str(day)
    a = pd.read_csv(folder / "families.csv")
    b = pd.read_csv(folder / "screened.csv")
    b = b[b.offset == 0].drop(columns=["offset", "flight", "passes", "retained"])
    df = a.merge(b, how="left", on=["date", "family"], validate="one_to_one")
    df["paired"] = df.support.notna()
    df["screened"] = df.pop("verified_rule").eq(True)
    df["entry"] = df.landmark - df.start
    df["log_length"] = np.log1p(df.initial_length.astype(float))
    df["log_width"] = np.log1p(df.width.astype(float))
    return df


def times(d):
    return np.array([d.entry, d.duration, d.censored], dtype=float)


def hazard(t, k, rate):
    return np.exp(np.clip(k * (np.log(np.maximum(t, 1e-9) / 60) + rate), -60, 40))


def losses(t, k, rate, step=5):
    entry, last, censor = t
    h = hazard(last, k, rate)
    # Lost if the next scan is missing and a second scan does not reconnect.
    delta = hazard(last + step, k, rate) - h
    return (
        h
        - hazard(entry, k, rate)
        - (1 - censor) * np.log(-np.expm1(-np.maximum(delta, 1e-14)))
    )


def fit(d, cols=(), step=5):
    a = d[list(cols)].to_numpy(dtype=float)
    mean = a.mean(axis=0)
    sd = np.maximum(a.std(axis=0), 1e-7)
    x = (a - mean) / sd
    t = times(d)

    def objective(v):
        return losses(t, np.exp(v[0]), v[1] + x @ v[2:], step).sum() + 2 * np.dot(
            v[2:], v[2:]
        )

    result = minimize(
        objective,
        np.zeros(2 + len(cols)),
        bounds=[(-2, 1.2), (-4, 4)] + [(-2, 2)] * len(cols),
        method="L-BFGS-B",
    )
    if not result.success:
        raise ValueError(result.message)
    return np.exp(result.x[0]), result.x[1], result.x[2:], mean, sd


def forecasts(train, test, name, cols):
    if name == "published":
        k, rate = 0.63, np.log(1.676)
    else:
        k, base, beta, center, sd = fit(train, cols)
        inputs = test[cols].values
        if name.endswith("_bounded"):
            inputs = np.clip(inputs, train[cols].min().values, train[cols].max().values)
        rate = base + ((inputs - center) / sd) @ beta
    pred = test[["date", "family", "duration", "entry", "censored"]].copy()
    pred["model"] = name
    pred["k"] = k
    pred["rate"] = np.exp(rate)
    pred["nll"] = losses(times(test), k, rate)
    for h in (30, 60, 90):
        prob = np.exp(hazard(test.entry.values, k, rate) - hazard(h, k, rate))
        pred[f"p{h}"] = prob
        known = (test.duration >= h) | ~test.censored
        pred[f"brier{h}"] = np.where(
            known, (prob - (test.duration >= h).astype(float)) ** 2, np.nan
        )
    return pred


def evaluate(d, group):
    models = {"published": [], "refit": [], "geometry": shape}
    if group != "all":
        models.update(
            weather=weather,
            combined=weather + shape,
            weather_bounded=weather,
            combined_bounded=weather + shape,
        )
    rows = []
    for day, test in d.groupby("date"):
        train = d[d.date != day]
        if (~train.censored).sum() < 10:
            continue
        for name, cols in models.items():
            pred = forecasts(train, test, name, cols)
            pred["cohort"] = group
            rows.append(pred)
    if rows:
        return pd.concat(rows, ignore_index=True)
    return pd.DataFrame()


def estimates(d, group):
    rows = []
    for leave in [None] + sorted(d.date.unique().tolist()):
        sub = d if leave is None else d[d.date != leave]
        if (~sub.censored).sum() < 5:
            continue
        for interval in [5, 10] if leave is None else [5]:
            k, r, *_ = fit(sub, step=interval)
            rows.append(
                {
                    "cohort": group,
                    "exclude": leave or "none",
                    "interval": interval,
                    "n": len(sub),
                    "dates": sub.date.nunique(),
                    "events": (~sub.censored).sum(),
                    "k": k,
                    "rate": np.exp(r),
                    "p60_given15": np.exp(hazard(15, k, r) - hazard(60, k, r)),
                }
            )
    return rows


def contrasts(d, group):
    rows = []
    for name, mask in [
        ("all", np.ones(len(d), dtype=bool)),
        ("margin below -4 K", d.margin < -4),
        ("margin at least -4 K", d.margin >= -4),
        ("RHi below 80%", d.rhi < 80),
        ("RHi at least 80%", d.rhi >= 80),
        ("below 35000 ft", d.altitude < 35000),
        ("at least 35000 ft", d.altitude >= 35000),
    ]:
        a = d[mask]
        if not len(a):
            continue
        for h in (30, 60, 90, 120, 180):
            known = (a.duration >= h) | ~a.censored
            rows.append(
                {
                    "cohort": group,
                    "subset": name,
                    "minutes": h,
                    "n": len(a),
                    "dates": a.date.nunique(),
                    "known": known.sum(),
                    "survived": (a.duration >= h).sum(),
                    "fraction": (a.duration[known] >= h).mean(),
                    "share_area": a.loc[a.duration >= h, "area_h"].sum()
                    / a.area_h.sum(),
                }
            )
    return rows


def report(days, output=out):
    output.mkdir(parents=True, exist_ok=True)
    df = pd.concat([assemble(day) for day in days], ignore_index=True)
    df.to_csv(output / "tracks.csv", index=False, float_format="%.7g")
    for table in ("linkage", "matches"):
        parts = [pd.read_csv(cache / day / (table + ".csv")) for day in days]
        counts = pd.concat(parts, ignore_index=True)
        if table == "matches":
            audits = pd.concat(
                [pd.read_csv(cache / day / "screened.csv") for day in days],
                ignore_index=True,
            )
            summary = (
                audits.groupby(["date", "offset"])
                .agg(
                    prior_available=("before", "count"),
                    screened=("verified_rule", "sum"),
                )
                .reset_index()
            )
            counts = counts.merge(summary, on=["date", "offset"], how="left").fillna(0)
        counts.to_csv(output / (table + ".csv"), index=False)
    footprints = pd.concat(
        [
            pd.read_parquet(cache / day / "linked.pq").drop(columns="pixels")
            for day in days
        ],
        ignore_index=True,
    )
    footprints.to_csv(output / "observations.csv", index=False, float_format="%.5g")
    analyze(pd.read_csv(output / "tracks.csv"), output)


def analyze(df, output=out):
    output.mkdir(exist_ok=True, parents=True)
    if df.empty:
        return
    d = df[~df.left & ~((df.duration == df.entry) & df.censored)].copy()
    estimates_all = []
    scores = []
    groups = []
    for group, subset in [
        ("all", d),
        ("unbranched", d[~d.branched]),
        ("paired", d[d.paired]),
        ("screened", d[d.screened]),
    ]:
        if subset.empty:
            continue
        estimates_all.extend(estimates(subset, group))
        groups.extend(contrasts(subset, group))
        if group != "unbranched":
            scores.append(evaluate(subset, group))
    pd.DataFrame(estimates_all).to_csv(
        output / "fits.csv", index=False, float_format="%.6g"
    )
    pd.DataFrame(groups).to_csv(
        output / "retention.csv", index=False, float_format="%.6g"
    )
    if any(len(v) for v in scores):
        pred = pd.concat(scores, ignore_index=True)
        cols = ["nll", "brier30", "brier60", "brier90"]
        score = (
            pred.groupby(["cohort", "model"])
            .agg(
                n=("nll", "size"),
                dates=("date", "nunique"),
                **{c: (c, "mean") for c in cols},
                known60=("brier60", "count"),
            )
            .reset_index()
        )
        bydate = pred.groupby(["cohort", "model", "date"])[cols].mean().reset_index()
        score.to_csv(output / "scores.csv", index=False, float_format="%.7g")
        bydate.to_csv(output / "by_date.csv", index=False, float_format="%.7g")
        print(score.to_string(index=False))
    print(df.groupby("date")[["paired", "screened", "branched", "censored"]].sum())


if __name__ == "__main__":
    if len(sys.argv) == 1:
        analyze(pd.read_csv(out / "tracks.csv"), cache / "refit")
    else:
        report(sorted(set(sys.argv[1:])))
