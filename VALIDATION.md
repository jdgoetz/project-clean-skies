# Validation record — December 4, 2026

- Python: 21 unit tests passed. These exercise benchmark validation, spatial aggregation and missing evidence, ledger replay/conflict handling, and ML split/units checks.
- Executed the published-data benchmark report, synthetic spatial aggregation, synthetic credit simulation, and chronological ML experiment with separate calibration/test periods.
- HTML: JavaScript executed in jsdom. Checked published values, filters, exposure slider, no-point handling, tab switching, geographic coverage masking and threshold selection, ML result rows, and unavailable observation-source handling. No JavaScript errors were observed in those checks.
- HTML limitation: a browser executable was unavailable and its download was blocked. Actual rendered desktop/mobile layout and browser download behavior have not been verified. DOM checks are not a substitute for that review.
- Article: rendered the DOCX to a four-page PDF and visually inspected every page for clipping, readability, and pagination.
- Real data: the 132-row published ContrailBench v1 aggregate snapshot includes provenance and third-party license notices.
- Synthetic data: geographic observations, ML labels/features, and incentive assessments are generated examples. Their results are not scientific validation of a forecast or legal validation of a credit.
- Live data ingestion, airline deployment, government verification, richer ML architecture, and upstream integration remain designs or follow-up work. No pull request, publication, cloud deployment, or claim has been submitted.

Run `python -m unittest discover -s tests -v` from the installed project root to repeat the Python tests. See README.md for demo commands.
