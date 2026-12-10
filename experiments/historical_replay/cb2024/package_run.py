"""Build the report and private reproducibility bundle from validated run outputs."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import hashlib
import importlib.metadata as packages
import json
import numpy as np
import pandas as pd

root = Path("cb2024")
out = root / "out"
info = json.loads((out/"run_summary.json").read_text())
daily = pd.read_csv(out/"daily_results.csv")
metrics = pd.read_csv(out/"metrics.csv")
reference = pd.read_csv(out/"area_comparison.csv")
annual, locked, active = [r for _,r in metrics.iterrows()]
assert len(daily) == len(pd.date_range("2024-01-01","2024-12-31")) == info["dates"] == daily.date.nunique()
assert (pd.to_datetime(daily.archive_timestamp,utc=True) <= pd.to_datetime(daily.date,utc=True)+pd.Timedelta(hours=12)).all()
assert np.isclose(daily.flagged_km.sum()/daily.traffic_km.sum(),.1)
assert np.isclose(daily.caught_km.sum()/daily.attributed_km.sum(),annual.km_capture)
assert np.isclose(daily.traffic_km.sum(),annual.traffic_km)
assert len(reference)==3 and (reference.days==len(pd.read_csv(out/"comparison_dates.csv"))).all()
m = daily.groupby(daily.date.str[:7]).agg(dates=("date","size"),days_with_matches=("positive_cells",lambda x:(x>0).sum()),
    total_flight_km=("traffic_km","sum"),flagged_flight_km=("flagged_km","sum"),observed_contrail_km=("attributed_km","sum"),
    captured_contrail_km=("caught_km","sum"))
m["flight_share_flagged"]=m.flagged_flight_km/m.total_flight_km
m["observed_km_capture"]=m.captured_contrail_km/m.observed_contrail_km
m.to_csv(out/"monthly_results.csv",index_label="month")
common = int(reference.days.iloc[0])
table = "\n".join(f"| {r.model} | {r.traffic_share:.1%} | {r.area_capture:.1%} | {r.method} |" for r in reference.itertuples())
report=f"""# Clean Skies on ContrailBench 2024

The frozen weather-only model captured **{annual.km_capture:.1%}** of the distance that ContrailWatch linked to satellite-observed contrails while flagging **{annual.traffic_share:.1%}** of total flight distance. This covers one afternoon hour every day at approximately 34,000 feet over the contiguous-U.S. study region.

| Project measure | 2024 result |
| --- | ---: |
| Daily forecast hours evaluated | {info['dates']} |
| Hours with satellite-attributed distance in the study region | {info['positive_dates']} |
| Flight distance represented in the traffic archive | {annual.traffic_km:,.0f} km |
| Flight distance flagged | {annual.flagged_km:,.0f} km |
| Flight distance linked to observed contrails | {annual.attributed_km:,.0f} km |
| Satellite-attributed distance captured | {annual.caught_km:,.0f} km |
| Share of satellite-positive grid-cell area captured across the full sample | {annual.area_capture:.1%} |

**Threshold set before the evaluation period.** We set a single cutoff to flag 10% of January–June flight distance, froze it, and applied it to July–December. In those {int(locked.days)} days it flagged {locked.traffic_share:.1%} of flight distance and caught {locked.km_capture:.1%} of satellite-attributed kilometers. This checks how a cutoff behaves as weather and traffic change. The primary full-year result ranks forecasts to a traffic budget across the evaluation sample. It measures ranking performance.

**Observation coverage.** {info['dates']-info['positive_dates']} daily files contained zero positive cells in the region. Absence of a satellite match does not establish that a flight left no contrail. Restricting the evaluation to days with at least one match and reselecting the same 10% traffic budget gives {active.km_capture:.1%} capture. Across all days the total distance in positive grid cells attributed to flights yet absent from the separate traffic source was {daily.unmatched_to_traffic_km.sum():,.0f} km. Each source has its own denominator.

## Comparison with the published models

ContrailBench counts the **area** of cells containing satellite-matched flight distance in its published hit rate. The tables the benchmark releases for Google and Contrails.org contain area hit rates at several settings. They do not give captured kilometers for those models. This comparison uses the same {common} daily hours, flight level, domain, and area weighting for all three. We checked the traffic and observed-area denominators against the published summaries. The two reference models' scores come from the release. They have no verified morning issuance timestamp in these files.

