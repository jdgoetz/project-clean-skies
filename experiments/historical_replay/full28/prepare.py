"""Match every labeled waypoint to forecast weather using the original interpolation."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
from scipy.io import netcdf_file
from scipy.interpolate import RegularGridInterpolator
from pycontrails.physics import units
from historical_weather import VARS
from replay import CORE, GFS, add_clock
from archive import ROOT, locate

def main():
    source=pd.read_csv('public_data/contrail_bench_dataset.csv',usecols=['timestamp','lat','lng','altitude','match'])
    assert source.match.dtype==bool and not source.duplicated(['timestamp','lat','lng','altitude']).any()
    clock=pd.to_datetime(source.timestamp,unit='s',utc=True)
    add_clock(source,clock)
    source['valid']=clock.dt.round('3h')
    plan=pd.read_csv(ROOT/'weather_manifest.csv',parse_dates=['cycle','valid'])
    assert len(plan)==84 and plan.sha256.notna().all()
    source=source.merge(plan[['window','valid']],on='valid',validate='many_to_one',how='left')
    assert source.window.notna().all()
    groups=source.groupby('valid',sort=False).indices
    for row in plan.itertuples(index=False):
        path=locate(row)
        assert hashlib.sha256(path.read_bytes()).hexdigest()==row.sha256
        ix=groups[row.valid]
        z=source.loc[ix]
        coords=np.c_[np.log(units.m_to_pl(z.altitude.to_numpy())*100),z.lat,z.lng%360]
        with netcdf_file(path,mmap=False) as f:
            for var,alias in zip(VARS,GFS,strict=True):
                v=f.variables[var]
                time_axis=f.variables[v.dimensions[0]]
                cycle=pd.Timestamp(time_axis.units.decode().split('since ')[-1])
                assert cycle==row.cycle and cycle+pd.Timedelta(hours=float(time_axis[:][0]))==row.valid
                p,lat,lon=[f.variables[key][:].astype(float) for key in v.dimensions[1:]]
                assert f.variables[v.dimensions[1]].units==b'Pa'
                grid=v[0].astype(float)
                grid[grid>1e10]=np.nan
                interp=RegularGridInterpolator((np.log(p),lat,lon),grid,bounds_error=False,fill_value=np.nan)
                source.loc[ix,alias]=interp(coords)
    counts=source.groupby('window').match.agg(source_rows='size',source_matches='sum')
    matched=source.dropna(subset=GFS).sort_values('timestamp')
    assert np.isfinite(matched[CORE+GFS]).all().all()
    joined=matched.groupby('window').match.agg(matched_rows='size',matched_positives='sum')
    counts=counts.join(joined)
    assert len(counts)==28 and counts.matched_positives.gt(0).all()
    counts['waypoints_without_weather']=counts.source_rows-counts.matched_rows
    counts.to_csv(ROOT/'window_coverage.csv')
    matched[['window','timestamp','match',*CORE,*GFS]].to_parquet(
        ROOT/'matched.parquet',index=False,compression='zstd',compression_level=6,
        row_group_size=125000,use_dictionary=['window'],use_byte_stream_split=['timestamp',*CORE,*GFS])
    print('windows',len(counts),'labeled segments',len(source),'with finite forecast weather',len(matched),
          'positive matches',int(matched.match.sum()),flush=True)
if __name__=='__main__':main()
