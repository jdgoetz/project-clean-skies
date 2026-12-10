"""Match new features to the original training rows and the same 2024 evaluation cells."""
from pathlib import Path
import os
import argparse
import joblib, numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq
from scipy.interpolate import RegularGridInterpolator
from pycontrails.physics import units
from replay import add_clock
from features import Weather, extract, GROUPS

ROOT=Path('feature_tests')
BUNDLE=Path(os.environ.get('CLEAN_SKIES_TIMING_DATA','experiment_notebooks/data'))
def train():
    rows=pd.read_parquet('full28/matched.parquet',columns=['timestamp','lat','lng','altitude','window','humidity','u','v'])
    groups=rows.groupby(pd.to_datetime(rows.timestamp,unit='s',utc=True).dt.round('3h')).indices
    added=pd.DataFrame(np.nan,index=rows.index,columns=sum(GROUPS.values(),[]))
    coverage=[]
    for r in pd.read_csv('full28/weather_manifest.csv',parse_dates=['valid','cycle']).itertuples(index=False):
        ix=groups[r.valid]; cells=rows.iloc[ix]; pressure=units.m_to_pl(cells.altitude.to_numpy())
        prefix=ROOT/'cache/train'/r.cycle.strftime('%Y%m%d%H')
        now=Path(str(prefix)+f'_{r.lead_h:03}.npz');then=Path(str(prefix)+f'_{r.lead_h+3:03}.npz')
        with np.load(now) as a,np.load(then) as b:
            assert pd.Timestamp(str(a['valid']))==r.valid and pd.Timestamp(str(b['valid']))==r.valid+pd.Timedelta(hours=3)
            assert pd.Timestamp(str(a['cycle']))==pd.Timestamp(str(b['cycle']))==r.cycle
            def met(data):return Weather(data,data['lat'],data['lon']-360,pressure)
            now=met(a);lat=cells.lat.to_numpy();lon=cells.lng.to_numpy()
            for field,original in [('rh','humidity'),('u','u'),('v','v')]:
                np.testing.assert_allclose(now.sample(field,lat,lon),cells[original],rtol=0,atol=1e-5)
            result=extract(now,met(b),lat,lon)
            coverage.append(dict(window=r.window,valid=r.valid,cycle=r.cycle,rows=len(ix),archive_sha=str(a['sha256']),forward_sha=str(b['sha256']),
                                 **{k:int(np.isfinite(v).sum()) for k,v in result.items()}))
        for k,v in result.items():added.loc[ix,k]=v
    assert len(rows)==1738307
    assert added[['omega','divergence','vorticity','path_mean_rh','path_end_rh']].notna().all().all()
    for k in ['cover','snow','ice']:assert added[k].notna().any()
    rows[['timestamp','lat','lng','altitude']].join(added).to_parquet(ROOT/'training_features.parquet',compression='zstd')
    pd.DataFrame(coverage).to_csv(ROOT/'train_coverage.csv',index=False)
    print('Valid training rows by field:',added.count().to_dict(),flush=True)

def test():
    dates=pd.read_csv(BUNDLE/'timing_manifest.csv')
    weights=pq.ParquetFile(BUNDLE/'benchmark_cells.parquet')
    with np.load(BUNDLE/'forecast_inputs.npz') as base:
        cubes=base['values'];axes=(base['lat'],base['lon']);keys=base['fields'].tolist();altitude=float(base['altitude'])
    modelcols=joblib.load(BUNDLE/'three_altitude_model.joblib')[0]
    ROOT.joinpath('test_cells').mkdir(exist_ok=True)
    audit=[]
    for i,row in dates.iterrows():
        day=pd.Timestamp(row.date,tz='UTC'); key=day.strftime('%Y%m%d')
        raw=weights.read_row_group(i).to_pandas();xy=raw[['latitude','longitude']].to_numpy()
        assert raw.date_index.eq(i).all()
        lat,lon=xy.T;grid=cubes[row.ten_grid]
        vals={k:RegularGridInterpolator(axes,v)(xy) for k,v in zip(keys,grid)}
        with np.load(ROOT/'cache/test'/f'{key}_18.npz') as a, np.load(ROOT/'cache/test'/f'{key}_21.npz') as b:
            cutoff=day+pd.Timedelta(hours=17,minutes=50)
            for inputs in [a,b]:
                assert int(inputs['cycle'])==row.ten_cycle and bool(inputs['available'])
                assert pd.Timestamp(str(inputs['archive_time']))<=cutoff
            def met(d):return Weather(d,np.arange(10,60),np.arange(-145,-49),None)
            now=met(a)
            for k,new in [('rh','humidity'),('u','u'),('v','v')]:
                np.testing.assert_allclose(now.sample(k,lat,lon),vals[new],atol=1e-8)
            vals.update(extract(now,met(b),lat,lon))
            audit.append(dict(date=row.date,cycle=row.ten_cycle,cutoff=cutoff,weather_18utc=str(a['archive_time']),weather_21utc=str(b['archive_time'])))
        frame=pd.DataFrame(vals);frame['lat'],frame['lng']=lat,lon
        frame['altitude']=altitude;add_clock(frame,pd.Series(day+pd.Timedelta(hours=18),index=frame.index))
        frame=frame[modelcols+sum(GROUPS.values(),[])]
        assert np.isfinite(frame).all().all()
        frame['traffic_km']=raw.flight_distance/1000;frame['attributed_km']=raw.attributed_flight_distance/1000
        frame['positive_cell_area_weight']=np.where(raw.attributed_flight_distance>0,np.cos(np.deg2rad(lat)),0.)
        frame.to_parquet(ROOT/'test_cells'/f'{key}.parquet',index=False,compression='zstd')
    pd.DataFrame(audit).to_csv(ROOT/'test_availability.csv',index=False)
    print('Prepared',len(audit),'dates',flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('split',choices=['train','test'])
    if parser.parse_args().split=='train':train()
    else:test()
