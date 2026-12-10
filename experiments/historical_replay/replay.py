"""Score the released Google research predictors and train independent/postprocessed baselines.
Raw input: gs://contrails_measurement_paper_data/contrail_bench_dataset.csv.
No forecast rows or labels are invented. Scoring weights each segment equally.
"""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from scipy.io import netcdf_file
from scipy.interpolate import RegularGridInterpolator
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

OUT=Path("results")
CORE=["lat","lng","altitude","solar_sin","solar_cos","season_sin","season_cos"]
GFS=["temp","humidity","u","v"]
def add_clock(frame,clock):
    solar=clock.dt.hour+clock.dt.minute/60+frame["lng"]/15
    annual=clock.dt.dayofyear/365.25
    frame["solar_sin"]=np.sin(2*np.pi*solar/24);frame["solar_cos"]=np.cos(2*np.pi*solar/24)
    frame["season_sin"]=np.sin(2*np.pi*annual);frame["season_cos"]=np.cos(2*np.pi*annual)
def logit(p):
    v=np.clip(p,1e-7,1-1e-7)
    return np.log(v/(1-v)).reshape(-1,1)
def top_observed(label,score,budget=.10):
    # Expected captured fraction under uniform tie breaking at the target segment budget.
    k=budget*len(label);cut=np.partition(score,len(score)-int(np.ceil(k)))[len(score)-int(np.ceil(k))]
    above=score>cut;tied=score==cut
    return (label[above].sum()+(k-above.sum())/tied.sum()*label[tied].sum())/label.sum()
def assess(df,names,title):
    clock=pd.to_datetime(df.timestamp,unit='s',utc=True);day=clock.dt.strftime('%Y-%m-%d')
    train=clock<'2019-10-01'; val=(clock>='2019-10-01')&(clock<'2020-01-01'); test=clock>='2020-01-01'
    y=df.match.to_numpy()
    splitinfo={k:{'rows':int(m.sum()),'matches':int(y[m].sum()),'dates':sorted(day[m].unique().tolist())} for k,m in [('train',train),('validation',val),('test',test)]}
    assert all(x['matches'] and len(x['dates']) for x in splitinfo.values())
    assert (clock[val].min()-clock[train].max())>pd.Timedelta(days=1) and (clock[test].min()-clock[val].max())>pd.Timedelta(days=1)
    outputs={'Published Google research score':df.ML_score.to_numpy()[test],
             'Published unmodified CoCiP score':df.cocip_ef_lw.to_numpy()[test]}
    models={}
    kinds={'Weather only':names,'Weather plus physics':names+['cocip_ef_lw'],'Corrected Google':names+['ML_score']}
    for model,cols in kinds.items():
        h=HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,learning_rate=.07,l2_regularization=3,early_stopping=False,random_state=42)
        h.fit(df.loc[train,cols],y[train])
        calibrator=LogisticRegression(C=1,random_state=42).fit(logit(h.predict_proba(df.loc[val,cols])[:,1]),y[val])
        outputs[model]=calibrator.predict_proba(logit(h.predict_proba(df.loc[test,cols])[:,1]))[:,1]
        models[model]=(cols,h,calibrator)
    scores=[]
    for model,score in outputs.items():
        assert np.isfinite(score).all()
        scores.append(dict(model=model,matched_segment_capture_at_10pct=top_observed(y[test],score),average_precision=average_precision_score(y[test],score),roc_auc=roc_auc_score(y[test],score),test_segments=int(test.sum()),satellite_matches=int(y[test].sum()),test_dates=int(day[test].nunique())))
    pd.DataFrame(scores).to_csv(OUT/(title+'_metrics.csv'),index=False)
    dates=[]
    for date in sorted(day[test].unique()):
        mask=(day[test]==date).to_numpy()
        for model,score in outputs.items():
            dates.append(dict(date=date,model=model,segments=int(mask.sum()),matched_segments=int(y[test][mask].sum()),capture_top_decile=top_observed(y[test][mask],score[mask])))
    pd.DataFrame(dates).to_csv(OUT/(title+'_per_date.csv'),index=False)
    (OUT/(title+'_splits.json')).write_text(json.dumps(splitinfo,indent=2))
    if title=='archived_gfs':joblib.dump(models['Weather only'], 'run_inputs/weather_only.joblib')
    print(title,splitinfo,flush=True);print(pd.DataFrame(scores).to_string(index=False),flush=True)
def join_gfs(df,clock):
    from pycontrails.physics import units
    names=["Temperature_isobaric","Relative_humidity_isobaric","u-component_of_wind_isobaric","v-component_of_wind_isobaric"]
    bins=clock.dt.round('3h');blocks=[]
    for path in sorted(Path('run_inputs/gfs_2019').glob('*.nc')):
        t=pd.to_datetime(path.stem,format='%Y%m%d_%H',utc=True)
        mask=(bins==t)
        block=df.loc[mask].copy()
        if block.empty:continue
        with netcdf_file(path,mmap=False) as nc:
            tref=nc.variables[nc.variables['Temperature_isobaric'].dimensions[0]];unit=tref.units.decode();init=pd.Timestamp(unit.split('since ')[-1]);valid=init+pd.Timedelta(hours=float(tref[:][0]))
            if valid!=t or init.hour!=6:raise ValueError('Incorrect valid time')
            for var,alias in zip(names,GFS):
                v=nc.variables[var];axes=[nc.variables[key][:].astype(float) for key in v.dimensions[1:]]; p,lat,lon=axes
                if getattr(nc.variables[v.dimensions[1]],'units')!=b'Pa':raise ValueError('Unexpected pressure unit')
                grid=np.array(v[0],dtype=float);grid[grid>1e10]=np.nan
                coords=np.c_[np.log(units.m_to_pl(block.altitude.to_numpy())*100),block.lat,block.lng%360]
                field=RegularGridInterpolator((np.log(p),lat,lon),grid,bounds_error=False,fill_value=np.nan)
                block[alias]=field(coords)
        blocks.append(block)
    joined=pd.concat(blocks).dropna(subset=GFS)
    return joined.sort_values('timestamp')
def main():
    df=pd.read_csv('public_data/contrail_bench_dataset.csv');assert df.match.dtype==bool
    assert not df.duplicated(['lat','lng','altitude','timestamp']).any()
    clock=pd.to_datetime(df.timestamp,unit='s',utc=True)
    add_clock(df,clock)
    assess(df,CORE+['rh'],'published_features')
    joined=join_gfs(df,clock)
    assess(joined,CORE+GFS,'archived_gfs')
if __name__=='__main__':main()
