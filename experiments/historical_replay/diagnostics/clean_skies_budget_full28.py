from pathlib import Path
import pandas as pd
import numpy as np
import joblib
from scipy.interpolate import RegularGridInterpolator as RGI
from pycontrails.physics import units
from replay import add_clock, logit
from evaluate_lead import read_grid, lat_axis, lon_axis, operating_point, summarize, weights

def season(m): return ['winter','spring','summer','fall'][(m%12)//3]
our=pd.read_csv('full28/daily_scores.csv').query("model=='all_28_windows'").set_index('date').sort_index()
days=pd.to_datetime(our.index,utc=True)
base=Path('cb2024/cache/bench')
def peer_data(source,fields):
    return pd.concat([pd.read_parquet(base/f'contrails-org-{source}-contrailwatch-region'/(d.strftime('%Y%m%d')+'.pq'),
        columns=['time','horizontal_buffer',*fields],filters=[('flight_level','=',340),('vertical_buffer_up','=',0),
        ('vertical_buffer_down','=',0),('horizontal_buffer','in',[1,2])]) for d in days],ignore_index=True)
q=peer_data('adsb',['adsb_dist_in_forecast_pcr','adsb_dist']).merge(peer_data('contrailwatch',['observed_pcr_area_in_forecast_pcr','observed_pcr_area']),on=['time','horizontal_buffer'],validate='one_to_one')
p=[q[q.horizontal_buffer==b].drop(columns='horizontal_buffer').set_index('time').sort_index() for b in (1,2)]
lo,hi=[f.adsb_dist_in_forecast_pcr.sum()/f.adsb_dist.sum() for f in p]
frac=(.10-lo)/(hi-lo)
assert 0<=frac<=1
peer=p[0]*(1-frac)+p[1]*frac
peer.index=pd.to_datetime(peer.index,utc=True)
peer=peer.groupby([season(x.month) for x in peer.index]).sum()
den=peer.observed_pcr_area.sum()
target=peer.adsb_dist_in_forecast_pcr/peer.adsb_dist
cols,tree,cal=joblib.load('full28/models.joblib')['all_28_windows']
ours_captured=0; total_flag=0
for s,t in target.items():
    frames=[]
    for day in [d for d in days if season(d.month)==s]:
        key=day.strftime('%Y%m%d')
        raw=read_grid('adsb',key+'.pq').merge(read_grid('contrailwatch',key+'.pq'),on=['latitude','longitude'],how='outer',validate='one_to_one')
        pts=raw[['latitude','longitude']].to_numpy()
        with np.load('lead2024/cache/gfs/'+key+'.npz') as w:
            assert pd.Timestamp(str(w['archive_time']))<=day+pd.Timedelta(hours=17)
            met={k:RGI((lat_axis,lon_axis),w[k].reshape(len(lat_axis),len(lon_axis)))(pts) for k in ('temp','humidity','u','v')}
        x=pd.DataFrame(met); x['lat'],x['lng']=pts.T;x['altitude']=float(units.pl_to_m(250))
        add_clock(x,pd.Series(day+pd.Timedelta(hours=18),index=x.index))
        out=pd.DataFrame({'traffic_km':raw.flight_distance.fillna(0)/1000,'attributed_km':raw.attributed_flight_distance.fillna(0)/1000,
              'positive_cell_area_weight':np.where(raw.attributed_flight_distance.fillna(0)>0,np.cos(np.deg2rad(pts[:,0])),0)})
        out['score']=cal.predict_proba(logit(tree.predict_proba(x[cols])[:,1]))[:,1];frames.append(out)
    cells=pd.concat(frames,ignore_index=True)
    r=summarize(cells,*operating_point(cells,budget=t))
    ref=summarize(cells,*operating_point(cells))
    target10=pd.read_csv('full28/scores.csv').query("model=='all_28_windows' and period==@s").iloc[0]
    assert np.isclose(ref['area_capture'],target10.area_capture)
    assert np.isclose(r['traffic_share'],t)
    assert np.isclose(cells.positive_cell_area_weight.sum()*772825036.00722,peer.loc[s,'observed_pcr_area'])
    ours_captured+=r['area_capture']*peer.loc[s,'observed_pcr_area']
    total_flag+=r['flagged_km']
    print(s,'budget',t,'own capture',r['area_capture'],'peer capture',peer.loc[s,'observed_pcr_area_in_forecast_pcr']/peer.loc[s,'observed_pcr_area'],flush=True)
assert np.isclose(total_flag/our.traffic_km.sum(),.1)
score=ours_captured/den
their=peer.observed_pcr_area_in_forecast_pcr.sum()/den
print('annual matched seasonal budgets',score,'their',their,'ours natural',pd.read_csv("full28/scores.csv").query("model=='all_28_windows' and period=='Annual'").iloc[0].area_capture,flush=True)
