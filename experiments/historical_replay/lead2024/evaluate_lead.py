"""Score a frozen model on 2024 ContrailBench raw grids and check its published comparators."""
from pathlib import Path
import hashlib
import json
import joblib
import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator
from replay import add_clock, logit
from recent_weather import LAT, LON
from get_benchmark import SOURCES

ROOT = Path("lead2024")
OUT = ROOT / "out"
BENCH = Path("cb2024/cache/bench")
MODEL = Path("run_inputs/weather_only.joblib")
lat_axis = np.arange(20, 51)
lon_axis = np.arange(-134, -62)
dates = pd.date_range("2024-01-01", "2024-12-31", tz="UTC")
weights = ["traffic_km", "attributed_km", "positive_cell_area_weight"]

def read_grid(source, name):
    grid = pd.read_parquet(BENCH / source / name)
    grid = grid.loc[grid.latitude.between(20, 50) & grid.longitude.between(-134, -63)].copy()
    assert not grid.duplicated(["latitude", "longitude"]).any()
    return grid

def forecast(valid, weather, model):
    from pycontrails.physics import units
    fields, tree, calibration = model
    frame = pd.DataFrame({f:weather[f] for f in ["temp", "humidity", "u", "v"]})
    frame["lat"], frame["lng"] = LAT, LON
    frame["altitude"] = float(units.pl_to_m(250))
    add_clock(frame, pd.Series([valid] * len(frame)))
    raw = tree.predict_proba(frame[fields])[:, 1]
    p = calibration.predict_proba(logit(raw))[:, 1]
    assert np.isfinite(p).all() and (p >= 0).all() and (p <= 1).all()
    return RegularGridInterpolator((lat_axis, lon_axis), p.reshape(len(lat_axis), len(lon_axis)))

def make_cells(date, model):
    name = date.strftime("%Y%m%d")
    valid = date + pd.Timedelta(hours=18)
    cutoff = date + pd.Timedelta(hours=17)
    with np.load(ROOT / "cache/gfs" / (name + ".npz")) as w:
        stamp = pd.Timestamp(str(w["archive_time"]))
        assert stamp <= cutoff
        interpolate = forecast(valid, w, model)
        metadata = dict(date=str(date.date()), gfs_cycle=int(w["cycle"]), archive_timestamp=stamp.isoformat(),
                        weather_sha256=str(w["data_sha256"]))
        physics = RegularGridInterpolator((lat_axis, lon_axis), w["pcr"].reshape(len(lat_axis), len(lon_axis)), method="nearest")
    a = read_grid("adsb", name+".pq")
    b = read_grid("contrailwatch", name+".pq")
    assert a.flight_distance.gt(0).all() and b.attributed_flight_distance.ge(0).all()
    joined = a.merge(b, on=["latitude","longitude"], how="outer", validate="one_to_one")
    assert len(joined) > 0
    joined["traffic_km"] = pd.to_numeric(joined.flight_distance).fillna(0).astype(float)/1000
    joined["attributed_km"] = pd.to_numeric(joined.attributed_flight_distance).fillna(0).astype(float)/1000
    joined["positive_cell_area_weight"] = np.where(joined.attributed_km.gt(0), np.cos(np.deg2rad(joined.latitude)), 0)
    xy = joined[["latitude","longitude"]].to_numpy()
    joined["score"] = interpolate(xy)
    joined["pcr"] = physics(xy)
    joined["day"] = date.day_of_year
    metadata.update(cells=len(joined), traffic_cells=len(a), positive_cells=int(joined.attributed_km.gt(0).sum()),
                    unmatched_to_traffic_km=float(joined.loc[joined.traffic_km.eq(0),"attributed_km"].sum()),
                    pcr_flagged_traffic_km=float(np.dot(joined.pcr,joined.traffic_km)),
                    pcr_caught_attributed_km=float(np.dot(joined.pcr,joined.attributed_km)))
    return joined[["day","score"]+weights], metadata

