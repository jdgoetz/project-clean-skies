# Tracking 593 cloud families across nine weather dates

**118 candidate contrails passed the aircraft and pre-passage checks.** Of those, 86 had no competing branch and 58 also had no missed scan. This experiment does not establish 118 independently verified contrails. The count is still far below the 100,000 goal. More flight segments alone would not fix the shortage of reliable outcomes.

The nine windows covered 675 five-minute GOES scenes, 45,817 aircraft-date pairs and 2,604,870 one-minute flight segments. We linked 14,066 cloud components into 593 qualifying families, represented by 4,550 sightings. Repeated sightings help measure duration and never count as additional examples. The six development dates came from the original pilot. Three additional dates were chosen by ranking replay risk times traffic within each month, without using satellite outcomes in that selection. All dates are in 2024. This is a deliberately selected sample.

| Sample | Cloud families | Distinct aircraft links | Screened | −35 km control | +35 km control |
|---|---:|---:|---:|---:|---:|
| Six pilot dates | 286 | 137 | 51 | 9 | 7 |
| Three expansion dates | 307 | 159 | 67 | 12 | 11 |
| Total | 593 | 296 | 118 | 21 | 18 |

The actual tracks passed screening 6.05 times as often as the mean displaced control. Before screening, that ratio was only 1.94. Controls measure accidental alignment in busy airspace and cannot tell us which links are wrong. January 18 and October 21 alone supplied 57 of 118. Weather diversity remains a limitation. An invalid March 4 channel was recovered using the exact same NOAA multiband scan. The other three channels matched pixel-for-pixel and all four quality flags were good across the grid.

[Aircraft controls](results/tracking/matches.csv) · [Linking checks](results/tracking/linkage.csv) · [Count audit](results/tracking/progress.json)

## Does a five-minute interval help?

From 419 common qualifying seeds with an hour left in the window, five-minute sampling alone followed 34 for another hour. Allowing a missed scan raised that to 44. Keeping the same bridge but requiring continued linearity reduced it to 26. Twenty-minute sampling followed 45 at the same 4 km tolerance and 53 at 8 km. Among 97 screened seeds the corresponding counts were 11, 11, 9, 14 and 18. These measurements describe tracking continuity. A longer apparent lifetime can also reflect a false link. The experiment supports relaxing the shape rule after detection. It gives little evidence that higher cadence alone recovers more long-lived trails.

[Matched cadence comparisons](results/tracking/cadence.csv)

![GOES sequence for a family that reached the regional boundary](results/tracking/example.png)

The October 21 example reached the edge at 180 minutes. It had competing branches and two missed scans. The line leaving the image is right-censored. It could have survived longer, and its apparent association with the flight remains uncertain.

## Can we predict an hour of visibility?

We froze the six-date fits before evaluating January 18, February 22 and March 4. Of 67 screened test cases, 62 were eligible for survival analysis. Six were censored before one hour, leaving 56 known outcomes. Just 6 of 56 (10.7%) lasted an hour from first detection. Every comparison is conditional on qualifying at the third scan.

| Model | Average predicted probability on 56 known cases | One-hour Brier score ↓ |
|---|---:|---:|
| Constant pilot frequency, 12 of 43 | 27.9% | **0.1252** |
| Refit Weibull | 33.4% | 0.1472 |
| Initial length and width | 34.2% | 0.1528 |
| Published Weibull curve | 40.2% | 0.1831 |
| Weather and geometry | 44.1% | 0.2078 |
| Weather with inputs limited to training ranges | 41.1% | 0.2343 |
| Weather alone | 42.1% | 0.2468 |

The constant pilot frequency is a post-run sanity check using only pilot outcomes. Its Brier score is the average squared error for 6 positives and 50 negatives. **Even the best Weibull model overpredicted persistence and lost to that simple baseline.** The published curve is a reference from a different observation process. This is not a comparison of detector accuracy. The four-date exploratory run also exposed unstable weather extrapolation. Bounding inputs reduced extreme errors without fixing generalization.

[Saved parameters](results/tracking/frozen.json) · [Three-date transfer](results/tracking/transfer.csv) · [Earlier four-date diagnostic](results/tracking/first_four.csv) · [All-date cross-validation](results/tracking/scores.csv)

## What the pooled sample tells us

The delayed-entry fit used 111 screened cases across nine dates, including 17 right-censored cases. Estimated shape was **1.23** and rate **1.37 per hour**. Omitting one date at a time gave shapes from 1.16 to 1.43. Across all 470 eligible cloud families, shape was 1.11. These estimates remain above the 0.63 reported by [Gierens and Vázquez-Navarro](https://doi.org/10.1127/metz/2018/0888). A ten-minute loss interval raised our screened shape to 1.39. Different eligibility rules, detection losses and attribution errors prevent interpreting these as physical lifetime estimates.

Of 99 screened cases with known one-hour outcomes, 18 reached an hour. Those 18 accounted for **48.2% of the observed area-hours** across the 111 eligible cases. That concentration makes area-hours worth studying even though the current duration model is poorly calibrated. Area-hours do not measure warming or the amount avoidable by rerouting.

The exploratory temperature relationship did not repeat the earlier cold-weather advantage. Below a formation margin of −4 K, 12 of 70 (17.1%) lasted an hour versus 6 of 29 (20.7%) elsewhere. Higher ice-relative humidity had 12 of 60 (20.0%) versus 6 of 39 (15.4%). At or above 35,000 ft the rate was 12 of 53 (22.6%) versus 6 of 46 (13.0%). These are unadjusted comparisons with few events and strongly clustered dates. They cannot confirm or disprove the findings of [Gryspeerdt et al.](https://doi.org/10.1088/1748-9326/ad5b78).

[Fit sensitivity](results/tracking/fits.csv) · [Retention and area shares](results/tracking/retention.csv) · [Held-out dates](results/tracking/by_date.csv)

## Scale decision

Keep the earlier annual humidity-adjusted forecast as the reference. The satellite study evaluates post-detection persistence and leaves the annual area-capture score unchanged. Review representative positives, shifted controls, mergers and early losses before scaling. At this selected sample's mean of 13.1 screened candidates per six-hour window, reaching 100,000 would require roughly 7,630 comparable windows. This arithmetic is illustrative and likely optimistic. A single regional year cannot supply that volume.

The [collection plan](results/tracking/calendar.csv) separates 6 pilot dates, 295 expansion dates including the three tested here, and 65 reserved dates. A wider 24-hour mode has passed scene navigation, midnight flight retrieval and weather interpolation checks. The full detector run and CUDA path remain untested. No unattended job is running. [Reproduction instructions and script index](TRACKING.md)

