"""Independent 21 UTC spring target hour. Select the latest complete weather vintage by 20:50."""

import io
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path

import pandas as pd
import requests

from plume3d.weather_test import extract_grid

DEST = Path("plume3d/cache/spring")
SOURCES = [
    "adsb",
    "contrailwatch",
    "google-adsb-contrailwatch-region",
    "google-contrailwatch-contrailwatch-region",
]


def work(day):
    date = day.strftime("%Y%m%d")
    target = day + pd.Timedelta(hours=21)
    end = target + pd.Timedelta(hours=3)
    cutoff = target - pd.Timedelta(minutes=10)
    for cycle in [18, 12, 6, 0]:
        stamps = []
        for hour in [21, 24]:
            lead = hour - cycle
            url = f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{date}/{cycle:02}/atmos/gfs.t{cycle:02}z.pgrb2.1p00.f{lead:03}"
            r = requests.head(url, timeout=25)
            r.raise_for_status()
            stamps.append(
                pd.Timestamp(parsedate_to_datetime(r.headers["Last-Modified"]))
            )
            if stamps[-1] > cutoff:
                break
        if len(stamps) == 2 and max(stamps) <= cutoff:
            break
    else:
        raise ValueError(date + " no eligible guidance")
    for hour, t, stamp in zip([21, 24], [target, end], stamps):
        extract_grid(
            date,
            cycle,
            t,
            stamp,
            cutoff,
            DEST / f"{date}_{hour}.npz",
            with_temperature=(hour == 21),
        )
    sources = {}
    for source in SOURCES:
        key = (
            f"{int(target.timestamp())}_340"
            if source in SOURCES[:2]
            else target.strftime("%Y%m%d%H")
        )
        dest = DEST / source / (date + ".parquet")
        if not dest.exists():
            url = f"https://storage.googleapis.com/contrailbench-public-data/v1/{source}/{key}.pq"
            r = requests.get(url, timeout=30)
            if r.status_code != 404:
                r.raise_for_status()
                pd.read_parquet(io.BytesIO(r.content))
                dest.write_bytes(r.content)
        sources[source] = dest.exists()
    return dict(
        date=date,
        cycle=cycle,
        cutoff=cutoff,
        current_stamp=stamps[0],
        future_stamp=stamps[1],
        **sources,
    )


if __name__ == "__main__":
    for s in SOURCES:
        (DEST / s).mkdir(exist_ok=True, parents=True)
    days = pd.date_range("2024-03-01", "2024-05-31", tz="UTC")
    with ThreadPoolExecutor(12) as pool:
        rows = list(pool.map(work, days))
    pd.DataFrame(rows).to_csv("plume3d/spring_manifest.csv", index=False)
    print(pd.DataFrame(rows)[SOURCES].sum(), flush=True)