def operating_point(data, budget=.1):
    # At a tied boundary allocate the same fraction to every cell with that score.
    # The cutoff uses only scores and the distribution of traffic.
    curve=data.groupby("score",sort=True).traffic_km.sum().iloc[::-1]
    mass=curve.cumsum()
    target=budget*mass.iat[-1]
    i=int(mass.searchsorted(target))
    return float(curve.index[i]),float(np.clip(1-(mass.iat[i]-target)/curve.iat[i],0,1))

def summarize(data, cutoff, tie):
    f=np.where(data.score.gt(cutoff),1.0,np.where(data.score.eq(cutoff),tie,0.0))
    a=data[weights].to_numpy(dtype=float)
    den=a.sum(axis=0);num=f @ a
    assert np.all(num <= den + 1e-6) and np.all(num >= 0)
    ratios=np.divide(num,den,out=np.full(3,np.nan),where=den>0)
    return dict(traffic_km=den[0],attributed_km=den[1],flagged_km=num[0],caught_km=num[1],
                traffic_share=ratios[0],km_capture=ratios[1],area_capture=ratios[2],
                cutoff=cutoff, boundary_fraction=tie)

def published(daily):
    result=[]
    for source,tag in [("google","Google"),("contrails-org","Contrails.org")]:
        for date in dates:
            n=date.strftime("%Y%m%d")+".pq"
            paths=[BENCH/f"{source}-{s}-contrailwatch-region"/n for s in SOURCES[:2]]
            if not all(p.exists() for p in paths):
                continue
            data=[]
            for p in paths:
                z=pd.read_parquet(p)
                z=z.loc[z.flight_level.eq(340)].copy()
                assert pd.to_datetime(z.time,utc=True).eq(date+pd.Timedelta(hours=18)).all()
                data.append(z)
            params=["probability_threshold"] if source=="google" else ["horizontal_buffer","vertical_buffer_up","vertical_buffer_down"]
            z=data[0].merge(data[1],on=["time","flight_level"]+params,validate="one_to_one")
            if source=="contrails-org":
                z=z.loc[z.vertical_buffer_up.eq(0) & z.vertical_buffer_down.eq(0)]
            d=daily.loc[date.day_of_year]
            assert np.allclose(z.adsb_dist/1000,d.traffic_km,rtol=1e-7)
            if d.positive_cell_area_weight==0:
                assert (z.observed_pcr_area==0).all()
            else:
                # All grid cells have the same angular width. The ratio of published area
                # to cosine weight should be a constant at this resolution.
                assert np.allclose(z.observed_pcr_area/d.positive_cell_area_weight,772825036.00722,rtol=1e-6)
            z["model"]=tag;z["day"]=date.day_of_year
            z["setting"]=z[params[0]]
            result.append(z[["model","day","setting","adsb_dist_in_forecast_pcr","adsb_dist","observed_pcr_area_in_forecast_pcr","observed_pcr_area"]])
    return pd.concat(result,ignore_index=True)

def comparison(cells, daily):
    official=published(daily)
    common=set.intersection(*(set(g.day) for _,g in official.groupby("model")))
    assert common
    part=cells[cells.day.isin(common)];cut,tie=operating_point(part); ours=summarize(part,cut,tie)
    native=official[official.day.isin(common)].groupby(["model","setting"],as_index=False).sum(numeric_only=True)
    native["traffic_share"]=native.adsb_dist_in_forecast_pcr/native.adsb_dist
    native["area_capture"]=native.observed_pcr_area_in_forecast_pcr/native.observed_pcr_area
    native.drop(columns="day").to_csv(OUT/"published_operating_points.csv",index=False)
    rows=[dict(model="Clean Skies",days=len(common),traffic_share=ours["traffic_share"],area_capture=ours["area_capture"],method="exact traffic-weighted cutoff")]
    for tag,g in native.groupby("model"):
        g=g.sort_values("traffic_share")
        if g.traffic_share.min()<=.1<=g.traffic_share.max():
            y=np.interp(.1,g.traffic_share,g.area_capture)
            rows.append(dict(model=tag,days=len(common),traffic_share=.1,area_capture=y,method="linear interpolation between adjacent published operating points"))
        else:
            j=g.iloc[(g.traffic_share-.1).abs().argmin()]
            rows.append(dict(model=tag,days=len(common),traffic_share=j.traffic_share,area_capture=j.area_capture,method="nearest published operating point; 10% out of range"))
    pd.DataFrame(rows).to_csv(OUT/"area_comparison.csv", index=False)
    pd.DataFrame({"date":[str(d.date()) for d in dates if d.day_of_year in common]}).to_csv(OUT/"comparison_dates.csv",index=False)
    return rows

