"""Write the run report and a self-contained results package with the matched training table."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
import hashlib
import pandas as pd
import numpy as np
import pyarrow.parquet as pq

root=Path('full28')
out=root/'out'
out.mkdir(exist_ok=True)
s=pd.read_csv(root/'scores.csv')
annual=s[s.period=='Annual'].set_index('model')
coverage=pd.read_csv(root/'window_coverage.csv')
weather=pd.read_csv(root/'weather_manifest.csv')
manifest=pd.read_csv(root/'split_manifest.csv')
daily=pd.read_csv(root/'daily_scores.csv')
names={'original_12_windows':'Earlier 12-window model','12_complete_windows':'Same 12 windows, full weather coverage',
       '27_plus_1':'27 training windows plus one calibration window','all_28_windows':'All 28 training windows'}
assert len(weather)==84 and weather.sha256.notna().all()
old=annual.loc['original_12_windows'];new=annual.loc['all_28_windows'];control=annual.loc['12_complete_windows']
matched_rows=coverage.matched_rows.sum()
assert all(daily.groupby('model').date.nunique()==363)
for name,g in daily.groupby('model'):
    rec=annual.loc[name]
    assert np.isclose(rec.caught_km,g.caught_km.sum())
    assert np.isclose(rec.area_capture,(g.area_weight*g.area_capture.fillna(0)).sum()/g.area_weight.sum())
assert pq.read_metadata(root/'matched.parquet').num_rows==matched_rows
datafile=root/'matched.parquet'
sha=hashlib.sha256(datafile.read_bytes()).hexdigest()
ref=pd.read_csv('lead2024/out/area_comparison.csv').set_index('model')
segment_counts={'original_12_windows':802909}
for name in ('12_complete_windows','27_plus_1','all_28_windows'):
    win=manifest[(manifest.model==name)&(manifest.role.str.startswith('train'))].window
    segment_counts[name]=coverage[coverage.window.isin(win)].matched_rows.sum()
report=f"""# Project Clean Skies · All 28 observation windows

The model fitted on all 28 historical windows captured **{new.area_capture:.2%} of observed contrail area**, compared with {old.area_capture:.2%} for the prior 12-window model. Both flagged 10% of flight distance across 363 dates in 2024 at the one-hour cutoff. The change from the earlier model was {(new.area_capture-old.area_capture)*100:+.2f} percentage points. The change from a 12-window fit with the same expanded coverage within each window was {(new.area_capture-control.area_capture)*100:+.2f} points.

## Same 363 test dates and same annual flight-distance budget

| Fit | Training segments | Area of cells with observed contrails captured | Distance matched to observed contrails captured |
| --- | ---: | ---: | ---: |
"""
for name,title in names.items():
    row=annual.loc[name]
    report+=f"| {title} | {segment_counts[name]:,} | {row.area_capture:.2%} | {row.km_capture:.2%} |\n"
report+=f"""
The published reference curves give {ref.loc['Contrails.org','area_capture']:.2%} for Contrails.org and {ref.loc['Google','area_capture']:.2%} for Google on the same area measure. Their original forecast issue times are unverified.

## Weather and observations

The 2019–2020 research release contains {coverage.source_rows.sum():,} labeled segments across 28 approximately six-hour windows. The timestamps touch 34 UTC calendar dates. All 28 windows have verified forecast fields and positive satellite matches. The join retained {matched_rows:,} segments, including {coverage.matched_positives.sum():,} positive matches, and excluded {coverage.waypoints_without_weather.sum():,} segments with incomplete weather. All 866,827 rows from the earlier training and calibration table reproduced identical feature and label values. The flight label indicates a satellite-attributed contrail.

Three valid times per window cover the full observation interval. We verified all 84 GFS grids against their forecast initialization, valid time and pressure units. The historical weather was initialized at 06 UTC for afternoon and evening windows, or 18 UTC the preceding day for overnight and morning windows, preserving comparable nominal leads. The 15 added windows begin around 00 or 06 UTC. The 13 previously used windows begin around 12 or 18 UTC. We matched each flight segment to the closest three-hour valid time, interpolating the archived variables horizontally and in log pressure. These checks establish the forecast's initialization and validity. The historical archive does not establish exactly when each 2019–2020 file became available.

## Training, calibration and evaluation

