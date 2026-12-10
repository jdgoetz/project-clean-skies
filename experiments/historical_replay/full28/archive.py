"""Fetch the three historical GFS forecast valid times overlapping each observation window."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import io
import threading
import time
import pandas as pd
import requests
from scipy.io import netcdf_file
from historical_weather import VARS

ROOT = Path('full28')
CACHE = ROOT / 'weather'
CACHE.mkdir(parents=True, exist_ok=True)
local = threading.local()

def archive_plan():
    raw = pd.read_csv('public_data/contrail_bench_dataset.csv',usecols=['timestamp'])
    times = pd.to_datetime(raw.timestamp,unit='s',utc=True).sort_values()
    windows = times.groupby(times.diff().gt(pd.Timedelta(hours=24)).cumsum())
    plan = []
    for _, group in windows:
        start = group.iloc[0]
        cycle = start.normalize() + pd.Timedelta(hours=6 if start.hour>=12 else -6)
        for valid in sorted(group.dt.round('3h').unique()):
            lead = int((valid-cycle)/pd.Timedelta(hours=1))
            assert lead in [6,9,12,15,18]
            stem = cycle.strftime('%Y%m%d%H')
            url = ('https://thredds.rda.ucar.edu/thredds/ncss/grid/files/g/d084001/'
                   f'{cycle:%Y}/{cycle:%Y%m%d}/gfs.0p25.{stem}.f{lead:03}.grib2')
            plan.append(dict(window=start.strftime('%Y-%m-%d'), cycle=cycle,valid=valid,
                             lead_h=lead,source=url,file_name=valid.strftime('%Y%m%d_%H.nc')))
    plan = pd.DataFrame(plan)
    assert len(plan)==84 and plan.window.nunique()==28 and plan.valid.is_unique
    return plan

def locate(row):
    old = Path('run_inputs/gfs_2019')/row.file_name
    return old if old.exists() else CACHE/row.file_name

def validate(data,row):
    with netcdf_file(io.BytesIO(data),mmap=False) as f:
        for name in VARS:
            variable = f.variables[name]
            axis = f.variables[variable.dimensions[0]]
            cycle = pd.Timestamp(axis.units.decode().split('since ')[-1])
            valid = cycle+pd.Timedelta(hours=float(axis[:][0]))
            assert cycle==row.cycle and valid==row.valid and variable.shape[0]==1,(cycle,valid,row)
            assert f.variables[variable.dimensions[1]].units==b'Pa'

def get(row):
    path=locate(row)
    if path.exists():
        data=path.read_bytes();validate(data,row)
    else:
        if not hasattr(local,'session'):
            local.session=requests.Session()
        params=dict(var=','.join(VARS),west=-139,east=-44,north=59,south=9,horizStride=4,
                    accept='netcdf3',time=row.valid.strftime('%Y-%m-%dT%H:%M:%SZ'))
        for attempt in range(5):
            try:
                r=local.session.get(row.source,params=params,timeout=(12,65))
                if r.status_code==429:
                    wait=int(r.headers.get('Retry-After','12'))
                    raise requests.HTTPError(f'429; retry in {wait}',response=r)
                r.raise_for_status()
                data=r.content;validate(data,row)
                tmp=path.with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(path)
                break
            except (requests.RequestException,ValueError,OSError) as exc:
                if attempt==4:raise
                delay=max(3*2**attempt,int(exc.response.headers.get('Retry-After','0')) if isinstance(exc,requests.HTTPError) and exc.response is not None and str(exc.response.headers.get('Retry-After','0')).isdigit() else 0)
                time.sleep(delay)
    return hashlib.sha256(data).hexdigest()

if __name__=='__main__':
    plan=archive_plan()
    plan.to_csv(ROOT/'weather_manifest.csv',index=False)
    # Prioritize the core 9- to 15-hour forecasts used for the controlled window comparison.
    rows=sorted(plan.itertuples(index=False),key=lambda r: (not locate(r).exists(),r.lead_h not in (9,12,15),r.valid))
    errors=[]
    with ThreadPoolExecutor(3) as pool:
        tasks={pool.submit(get,r):r for r in rows}
        for n,task in enumerate(as_completed(tasks),1):
            row=tasks[task]
            try: plan.loc[plan.file_name.eq(row.file_name),'sha256']=task.result()
            except Exception as e:
                errors.append(row.file_name);print('Failed',row.file_name,str(e)[:180],flush=True)
            if n%5==0 or n==len(rows): print(n,'of',len(rows),'checked;',len(errors),'failed',flush=True)
    plan.to_csv(ROOT/'weather_manifest.csv',index=False)
    if errors: raise RuntimeError(errors)
