"""Extract neighboring pressure-level humidity at each original labeled flight segment."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
from scipy.io import netcdf_file
from scipy.interpolate import RegularGridInterpolator as RGI
from pycontrails.physics import units

ROOT=Path('humidity')
source=pd.read_parquet('full28/matched.parquet',columns=['timestamp','lat','lng','altitude','humidity'])
plan=pd.read_csv(ROOT/'train_weather.csv',parse_dates=['cycle','valid'])
groups=source.groupby(pd.to_datetime(source.timestamp,unit='s',utc=True).dt.round('3h')).indices
names=['coarse_above','coarse_below','fine_center','fine_above','fine_below']
added=pd.DataFrame(np.nan,index=source.index,columns=names)
for row in plan.itertuples(index=False):
    ix=groups[row.valid];f=source.loc[ix];p0=units.m_to_pl(f.altitude.to_numpy())
    path=ROOT/'train'/row.file_name
    assert hashlib.sha256(path.read_bytes()).hexdigest()==row.quarter_rh_sha256
    with netcdf_file(path,mmap=False) as nc:
        v=nc.variables['Relative_humidity_isobaric']
        t,p,lat,lon=(nc.variables[k] for k in v.dimensions)
        data=v[0].astype(float);data[data>1e10]=np.nan
        for name,stride in [('coarse',4),('fine',1)]:
            interp=RGI((np.log(p[:].astype(float)),lat[::stride].astype(float),lon[::stride].astype(float)),data[:,::stride,::stride],bounds_error=True)
            for which,delta in [('center',0),('above',-50),('below',50)]:
                y=interp(np.c_[np.log((p0+delta)*100),f.lat.to_numpy(),f.lng.to_numpy()%360])
                if which=='center' and name=='coarse':
                    assert np.allclose(y,f.humidity,rtol=0,atol=1e-8),(row.file_name,float(np.max(np.abs(y-f.humidity))))
                else:added.loc[ix,name+'_'+which]=y
assert len(added)==1738307 and np.isfinite(added).all().all()
# Exact timestamp and coordinate keys preserve alignment with the original release.
pd.concat([source[['timestamp','lat','lng','altitude']],added],axis=1).to_parquet(
    ROOT/'humidity_features.parquet',index=False,compression='zstd',compression_level=5,
    row_group_size=125000,use_dictionary=False,use_byte_stream_split=True)
print('Verified native grids and joined',len(added),'complete profiles',flush=True)
