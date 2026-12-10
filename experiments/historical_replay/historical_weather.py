"""Fetch archived 06Z forecast fields from NCAR for sampled observation dates."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlencode
import time
import pandas as pd
import requests
from scipy.io import netcdf_file
import io
import numpy as np

BASE = Path("run_inputs/gfs_2019")
VARS = ["Temperature_isobaric","Relative_humidity_isobaric","u-component_of_wind_isobaric","v-component_of_wind_isobaric"]
def get(job):
    day, h = job
    ds = day.strftime("%Y%m%d")
    path = BASE / f"{ds}_{h:02}.nc"
    url = (f"https://thredds.rda.ucar.edu/thredds/ncss/grid/files/g/d084001/{ds[:4]}/{ds}/"
           f"gfs.0p25.{ds}06.f{h-6:03}.grib2")
    params = dict(var=",".join(VARS), west=-139,east=-44,north=59,south=9,horizStride=4,
                  accept="netcdf3",time=f"{day:%Y-%m-%d}T{h:02}:00:00Z")
    if path.is_file():return
    for attempt in range(3):
        try:
            r=requests.get(url,params=params,timeout=(15,100));r.raise_for_status()
            with netcdf_file(io.BytesIO(r.content),mmap=False) as f:
                assert all(k in f.variables for k in VARS)
            tmp=path.with_suffix(".tmp");tmp.write_bytes(r.content);tmp.replace(path);return
        except Exception:
            if attempt==2:raise
            time.sleep(10 * 2**attempt)
if __name__=="__main__":
    ts=pd.to_datetime(pd.read_csv('public_data/contrail_bench_dataset.csv',usecols=['timestamp']).timestamp,unit='s',utc=True)
    # Only fetch valid times with at least one flight within 90 minutes, after the decision cutoff.
    rounded=ts.dt.round('3h')
    jobs=list(sorted(set(zip(rounded[rounded.dt.hour.isin((15,18,21))].dt.normalize(),rounded[rounded.dt.hour.isin((15,18,21))].dt.hour))))
    print("Jobs",len(jobs),flush=True)
    with ThreadPoolExecutor(max_workers=1) as pool:
        tasks={pool.submit(get,j):j for j in jobs}
        for n,task in enumerate(as_completed(tasks),1):
            try:task.result()
            except Exception as e: print('FAIL',tasks[task],str(e)[:300],flush=True)
            if n%10==0:print('Completed',n,'of',len(jobs),flush=True)
