"""Cache current and three-hour-forward GFS fields for the ten-minute regional replay."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from email.utils import parsedate_to_datetime
from pathlib import Path
import os
import threading, time
import requests, numpy as np, pandas as pd, eccodes

ROOT=Path('feature_tests/cache/test')
STATE=threading.local()
LAT=np.arange(10,60); LON=np.arange(-145,-49)
FIELDS={'omega':'VVEL','ice':'ICMR','snow':'SNMR','cover':'TCDC','u':'UGRD','v':'VGRD','rh':'RH'}
def get(url,headers=None):
    if not hasattr(STATE,'s'):STATE.s=requests.Session()
    for i in range(5):
        try:
            r=STATE.s.get(url,headers=headers,timeout=(10,32));r.raise_for_status();return r
        except requests.RequestException:
            if i==4:raise
            time.sleep(1+i*2)
def fetch(row, hour):
    date=row.date.replace('-',''); cycle=int(row.ten_cycle); lead=hour-cycle
    path=ROOT/f'{date}_{hour}.npz'
    if path.exists():return
    url=f'https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{date}/{cycle:02}/atmos/gfs.t{cycle:02}z.pgrb2.1p00.f{lead:03}'
    idx=get(url+'.idx'); lines=[x.split(':') for x in idx.text.splitlines()]
    cutoff=pd.Timestamp(row.date,tz='UTC')+pd.Timedelta(hours=17,minutes=50)
    fields=FIELDS if hour==18 else {k:FIELDS[k] for k in ['u','v','rh']}
    offsets={l[3]:(int(l[1]),int(lines[i+1][1])-1) for i,l in enumerate(lines[:-1])
             if l[2]=='d='+date+f'{cycle:02}' and l[4]=='250 mb' and l[5]==f'{lead} hour fcst' and l[3] in fields.values()}
    assert set(offsets)==set(fields.values()),(date,hour,offsets.keys())
    a=min(v[0] for v in offsets.values());b=max(v[1] for v in offsets.values())
    r=get(url+f'?slice={a}-{b}',{'Range':f'bytes={a}-{b}'})
    assert r.status_code==206 and r.headers['Content-Range'].startswith(f'bytes {a}-{b}/')
    stamp=pd.Timestamp(parsedate_to_datetime(r.headers['Last-Modified']))
    arrays=dict(archive_time=stamp.isoformat(),cycle=cycle,available=stamp<=cutoff)
    if hour==18:assert stamp==pd.Timestamp(row.ten_archived) and stamp<=cutoff
    if stamp<=cutoff:
        for field,var in fields.items():
            lo,hi=offsets[var];h=eccodes.codes_new_from_message(r.content[lo-a:hi-a+1])
            try:
                read=lambda k:eccodes.codes_get(h,k)
                assert (read('dataDate'),read('dataTime'),read('validityDate'),read('validityTime'),read('level'),read('Ni'),read('Nj'),read('jScansPositively'),read('iScansNegatively'),read('latitudeOfFirstGridPointInDegrees'),read('longitudeOfFirstGridPointInDegrees'))==(int(date),cycle*100,int(date),hour*100,250,360,181,0,0,90.,0.)
                grid=eccodes.codes_get_array(h,'values').reshape(181,360)[np.ix_(90-LAT,LON%360)]
                assert np.isfinite(grid).all() and (grid!=read('missingValue')).all()
                arrays[field]=grid.astype('float32')
            finally:eccodes.codes_release(h)
    tmp=path.with_suffix('.tmp.npz');np.savez_compressed(tmp,**arrays);tmp.replace(path)
if __name__=='__main__':
    ROOT.mkdir(exist_ok=True,parents=True)
    m=pd.read_csv(Path(os.environ.get('CLEAN_SKIES_TIMING_DATA','experiment_notebooks/data'))/'timing_manifest.csv')
    with ThreadPoolExecutor(20) as pool:
        jobs={pool.submit(fetch,row,h):(row.date,h) for row in m.itertuples(index=False) for h in [18,21]}
        errors=[]
        for i,f in enumerate(as_completed(jobs),1):
            try:f.result()
            except Exception as e:errors.append((jobs[f],repr(e)));print(errors[-1],flush=True)
            if i%100==0:print(i,'of',len(jobs),flush=True)
        if errors:raise RuntimeError(errors[:10])
