# Project Clean Skies

Joshua Goetz's research workspace for **machine learning that improves contrail avoidance**, supporting data analysis, and public communication about aviation's climate impact.

This repository brings together the existing **Contrail Action Lab** code, reference benchmark snapshot, synthetic demonstrations, interactive explorer, research and architecture plans, and the latest editable Substack article. The Python package remains `contrail-action-lab`, with imports under `contrail_lab`, to preserve existing commands.

## Start here

- [Historical forecast experiments and script index](experiments/historical_replay/README.md) covers the observed 2024 benchmark, the humidity models, the ten-minute replay and the [seven-feature comparison](experiments/historical_replay/feature_tests/RESULTS.md).

- [ML research plan](docs/ML_RESEARCH_PLAN.md): methods, evaluation strategy, data requirements, and limitations.
- [Project handoff](PROJECT_HANDOFF.md): current state and next steps.
- [Interactive explorer](explorer/Contrail_Explorer.html): download and open in a browser; no server required.
- [Latest Substack preview](publications/substack/Contrails_Substack_Preview.html): download and open for the article, visuals, and built-in text editor.
- [Editable article text](publications/substack/Contrails_Article.md) and [editing instructions](publications/substack/README.md).
- [Benchmark report](reports/benchmark/Benchmark_Trends_Report.md) and [system architecture](docs/ARCHITECTURE.md).

GitHub's file view shows HTML source. Download the HTML or clone the repository to use the interactive pages. No public site or cloud service is deployed by this import.

## What exists today

| Area | Implemented | Still needed |
| --- | --- | --- |
| Reference benchmark | Ingestion, validation, trend analysis, figure, offline explorer; bundled 132-row aggregate snapshot | Refresh and verify upstream source before new scientific claims |
| Geographic analysis | Aggregation, coverage masking, normalized input contract | Real spatial observations and upstream integration |
| Machine learning | Historical weather and satellite-matched experiments, grouped calibration, and the original synthetic demo | Evaluate the selected model on fresh dates and measure operational effectiveness |
| Incentive accounting | Evidence screening, simulated amounts, replay protection in a local ledger | Approved methodology, authenticated evidence, legal authority, independent verification |
| Airline and government applications | Architecture and data contracts | Live ingestion, operator integration, deployment and validation |
| Publication | Editable HTML article, image assets, Markdown, earlier Word/PDF drafts | Editorial review and publication |

Geographic, ML, and incentive demonstrations use **synthetic data**. They establish that the software runs, not that a model reduces warming or that a flight qualifies for an incentive. The reference benchmark contains real aggregate values, but its hit rates and `penalty` field are not direct measures of avoided warming, fuel, or dollars.

## Run locally

Use Python 3.11 or newer, from the repository root:

```bash
python -m venv .venv
```

Activate `.venv` with `.venv/Scripts/Activate.ps1` in Windows PowerShell, or `source .venv/bin/activate` on macOS/Linux. Then:

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
python -m contrail_lab.cli benchmark
python -m contrail_lab.cli spatial-demo
python -m contrail_lab.cli credit-demo
python -m contrail_lab.ml --input data/synthetic/ml_segments.csv --output reports/ml_demo
python scripts/build_explorer.py
```

The original observed dependency versions are in `requirements-tested.txt`. For the article alone, Python's standard library is sufficient:

```bash
python publications/substack/build.py
```

Edit `publications/substack/Contrails_Article.md`, retain its 76 text markers, and rebuild. Alternatively, use the HTML's built-in editor and download the revised HTML/text. Browser-only changes do not automatically commit back to GitHub.

## Repository layout

| Path | Contents |
| --- | --- |
| `src/contrail_lab/` | Benchmark, ML, spatial aggregation, incentive ledger, CLI |
| `tests/` | Existing 21 Python unit tests |
| `scripts/` | Fixture, explorer, and original article builders |
| `data/reference/` | Published aggregate snapshot and provenance |
| `data/synthetic/` | Explicitly synthetic fixtures |
| `reports/` | Original benchmark and demo outputs |
| `explorer/` | Standalone interactive HTML explorer |
| `docs/` | Research plans, architecture, contracts, fact-check notes and import validation |
| `publications/substack/` | Current article source, editor, build script, images and standalone preview |
| `publications/archive/` | Earlier drafts, publication kit, original essays and visual edition |
| `article/` | Original Action Lab companion article |
| `third_party/` | Existing reference-data license and notices |

## Research priorities

Effectiveness is the primary objective: evaluate net climate benefit and uncertainty, with operational and fuel constraints. Begin with a data-access and label-quality assessment, reproduce reference baselines, and compare models on held-out times, flights, and regions before proposing operational use. Cost is a secondary practical constraint, not the sole optimization target.

The existing [contribution plan](docs/CONTRIBUTION_PLAN.md) distinguishes a historical upstream geographic request from our proposed ML work. Confirm current issue status and maintainer expectations before submitting a contribution. The project is independent of Google Research, Contrails.org/ContrailBench, and Operation Blue Skies.

## Data, rights and credentials

Raw weather archives, licensed flight tracks, satellite archives, trained model artifacts, and production credentials are not bundled. Keep large acquired data outside Git; retain acquisition manifests and permission records. `.gitignore` excludes common credentials, generated databases, environments and bulk-data directories.

Existing third-party notices are preserved in [third_party/README.md](third_party/README.md), and article image credits in [assets/ATTRIBUTION.md](publications/substack/assets/ATTRIBUTION.md). No blanket open-source license has been added to this mixed collection of original work, supplied photographs, and third-party material. Review rights before making the repository public or redistributing assets.
