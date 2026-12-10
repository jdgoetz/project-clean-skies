"""Score frozen feature ablations on identical 2024 cells and an equal 10% flight-distance budget."""
from pathlib import Path
import os
import json
import joblib,numpy as np,pandas as pd
from replay import logit
from evaluate_lead import operating_point, summarize, weights

ROOT=Path('feature_tests')
def main():
    plan=json.loads((ROOT/'selection.json').read_text())
    variants=plan['variants'];models={k:joblib.load(ROOT/'fits'/(k+'.joblib')) for k in variants}
    files=sorted((ROOT/'test_cells').glob('*.parquet'))
    assert len(files)==363 and len(pd.read_csv(ROOT/'test_availability.csv'))==len(files)
    parts=[]
    for path in files:
        frame=pd.read_parquet(path)
        out=frame[weights].copy();out['day']=int(path.stem)
        for key,(cols,m,cal) in models.items():
            out[key]=cal.predict_proba(logit(m.predict_proba(frame[cols])[:,1]))[:,1]
        parts.append(out)
    data=pd.concat(parts,ignore_index=True);del parts
    assert len(data)==2947246
    scores=[]; daily=[]
    for key in variants:
        z=data[['day',*weights,key]].rename(columns={key:'score'})
        boundary=operating_point(z);s=summarize(z,*boundary);assert np.isclose(s['traffic_share'],.10)
        fit=json.loads((ROOT/'fits'/(key+'.json')).read_text())
        scores.append(dict(variant=key,cv_segment_capture=fit['cv_capture'],**s))
        for date,block in z.groupby('day'):
            daily.append(dict(variant=key,date=date,area_weight=block.positive_cell_area_weight.sum(),**summarize(block,*boundary)))
    scores=pd.DataFrame(scores)
    baseline=scores.query("variant=='baseline'").iloc[0]
    saved=pd.read_csv(Path(os.environ.get('CLEAN_SKIES_TIMING_DATA','experiment_notebooks/data')).parent/'ten_minute_results.csv').set_index('lead_minutes').loc[10]
    assert np.isclose(baseline.area_capture,saved.area_capture,atol=1e-9,rtol=0)
    scores['delta_points']=100*(scores.area_capture-baseline.area_capture)
    scores.to_csv(ROOT/'scores.csv',index=False);pd.DataFrame(daily).to_csv(ROOT/'daily.csv',index=False)
    print(scores[['variant','cv_segment_capture','area_capture','km_capture','delta_points']].to_string(index=False),flush=True)
if __name__=='__main__':main()
