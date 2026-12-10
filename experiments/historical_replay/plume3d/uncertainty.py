"""Paired calendar-week bootstrap of capture changes at the original fitted thresholds."""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("plume3d")


def intervals(frame, draws=10000, comparisons=None):
    if comparisons is None:
        comparisons = [
            ("moving", "flat"),
            ("moving", "cloud_ice"),
            ("flat", "cloud_ice"),
        ]
    rng = np.random.default_rng(62026)
    rows = []
    for scope, group in frame.groupby("scope", sort=False):
        captures = group.pivot(index="date", columns="model", values="area_capture")
        weights = group.groupby("date").area_weight.first().reindex(captures.index)
        # A day with no positive area contributes zero to both numerator and denominator.
        assert captures[weights > 0].notna().all().all()
        hits = captures.fillna(0).mul(weights, axis=0)
        hits["area_weight"] = weights
        weeks = hits.groupby(hits.index.to_period("W-SUN")).sum()
        indices = rng.integers(0, len(weeks), size=(draws, len(weeks)))
        denom = weeks.area_weight.to_numpy()[indices].sum(axis=1)
        for name, comparator in comparisons:
            delta = weeks[name] - weeks[comparator]
            ci = np.quantile(
                100 * delta.to_numpy()[indices].sum(axis=1) / denom, [0.025, 0.975]
            )
            rows.append(
                dict(
                    scope=scope,
                    comparison=f"{name} minus {comparator}",
                    weeks=len(weeks),
                    difference_pp=100 * delta.sum() / weights.sum(),
                    lower_pp=ci[0],
                    upper_pp=ci[1],
                )
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    data = pd.read_csv(ROOT / "daily.csv", dtype={"date": str})
    data["date"] = pd.to_datetime(data.date, format="%Y%m%d")
    result = intervals(data)
    result.to_csv(ROOT / "weekly_intervals.csv", index=False)
    print(result.to_string(index=False))
