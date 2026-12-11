"""One-minute aircraft segments, weather at cruise, wind-advected centers and axes."""

import gzip

import eccodes as ec
import numpy as np
import pandas as pd
from acquire import ages, cache, days
from geometry import grid, nx, ny
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree


def tracks(folder):
    raw = (folder / "adsb").read_bytes()
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    a = np.frombuffer(raw, "<i4").reshape(-1, 4)
    markers = np.flatnonzero(a[:, 0] == 0xE7F7C9D)
    head = a[markers].view("<u4").astype("uint64")
    times = (head[:, 1] * 2**32 + head[:, 2]) / 1000
    start = pd.Timestamp(folder.name, tz="UTC").timestamp() + 18 * 3600
    frames = []
    for m in range(16):
        j = np.argmin(abs(times - start - 60 * m))
        if abs(times[j] - start - 60 * m) > 15:
            continue
        r = a[markers[j] + 1 : markers[j + 1]]
        alt = (r[:, 3] & 65535) * 25
        lat, lon = r[:, 1] / 1e6, r[:, 2] / 1e6
        ok = (
            (alt >= 30100)
            & (alt <= 38500)
            & (lat > 33)
            & (lat < 45)
            & (lon > -95)
            & (lon < -73)
        )
        frames.append(
            pd.DataFrame(
                {
                    "id": r[ok, 0],
                    "minute": m,
                    "lat": lat[ok],
                    "lon": lon[ok],
                    "feet": alt[ok],
                }
            ).drop_duplicates("id", keep="last")
        )
    df = pd.concat(frames, ignore_index=True)
    nxt = df.groupby("id").shift(-1)
    df = df.loc[(nxt.minute == df.minute + 1) & ((nxt.feet - df.feet).abs() <= 300)]
    nxt = nxt.loc[df.index]
    x, y = grid(df.lon.values, df.lat.values)
    x1, y1 = grid(nxt.lon.values, nxt.lat.values)
    km = np.hypot(x1 - x, y1 - y)
    keep = (km > 8) & (km < 21)
    out = pd.DataFrame(
        {
            "km": km,
            "minute": df.minute + 0.5,
            "feet": (df.feet + nxt.feet) / 2,
            "lon": (df.lon + nxt.lon) / 2,
            "lat": (df.lat + nxt.lat) / 2,
            "dx": x1 - x,
            "dy": y1 - y,
            "track": pd.factorize(df.id)[0],
        }
    )
    return out.loc[keep].reset_index(drop=True)


def weather(folder):
    fields = {k: {} for k in ["u", "v", "t", "q", "icmr", "w"]}
    with (folder / "wind.grib").open("rb") as f:
        while (g := ec.codes_grib_new_from_file(f)) is not None:
            try:
                key, level = ec.codes_get(g, "shortName"), ec.codes_get(g, "level")
                if key not in fields or level not in (200, 250, 300):
                    continue
                assert ec.codes_get(g, "validityDate") == int(folder.name)
                assert (
                    ec.codes_get(g, "validityTime") == 1800
                    and ec.codes_get(g, "dataTime") == 1200
                )
                assert ec.codes_get(g, "latitudeOfFirstGridPointInDegrees") == 90
                assert ec.codes_get(g, "longitudeOfFirstGridPointInDegrees") == 0
                fields[key][level] = ec.codes_get_values(g).reshape(361, 720)
            finally:
                ec.codes_release(g)
    return {
        k: np.stack([data[p] for p in (200, 250, 300)]) for k, data in fields.items()
    }


def sac(t, p, e, eta):
    # Schumann mixing line and liquid saturation tangent. Hold RH_water fixed.
    slope = 1.25 * 1004 * p / (0.622 * 43e6 * (1 - eta))
    z = np.log(slope - 0.053)
    tangent = 273.15 - 46.46 + 9.43 * z + 0.72 * z * z

    def liquid(k):
        return 611.2 * np.exp(17.67 * (k - 273.15) / (k - 29.65))

    rh = np.clip(e / liquid(t), 0, 1)
    low, high = tangent - 40, tangent
    for _ in range(22):
        mid = (low + high) / 2
        below = mid + (liquid(tangent) - rh * liquid(mid)) / slope < tangent
        low, high = np.where(below, mid, low), np.where(below, high, mid)
    return t - (low + high) / 2


