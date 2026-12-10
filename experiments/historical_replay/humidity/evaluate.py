"""Paired one-hour replay, including a separate retrospective seasonal-budget diagnostic."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator as RGI
from pycontrails.physics import units
from evaluate_lead import read_grid,lat_axis,lon_axis,operating_point,summarize,weights
from replay import add_clock,logit

ROOT=Path('humidity')
MODELS=joblib.load(ROOT/'models.joblib')
DAYS=pd.to_datetime(pd.read_csv('lead2024/out/comparison_dates.csv').date,utc=True)
SEASONS=['winter','spring','summer','fall']
REGIONS=['west','central','east']
FINE=(np.arange(20,50.01,.25),np.arange(-134,-62.99,.25))
COARSE=(lat_axis,lon_axis)

def provider_seasons():
    base=Path('cb2024/cache/bench')
    blocks=[]
    for name,cols in [('adsb',['adsb_dist','adsb_dist_in_forecast_pcr']),('contrailwatch',['observed_pcr_area','observed_pcr_area_in_forecast_pcr'])]:
        blocks.append(pd.concat([pd.read_parquet(base/f'contrails-org-{name}-contrailwatch-region'/(d.strftime('%Y%m%d')+'.pq'),
                                columns=['time','horizontal_buffer',*cols],filters=[('flight_level','=',340),('vertical_buffer_up','=',0),('vertical_buffer_down','=',0),('horizontal_buffer','in',[1,2])]) for d in DAYS]))
    joined=blocks[0].merge(blocks[1],on=['time','horizontal_buffer'],validate='one_to_one')
    lower,upper=[joined[joined.horizontal_buffer==b].drop(columns='horizontal_buffer').set_index('time').sort_index() for b in (1,2)]
    x,y=[d.adsb_dist_in_forecast_pcr.sum()/d.adsb_dist.sum() for d in (lower,upper)]
    mix=(.10-x)/(y-x)
    assert 0<=mix<=1
    peer=lower*(1-mix)+upper*mix
    assert peer.index.nunique()==363
    peer=peer.groupby([m%12//3 for m in pd.to_datetime(peer.index,utc=True).month]).sum()
    peer['budget']=peer.adsb_dist_in_forecast_pcr/peer.adsb_dist
    return peer

def cells(day):
    key=day.strftime('%Y%m%d');valid=day+pd.Timedelta(hours=18);cutoff=valid-pd.Timedelta(hours=1)
    raw=read_grid('adsb',key+'.pq').merge(read_grid('contrailwatch',key+'.pq'),on=['latitude','longitude'],how='outer',validate='one_to_one')
    xy=raw[['latitude','longitude']].to_numpy(); area=raw.attributed_flight_distance.fillna(0).to_numpy()/1000
    with np.load('lead2024/cache/gfs/'+key+'.npz') as base:
        assert pd.Timestamp(str(base['archive_time']))<=cutoff
        cycle=int(base['cycle'])
        met={k:RGI(COARSE,base[k].reshape(len(lat_axis),len(lon_axis)))(xy) for k in ('temp','humidity','u','v')}
    for tag,prefix,axes in [('1p00','coarse',COARSE),('0p25','fine',FINE)]:
        with np.load(ROOT/'test'/f'{key}_{tag}.npz') as grid:
            assert int(grid['cycle'])==cycle
            available=bool(grid['used']);stamp=pd.Timestamp(str(grid['archive_utc']))
            assert available==(stamp<=cutoff)
            if not available:assert tag=='0p25'
            for p,n in [(200,'above'),(250,'center'),(300,'below')]:
                met[prefix+'_'+n]=RGI(axes,grid['rh'+str(p)])(xy) if available else met['coarse_'+n]
    assert np.array_equal(met['coarse_center'],met['humidity'])
    frame=pd.DataFrame(met)
    frame['lat'],frame['lng']=xy.T
    frame['altitude']=float(units.pl_to_m(250))
    add_clock(frame,pd.Series(valid,index=frame.index))
    result=pd.DataFrame({'day':day.day_of_year,'season':day.month%12//3,
                         'region':np.digitize(xy[:,1],[-105,-90]),'traffic_km':raw.flight_distance.fillna(0).to_numpy()/1000,
                         'attributed_km':area,'positive_cell_area_weight':np.where(area>0,np.cos(np.deg2rad(xy[:,0])),0.)})
    for name,(cols,tree,cal) in MODELS.items():
        result[name]=cal.predict_proba(logit(tree.predict_proba(frame[cols])[:,1]))[:,1]
        assert np.isfinite(result[name]).all()
    return result

if __name__=='__main__':
    batches=[]
    for i,d in enumerate(DAYS,1):
        batches.append(cells(d))
        if i%100==0:print('Scored',i,'of 363 dates',flush=True)
    all_data=pd.concat(batches,ignore_index=True);del batches
    peer=provider_seasons()
    assert len(DAYS)==363==all_data.day.nunique()
    rows=[];daily=[];adjusted=[]
    for name in MODELS:
        z=all_data[['day','season','region',*weights,name]].rename(columns={name:'score'})
        annual=operating_point(z)
        metrics=summarize(z,*annual)
        rows.append(dict(model=name,group='annual',scope='all',**metrics))
        for i,g in z.groupby('day'):
            daily.append(dict(model=name,day=i,area_weight=g.positive_cell_area_weight.sum(),**summarize(g,*annual)))
        for col,scopes in [('season',SEASONS),('region',REGIONS)]:
            for i,g in z.groupby(col):
                rows.append(dict(model=name,group=col,scope=scopes[i],**summarize(g,*operating_point(g))))
        caught=flagged=0.
        for i,g in z.groupby('season'):
            budget=peer.loc[i,'budget']
            q=summarize(g,*operating_point(g,budget))
            assert np.isclose(q['traffic_share'],budget) and np.isclose(g.positive_cell_area_weight.sum()*772825036.00722,peer.loc[i,'observed_pcr_area'])
            caught+=q['area_capture']*peer.loc[i,'observed_pcr_area'];flagged+=q['flagged_km']
        assert np.isclose(flagged/metrics['traffic_km'],.10)
        adjusted.append(dict(model=name,area_capture=caught/peer.observed_pcr_area.sum(),traffic_share=.10))
    scores=pd.DataFrame(rows)
    assert np.allclose(scores.traffic_share,.1,rtol=1e-8)
    original=pd.read_csv('full28/scores.csv').query("model=='all_28_windows' and period=='Annual'").iloc[0]
    base=scores.query("model=='baseline' and group=='annual'").iloc[0]
    for key in ('area_capture','km_capture','attributed_km','traffic_km'):
        assert np.isclose(base[key],original[key],rtol=1e-8)
    assert np.isclose(adjusted[0]['area_capture'],.5778373694462777)
    scores.to_csv(ROOT/'scores.csv',index=False)
    pd.DataFrame(daily).to_csv(ROOT/'daily.csv',index=False)
    pd.DataFrame(adjusted).to_csv(ROOT/'seasonal_budget_diagnostic.csv',index=False)
    print(scores.query("group=='annual'")[['model','area_capture','km_capture']].to_string(index=False),flush=True)
