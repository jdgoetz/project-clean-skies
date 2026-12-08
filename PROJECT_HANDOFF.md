# Project Clean Skies handoff

## Goal

Develop useful contrail-avoidance research with a strong machine-learning focus. Prioritize real mitigation effectiveness over a narrow cost-minimization objective. Supporting work includes geographic validation, an analytical HTML explorer, and proposed airline decision-support and incentive-verification systems.

## Existing work

This repository imports the supplied Contrail Action Lab package and current publication materials. Read `README.md`, `docs/ML_RESEARCH_PLAN.md`, `docs/DATA_CONTRACTS.md`, `docs/CONTRIBUTION_PLAN.md`, and `docs/ARCHITECTURE.md` before implementation. `docs/ORIGINAL_ACTION_LAB_README.md` and `VALIDATION.md` preserve the original package's status. `docs/IMPORTED_FILES.json` records input hashes; `docs/IMPORT_VALIDATION.md` records checks performed for this repository import.

The implemented ML harness runs on synthetic fixtures. It is not a trained operational forecasting system. Spatial fixtures and incentive assessments are also synthetic. Real data bundled here is an aggregate ContrailBench snapshot; coordinates cannot be recovered from those aggregates. Do not treat satellite nondetection as a reliable negative contrail label or forecast accuracy as measured avoided warming.

## Next research steps

1. Audit actual accessible datasets, schemas, licensing and coverage. Establish which satellite detections, flight-attribution products, weather archives and flight tracks can be joined and used for the intended purpose.
2. Define a defensible label, missing-observation treatment, units, forecast issue-time rules, and outcome metric. Create a small reproducible real-data evaluation sample before scaling ingestion.
3. Reproduce a relevant baseline. Prevent temporal, flight and regional leakage; keep calibration separate from final testing.
4. Implement richer candidate models only after data feasibility is demonstrated. Evaluate calibration, missed high-impact events, uncertainty, and ultimately net climate effectiveness through an appropriate validation design.
5. Continue the geographic contribution separately where useful. Check the current upstream issue and seek interface agreement before promising an accepted contribution.
6. Use `docs/ARCHITECTURE.md` as a proposal for cloud/airline/verifier systems. No live integrations, credit approvals, or deployment exist yet.

## Publication workflow

The current article is under `publications/substack/`. Edit `Contrails_Article.md` without removing its 76 text markers, then run `python publications/substack/build.py`. The preview embeds images and the editor and works offline. GitHub itself displays its source, not the running page.

Keep the compact layout, only the second supplied ground photograph at the top, images no wider than prose, Google research detail, Operation Blue Skies, and the condensed policy roadmap. Earlier drafts and visual experiments are retained under `publications/archive/`; they are not the current article.

The later conversation about vitamin D and SRM has not been incorporated into the article files. Any addition needs source review and must distinguish observed short-term sunlight changes from demonstrated human health outcomes. No new health or SRM claim was added during the repository import.

## Working rules

- Keep synthetic, reference, and subsequently acquired real data clearly labeled.
- Preserve input provenance, scientific uncertainty, and third-party notices.
- Never commit credentials, raw large archives, personal flight records without authorization, or simulation ledgers.
- Original Python distribution/import names are retained for compatibility.
- Archived document-generation scripts are historical sources and may retain old workspace-specific paths. The supported reproduction commands are in the root README.
- The existing Python tests and local reproduction checks do not establish scientific validity or production readiness.
