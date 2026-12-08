"""Candidate geographic aggregator for upstream review, using additive contributions.

Input is a proposed normalized contract, NOT an existing upstream export format.
The upstream map extension must preserve geography before its current global sums.
"""
import numpy as np
import pandas as pd

COUNTS = ["observed_pcr_area", "observed_pcr_area_in_forecast_pcr",
          "adsb_dist", "adsb_dist_in_forecast_pcr"]


def aggregate_spatial(df: pd.DataFrame, bin_degrees: int = 5, min_days: int = 10) -> pd.DataFrame:
    required = {"record_id", "time", "latitude", "longitude", "flight_level", "forecast", "threshold", "cloud_condition", *COUNTS}
    if required - set(df):
        raise ValueError(f"Missing columns: {sorted(required-set(df))}")
    if bin_degrees <= 0 or 180 % bin_degrees or min_days < 1:
        raise ValueError("bin_degrees must divide 180; min_days must be positive")
    d = df.copy()
    if d.empty or d[list(required)].isna().any().any():
        raise ValueError("Empty data or null fields; missing coverage is not zero")
    if d.duplicated(["record_id", "forecast", "threshold"]).any():
        raise ValueError("Duplicate forecast-observation contribution")
    # Require explicit timezone offset; pandas must not silently assume UTC.
    if not d.time.astype(str).str.contains(r"(?:Z|[+-]\d{2}:\d{2})$", regex=True).all():
        raise ValueError("All timestamps need Z or an explicit UTC offset")
    d["time"] = pd.to_datetime(d.time, utc=True, errors="raise")
    for c in ["latitude", "longitude", "flight_level", "threshold", *COUNTS]:
        d[c] = pd.to_numeric(d[c], errors="raise")
        if not np.isfinite(d[c]).all():
            raise ValueError(f"Non-finite {c}")
    if not d.latitude.between(-90, 90).all() or not d.longitude.between(-180, 180).all():
        raise ValueError("Invalid coordinates")
    if (d[COUNTS] < 0).any().any():
        raise ValueError("Negative contribution")
    for hit, total in [(COUNTS[1], COUNTS[0]), (COUNTS[3], COUNTS[2])]:
        if (d[hit] > d[total]).any():
            raise ValueError("Numerator exceeds denominator")
    d["longitude"] = (d.longitude + 180) % 360 - 180
    d["lon_bin"] = np.floor((d.longitude + 180) / bin_degrees) * bin_degrees - 180
    d["lat_bin"] = np.minimum(np.floor((d.latitude + 90) / bin_degrees) * bin_degrees - 90, 90-bin_degrees)
    d["day"] = d.time.dt.strftime("%Y-%m-%d")
    keys = ["forecast", "threshold", "cloud_condition", "lat_bin", "lon_bin"]
    g = d.groupby(keys, dropna=False)
    out = g[COUNTS].sum()
    out["records"] = g.size()
    # Coverage counts separately for the observation numerator's population and ADS-B population.
    for column, label in [("observed_pcr_area", "observation_days"), ("adsb_dist", "traffic_days")]:
        counts = d.loc[d[column] > 0].groupby(keys)["day"].nunique()
        out[label] = counts.reindex(out.index, fill_value=0)
    out["hit_rate"] = out[COUNTS[1]] / out[COUNTS[0]].replace(0, np.nan)
    out["exposure_share"] = out[COUNTS[3]] / out[COUNTS[2]].replace(0, np.nan)
    out["sufficient_coverage"] = (out.observation_days >= min_days) & (out.traffic_days >= min_days)
    out["display_hit_rate"] = out.hit_rate.where(out.sufficient_coverage)
    return out.reset_index()
