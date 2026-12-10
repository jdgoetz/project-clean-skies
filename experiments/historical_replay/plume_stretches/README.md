# Humidity stretches and rare-positive training

The **original fixed-pressure model** captured the most satellite-observed area on the annual benchmark, **61.53%**, at 10% of flight distance flagged. Google's published curve gave 65.73%. The combined humidity and positive-resampling model captured 61.00% annually and 61.04% at the alternate spring hour, a 0.30-point improvement there over the fixed-pressure baseline. The direction differed by period, and all annual paired intervals for the new variants versus baseline included zero.

The historical four-fold comparison selected **Minimum + duration + class weights** at 53.34% segment recall. Its annual satellite-area capture was 60.87%. Full-year 18 UTC and spring 21 UTC both use a 10% flight-distance budget. Spring at 18 UTC repeats the earlier seasonal comparison at 8.06%.

| Model | Training-window CV, segment capture | Annual 18 UTC, 363 days | Spring 18 UTC, 90 days | Spring 21 UTC, 90 days |
| --- | ---: | ---: | ---: | ---: |
| Original fixed-pressure model | 52.93% | 61.53% | 56.25% | 60.74% |
| Class weights only | 52.78% | 60.51% | 55.35% | 59.86% |
| Positive resampling only | 52.97% | 60.52% | 55.11% | 59.97% |
| Minimum humidity only | 53.12% | 61.39% | 56.32% | 59.75% |
| Near-saturation duration only | 52.88% | 61.48% | 55.74% | 60.82% |
| Minimum + duration | 53.07% | 61.39% | 56.32% | 59.75% |
| Minimum + duration + class weights | 53.34% | 60.87% | 56.47% | 60.72% |
| Minimum + duration + positive resampling | 53.20% | 61.00% | 56.16% | 61.04% |
| Minimum + duration at the 100% ceiling | 53.14% | 61.39% | 56.32% | 59.75% |
| Google published curve | — | 65.73% | 60.08% | 66.88% |

The unweighted final trees made 95 splits on minimum humidity and zero on duration when both were available. The minimum-only, minimum-plus-duration and 100%-ceiling variants produced identical full-data tree decision structures. Their probability calibration differed slightly across held-out training windows.

[Full scores](scores.csv) · [Paired weekly uncertainty intervals](weekly_intervals.csv)

- Minimum + duration changed annual area capture by **-0.14 points** (approximate 95% interval -0.87 to +0.62).
- Class weights only changed annual area capture by **-1.02 points** (approximate 95% interval -2.32 to +0.24).
- Positive resampling only changed annual area capture by **-1.01 points** (approximate 95% interval -2.24 to +0.12).
- Minimum + duration + class weights changed annual area capture by **-0.66 points** (approximate 95% interval -1.71 to +0.40).
- Minimum + duration + positive resampling changed annual area capture by **-0.53 points** (approximate 95% interval -1.48 to +0.40).

## Methods

All variants use the original two-hour fixed-pressure path, 12 samples spaced ten minutes apart, the same GFS forecast files, and the original ten-minute decision cutoff relative to the target hour. The minimum is taken across those 12 archived relative-humidity readings. Duration is ten minutes times the longest sequence of consecutive readings at or above the threshold. A dry reading interrupts a sequence. These are sampled-duration estimates. We use 95% for near saturation and repeat the two-feature comparison at the 100% reporting ceiling. Values are bounded at 100% in these inputs, so the features cannot measure how far above ice saturation the air was. Of the 1,738,307 training segments, 12.31% had at least one reading at or above 95% and 1.13% reached the ceiling. The trajectory means and endpoints were checked against the saved baseline on every training and test row.

The original training set contains 44,501 satellite matches across 28 observation windows. Balanced class weights give positive and negative examples equal total weight, with weights calculated inside each training fold. A separate experiment retains every original row and samples extra positives with replacement until exactly half the training rows are positives. Resampling takes place inside the training fold. Validation and final probability calibration keep the observed class proportions. All use the same estimator, settings and four whole-window calibration folds. The historical selection criterion is positive-count-weighted fold recall at 10% of segments. The annual benchmark measures captured area at 10% of flight distance.

March–May at 21 UTC includes 90 of those same calendar dates and a different set of flight passages. It provides a second forecast hour; both sets of observations have been examined in development. Weekly percentile intervals resample the same calendar weeks for each variant, with fitted thresholds fixed. Google scores follow the previously verified published curves and their issue times are unverified.

## Script index and rerun

| Script | Use |
| --- | --- |
| [features.py](features.py) | Reconstructs the sample sequence from the earlier archived fields and verifies the old means and endpoints before extracting the two new features and threshold sensitivity. |
| [fit.py](fit.py) | Reuses the fixed-pressure classifier and performs grouped calibration and final fitting under each feature set, class weighting or positive resampling. |
| [evaluate.py](evaluate.py) | Scores every variant on identical cells, verifies the frozen baseline against the prior report, writes daily and aggregate scores and paired weekly intervals. |
| [test_features.py](test_features.py) | Checks the uninterrupted-run calculation, inclusion of the threshold, and equal class sizes after resampling. |
| [Run_Humidity_Stretches.cmd](../Run_Humidity_Stretches.cmd) | Scores the prepared models on Windows. The optional --refit argument also retrains the variants. |

Use the historical replay folder as the working directory. For the Windows replay, extract the original Windows kit, the 3D plume add-on and the humidity-stretches add-on into the same folder. Run `Run_Humidity_Stretches.cmd` to score the saved fits or `Run_Humidity_Stretches.cmd --refit` to reproduce training before scoring. The prepared replay uses the weather and observations in the packages. The optional feature-generation step requires the archived GFS volumes and the research environment described in the [historical replay instructions](../README.md).

```bash
export PYTHONPATH=.:cb2024:lead2024 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
python -m unittest plume_stretches.test_features plume3d.test_trajectory
python plume_stretches/features.py train
python plume_stretches/features.py test
for model in balanced minimum duration both both_balanced at_ceiling upsampled both_upsampled
do
    python plume_stretches/fit.py "$model"
done
python plume_stretches/evaluate.py
```

[Original fixed-pressure results](../plume3d/README.md) · [Google Research presentation on training and path features](https://www.eurocontrol.int/sites/default/files/2023-11/2023-11-07-contrails-conference-session-004-mccloskey-machine-learned-contrail-forecasting.pdf#page=14) · [Physical definition of ice supersaturation](https://py.contrails.org/api/pycontrails.models.issr.html)
