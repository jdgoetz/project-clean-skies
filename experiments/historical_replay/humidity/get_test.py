"""Retrieve cutoff-verified GRIB humidity fields for all 363 paired evaluation dates."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from email.utils import parsedate_to_datetime
from pathlib import Path
import hashlib,threading,time
import pandas as pd
import numpy as np
import eccodes,requests

ROOT=Path('humidity/test')
LEVELS=(200,250,300)
local=threading.local()

def request(url,headers=None):
    if not hasattr(local,'session'):local.session=requests.Session()
    for i in range(5):
        try:
            r=local.session.get(url,headers=headers,timeout=(10,40))
            r.raise_for_status()
            return r
        except requests.RequestException as err:
            if i==4:raise
            wait=err.response.headers.get('Retry-After','0') if err.response is not None else '0'
            time.sleep(max(2**i,int(wait) if wait.isdigit() else 0))

def get_product(day,tag):
    key=day.strftime('%Y%m%d')
    fname=ROOT/f'{key}_{tag}.npz'
    if fname.exists():return
    with np.load(f'lead2024/cache/gfs/{key}.npz') as base:
        cycle=int(base['cycle']);stamp=str(base['archive_time'])
    step=1 if tag=='1p00' else .25
    url=f'https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{key}/{cycle:02}/atmos/gfs.t{cycle:02}z.pgrb2.{tag}.f{18-cycle:03}'
    idx=request(url+'.idx')
    lines=[l.split(':') for l in idx.text.splitlines()]
    offsets={int(l[4].split()[0]):(int(l[1]),int(lines[i+1][1])-1) for i,l in enumerate(lines[:-1])
             if l[3]=='RH' and l[4] in [f'{p} mb' for p in LEVELS] and l[2]=='d='+key+f'{cycle:02}' and l[5]==f'{18-cycle} hour fcst'}
    assert set(offsets)==set(LEVELS),(day,tag,offsets)
    arrays={}; sha=hashlib.sha256();cutoff=day+pd.Timedelta(hours=17)
    for level in LEVELS:
        first,last=offsets[level]
        r=request(url+f'?slice={first}-{last}',{'Range':f'bytes={first}-{last}'})
        assert r.status_code==206 and r.headers['Content-Range'].startswith(f'bytes {first}-{last}/')
        modified=parsedate_to_datetime(r.headers['Last-Modified'])
        if pd.Timestamp(modified)>cutoff:
            if tag=='1p00':raise RuntimeError(f'Baseline weather publication mismatch: {day} {tag}')
            arrays={'used':False,'archive_utc':modified.isoformat(),'cycle':cycle}
            break
        if tag=='1p00':assert pd.Timestamp(stamp)==pd.Timestamp(modified)
        raw=r.content;sha.update(raw)
        assert len(raw)==last-first+1 and raw.startswith(b'GRIB') and raw.endswith(b'7777')
        handle=eccodes.codes_new_from_message(raw)
        try:
            def g(k):return eccodes.codes_get(handle,k)
            assert (g('dataDate'),g('dataTime'),g('validityDate'),g('validityTime'),g('level'),g('shortName'))==(int(key),cycle*100,int(key),1800,level,'r')
            assert (g('iDirectionIncrementInDegrees'),g('jDirectionIncrementInDegrees'),g('latitudeOfFirstGridPointInDegrees'),g('longitudeOfFirstGridPointInDegrees'),g('jScansPositively'),g('iScansNegatively'),g('alternativeRowScanning'))==(step,step,90.,0.,0,0,0)
            lat=np.arange(20,50+step/2,step);lon=np.arange(-134,-63+step/2,step)
            value=eccodes.codes_get_array(handle,'values').reshape(g('Nj'),g('Ni'))[np.ix_(np.rint((90-lat)/step).astype(int),np.rint((lon%360)/step).astype(int))]
            assert np.isfinite(value).all() and (value!=g('missingValue')).all()
            arrays['rh'+str(level)]=value.astype('float32')
        finally:eccodes.codes_release(handle)
    else:
        arrays.update(archive_utc=modified.isoformat(),cycle=cycle,used=True,sha256=sha.hexdigest())
        if tag=='1p00':
            with np.load(f'lead2024/cache/gfs/{key}.npz') as base:
                assert np.array_equal(arrays['rh250'].ravel(),base['humidity'])
    tmp=fname.with_suffix('.tmp.npz');np.savez_compressed(tmp,**arrays);tmp.replace(fname)

if __name__=='__main__':
    ROOT.mkdir(parents=True,exist_ok=True)
    days=pd.to_datetime(pd.read_csv('lead2024/out/comparison_dates.csv').date,utc=True)
    errors=[]
    with ThreadPoolExecutor(18) as pool:
        jobs={pool.submit(get_product,d,tag):(d,tag) for d in days for tag in ('1p00','0p25')}
        for i,future in enumerate(as_completed(jobs),1):
            try:future.result()
            except Exception as exc:errors.append((jobs[future],str(exc)));print('ERROR',jobs[future],repr(exc),flush=True)
            if i%75==0:print(i,'/',len(jobs),'products checked',flush=True)
    if errors:raise RuntimeError(f'{len(errors)} products failed; rerun to use cache')
    records=[]
    for d in days:
        for tag in ('1p00','0p25'):
            with np.load(ROOT/f'{d:%Y%m%d}_{tag}.npz') as z:
                records.append(dict(date=d.date(),resolution=tag,cycle=int(z['cycle']),used=bool(z['used']),
                                    archive_utc=str(z['archive_utc']),sha256=str(z['sha256']) if z['used'] else ''))
    pd.DataFrame(records).to_csv('humidity/test_weather.csv',index=False)
