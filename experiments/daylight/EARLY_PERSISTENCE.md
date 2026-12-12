# One-hour persistence from the first three satellite scans

**The broader training set helped more than the new features.** On 99 screened cases tested one date at a time, the new model reduced Brier error by 8.3% relative to the refitted Weibull curve. Its advantage over the broader training set's constant frequency was only 0.8%. The model beat that frequency on three of nine dates. Keep the frequency baseline in future tests.

## Data and prediction time

The six pilot dates supplied 2,240 sightings of 286 qualifying cloud families. Adding three dates brought this to 4,550 sightings of 593 families. Removing tracks already present at the start or entering at the edge, and those lost to follow-up before an hour, left 430 known outcomes (67 positives), up from 209 (39 positives). Of those 430, 99 met the aircraft screening rules and 18 reached an hour. These cases share nine weather dates. Some broader examples may be unrelated clouds.

At the third observation, 10–20 minutes after first detection, estimate the chance of tracking the family through minute 60 from first detection. This is a satellite nowcast. It does not predict a preflight rerouting benefit, true physical lifetime or the annual area-capture metric.

## Performance on screened cases

Brier score is mean squared probability error. Lower is better. Each row uses the same known outcomes within a column.

| Training method | Six dates to three, 56 cases | Leave one date out, 99 cases |
|---|---:|---:|
| Earlier refitted Weibull | 0.1472 | 0.1641 |
| Screened frequency | 0.1252 | 0.1559 |
| Screened logistic regression | 0.1304 | 0.1597 |
| Broad frequency | 0.1020 | 0.1516 |
| Broad logistic regression | **0.1018** | **0.1504** |

On the three expansion dates the broad model predicted 18.8% on average versus 10.7% observed (6/56). The AUROC was 0.60. Across nine held-out dates, average predicted risk was 17.1% versus 18.2% observed, with pooled AUROC 0.57 and average precision 0.224. Giving each date equal weight produced a Brier score of 0.1445 versus 0.1471 for broad frequency. Pooled ranks can be affected by changing training frequencies across folds. Prior experiments already inspected these dates, so this is a retrospective comparison. Use untouched weather weeks before adoption.

## Reproduction

Extract the separate Clean_Skies_675_Scan_Tracking_Data.zip into this directory. Run `python early_persistence.py` using the project dependencies. The script uses ridge-regularized logistic regression with C = 0.1 and training-fold standardization. It uses time to qualification, third-scan area, length and aspect ratio, average confidence, and changes in area, length and confidence. It checks that dropping every subsequent scan leaves features unchanged. Dates are disjoint across training and evaluation. Both models exclude uncertain labels, while the earlier Weibull training used censoring information.

[Training script](early_persistence.py) · [Scores](results/tracking/early_scores.csv) · [Per-date errors](results/tracking/early_days.csv) · [Full-data fits](results/tracking/early_models.json) · [Previous transfer](results/tracking/transfer.csv) · [Previous cross-validation](results/tracking/scores.csv)

For inference, pass the saved broad model and the output of `features(observations)` to `predict`. These final coefficients use all nine dates and are separate from the evaluation fits. The source tables stay outside version control.
