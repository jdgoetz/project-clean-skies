"""Write 250 hPa forecasts and verify quality-screened public flight samples (no implied labels)."""
from pathlib import Path
import json,joblib,numpy as np,pandas as pd
from scipy.interpolate import RegularGridInterpolator
from pycontrails.physics import units,thermo
from recent_weather import LAT,LON
from replay import add_clock, logit
import pyarrow as pa, pyarrow.parquet as pq
OUT=Path('results')
cols,h,c=joblib.load('run_inputs/weather_only.joblib')
dates=pd.date_range('2025-01-01','2026-12-09',tz='UTC'); summaries=[]; pos=[];store=None
for day in dates:
    date=day.strftime('%Y%m%d');x=np.load(f'run_inputs/gfs_recent/{date}.npz')
    valid=day+pd.Timedelta(hours=18);cutoff=day+pd.Timedelta(hours=12)
    assert pd.Timestamp(str(x['archive_time']))<=cutoff
    frame=pd.DataFrame({k:x[k] for k in ['temp','humidity','u','v']})
    frame['lat']=LAT;frame['lng']=LON;frame['altitude']=float(units.pl_to_m(250))
    clock=pd.Series([valid]*len(frame));add_clock(frame,clock)
    risk=c.predict_proba(logit(h.predict_proba(frame[cols])[:,1]))[:,1];flag=x['pcr'].astype(bool)
    assert np.isfinite(risk).all() and ((risk>=0)&(risk<=1)).all()
    max_rhi=float(np.max(thermo.rhi(x['specific_humidity'].astype('f8'),x['temp'].astype('f8'),25000.)))
    g=pd.DataFrame({'valid_utc':clock,'lat':LAT.astype('int8'),'lon':LON.astype('int16'),'pressure_hpa':np.int16(250),'pcr':flag,'weather_score':risk.astype('float32')})
    tab=pa.Table.from_pandas(g,preserve_index=False)
    if store is None:store=pq.ParquetWriter(OUT/'daily_250hpa_predictions.parquet',tab.schema,compression='zstd')
    store.write_table(tab)
    summaries.append(dict(valid_utc=valid,cutoff_utc=cutoff,cycle_utc=int(x['cycle']) if 'cycle' in x.files else 6,archive_modified_utc=str(x['archive_time']),field_sha256=str(x['data_sha256']),cells=len(g),pcr_cells=int(flag.sum()),max_rhi=max_rhi,mean_weather_score=float(risk.mean())))
    path=Path('run_inputs/tracks_'+date+'.pq')
    if path.exists():
        tracks=pd.read_parquet(path)
        cruise_ft=frame.altitude.iloc[0]/.3048
        tracks=tracks.loc[(tracks.alt_start-cruise_ft).abs().le(650)&(tracks.alt_end-cruise_ft).abs().le(650)].copy()
        q=np.c_[(tracks.lat_start+tracks.lat_end)/2,(tracks.lon_start+tracks.lon_end)/2];interp=lambda z,method:RegularGridInterpolator((np.arange(20,51),np.arange(-134,-62)),z.reshape(31,72),method=method,bounds_error=False,fill_value=np.nan)(q)
        vals=interp(risk,'linear'); raw=interp(flag.astype(float),'nearest')
        assert np.isfinite(vals).all() and np.isfinite(raw).all()
        pos.append(dict(date=str(day.date()),total_track_segments=len(pd.read_parquet(path)),near_250hpa_segments=len(tracks),near_250hpa_track_km=float(tracks.distance_km.sum()),mean_weather_score=float(vals.mean()),physics_positive_segments=int(raw.sum()),observation_status='unknown'))
store.close();pd.DataFrame(summaries).to_csv(OUT/'daily_250hpa_summary.csv',index=False)
pd.DataFrame(pos).to_csv(OUT/'monthly_near_250hpa_predictions.csv',index=False)
print('Days',len(dates),'grid forecasts',sum(r['cells'] for r in summaries),'pcr flags',sum(r['pcr_cells'] for r in summaries),'max rhi',max(r['max_rhi'] for r in summaries),'observed aircraft samples',sum(r['near_250hpa_segments'] for r in pos))
