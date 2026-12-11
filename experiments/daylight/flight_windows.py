"""Decode the full six-hour flight window, with 60 minutes of preceding traffic."""

import gzip
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from acquire import get
from window_config import cache, east, grid, hour, hours, indices, north, south, west


def positions(day, index):
    folder = cache / day
    path = folder / f"positions{index}.pq"
    if path.exists():
        return pd.read_parquet(path)
    stamp = pd.Timestamp(day, tz="UTC") + pd.Timedelta(minutes=index * 30)
    url = f"https://globe.airplanes.live/globe_history/{stamp:%Y/%m/%d}/heatmap/{index % 48:02}.bin.ttf"
    if index == 36 and (folder / "adsb").exists():
        raw = (folder / "adsb").read_bytes()
    else:
        raw = get(url).content
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    a = np.frombuffer(raw, "<i4").reshape(-1, 4)
    markers = np.flatnonzero(a[:, 0] == 0xE7F7C9D)
    head = a[markers].view("<u4").astype("uint64")
    times = (head[:, 1] * 2**32 + head[:, 2]) / 1000
    assert len(times) > 2 and abs(times[0] - stamp.timestamp()) < 90
    assert np.all(np.diff(times) > 0)
    frames = []
    for j, k in enumerate(markers):
        if (times[j] + 15) % 60 >= 30:
            continue
        records = a[k + 1 : markers[j + 1] if j + 1 < len(markers) else len(a)]
        z = (records[:, 3] & 65535) * 25
        y, x = records[:, 1] / 1e6, records[:, 2] / 1e6
        keep = (
            (y > south)
            & (y < north)
            & (x > west)
            & (x < east)
            & (z >= 30100)
            & (z <= 38500)
        )
        frames.append(
            pd.DataFrame(
                {
                    "aircraft": records[keep, 0],
                    "lat": y[keep],
                    "lon": x[keep],
                    "feet": z[keep],
                    "time": times[j],
                }
            )
        )
    data = pd.concat(frames, ignore_index=True).drop_duplicates(["aircraft", "time"])
    assert len(data)
    data.to_parquet(path, index=False)
    return data


def legs(day):
    folder = cache / day
    folder.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(5) as pool:
        data = pd.concat(
            pool.map(lambda i: positions(day, i), indices), ignore_index=True
        )
    data = data.sort_values(["aircraft", "time"]).reset_index(drop=True)
    later = data.groupby("aircraft").shift(-1)
    x, y = grid(data.lon.values, data.lat.values)
    dx, dy = np.diff(x, append=np.nan), np.diff(y, append=np.nan)
    duration = later.time - data.time
    length = np.hypot(dx, dy)
    start = pd.Timestamp(day, tz="UTC").timestamp() + hour * 3600 + 456
    out = pd.DataFrame(
        {
            "flight": pd.factorize(data.aircraft)[0],
            "time": ((data.time + later.time) / 2 - start) / 60,
            "feet": (data.feet + later.feet) / 2,
            "km": length,
            "x": x + dx / 2,
            "y": y + dy / 2,
            "dx": dx,
            "dy": dy,
            "seconds": duration,
        }
    )
    good = (
        duration.between(45, 75)
        & (later.feet - data.feet).abs().le(300)
        & (length * 1000 / duration).between(130, 355)
        & (out.time <= 60 * hours)
        & (out.time >= -65)
    )
    result = out[good].reset_index(drop=True)
    result.to_parquet(folder / "legs.pq", index=False)
    return result


if __name__ == "__main__":
    for date in sys.argv[1:]:
        result = legs(date)
        print(date, len(result), result.flight.nunique(), flush=True)
