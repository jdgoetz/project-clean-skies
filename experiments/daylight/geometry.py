"""Equal-area 2 km pilot grid centered near Ohio. Distances in km."""

import numpy as np
from pyproj import Proj, Transformer

grid = Proj("+proj=laea +lat_0=39 +lon_0=-84 +datum=WGS84 +units=km")
ny, nx = 512, 768


def pixel_index(grid=grid, ny=ny, nx=nx):
    # Perspective from GOES-East to a nominal cruise-height cloud, fixed grid.
    row, col = np.indices((ny, nx))
    lon, lat = grid(2 * col - nx, ny - 2 * row, inverse=True)
    ecef = Transformer.from_crs("EPSG:4979", "EPSG:4978", always_xy=True)
    x, y, z = ecef.transform(lon, lat, np.full_like(lat, 10400.0))
    angle = np.deg2rad(-75)
    along = 42164160 - x * np.cos(angle) - y * np.sin(angle)
    cross = y * np.cos(angle) - x * np.sin(angle)
    return np.arctan2(cross, np.hypot(along, z)), np.arctan2(z, along)
