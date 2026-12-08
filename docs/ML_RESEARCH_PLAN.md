# ML research plan: improve effectiveness

## Objective and evidence status

Primary objective: improve realized net contrail-warming reduction on feasible flights. Forecast discrimination, calibration, persistence, and coverage are intermediate outcomes. Extra fuel is a climate adjustment and operational constraint; minimizing dollar cost is not the project's primary objective.

| Direction | Evidence status | Proposed experiment |
|---|---|---|
| Geographic performance | Explicit request: ContrailBench issue 7 | Preserve geographic numerator/denominator contributions; display coverage and uncertainty |
| Performance under existing cirrus | Explicit question: ContrailBench issue 6 | Stratify comparable observations by independently defined cloud conditions |
| ML probability correction under weather/observation shifts | Our research hypothesis; no maintainer request or novelty established | Compare raw baseline, simple recalibration, boosted residual model, then richer weather-context model |
| Improved ground-camera cloud classification | Existing Google-published ResNet18 implementation, not an identified unfilled task | Reproduce its station-held-out results; investigate failure cases before proposing a change |
| Route ranking by net climate effect | Existing research/industry objective; our integration proposal | Compare feasible profiles using validated forecasts and paired physical scenarios; not a novel contribution merely because we implement it |

Google already combines a neural forecast with CoCiP. A generic new neural network is not, by itself, a contribution. Read its [forecast description](https://developers.google.com/contrails/v1/forecast-description), the [flight trial](https://jecats.copernicus.org/articles/1/6/2026/), and [published camera classifier](https://github.com/google-research/google-research/tree/master/contrails/gmn_clear_cloudy_classifier). The last uses ResNet18 trained with night-to-day style-transferred imagery; its observable output concerns cloud cover, not avoided warming.

## Recommended experimental sequence

First reproduce one existing forecast's performance on a properly labeled cohort. Determine whether its probability errors vary materially with forecast lead time, region, season, cloud cover, or humidity uncertainty. Only if a consistent failure survives data-quality checks should we propose a model improvement to maintainers.

The initial executable baseline uses forecast probability plus forecast-time weather features in histogram gradient boosting, followed by sigmoid calibration on a later, separate period. Compare with the raw forecast and a simple logistic recalibration of it. This is an experimental control and data-contract scaffold, not the final ambitious model or a proven improvement.

The more ambitious architecture is a physics-informed spatiotemporal residual model: a weather-patch encoder (3-D convolution or axial attention across horizontal position and altitude), a temporal encoder for forecast evolution, and heads for formation probability and persistence. Feed a baseline logit and aircraft context into the fusion layer. Train with observed outcomes and observation-quality masks. Apply consistency checks against known thermodynamic regimes as soft constraints; learn correction terms rather than silently replacing validated physics. Test all added components by ablation.

CoCiP supplies a separate conditional-impact distribution. Do not multiply an already probability-weighted energy-forcing field by formation probability again. Additional persistence labels and optical-depth/forcing observations would be needed to train those heads; they are not supplied here. Missing observations are unknown, not negative labels.

## Data and labels

Training grain: flight segment at a decision/forecast issue time, with valid time, coordinates, aircraft/engine context, archived forecast fields, label source, observation quality, and label-availability timestamp. Define the target explicitly as satellite-observable persistent formation, ground-observed formation, or sensor-defined persistent region; do not silently mix them. A classifier trained on visible detections cannot be described as a model of all true contrails without a missing-observation model and independent validation.

Use forecast fields that were available at dispatch time. Reanalysis and later satellite detections can help assess outcomes but must not leak into decision features. Separate event time, forecast issue time, forecast receipt time, decision time, and label availability. Match controls by observation coverage; audit training/benchmark overlap with baseline developers where possible.

The initial CSV contract requires explicit probabilities in [0,1]. Google's API probability product is documented as [0,100]; divide by 100 exactly once in an adapter and retain original units. The supplied synthetic rows are software fixtures, never evidence of forecast skill.

## Evaluation gates

1. Split by time with an embargo and hold out entire flights. Add region-held-out, season-held-out, and camera/station-held-out tests as appropriate. Account for common weather systems; adjacent pixels are not independent.
2. Report Brier score, log loss, precision-recall curves, recall at fixed exposure, missed high-impact cases, and calibration by condition. Compare raw forecast, logistic recalibration, boosted correction, and the richer model using the same data.
3. Use blocked resampling and report uncertainty. Choose thresholds and model variants on validation data only. Report abstention/coverage alongside performance; a model cannot win by hiding difficult cases.
4. Evaluate climate impact separately with physical scenarios, same aircraft/meteorology assumptions, and a declared time horizon. Favor higher net warming reduction under feasible operations. Report sensitivity across time horizons and weather ensembles.
5. Run a prospective shadow trial, then an authorized operational trial, ideally randomized. An unflown alternative route has no observed outcome; retrospective simulation cannot establish realized causal benefit.

## Success and stop criteria

Before real-data training, agree on the label, baseline version, data rights, uncertainty method, and a practically meaningful minimum improvement with collaborators. Do not invent a universal target such as '10% better' without power and operational analysis. Continue only if gains survive temporal and geographic holdouts, calibration checks, and net-climate evaluation. Stop or narrow scope if the apparent improvement comes from observation bias, post-event information, baseline training overlap, or selecting easier cases.

No claim is made that this proposal is novel, accepted upstream, airline-ready, or scientifically validated. The concrete progress is a reproducible baseline scaffold and an evidence-led path to finding a useful ML contribution.
