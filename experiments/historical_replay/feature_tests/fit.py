"""Compare feature groups with whole-window cross-validation before evaluating any 2024 cells."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse, json, os, subprocess, sys
import joblib, numpy as np, pandas as pd
from sklearn.base import clone
from replay import top_observed, logit
from features import GROUPS

ROOT=Path('feature_tests')
OUT=ROOT/'fits'
BASE=Path(os.environ.get('CLEAN_SKIES_TIMING_DATA','experiment_notebooks/data'))/'three_altitude_model.joblib'
def fit_one(name, groups):
    OUT.mkdir(exist_ok=True,parents=True)
    path=OUT/(name+'.joblib')
    record=OUT/(name+'.json')
    if path.exists() and record.exists() and json.loads(record.read_text())['groups']==groups:
        return
    basecols,frozen,cal=joblib.load(BASE)
    cols=[*basecols,*[v for group in groups for v in GROUPS[group]]]
    prepared=ROOT/'prepared_training.parquet'
    if prepared.exists():
        frame=pd.read_parquet(prepared,columns=['match','fold',*cols])
        x=frame[cols];y=frame.match.to_numpy();folds=frame.fold
        assert len(frame)==1738307 and set(folds.unique())=={1,2,3,4}
        del frame
    else:
        keys=['timestamp','lat','lng','altitude']
        base=pd.read_parquet('full28/matched.parquet',columns=list(dict.fromkeys(['window','match',*keys,*[c for c in basecols if not c.startswith('coarse_')]])))
        rh=pd.read_parquet('humidity/humidity_features.parquet',columns=[*keys,'coarse_above','coarse_below'])
        assert base[keys].equals(rh[keys])
        frame=base.join(rh[['coarse_above','coarse_below']]); del rh,base
        if groups:
            added=pd.read_parquet(ROOT/'training_features.parquet',columns=keys+cols[len(basecols):])
            assert frame[keys].equals(added[keys])
            frame=frame.join(added[cols[len(basecols):]]);del added
        manifest=pd.read_csv('full28/split_manifest.csv').query("model=='all_28_windows'").set_index('window')
        folds=frame.window.map(manifest.calibration_fold);assert folds.nunique()==4 and folds.notna().all()
        x=frame[cols];y=frame.match.to_numpy();del frame
    oof=np.full(len(y),np.nan);metrics=[]
    for f in sorted(folds.unique()):
        hold=(folds==f).to_numpy()
        tree=clone(frozen).fit(x.loc[~hold],y[~hold])
        oof[hold]=tree.predict_proba(x.loc[hold])[:,1]
        metrics.append(dict(fold=int(f),matches=int(y[hold].sum()),capture=float(top_observed(y[hold],oof[hold]))))
        print(name, 'completed historical fold', int(f), flush=True)
    assert np.isfinite(oof).all()
    cv=float(np.average([r['capture'] for r in metrics],weights=[r['matches'] for r in metrics]))
    calibrator=clone(cal).fit(logit(oof),y)
    assert calibrator.coef_.item()>0
    if groups:estimator=clone(frozen).fit(x,y)
    else:estimator=frozen;np.testing.assert_allclose(calibrator.coef_,cal.coef_,atol=1e-8)
    tmp=path.with_suffix('.tmp');joblib.dump((cols,estimator,calibrator if groups else cal),tmp,compress=3);tmp.replace(path)
    report=dict(variant=name,groups=groups,features=cols,cv_capture=cv,folds=metrics,rows=len(y))
    (OUT/(name+'.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(name,'historical CV',round(cv,6),flush=True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--one');p.add_argument('groups',nargs='*');args=p.parse_args()
    if args.one:return fit_one(args.one,args.groups)
    # Independent fit processes keep estimator memory private. Each run checkpoints after all folds.
    variants={'baseline':[], **{g:[g] for g in GROUPS},'all':list(GROUPS)}
    def run(pair):
        name,groups=pair
        subprocess.run([sys.executable,__file__,'--one',name,*groups],check=True)
    with ThreadPoolExecutor(int(os.getenv('FEATURE_WORKERS','2'))) as pool:list(pool.map(run,variants.items()))
    def score(k):return json.loads((OUT/(k+'.json')).read_text())['cv_capture']
    ordered=sorted(GROUPS,key=lambda k:(-score(k),k))
    selected=[k for k in ordered[:3] if score(k)>score('baseline')]
    # Also consider a sparse combination, capped at three groups by their positive single-group gains.
    if len(selected)>=2:
        run(('selected_subset',selected));variants['selected_subset']=selected
    winner=min(variants,key=lambda k:(-score(k),len(variants[k]),k))
    (ROOT/'selection.json').write_text(json.dumps(dict(metric='positive-count-weighted held-fold segment capture at 10% of segments',top_three_positive=selected,cv_choice=winner,variants=variants),indent=2)+'\n')
    print('Selected by historical CV:',winner,flush=True)
if __name__=='__main__':main()
