"""Retrieve the same archived GFS forecast cycles at native quarter-degree resolution."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from scipy.io import netcdf_file
import time, hashlib, requests, pandas as pd, io

ROOT=Path('humidity/train')
def fetch(row):
    path=ROOT/row.file_name
    params=dict(var='Relative_humidity_isobaric',west=-139,east=-44,north=59,south=9,horizStride=1,
                accept='netcdf3',time=row.valid.strftime('%Y-%m-%dT%H:%M:%SZ'))
    for attempt in range(5):
        try:
            if path.exists(): raw=path.read_bytes()
            else:
                response=requests.get(row.source,params=params,timeout=(10,65));response.raise_for_status()
                raw=response.content
            with netcdf_file(io.BytesIO(raw),mmap=False) as nc:
                rh=nc.variables['Relative_humidity_isobaric']
                axis,p,lat,lon=(nc.variables[k] for k in rh.dimensions)
                init=pd.Timestamp(axis.units.decode().split('since ')[-1])
                assert init==row.cycle and init+pd.Timedelta(hours=float(axis[:][0]))==row.valid
                assert p.units==b'Pa' and abs(lat[1]-lat[0])==0.25 and lon[1]-lon[0]==0.25
            if not path.exists():
                temp=path.with_suffix('.tmp');temp.write_bytes(raw);temp.replace(path)
            return hashlib.sha256(raw).hexdigest()
        except requests.RequestException as err:
            if attempt==4:raise
            retry=0 if err.response is None else err.response.headers.get('Retry-After','0')
            time.sleep(max(2**attempt,float(retry) if str(retry).isdigit() else 0))
if __name__=='__main__':
    ROOT.mkdir(parents=True,exist_ok=True)
    plan=pd.read_csv('full28/weather_manifest.csv',parse_dates=['cycle','valid'])
    with ThreadPoolExecutor(4) as pool:
        jobs={pool.submit(fetch,row):row.file_name for row in plan.itertuples(index=False)}
        for i,job in enumerate(as_completed(jobs),1):
            plan.loc[plan.file_name.eq(jobs[job]),'quarter_rh_sha256']=job.result()
            if i%12==0:print(i,'of',len(jobs),'training grids verified',flush=True)
    assert len(jobs)==84 and plan.quarter_rh_sha256.notna().all()
    plan.to_csv('humidity/train_weather.csv',index=False)
