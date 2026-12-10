"""Retrieve historical forecast fields with their original cycles and pressure-level availability."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib, io, time, threading
import xml.etree.ElementTree as ET
import requests, pandas as pd, numpy as np
from scipy.io import netcdf_file

ROOT=Path('feature_tests/cache/train')
VARS={'u':'u-component_of_wind_isobaric','v':'v-component_of_wind_isobaric','rh':'Relative_humidity_isobaric',
      'omega':'Vertical_velocity_pressure_isobaric','ice':'Ice_water_mixing_ratio_isobaric',
      'snow':'Snow_mixing_ratio_isobaric','cover':'Total_cloud_cover_isobaric'}
local=threading.local()
def get(url,params=None):
    if not hasattr(local,'s'):local.s=requests.Session()
    for attempt in range(6):
        try:
            r=local.s.get(url,params=params,timeout=(12,80));r.raise_for_status();return r
        except requests.RequestException as exc:
            if attempt==5:raise
            delay = exc.response.headers.get('Retry-After', '') if exc.response is not None else ''
            time.sleep(max(2**attempt, int(delay) if delay.isdigit() else 0))
def build(group):
    rows=list(group.itertuples(index=False))
    last=rows[-1]; extension=last._replace(valid=last.valid+pd.Timedelta(hours=3),lead_h=last.lead_h+3,
            source=last.source.replace(f'f{last.lead_h:03}.grib2',f'f{last.lead_h+3:03}.grib2'))
    rows=rows+[extension]
    if all((ROOT/f'{r.cycle:%Y%m%d%H}_{r.lead_h:03}.npz').exists() for r in rows):return
    # The April and late-2019 catalogues have different sets of pressure-level cloud fields.
    # Use one cached representative for each date range and validate the actual variables
    # and forecast headers in every downloaded NetCDF file.
    if rows[0].cycle < pd.Timestamp('2019-06-06',tz='UTC'):
        catalog_path=ROOT/'early_catalog.xml'
    elif rows[0].cycle >= pd.Timestamp('2019-06-25',tz='UTC'):
        catalog_path=ROOT/'late_catalog.xml'
    else:
        catalog_path=ROOT/f'{rows[0].cycle:%Y%m%d%H}_catalog.xml'
    if not catalog_path.exists():
        catalog_path.write_bytes(get(rows[0].source+'/dataset.xml').content)
    catalog=ET.parse(catalog_path).getroot()
    available={e.attrib.get('name') for e in catalog.iter() if e.tag.split('}')[-1]=='grid'}
    assert all(VARS[k] in available for k in ['u','v','rh','omega'])
    for i,row in enumerate(rows):
        path=ROOT/f'{row.cycle:%Y%m%d%H}_{row.lead_h:03}.npz'
        if path.exists():continue
        names={k:v for k,v in VARS.items() if v in available and (i<len(rows)-1 or k in ['u','v','rh'])}
        opts=dict(var=','.join(names.values()),west=-155,east=-25,north=69,south=0,
                  horizStride=4,accept='netcdf3',time=row.valid.strftime('%Y-%m-%dT%H:%M:%SZ'))
        raw=get(row.source,opts).content
        arrays={'cycle':row.cycle.isoformat(),'valid':row.valid.isoformat(),'sha256':hashlib.sha256(raw).hexdigest()}
        with netcdf_file(io.BytesIO(raw),mmap=False) as n:
            for key,name in names.items():
                v=n.variables[name]
                t,p,lat,lon=[n.variables[d] for d in v.dimensions]
                cycle=pd.Timestamp(t.units.decode().split('since ')[-1])
                assert cycle==row.cycle and cycle+pd.Timedelta(hours=float(t[:][0]))==row.valid
                assert p.units==b'Pa'
                levels=p[:].astype(float)/100
                choose=(levels>=100)&(levels<=500)
                grid=v[0][choose].astype('float32')
                grid[(abs(grid)>1e20) | (grid==getattr(v,'missing_value',np.nan))]=np.nan
                arrays[key]=grid;arrays['p_'+key]=levels[choose]
                arrays['lat']=lat[:].astype(float);arrays['lon']=lon[:].astype(float)
            assert min(arrays['lat'])<=1 and max(arrays['lat'])>=65
        tmp=path.with_suffix('.tmp.npz');np.savez_compressed(tmp,**arrays);tmp.replace(path)
if __name__=='__main__':
    ROOT.mkdir(parents=True,exist_ok=True)
    plan=pd.read_csv('full28/weather_manifest.csv',parse_dates=['cycle','valid']).sort_values('valid')
    with ThreadPoolExecutor(2) as pool:
        jobs={pool.submit(build,g):w for w,g in plan.groupby('window')}
        errors=[]
        for f in as_completed(jobs):
            try:f.result();print('Completed',jobs[f],flush=True)
            except Exception as e:errors.append((jobs[f],repr(e)));print('ERROR',errors[-1],flush=True)
        if errors:raise RuntimeError(errors)
