"""Replay the same fixed UTC cutoff and altitude used in the 708-day pilot."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import pandas as pd
import recent_weather

def main():
    recent_weather.BASE = Path("cb2024/cache/gfs")
    days = pd.date_range("2024-01-01", "2024-12-31", tz="UTC")
    with ThreadPoolExecutor(12) as workers:
        pending = {workers.submit(recent_weather.fetch_day, day): day for day in days}
        for i, task in enumerate(as_completed(pending), 1):
            try:
                task.result()
            except Exception as exc:
                print("Unavailable", pending[task].date(), type(exc).__name__, str(exc), flush=True)
            if i % 50 == 0:
                print("Completed", i, flush=True)
if __name__ == "__main__":
    main()
