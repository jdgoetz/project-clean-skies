"""Summarize the paired experiment and preserve fitted models, humidity features and scores."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
import pandas as pd
import numpy as np
import pyarrow.parquet as pq

root=Path('humidity')
out=root/'out'
out.mkdir(exist_ok=True)
scores=pd.read_csv(root/'scores.csv')
annual=scores[scores.group=='annual'].set_index('model')
daily=pd.read_csv(root/'daily.csv')
diag=pd.read_csv(root/'seasonal_budget_diagnostic.csv').set_index('model')
train=pd.read_csv(root/'train_weather.csv')
test=pd.read_csv(root/'test_weather.csv')
names={'baseline':'Original 1° grid, flight altitude only','coarse_profile':'1° grid, three altitudes',
       'fine_center':'0.25° grid, flight altitude only','fine_profile':'0.25° grid, three altitudes'}
assert set(annual.index)==set(names)
assert test.date.nunique()==363 and len(test)==726 and train.window.nunique()==28 and len(train)==84
assert pq.read_metadata(root/'humidity_features.parquet').num_rows==1738307
fallback=test[(test.resolution=='0p25') & (~test.used)].date.tolist()
assert ((pd.to_datetime(test.loc[test.used,'archive_utc'],utc=True)<=pd.to_datetime(test.loc[test.used,'date'],utc=True)+pd.Timedelta(hours=17))).all()
for name,g in daily.groupby('model'):
    actual=np.sum(g.area_capture.fillna(0)*g.area_weight)/g.area_weight.sum()
    assert np.isclose(actual,annual.loc[name,'area_capture'])
full=annual.loc['fine_profile','area_capture']
base=annual.loc['baseline','area_capture']
provider=pd.read_csv('lead2024/out/area_comparison.csv').set_index('model').loc['Contrails.org','area_capture']
title='# Clean Skies humidity test at cruising altitude'
text=f"""{title}

Adding humidity above and below cruising altitude on the original one-degree grid raised capture of satellite-observed contrail area from **{base:.2%} to {annual.loc['coarse_profile','area_capture']:.2%}**, a gain of **{100*(annual.loc['coarse_profile','area_capture']-base):.2f} percentage points**. The quarter-degree grid at the same three altitudes captured **{full:.2%}**. These results use the same one-hour cutoff. Each model flagged 10% of the total flight distance across the same 363 dates in 2024. Contrails.org’s published result on this area measure was {provider:.2%}. Its operational issue times remain unverified.

| Humidity supplied to the model | Observed area captured | Change from original, points | Satellite-matched flight distance captured |
| --- | ---: | ---: | ---: |
"""
for name,label in names.items():
    row=annual.loc[name]
    text+=f"| {label} | {row.area_capture:.2%} | {(row.area_capture-base)*100:+.2f} | {row.km_capture:.2%} |\n"
text+="""
The three inputs are relative humidity at flight pressure, 50 hPa above it in altitude and 50 hPa below it in altitude. At the evaluation altitude of about 34,000 feet, those pressure levels are 250, 200 and 300 hPa, respectively, corresponding to standard pressure altitudes of about 34,000, 38,700 and 30,100 feet. This represents conditions several thousand feet above and below the aircraft. Layers only a few hundred feet thick can lie between those samples.

## Where the result changed

Each row below gives each model a 10% flight-distance budget within the named season or longitude band. The annual comparison above uses one budget for the year as a whole. West is west of 105°W, central is from 105°W to just west of 90°W, and east is 90°W and farther east within the study area.

| Period or region | Original | 1° grid, three altitudes | Change, points | 0.25° grid, three altitudes | Change, points |
| --- | ---: | ---: | ---: | ---: | ---: |
"""
for scope in ('winter','spring','summer','fall','west','central','east'):
    temp=scores[scores.scope==scope].set_index('model').area_capture
    text+=f"| {scope.title()} | {temp.baseline:.2%} | {temp.coarse_profile:.2%} | {(temp.coarse_profile-temp.baseline)*100:+.2f} | {temp.fine_profile:.2%} | {(temp.fine_profile-temp.baseline)*100:+.2f} |\n"
text+=f"""
## Separate seasonal-threshold check

