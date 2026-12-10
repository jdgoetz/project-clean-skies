"""Measure the annual area-capture gap after giving Clean Skies Google's daily traffic shares."""

from pathlib import Path
import numpy as np
import pandas as pd
from evaluate_lead import operating_point, summarize, weights
from plume3d.evaluate import predict

ROOT = Path("plume3d")


def interpolated_google(curves):
    """Use the same two published thresholds and the same blend on all dates."""
    fields = [
        "adsb_dist",
        "adsb_dist_in_forecast_pcr",
        "observed_pcr_area",
        "observed_pcr_area_in_forecast_pcr",
    ]
    annual = curves.groupby("probability_threshold")[fields].sum()
    fractions = (annual.adsb_dist_in_forecast_pcr / annual.adsb_dist).sort_values()
    upper = fractions.searchsorted(0.10)
    low, high = fractions.iloc[upper - 1], fractions.iloc[upper]
    mix = (0.10 - low) / (high - low)
    indexed = curves.set_index(["probability_threshold", "date"])[fields]
    a = indexed.loc[fractions.index[upper - 1]].sort_index()
    b = indexed.loc[fractions.index[upper]].sort_index()
    assert a.index.equals(b.index) and a.index.is_unique
    np.testing.assert_allclose(
        a[["adsb_dist", "observed_pcr_area"]], b[["adsb_dist", "observed_pcr_area"]]
    )
    daily = a * (1 - mix) + b * mix
    assert np.isclose(
        daily.adsb_dist_in_forecast_pcr.sum() / daily.adsb_dist.sum(), 0.10
    )
    return daily


def compare():
    google = interpolated_google(pd.read_parquet(ROOT / "provider_18.parquet"))
    predictions = predict(18)
    assert set(predictions.date) == set(google.index)
    cells = predictions[["date", "flat", *weights]].rename(columns={"flat": "score"})
    annual_op = operating_point(cells, 0.10)
    baseline = summarize(cells, *annual_op)["area_capture"]
    records = []
    for day, group in cells.groupby("date"):
        ref = google.loc[day]
        budget = ref.adsb_dist_in_forecast_pcr / ref.adsb_dist
        area = group.positive_cell_area_weight.sum()
        assert np.isclose(area * 772825036.00722, ref.observed_pcr_area)
        assert np.isclose(group.traffic_km.sum() * 1000, ref.adsb_dist)
        stats = summarize(group, *operating_point(group, budget))
        assert np.isclose(stats["traffic_share"], budget)
        records.append(
            (day, area, stats["area_capture"], ref.observed_pcr_area_in_forecast_pcr)
        )
    daily = pd.DataFrame(records, columns=["date", "area", "ours", "google_hit_area"])
    assert daily.loc[daily.area > 0, "ours"].notna().all()
    matched = (daily.area * daily.ours.fillna(0)).sum() / daily.area.sum()
    reference = daily.google_hit_area.sum() / google.observed_pcr_area.sum()
    np.testing.assert_allclose(
        [baseline, reference], [0.6153084206374103, 0.6573266858167893], rtol=1e-10
    )
    print(
        f"{len(daily)} dates. Clean Skies annual cutoff: {baseline:.8%}; daily-matched Clean Skies: {matched:.8%}; Google: {reference:.8%}"
    )
    print(
        f"Gap before {100 * (reference - baseline):.5f} pp, after {100 * (reference - matched):.5f} pp"
    )


if __name__ == "__main__":
    compare()
