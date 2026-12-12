# Updating the one-hour forecast as a contrail develops

The largest change came from updating the forecast after 30 minutes. On the same 58 screened tracks, updating the survival model cut mean squared probability error by 14.6%. A simpler logistic update came close. Both improvements varied by date. With nine weather dates, all four paired bootstrap intervals include zero.

[Aggregate scores](results/tracking/new_scores.csv) · [Per-date scores](results/tracking/new_daily.csv) · [Paired differences](results/tracking/new_intervals.csv) · [Script](persistence_experiments.py)

## One hour from first detection

The first forecast uses the third observation, 10–20 minutes after the first. Lower Brier scores indicate more accurate probabilities. Higher ROC-AUC indicates better ranking. The 99 screened cases with known outcomes included 18 positives. We trained on the broader population of cloud families and held out one whole date at a time.

| Third-scan model | Brier | ROC-AUC |
|---|---:|---:|
| Training frequency | 0.1516 | — |
| Earlier logistic regression | 0.1504 | 0.571 |
| Logistic regression with weather | 0.1488 | 0.582 |
| Boosted trees | 0.1710 | 0.434 |
| Boosted trees with weather | 0.1592 | 0.503 |
| Discrete survival | 0.1560 | 0.555 |
| Discrete survival with weather | 0.1560 | 0.533 |

At minute 30 we require a real observation at that age. The comparison below restricts both predictions to those same 58 cases, including 17 positives. This gives the later forecast less time to predict. It cannot be used for earlier decisions.

| Model | Early Brier | Updated Brier | Early ROC-AUC | Updated ROC-AUC |
|---|---:|---:|---:|---:|
| Logistic | 0.2236 | 0.1974 | 0.541 | 0.656 |
| Logistic with weather | 0.2216 | 0.1975 | 0.565 | 0.639 |
| Discrete survival | 0.2276 | 0.1944 | 0.494 | 0.663 |

Updating survival helped on five dates. The paired change in Brier was −0.0332 with a 95% date-bootstrap interval of −0.0728 to +0.0086. On the earlier six-date to three-date split, the same survival update moved Brier from 0.1623 to 0.1579 and ROC-AUC from 0.574 to 0.796. That split contained just six positives in 33 cases. The expansion dates have already informed previous experiments.

## Ranking total area-hours

Among 94 screened tracks with observed ends, ranking by the ridge model with weather captured 20.61% of measured area-hours in the top 10% of tracks. Scaling current footprint area alone captured 19.60% and had slightly lower absolute error (149.9 versus 151.0 km²·h). Counting only area-hours remaining after the third scan produced 20.37% versus 19.09%. On the three expansion dates, ridge without weather captured 20.62%, ridge with weather 17.03%, and scaled footprint 16.74%. The weather gain is inconsistent.

The budget counts tracked clouds with a fractional cutoff and equal shares for ties. The annual benchmark budgets flight kilometers and measures attributed grid area. Those scores cannot be compared. Discarding censored tracks can omit long-lived clouds. The footprint is an observed cloud proxy and does not establish climate impact.

## Reproduce

Extract Clean_Skies_675_Scan_Tracking_Data.zip in this directory, including cache weather fields. Run `python persistence_experiments.py` with the project dependencies. It uses the existing early_persistence.py features and checks that the original third-scan inputs and logistic Brier scores reproduce. It writes only aggregate tables.

- Satellite features use elapsed time, current area, length and aspect, mean confidence and changes since first detection. GFS variables are interpolated to each observed cloud center at 250 hPa. They include temperature, ice-relative humidity, vertical velocity, cloud ice and the 200–300 hPa wind difference. These are forecast fields with a fixed pressure assumption.
- The discrete-time model uses a separate forecast origin at each observed state from the third sighting to age 55 minutes. Each origin contributes five-minute risk intervals until disappearance, censoring or age 60. Predictors use the origin's information plus interval age and lead time. Multiplying survival probabilities gives the forecast. Longer tracks supply more origins. A bridged gap counts as continued tracking. All snapshots of a family stay in one fold.
- The fixed-horizon classifiers exclude unknown outcomes. Area regressions fit log-transformed totals, correct retransformation using mean exponentiated training residuals and floor predictions at already observed area-hours. The models use fixed settings without hyperparameter searches.
- The intervals resample paired held-out dates 10,000 times without retraining. They are exploratory. Selection, retrospective tracking and shared weather limit generalization. Repeat on unused dates before changing the reference forecast.
