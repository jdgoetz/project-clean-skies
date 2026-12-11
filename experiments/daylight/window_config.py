"""Choose one non-overlapping tracking footprint per process."""

import os
from pathlib import Path

from pyproj import Proj

import geometry

profile = os.environ.get("CLEAN_SKIES_PROFILE", "regional")
if profile not in ("regional", "wide"):
    raise ValueError(profile)
wide = profile == "wide"
if wide:
    grid = Proj("+proj=laea +lat_0=38 +lon_0=-93 +datum=WGS84 +units=km")
    nx, ny = 2048, 1024
    cache = Path("cache/wide")
    hour, hours = 0, 24
    west, east, south, north = -125, -60, 21, 53
    start_col, stop_col = 464, 610
else:
    grid, nx, ny = geometry.grid, geometry.nx, geometry.ny
    cache = Path("cache")
    hour, hours = 18, 6
    west, east, south, north = -98, -70, 31, 47
    start_col, stop_col = 496, 608
indices = range(2 * hour - 2, 2 * (hour + hours) + 1)
leads = range(6, hours + 7, 3)
minutes = list(range(-10, hours * 60 + 1, 5))


def pixel_index():
    return geometry.pixel_index(grid, ny, nx)