def enrich(df, fields):
    pressure = 101325 * (1 - df.feet.to_numpy() * 0.3048 / 44330.77) ** 5.25588
    assert pressure.min() > 20000 and pressure.max() < 30000
    level = np.interp(np.log(pressure), np.log([20000, 25000, 30000]), [0, 1, 2])

    def sample(key, lat, lon, z=level):
        return map_coordinates(
            fields[key], [z, (90 - lat) * 2, (lon % 360) * 2], order=1
        )

    def humidity(y, x):
        t = sample("t", y, x)
        q = sample("q", y, x)
        e = pressure * q / (0.622 + 0.378 * q)
        ice = np.exp(9.550426 - 5723.265 / t + 3.53068 * np.log(t) - 0.00728332 * t)
        return t, e, 100 * e / ice

    lat, lon = df.lat.values, df.lon.values
    t, e, df["rhi"] = humidity(lat, lon)
    df["temp"] = t
    for eta in [34, 37, 40]:
        df[f"dt{eta}"] = sac(t, pressure, e, eta / 100)
    df["omega"] = sample("w", lat, lon)
    df["shear"] = np.hypot(
        *[
            sample(k, lat, lon, level * 0) - sample(k, lat, lon, level * 0 + 2)
            for k in ["u", "v"]
        ]
    )

    def advect(y, x, seconds):
        u, v = sample("u", y, x), sample("v", y, x)
        return y + seconds * v / 111195, x + seconds * u / (
            111195 * np.cos(np.deg2rad(y))
        )

    # Endpoints account for different plume ages along the aircraft's path.
    cx, cy = grid(lon, lat)
    starts = [
        grid(cx + sign * df.dx.values / 2, cy + sign * df.dy.values / 2, inverse=True)
        for sign in [-1, 1]
    ]

    def endpoints(age):
        ends = []
        for (x, y), shift in zip(starts, [-0.5, 0.5]):
            delta = (age + 7.6 - df.minute.values - shift) * 60
            for _ in range(max(1, abs(age) // 10)):
                y, x = advect(y, x, delta / max(1, abs(age) // 10))
            ends.append(np.array(grid(x, y)))
        return ends

    valid = np.ones(len(df), bool)
    for age in ages:
        a, b = endpoints(age)
        x, y = (a + b) / 2
        valid &= (abs(x) < nx - 50) & (abs(y) < ny - 50)
        df[f"x{age}"], df[f"y{age}"] = x, y
        df[f"angle{age}"] = np.arctan2(*(b - a)[::-1])
    hs, ices = [], []
    for _ in range(13):
        hs.append(humidity(lat, lon)[2])
        ices.append(sample("icmr", lat, lon))
        lat, lon = advect(lat, lon, 600)
    df["rh_mean"] = np.mean(hs, axis=0)
    df["rh_min"] = np.min(hs, axis=0)
    df["ice_mean"] = np.mean(ices, axis=0)
    df["ice_sd"] = np.std(ices, axis=0)
    df["supersat"] = (np.array(hs) >= 100).mean(axis=0)
    return df.loc[valid].reset_index(drop=True)


def main(path):
    annual = pd.read_parquet(
        path,
        columns=["date", "lat", "lng", "base", "upwind"],
        filters=[("date", "in", days)],
    )
    for d in days:
        folder = cache / d
        if (folder / "segments.pq").exists() or not all(
            (folder / f).exists() for f in ["adsb", "wind.grib"]
        ):
            continue
        df = enrich(tracks(folder), weather(folder))
        cells = annual.loc[annual.date == d]
        df["date"] = d
        df["upwind"] = df["base"] = df["gap"] = np.nan
        if len(cells):
            tree = cKDTree(np.column_stack(grid(cells.lng.values, cells.lat.values)))
            gap, idx = tree.query(np.column_stack(grid(df.lon.values, df.lat.values)))
            df["gap"] = gap
            df[["base", "upwind"]] = cells.iloc[idx][["base", "upwind"]].to_numpy()
        df.to_parquet(folder / "segments.pq", index=False)
        print(d, len(df), df.track.nunique(), flush=True)


if __name__ == "__main__":
    import sys

    main(sys.argv[1])
