"""Interpolate archived GFS winds to projected aircraft and cloud positions."""

import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime

import eccodes as ec
import numpy as np
from scipy.ndimage import map_coordinates

from acquire import get, load
from segments import weather
from window_config import cache, grid, hour, leads, start_col, stop_col, wide


def forecast(day, lead):
    folder = cache / day
    dest = folder / f"fields{lead}.npz"
    if dest.exists():
        return
    if lead == 6 and not wide:
        if not (folder / "wind.grib").exists():
            load((day, "weather"))
        np.savez_compressed(
            dest,
            **{k: v[:, 70:152, start_col:stop_col] for k, v in weather(folder).items()},
        )
        return
    midnight = datetime.strptime(day, "%Y%m%d").replace(tzinfo=UTC)
    valid = midnight + timedelta(hours=hour + lead - 6)
    fc = lead if not wide else 6 + (lead - 6) % 6
    cycle = valid - timedelta(hours=fc)
    url = f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{cycle:%Y%m%d}/{cycle:%H}/atmos/gfs.t{cycle:%H}z.pgrb2.0p50.f{fc:03}"
    idx = [s.split(":") for s in get(url + ".idx").text.splitlines()]
    levels = [200, 250, 300]
    names = ["t", "q", "u", "v", "icmr", "w"]
    ids = [i for i, row in enumerate(idx) if row[4] in {f"{z} mb" for z in levels}]
    start = int(idx[min(ids)][1])
    span = f"{start}-{int(idx[max(ids) + 1][1]) - 1}"
    response = get(url + "?slice=" + span, span)
    assert parsedate_to_datetime(response.headers["Last-Modified"]) < cycle + timedelta(
        hours=4, minutes=45
    )
    data = {}
    for i in ids:
        raw = response.content[int(idx[i][1]) - start : int(idx[i + 1][1]) - start]
        g = ec.codes_new_from_message(raw)
        try:
            name = ec.codes_get(g, "shortName")
            if name not in names:
                continue
            assert ec.codes_get(g, "validityDate") == int(valid.strftime("%Y%m%d"))
            assert ec.codes_get(g, "validityTime") == 100 * valid.hour
            level = ec.codes_get(g, "level")
            data[name, level] = ec.codes_get_values(g).reshape(361, 720)[
                70:152, start_col:stop_col
            ]
        finally:
            ec.codes_release(g)
    np.savez_compressed(
        dest, **{k: np.stack([data[k, z] for z in levels]) for k in names}
    )


class Flow:
    def __init__(self, day):
        self.fields = {}
        for lead in leads:
            with np.load(cache / day / f"fields{lead}.npz") as f:
                for name in f.files:
                    self.fields.setdefault(name, []).append(f[name])
        self.fields = {k: np.stack(v) for k, v in self.fields.items()}

    def sample(self, xy, minute, p, keys):
        lon, lat = grid(xy[:, 0], xy[:, 1], inverse=True)
        level = np.interp(np.log(p), np.log([200, 250, 300]), [0, 1, 2])
        time = np.clip((np.asarray(minute) + 7.6) / 180, 0, len(leads) - 1)
        coords = np.broadcast_arrays(
            time, level, (90 - lat) * 2 - 70, (lon % 360) * 2 - start_col
        )
        return [
            map_coordinates(self.fields[k], coords, order=1, mode="nearest")
            for k in keys
        ]

    def transport(self, xy, m, p, dt):
        u, v = self.sample(xy, m, p, ["u", "v"])
        lon, lat = grid(xy[:, 0], xy[:, 1], inverse=True)
        y = lat + v * dt * 60 / 111195
        x = lon + u * dt * 60 / (111195 * np.cos(np.deg2rad(lat)))
        return np.column_stack(grid(x, y))


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        list(
            pool.map(
                lambda a: forecast(*a),
                [(d, h) for d in sys.argv[1:] for h in leads],
            )
        )