The earlier 12-window fit used partial coverage within each window. The second fit in the table uses the same 12 windows with all three valid times per window. The 27-window fit uses March 19, 2020, the last historical window, for probability calibration. For the 28-window fit we split the windows into four groups of seven. Each historical window first received predictions from a model that had trained on the other three groups. Those predictions set the calibration curve. We then fitted the final tree on all 28 windows. All four runs use the original weather features and gradient-boosted tree settings. Calibration was monotone and preserved the score rankings.

The 2024 evaluation uses the previous 18 UTC weather-first interpolation at approximately 34,000 feet. We checked each weather file was archived by 17 UTC. Every model uses the same United States study grid, traffic weights, satellite matches and one annual threshold at 10% of flight distance. We chose that threshold using predicted scores and traffic. This is a retrospective operating point. Seasonal rows in the scores table use a separate 10% budget within each season. The 363 dates were excluded from training and calibration and have been examined in earlier project runs.

## Contents and reproduction

The package includes the matched segment table, the 84-file weather manifest, per-window counts, calibration assignments, fitted estimators, benchmark dates and daily and seasonal scores. The matched Parquet file has SHA-256 `{sha}`.

Use Python 3.12. To reproduce from the included matched table, run the following from the extracted folder. Existing 2024 weather and benchmark caches from the earlier run can be reused.

```sh
python -m pip install -r requirements.txt
export PYTHONPATH=.:lead2024:cb2024 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
python full28/fit.py
mkdir -p lead2024/cache/gfs
python lead2024/archive.py
python cb2024/get_benchmark.py
python full28/evaluate.py
```

To rebuild the matched table from source, place the historical segment CSV at `public_data/contrail_bench_dataset.csv`, then run `python full28/archive.py` and `python full28/prepare.py` before fitting. The original reference scores and models are included for the regression check.

[Historical flight-segment labels](https://storage.googleapis.com/contrails_measurement_paper_data/contrail_bench_dataset.csv) · [NCAR GFS archive](https://gdex.ucar.edu/datasets/d084001/) · [NOAA GFS](https://registry.opendata.aws/noaa-gfs-bdp-pds/) · [ContrailBench v1](https://bench.contrails.org/reports/v1/v1.html)
"""
season_table = ["## Seasonal results", "",
                "Each model flags 10% of flight distance within the indicated season. The annual table uses a single budget across all seasons.", "",
                "| 2024 season | Days | Earlier 12 windows | 12 complete windows | 27 windows | All 28 windows |",
                "| --- | ---: | ---: | ---: | ---: | ---: |"]
for period in ("winter","spring","summer","fall"):
    rows = s[s.period==period].set_index("model")
    values = " | ".join(f"{rows.loc[name,'area_capture']:.2%}" for name in names)
    season_table.append(f"| {period.title()} | {int(rows.days.iloc[0])} | {values} |")
report = report.replace("## Weather and observations", "\n".join(season_table)+"\n\n## Weather and observations")
(out/'Clean_Skies_28_window_results.md').write_text(report)
paths=['full28/window_coverage.csv','full28/weather_manifest.csv','full28/split_manifest.csv','full28/scores.csv','full28/daily_scores.csv','full28/models.joblib','full28/prepare.py','full28/fit.py','full28/evaluate.py','full28/archive.py','full28/matched.parquet','replay.py','historical_weather.py','recent_weather.py','cb2024/get_benchmark.py','lead2024/evaluate_lead.py','lead2024/archive.py','lead2024/out/comparison_dates.csv','lead2024/out/area_comparison.csv','seasonal/models.joblib','seasonal/split_manifest.csv','seasonal/scores.csv']
dest=out/'Clean_Skies_28_windows.zip'
with ZipFile(dest,'w',compression=ZIP_DEFLATED,compresslevel=3) as z:
    z.write(out/'Clean_Skies_28_window_results.md','Results.md')
    with ZipFile('lead2024/Clean_Skies_one_hour_forecasts.zip') as prior:
        z.writestr('requirements.txt',prior.read('requirements.txt'))
    for path in paths:
        z.write(path,compress_type=ZIP_STORED if path.endswith('.parquet') else ZIP_DEFLATED)
with ZipFile(dest) as z: assert z.testzip() is None
print(report[:1800],flush=True)
print('Validated archive', dest, dest.stat().st_size,flush=True)
