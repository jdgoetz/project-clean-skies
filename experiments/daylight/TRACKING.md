# Five-minute contrail tracking

[Findings and counts](TRACKING_RESULTS.md) · [Original pilot](README.md)

## What counts as one example?

A family is a set of linked cloud components, including plausible splits and merges. Its representative is the first eligible chain to reach three observations, breaking ties by area in those first three scans. This avoids choosing the longest-lived branch using future information. Fragmentation can still split a real trail and a merger can combine different trails. A cloud family alone does not establish a source flight.

The **paired** cohort retains one family per local aircraft identifier per date. The **screened** cohort also requires third-scan support and a mostly clear detector mask before the aircraft arrived. This is the counter used for the 100,000 target. It measures deduplicated candidates. Independent review of images and flight attribution is still needed. Shared weather also makes observations statistically dependent. Neither repeated scans nor individual flight minutes contribute to the count.

## Inputs and audit trail

- [NOAA GOES-16](https://registry.opendata.aws/noaa-goes/) CONUS ABI single-band CMI channels 11, 13, 14 and 15. The main grid is 768 by 512 at 2 km, centered on 39° N, 84° W, with navigation at 10.4 km. Scans start near 17:56 UTC and end at 00:06 the following day, with two lead-in scans and 73 scans from minute zero through 360. Nominal center time at minute zero is 18:07:36 UTC. These windows can extend into darkness. No daylight-only inference is implied.
- The [ContrAI](https://github.com/Aircraft-Operations-Lab/ContrAI) CoaT-U weights are frozen. The original six masks per pilot day were reused. New imagery was rounded to 8-bit false-color channels before CPU bfloat16 inference. January 1, February 1, March 1 and April 1 exceptions to the original inference precision are documented in [METHODS.md](METHODS.md). For an exact regeneration of reused masks, reproduce the pilot first. Threshold crossings can vary across devices. Masks from different profiles must remain separate.
- [NOAA GFS](https://registry.opendata.aws/noaa-gfs-bdp-pds/) 0.5° winds, temperature, specific humidity, vertical velocity and cloud ice at 200, 250 and 300 hPa. The regional run interpolates 12 UTC forecasts at leads 6, 9 and 12 hours in time, horizontal position and log pressure. Values outside the pressure and time range are clamped to the endpoints. Actual weather and cloud altitude remain uncertain.
- [airplanes.live](https://globe.airplanes.live/) historical positions from 17:00 UTC through the final scan. Accept 30,100–38,500 ft, 45–75 seconds between samples, altitude changes at most 300 ft and speeds of 130–355 m/s. Anonymous aircraft IDs are local to each date. The same aircraft making two flights is counted at most once. The archived inputs are observations of actual traffic. They do not represent proposed routes.

## How linking works

1. Find eight-connected components with at least five pixels scoring 39/255 or more. One of the first two footprints must peak at 128/255 or more, have aspect ratio at least three and span at least 18 km. Two of the first three footprints must reach the peak threshold.
2. Move every pixel at 250 hPa using the forecast wind. Compare masks in both directions within 4 km after five minutes or 6 km for one missed observation. Require at least 45% overlap in one direction and 8% in the other, reject strongly conflicting elongated orientations, and score the harmonic mean of the overlaps times an orientation weight. Maximize total one-to-one score by linear assignment. Group plausible competing links before counting. Later footprints can widen or lose linearity. The detector itself remains sensitive to linear clouds.
3. Repeat the linkage with no bridge, a 128/255 segmentation cutoff and 35 km north/south displacements of the predicted footprints. Stricter masks can break broad components into more pieces. Never add results across variants.
4. Project both endpoints of candidate legs aged 3–35 minutes at first detection with three wind steps at altitude-derived pressure. Require at least two shared one-minute legs from one aircraft, within 6 km and 30° of the cloud axis at each of the first two scans. Require 35% coverage in each. Score each footprint by the mean Gaussian proximity weight with 4 km scale, zero outside the gate. The geometric mean must reach 0.35 and the runner-up must be below 75% of the best. Keep the strongest passing link per aircraft per date.
5. For the screened subset, require a score of at least 0.70, at least 70% coverage at both scans, a runner-up at most half as strong, and at least 50% coverage at the third scan. Back-project the first cloud to a scan preceding the earliest nearby leg. Allow no more than 15% overlap within 4 km of an existing detection. Reject unavailable or out-of-frame prior views. Cloud presence outside the detector's sensitivity is still possible. Repeat the entire matching procedure with the footprint shifted ±35 km across its initial axis. These controls measure background matching, not a calibrated false discovery rate. The stricter thresholds were developed after seeing October 21.
6. Integrate the representative's observed footprint over elapsed hours by trapezoids, interpolating any single bridged scan. This measures apparent cloud area-hours. Mergers can add unrelated area and incomplete observations can truncate it. A reduction in warming or sunlight loss cannot be inferred from these measurements alone.

## Cadence check

For the same third-observation seeds with 60 minutes of remaining imagery and no left-edge flag, follow the highest-overlap successor at each step. Compare 5- and 20-minute sampling with the same 4 km tolerance and no bridging. Also test an 8 km tolerance at 20 minutes, a single missed frame at 5 minutes, and enforcing aspect ratio ≥3 throughout the bridged run. Each seed is followed separately, with five-minute wind steps in every variant. Hitting the domain boundary ends follow-up. The resulting counts describe successful tracking for at least 20, 40 or 60 additional minutes after qualification. They do not measure true physical survival or the accuracy of these links. Eligibility itself uses five-minute scans.

## Survival analysis

Follow the representative from first detection. Exclude chains already visible at the first scan, ones starting at the edge, and right-censored chains with no follow-up beyond qualification. Enter the risk set only at the third observation, 10–20 minutes after first detection. This conditions on qualifying, so the results do not estimate survival from aircraft passage. A missed scan followed by recovery is bridged. For loss with no recovery, the event interval is the last observed minute to five minutes later. Repeat with ten minutes as a sensitivity check. Right-censor at the last observation near a spatial edge or in either of the final two frames. Detector failure and physical dissipation remain confounded.

Use survival S(t) = exp(−(λt)ᵏ), in hours. Likelihood contributions are [S(last) − S(last + interval)] / S(entry) for observed losses and S(last) / S(entry) for censored cases. Compare a frozen literature curve, a refit, and log-rate regressions using initial shape, forecast weather or both. Shape inputs are log(1 + initial length) and log(1 + initial effective width). Weather uses humidity over ice, ambient temperature minus the Schmidt–Appleman threshold assuming efficiency 0.37, the magnitude of the 200–300 hPa wind difference, and pressure velocity. Standardization uses training days only. Models ending in _bounded constrain each test predictor to its training-fold minimum and maximum. This exploratory variant was added after extreme extrapolation in the four-date diagnostic run. The penalty is twice the sum of squared slopes. A held-out date is skipped when fewer than ten losses remain for training.

All model scores are conditional on reaching the landmark. Lower negative log likelihood and Brier scores are better. Durations below a horizon that were censored are omitted from its Brier score and raw retention fraction. This can introduce selection bias. Dates are held out one at a time. The fold range tests date influence and is not a confidence interval. No survival result here is a replacement score for the FL340 10%-of-flight-distance ranking.

## Script index

| Script | Purpose |
|---|---|
| window_config.py | Define grid, time range, cache and weather leads for each profile |
| frames.py | Check NOAA listings, fetch channels and project false-color scenes |
| score_frames.py | Run tiled CPU segmentation and resume at missing masks |
| flight_windows.py | Decode the preceding hour and the observation window into minute legs |
| winds.py | Validate GFS timestamps and interpolate the wind and weather fields |
| link_masks.py | Link footprints, resolve families and run detector and displacement checks |
| associate.py | Match to aircraft and repeat with two shifted controls |
| verify_links.py | Check third-scan agreement and pre-passage contamination |
| track_survival.py | Export track and observation tables, fit delayed-entry models and evaluate held-out days |
| holdout.py | Save the six-date model parameters and test those fixed coefficients on the three expansion dates |
| cadence.py | Repeat tracking from the same qualified seeds with alternative spacing and shape rules |
| calendar_plan.py | Rank expansion dates within months by replay score times traffic, reserving separate weeks |
| review.py | Plot an individual family's GOES sequence and matching geometry |
| scale.py | Resume date batches, verify uniqueness, run optional GPU tiles and record progress |
| audit_tracking.py | Reconcile observation IDs, timestamps, gaps, thresholds, counts and integrated areas in the exported files |
| test_tracking.py | Exercise linking, assignment, deduplication and censored survival recovery |

The earlier geometry and detector helpers now accept different grid dimensions while retaining the pilot defaults. Existing script descriptions and data sources are in [METHODS.md](METHODS.md).

## Reproduction and scale

Run from this directory with the packages in requirements.txt. The two detailed tables are excluded from version control. Extract the separate Clean_Skies_675_Scan_Tracking_Data.zip into this directory to supply results/tracking/tracks.csv and observations.csv for a refit without satellite downloads.

```bash
python -m unittest test_tracking
python audit_tracking.py
python track_survival.py
python holdout.py
```

The refit writes to cache/refit. The holdout command reproduces results/tracking/transfer.csv using the saved frozen.json. Rebuild parameters only with an explicit `python holdout.py --freeze results/tracking/tracks.csv`, which selects the six pilot dates. To regenerate the satellite measurements, follow the ContrAI clone, checkout and checkpoint download in [METHODS.md](METHODS.md). Use the commands below in the same directory. The expansion queue is already committed. Rebuilding it with calendar_plan.py requires the original scored_cells.parquet. The queue uses the earlier 2024 replay and realized traffic, so early expansion dates are deliberately enriched. Reserved weeks are separate for this tracking experiment only. Prior project work used 2024.

```bash
python scale.py --partition pilot
python scale.py 20240118 20240222 20240304
python scale.py --partition expand --limit 12 --target 100000
python cadence.py 20240118 20240121 20240222 20240301 20240304 20240521 20240821 20241011 20241021
python review.py 20241021 107 cache/example.png
```

Rerun the same command to resume. The limit counts new attempts. Progress and errors are in cache/tracking_report/progress.json for the selected list. Use separate output directories for different cohorts. Use --cached-only to avoid downloads, --relink to recompute from existing masks, or --compact to discard intermediate scene and position files after successful processing. Compact mode removes the imagery needed for visual review. Use a clean cache when changing geometry, detector weights or thresholds. If an existing channel has missing brightness temperatures, frames.py tries the exact same start time in NOAA’s multiband archive and requires good quality flags on all four bands. Unresolved gaps exclude the incomplete day, which is logged for retry. The program finishes at the end of the list even when the target has not been reached.

### Wide full-day profile

The separate profile uses a 4,096 × 2,048 km grid centered near 38° N, 93° W, 291 scans starting at 23:56 UTC on the preceding day and ending near 00:06 UTC on the following day. The clock runs from 00:07:36 UTC. Forecast fields refresh every six hours using six- and nine-hour forecasts. Exclude screened matches whose required earlier scan would fall before the day. Use one profile per process. Do not combine the wide counts with the regional counts for the same dates. The wide footprint is about 5.3 times the area and uses 32 tiles per scan. Process a single day first. The full 24-hour batch and CUDA inference still need end-to-end validation. Test CPU and GPU agreement on the same samples in separate caches before pooling results.

```powershell
$env:CLEAN_SKIES_PROFILE = "wide"
python scale.py --partition expand --device cuda --batch 2 --limit 1 --target 100000
Remove-Item Env:CLEAN_SKIES_PROFILE
```

On Linux, prefix the Python command with `CLEAN_SKIES_PROFILE=wide`. CPU is the default. CUDA requires a compatible installation of PyTorch and a GPU. The wide cache resides under cache/wide. Avoid launching multiple processes on the same date. Check storage and archive availability before extending a run. The target is a stopping condition, not an estimate of reachable sample size. Validate detection and attribution manually on a stratified sample before using any large-scale count as evidence of independent contrails.

## Literature

[Gierens and Vázquez-Navarro (2018)](https://doi.org/10.1127/metz/2018/0888) provide the frozen comparison k = 0.63, λ = 1.676 per hour. [Gryspeerdt et al. (2024)](https://doi.org/10.1088/1748-9326/ad5b78) motivate five-minute wind tracking, aircraft direction and proximity checks, and the temperature-margin analysis. Different detectors, eligibility filters, geography and tracking methods limit direct comparisons.