def main():
    model=joblib.load(MODEL)
    slabs=[]; metas=[]
    for d in dates:
        z,m=make_cells(d,model);slabs.append(z);metas.append(m)
    cells=pd.concat(slabs,ignore_index=True);del slabs
    daily=cells.groupby("day")[weights].sum()
    full=operating_point(cells)
    first=cells[cells.day<=182]
    frozen=operating_point(first)
    positive=cells.day.isin(daily.index[daily.attributed_km>0])
    sets=[("Full year, 10% traffic budget",cells,full),
          ("July–December, threshold set on January–June traffic",cells[cells.day>182],frozen),
          ("Days with satellite matches, 10% traffic budget",cells[positive],operating_point(cells[positive]))]
    original_locked = pd.read_csv("cb2024/out/metrics.csv").iloc[1]
    sets.append(("July–December, identical original six-hour score threshold",cells[cells.day>182],
                 (original_locked.cutoff, original_locked.boundary_fraction)))
    metrics=[]
    for name,data,(cut,tie) in sets:
        record=summarize(data,cut,tie)
        metrics.append(dict(period=name,days=data.day.nunique(),**record))
    assert np.isclose(metrics[0]["traffic_share"],.1)
    rows=[]
    for m,(day,z) in zip(metas,cells.groupby("day",sort=True),strict=True):
        assert dates[day-1].strftime("%Y-%m-%d")==m["date"]
        rows.append(dict(**m,**summarize(z,*full)))
    pd.DataFrame(rows).to_csv(OUT/"daily_results.csv",index=False)
    pd.DataFrame(metrics).to_csv(OUT/"metrics.csv",index=False)
    bench=comparison(cells,daily)
    rollup=dict(dates=len(metas),cells=len(cells),positive_dates=int((daily.attributed_km>0).sum()),positive_cells=sum(m["positive_cells"] for m in metas),
                source_model_sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest(),fallback_cycles=sum(m["gfs_cycle"]!=12 for m in metas),
                pcr_traffic_km=sum(m["pcr_flagged_traffic_km"] for m in metas),pcr_positive_km=sum(m["pcr_caught_attributed_km"] for m in metas))
    (OUT/"run_summary.json").write_text(json.dumps(rollup,indent=2))
    prior=pd.read_csv("cb2024/out/daily_results.csv")
    now=pd.DataFrame(rows)
    assert list(prior.date)==list(now.date)
    for col in ["cells","traffic_cells","positive_cells","traffic_km","attributed_km"]:
        assert np.allclose(prior[col],now[col])
    now["six_hour_caught_km"]=prior.caught_km
    now["six_hour_flagged_km"]=prior.flagged_km
    now["six_hour_weather_archive_utc"]=prior.archive_timestamp
    now["extra_captured_km"]=now.caught_km-prior.caught_km
    now.to_csv(OUT/"paired_daily_results.csv",index=False)
    print(pd.DataFrame(metrics).to_string(index=False));print(pd.DataFrame(bench).to_string(index=False));print(rollup)
if __name__=="__main__":
    main()
