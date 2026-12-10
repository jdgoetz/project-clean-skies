# Historical contrail forecast experiments

Clean Skies trains a classifier on historical aircraft segments with satellite matches, then evaluates gridded forecasts against ContrailBench. The script index below maps each processing step to its input and output. For subsequent runs, record the script revision, input data, fitted model, cutoff, evaluated dates, traffic budget and score. A shared script can support multiple runs.

The [seven-feature comparison](feature_tests/RESULTS.md) evaluates downwind humidity, vertical motion, cloud ice, snow, cloud cover, rotation and divergence. Its [script index](feature_tests/README.md) also gives the rerun commands.

The [three-dimensional plume experiment](plume3d/README.md) compares downwind humidity and cloud ice along fixed-pressure and rising or sinking paths, with an additional spring target hour.

The [humidity and class-balance comparison](plume_stretches/README.md) evaluates the minimum humidity, the length of humid stretches and two ways of giving rare satellite matches more influence during training.

## What changed

The 2024 comparison covers 363 common dates, the hour centered on 18 UTC, FL340 and the study rectangle from 20–50°N and 134–63°W. Each annual score measures satellite-positive grid-cell area captured when flagging 10% of flown distance. Kilometer-weighted capture uses a different denominator. The segment-level research release used in the early five-model tests has a different metric again.

| Model or replay | Area captured | Change being tested |
| --- | ---: | --- |
| Original one-hour baseline | 52.64% | Original tree with interpolated cell scores |
| Weather interpolated before scoring | 53.30% | Look up forecast weather at each evaluation cell before applying the tree |
| Four-season training | 56.52% | Expand the training sample from seven to twelve dates |
| All 28 historical windows | 57.11% | Expand training weather coverage and calibrate using held-out whole windows |
| Three humidity levels, one-hour lead | 58.52% | Add relative humidity at 200 and 300 hPa alongside 250 hPa on the original 1° grid |
| Same model, ten-minute lead | 58.52% | Move the decision cutoff from 17:00 to 17:50 UTC while keeping model and evaluation cells fixed |

The 0.25° grid with all three humidity levels scored 57.26%. The ten-minute replay admitted a newer weather file on October 15 only. Full-precision area capture was 58.51525% at one hour and 58.51581% at ten minutes. The underlying observations pool passages between 17:30 and 18:30, so the nominal lead is relative to the center of the hour. The published comparator scores were 58.31% for Contrails.org and 65.73% for Google. Their historical issue times remain unverified. These model variants have been compared repeatedly on the same dates.

[Humidity experiment scores](reference/humidity_scores.csv) · [Timing experiment scores](reference/lead_time_scores.csv) · [Published comparators and original one-hour baseline](reference/one_hour_baseline_and_providers.csv)

## Run the timing comparison

Use Python 3.12 for the saved estimator. From this directory, install the replay dependencies and point the command at the extracted notebook bundle’s data directory. It contains the two weather vintages, the benchmark observations, the traffic weights, the frozen model and the one-hour reference score. Inference runs offline.

```bash
python -m pip install -r requirements.txt
python timing/compare.py --data /path/to/Clean_Skies_Experiment_Notebooks/data --output lead_time_scores.csv
```

