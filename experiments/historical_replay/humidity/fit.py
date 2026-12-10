"""Fit only on the original 28 historical windows, keeping tree and fold settings fixed."""
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.base import clone
from replay import logit

ROOT=Path('humidity')
features,template,cal_template=joblib.load('full28/models.joblib')['all_28_windows']
source=pd.read_parquet('full28/matched.parquet')
profile=pd.read_parquet(ROOT/'humidity_features.parquet')
keys=['timestamp','lat','lng','altitude']
assert source[keys].equals(profile[keys])
d=pd.concat([source,profile.drop(columns=keys)],axis=1)
del source,profile
settings={
    'coarse_profile':[*features,'coarse_above','coarse_below'],
    'fine_center':['fine_center' if c=='humidity' else c for c in features],
    'fine_profile':['fine_center' if c=='humidity' else c for c in features]+['fine_above','fine_below']}
manifest=pd.read_csv('full28/split_manifest.csv').query("model=='all_28_windows'").set_index('window')
folds=d.window.map(manifest.calibration_fold)
assert folds.notna().all() and sorted(folds.unique())==[1,2,3,4]
models={'baseline':(features,template,cal_template)}
for name,cols in settings.items():
    x=d[cols];y=d.match
    oof=np.full(len(x),np.nan)
    for fold in sorted(folds.unique()):
        held=folds.eq(fold)
        estimator=clone(template).fit(x.loc[~held],y.loc[~held])
        oof[held]=estimator.predict_proba(x.loc[held])[:,1]
    assert np.isfinite(oof).all()
    calibrator=clone(cal_template).fit(logit(oof),y)
    assert calibrator.coef_.item()>0
    models[name]=(cols,clone(template).fit(x,y),calibrator)
    print(name,'fitted and calibrated',flush=True)
joblib.dump(models,ROOT/'models.joblib',compress=3)
