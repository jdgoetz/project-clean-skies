"""One daily forecast, 250 hPa, western hemisphere subset, archive timestamp checked."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import datetime as dt
from email.utils import parsedate_to_datetime
import time
import hashlib
import io
import json
import threading
import requests
import numpy as np
import pandas as pd

BASE = Path("run_inputs/gfs_recent")
VARIABLES = {"TMP":"temp", "RH":"humidity", "SPFH":"specific_humidity", "UGRD":"u", "VGRD":"v"}
lat,lon=np.meshgrid(np.arange(20,51.),np.arange(-134,-62.),indexing="ij")
LAT,LON=lat.ravel(),lon.ravel()
II,JJ=(90-LAT).astype(int),(LON%360).astype(int)
local = threading.local()
def fetch_day(day, cycle=6):
    import eccodes
    from pycontrails import GeoVectorDataset
    from pycontrails.models.pcr import PCR
    file=BASE / (day.strftime("%Y%m%d")+".npz")
    if file.exists():return
    date=day.strftime("%Y%m%d")
    url=f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{date}/{cycle:02}/atmos/gfs.t{cycle:02}z.pgrb2.1p00.f{18-cycle:03}"
    valid=day+pd.Timedelta(hours=18)
    cutoff=day+pd.Timedelta(hours=12)
    if not hasattr(local,'http'):local.http=requests.Session()
    for attempt in range(3):
        try:
            idx=local.http.get(url+".idx",timeout=24);idx.raise_for_status()
            lines=[x.split(":") for x in idx.text.splitlines()]
            offsets={l[3]:(int(l[1]),int(lines[i+1][1])-1) for i,l in enumerate(lines[:-1])
                     if l[4]=="250 mb" and l[3] in VARIABLES and l[2]=="d="+date+f"{cycle:02}" and l[5]==f"{18-cycle} hour fcst"}
            if set(offsets)!=set(VARIABLES):raise ValueError("Missing upper-air fields")
            first=min(x[0] for x in offsets.values());last=max(x[1] for x in offsets.values())
            r=local.http.get(url+f"?slice={first}-{last}",headers={"Range":f"bytes={first}-{last}"},timeout=35);r.raise_for_status()
            if r.status_code!=206 or not r.headers.get("Content-Range","").startswith(f"bytes {first}-{last}/"):
                raise ValueError("Invalid GFS byte range")
            modified=parsedate_to_datetime(r.headers['Last-Modified'])
            if modified>cutoff:
                if cycle==6:return fetch_day(day,cycle=0)
                raise ValueError(f"File archived after cutoff: {modified.isoformat()}")
            vals={}
            for var,(a,b) in offsets.items():
                raw=r.content[a-first:b-first+1]
                if raw[:4]!=b'GRIB' or raw[-4:]!=b'7777':raise ValueError("Incomplete GRIB message")
                g=eccodes.codes_new_from_message(raw)
                try:
                    get=lambda k:eccodes.codes_get(g,k)
                    if (get('Ni'),get('Nj'),get('latitudeOfFirstGridPointInDegrees'),get('longitudeOfFirstGridPointInDegrees'),get('jScansPositively'),get('iScansNegatively'),get('alternativeRowScanning'))!=(360,181,90.,0.,0,0,0):raise ValueError("Unexpected grid")
                    if (get('dataDate'),get('dataTime'),get('validityDate'),get('validityTime'),get('level'))!=(int(date),cycle*100,int(date),1800,250):raise ValueError("Invalid forecast header")
                    field=eccodes.codes_get_array(g,'values').reshape(181,360)[II,JJ]
                    if not np.isfinite(field).all() or np.any(field==get('missingValue')):raise ValueError("Missing field")
                    vals[VARIABLES[var]]=field.astype('float32')
                finally:eccodes.codes_release(g)
            temp=vals["temp"].astype(float);q=vals["specific_humidity"].astype(float)
            v=GeoVectorDataset(longitude=LON,latitude=LAT,level=np.full(len(LAT),250.),time=np.full(len(LAT),valid.tz_localize(None).to_datetime64()))
            v["air_temperature"]=temp
            v["specific_humidity"]=q
            out=PCR().eval(v)
            vals['pcr']=out['pcr'].astype('uint8')
            vals['archive_time']=modified.isoformat()
            vals['cycle']=cycle
            vals['data_sha256']=hashlib.sha256(r.content).hexdigest()
            np.savez_compressed(file.with_suffix('.tmp.npz'),**vals)
            file.with_suffix('.tmp.npz').replace(file);return
        except Exception as e:
            if attempt==2:raise
            time.sleep(1+attempt)
if __name__=="__main__":
    dates=pd.date_range("2025-01-01","2026-12-09",tz="UTC",freq="D")
    print("Target",len(dates),"days",len(LAT),"cells per day",flush=True)
    with ThreadPoolExecutor(max_workers=12) as pool:
        tasks={pool.submit(fetch_day,d):d for d in dates}
        for n,f in enumerate(as_completed(tasks),1):
            try:f.result()
            except Exception as e:print("FAIL",tasks[f],type(e).__name__,e,flush=True)
            if n%50==0:print("Completed",n,flush=True)
