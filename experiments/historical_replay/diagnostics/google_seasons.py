from pathlib import Path
import numpy as np
import pandas as pd

def compare(root=Path('.')):
    """Match Google's interpolated curve to the cloud-ice model's flagged distance within each season."""
    cloud=pd.read_csv(root/'feature_tests/daily.csv',dtype={'date':str}).query("variant == 'cloud_ice'").copy()
    assert len(cloud)==363==cloud.date.nunique()
    cloud['caught_weight']=cloud.area_weight*cloud.area_capture.fillna(0)
    cloud['season']=(pd.to_datetime(cloud.date,format='%Y%m%d').dt.month%12)//3
    parts=[]
    base=root/'cb2024/cache/bench'
    for d in cloud.itertuples(index=False):
        def read(source,cols):
            return pd.read_parquet(base/f'google-{source}-contrailwatch-region'/(d.date+'.pq'),filters=[('flight_level','=',340)],columns=['time','probability_threshold',*cols])
        a=read('adsb',['adsb_dist','adsb_dist_in_forecast_pcr'])
        b=read('contrailwatch',['observed_pcr_area','observed_pcr_area_in_forecast_pcr'])
        z=a.merge(b,on=['time','probability_threshold'],validate='one_to_one')
        assert np.allclose(z.adsb_dist/1000,d.traffic_km) and np.allclose(z.observed_pcr_area,d.area_weight*772825036.00722)
        z['season']=d.season
        parts.append(z)
    grids=pd.concat(parts)
    metrics=['adsb_dist','adsb_dist_in_forecast_pcr','observed_pcr_area','observed_pcr_area_in_forecast_pcr']
    def curve(frame):
        g=frame.groupby('probability_threshold')[metrics].sum()
        g['cost']=g.adsb_dist_in_forecast_pcr/g.adsb_dist
        g['area']=g.observed_pcr_area_in_forecast_pcr/g.observed_pcr_area
        return g.sort_values('cost')
    annual=curve(grids)
    def interpolate(curve_,budget):
        assert curve_.cost.min()<=budget<=curve_.cost.max()
        return np.interp(budget,curve_.cost,curve_.area)
    google_annual=interpolate(annual,.10)
    assert np.isclose(google_annual,.6573266858167893,atol=1e-9)
    pair=[]
    for season in range(4):
        c=cloud[cloud.season==season];budget=c.flagged_km.sum()/c.traffic_km.sum()
        g=curve(grids.loc[grids.season==season])
        area=c.caught_weight.sum()/c.area_weight.sum()
        google=interpolate(g,budget)
        pair.append(dict(season=['Winter','Spring','Summer','Fall'][season],n_dates=len(c),flight_share=budget,clean_skies=area,google=google,area_weight=c.area_weight.sum(),gap_points=100*(google-area)))
    paired=pd.DataFrame(pair)
    weights=paired.area_weight
    original=np.average(paired.clean_skies,weights=weights)
    equal_seasons=np.average(paired.google,weights=weights)
    assert np.isclose(original,.6017048382955194)
    print(paired.to_string(index=False))
    print(f'Annual Clean Skies {original:.8f}, Google {google_annual:.8f}, Google at matched seasonal budgets {equal_seasons:.8f}')
    return paired

if __name__=='__main__':
    compare()
