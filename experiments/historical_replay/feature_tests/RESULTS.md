# Forecast feature comparison

On the 363 benchmark dates in 2024, **cloud ice** had the highest observed area capture, **60.17%**. The unchanged baseline captured 58.52%. Every variant flagged 10% of total flight distance.

The historical cross-validation choice was **all seven groups**, with 59.71% area capture in 2024. Its added inputs were downwind humidity, vertical air motion, cloud ice, snow, cloud cover, wind rotation, wind divergence.

| Added features | Historical fold segment capture | 2024 area capture | Change from baseline, points | 2024 matched km capture |
| --- | ---: | ---: | ---: | ---: |
| Three-altitude baseline | 50.84% | 58.52% | +0.00 | 61.13% |
| Downwind humidity | 51.91% | 59.19% | +0.67 | 61.92% |
| Vertical air motion | 52.55% | 59.55% | +1.03 | 62.21% |
| Cloud ice | 51.64% | 60.17% | +1.65 | 62.95% |
| Snow | 51.74% | 54.51% | -4.01 | 57.20% |
| Cloud cover | 50.72% | 58.48% | -0.04 | 61.17% |
| Wind rotation | 51.57% | 58.31% | -0.21 | 60.93% |
| Wind divergence | 51.40% | 58.32% | -0.19 | 61.02% |
| All seven groups | 53.35% | 59.71% | +1.19 | 62.51% |
| Selected subset | 53.02% | 56.81% | -1.71 | 59.65% |

The selected subset combined vertical air motion, downwind humidity, snow.

## What went into each test

The baseline uses temperature, horizontal wind, latitude, longitude, altitude, local time, time of year and humidity at three pressure levels. The feature table below gives the count of training windows and rows where each added group was usable. Each fit retained all labeled rows. The histogram-based tree accepts missing values for fields absent from an older weather archive. All seven groups are available on all 363 evaluation dates.

| Group | New model inputs | Training windows with data | Training rows with data |
| --- | --- | ---: | ---: |
| Downwind humidity | Mean and final relative humidity along a two-hour horizontal plume path, sampled every ten minutes at release pressure. | 28 | 1,738,307 |
| Vertical air motion | Local pressure velocity in Pa/s. Negative values indicate rising air. | 28 | 1,738,307 |
| Cloud ice | Cloud ice mixing ratio at the release pressure, in kg/kg. | 22 | 1,314,233 |
| Snow | Snow mixing ratio at the release pressure, in kg/kg. | 22 | 1,314,233 |
| Cloud cover | Cloud fraction at the release pressure, expressed as a percentage. | 22 | 1,314,233 |
| Wind rotation | Relative vertical vorticity calculated from horizontal winds, in inverse seconds. | 28 | 1,738,307 |
| Wind divergence | Horizontal divergence calculated from the same winds, in inverse seconds. | 28 | 1,738,307 |

## Validation and interpretation

The tree settings, folds, baseline humidity features, target cells and traffic budget are fixed. Single additions each use the complete baseline. The all-features model uses all seven groups. A sparse combination takes up to three groups with positive single-group gains on the historical folds. Each group is ranked by segment capture at a 10% segment budget within each held-out fold, weighted by its positive segment count. The highest historical score selects the model before the 2024 scores are opened. Each final tree fits all 28 training windows, with calibration based on predictions for held-out whole windows.

For 2024, the decision cutoff is 17:50 UTC for the 18 UTC regional hour at FL340. Both the 18 UTC and the 21 UTC weather grids came from the same archived forecast cycle and were available by the cutoff on every test date. Downwind sampling interpolates those forecast fields over time. Training uses the same cycles and nearest three-hour valid-time alignment as the baseline. The two-hour path stays at its release pressure. Real minute-by-minute aircraft passage times are unavailable in this hourly benchmark.

The score is the share of area-weighted satellite-positive grid cells captured at a fixed share of total flown distance. Matched-kilometer capture is reported separately. Historical fold scores use segment labels and segment counts, so their percentages have a different denominator. The 2024 benchmark was used to compare earlier features. Its maximum is an exploratory result pending evaluation on fresh dates.

[Full-precision scores](scores.csv) · [Window and feature coverage](train_coverage.csv) · [Forecast availability](test_availability.csv) · [Historical selection](selection.json)

[Google comparison at matched seasonal flight-distance budgets](../diagnostics/google_seasons.md)
