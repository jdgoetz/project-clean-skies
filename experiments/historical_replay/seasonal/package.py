"""Bundle the actual results, model objects, sources and rerun instructions."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import pandas as pd

root = Path("seasonal")
results = pd.read_csv(root / "scores.csv")
annual = results[results.period == "Annual"].set_index("model")
baseline, expanded, control = [annual.loc[n] for n in ("original_7_days","all_seasons_12_days","all_seasons_same_rows")]
delta = (expanded.area_capture - baseline.area_capture)*100
peer = pd.read_csv("lead2024/out/area_comparison.csv").set_index("model")
text = f"""# Project Clean Skies four-season training experiment

The 12-day model captured {expanded.area_capture:.2%} of satellite-positive area at a 10% flight-distance budget. The seven-day model captured {baseline.area_capture:.2%}. The difference was {delta:+.2f} percentage points on the same 363 evaluation dates in 2024.

| Model | Training dates | Training segments | Positive area captured | Satellite-matched flight km captured |
| --- | ---: | ---: | ---: | ---: |
| Seven-day reference | 7 | 473,773 | {baseline.area_capture:.2%} | {baseline.km_capture:.2%} |
| Four seasons | 12 | 802,909 | {expanded.area_capture:.2%} | {expanded.km_capture:.2%} |
| Four seasons at the original sample size | 12 | 473,773 | {control.area_capture:.2%} | {control.km_capture:.2%} |

Each percentage in the last column uses all satellite-matched flight kilometers as its denominator. The published comparison curves give {peer.loc['Contrails.org','area_capture']:.2%} area capture for Contrails.org and {peer.loc['Google','area_capture']:.2%} for Google at the same traffic budget. Their operational publication times remain unknown.

## Capture by evaluation season

Each row gives both models a fresh 10% flight-distance budget within that season. The annual figures above use one budget for the whole year.

| 2024 season | Evaluated days | Seven days of training | Twelve days of training | Difference in points |
| --- | ---: | ---: | ---: | ---: |
"""
for s in ("winter","spring","summer","fall"):
    g = results[results.period == s].set_index("model")
    a,b = g.loc["original_7_days"],g.loc["all_seasons_12_days"]
    text += f"| {s.title()} | {int(a.days)} | {a.area_capture:.2%} | {b.area_capture:.2%} | {(b.area_capture-a.area_capture)*100:+.2f} |\n"
text += """
## Design

All fits use the original gradient-boosted tree settings, features and training label. The original tree retained its existing fitted weights. The expanded tree adds three fall dates and two winter dates to the original three spring and four summer dates. The sample-size control draws the original total number of rows from the twelve dates, in proportion to each date's eligible segments, with a fixed random seed. March 3, 2020 is separate from tree fitting and serves as a common probability calibration date. The calibration curves preserve score order. The seven-day model exactly reproduces the earlier weather-first ranking to rounding precision.

The 2019–2020 training records use the original archived 06 UTC GFS weather matched to segment location, pressure and the closest included three-hour valid time. For 2024, all models use the same archived weather available by 17 UTC, one hour before the 18 UTC benchmark hour. Daily checks verify the weather archive timestamps. On the one-degree grid we interpolate the weather variables to each evaluation cell before predicting. The comparison covers the same geographic rectangle and flight level, approximately 34,000 feet, as the prior run.

The evaluation dates are held out from fitting and calibration. Previous project work already examined this benchmark, making this an exploratory comparison. Five additional training dates change both seasonal coverage and the particular weather systems sampled. Only two winter days entered the fit. The sample-size control tests sensitivity to the number of training rows. The labeled target is a satellite-matched contrail. The traffic archive supplies the flight distance used for the common operating budget.

## Reproduction

Use Python 3.12 and the pinned packages in `requirements.txt`. The archive includes the three fitted models, the exact 2019–2020 training and calibration table, and the frozen original tree. Intermediate 2024 weather and observation caches may be shared with the previous one-hour replay. Run these commands from the extracted folder.

```sh
python -m pip install -r requirements.txt
export PYTHONPATH=.:lead2024:cb2024 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
mkdir -p lead2024/cache/gfs
python seasonal/fit.py
python lead2024/archive.py
python cb2024/get_benchmark.py
python seasonal/evaluate.py
```

The fitted model file maps each experiment name to its features, estimator and calibration model. The split manifest gives dates, row counts and positive matches. The daily CSV uses the annual operating point. The scores CSV includes annual and seasonal results with separately calculated operating points. Archived training weather initialization was checked. The one-hour availability check is specific to the 2024 evaluation inputs.

[Historical labeled segments](https://storage.googleapis.com/contrails_measurement_paper_data/contrail_bench_dataset.csv) · [GFS forecast weather](https://registry.opendata.aws/noaa-gfs-bdp-pds/) · [ContrailBench v1](https://bench.contrails.org/reports/v1/v1.html)
"""
(root / "Results.md").write_text(text)
paths = ["seasonal/Results.md","seasonal/scores.csv","seasonal/daily_scores.csv","seasonal/split_manifest.csv",
         "seasonal/models.joblib","seasonal/training_data.parquet","seasonal/prepare.py","seasonal/fit.py","seasonal/evaluate.py",
         "diag24/diagnostics.csv","lead2024/out/comparison_dates.csv","lead2024/out/area_comparison.csv","lead2024/archive.py",
         "lead2024/evaluate_lead.py","cb2024/get_benchmark.py","replay.py","recent_weather.py","historical_weather.py","run_inputs/weather_only.joblib"]
dest = root / "Clean_Skies_four_season_results.zip"
with ZipFile(dest,"w",compression=ZIP_DEFLATED,compresslevel=2) as z:
    for name in paths:
        z.write(name,"Results.md" if name=="seasonal/Results.md" else name)
    with ZipFile("lead2024/Clean_Skies_one_hour_forecasts.zip") as old:
        z.writestr("requirements.txt",old.read("requirements.txt"))
with ZipFile(dest) as z:
    assert z.testzip() is None and len(z.namelist()) == len(paths)+1
print(dest,dest.stat().st_size)