For rebuilding the wider historical study, run scripts with this directory as the working directory. For the original import layout set `PYTHONPATH=.:cb2024:lead2024:humidity` on macOS/Linux or `$env:PYTHONPATH=".;cb2024;lead2024;humidity"` in PowerShell. Keep raw archives and trained artifacts in the prepared study workspace. Start from the previously saved study packages or acquire the original data and create the output and cache directories used by each stage. Historical segment training starts with the [public flight-segment CSV](https://storage.googleapis.com/contrails_measurement_paper_data/contrail_bench_dataset.csv) at `public_data/contrail_bench_dataset.csv`. Evaluation uses the [ContrailBench v1 grids](https://bench.contrails.org/reports/v1/v1.html) and [NOAA GFS archives](https://registry.opendata.aws/noaa-gfs-bdp-pds/).

## Script index

### Historical segments and coverage checks

| Script | Input and result |
| --- | --- |
| [study/inventory.py](study/inventory.py) | Inventories public FL350 benchmark objects by source and hour into a coverage CSV. |
| [study/weather.py](study/weather.py) | Reads selected GFS fields for the original FL350 pilot and records weather values and archive timestamps. |
| [study/score_original.py](study/score_original.py) | Repeats the original package’s synthetic fit, checks saved predictions and applies it to the pilot points. Requires the installed contrail_lab package, repo path argument and prepared pilot inputs. |
| [check_sources.py](check_sources.py) | Checks dated aircraft-position samples and GOES image availability and writes the source spot checks. |
| [track_pilot.py](track_pilot.py) | Pairs public aircraft snapshots and inventories satellite scenes on sampled dates to assess geographic coverage. |
| [match_example.py](match_example.py) | Checks flight telemetry against the published AF6113 positive example using its observation coordinates and the historical track archive. |
| [historical_weather.py](historical_weather.py) | Downloads archived 06 UTC GFS weather for the initial historical observation samples. |
| [replay.py](replay.py) | Joins archived weather to labeled segments, fits weather-only, weather-plus-physics and Google-correction trees, and compares them with released Google and CoCiP scores. Writes segment scores and the frozen weather-only estimator. |
| [recent_weather.py](recent_weather.py) | Selects archived GFS weather by cutoff and computes the physics rule on a regional grid for the 2025–2026 pilot. |
| [finish_forecasts.py](finish_forecasts.py) | Applies the weather-only estimator to the pilot caches, exports grid predictions and checks sampled flight coverage. The pilot lacks matched outcomes for a skill score. |

### Six-hour and one-hour 2024 comparisons

| Script | Input and result |
| --- | --- |
| [cb2024/get_weather.py](cb2024/get_weather.py) | Reuses the regional weather downloader for the 2024 six-hour cutoff. |
| [cb2024/get_benchmark.py](cb2024/get_benchmark.py) | Caches the ADS-B, ContrailWatch and provider comparison shards for FL340 at 18 UTC. |
| [cb2024/evaluate.py](cb2024/evaluate.py) | Scores the frozen tree against the gridded observations and computes the provider comparison on overlapping dates. |
| [cb2024/package_run.py](cb2024/package_run.py) | Builds the six-hour report and reproducibility archive from its daily and aggregate tables. |
| [lead2024/archive.py](lead2024/archive.py) | Selects the latest eligible archived GFS file at 17 UTC and records the selected cycle and timestamp. |
| [lead2024/evaluate_lead.py](lead2024/evaluate_lead.py) | Replays the one-hour decision and computes matched area and distance at a specified traffic budget. Later experiments reuse its scoring functions. |
| [lead2024/export_forecasts.py](lead2024/export_forecasts.py) | Exports six-hour and one-hour grids and audits timing metadata in provider shards. |
| [diag24/check.py](diag24/check.py) | Tests interpolating weather before scoring and compares two humidity-only ranking rules against the original interpolation. |

### Training windows and seasonal controls

| Script | Input and result |
| --- | --- |
| [seasonal/prepare.py](seasonal/prepare.py) | Matches the initial and additional seasonal training dates to GFS weather. |
| [seasonal/fit.py](seasonal/fit.py) | Fits the four-season tree and a training-row-count control, and writes the split manifest and fitted models. |
| [seasonal/evaluate.py](seasonal/evaluate.py) | Scores the seasonal fits on the same 2024 cells and exports annual, seasonal and daily results. |
| [seasonal/package.py](seasonal/package.py) | Packages the seasonal results, training data and fitted estimators. |
| [full28/archive.py](full28/archive.py) | Finds all historical observation windows and downloads overlapping valid-time weather grids. |
| [full28/prepare.py](full28/prepare.py) | Interpolates weather to timestamped flight segments and writes the matched table and window coverage. |
| [full28/fit.py](full28/fit.py) | Fits training-window controls, including a 27-plus-one split and a 28-window tree with four-fold calibration grouped by window. |
| [full28/evaluate.py](full28/evaluate.py) | Scores frozen window variants on the common 2024 dates and exports daily and aggregate scores. |
| [full28/deliver.py](full28/deliver.py) | Builds the run report and archive with the fit, matched data, splits and weather provenance. |
| [diagnostics/clean_skies_season_budget.py](diagnostics/clean_skies_season_budget.py) | Tests matching Contrails.org’s seasonal shares of flagged traffic in hindsight for the 12-window fit. |
| [diagnostics/clean_skies_budget_full28.py](diagnostics/clean_skies_budget_full28.py) | Repeats that retrospective traffic-allocation diagnostic for the 28-window fit. |
| [diagnostics/google_seasons.py](diagnostics/google_seasons.py) | Keeps the cloud-ice model fixed and interpolates Google's published curve to the same share of flight distance within each season. Reads feature_tests/daily.csv and the cached provider shards. |

### Humidity inputs and decision time

| Script | Input and result |
| --- | --- |
| [humidity/get_train.py](humidity/get_train.py) | Retrieves quarter-degree humidity from the archived weather cycles corresponding to the 28 training windows. |
| [humidity/prepare.py](humidity/prepare.py) | Extracts single-level and three-level humidity features for the historical labeled flight segments and aligns them with the original matched table. |
| [humidity/fit.py](humidity/fit.py) | Fits the coarse-profile, fine-center and fine-profile trees with the same window folds. Retains the single-level baseline for comparison. |
| [humidity/get_test.py](humidity/get_test.py) | Retrieves the 200, 250 and 300 hPa evaluation humidity fields and checks archive availability against the one-hour cutoff. |
| [humidity/evaluate.py](humidity/evaluate.py) | Compares all four humidity variants at equal traffic cost and writes daily, regional and seasonal scores. Also computes the hindsight seasonal-budget diagnostic. |
| [humidity/report.py](humidity/report.py) | Summarizes the humidity comparison and packages its inputs, estimators, scores and rerun sources. |
| [timing/prepare.py](timing/prepare.py) | Builds the compact timing dataset from completed one-hour and benchmark caches and checks whether newer 18 UTC guidance was available at 17:50. |
| [timing/compare.py](timing/compare.py) | Reruns the frozen three-altitude tree for both cutoffs, checks the one-hour result against its reference, and writes the two operating points. |

The follow-up [feature experiments](feature_tests/RESULTS.md) compare these additions against the ten-minute, three-altitude baseline.
