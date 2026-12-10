"""Rebuild the original forecast-matched segment table from the cached public inputs."""
from pathlib import Path
import pandas as pd
from replay import CORE, GFS, add_clock, join_gfs

OUT = Path("seasonal")
source = pd.read_csv("public_data/contrail_bench_dataset.csv", usecols=["timestamp", "lat", "lng", "altitude", "match"])
assert source.match.dtype == bool
clock = pd.to_datetime(source.timestamp, unit="s", utc=True)
add_clock(source, clock)
rows = join_gfs(source, clock)
rows["date"] = pd.to_datetime(rows.timestamp, unit="s", utc=True).dt.strftime("%Y-%m-%d")
assert not rows.duplicated(["lat", "lng", "altitude", "timestamp"]).any()
print(rows.groupby("date").match.agg(["size","sum"]), flush=True)
rows[["date", "match", *CORE, *GFS]].to_parquet(OUT / "training_data.parquet", index=False)
