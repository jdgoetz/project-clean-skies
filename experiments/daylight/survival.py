"""Interval-censored time to first missing match after the initial scan."""

import numpy as np
import pandas as pd
from acquire import ages
from model import out
from scipy.optimize import minimize


def weibull(counts):
    # Conditional on first detection, likelihood of first miss in each interval.
    elapsed = (np.array(ages[1:]) - ages[1]) / 60

    def objective(theta):
        shape, rate = np.exp(theta)
        s = np.exp(-((rate * elapsed) ** shape))
        return -np.dot(counts, np.log(np.maximum(1e-50, np.r_[-np.diff(s), s[-1]])))

    fit = minimize(
        objective,
        [0.0, 0.0],
        method="Nelder-Mead",
        options={"maxiter": 1000},
        bounds=[(-4, 3), (-5, 5)],
    )
    assert fit.success
    return np.exp(fit.x)


def summarize(df):
    presence = df[[f"a{i}" for i in ages[1:]]].values > 0
    df["run"] = np.cumprod(presence, axis=1).sum(axis=1)
    df["again"] = df.run >= 2
    df["later_match"] = df.initial & df.late
    df["reappeared"] = (presence.sum(axis=1) > df.run) & df.initial
    init = df.loc[df.initial]

    def stats(z):
        first = z.loc[z.initial]
        return pd.Series(
            {
                "segments": len(z),
                "dates": z.date.nunique(),
                "km": z.km.sum(),
                "area_h": z.area_h.sum(),
                "control": z.control.sum(),
                "area_per_1000km": z.area_h.sum() / z.km.sum() * 1000,
                "first": len(first),
                "initial_tracks": first.groupby("date").track.nunique().sum(),
                "initial_days": first.date.nunique(),
                "again": first.again.sum(),
                "continuous70": first.long.sum(),
                "late": first.later_match.sum(),
                "repeat_rate": first.again.mean(),
                "continuous70_rate": first.long.mean(),
                "late_rate": first.later_match.mean(),
                "mean_dt": z.dt37.mean(),
                "mean_alt": z.feet.mean(),
            }
        )

    rows = [dict(variable="total", group="all", **stats(df))]
    for col, bins in [
        ("dt37", [-np.inf, -8, -4, 0, np.inf]),
        ("feet", [0, 33000, 36000, 40000]),
        ("rhi", [0, 60, 80, 100, np.inf]),
    ] + [(f"dt{i}", [-np.inf, -4, np.inf]) for i in [34, 37, 40]]:
        for name, z in df.groupby(pd.cut(df[col], bins, right=False), observed=True):
            rows.append(dict(variable=col, group=str(name), **stats(z)))
    pd.DataFrame(rows).to_csv(out / "groups.csv", index=False, float_format="%.6g")
    counts = pd.crosstab(init.date, init.run).reindex(columns=range(1, 6), fill_value=0)
    counts.to_csv(out / "runs.csv")
    shape, rate = weibull(counts.sum().values)
    elapsed = np.array(ages[1:]) - 20
    remain = np.cumsum(counts.sum().values[::-1])[::-1]
    comparison = pd.DataFrame(
        {
            "minutes": elapsed,
            "observed": remain,
            "retained": remain / len(init),
            "fitted": np.exp(-((rate * elapsed / 60) ** shape)),
            "published": np.exp(-((1.676 * elapsed / 60) ** 0.630)),
        }
    )
    comparison.to_csv(out / "survival.csv", index=False, float_format="%.5f")
    print("Weibull", shape, rate, "reappearing", init.reappeared.sum(), len(init))
    print(comparison.to_string(index=False))
    print("Total per day")
    by_day = df.groupby("date")[
        [
            "km",
            "area_h",
            "control",
            "repeat_h",
            "repeat_control",
            "initial",
            "again",
            "long",
            "later_match",
            "early_repeat",
        ]
    ].sum()
    by_day.to_csv(out / "days.csv")
    rng = np.random.default_rng(541)
    n = len(by_day)
    w = rng.multinomial(n, np.full(n, 1 / n), size=5000)
    effects = []

    def ratio(name, num, den):
        numer, denom = w @ num, w @ den
        use = denom > 0
        lo, hi = np.quantile(numer[use] / denom[use], [0.025, 0.975])
        effects.append(
            {"metric": name, "value": num.sum() / den.sum(), "lo": lo, "hi": hi}
        )

    for col, control in [("area_h", "control"), ("repeat_h", "repeat_control")]:
        ratio(col + "_vs_shift", by_day[col].values, by_day[control].values)
        print(
            col,
            by_day[col].sum(),
            by_day[control].sum(),
            by_day[col].nlargest(3).sum() / by_day[col].sum(),
        )
    for measure in ["again", "long", "later_match"]:
        ratio(measure, by_day[measure].values, by_day.initial.values)
        for variable, cut in [("dt37", -4), ("feet", 35000), ("rhi", 80)]:
            strata = []
            for mask in [init[variable] < cut, init[variable] >= cut]:
                agg = (
                    init.loc[mask]
                    .groupby("date")[measure]
                    .agg(["sum", "size"])
                    .reindex(by_day.index, fill_value=0)
                )
                results = w @ agg.values
                strata.append(
                    (
                        agg["sum"].sum() / max(agg["size"].sum(), 1),
                        results[:, 0]
                        / np.where(results[:, 1] > 0, results[:, 1], np.nan),
                    )
                )
            diff = strata[0][1] - strata[1][1]
            lo, hi = np.nanquantile(diff, [0.025, 0.975])
            effects.append(
                {
                    "metric": f"{measure}_{variable}_lower_minus_upper",
                    "value": strata[0][0] - strata[1][0],
                    "lo": lo,
                    "hi": hi,
                }
            )
    # Multiplicity weights preserve within-date dependence of neighboring segments.
    dates = counts.reindex(by_day.index, fill_value=0).values
    fits = [weibull(c) for c in w[:500] @ dates if (c[1:4].sum() > 0 and c[0] > 0)]
    print("Identifiable bootstrap fits", len(fits))
    for i, metric in enumerate(["shape", "rate_per_hour"]):
        lo, hi = np.quantile(np.array(fits)[:, i], [0.025, 0.975])
        effects.append(
            {"metric": metric, "value": [shape, rate][i], "lo": lo, "hi": hi}
        )
    pd.DataFrame(effects).to_csv(
        out / "relations.csv", index=False, float_format="%.6f"
    )


if __name__ == "__main__":
    summarize(pd.read_parquet("predictions.parquet"))
