"""Within-sample diagnosis of the one-hour replay; no fit or threshold tuning on labels."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator as RGI
import joblib
from pycontrails.physics import units, thermo
from evaluate_lead import read_grid, operating_point, summarize, forecast, MODEL, lat_axis, lon_axis, weights
from replay import add_clock, logit

def score_fields(day, data, model, point):
    cols,tree,cal=model
    frame=pd.DataFrame({k:v for k,v in data.items() if k in ['temp','humidity','u','v']})
    frame['lat']=point[:,0];frame['lng']=point[:,1];frame['altitude']=float(units.pl_to_m(250))
    add_clock(frame,pd.Series([day+pd.Timedelta(hours=18)]*len(frame)))
    return cal.predict_proba(logit(tree.predict_proba(frame[cols])[:,1]))[:,1]

def build(d, model):
    day=pd.Timestamp(d,tz='UTC'); key=day.strftime('%Y%m%d'); a=read_grid('adsb',key+'.pq'); b=read_grid('contrailwatch',key+'.pq')
    g=a.merge(b,on=['latitude','longitude'],how='outer',validate='one_to_one')
    positive=pd.to_numeric(g.attributed_flight_distance).fillna(0)
    out=pd.DataFrame({'day':day.day_of_year,'traffic_km':pd.to_numeric(g.flight_distance).fillna(0)/1000,'attributed_km':positive/1000,'positive_cell_area_weight':np.where(positive>0,np.cos(np.deg2rad(g.latitude)),0)})
    points=g[['latitude','longitude']].to_numpy()
    with np.load('lead2024/cache/gfs/'+key+'.npz') as w:
        out['existing']=forecast(day+pd.Timedelta(hours=18), w, model)(points)
        met={k:RGI((lat_axis,lon_axis),w[k].reshape(len(lat_axis),len(lon_axis)))(points) for k in ['temp','humidity','specific_humidity','u','v']}
    out['rh_alone']=met['humidity']
    out['rhi_alone']=thermo.rhi(met['specific_humidity'],met['temp'],25000.)
    out['coarse_weather_first']=score_fields(day,met,model,points)
    return out
def compute(df,cols):
    records=[]
    for name in cols:
        z=df[weights].copy(); z['score']=df[name]
        c,f=operating_point(z); r=summarize(z,c,f)
        records.append({'model':name, **r})
    return pd.DataFrame(records)
if __name__=='__main__':
    model=joblib.load(MODEL)
    dates=pd.read_csv('lead2024/out/comparison_dates.csv').date
    frames=[build(d,model) for d in dates];df=pd.concat(frames,ignore_index=True)
    result=compute(df,['existing','rh_alone','rhi_alone','coarse_weather_first'])
    assert np.isclose(result.iloc[0].area_capture,.5263604736995673)
    print(result[['model','area_capture','km_capture']].to_string(index=False),flush=True)
    result.to_csv('diag24/diagnostics.csv',index=False)
