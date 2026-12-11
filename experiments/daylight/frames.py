"""Collect five-minute GOES scenes into a rolling local cache."""

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import numpy as np

from acquire import bands, get
from window_config import cache, hour, minutes, pixel_index

host = "https://noaa-goes16.s3.amazonaws.com/"


def index(hour):
    prefix = f"ABI-L2-CMIPC/{hour:%Y/%j/%H}/"
    keys = re.findall(
        "<Key>(.*?)</Key>", get(host + "?list-type=2&prefix=" + prefix).text
    )
    return {
        k.split("_s")[1][:11] + k.split("_G16")[0][-2:]: k
        for k in keys
        if "_G16_s" in k
    }


def download(task):
    folder, m, b, key = task
    path = folder / f"{m}_{b}.nc"
    if path.exists():
        return
    raw = get(host + key).content
    if not raw.startswith(b"\x89HDF"):
        raise ValueError(key)
    tmp = path.with_suffix(".part")
    tmp.write_bytes(raw)
    tmp.replace(path)


def recover(folder, m, xy):
    """Use the same scan's multiband CMI only when all four bands have good quality."""
    from detect import image

    ref = (folder / f"source{m}.txt").read_text().splitlines()[0]
    stamp = ref.split("_s")[1].split("_")[0]
    prefix = ref.rsplit("/", 1)[0].replace("ABI-L2-CMIPC", "ABI-L2-MCMIPC") + "/"
    keys = re.findall(
        "<Key>(.*?)</Key>", get(host + "?list-type=2&prefix=" + prefix).text
    )
    names = [k for k in keys if f"_G16_s{stamp}_" in k]
    if len(names) != 1:
        raise ValueError("No exact multiband timestamp")
    multi = folder / f"multi{m}.nc"
    if not multi.exists():
        multi.write_bytes(get(host + names[0]).content)
    data = image(folder, m, xy, multi)
    (folder / f"recovered{m}.txt").write_text(names[0])
    multi.unlink()
    return data


def collect(day):
    from detect import image

    folder = cache / day
    folder.mkdir(parents=True, exist_ok=True)
    start = datetime.strptime(day, "%Y%m%d") + timedelta(hours=hour, minutes=6)
    xy = pixel_index()
    with ThreadPoolExecutor(14) as pool:
        times = [start + timedelta(minutes=m) for m in minutes]
        keys = {}
        for part in pool.map(index, sorted({t.replace(minute=0) for t in times})):
            keys.update(part)
        work = {}
        for m, t in zip(minutes, times):
            dest = folder / f"scene{m}.npy"
            if dest.exists():
                continue
            names = [keys.get(f"{t:%Y%j%H%M}{b}") for b in bands]
            if None in names:
                print(day, m, "missing band", flush=True)
                continue
            work[m] = [
                pool.submit(download, (folder, m, b, k)) for b, k in zip(bands, names)
            ]
            (folder / f"source{m}.txt").write_text("\n".join(names))
        for m, jobs in work.items():
            try:
                for job in jobs:
                    job.result()
                try:
                    data = image(folder, m, xy)
                except ValueError:
                    data = recover(folder, m, xy)
                dest = folder / f"scene{m}.npy"
                tmp = folder / "writing.npy"
                np.save(tmp, np.rint(data * 255).astype(np.uint8))
                tmp.replace(dest)
                for b in bands:
                    path = folder / f"{m}_{b}.nc"
                    if not path.with_suffix(".txt").exists():
                        path.unlink()
                if m % 30 == 0:
                    print(day, m, flush=True)
            except (ValueError, OSError) as error:
                print(day, m, error, flush=True)


if __name__ == "__main__":
    for day in sys.argv[1:]:
        collect(day)
