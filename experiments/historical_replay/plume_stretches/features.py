"""Extract humidity extremes and uninterrupted runs from the original fixed-pressure path."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from plume3d.prepare import save_frame
from plume3d.trajectory import Grid, follow
from pycontrails.physics import units

ROOT = Path("plume_stretches")
PLUME = Path("plume3d")
HISTORICAL_WEATHER = Path("feature_tests/cache/train")
FEATURES = ["minimum_rh", "near_saturated_minutes", "saturated_minutes"]


def longest_run(samples, threshold):
    """Duration proxy: each successive qualifying forecast sample represents ten minutes."""
    streak = np.zeros(samples.shape[1], dtype=np.int16)
    longest = np.zeros_like(streak)
    for values in samples:
        streak = np.where(values >= threshold - 1e-8, streak + 10, 0)
        longest = np.maximum(longest, streak)
    return longest


def features(initial, future, points, pressures):
    values, _ = follow(
        Grid(initial),
        Grid(future),
        points.lat.to_numpy(),
        points.lng.to_numpy(),
        pressures,
        False,
        include_rh_samples=True,
    )
    samples = values["rh_samples"]
    assert samples.shape == (12, len(points)) and np.isfinite(samples).all()
    np.testing.assert_allclose(
        samples.mean(axis=0), points.flat_mean_rh, rtol=0, atol=1e-8
    )
    np.testing.assert_allclose(samples[-1], points.flat_end_rh, rtol=0, atol=1e-8)
    assert samples.max() < 100.00001
    return pd.DataFrame(
        {
            FEATURES[0]: samples.min(axis=0),
            FEATURES[1]: longest_run(samples, 95.0),
            FEATURES[2]: longest_run(samples, 100.0),
        },
        index=points.index,
    )


def prepare_training():
    keys = ["timestamp", "lat", "lng", "altitude"]
    path = pd.read_parquet(
        PLUME / "train_features.parquet", columns=keys + ["flat_mean_rh", "flat_end_rh"]
    )
    when = pd.to_datetime(path.timestamp, unit="s", utc=True).dt.round("3h")
    manifest = pd.read_csv(
        "full28/weather_manifest.csv", parse_dates=["cycle", "valid"]
    )
    frames = []
    by_time = path.groupby(when)
    for run in manifest.itertuples(index=False):
        group = by_time.get_group(run.valid)
        prefix = f"{run.cycle:%Y%m%d%H}_"
        # Winds and RH for the final interval already exist in the original archives.
        with (
            np.load(HISTORICAL_WEATHER / (prefix + f"{run.lead_h:03}.npz")) as a,
            np.load(HISTORICAL_WEATHER / (prefix + f"{run.lead_h + 3:03}.npz")) as b,
        ):
            assert (
                pd.Timestamp(str(a["cycle"]))
                == pd.Timestamp(str(b["cycle"]))
                == run.cycle
            )
            assert pd.Timestamp(str(a["valid"])) == run.valid and pd.Timestamp(
                str(b["valid"])
            ) == run.valid + pd.Timedelta(hours=3)
            frames.append(
                features(a, b, group, units.m_to_pl(group.altitude.to_numpy()))
            )
    frame = pd.concat(frames).sort_index()
    assert frame.index.equals(path.index) and len(frame) == 1738307
    save_frame(path[keys].join(frame), ROOT / "train.parquet")
    print(
        "Training fractions with a nonzero run:",
        (frame[FEATURES[1:]] > 0).mean().to_dict(),
        flush=True,
    )


def prepare_day(spec):
    hour, path = spec
    out = ROOT / f"cells{hour}" / path.name
    key = path.stem
    frame = pd.read_parquet(path, columns=["lat", "lng", "flat_mean_rh", "flat_end_rh"])
    location = PLUME / "cache" / ("test" if hour == 18 else "spring")
    cutoff = pd.Timestamp(key, tz="UTC") + pd.Timedelta(hours=hour, minutes=-10)
    with (
        np.load(location / f"{key}_{hour}.npz") as a,
        np.load(location / f"{key}_{hour + 3}.npz") as b,
    ):
        assert int(a["cycle"]) == int(b["cycle"])
        assert max(pd.Timestamp(str(z["archive_time"])) for z in (a, b)) <= cutoff
        result = features(a, b, frame, np.full(len(frame), 250.0))
    save_frame(frame[["lat", "lng"]].join(result), out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["train", "test"])
    if parser.parse_args().split == "train":
        prepare_training()
    else:
        tasks = [
            (hour, p)
            for hour in (18, 21)
            for p in sorted((PLUME / f"cells{hour}").glob("*.parquet"))
        ]
        assert len(tasks) == 455
        with ProcessPoolExecutor(3) as pool:
            list(pool.map(prepare_day, tasks, chunksize=3))
        print("Prepared forecast hours:", len(tasks), flush=True)