| Forecast | Flight distance flagged | Satellite-positive area captured | Operating point |
| --- | ---: | ---: | --- |
{table}

Interpolation gives a point between the two published settings bracketing the budget. Each provider's original operating points and the exact comparison dates are included. The forecast inputs used in each system may differ; this is a comparison of the published benchmark scores with our historical weather replay.

## Forecast inputs and evaluation

- The gradient-boosted tree and calibration were fitted on 2019 satellite matches and archived NOAA GFS weather. Both were frozen before evaluating 2024. The input features are forecast temperature, relative humidity and horizontal winds, altitude, location, season, and local solar time. The model artifact SHA-256 is `{info['source_model_sha256']}`.
- We used a noon UTC decision cutoff and an 18:00 UTC forecast valid time on each day of leap year 2024. The input was the 06 UTC GFS forecast at a 12-hour lead, with an earlier 00 UTC cycle available when required ({info['fallback_cycles']} fallback days). The archive timestamps and GRIB validity headers were checked. Weather came from the 250 hPa surface, equivalent to approximately 34,000 ft of standard pressure altitude. This matches the existing daily pilot design.
- The model ran on the native one-degree GFS grid. We bilinearly interpolated its scores to ContrailBench's quarter-degree locations from 20°N to 50°N and 134°W to 63°W inclusive, at FL340. Observations and traffic are binned within 30 minutes and 250 ft of each benchmark target. Flight segments in a cell share its forecast score. The numeric ranking cutoff uses only the forecast scores and measured traffic distances. Ties at the cutoff are prorated by distance. A uniform random flagging rule at the same distance budget would capture 10% in expectation.
- The report measures satellite-detected persistence. It cannot measure all physical contrails, the climate impact of rerouting, or performance at other altitudes and hours.

[ContrailBench v1](https://bench.contrails.org/reports/v1/v1.html) · [Satellite-matched distance and official area metric](https://bench.contrails.org/notebooks/contrailwatch.html) · [Flight distance](https://bench.contrails.org/notebooks/adsb.html) · [NOAA archived GFS](https://registry.opendata.aws/noaa-gfs-bdp-pds/) · [Original training data](https://github.com/google-research/google-research/blob/master/contrails/demos/ContrailBench.ipynb)
"""
(root/'Clean_Skies_2024_results.md').write_text(report)
deps=['joblib','numpy','pandas','pyarrow','scipy','scikit-learn','eccodes','pycontrails','requests']
req='\n'.join(p+'=='+packages.version(p) for p in deps)+'\n'
repro="""# Reproduce the run

Use Python 3.12. Run these commands from the extracted bundle root. The download steps access the original Google Cloud Storage and NOAA archives and skip complete cached files. If any requested raw file is temporarily unavailable, rerun its download step before scoring. Historic published comparison shards may be missing for some providers and times. The evaluation uses common available dates for provider comparisons.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p cb2024/cache/gfs cb2024/out
export PYTHONPATH=.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python cb2024/get_weather.py
python cb2024/get_benchmark.py
python cb2024/evaluate.py
python cb2024/package_run.py
```

The included frozen model was trained by the Clean Skies historical replay. Check its SHA-256 against the results report. Its training script is replay.py. The benchmark results are summarized in Clean_Skies_2024_results.md and the daily and monthly figures are in cb2024/out.
"""
zip_path=root/'Clean_Skies_2024_run.zip'
with ZipFile(zip_path,'w',ZIP_DEFLATED) as bundle:
    bundle.writestr('REPRODUCE.md',repro);bundle.writestr('requirements.txt',req)
    bundle.write(root/'Clean_Skies_2024_results.md','Clean_Skies_2024_results.md')
    for f in sorted(out.glob('*')):bundle.write(f)
    for f in [*sorted(root.glob('*.py')), Path('recent_weather.py'), Path('replay.py'),Path('run_inputs/weather_only.joblib')]:
        bundle.write(f)
with ZipFile(zip_path) as bundle: assert bundle.testzip() is None
print(report[:2600],flush=True)
