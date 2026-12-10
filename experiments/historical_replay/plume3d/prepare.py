"""Align flat and three-dimensional weather paths to shared training and evaluation rows."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from pycontrails.physics import units
from scipy.interpolate import RegularGridInterpolator

from plume3d.trajectory import pair
from replay import add_clock

ROOT = Path("plume3d")
OLD = Path("feature_tests/cache/train")


def save_frame(frame, dest):
    dest.parent.mkdir(exist_ok=True, parents=True)
    tmp = dest.with_suffix(".tmp.parquet")
    frame.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(dest)


def train():
    rows = pd.read_parquet(
        "full28/matched.parquet",
        columns=["timestamp", "lat", "lng", "altitude", "window"],
    )
    groups = rows.groupby(
        pd.to_datetime(rows.timestamp, unit="s", utc=True).dt.round("3h")
    ).indices
    plan = pd.read_csv("full28/weather_manifest.csv", parse_dates=["cycle", "valid"])
    data = pd.DataFrame(index=rows.index)
    for r in plan.itertuples(index=False):
        ids = groups[r.valid]
        g = rows.iloc[ids]
        pref = f"{r.cycle:%Y%m%d%H}_"
        n = OLD / (pref + f"{r.lead_h:03}.npz")
        end = pref + f"{r.lead_h + 3:03}.npz"
        nextfile = ROOT / "cache/train" / end
        if not nextfile.exists():
            nextfile = OLD / end
        with np.load(n) as a, np.load(nextfile) as b:
            assert (
                pd.Timestamp(str(a["cycle"]))
                == pd.Timestamp(str(b["cycle"]))
                == r.cycle
            )
            assert pd.Timestamp(str(b["valid"])) - pd.Timestamp(
                str(a["valid"])
            ) == pd.Timedelta(hours=3)
            vals, dp = pair(
                a,
                b,
                g.lat.to_numpy(),
                g.lng.to_numpy(),
                units.m_to_pl(g.altitude.to_numpy()),
            )
        for k, v in vals.items():
            data.loc[ids, k] = v
    ref = pd.read_parquet(
        "feature_tests/training_features.parquet",
        columns=[
            "timestamp",
            "lat",
            "lng",
            "altitude",
            "path_mean_rh",
            "path_end_rh",
            "ice",
        ],
    )
    assert rows[["timestamp", "lat", "lng", "altitude"]].equals(
        ref[["timestamp", "lat", "lng", "altitude"]]
    )
    for word in ("mean", "end"):
        np.testing.assert_allclose(
            data["flat_" + word + "_rh"], ref["path_" + word + "_rh"], atol=1e-8
        )
    assert data.flat_mean_ice.notna().equals(ref.ice.notna())
    assert data.moving_mean_ice.notna().equals(
        ref.ice.notna() & data.moving_mean_rh.notna()
    )
    print("Incomplete moving paths:", int(data.moving_mean_rh.isna().sum()), flush=True)
    keys = ["timestamp", "lat", "lng", "altitude"]
    save_frame(rows[keys].join(data), ROOT / "train_features.parquet")
    print(
        len(rows),
        "training rows;",
        data.moving_mean_ice.count(),
        "with ice",
        flush=True,
    )


def build_cells(spec):
    hour, key = spec
    dest = ROOT / f"cells{hour}" / (key + ".parquet")
    if dest.exists():
        return
    folder = ROOT / "cache" / ("spring" if hour == 21 else "test")
    with (
        np.load(folder / f"{key}_{hour}.npz") as a,
        np.load(folder / f"{key}_{hour + 3}.npz") as b,
    ):
        day = pd.Timestamp(key, tz="UTC")
        target = day + pd.Timedelta(hours=hour)
        cut = target - pd.Timedelta(minutes=10)
        assert int(a["cycle"]) == int(b["cycle"])
        assert max(pd.Timestamp(str(z["archive_time"])) for z in (a, b)) <= cut
        if hour == 18:
            frame = pd.read_parquet(
                Path("feature_tests/test_cells") / (key + ".parquet")
            )
        else:

            def grid(name):
                z = pd.read_parquet(folder / name / (key + ".parquet"))
                return z[z.latitude.between(20, 50) & z.longitude.between(-134, -63)]

            raw = grid("adsb").merge(
                grid("contrailwatch"),
                on=["latitude", "longitude"],
                how="outer",
                validate="one_to_one",
            )
            xy = raw[["latitude", "longitude"]].to_numpy()
            frame = pd.DataFrame({"lat": xy[:, 0], "lng": xy[:, 1]})
            for k, field, level in [
                ("temp", "temp", 250),
                ("u", "u", 250),
                ("v", "v", 250),
                ("humidity", "rh", 250),
                ("ice", "ice", 250),
                ("coarse_above", "rh", 200),
                ("coarse_below", "rh", 300),
            ]:
                idx = np.flatnonzero(a["levels"] == level).item()
                frame[k] = RegularGridInterpolator((a["lat"], a["lon"]), a[field][idx])(
                    xy
                )
            frame["altitude"] = float(units.pl_to_m(250))
            add_clock(frame, pd.Series(target, index=frame.index))
            frame["traffic_km"] = raw.flight_distance.fillna(0).to_numpy() / 1000
            frame["attributed_km"] = (
                raw.attributed_flight_distance.fillna(0).to_numpy() / 1000
            )
            frame["positive_cell_area_weight"] = np.where(
                frame.attributed_km > 0, np.cos(np.deg2rad(frame.lat)), 0.0
            )
        y = frame.lat.to_numpy()
        x = frame.lng.to_numpy()
        vals, dp = pair(a, b, y, x, np.full(len(x), 250.0))
        if hour == 18:
            for word in ("mean", "end"):
                np.testing.assert_allclose(
                    vals["flat_" + word + "_rh"],
                    frame["path_" + word + "_rh"],
                    atol=1e-8,
                )
            # The original input grids and truth are kept separately in the prepared feature study.
            frame = frame[["lat", "lng"]].copy()
        for k, v in vals.items():
            frame[k] = v
        frame["max_pressure_change_hpa"] = dp
        save_frame(frame, dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=["train", "18", "21"])
    split = parser.parse_args().split
    if split == "train":
        train()
    else:
        hour = int(split)
        if hour == 18:
            days = pd.read_csv("feature_tests/test_availability.csv").date.str.replace(
                "-", ""
            )
        else:
            m = pd.read_csv(ROOT / "spring_manifest.csv", dtype={"date": str})
            days = m.loc[m.adsb & m.contrailwatch, "date"]
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(build_cells, [(hour, k) for k in days], chunksize=4))
        print("Prepared", len(days), "dates at hour", hour, flush=True)
