"""Seasonality check for persistence among initially matched flight segments."""

import numpy as np
import pandas as pd
from model import out


def compare(data, variable, threshold, outcome):
    # Use only dates with early matches on both sides of the comparison.
    # Harmonic group sizes weight the within-date difference as in a fixed-effects fit.
    summary = data.groupby(["date", data[variable] < threshold])[outcome].agg(
        ["size", "mean"]
    )
    sizes = summary["size"].unstack().dropna()
    rates = summary["mean"].unstack().reindex(sizes.index)
    if sizes.empty:
        return {"variable": variable, "outcome": outcome, "cut": threshold, "dates": 0}
    differences = (rates[True] - rates[False]).to_numpy()
    weights = 1 / (1 / sizes[True] + 1 / sizes[False]).to_numpy()
    n = len(weights)
    counts = np.random.default_rng(720).multinomial(n, np.full(n, 1 / n), size=5000)
    deltas = (counts @ (differences * weights)) / (counts @ weights)
    return {
        "variable": variable,
        "outcome": outcome,
        "cut": threshold,
        "dates": n,
        "n_lower": sizes[True].sum(),
        "n_higher": sizes[False].sum(),
        "lower_minus_higher_pp": 100 * np.average(differences, weights=weights),
        "lo": 100 * np.quantile(deltas, 0.025),
        "hi": 100 * np.quantile(deltas, 0.975),
    }


if __name__ == "__main__":
    df = pd.read_parquet("predictions.parquet")
    subset = df.loc[df.initial].copy()
    subset["colder_than_minus_four"] = subset.dt37 < -4
    daily = subset.groupby(["date", "colder_than_minus_four"]).agg(
        initial=("long", "size"), persistent=("long", "sum")
    )
    daily.to_csv(out / "temperature_by_date.csv")
    subset["next_scan"] = subset.a40 > 0
    rows = [
        compare(subset, variable, threshold, outcome)
        for variable, threshold in [
            ("dt34", -4),
            ("dt37", -4),
            ("dt40", -4),
            ("feet", 35000),
            ("rhi", 80),
        ]
        for outcome in ["next_scan", "long", "late"]
    ]
    print(pd.DataFrame(rows).to_string(index=False))
    pd.DataFrame(rows).to_csv(out / "within_day.csv", index=False, float_format="%.5f")
