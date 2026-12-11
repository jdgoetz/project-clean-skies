# Daylight contrail experiment

## Question

Can a flight planner rank the flight kilometers associated with the most satellite-detectable cloud area over time? Each model flags exactly 10% of the same evaluated distance. This is a retrospective association test. The replay uses realized positions as proxies for a planned route. No scan following the flight enters the forecast features.

## Two distinct denominators

The annual reference uses all scored cells in the 2024 18 UTC FL340 annual replay. Its numerator is the cosine-of-latitude weight of flagged grid cells containing at least one ContrailWatch match. Its denominator is the weight of all such positive cells. Matched-distance capture instead sums attributed kilometers. The cell score describes where an aircraft flew. It cannot tell us the subsequent cloud footprint.

The regional experiment follows pixels near the path where a plume would drift. One matched 2 km by 2 km pixel contributes 4 km² at that scan. Trapezoidal integration between five scans gives weights of 10, 20, 25, 30 and 15 minutes. The window covers 100 minutes between scans. Each segment receives a sum in km²·h. We verified daylight over a 10 km grid throughout the image domain. The result is a proxy for track-associated coverage. It does not measure ground visibility, sunlight loss, net radiative forcing, or the benefit of moving a flight.

## Observations and matching

- The sampling plan takes the 1st, 11th and 21st of each month of 2024. The March 21 first follow-up scan lacks single-band channels 14 and 15. The corresponding multiband product had no valid channel 14 pixels. Complete cases span all 12 months.
- The regional grid is Lambert azimuthal equal-area, 1,536 km by 1,024 km, centered at 39° N, 84° W. The navigation uses a 10.4 km cloud height to account for parallax. Height errors, the varying footprint of native pixels, the nearest-pixel projection and tile boundaries can shift or break detections.
- Public aircraft replays supply the 18:00–18:15 UTC positions at minute boundaries from 30-second slices. We accept pairs one minute apart spanning 8–21 km, with both reported pressure altitudes between 30,100 and 38,500 feet and a difference of at most 300 feet. The 200–300 hPa grid brackets these levels. The study requires each projected center to remain at least 50 km from the image boundary at every scan. Each track ID is local to one date.
- We use GOES-16 channels 11, 13, 14 and 15 and ContrAI's pretrained CoaT-U. The 17:56 UTC scan screens for existing aligned features. Follow-up scans start at 18:26, 18:46, 19:06, 19:36 and 20:06 UTC. Planned midpoints are within 30 seconds of the recorded scene midpoints. Nominal ages are 20, 40, 60, 90 and 120 minutes at the center of the flight window. The first scan is about 13–27 minutes after the individual segment. The earliest visible time is unknown.
- Linear features must have at least five pixels and a principal-axis aspect ratio of at least 3. We apply a score threshold near 0.15 and repeat the test at 0.50. Wind carries both endpoints to each scan time using fixed-pressure GFS winds, allowing the predicted axis to rotate. The preflight check uses backward displacement. Each accepted pixel lies within 6 km cross-track, inside the segment with 1 km end tolerance, and within 30° of the projected orientation. The closest compatible cross-track candidate wins each pixel, with along-track distance breaking ties. A segment with a pre-passage match receives zero post-passage area.
- Gryspeerdt et al. used five-minute object tracking, matching contrail centers to paths and carrying object identity across overlapping images. We re-match pixels to one-minute segments at each available scan. Consecutive detections can come from different clouds. A missed scan can also split a real track. The control moves all predicted paths 35 km to either side and repeats the entire procedure, including the pre-passage check. The mean of both controls measures how much signal nearby paths can collect. Nearby flight corridors and shared weather make this an imperfect placebo. Its ratio cannot be converted directly to a false-match rate.
- The primary target includes isolated detections. The repeat target requires two or more positive scans. A stricter diagnostic requires the first post-passage scan plus any later scan. These sensitivity checks help identify dependence on chance matches. Cases with no accepted pixels have zero *detected* coverage.

