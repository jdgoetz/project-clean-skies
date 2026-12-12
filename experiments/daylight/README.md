# Clean Skies | Daylight persistence and forecast ranking

[Updated satellite models and area-hour results](PERSISTENCE_EXPERIMENTS.md)

[New one-hour persistence model and evaluation](EARLY_PERSISTENCE.md)

[Five-minute satellite follow-up and survival results](TRACKING_RESULTS.md) · [Methods and batch runner](TRACKING.md)

**The most reliable gain came from relative humidity over ice.** Adding this forecast value to the existing upwind score improved the annual benchmark by 1.03 percentage points and improved the chronological July–December check by 1.18 points. Keep that adjustment as a candidate for a fresh-year replay.

![Annual changes and satellite match retention](results/comparison.png)

## Annual comparison at 10% of flown distance

The 363-date replay covers 2,947,246 scored cells at FL340, 18 UTC in 2024. Each new adjustment was fitted while holding out two months at a time. Positive area is the area of grid cells with an attributed trail. Matched distance sums the kilometers associated with trails.

| Ranking | Positive area captured | Matched distance captured |
|---|---:|---:|
| Existing upwind model | 62.18% | 65.04% |
| Refit with the earlier score alone | 61.71% | 64.58% |
| Earlier score plus temperature margin | 61.49% | 64.35% |
| Earlier score plus relative humidity over ice | **63.21%** | **66.13%** |
| Earlier score plus both additions | 63.19% | 66.01% |
| Google, existing interpolated benchmark | 65.73% | Unavailable |

For humidity versus the original upwind score, the 95% paired week-bootstrap interval was +0.33 to +1.70 percentage points for area and +0.30 to +1.79 for matched distance. The area gap to Google's published curve is now 2.52 points. The Google row carries forward the archived comparison with its original timing limitations.

A second test fitted the additional humidity weight only on 179 January–June dates and froze it for 184 July–December dates. Area capture went from 64.33% to 65.51% (+1.18 points, 95% interval +0.14 to +2.24). Matched distance went from 67.17% to 68.50% (+1.32 points, +0.09 to +2.41). The underlying forecast had already been developed using 2024. The [two weights](results/humidity_coefficients.csv) distinguish the first-half fit from the full-year candidate for future testing.

The formation margin is air temperature minus the Schmidt–Appleman critical temperature. Cells at least 8 K colder than the threshold yielded 4.32 times the average satellite-positive area per flown kilometer. Cells 4 K or more above it yielded 0.35 times average. This large raw association gave little additional ranking information once the earlier score and humidity were available. [Annual detail](results/formation_groups.csv) · [Uncertainty](results/formation_intervals.csv) · [Chronological test](results/forward.csv)


## Daylight area-hours

The regional pilot used 210 GOES-16 scenes on 35 days, 12,860 aircraft tracks and 124,716 one-minute segments spanning 1.73 million km. A pre-passage scan filtered existing cloud features. Five later scans measured track-aligned coverage over a 100-minute window. The satellite label represents nearby linear cloud detections with uncertain attribution. It cannot establish how much coverage a particular reroute would prevent.

| Training target, all sampled altitudes | All area-hours captured | Area-hours on segments matched at least twice |
|---|---:|---:|
| Any detection | 35.07% | 38.09% |
| Area-hours | 37.24% | 40.19% |
| Area-hours with repeated matches | 37.36% | 39.07% |
| First-scan area weighted by predicted Weibull duration | 26.70% | 24.24% |

Each row flags 10% of total distance using held-out predictions. Switching from any detection to area-hours gained 2.17 points with a 95% paired interval from −6.36 to +6.38. Repeat training gained 2.30 points with an interval from −7.39 to +7.42. Either gain could reverse on another sample. Using a fixed 10% on each day, direct area training captured 35.63% versus 34.51% for detection training. The corresponding pooled values at the stricter detector threshold were 35.50% and 31.15%.

**Comparison with the current forecast.** Only 34 pilot dates overlapped the annual reference after April 11 dropped out. On 19,871 segments within 500 feet of FL340 and 18 km of a scored cell, the original upwind ranking captured 47.66% of area-hours, the humidity adjustment 48.35%, and the direct area model 43.19%. The humidity change of +0.69 points had a 95% interval from −13.86 to +8.00. The broader altitude sample gave the same direction (+0.43 points). Current evidence favors retaining the existing forecast as the reference for persistence work. [Model scores](results/scores.csv) · [Paired intervals](results/pooled_intervals.csv) · [Humidity transfer](results/transfer.csv)

**Attribution check.** Real trajectories accumulated 28,395 km²·h against 21,020 for the mean of two controls shifted 35 km to either side. That ratio of 1.35 rose to 1.52 for repeated matches, and to 2.73 for the first scan plus a later match (7,122 versus 2,609 km²·h). The last rule yielded only 186 segments and the model trained on them captured 28.34% of the broader target. Use it as a check on label quality while collecting more examples. [Controls](results/controls.csv)

## Comparisons with published work

**Gierens and Vázquez-Navarro.** Among 359 initially matched segments from 134 tracks on 20 days, 48.2% remained continuously matched at the next scan, 20 minutes later. The published Weibull fit implies 50.0%. At 70 minutes, the figures diverged to 8.1% and 21.7%. Our fitted shape was 1.09 (95% interval 0.93–1.35) versus their 0.63. Our rate was 2.24 per hour versus 1.676. We could not reproduce their increasing chance of survival with age. Only two segments survived all five scans and 18 reappeared after a gap. The sparse cadence, linearity filter and wind errors can cause premature loss of a match. [Survival curve](results/survival.csv) · [Estimated relationships](results/relations.csv)

**Gryspeerdt et al.** Their colder formation conditions were associated with longer satellite visibility. We observed the same overall direction. Among segments detected at the first scan, 26 of 151 (17.2%) more than 4 K below the formation threshold stayed matched through another 70 minutes, versus 3 of 208 (1.4%) for the rest. The difference was +15.8 points with a date-bootstrap interval from −0.5 to +43.0. The choice of 4 K was exploratory. The association persisted across assumed efficiencies of 0.34–0.40, but the coldest bin did not have the highest retention.

October 21 alone contributed 18 of 29 sustained matches from two aircraft tracks. Removing that date reduced the contrast to 8/124 (6.5%) versus 3/195 (1.5%). Only ten dates had early matches on both sides of the temperature split. At 36,000 feet and above the raw retention rate was 14.1% versus 3.8% at 33,000–35,999 feet. Comparing below and above 35,000 feet within dates gave an uncertain advantage of 2.6 points for higher flights. Engine and soot relationships remain untested. [Group counts](results/groups.csv) · [Date sensitivity](results/temperature_by_date.csv) · [Within-day estimates](results/within_day.csv)

## Decision

Carry the frozen full-year humidity weight into a new-year test. For persistence, prioritize five-minute tracking with overlap between successive masks and review a sample of aircraft matches against shifted controls. The current labels lose too many tracks to support extrapolation to full lifetimes. Keep the earlier model as the comparator and repeat both rankings on independent days.

[Methods, sources and reproduction commands](METHODS.md) · [Per-date results](results/days.csv)

