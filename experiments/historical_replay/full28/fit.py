"""Train the controlled window comparisons before scoring any 2024 observations."""
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.base import clone
from replay import logit

ROOT=Path('full28')
base_models=joblib.load('seasonal/models.joblib')
reference=base_models['all_seasons_12_days']
features,template,cal_template=reference
data=pd.read_parquet(ROOT/'matched.parquet')
all_windows=np.sort(data.window.unique())
calibration_window=all_windows[-1]
baseline_dates=pd.read_csv('seasonal/split_manifest.csv').query("model=='all_seasons_12_days' and role=='train'").date.to_list()
assert len(all_windows)==28 and len(baseline_dates)==12 and calibration_window=='2020-03-19'
assert pd.to_datetime(data.timestamp,unit='s',utc=True).max().year==2020

def tree_for(mask):
    return clone(template).fit(data.loc[mask,features],data.loc[mask,'match'])
def calibration(scores,labels):
    estimator=clone(cal_template).fit(logit(scores),labels)
    assert estimator.coef_.item()>0
    return estimator

models={'original_12_windows':reference}
manifest=[]
for name,win in [('12_complete_windows',baseline_dates),('27_plus_1',all_windows[:-1])]:
    train=data.window.isin(win)
    held=data.window.eq(calibration_window)
    assert not (held&train).any() and data.loc[train,'window'].max()<calibration_window
    model=tree_for(train)
    scores=model.predict_proba(data.loc[held,features])[:,1]
    models[name]=(features,model,calibration(scores,data.loc[held,'match']))
    for window in win: manifest.append((name,window,'train',''))
    manifest.append((name,calibration_window,'calibrate',''))
    print('Fitted', name, 'training segments', int(train.sum()),flush=True)
# Each historical segment gets a calibration score from a tree that never saw that window.
# Fold memberships are deterministic and assigned before 2024 outcomes are scored.
oof=np.full(len(data),np.nan)
fold_by_window={w:i%4 for i,w in enumerate(all_windows)}
fold_ids=data.window.map(fold_by_window)
for fold in range(4):
    hold=fold_ids.eq(fold)
    tree=tree_for(~hold)
    oof[hold]=tree.predict_proba(data.loc[hold,features])[:,1]
    print('Finished historical calibration fold',fold+1,'of 4',flush=True)
assert np.isfinite(oof).all()
models['all_28_windows']=(features,tree_for(data.window.notna()),calibration(oof,data.match))
for window,fold in fold_by_window.items():manifest.append(('all_28_windows',window,'train with out-of-fold calibration',fold+1))
pd.DataFrame(manifest,columns=['model','window','role','calibration_fold']).to_csv(ROOT/'split_manifest.csv',index=False)
joblib.dump(models,ROOT/'models.joblib',compress=3)
print('Fitted all 28',flush=True)