## Forecasts and literature comparisons

GFS 12 UTC six-hour forecasts were archived by 17:30 UTC. We interpolate the 0.5° fields in location and log pressure at 200, 250 and 300 hPa. Weather is held at the 18 UTC valid time throughout advection. Only the realized route and forecast fields are used to generate the weather predictors.

The weather model includes temperature, relative humidity over ice, mean and minimum humidity along a two-hour path, log mean and standard deviation of cloud ice, wind shear and pressure velocity. The full model adds pressure altitude, fraction of trajectory samples at or above ice saturation, and the difference between air temperature and the Schmidt–Appleman formation threshold, with a hinge at zero. That threshold comes from the liquid-saturation mixing-line tangent, solving for the critical temperature at fixed relative humidity. We use overall propulsion efficiency 0.37, a water emission index of 1.25 kg/kg and heat of combustion of 43 MJ/kg. We repeat the descriptive split with assumed efficiencies 0.34 and 0.40. Aircraft-specific efficiency, engine type and soot emissions are unavailable in these snapshots.

We fit regularized Poisson regressions as nonnegative mean models with distance exposure. The same feature set is used to compare detection count, area-hours and repeat area-hours. Model names in the CSVs use `detect` for an indicator of any match, `area` for area-hours, `repeat` for at least two scans, `early` for the first and a later scan, and `first_area` for area in the first post-passage scan. Each target is scaled to its training mean before fitting. Models train on ten months and score the other two in six contiguous two-month folds. Folds never split a date or track. The entire procedure is exploratory, with future months in some training folds. The actual track locations are used as if they were planned. Fresh-year testing is needed for prospective skill.

For the conditional duration model, the clock starts with the first scheduled post-passage scan. A first miss puts disappearance between the preceding and current scan. Uninterrupted runs through the final image are right-censored. Later reappearances do not extend that run. We fit a Weibull survival function exp[−(λt)^k] with t in hours by interval likelihood. Gierens and Vázquez-Navarro used a probability plot and obtained k=0.630 and λ=1.676 per hour for observable lifetimes. We compare their curve at identical elapsed times. Differences in tracking, region and cadence preclude interpreting this as a comparison of true physical lifetimes. We omit their extrapolation beyond detection and width-based estimate of unseen early growth because our cross-track gate constrains widths.

For prediction, the fitted log rate depends on standardized temperature margin, altitude, mean downwind humidity and shear. The Weibull score multiplies predicted first-scan area per kilometer by expected detectable time in the window, assuming constant area conditional on survival. This omits later spreading and trails appearing after the initial scan. The first-area-only ranking isolates the value of adding the duration model.

The archived Clean Skies comparison uses the nearest available FL340 score. The narrow sample is within 500 feet of FL340 and 18 km of a scored cell center. A broader sensitivity sample uses 1,000 feet and 20 km. These are approximate pairings on a restricted pilot. We do not have Google scores for the new labels.

To check for confounding across dates, we also compare initially matched segments below and above each specified cutoff on days containing both groups. The within-day difference is weighted by the product of group counts divided by their sum. This is equivalent to a linear probability model with date intercepts and one binary predictor. The report includes the number of eligible days and percentile intervals resampling these days. Sparse groups and related segments limit inference. The check is descriptive and omits other covariates.

The annual experiment separately fits log-linear adjustments to the archived upwind ranking, with the same two-month holdouts, positive-cell area as the response, and traffic kilometers as exposure. A score-only recalibration controls for changes in cross-fold scaling. The extra inputs use 250 hPa, the fixed-level approximation for FL340. The 2024 benchmark had already informed model development. As a forward check, we also freeze the humidity adjustment after June and re-budget the pooled July–December distance. The simple ranking function in forward.py is log(max(upwind, 0.000001)) + coefficient × (RHi − 70), where RHi uses percentage points. A constant shift and positive rescaling of log intensity leave the ranking unchanged. The coefficient fitted on all 363 dates is provided only for tests on new dates. The regional transfer comparison uses the six held-out annual folds.

