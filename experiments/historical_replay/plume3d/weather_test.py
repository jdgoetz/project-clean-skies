"""Fetch forecast wind, pressure velocity, humidity and cloud ice bracketing cruising altitude."""

import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from email.utils import parsedate_to_datetime
from pathlib import Path

import eccodes
import numpy as np
import pandas as pd

from feature_tests.get_test import LAT, LON, get

DEST = Path("plume3d/cache/test")
FIELDS = {"u": "UGRD", "v": "VGRD", "omega": "VVEL", "rh": "RH", "ice": "ICMR"}
LEVELS = np.array([150, 200, 250, 300, 350, 400])


def extract_grid(
    date, cycle, target, stamp_expected, cutoff, dest, with_temperature=False
):
    if dest.exists():
        return
    origin = pd.Timestamp(date, tz="UTC") + pd.Timedelta(hours=cycle)
    lead = int((target - origin) / pd.Timedelta(hours=1))
    fields = dict(FIELDS)
    if with_temperature:
        fields["temp"] = "TMP"
    url = f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{date}/{cycle:02}/atmos/gfs.t{cycle:02}z.pgrb2.1p00.f{lead:03}"
    lines = [s.split(":") for s in get(url + ".idx").text.splitlines()]
    offsets = {
        (li[3], int(li[4].split()[0])): (int(li[1]), int(lines[i + 1][1]) - 1)
        for i, li in enumerate(lines[:-1])
        if li[2] == "d=" + date + f"{cycle:02}"
        and li[3] in fields.values()
        and li[4] in [f"{p} mb" for p in LEVELS]
        and li[5] == f"{lead} hour fcst"
    }
    assert len(offsets) == len(LEVELS) * len(fields)
    first = min(v[0] for v in offsets.values())
    last = max(v[1] for v in offsets.values())
    response = get(url + f"?slice={first}-{last}", {"Range": f"bytes={first}-{last}"})
    assert response.status_code == 206 and response.headers["Content-Range"].startswith(
        f"bytes {first}-{last}/"
    )
    stamp = pd.Timestamp(parsedate_to_datetime(response.headers["Last-Modified"]))
    assert stamp == stamp_expected and stamp <= cutoff
    a = {
        "lat": LAT,
        "lon": LON,
        "levels": LEVELS,
        "archive_time": stamp.isoformat(),
        "cycle": cycle,
        "valid": target.isoformat(),
        "sha256": hashlib.sha256(response.content).hexdigest(),
    }
    for k, var in fields.items():
        slices = []
        for p in LEVELS:
            lo, hi = offsets[var, int(p)]
            h = eccodes.codes_new_from_message(
                response.content[lo - first : hi - first + 1]
            )
            try:
                read = lambda key: eccodes.codes_get(h, key)
                assert (
                    read("dataDate"),
                    read("dataTime"),
                    read("validityDate"),
                    read("validityTime"),
                    read("level"),
                    read("Ni"),
                    read("Nj"),
                    read("jScansPositively"),
                    read("iScansNegatively"),
                    read("latitudeOfFirstGridPointInDegrees"),
                    read("longitudeOfFirstGridPointInDegrees"),
                ) == (
                    int(date),
                    cycle * 100,
                    int(target.strftime("%Y%m%d")),
                    target.hour * 100,
                    int(p),
                    360,
                    181,
                    0,
                    0,
                    90.0,
                    0.0,
                )
                grid = (
                    eccodes.codes_get_array(h, "values")
                    .reshape(181, 360)[np.ix_(90 - LAT, LON % 360)]
                    .astype("float32")
                )
                assert np.isfinite(grid).all() and (grid != read("missingValue")).all()
                slices.append(grid)
            finally:
                eccodes.codes_release(h)
        a[k] = np.stack(slices)
    temp = dest.with_suffix(".tmp.npz")
    np.savez_compressed(temp, **a)
    temp.replace(dest)


def fetch(row, hour):
    date = row.date.replace("-", "")
    cutoff = pd.Timestamp(row.cutoff)
    stamp = pd.Timestamp(getattr(row, f"weather_{hour}utc"))
    target = pd.Timestamp(row.date, tz="UTC") + pd.Timedelta(hours=hour)
    extract_grid(
        date, int(row.cycle), target, stamp, cutoff, DEST / f"{date}_{hour}.npz"
    )


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    m = pd.read_csv("feature_tests/test_availability.csv")
    with ThreadPoolExecutor(16) as pool:
        futures = [
            pool.submit(fetch, r, h)
            for r in m.itertuples(index=False)
            for h in (18, 21)
        ]
        for i, f in enumerate(as_completed(futures), 1):
            f.result()
            if i % 100 == 0:
                print(i, len(futures), flush=True)
