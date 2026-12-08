# Contrail Action Lab

Companion project to the Substack draft in `article/Substack_Contrails.md`. Prepared December 4, 2026.

The primary research interest is **machine learning that improves contrail mitigation effectiveness**. A posted geographic-analysis request and an interactive HTML explorer support that research. Airline operations and government incentive verification are separate proposed applications.

## Start here

1. Read the article.
2. Open `explorer/Contrail_Explorer.html` in a browser. It works offline.
3. Read `docs/ML_RESEARCH_PLAN.md` for the main modeling direction, evidence, and limitations.
4. Read `docs/ARCHITECTURE.md` for the airline and government designs.
5. Read `reports/benchmark/Benchmark_Trends_Report.md` for the reproduced aggregate analysis.

## What is implemented

| Component | Status |
|---|---|
| Published benchmark ingestion, validation, trend report and figure | Runnable; real 2024 aggregate data bundled with provenance |
| Offline HTML exploration of forecast tradeoffs | Runnable; same real aggregate snapshot |
| Geographic contribution aggregator | Runnable prototype; normalized input contract and synthetic fixture only |
| ML baseline experiment harness | Runnable scaffold; synthetic smoke test, no demonstrated scientific improvement |
| Incentive screening and local deduplication ledger | Runnable simulation using synthetic assessments, not tax eligibility determination |
| Live airline integration and government platform | Architecture and proposed contracts only |

## Reproduce locally

From this folder, create a Python 3.11+ virtual environment and install the project:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .
python -m contrail_lab.cli benchmark
python -m contrail_lab.cli spatial-demo
python -m contrail_lab.cli credit-demo
python -m contrail_lab.ml --input data/synthetic/ml_segments.csv --output reports/ml_demo
python -m unittest discover -s tests -v
```

The HTML is already built. Regenerate it with `python scripts/build_explorer.py` after updating the validated snapshot. Run the commands from the repository root. The data/model scripts are local; they do not create cloud resources, publish a site, send messages, or claim credits.

## Research boundaries

The map is requested in [ContrailBench issue 7](https://github.com/contrailcirrus/contrail-bench/issues/7). Our ML experiment is a research proposal, not a maintainer-approved task. Google's published contrails folder is [here](https://github.com/google-research/google-research/tree/master/contrails); it does not establish that its full deployed forecasting system is open source. PyContrails and ContrailBench are maintained by Contrails.org.

The aggregate data cannot reconstruct a geographical map because coordinates have already been summed away. Positive satellite detections do not provide a complete negative class. Neither a forecast hit rate nor the benchmark `penalty` column measures warming avoided, fuel spent, or dollars.

## Next contribution

Reproduce the real-data benchmark, obtain agreement on a small upstream interface, and preserve geographic sufficient statistics in the existing calculation. For ML, first complete the label and data-access assessment described in the research plan. No scientific improvement is claimed from the synthetic smoke test.

See `docs/CONTRIBUTION_PLAN.md`, `docs/DATA_CONTRACTS.md`, and `docs/FACT_CHECK.md` for the precise next work and publication corrections. Source permissions and third-party notices are in `third_party/README.md`.
