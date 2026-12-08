"""Read and summarize published aggregate ContrailBench data without changing metrics."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

METRICS = ("penalty", "iagos_hit_rate", "gruan_hit_rate", "contrailwatch_hit_rate")
KEYS = ["region", "season", "forecast"]


def load_benchmarks(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = set(KEYS + ["horizontal_buffer", "probability_threshold"] + list(METRICS))
    required |= {f"{m}_{s}" for m in METRICS for s in ("lo", "hi")}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    if df.empty or df[KEYS].isna().any().any():
        raise ValueError("Empty input or missing grouping metadata")
    if not set(df.region) <= {"global", "conus"}:
        raise ValueError("Unsupported region")
    if not set(df.forecast) <= {"google", "contrails-org"}:
        raise ValueError("Unsupported forecast")
    if not set(df.season) <= {"annual", "winter", "spring", "summer", "autumn"}:
        raise ValueError("Unsupported season")
    for m in METRICS:
        for c in (m, m + "_lo", m + "_hi"):
            df[c] = pd.to_numeric(df[c], errors="raise")
            v = df[c].dropna()
            if not np.isfinite(v).all() or not v.between(0, 1).all():
                raise ValueError(f"{c} must be finite fractions in [0, 1]")
        fields = df[[m, m + "_lo", m + "_hi"]]
        if ((fields.notna().sum(axis=1) != 0) & (fields.notna().sum(axis=1) != 3)).any():
            raise ValueError(f"Incomplete interval for {m}")
        valid = df[m].notna()
        if ((df.loc[valid, m + "_lo"] > df.loc[valid, m]) |
            (df.loc[valid, m + "_hi"] < df.loc[valid, m])).any():
            raise ValueError(f"Invalid interval for {m}")
    if df.penalty.isna().any() or df.iagos_hit_rate.isna().any() or df.gruan_hit_rate.isna().any():
        raise ValueError("Required benchmark metric is missing")
    for forecast, column in (("google", "probability_threshold"), ("contrails-org", "horizontal_buffer")):
        ix = df.forecast.eq(forecast)
        values = pd.to_numeric(df.loc[ix, column], errors="raise")
        if values.isna().any() or not np.isfinite(values).all() or (values < 0).any():
            raise ValueError("Invalid forecast control")
        if forecast == "google" and (values > 1).any():
            raise ValueError("Probability threshold exceeds one")
        if df.loc[ix].duplicated(KEYS + [column]).any():
            raise ValueError("Duplicate benchmark operating point")
    return df


def select_under_budget(df: pd.DataFrame, budget: float = 0.10) -> pd.DataFrame:
    """Choose largest *reported* exposure share <= cap; never interpolate or extrapolate.

    The cap limits an exposure proxy, not fuel, money, actual detours, or a confidence bound.
    """
    if not np.isfinite(budget) or not 0 <= budget <= 1:
        raise ValueError("budget must be a finite fraction in [0, 1]")
    eligible = df.loc[df.penalty <= budget].sort_values(KEYS + ["penalty"])
    return eligible.groupby(KEYS, sort=True, as_index=False).tail(1).reset_index(drop=True)


def _table(df: pd.DataFrame) -> str:
    lines = ["| Region | Period | Forecast | Flight-distance exposure | IAGOS hit rate | GRUAN hit rate | ContrailWatch hit rate |",
             "|---|---|---|---:|---:|---:|---:|"]
    for _, r in df.iterrows():
        cells = [str(r[k]) for k in KEYS]
        for m in METRICS:
            cells.append("Not available" if pd.isna(r[m]) else
                         f"{r[m]:.1%} ({r[m+'_lo']:.1%}–{r[m+'_hi']:.1%})")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def create_report(source: str | Path, output: str | Path, budget: float = .10) -> Path:
    source, out = Path(source), Path(output)
    out.mkdir(parents=True, exist_ok=True)
    df = load_benchmarks(source)
    chosen = select_under_budget(df, budget)
    chosen.to_csv(out / "selected_operating_points.csv", index=False)
    missing = sorted(set(map(tuple, df[KEYS].drop_duplicates().values)) -
                     set(map(tuple, chosen[KEYS].values)))
    manifest = {"input_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "input_rows": len(df), "cap": budget, "groups_without_point_under_cap": missing,
                "data_kind": "published_aggregate_real_data", "observation_year": 2024,
                "new_bootstrap_performed": False}
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), constrained_layout=True)
    colors = {"google": "#1464a5", "contrails-org": "#d36b27"}
    for ax, region, metric, title in zip(axes, ["global", "global", "conus"],
            ["iagos_hit_rate", "gruan_hit_rate", "contrailwatch_hit_rate"],
            ["Global • IAGOS", "Global • GRUAN", "CONUS • ContrailWatch"]):
        for forecast, group in df[(df.region == region) & (df.season == "annual")].groupby("forecast"):
            g = group.sort_values("penalty")
            ax.plot(g.penalty, g[metric], marker="o", ms=3, color=colors[forecast], label=forecast)
            ax.fill_between(g.penalty, g[metric+"_lo"], g[metric+"_hi"], color=colors[forecast], alpha=.12)
        ax.axvline(budget, color="#555555", lw=1, ls="--")
        ax.set(title=title, xlabel="Flight distance inside forecast risk regions", ylim=(0, 1))
        ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(alpha=.18); ax.legend(fontsize=8, loc="lower right")
    axes[0].set_ylabel("Observed persistent-region hit rate")
    fig.suptitle("Published 2024 forecast tradeoffs — exposure is not extra fuel", fontsize=14)
    fig.savefig(out / "benchmark_tradeoffs.png", dpi=180); plt.close(fig)
    annual = chosen[chosen.season == "annual"]
    seasonal = chosen[(chosen.region == "global") & (chosen.season != "annual")]
    body = f"""# What the published contrail benchmarks tell us

