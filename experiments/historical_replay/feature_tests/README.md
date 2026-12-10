# New weather features

Compare seven additions to the frozen three-altitude Clean Skies forecast. Each variant uses the same 28 historical training windows and 363 benchmark dates. The ten-minute cutoff refers to the regional target hour. The fitted tree for the baseline is reused. The other variants refit the same estimator family and hyperparameters.

[Results and interpretation](RESULTS.md)

| Script | Inputs and outputs |
| --- | --- |
| [get_train.py](get_train.py) | Downloads stride-four historical GFS fields on a one-degree grid for each training weather time and the next three-hour valid time from the same cycle. Records the source hash and valid times in each cached file. |
| [get_test.py](get_test.py) | Extracts 250 hPa fields valid at 18 and 21 UTC from NOAA GFS files. Verifies forecast metadata and that each file was available by 17:50 UTC on the target date. |
| [features.py](features.py) | Samples pressure-level fields, computes spherical horizontal vorticity and divergence, and estimates humidity along a two-hour constant-pressure wind trajectory. The seven groups are defined here. |
| [prepare.py](prepare.py) | Joins features to the original segment and evaluation-cell keys. Verifies wind and humidity against the baseline and saves feature coverage and weather availability. |
| [fit.py](fit.py) | Runs the seven single additions, all seven together, and a combination of up to three groups selected using held-out historical weather windows. Fits and calibrates every scored variant and saves the historical choice before opening 2024 outcomes. |
| [evaluate.py](evaluate.py) | Predicts on identical regional cells, computes each operating point at exactly 10% of annual flown distance with fractional ties, and reproduces the archived baseline. |
| [report.py](report.py) | Builds the comparison table, training coverage counts and interpretation from the score files, selection manifest and availability audit. |

## Run with the prepared study

Work from the parent historical replay directory. Use its Python 3.12 dependencies, the full28 matched segments and split and weather manifests, the aligned humidity feature table, and the data directory from the timing bundle. The timing bundle also contains ten_minute_results.csv alongside data/. Allow network access for the two weather-download stages. Intermediate forecasts, training features, daily cell grids and estimators are stored under feature_tests/.

```bash
export CLEAN_SKIES_TIMING_DATA=/path/to/Clean_Skies_Experiment_Notebooks/data
export PYTHONPATH=.:lead2024:cb2024
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
python feature_tests/get_train.py
python feature_tests/get_test.py
python feature_tests/prepare.py train
python feature_tests/prepare.py test
python feature_tests/fit.py
python feature_tests/evaluate.py
python feature_tests/report.py
```

## Local Windows replay

The [Windows instructions](LOCAL_WINDOWS.md) describe the prepared data bundle, automatic CPU and memory settings, and manual overrides.

| Script | Purpose |
| --- | --- |
| [run_local.py](run_local.py) | Creates the local Python environment, chooses parallel fits and threads, and runs fitting, evaluation and reporting with stage timings. |
| [Run_Local.cmd](../Run_Local.cmd) | Launches the replay with Python 3.12 from Windows PowerShell or Command Prompt. |
