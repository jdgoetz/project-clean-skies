"""Re-budget paired draws. Adapted from the 363-date replay compare.py."""

import numpy as np
import pandas as pd
from acquire import cache
from model import out


def bootstrap_model(cells, model, week_ids, counts, weights):
    # Search scores jointly for all draws. Each prefix sum represents a complete week.
    blocks = []
    for week, df in cells.groupby("week", sort=True):
        k = np.argsort(-df[model].to_numpy(), kind="stable")
        scores = -df[model].to_numpy()[k]
        cum = np.vstack(
            [np.zeros(len(weights)), np.cumsum(df[weights].to_numpy()[k], axis=0)]
        )
        blocks.append((scores, cum))
    assert list(week_ids) == sorted(cells.week.unique())
    denom = counts @ np.stack([c[-1] for _, c in blocks])
    target = denom[:, 0] * 0.1
    unique = np.unique(-cells[model].to_numpy())
    lo = np.zeros(len(counts), dtype=int)
    hi = np.full(len(counts), len(unique) - 1, dtype=int)
    while np.any(lo < hi):
        mid = (lo + hi) // 2
        s = unique[mid]
        traffic = np.zeros(len(s))
        for j, (a, c) in enumerate(blocks):
            idx = np.searchsorted(a, s, "right")
            traffic += counts[:, j] * c[idx, 0]
        low = traffic < target
        lo = np.where(low, mid + 1, lo)
        hi = np.where(low, hi, mid)
    s = unique[lo]
    before = np.zeros((len(s), len(weights)))
    tie = before.copy()
    for j, (a, c) in enumerate(blocks):
        i = np.searchsorted(a, s, "left")
        k = np.searchsorted(a, s, "right")
        before += counts[:, j, None] * c[i]
        tie += counts[:, j, None] * (c[k] - c[i])
    edge = np.divide(
        target - before[:, 0], tie[:, 0], out=np.zeros(len(s)), where=tie[:, 0] > 0
    )
    assert np.all((edge >= -1e-5) & (edge <= 1 + 1e-5))
    ratio = (before + np.clip(edge, 0, 1)[:, None] * tie) / np.where(
        denom > 0, denom, np.nan
    )
    assert np.allclose(ratio[:, 0], 0.1)
    return ratio


def compare(df, weights, pairs, scope):
    rng = np.random.default_rng(4120)
    ids = sorted(df.week.unique())
    n = len(ids)
    draws = rng.multinomial(n, np.full(n, 1 / n), size=4000)
    draws = np.vstack([np.ones(n, dtype=int), draws])
    results = {}
    for model in sorted({x for pair in pairs for x in pair}):
        if scope == "formation":
            df[model] = np.load(cache / f"pred_{model}.npy")
        results[model] = 100 * bootstrap_model(df, model, ids, draws, weights)
        if scope == "formation":
            del df[model]
    rows = []
    for a, b in pairs:
        for i, target in enumerate(weights[1:], 1):
            diff = results[a][:, i] - results[b][:, i]
            lo, hi = np.nanquantile(diff[1:], [0.025, 0.975])
            rows.append(
                {
                    "sample": scope,
                    "model": a,
                    "reference": b,
                    "target": target,
                    "capture": results[a][0, i],
                    "reference_capture": results[b][0, i],
                    "delta_pp": diff[0],
                    "lo": lo,
                    "hi": hi,
                    "valid_draws": np.isfinite(diff[1:]).sum(),
                }
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import sys

    if "annual" in sys.argv:
        df = pd.read_parquet(cache / "annual.pq")
        pairs = [
            (model, ref)
            for model in ["margin", "rhi", "margin+rhi"]
            for ref in ["upwind", "refit"]
        ]
        table = compare(
            df,
            ["traffic_km", "positive_cell_area_weight", "attributed_km"],
            pairs,
            "formation",
        )
        table.to_csv(out / "formation_intervals.csv", index=False, float_format="%.5f")
    else:
        df = pd.read_parquet("predictions.parquet")
        df["week"] = df.date  # The pilot resamples individual dates.
        pairs = [
            ("weibull", "first_area"),
            ("weibull", "detect_full"),
            ("area_full", "detect_full"),
            ("area_full", "area_weather"),
            ("area_margin", "area_weather"),
            ("area_altitude", "area_weather"),
            ("repeat_full", "detect_full"),
            ("early_full", "detect_full"),
        ]
        metrics = [
            "km",
            "area_h",
            "repeat_h",
            "early_repeat",
            "strict_area_h",
            "control",
        ]
        tables = [compare(df, metrics, pairs, "all")]
        for label, window, gap in [("near340", 1000, 20), ("level340", 500, 18)]:
            sample = df.loc[((df.feet - 34000).abs() <= window) & (df.gap <= gap)]
            extra = [
                (name, ref)
                for name in ["area_full", "repeat_full", "detect_full", "weibull"]
                for ref in ["upwind", "base"]
            ]
            tables.append(compare(sample, metrics, pairs + extra, label))
        pd.concat(tables).to_csv(
            out / "pooled_intervals.csv", index=False, float_format="%.5f"
        )
