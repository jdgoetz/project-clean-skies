"""Build a month-balanced collection order without using positive attribution labels."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from geometry import grid, nx, ny

pilot = ["20241021", "20240521", "20240121", "20241011", "20240301", "20240821"]


def schedule(path):
    data = pd.read_parquet(
        path, columns=["date", "lat", "lng", "traffic_km", "replay_upwind"]
    )
    x, y = grid(data.lng.values, data.lat.values)
    sub = data.loc[(abs(x) < nx) & (abs(y) < ny)].copy()
    sub["date"] = sub.date.astype(str)
    sub["priority"] = sub.traffic_km * sub.replay_upwind
    order = sub.groupby("date").priority.sum().rename("proxy").reset_index()
    # Include dates without a scored replay in the archive inventory.
    days = pd.date_range("20240101", "20241231").strftime("%Y%m%d")
    order = pd.DataFrame({"date": days}).merge(order, on="date", how="left")
    order["month"] = order.date.str[4:6]
    order["pilot"] = order.date.isin(pilot)
    order["block"] = (pd.to_datetime(order.date).dt.dayofyear - 1) // 7
    # Reserve whole calendar blocks. Keep development dates out of the reserve.
    used = set(order.loc[order.pilot, "block"])
    candidates = sorted(set(order.block) - used)
    rng = np.random.default_rng(455)
    reserve = rng.choice(candidates, 10, replace=False)
    order["partition"] = np.select(
        [order.pilot, order.block.isin(reserve)], ["pilot", "reserve"], default="expand"
    )
    order = order.sort_values(["proxy", "date"], ascending=[False, True])
    order["round"] = order.groupby(["partition", "month"]).cumcount()
    order["order"] = order.partition.map({"pilot": 0, "expand": 1, "reserve": 2})
    return order.sort_values(["order", "round", "month"]).drop(columns="order")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("parquet", type=Path)
    opts = cli.parse_args()
    plan = schedule(opts.parquet)
    dest = Path("results/tracking/calendar.csv")
    dest.parent.mkdir(exist_ok=True, parents=True)
    plan.to_csv(dest, index=False, float_format="%.5g")
    print(plan.groupby("partition").date.size())
