"""Attach independent ADSB.lol telemetry to the published AF6113 observation using time and route."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests,os,time,gzip,tarfile,json
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist

archive=Path('run_inputs/2025-02-12.tar')
doc=pd.read_csv('run_inputs/af6113_observed_points.csv')
trg=pd.to_datetime(doc.time_utc,utc=True).astype('int64')
target=np.array([pd.Timestamp(x,tz='UTC').timestamp() for x in doc.time_utc])
def fetch():
    url='https://api.github.com/repos/adsblol/globe_history_2025/releases/tags/v2025.02.12-planes-readsb-prod-0'
    r=requests.get(url,timeout=20); r.raise_for_status(); assets=sorted(r.json()['assets'],key=lambda a:a['name'])
    total=sum(a['size'] for a in assets);done=archive.with_suffix('.ok')
    if done.exists() and archive.stat().st_size==total:return
    chunks=[];off=0
    for a in assets:
        # Resolve the public release URL once per part.
        rr=requests.get(a['browser_download_url'],headers={'Range':'bytes=0-511'},stream=True,timeout=60);rr.raise_for_status();download=rr.url;rr.close()
        for lo in range(0,a['size'],16000000):
            hi=min(a['size'],lo+16000000)-1
            chunks.append((download,lo,hi,off+lo))
        off+=a['size']
    with archive.open('wb') as f:f.truncate(total)
    fd=os.open(archive,os.O_WRONLY)
    def chunk(job):
        link,lo,hi,pos=job
        for attempt in range(3):
            try:
                response=requests.get(link,headers={'Range':f'bytes={lo}-{hi}'},timeout=(20,75))
                if response.status_code!=206 or not response.headers.get('Content-Range','').startswith(f'bytes {lo}-{hi}/'):raise ValueError(f'invalid range {response.status_code} at {lo}')
                if len(response.content)!=hi-lo+1:raise ValueError('range size')
                os.pwrite(fd,response.content,pos);return
            except Exception:
                if attempt==2:raise
                time.sleep(2**attempt)
    try:
        with ThreadPoolExecutor(6) as ex:
            for n,_ in enumerate(ex.map(chunk,chunks),1):
                if n%30==0:print('Downloaded chunks',n,len(chunks),flush=True)
    finally:os.close(fd)
    done.write_text(str(total))
def match():
    scores=[]
    with tarfile.open(archive,'r:') as tf:
        for m in tf:
            if 'trace' not in m.name or not m.name.endswith('.json'):continue
            raw=tf.extractfile(m).read()
            try:rec=json.loads(gzip.decompress(raw) if raw[:2]==b'\x1f\x8b' else raw)
            except (ValueError,OSError):continue
            trace=rec.get('trace') or []
            if len(trace)<5:continue
            base=float(rec['timestamp'])
            # Coordinates at the start of the attributed portion, within 2 minutes and ~15 km.
            if not any(len(row)>3 and abs(base+row[0]-target[0])<=120 and abs(row[1]-doc.lat.iloc[0])<0.13 and abs(row[2]-doc.lon.iloc[0])<0.16 for row in trace):continue
            nearby=[row for row in trace if target[0]-200<=base+row[0]<=target[-1]+200 and isinstance(row[3],(float,int))]
            if len(nearby)<4:continue
            values=np.asarray([[base+row[0],row[1],row[2],row[3]] for row in nearby])
            values=values[np.argsort(values[:,0])]
            idx=np.abs(values[:,0,None]-target[None,:]).argmin(axis=0);delta=np.abs(values[idx,0]-target)
            match=(delta<=45)
            lat=np.interp(target,values[:,0],values[:,1]);lon=np.interp(target,values[:,0],values[:,2])
            km=111.2*np.sqrt((doc.lat-lat)**2+((doc.lon-lon)*np.cos(np.deg2rad(doc.lat)))**2)
            if match.sum()>=15:
                scores.append((float(np.median(km[match])),rec.get('icao'),int(match.sum()),float(np.max(km[match])),values[idx,3].tolist(),sorted({str(row[8].get('flight','')).strip() for row in trace if len(row)>8 and isinstance(row[8],dict) and row[8].get('flight')})))
    scores.sort(); print('Candidate matches',[(x[:4],x[5]) for x in scores[:8]],flush=True)
    if not scores or scores[0][0]>2 or (len(scores)>1 and scores[1][0]-scores[0][0]<3):return
    best=scores[0]
    q=doc.copy();q['baro_altitude_ft_at_nearest_track_point']=best[4];q['icao_hex']=best[1];q['flight']='AF6113';q['attribution_source']='published Contrails.org example, Google observations';q['independent_track']='ADS-B.lol';q.to_csv('results/AF6113_positive_example.csv',index=False)
    print('Positive example',len(q),'rows, altitude range',min(best[4]),max(best[4]),flush=True)
if __name__=='__main__':fetch();match()
