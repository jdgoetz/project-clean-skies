# Following a contrail plume in three dimensions

On the 363-date 2024 benchmark, following forecast winds downwind at a fixed pressure captured **61.53%** of observed contrail area. Allowing the same air parcel to rise or sink captured **61.21%**. Both improved on the **60.17%** local cloud-ice model. Vertical motion helped at a separately evaluated spring hour, but its advantage over a fixed-pressure path varied with the sample.

## Scores

Each cell shows the share of satellite-positive grid-cell area captured. Each model in a column flags the same share of total flight distance. The spring 18 UTC budget reproduces the earlier seasonal comparison.

| Forecast | Annual 18 UTC, 363 dates, 10% flagged | Spring 18 UTC, 90 dates, 8.06% flagged | Spring 21 UTC, 90 dates, 10% flagged |
| --- | ---: | ---: | ---: |
| Original cloud ice at release | 60.17% | 54.81% | 60.84% |
| Downwind humidity and ice, fixed pressure | **61.53%** | **56.25%** | 60.74% |
| Downwind humidity and ice, changing pressure | 61.21% | 55.87% | **61.70%** |
| Google, published curve | 65.73% | 60.08% | 66.88% |

The annual gap to Google narrowed from 5.56 points for the original model to 4.20 for the fixed-pressure model and 4.52 for the 3D model. At the original spring hour the corresponding gaps were 5.27, 3.83 and 4.21 points. Google's archived predictions have unverified issue times.

The spring 21 UTC comparison uses new target hours on 90 of the existing dates. March through May had 92 days with raw flight and observation grids, including 90 with both Google comparison files. The 21 UTC and 18 UTC results can share weather systems. An independent year remains untested.

[Full-precision results](scores.csv) · [Paired differences and intervals](weekly_intervals.csv) · [Pressure changes along the path](pressure_displacement_hpa.csv)

## Daily allocation diagnostic

The fixed-pressure model captured 61.53% using its annual threshold. Keeping its within-day rankings and giving it Google’s flagged flight distance on each of the 363 dates raised capture to 62.74%. Google captured 65.73%, so 3.00 percentage points remained after matching daily traffic. The Google comparison uses the same two adjacent published thresholds and the same interpolation weight on every date to reconstruct its annual 10% operating point. Matching daily budgets is a retrospective diagnostic. It assesses where the difference occurs and does not establish what caused it.

## What changed

Both refitted models start with the prior cloud-ice classifier's inputs, including local temperature, humidity at three levels, local ice, horizontal winds, time and location. Each adds four predictors from the twelve forecast locations after release: average humidity, final humidity, average ambient cloud ice and final ambient cloud ice. Humidity here is GFS relative humidity. Ambient ice is GFS cloud ice mixing ratio.

Both calculations move the parcel horizontally with forecast winds for two hours in ten-minute steps. The 3D calculation additionally advances pressure using forecast vertical pressure velocity in Pa/s. Rising air moves toward lower pressure. Weather is interpolated in time, horizontally and in log pressure. These are air parcel paths. Vertical settling of individual ice crystals, plume dilution and wake descent would require additional physics.

Each evaluation starts at 250 hPa as a proxy for FL340, inside 20–50°N and 134–63°W. Both the target-hour and three-hour-forward weather volumes had to belong to the same GFS cycle and have archive timestamps by the cutoff, ten minutes before the center of the observation hour. Both versions use precisely the same forecast volumes. The ten-minute step interpolates a forecast. Each step uses the guidance available at the original cutoff.

Training reused the 1,738,307 flight segments from the original 28 observation windows and the original four whole-window calibration folds. Six older windows lacked the cloud ice field. Both versions use the tree's missing-value handling. Seven training paths, 16 of 2,947,246 annual evaluation cells and 18 of 722,775 evaluated spring 21 UTC cells had incomplete 3D features. Their traffic and observations remain included. For the complete annual paths, the median maximum pressure change was 4.39 hPa and the 90th percentile was 12.48 hPa.

The approximate 95% interval for the 3D minus fixed-pressure difference was **−0.87 to +0.21 points** for the year and **−0.42 to +2.78** at the new spring hour. These intervals resample calendar weeks in pairs across models, keeping the fitted models and operating thresholds fixed. The method captures variation across observed weeks and excludes training and model-selection uncertainty.

## Scripts and reproducibility

Run from the historical replay root. The shared [replay instructions](../README.md) describe the prepared inputs and Python environment. The private Windows add-on contains derived features and fitted models for both paths. Extract it into the original Windows kit alongside its Run_Local.cmd. Use Run_Plume_3D.cmd to score the saved models or Run_Plume_3D.cmd --refit to refit and score both. Set OMP_NUM_THREADS if you want to change the threads per fit. The launcher defaults to three.

| Script | Purpose |
| --- | --- |
| [weather_train.py](weather_train.py) | Completes vertical-wind and cloud-ice coverage for the last weather interval of each training window using the original archive cycles. |
| [weather_test.py](weather_test.py) | Fetches bracketing forecast volumes at six pressure levels, with archive-time and GRIB validity checks. |
| [spring_weather.py](spring_weather.py) | Selects the 21 UTC weather cycle available by 20:50 and inventories the matched flight, observation and Google files. |
| [trajectory.py](trajectory.py) | Follows the air parcel and samples humidity and ice at each step in both variants. |
| [test_trajectory.py](test_trajectory.py) | Tests rising, sinking and level paths against known pressure changes and sample values. |
| [prepare.py](prepare.py) | Joins path features to identical training and evaluation rows and verifies the earlier fixed-pressure humidity features. |
| [fit.py](fit.py) | Fits both classifiers using the original baseline settings and grouped calibration folds. Supports the original archive and Windows prepared inputs. |
| [evaluate.py](evaluate.py) | Computes paired area and kilometer capture at the specified traffic shares. Checks the original baseline, Google totals and spring operating point. |
| [daily_allocation.py](daily_allocation.py) | Reads the prepared model features and published Google threshold curves. Reproduces the annual comparison and measures how much of its gap remains at matched daily traffic shares. Run after evaluate.py. |
| [uncertainty.py](uncertainty.py) | Calculates paired weekly resampling intervals from the per-day area totals. |
| [Run_Plume_3D.cmd](../Run_Plume_3D.cmd) | Runs the prepared experiment on Windows using the original environment and dataset. |

To regenerate the features from the earlier prepared archives, run these commands with the paths in the replay instructions on PYTHONPATH. The archive steps require network access and the original dependencies, including ecCodes and pycontrails.

```bash
python plume3d/weather_train.py
python plume3d/weather_test.py
python plume3d/spring_weather.py
python plume3d/prepare.py train
python plume3d/prepare.py 18
python plume3d/prepare.py 21
python -m unittest plume3d.test_trajectory
python plume3d/fit.py
python plume3d/evaluate.py
python plume3d/uncertainty.py
```

[NOAA GFS archive](https://registry.opendata.aws/noaa-gfs-bdp-pds/) · [ContrailBench release](https://bench.contrails.org/reports/v1/v1.html)