Research note prepared December 4, 2026. These are **real published aggregate results for 2024**, not a live sky report and not a new replication of raw satellite processing.

## The useful finding

Forecast assessment depends on the observation source and the amount of airspace/traffic flagged. At the example 10% exposure cap, Google's CONUS point catches a larger share of satellite-observed persistent regions, while the other forecast's selected point has higher IAGOS and GRUAN hit rates. The selected exposure shares differ, and uncertainty and sampling differ too. This does not establish an overall winner or a climate-benefit ranking.

## Definitions that prevent misleading conclusions

- Hit rate is observed persistent-contrail-region area inside forecast regions divided by total observed persistent-region area, following the upstream observation preprocessing. It is not precision, all-weather accuracy, or the percentage of warming eliminated.
- The column named `penalty` is flight distance inside forecast regions divided by total sampled flight distance. It is an operational exposure proxy. It is **not** incremental fuel, extra route distance, operating cost, or the share of flights actually rerouted.
- The two forecast controls differ: Google probability thresholds versus Contrails.org horizontal buffers. Compare their tradeoff curves, not the raw control values.
- CONUS denotes the upstream box 134°W–63°W and 20°N–50°N; global observation networks are not spatially uniform. ContrailWatch is absent from the global result, not zero.

![Published tradeoff curves](benchmark_tradeoffs.png)

## Annual points under a {budget:.0%} exposure cap

Each row is the largest published exposure share at or below the chosen cap. No interpolation, extrapolation, or re-optimization of the science model was performed. Parentheses retain upstream 95% confidence intervals; selection is based on the point estimate, not its upper confidence limit.

{_table(annual)}

## Seasonal points under the same cap

These describe seasonal forecast performance, not the total amount of seasonal contrail warming. For example, a high summer hit rate does not mean summer causes the most warming. Seasons are inherited from the upstream global benchmark; they should not be interpreted as locally defined hemispheric seasons.

{_table(seasonal)}

## What this supports doing next

The next useful analysis is geographic: retain latitude/longitude when calculating hit-area and flight-distance contributions, aggregate by map cell, display the exposure tradeoff, and mask poorly sampled cells. The published CSV already sums away this geography, so it cannot be used to reconstruct the requested map. Cloud-condition analysis similarly needs an independently defined background-cloud field.

Use day-cluster bootstrap intervals, matching the upstream temporal resampling approach, and add sensitivity to coarser blocks if weather persistence demands it. Adjacent cells and samples from the same weather system are not independent trials. The small synthetic fixture in this project checks arithmetic and aggregation only.

## Reproduction and provenance

Input: {len(df)} rows from ContrailBench v1 at commit `8d66e0b5ba9a95a672e9bb75af0173daac79ad57`. The report reproduces the released aggregate CSV and preserves its intervals. It does not re-run the upstream 10,000-resample bootstrap. The run manifest records the SHA-256 of the input. Groups with no point below the cap: {missing or 'none'}.

Sources: [upstream CSV](https://github.com/contrailcirrus/contrail-bench/blob/8d66e0b5ba9a95a672e9bb75af0173daac79ad57/reports/v1/benchmarks.csv), [analysis notebook](https://github.com/contrailcirrus/contrail-bench/blob/8d66e0b5ba9a95a672e9bb75af0173daac79ad57/reports/v1/analysis.ipynb), [published report](https://bench.contrails.org/reports/v1/v1.html).
"""
    if budget != .10:
        body = body.replace("At the example 10% exposure cap, Google's CONUS point catches a larger share of satellite-observed persistent regions, while the other forecast's selected point has higher IAGOS and GRUAN hit rates.", "Compare each metric at the selected cap using the tables below; a ranking at one cap need not hold at another.")
    p = out / "Benchmark_Trends_Report.md"
    p.write_text(body, encoding="utf-8")
    return p
