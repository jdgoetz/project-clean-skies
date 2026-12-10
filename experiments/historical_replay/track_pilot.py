"""Monthly public track sample and geostationary scene inventories; no contrail label inferred."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
import io,gzip,json,datetime as dt,xml.etree.ElementTree as ET,time
import requests
import numpy as np
import pandas as pd
from check_sources import get_goes
OUT=Path("results")
def positions(day,clock):
    url=f"https://samples.adsbexchange.com/readsb-hist/{day:%Y/%m/%d}/{clock}Z.json.gz"
    r=requests.get(url,timeout=32);r.raise_for_status();obj=json.loads(gzip.decompress(r.content) if r.content[:2]==b"\x1f\x8b" else r.content)
    exp=pd.Timestamp(str(day.date())+' '+clock[:2]+':'+clock[2:4]+':00',tz='UTC').timestamp()
    assert abs(obj['now']-exp)<10
    rows=[]
    for a in obj["aircraft"]:
        alt=a.get("alt_baro");seen=a.get("seen_pos",999999)
        if not isinstance(alt,(float,int)) or not 29000<=alt<=41000 or not 0<=seen<=10:continue
        if not 20<=a.get('lat',0)<=50 or not -134<=a.get('lon',0)<=-63:continue
        hexid=a.get('hex','');callsign=a.get('flight','').strip()
        if not callsign or len(hexid)!=6:continue
        rows.append((hexid,callsign,a['lat'],a['lon'],alt,obj['now']-seen))
    return pd.DataFrame(rows,columns=['aircraft','callsign','lat','lon','alt','time']).drop_duplicates(['aircraft','callsign'],keep=False)
def sample_day(day):
    for attempt in range(3):
        try:
            a,b=positions(day,'175500'),positions(day,'180000')
            joined=a.merge(b,on=['aircraft','callsign'],suffixes=('_start','_end'),validate='one_to_one')
            dt_s=joined.time_end-joined.time_start
            la1,la2=np.deg2rad(joined.lat_start),np.deg2rad(joined.lat_end)
            delta=np.sin((la2-la1)/2)**2+np.cos(la1)*np.cos(la2)*np.sin(np.deg2rad(joined.lon_end-joined.lon_start)/2)**2
            joined['distance_km']=2*6371.0088*np.arcsin(np.sqrt(delta.clip(0,1)))
            joined=joined[(dt_s.between(280,320)) & ((joined.distance_km/dt_s).between(.12,.34))]
            sat=16 if day.date()<dt.date(2025,4,4) else 19
            scenes=get_goes(day.date(),sat)
            joined['date']=day.strftime('%Y-%m-%d');joined['label_status']='unknown'
            joined.to_parquet('run_inputs/tracks_'+day.strftime('%Y%m%d')+'.pq',index=False)
            return dict(date=day.strftime('%Y-%m-%d'),segments=len(joined),track_km=joined.distance_km.sum(),satellite=sat,goes_band_objects=len(scenes),satellite_labels=0,scene_C11=scenes[0]['url'],scene_C14=scenes[1]['url'],scene_C15=scenes[2]['url'])
        except Exception as e:
            if attempt==2:return dict(date=day.strftime('%Y-%m-%d'),error=str(e)[:260])
            time.sleep(1+attempt)
if __name__=='__main__':
    with ThreadPoolExecutor(6) as pool: dates=list(pool.map(sample_day,pd.date_range('2025-01-01','2026-12-01',freq='MS')))
    a=pd.DataFrame(dates);a.to_csv(OUT/'monthly_track_and_imagery_coverage.csv',index=False)
    print(a[['date','segments','track_km','satellite_labels']].to_string(index=False));print('Total',a.segments.sum(),a.track_km.sum())