## Uncertainty and files

The pooled budget can move traffic between dates. The daily budget selects 10% separately each day. A tied score at the cutoff receives proportional credit. We use 4,000 paired draws with replacement, resampling dates for the pilot and calendar weeks for the annual comparison, restoring the pooled distance budget on every draw. Descriptive relations, controls and daily scores use 5,000 date draws. Weibull parameter intervals use up to 500 identifiable resamples. These percentile ranges hold fitted predictions fixed and omit training variability, model-selection uncertainty and systematic label error. The number of distinct weather dates is the primary constraint.

| Script | Role |
|---|---|
| acquire.py | Download NOAA scenes, forecast ranges and aircraft replays with caching |
| geometry.py | Compute equal-area coordinates and geostationary viewing angles |
| detect.py | Load verified detector weights and score infrared tiles |
| segments.py | Decode trajectories, apply forecast winds and calculate weather and threshold features |
| attribute.py | Allocate eligible pixels, integrate area and repeat shifted controls |
| duration.py | Fit a conditional Weibull model within each training fold |
| model.py | Train and score held-out forecasts and compute daily intervals |
| survival.py | Estimate the duration curve, temperature, humidity and altitude relationships |
| within_day.py | Compare repeat rates across temperature, altitude and humidity groups on common days |
| plot.py | Draw the annual changes and observed retention curve using aggregate tables |
| forward.py | Fit the humidity correction through June and test it on the remaining months |
| transfer.py | Match held-out annual humidity scores to the two FL340 subsets and score area-hours |
| annual.py | Re-score the annual grid with threshold and humidity adjustments |
| intervals.py | Re-establish the pooled flight budget inside each paired bootstrap draw |
| checks.py | Check daylight, timings, unique segment keys, integration, budgets and control sensitivity |

## Reproduction

Run in this directory with Python 3.12 and CPU PyTorch. Extract `scored_cells.parquet` from the Clean Skies 363-date replay into this working directory. Raw downloads and intermediate data stay outside version control. Use a fresh cache if changing thresholds, source versions, geometry or weather processing. The first 17 post-flight masks used float32 and subsequent inference used CPU bfloat16. Pixel counts close to threshold may vary with hardware. The script records the precision split and validates the final weights. The initial encoder-only checkpoint is unnecessary because the final checkpoint covers every layer.

```bash
python -m pip install -r requirements.txt
git clone https://github.com/Aircraft-Operations-Lab/ContrAI.git cache/ContrAI
git -C cache/ContrAI checkout 8e86925b69b836b7c31e547bca26ab2706dcc810
curl -fL https://zenodo.org/records/17599045/files/coat_model.pth -o cache/coat.pth
python acquire.py
python detect.py cache/ContrAI cache/coat.pth
python segments.py scored_cells.parquet
python attribute.py
python model.py
python intervals.py
python survival.py
python within_day.py
python checks.py
python annual.py scored_cells.parquet
python intervals.py annual
python forward.py scored_cells.parquet
python transfer.py scored_cells.parquet
python plot.py
```

## Sources

- [Gierens and Vázquez-Navarro, 2018, especially section 2](https://doi.org/10.1127/metz/2018/0888)
- [Gryspeerdt et al., 2024, especially sections 2 and 3 and figures 4–8](https://doi.org/10.1088/1748-9326/ad5b78)
- [ContrAI architecture and inference](https://github.com/Aircraft-Operations-Lab/ContrAI) and [model weights](https://zenodo.org/records/17599045)
- [NOAA GOES](https://registry.opendata.aws/noaa-goes/), [NOAA GFS](https://registry.opendata.aws/noaa-gfs-bdp-pds/), [airplanes.live](https://globe.airplanes.live/), [tar1090](https://github.com/wiedehopf/tar1090) and [ContrailBench v1](https://bench.contrails.org/reports/v1/v1.html)
- [Schmidt–Appleman criterion equations](https://py.contrails.org/api/pycontrails.models.sac.html)
