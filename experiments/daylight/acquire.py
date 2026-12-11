"""Cache public observations and the archived forecast, with time checks."""

import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

cache = Path("cache")
days = [f"2024{month:02}{d:02}" for d in (1, 11, 21) for month in range(1, 13)]
ages = [-10, 20, 40, 60, 90, 120]
bands = [11, 13, 14, 15]


def get(url, span=None):
    headers = {"Range": "bytes=" + span} if span else {}
    for attempt in range(3):
        try:
            r = requests.get(url, headers=headers, timeout=40)
            r.raise_for_status()
            if span and not r.headers.get("Content-Range", "").startswith(
                "bytes " + span + "/"
            ):
                raise ValueError("Wrong byte range")
            return r
        except (requests.RequestException, ValueError):
            if attempt == 2:
                raise
            time.sleep(1 + attempt)


def load(task):
    day, kind = task
    folder = cache / day
    folder.mkdir(exist_ok=True, parents=True)
    dt = datetime.strptime(day, "%Y%m%d").replace(tzinfo=UTC)
    try:
        if kind == "tracks":
            url = f"https://globe.airplanes.live/globe_history/2024/{day[4:6]}/{day[6:]}/heatmap/36.bin.ttf"
            if not (folder / "adsb").exists():
                (folder / "adsb").write_bytes(get(url).content)
        elif kind == "weather":
            if (folder / "wind.grib").exists():
                return
            url = f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{day}/12/atmos/gfs.t12z.pgrb2.0p50.f006"
            lines = [s.split(":") for s in get(url + ".idx").text.splitlines()]
            ids = [
                i for i, l in enumerate(lines) if l[4] in ("200 mb", "250 mb", "300 mb")
            ]
            span = f"{lines[min(ids)][1]}-{int(lines[max(ids) + 1][1]) - 1}"
            r = get(url + "?slice=" + span, span)
            modified = parsedate_to_datetime(r.headers["Last-Modified"])
            assert modified < dt.replace(hour=17, minute=30)
            (folder / "gfs.txt").write_text(str(modified) + " " + span)
            (folder / "wind.grib").write_bytes(r.content)
        else:
            host = "https://noaa-goes16.s3.amazonaws.com/"
            prefix = f"ABI-L2-CMIPC/2024/{dt:%j}/{kind}/"
            files = re.findall(
                "<Key>(.*?)</Key>", get(host + "?list-type=2&prefix=" + prefix).text
            )
            for age in ages:
                minute = age + 6
                if 18 + minute // 60 != kind:
                    continue
                for band in bands:
                    dest = folder / f"{age}_{band}.nc"
                    if dest.exists():
                        continue
                    stamp = f"_s2024{dt:%j}{kind}{minute % 60:02}"
                    key = next(k for k in files if stamp in k and f"C{band}_G16" in k)
                    r = get(host + key)
                    assert r.content.startswith(b"\x89HDF")
                    dest.write_bytes(r.content)
                    dest.with_suffix(".txt").write_text(host + key)
    except (
        requests.RequestException,
        OSError,
        ValueError,
        KeyError,
        IndexError,
        StopIteration,
    ) as e:
        print(day, kind, repr(e), flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(12) as pool:
        for i, _ in enumerate(
            pool.map(
                load,
                [(d, k) for d in days for k in ("weather", "tracks", 17, 18, 19, 20)],
            )
        ):
            if i % 10 == 0:
                print("Tasks", i, flush=True)
