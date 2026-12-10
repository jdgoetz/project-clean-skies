"""Cache original public ContrailBench v1 shards for one daily evaluation hour."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import local
from time import sleep
import io
import pandas as pd
import requests
from pyarrow import parquet

CACHE = Path("cb2024/cache/bench")
BASE = "https://storage.googleapis.com/contrailbench-public-data/v1"
local_state = local()
SOURCES = ("adsb", "contrailwatch", "google-adsb-contrailwatch-region", "google-contrailwatch-contrailwatch-region",
           "contrails-org-adsb-contrailwatch-region", "contrails-org-contrailwatch-contrailwatch-region")

def fetch(source, date):
    stamp = date + pd.Timedelta(hours=18)
    key = f"{int(stamp.timestamp())}_340" if source in SOURCES[:2] else stamp.strftime("%Y%m%d%H")
    path = CACHE / source / (stamp.strftime("%Y%m%d") + ".pq")
    if path.exists():
        return
    if not hasattr(local_state, "session"):
        local_state.session = requests.Session()
    for attempt in range(5):
        try:
            response = local_state.session.get(f"{BASE}/{source}/{key}.pq", timeout=(6,22))
            if response.status_code == 404:
                return
            response.raise_for_status()
            parquet.read_metadata(io.BytesIO(response.content))
            path.write_bytes(response.content)
            return
        except Exception:
            if attempt == 4:
                raise
            sleep(min(50, max(2**attempt, int(response.headers.get("Retry-After", "0")) if "response" in locals() and response.headers.get("Retry-After", "0").isdigit() else 0)))

def main():
    dates = pd.date_range("2024-01-01", "2024-12-31", tz="UTC")
    for source in SOURCES:
        (CACHE/source).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(7) as pool:
        pending = {pool.submit(fetch, s, d):(s, d.date()) for d in dates for s in SOURCES}
        for i, task in enumerate(as_completed(pending), 1):
            try:
                task.result()
            except Exception as exc:
                print("ERROR", pending[task], type(exc).__name__, exc, flush=True)
            if i % 300 == 0:
                print("Completed", i, flush=True)

if __name__ == "__main__":
    main()
