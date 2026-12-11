"""Validate source coverage, detector attribution controls and reporting totals."""

import hashlib

import netCDF4
import numpy as np
import pandas as pd
from acquire import ages, bands, cache, days
from geometry import grid, nx, ny
from model import out


def solar_elevation(day, hour, lon, lat):
    # NOAA fractional year approximation, UTC. Only used to verify daylight.
    doy = pd.Timestamp(day).dayofyear
    gamma = 2 * np.pi / 366 * (doy - 1 + (hour - 12) / 24)
    eqtime = 229.18 * (
        0.000075
        + 0.001868 * np.cos(gamma)
        - 0.032077 * np.sin(gamma)
        - 0.014615 * np.cos(2 * gamma)
        - 0.040849 * np.sin(2 * gamma)
    )
    dec = (
        0.006918
        - 0.399912 * np.cos(gamma)
        + 0.070257 * np.sin(gamma)
        - 0.006758 * np.cos(2 * gamma)
        + 0.000907 * np.sin(2 * gamma)
        - 0.002697 * np.cos(3 * gamma)
        + 0.00148 * np.sin(3 * gamma)
    )
    hour_angle = np.deg2rad(hour * 15 + eqtime / 4 + lon - 180)
    rad = np.deg2rad(lat)
    return np.rad2deg(
        np.arcsin(
            np.sin(rad) * np.sin(dec) + np.cos(rad) * np.cos(dec) * np.cos(hour_angle)
        )
    )


def sources():
    rows = []
    yy, xx = np.mgrid[-ny:ny:10, -nx:nx:10]
    lon, lat = grid(xx, yy, inverse=True)
    for day in days:
        folder = cache / day
        if not all((folder / f"mask{a}.npy").exists() for a in ages):
            continue
        for age in ages:
            file = folder / f"mask{age}.npy"
            if not file.exists():
                continue
            mask = np.load(file)
            elevation = solar_elevation(day, 18 + (age + 7.6) / 60, lon, lat)
            assert elevation.min() > 0 and mask.shape == (ny, nx)
            row = {
                "date": day,
                "nominal_age": age,
                "min_sun_deg": elevation.min(),
                "pixels_015": (mask >= 39).sum(),
                "pixels_050": (mask >= 128).sum(),
                "mask_sha256": hashlib.sha256(mask.tobytes()).hexdigest(),
            }
            for band in bands:
                src = folder / f"{age}_{band}.nc"
                row[f"band{band}"] = src.with_suffix(".txt").read_text().split("/")[-1]
                with netCDF4.Dataset(src) as f:
                    mid = (
                        pd.Timestamp(f.time_coverage_start)
                        + (
                            pd.Timestamp(f.time_coverage_end)
                            - pd.Timestamp(f.time_coverage_start)
                        )
                        / 2
                    )
                    planned = pd.Timestamp(day, tz="UTC") + pd.Timedelta(
                        hours=18, minutes=age + 7.6
                    )
                    assert abs((mid - planned).total_seconds()) < 30
                    assert f.platform_ID == "G16"
            rows.append(row)
    pd.DataFrame(rows).to_csv(out / "scans.csv", index=False, float_format="%.2f")


def controls(df):
    daily = []
    for metric in [
        "area_h",
        "repeat_h",
        "first_repeat_h",
        "initial_count",
        "continuous70",
    ]:
        data = df.groupby("date")[[metric, "left_" + metric, "right_" + metric]].sum()
        data.columns = ["actual", "left", "right"]
        data["metric"] = metric
        daily.append(data.reset_index())
    daily = pd.concat(daily)
    daily.to_csv(out / "controls_by_day.csv", index=False)
    rows = []
    for metric, subset in daily.groupby("metric"):
        x = subset.actual.to_numpy()
        y = (subset.left.to_numpy() + subset.right.to_numpy()) / 2
        n = len(x)
        weights = np.random.default_rng(541).multinomial(n, np.full(n, 1 / n), 5000)
        delta = weights @ (x - y)
        left_out = (x - y).sum() - (x - y)
        rows.append(
            {
                "metric": metric,
                "actual": x.sum(),
                "control": y.sum(),
                "ratio": x.sum() / y.sum() if y.sum() else np.nan,
                "difference": (x - y).sum(),
                "lo": np.quantile(delta, 0.025),
                "hi": np.quantile(delta, 0.975),
                "leave_one_day_out_min": left_out.min(),
                "top_three_share": np.sort(x)[-3:].sum() / x.sum(),
            }
        )
    print(pd.DataFrame(rows).to_string(index=False))
    pd.DataFrame(rows).to_csv(out / "controls.csv", index=False, float_format="%.5f")


def verify(df):
    assert df.date.nunique() == 35 and set(days) - set(df.date) == {"20240321"}
    assert not df.duplicated(["date", "track", "minute"]).any()
    assert df.km.between(8, 21).all()
    assert df.loc[df.pre, "area_h"].eq(0).all()
    assert (df.early_repeat <= df.repeat_h).all() and (df.repeat_h <= df.area_h).all()
    report = pd.read_csv(out / "scores.csv")
    assert np.allclose(report.flagged / report.km, 0.10)
    table = pd.read_csv(out / "pooled_intervals.csv")
    for row in table.itertuples():
        target = report[
            (report["sample"] == row.sample)
            & (report.model == row.model)
            & (report.budget == "pooled")
        ].iloc[0]
        assert np.isclose(target[row.target], row.capture, atol=0.0001)
    assert np.isclose(
        df[["a20", "a40", "a60", "a90", "a120"]].values.sum(axis=0)
        @ np.array([10, 20, 25, 30, 15])
        / 60,
        df.area_h.sum(),
    )
    scans = pd.read_csv(out / "scans.csv")
    assert len(scans[scans.date.astype(str).isin(df.date)]) == 210
    print(
        len(df),
        df.groupby("date").track.nunique().sum(),
        df.km.sum(),
        df.area_h.gt(0).sum(),
        df.repeat_h.gt(0).sum(),
        df.early_repeat.gt(0).sum(),
        scans.min_sun_deg.min(),
    )


if __name__ == "__main__":
    predictions = pd.read_parquet("predictions.parquet")
    sources()
    controls(predictions)
    verify(predictions)
