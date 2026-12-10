"""Evaluate frozen pre-2024 models on identical flight cells using weather-first interpolation."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator
from pycontrails.physics import units
from replay import add_clock, logit
from evaluate_lead import read_grid, lat_axis, lon_axis, weights, operating_point, summarize

ROOT = Path("full28")
models = joblib.load(ROOT / "models.joblib")
days = pd.to_datetime(pd.read_csv("lead2024/out/comparison_dates.csv").date, utc=True)
assert len(days) == days.nunique() == 363 and days.min().year == days.max().year == 2024
def season(month):
    return ("winter","spring","summer","fall")[(month % 12) // 3]

def cells(day):
    key = day.strftime("%Y%m%d")
    valid = day + pd.Timedelta(hours=18)
    observed = read_grid("contrailwatch",key+".pq")
    flights = read_grid("adsb",key+".pq")
    joined = flights.merge(observed,on=["latitude","longitude"],how="outer", validate="one_to_one")
    points = joined[["latitude","longitude"]].to_numpy()
    with np.load("lead2024/cache/gfs/"+key+".npz") as weather:
        assert pd.Timestamp(str(weather["archive_time"])) <= valid-pd.Timedelta(hours=1)
        fields = {k:RegularGridInterpolator((lat_axis,lon_axis),weather[k].reshape(len(lat_axis),len(lon_axis)))(points)
                  for k in ("temp","humidity","u","v")}
    frame = pd.DataFrame(fields)
    frame["lat"],frame["lng"] = points.T
    frame["altitude"] = float(units.pl_to_m(250))
    add_clock(frame,pd.Series(valid,index=frame.index))
    distance = joined.attributed_flight_distance.fillna(0).to_numpy() / 1000
    out = pd.DataFrame({"day":day.day_of_year,"traffic_km":joined.flight_distance.fillna(0).to_numpy()/1000,
                        "attributed_km":distance,"positive_cell_area_weight":np.where(distance>0,np.cos(np.deg2rad(points[:,0])),0.0)})
    for name,(features,tree,cal) in models.items():
        out[name] = cal.predict_proba(logit(tree.predict_proba(frame[features])[:,1]))[:,1]
        assert np.isfinite(out[name]).all()
    return out

all_dates = []
for index,day in enumerate(days,1):
    all_dates.append(cells(day))
    if index % 100 == 0:
        print("Scored", index, "dates", flush=True)
data = pd.concat(all_dates,ignore_index=True)
del all_dates
assert data.day.nunique() == 363
records, daily_rows = [], []
for name in models:
    values = data[["day", *weights, name]].rename(columns={name:"score"})
    for period,subset in [("Annual",values)]+[(s,values[values.day.isin([d.day_of_year for d in days if season(d.month)==s])])
                                     for s in ("winter","spring","summer","fall")]:
        cutoff,tie = operating_point(subset)
        totals = summarize(subset,cutoff,tie)
        assert np.isclose(totals["traffic_share"],0.1)
        records.append(dict(model=name,period=period,days=subset.day.nunique(), **totals))
        if period == "Annual":
            for number, group in values.groupby("day"):
                daily_rows.append(dict(model=name,date=days[days.dt.day_of_year==number].iloc[0].date(),
                                       area_weight=group.positive_cell_area_weight.sum(),**summarize(group,cutoff,tie)))
summary = pd.DataFrame(records)
expected = pd.read_csv("seasonal/scores.csv").query("model=='all_seasons_12_days' and period=='Annual'").iloc[0]
reference = summary.loc[(summary.model=="original_12_windows") & (summary.period=="Annual")].iloc[0]
for col in ["traffic_km","attributed_km","area_capture","km_capture"]:
    assert np.isclose(reference[col],expected[col],rtol=1e-7,atol=1e-9), (col,reference[col],expected[col])
summary.to_csv(ROOT / "scores.csv",index=False)
pd.DataFrame(daily_rows).to_csv(ROOT / "daily_scores.csv",index=False)
print(summary.pivot(index="period",columns="model",values="area_capture").to_string(),flush=True)
