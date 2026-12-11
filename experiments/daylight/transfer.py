"""Check whether the annual humidity gain transfers to the regional persistence target."""

import sys

import numpy as np
import pandas as pd
from acquire import cache
from geometry import grid
from intervals import compare
from model import out
from scipy.spatial import cKDTree

if __name__ == "__main__":
    cells = pd.read_parquet(sys.argv[1], columns=["date", "lat", "lng", "upwind"])
    cells = cells.sort_values("date", kind="stable").reset_index(drop=True)
    np.testing.assert_allclose(cells.upwind, np.load(cache / "pred_upwind.npy"))
    cells["humidity"] = np.load(cache / "pred_rhi.npy")
    data = pd.read_parquet("predictions.parquet")
    data = data.loc[data.feet.between(33000, 35000) & (data.gap <= 20)].copy()
    data["week"] = data.date
    data["humidity"] = np.nan
    groups = cells.groupby("date")
    for day, part in data.groupby("date"):
        daily = groups.get_group(day)
        tree = cKDTree(np.column_stack(grid(daily.lng.values, daily.lat.values)))
        gap, index = tree.query(np.column_stack(grid(part.lon.values, part.lat.values)))
        np.testing.assert_allclose(gap, part.gap)
        np.testing.assert_allclose(daily.upwind.values[index], part.upwind)
        data.loc[part.index, "humidity"] = daily.humidity.values[index]
    assert data.humidity.notna().all()
    rows = []
    for label, part in [
        ("near340", data),
        ("level340", data.loc[data.feet.between(33500, 34500) & (data.gap <= 18)]),
    ]:
        pairs = [
            ("humidity", "upwind"),
            ("area_full", "humidity"),
            ("repeat_full", "humidity"),
        ]
        rows.append(
            compare(
                part,
                ["km", "area_h", "repeat_h", "early_repeat", "control"],
                pairs,
                label,
            )
        )
    pd.concat(rows).to_csv(out / "transfer.csv", index=False, float_format="%.5f")
