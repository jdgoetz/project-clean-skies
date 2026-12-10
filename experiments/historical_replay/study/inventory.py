import asyncio
import aiohttp
import pandas as pd
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
from urllib.parse import urlencode
root=Path(__file__).resolve().parent
def stamp(year):return int(datetime(year,1,1,tzinfo=timezone.utc).timestamp())
async def main():
  async with aiohttp.ClientSession(trust_env=True,timeout=aiohttp.ClientTimeout(total=45)) as s:
    async def scan(year,src):
      p='v1/'+src+'/'; rows=[]; token=None
      while True:
        params={'prefix':p,'startOffset':p+str(stamp(year)), 'endOffset':p+str(stamp(year+1)),'matchGlob':p+'*_350.pq','fields':'nextPageToken,items(name,size)','maxResults':'1000'}
        if token: params['pageToken']=token
        u='https://storage.googleapis.com/storage/v1/b/contrailbench-public-data/o?'+urlencode(params)
        for attempt in range(3):
          try:
            async with s.get(u) as r:
              r.raise_for_status();data=await r.json();break
          except Exception:
            if attempt==2:raise
            await asyncio.sleep(2**attempt)
        for item in data.get('items',[]):
          f=item['name'].split('/')[-1];ts,level=f.split('_')
          if level!='350.pq':raise ValueError('Flight-level filter failed')
          tm=pd.Timestamp(int(ts),unit='s',tz='UTC')
          if tm.year!=year:raise ValueError('Date filter failed')
          rows.append((tm,src,int(item['size'])))
        token=data.get('nextPageToken')
        if not token:break
      print(year,src,len(rows),flush=True)
      return rows
    sources=('adsb','contrailwatch','iagos','gruan')
    jobs=await asyncio.gather(*(scan(y,src) for y in [2023,2024,2025,2026] for src in sources))
    data=pd.DataFrame(sum(jobs,[]),columns=['valid_utc','source','object_bytes'])
    assert not data.duplicated(['valid_utc','source']).any()
    data.to_csv(root/'FL350_archive_inventory.csv',index=False)
    selfcheck=data.groupby(['source',data.valid_utc.dt.year]).size(); print(selfcheck)
    wide=data.assign(found=1).pivot(index='valid_utc',columns='source',values='found')
    for a,b in [('2024-01-01','2024-06-30'),('2024-07-02','2024-10-07'),('2024-10-09','2024-12-31')]:
      part=wide.loc[a:b];print(a,b,len(part),part.notna().all(axis=1).sum(),part.count().to_dict(),flush=True)
asyncio.run(main())
