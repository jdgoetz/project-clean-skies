from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests,datetime as dt, json, xml.etree.ElementTree as ET, gzip, collections
from urllib.parse import urlencode

def get_goes(day,sat):
    out=[]
    for channel in ('C11','C14','C15'):
        # ABI radiances needed for the open contrail-detection imagery
        prefix=f'ABI-L1b-RadC/{day:%Y}/{day:%j}/18/OR_ABI-L1b-RadC-M6{channel}'
        url=f'https://noaa-goes{sat}.s3.amazonaws.com/'
        r=requests.get(url,params={'list-type':'2','max-keys':1,'prefix':prefix},timeout=20);r.raise_for_status()
        e=ET.fromstring(r.content);item=e.find('{*}Contents')
        if item is None: raise ValueError(f'No {channel} scan for {day}')
        key=item.findtext('{*}Key')
        out.append({'source':f'NOAA GOES-{sat} {channel}','date':str(day),'url':url+key,'bytes':int(item.findtext('{*}Size'))})
    return out
def get_trace(day):
    u=f'https://samples.adsbexchange.com/readsb-hist/{day:%Y/%m/%d}/180000Z.json.gz'
    r=requests.get(u,timeout=30);r.raise_for_status()
    j=json.loads(gzip.decompress(r.content) if r.content[:2]==b'\x1f\x8b' else r.content)
    d=[{k:a.get(k) for k in ['hex','flight','lat','lon','alt_baro','seen_pos']} for a in j['aircraft'] if isinstance(a.get('alt_baro'),(int,float)) and a['alt_baro']>=29000 and a.get('flight','').strip() and 20<=a.get('lat',0)<=50 and -134<=a.get('lon',0)<=-63]
    return {'source':'ADS-B Exchange sample','date':str(day),'url':u,'reported_timestamp':j.get('now'),'in_box_cruise_aircraft':len(d),'example':d[:2]}
def main():
 days=[dt.date(2025,1,1),dt.date(2026,10,1)]
 jobs=[(get_goes,(days[0],16)),(get_goes,(days[1],19)),(get_trace,(days[0],)),(get_trace,(days[1],))]
 with ThreadPoolExecutor(4) as ex:
    futs=[ex.submit(fn,*args) for fn,args in jobs]
    out=[]
    for f in futs:
      try:
        o=f.result();out.extend(o if isinstance(o,list) else [o])
      except Exception as e:print(e,flush=True)
 Path('results/source_spot_checks.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=1)[:6000])
if __name__=='__main__':main()
