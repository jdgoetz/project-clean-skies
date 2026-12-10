"""Fill the last three-hour weather interval of each historical training window."""

import hashlib
import io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import netcdf_file

from feature_tests.get_train import VARS, get

DEST = Path("plume3d/cache/train")
OLD = Path("feature_tests/cache/train")


def extend(row):
    lead = row.lead_h + 3
    valid = row.valid + pd.Timedelta(hours=3)
    name = f"{row.cycle:%Y%m%d%H}_{lead:03}.npz"
    path = DEST / name
    if path.exists():
        return
    with np.load(OLD / f"{row.cycle:%Y%m%d%H}_{row.lead_h:03}.npz") as current:
        fields = ["omega"] + (["ice"] if "ice" in current.files else [])
    with np.load(OLD / name) as saved:
        a = {k: saved[k] for k in saved.files}
        assert pd.Timestamp(str(a["valid"])) == valid
    url = row.source.replace(f"f{row.lead_h:03}.grib2", f"f{lead:03}.grib2")
    params = dict(
        var=",".join(VARS[k] for k in fields),
        west=-155,
        east=-25,
        north=69,
        south=0,
        horizStride=4,
        accept="netcdf3",
        time=valid.strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    raw = get(url, params).content
    a["supplement_sha256"] = hashlib.sha256(raw).hexdigest()
    with netcdf_file(io.BytesIO(raw), mmap=False) as nc:
        for key in fields:
            v = nc.variables[VARS[key]]
            t, p, y, x = [nc.variables[dim] for dim in v.dimensions]
            init = pd.Timestamp(t.units.decode().split("since ")[-1])
            assert (
                init == row.cycle
                and init + pd.Timedelta(hours=float(t[:][0])) == valid
                and p.units == b"Pa"
            )
            np.testing.assert_array_equal(y[:], a["lat"])
            np.testing.assert_array_equal(x[:], a["lon"])
            levels = p[:].astype(float) / 100
            mask = (levels >= 100) & (levels <= 500)
            grid = v[0][mask].astype("float32")
            grid[
                (np.abs(grid) > 1e20) | (grid == getattr(v, "missing_value", np.nan))
            ] = np.nan
            a[key] = grid
            a["p_" + key] = levels[mask]
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, **a)
    tmp.replace(path)


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True, parents=True)
    plan = pd.read_csv("full28/weather_manifest.csv", parse_dates=["cycle", "valid"])
    rows = plan.sort_values("valid").groupby("window").tail(1)
    with ThreadPoolExecutor(2) as pool:
        for i, _ in enumerate(pool.map(extend, rows.itertuples(index=False)), 1):
            print(i, len(rows), flush=True)
