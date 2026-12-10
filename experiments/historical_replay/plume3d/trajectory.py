"""Follow a forecast air parcel for 120 minutes and sample humidity and cloud ice."""

import numpy as np
from scipy.ndimage import map_coordinates

from feature_tests.features import RADIUS

FIELDS = ("u", "v", "omega", "rh", "ice")
FEATURES = ("mean_rh", "end_rh", "mean_ice", "end_ice")


class Grid:
    def __init__(self, data):
        self.lat = data["lat"]
        self.lon = data["lon"].astype(float)
        if self.lon[0] > 180:
            self.lon -= 360
        self.fields = {}
        self.levels = {}
        for name in FIELDS:
            if name in data.files:
                self.fields[name] = data[name]
                p = data["levels"] if "levels" in data.files else data["p_" + name]
                assert np.all(np.diff(p) > 0)
                self.levels[name] = np.log(p)
        self.level_indices = {k: np.arange(len(v)) for k, v in self.levels.items()}

    def coords(self, y, x, pressure):
        return (
            (y - self.lat[0]) / (self.lat[1] - self.lat[0]),
            (x - self.lon[0]) / (self.lon[1] - self.lon[0]),
            np.log(pressure),
        )

    def sample(self, field, coords):
        y, x, log_pressure = coords
        if field not in self.fields:
            return np.full(len(y), np.nan)
        p = np.interp(
            log_pressure,
            self.levels[field],
            self.level_indices[field],
            left=np.nan,
            right=np.nan,
        )
        return map_coordinates(
            self.fields[field],
            (p, y, x),
            order=1,
            mode="constant",
            cval=np.nan,
            output=np.float64,
            prefilter=False,
        )


def follow(
    current, future, lat, lon, release_pressure, vertical, *, include_rh_samples=False
):
    """Euler advection with winds in m/s and pressure velocity in Pa/s, at ten-minute intervals."""
    y = np.asarray(lat, dtype=float)
    x = np.asarray(lon, dtype=float)
    p = np.asarray(release_pressure, dtype=float)
    delta_max = np.zeros_like(p)
    rh = []
    ice = []

    def sample(field, fraction, a, b):
        if fraction == 0:
            return current.sample(field, a)
        return (1 - fraction) * current.sample(field, a) + fraction * future.sample(
            field, b
        )

    for i in range(12):
        a = current.coords(y, x, p)
        b = future.coords(y, x, p)
        frac = i / 18
        u = sample("u", frac, a, b)
        v = sample("v", frac, a, b)
        x = x + np.rad2deg(600 * u / (RADIUS * np.cos(np.deg2rad(y))))
        y = y + np.rad2deg(600 * v / RADIUS)
        if vertical:
            p = p + 600 * sample("omega", frac, a, b) / 100
            delta_max = np.maximum(delta_max, np.abs(p - release_pressure))
        a = current.coords(y, x, p)
        b = future.coords(y, x, p)
        frac = (i + 1) / 18
        rh.append(sample("rh", frac, a, b))
        ice.append(sample("ice", frac, a, b))
    values = dict(
        mean_rh=np.mean(rh, axis=0),
        end_rh=rh[-1],
        mean_ice=np.mean(ice, axis=0),
        end_ice=ice[-1],
    )
    if include_rh_samples:
        values["rh_samples"] = np.stack(rh)
    return values, delta_max


def pair(a, b, lat, lon, p):
    c = Grid(a)
    f = Grid(b)
    assert ("ice" in c.fields) == ("ice" in f.fields)
    output = {}
    for name, vertical in [("flat", False), ("moving", True)]:
        vals, dp = follow(c, f, lat, lon, p, vertical)
        for key, value in vals.items():
            if key.endswith("ice") and "ice" not in c.fields:
                assert np.isnan(value).all()
            elif not vertical:
                assert np.isfinite(value).all(), key
            output[name + "_" + key] = value
    # Leave an out-of-domain trajectory missing. Keep its flight and observation weights.
    complete = np.isfinite(output["moving_mean_rh"])
    if "ice" in c.fields:
        complete &= np.isfinite(output["moving_mean_ice"])
    for key in FEATURES:
        output["moving_" + key][~complete] = np.nan
    dp[~complete] = np.nan
    return output, dp
