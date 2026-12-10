"""Read just the six needed GRIB2 messages per forecast, preserving availability evidence."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
import math
import time
from urllib.request import Request, urlopen
import eccodes as ec
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent
sites = [(40.75,-73.75),(42,-87.75),(33,-97),(39.75,-104.75),(34,-118.25)]
runs = [('2024053112',12),('2024060512',12),('2024093012',12)]+[('2026120918',f) for f in (24,30,36)]
def url_for(run, lead):
    return f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{run[:8]}/{run[8:]}/atmos/gfs.t{run[8:]}z.pgrb2.0p25.f{lead:03}"
def retrieve(url, start=None, stop=None, head=False):
    h={} if start is None else {'Range':f'bytes={start}-{stop}'}
    if start is not None: url += f'?part={start}'
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers=h,method='HEAD' if head else 'GET'),timeout=25) as r:
                if start is not None and (r.status!=206 or not r.headers.get('Content-Range','').startswith(f'bytes {start}-{stop}/')):
                    raise RuntimeError('Unexpected range response')
                return (b'' if head else r.read()),parsedate_to_datetime(r.headers['Last-Modified'])
        except Exception:
            if attempt==2:raise
            time.sleep(1+attempt)
def get_met(spec):
    run,lead=spec
    url=url_for(run,lead)
    raw,_=retrieve(url+'.idx')
    lines=[l.split(':') for l in raw.decode().splitlines()]
    fields={}
    for n,line in enumerate(lines[:-1]):
        variable,level=line[3],line[4]
        if variable not in ('TMP','SPFH','TCDC') or level not in ('200 mb','250 mb'):continue
        assert line[2]=='d='+run and line[5]==f'{lead} hour fcst'
        start,stop=int(line[1]),int(lines[n+1][1])-1
        buf,modified=retrieve(url,start,stop)
        assert buf[:4]==b'GRIB' and buf[-4:]==b'7777'
        g=ec.codes_new_from_message(buf)
        try:
            assert ec.codes_get(g,'Ni')==1440 and ec.codes_get(g,'Nj')==721
            assert ec.codes_get(g,'iScansNegatively')==0 and ec.codes_get(g,'jScansPositively')==0 and ec.codes_get(g,'alternativeRowScanning')==0
            assert ec.codes_get(g,'latitudeOfFirstGridPointInDegrees')==90 and ec.codes_get(g,'longitudeOfFirstGridPointInDegrees')==0
            assert ec.codes_get(g,'dataDate')==int(run[:8]) and ec.codes_get(g,'dataTime')==int(run[8:])*100
            valid=pd.to_datetime(f"{ec.codes_get(g,'validityDate')}{ec.codes_get(g,'validityTime'):04d}",format='%Y%m%d%H%M',utc=True)
            assert valid==pd.to_datetime(run,format='%Y%m%d%H',utc=True)+pd.Timedelta(hours=lead)
            ids=[int(round((90-lat)*4))*1440+int(round((lon%360)*4)) for lat,lon in sites]
            vals=np.asarray(ec.codes_get_double_elements(g,'values',ids))
            assert np.isfinite(vals).all() and np.all(vals!=ec.codes_get(g,'missingValue'))
            fields[(variable,int(level.split()[0]))]=vals
        finally:ec.codes_release(g)
    assert len(fields)==6 and modified < valid
    w=math.log(238.4/200)/math.log(250/200)
    t,q,c=[(1-w)*fields[var,200]+w*fields[var,250] for var in ('TMP','SPFH','TCDC')]
    e=q*23840/(.622+.378*q)
    eice=np.exp(9.550426 - 5723.265/t + 3.53068*np.log(t) - .00728332*t)
    assert np.all((t>170)&(t<290)) and np.all((c>=0)&(c<=100))
    return [dict(valid_utc=valid.isoformat(),latitude=lat,longitude=lon,flight_level=350,temperature_k=t[i],relative_humidity_ice=e[i]/eice[i],cloud_fraction=c[i]/100,gfs_init_utc=pd.to_datetime(run,format='%Y%m%d%H',utc=True).isoformat(),gfs_lead_hours=lead,gfs_archive_modified_utc=modified.isoformat(),grib_url=url) for i,(lat,lon) in enumerate(sites)]
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=6) as pool: blocks=list(pool.map(get_met,runs))
    df=pd.DataFrame(row for block in blocks for row in block)
    df.to_csv(root/'real_weather.csv',index=False)
    print(df[['valid_utc','gfs_archive_modified_utc','gfs_lead_hours']].drop_duplicates().to_string(index=False))
