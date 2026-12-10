"""Paired 2024 operating points. Cost and labels are excluded from training and prediction."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from evaluate_lead import operating_point, summarize, weights

from replay import logit

ROOT = Path("plume3d")


def predict(hour):
    baseline = Path("feature_tests/fits/cloud_ice.joblib")
    if not baseline.exists():
        baseline = Path("reference/fits/cloud_ice.joblib")
    models = {
        "cloud_ice": joblib.load(baseline),
        **{m: joblib.load(ROOT / (m + ".joblib")) for m in ("flat", "moving")},
    }
    parts = []
    if hour == 21:
        manifest = pd.read_csv(ROOT / "spring_manifest.csv", dtype={"date": str})
        sources = [
            "adsb",
            "contrailwatch",
            "google-adsb-contrailwatch-region",
            "google-contrailwatch-contrailwatch-region",
        ]
        allowed = set(manifest.loc[manifest[sources].all(axis=1), "date"])
    for path in sorted((ROOT / f"cells{hour}").glob("*.parquet")):
        if hour == 21 and path.stem not in allowed:
            continue
        d = pd.read_parquet(path)
        if hour == 18:
            orig = pd.read_parquet(Path("feature_tests/test_cells") / path.name)
            assert d[["lat", "lng"]].equals(orig[["lat", "lng"]])
            d = orig.join(d.drop(columns=["lat", "lng"]))
        z = d[weights].copy()
        z["date"] = path.stem
        z["dp"] = d.max_pressure_change_hpa
        for name, (cols, tree, cal) in models.items():
            z[name] = cal.predict_proba(logit(tree.predict_proba(d[cols])[:, 1]))[:, 1]
        parts.append(z)
    out = pd.concat(parts, ignore_index=True)
    if hour == 18:
        assert out.date.nunique() == 363 and len(out) == 2947246
    else:
        assert set(out.date) == allowed
    return out


def google(frame, hour, budget):
    blocks = []
    check = frame.groupby("date")[weights].sum()
    snapshot = ROOT / f"provider_{hour}.parquet"
    if snapshot.exists():
        cached = pd.read_parquet(snapshot)
    else:
        base = Path("cb2024/cache/bench") if hour == 18 else ROOT / "cache/spring"
        ext = ".pq" if hour == 18 else ".parquet"
        curves = []
        for key in sorted(frame.date.unique()):

            def read(source, cols):
                path = base / f"google-{source}-contrailwatch-region" / (key + ext)
                return pd.read_parquet(
                    path,
                    columns=["time", "probability_threshold", *cols],
                    filters=[("flight_level", "=", 340)],
                )

            a = read("adsb", ["adsb_dist", "adsb_dist_in_forecast_pcr"])
            b = read(
                "contrailwatch",
                ["observed_pcr_area", "observed_pcr_area_in_forecast_pcr"],
            )
            curve = a.merge(
                b, on=["time", "probability_threshold"], validate="one_to_one"
            )
            assert (
                len(curve)
                and pd.to_datetime(curve.time, utc=True)
                .eq(pd.Timestamp(key, tz="UTC") + pd.Timedelta(hours=hour))
                .all()
            )
            curves.append(curve.drop(columns="time").assign(date=key))
        cached = pd.concat(curves, ignore_index=True)
        cached.to_parquet(snapshot, index=False, compression="zstd")
    by_date = cached.groupby("date")
    for key, row in check.iterrows():
        d = by_date.get_group(key)
        assert np.allclose(d.adsb_dist / 1000, row.traffic_km)
        assert np.allclose(
            d.observed_pcr_area, 772825036.00722 * row.positive_cell_area_weight
        )
        blocks.append(d.drop(columns="date"))
    agg = pd.concat(blocks).groupby("probability_threshold").sum()
    agg["cost"] = agg.adsb_dist_in_forecast_pcr / agg.adsb_dist
    agg = agg.sort_values("cost")
    assert agg.cost.min() <= budget <= agg.cost.max()
    return float(
        np.interp(
            budget,
            agg.cost,
            agg.observed_pcr_area_in_forecast_pcr / agg.observed_pcr_area,
        )
    )


def score(frame, hour, scope, budget):
    result = []
    perday = []
    for name in ["cloud_ice", "flat", "moving"]:
        z = frame[["date", *weights, name]].rename(columns={name: "score"})
        op = operating_point(z, budget)
        stats = summarize(z, *op)
        assert np.isclose(stats["traffic_share"], budget)
        result.append(dict(scope=scope, model=name, dates=z.date.nunique(), **stats))
        for day, part in z.groupby("date"):
            perday.append(
                dict(
                    scope=scope,
                    model=name,
                    date=day,
                    area_weight=part.positive_cell_area_weight.sum(),
                    **summarize(part, *op),
                )
            )
    result.append(
        dict(
            scope=scope,
            model="Google",
            dates=frame.date.nunique(),
            area_capture=google(frame, hour, budget),
            traffic_share=budget,
        )
    )
    return result, perday


if __name__ == "__main__":
    all18 = predict(18)
    prior = Path("feature_tests/daily.csv")
    if not prior.exists():
        prior = Path("reference/daily.csv")
    old = pd.read_csv(prior, dtype={"date": str}).query("variant=='cloud_ice'")
    spring = old.date.str[4:6].isin(["03", "04", "05"])
    budget = old.loc[spring, "flagged_km"].sum() / old.loc[spring, "traffic_km"].sum()
    result, daily = score(all18, 18, "annual_18UTC", 0.10)
    assert np.isclose(result[0]["area_capture"], 0.6017048382955194, atol=1e-10, rtol=0)
    assert np.isclose(
        result[-1]["area_capture"], 0.6573266858167893, atol=1e-10, rtol=0
    )
    mask = all18.date.str[4:6].isin(["03", "04", "05"])
    s, t = score(all18.loc[mask], 18, "spring_18UTC", budget)
    result.extend(s)
    daily.extend(t)
    assert np.isclose(
        100 * (s[-1]["area_capture"] - s[0]["area_capture"]),
        5.270854,
        atol=1e-5,
        rtol=0,
    )
    motion = {"annual_18UTC": all18.dp.quantile([0.5, 0.9, 0.99, 1.0]).to_dict()}
    del all18
    later = predict(21)
    s, t = score(later, 21, "spring_21UTC", 0.10)
    result.extend(s)
    daily.extend(t)
    motion["spring_21UTC"] = later.dp.quantile([0.5, 0.9, 0.99, 1.0]).to_dict()
    pd.DataFrame(motion).rename_axis("quantile").to_csv(
        ROOT / "pressure_displacement_hpa.csv"
    )
    table = pd.DataFrame(result)
    table.to_csv(ROOT / "scores.csv", index=False)
    pd.DataFrame(daily).to_csv(ROOT / "daily.csv", index=False)
    print(
        table[
            ["scope", "model", "dates", "traffic_share", "area_capture", "km_capture"]
        ].to_string(index=False),
        flush=True,
    )