Matching Contrails.org’s 2024 seasonal shares of flagged flight distance gave the original model {diag.loc['baseline','area_capture']:.2%} area capture , the one-degree model with three altitudes {diag.loc['coarse_profile','area_capture']:.2%}, and the quarter-degree model with three altitudes {diag.loc['fine_profile','area_capture']:.2%}. Each model used a 10% annual budget. This comparison uses the competitor’s seasonal traffic shares in hindsight. Its thresholds would need to be determined on earlier dates for prospective use.

## Data and controls

All 1,738,307 labeled segments in the 28 historical 2019–2020 windows have complete humidity features. Each new model used the same 11 original inputs except for the stated humidity substitutions or additions. Temperature, wind, tree settings, calibration procedure, flight paths, satellite labels, flight level and 2024 evaluation area were held fixed. Four-fold calibration used entire historical windows as the units held out. None of the 2024 outcomes entered model fitting. This project has used the same 2024 test dates in earlier exploratory comparisons.

The quarter-degree humidity values came from archived GFS forecasts at their native horizontal spacing. For training, we verified the existing one-degree flight-level humidity against the quarter-degree archive sampled on the original one-degree grid. We matched each segment to its original forecast cycle and valid time. For evaluation, we retained the original forecast cycles and checked the archive timestamp against the 17 UTC cutoff for the 18 UTC target. {len(fallback)} of the 363 dates required one-degree humidity as a fallback in the quarter-degree variants because the finer product was archived after the cutoff.
"""
if fallback:text+='\nFallback dates: '+', '.join(fallback)+'.\n'
text+="""
## Run files

The accompanying ZIP includes the extra humidity features keyed to the original segment table, the four fitted models, daily scores, season and region results, weather-source manifests and rerun scripts. The quarter-degree humidity download and forecast-cycle checks are in the two weather scripts.

Use the earlier full 28-window package for its original matched table, model, splits and pinned Python dependencies. Run from the directory containing both extracted packages with Python 3.12. Existing 2024 one-hour weather and benchmark caches can be reused or downloaded using the commands in the earlier report. The matched feature table and fitted models included here allow the training-weather download and feature preparation to be skipped.

```sh
export PYTHONPATH=.:lead2024:cb2024 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
python humidity/fit.py
python humidity/get_test.py
python humidity/evaluate.py
```

To rebuild the training features, first run `python humidity/get_train.py` and `python humidity/prepare.py`. The output manifests identify the forecast cycles, valid times and weather hashes. The observed differences describe this previously examined evaluation year. Fresh observations would be needed to establish how well the advantage generalizes.

[Historical GFS at NCAR](https://gdex.ucar.edu/datasets/d084001/) · [NOAA GFS archive](https://registry.opendata.aws/noaa-gfs-bdp-pds/) · [ContrailBench](https://bench.contrails.org/reports/v1/v1.html)
"""
report=out/'Clean_Skies_humidity_results.md'
report.write_text(text)
bundle=out/'Clean_Skies_humidity_test.zip'
files=['scores.csv','daily.csv','seasonal_budget_diagnostic.csv','train_weather.csv','test_weather.csv','fit.py','get_test.py','get_train.py','evaluate.py','prepare.py','models.joblib','humidity_features.parquet']
with ZipFile(bundle,'w',compression=ZIP_DEFLATED,compresslevel=3) as z:
    z.write(report,report.name)
    for name in files:
        z.write(root/name,compress_type=ZIP_STORED if name.endswith('.parquet') else ZIP_DEFLATED)
with ZipFile(bundle) as z:assert z.testzip() is None
print(text[:1400],flush=True)
