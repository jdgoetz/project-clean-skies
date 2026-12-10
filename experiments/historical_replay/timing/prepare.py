"""Build cutoff-verified inputs from the completed one-hour study and NOAA archive."""
from pathlib import Path
from email.utils import parsedate_to_datetime
import sys
import hashlib
import numpy as np
import pandas as pd
import joblib
import eccodes
import pyarrow as pa
import pyarrow.parquet as pq
from pycontrails.physics import units
sys.path.extend(['.', 'lead2024', 'cb2024', 'humidity'])
from evaluate_lead import read_grid
from get_test import request

import argparse
from shutil import copyfile

parser = argparse.ArgumentParser(description="Build inputs for the historical forecast lead comparison.")
parser.add_argument("--output-dir", type=Path, default=Path("timing/data"))
out = parser.parse_args().output_dir
out.mkdir(parents=True, exist_ok=True)
copyfile("humidity/scores.csv", out / "humidity_reference.csv")
days=pd.to_datetime(pd.read_csv('lead2024/out/comparison_dates.csv').date, utc=True)
lat, lon=np.arange(20,51), np.arange(-134,-62)
fields={'temp':('TMP',250,'t'),'humidity':('RH',250,'r'),'u':('UGRD',250,'u'),'v':('VGRD',250,'v'),'coarse_above':('RH',200,'r'),'coarse_below':('RH',300,'r')}
model=joblib.load('humidity/models.joblib')['coarse_profile']
joblib.dump(model,out/'three_altitude_model.joblib',compress=3)
weights_file=out/'benchmark_cells.parquet'
arrays=[]; records=[]; updates=[]
writer=None
for row, day in enumerate(days):
    ymd=day.strftime('%Y%m%d')
    raw=read_grid('adsb',ymd+'.pq').merge(read_grid('contrailwatch',ymd+'.pq'),on=['latitude','longitude'],how='outer',validate='one_to_one')
    small=raw[['latitude','longitude','flight_distance','attributed_flight_distance']].fillna(0).astype(float)
    small.insert(0,'date_index',np.int16(row))
    table=pa.Table.from_pandas(small,preserve_index=False)
    if writer is None:writer=pq.ParquetWriter(weights_file,table.schema,compression='zstd')
    writer.write_table(table)
    with np.load('lead2024/cache/gfs/'+ymd+'.npz') as base, np.load('humidity/test/'+ymd+'_1p00.npz') as prof:
        assert str(base['archive_time'])==str(prof['archive_utc']) and bool(prof['used'])
        assert np.array_equal(base['humidity'],prof['rh250'].ravel())
        cube=np.stack([base[k].reshape(31,72) for k in ['temp','humidity','u','v']]+[prof['rh200'],prof['rh300']])
        arrays.append(cube)
        stamp=pd.Timestamp(str(base['archive_time'])); cycle=int(base['cycle'])
        assert stamp<=day+pd.Timedelta(hours=17)
        early=row;late=row;late_cycle=cycle;late_stamp=stamp
        if cycle<12:
            url=f'https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{ymd}/12/atmos/gfs.t12z.pgrb2.1p00.f006'
            lines=[s.split(':') for s in request(url+'.idx').text.splitlines()]
            offsets={(l[3],l[4]):(int(l[1]),int(lines[i+1][1])-1) for i,l in enumerate(lines[:-1]) if l[2]=='d='+ymd+'12' and l[5]=='6 hour fcst'}
            pieces=[]; hash_all=hashlib.sha256()
            ranges=[offsets[var,str(level)+' mb'] for var,level,_ in fields.values()]
            start=min(a for a,b in ranges);end=max(b for a,b in ranges)
            response=request(url+f'?slice={start}-{end}',{'Range':f'bytes={start}-{end}'})
            assert response.status_code==206 and response.headers['Content-Range'].startswith(f'bytes {start}-{end}/')
            newer=pd.Timestamp(parsedate_to_datetime(response.headers['Last-Modified']))
            assert newer>day+pd.Timedelta(hours=17)
            if newer<=day+pd.Timedelta(hours=17,minutes=50):
                for (var,level,code),(a,b) in zip(fields.values(),ranges):
                    msg=response.content[a-start:b-start+1];hash_all.update(msg)
                    h=eccodes.codes_new_from_message(msg)
                    try:
                        get=lambda k:eccodes.codes_get(h,k)
                        assert (get('shortName'),get('level'),get('dataDate'),get('dataTime'),get('validityDate'),get('validityTime'))==(code,level,int(ymd),1200,int(ymd),1800)
                        assert (get('Ni'),get('Nj'),get('jScansPositively'),get('iScansNegatively'),get('alternativeRowScanning'),get('longitudeOfFirstGridPointInDegrees'),get('latitudeOfFirstGridPointInDegrees'))==(360,181,0,0,0,0.,90.)
                        val=eccodes.codes_get_array(h,'values').reshape(181,360)[np.ix_(90-lat,lon%360)].astype('float32')
                        assert np.isfinite(val).all() and (val!=get('missingValue')).all()
                        pieces.append(val)
                    finally:eccodes.codes_release(h)
                late=len(days)+len(updates);late_cycle=12;late_stamp=newer;updates.append(np.stack(pieces))
                print(ymd,newer,'replaced',flush=True)
        records.append(dict(date=day.date(),hour_grid=early,ten_grid=late,hour_cycle=cycle,ten_cycle=late_cycle,hour_archived=stamp.isoformat(),ten_archived=late_stamp.isoformat(),hour_archive_range_sha256=str(base['data_sha256']),ten_archive_fields_sha256=hash_all.hexdigest() if late!=early else ''))
writer.close()
arrays.extend(updates)
np.savez_compressed(out/'forecast_inputs.npz',values=np.stack(arrays),fields=list(fields),lat=lat,lon=lon,altitude=float(units.pl_to_m(250)))
pd.DataFrame(records).to_csv(out/'timing_manifest.csv',index=False)
print('Packaged',len(records),'days and',len(arrays),'grids')
