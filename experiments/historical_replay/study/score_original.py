"""Run the repository's original training entry point; retain its fitted estimators for an inference check."""
import json
from pathlib import Path
from unittest.mock import patch
import sys
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from contrail_lab import ml

base=Path(__file__).resolve().parent
repo=Path(sys.argv[1])
run_dir=base/'fixture_run'
fixture=repo/'data/synthetic/ml_segments.csv'
official=repo/'reports/ml_demo'
fitted_trees=[]
fitted_logistics=[]
def capture_fit(cls, target):
    original=cls.fit
    def capture(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        target.append(self)
        return result
    return capture
with patch.object(LogisticRegression,'fit',capture_fit(LogisticRegression,fitted_logistics)), patch.object(HistGradientBoostingClassifier,'fit',capture_fit(HistGradientBoostingClassifier,fitted_trees)):
    replay=ml.run_experiment(fixture,run_dir)

expected=pd.read_csv(official/'test_predictions.csv')
actual=pd.read_csv(run_dir/'test_predictions.csv')
pd.testing.assert_frame_equal(actual,expected,atol=1e-12,rtol=1e-10)
train,_,test=ml.split_data(pd.read_csv(fixture))
simple,calibrator=fitted_logistics
tree,=fitted_trees
def predict(frame):
    return pd.DataFrame({'raw_forecast':frame.forecast_probability.to_numpy(),
        'logistic_recalibration':simple.predict_proba(ml.logit(frame.forecast_probability))[:,1],
        'boosted_and_calibrated':calibrator.predict_proba(ml.logit(tree.predict_proba(frame[ml.FEATURES])[:,1]))[:,1]})
np.testing.assert_allclose(predict(test),expected[['raw_forecast','logistic_recalibration','boosted_and_calibrated']],rtol=1e-10,atol=1e-12)
weather=pd.read_csv(base/'real_weather.csv')
google=pd.read_csv(base/'prospective_google.csv')
points=[(40.75,-73.75),(42,-87.75),(33,-97),(39.75,-104.75),(34,-118.25)]
rows=[]
for row in google.to_dict('records'):
    for i,(lat,lon) in enumerate(points,1):
        rows.append({**{k:row[k] for k in ['valid_utc','grid_verified_utc','forecast_reference_utc']},'latitude':lat,'longitude':lon,'forecast_probability':row['p'+str(i)]})
real=pd.DataFrame(rows).merge(weather,on=['valid_utc','latitude','longitude'],validate='one_to_one')
valid=pd.to_datetime(real.valid_utc,utc=True)
receipt=pd.to_datetime(real.grid_verified_utc,utc=True)
issue=pd.to_datetime(real.forecast_reference_utc,utc=True)
gfs_available=pd.to_datetime(real.gfs_archive_modified_utc,utc=True)
assert (issue<=receipt).all() and (gfs_available<=receipt).all() and (receipt<valid).all()
real['forecast_lead_hours']=(valid-issue).dt.total_seconds()/3600
assert len(real)==15 and np.isfinite(real[ml.FEATURES]).all().all() and real.cloud_fraction.between(0,1).all()
scores=predict(real)
assert np.isfinite(scores).all().all() and scores.ge(0).all().all() and scores.le(1).all().all()
result=pd.concat([real,scores],axis=1)
result['label_status']='pending; no verified flight or outcome at these fixed grid points'
result.to_csv(base/'forward_model_outputs.csv',index=False)
control={'reference_test_rows':len(test),'reference_metrics':replay['metrics'],'reference_input_sha256':replay['input_sha256'],'reference_checked_cells':3*len(test),'real_inference_rows':len(real),'outside_fixture_train_ranges':{c:int((~real[c].between(train[c].min(),train[c].max())).sum()) for c in ml.FEATURES}}
(base/'model_checks.json').write_text(json.dumps(control,indent=2))
print(json.dumps(control,indent=2));print(scores.agg(['min','max']).to_string())
