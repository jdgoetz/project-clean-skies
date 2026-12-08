# Contribution plan and ownership

| Project | Maintainer | Concrete opening | Proposed scope |
|---|---|---|---|
| google-research/google-research, contrails | Google Research | General CONTRIBUTING.md welcomes fixes and features; no contrails-specific open issue found in the scoped search | Reproduce one demo or camera model; identify a measured failure and discuss a focused improvement |
| contrailcirrus/pycontrails | Contrails.org | Modeling library, public issues and contribution guidance | Scientific/data-interface improvements after reproducing a specific problem |
| contrailcirrus/contrail-bench | Contrails.org | Issue 7 geographic results; issue 6 cloud-condition dependence | Geographic sufficient-statistics export, coverage-aware display, documented interpretation |

Verified during December 4, 2026 research. Issue status can change. No issue, comment, pull request, or external message has been submitted by this project.

## Geographic PR proposal

Use upstream commit `8d66e0b5ba9a95a672e9bb75af0173daac79ad57` as the inspected reference, not a permanently fixed contribution target. Current upstream pipelines sum observation areas and traffic distance across geography before writing their metrics. To make a real map, retain geographic bins alongside time, flight level, forecast, threshold, and observation source.

Change the Google and Contrails.org observation and ADS-B metric producers to emit additive per-bin numerators and denominators. Preserve all existing totals. Aggregate by summing those quantities, never by averaging hit rates. Bootstrap over days or suitable weather blocks. Mask cells with insufficient observation/traffic coverage and report how much data remains masked. Keep cost/exposure and hit-rate layers distinct.

The included `spatial.py` exercises this contract using synthetic additive contributions. It is not a drop-in patch to upstream: forecast/observation joins and geographic preservation still need to be implemented at the producers. Its minimum-day filter is only an initial coverage rule, not a confidence interval or proof that ten days is sufficient.

Acceptance: unbinned totals equal published totals within numeric tolerance; stable UTC alignment; identical behavior at dateline and polar bins; missing coverage never becomes a negative observation; observation-source separation; reproducible blocked uncertainty; documentation of spatial selection and threshold behavior.

## HTML companion

The bundled HTML uses the real aggregate CSV for tradeoff and seasonal views. The geographic grid is a synthetic demonstration, labeled persistently, and is not overlaid on a purported real-world performance map. It exists to explain the needed input contract and mask behavior. A production geographic view would add real regional data, geographic boundaries, source selection, and block-bootstrap intervals.

## ML contribution

ML is the primary research focus. The proposed probability-correction model and richer architecture are exploratory ideas, not posted requests. First reproduce and diagnose the baseline; then agree on a focused model change with the appropriate maintainer. Keep the model experiment separate from a geographic-reporting PR so each can be reviewed on its own scientific and software merits.

## Clarification of the posted hurdle

Issue 7 requests a spatial display, provided observation density is sufficient to justify it. It does not say ContrailBench lacks observation data altogether. The bundled prototype has a different limitation: its public aggregate input has already collapsed geography. Producing the requested view needs spatial results retained from the underlying evaluation, followed by a check that regional evidence is adequate. Rechecked the open issue on December 4, 2026.
