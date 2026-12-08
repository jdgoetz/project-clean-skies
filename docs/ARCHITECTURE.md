# Proposed research, airline, and incentive systems

Architecture proposal, not a deployed service. GCP is a convenient reference because of the public data ecosystem and Joshua's experience. Equivalent services can be used elsewhere. Start with batch jobs; use Dataflow only when measured volume warrants it.

## Shared data foundation

```mermaid
flowchart TD
  A[Forecast APIs and weather] --> R[Versioned raw objects]
  B[Licensed flight records] --> R
  C[Satellite and sensor observations] --> R
  R --> V[Schema and coverage checks]
  V --> Q[Quarantine and exceptions]
  V --> T[Curated event tables]
  T --> E[Research evaluation]
  T --> O[Airline decision support]
  T --> G[Independent benefit review]
```

Cloud Scheduler triggers Workflows and Cloud Run jobs. Raw objects land in Cloud Storage with content hashes, acquisition time, event time, original units, source permissions, and model versions. Pub/Sub notifications can announce completed partitions. BigQuery holds normalized tables, partitioned by event date and clustered by operator/region/model where useful. Use Parquet or Zarr for large gridded arrays; keep object references in BigQuery rather than expanding every forecast voxel into a costly warehouse table by default.

Incremental writes are idempotent by provider, forecast issue time, valid time, grid/flight key, and version. Late observations update curated views through explicit revisions; raw input remains retained according to policy. A retry cannot silently duplicate a flight or a claim. Reprocessing writes a new run version. Quarantine malformed units, timezones, coordinate grids, duplicate keys, and impossible trajectories.

## Research and ML loop

```mermaid
flowchart TD
  D[Versioned datasets] --> S[Blocked training splits]
  S --> B[Baseline and candidate models]
  B --> E[Calibration and effectiveness tests]
  E --> P{Pass agreed gates?}
  P -->|No| F[Diagnose and revise]
  F --> S
  P -->|Yes| R[Reviewed model registry]
  R --> H[Prospective shadow evaluation]
```

Use Vertex AI jobs or containerized Cloud Run/Batch jobs for experiments, with immutable input manifests and an experiment registry. Log feature/label definitions, training and calibration windows, held-out regions, code commit, environment, random seeds, and the baseline API version. A model update requires research review. Daily data arrivals must not trigger automatic model promotion.

Primary endpoint: net warming reduction in a validated trial. Intermediate metrics include forecast recall, calibration, missed high-impact events, coverage, and uncertainty. Drift monitoring must separate changes in atmosphere/traffic from changes in satellite visibility or sensors. Keep a frozen benchmark and a prospective evaluation cohort.

## Airline operations

```mermaid
flowchart TD
  F[Current forecasts] --> C[Score feasible flight profiles]
  P[Dispatch plan and aircraft limits] --> C
  C --> D[Dispatcher review]
  D --> A[Existing ATC clearance process]
  A --> X[Executed flight]
  D --> L[Decision and reason log]
  X --> L
```

Integrate with flight-planning vendors and airline operations control. Licensed dispatchers/flight operations personnel evaluate recommendations; pilots and ATC retain their established roles. No automatic command path to aircraft is proposed.

At each planning or material-update event, join the current ordinary flight plan to archived forecast issue times. Candidate trajectories must come from the flight-planning system's feasible set, including traffic, aircraft performance, payload, weather, fuel reserves, and other constraints. Evaluate total net climate impact on a declared metric, with uncertainty. Preserve the no-change option and permit abstention.

Proposed starting freshness targets, to be agreed with operators: poll forecast publication every 30–60 minutes within provider quotas; record publication latency; suppress recommendations when the chosen forecast misses its expected update window or lacks required coverage. Replan only on relevant updates, not every warehouse refresh. These are design assumptions, not claimed API service guarantees. Track request latency, forecast age, missing coverage, plan acceptance, reasons for rejection, adherence, and actual fuel data availability.

When forecast, telemetry, or scientific coverage is inadequate, continue ordinary dispatch planning and log the limitation. A financial incentive cannot override safety or operational authority.

## Government or independent verification

```mermaid
flowchart TD
  B[Predecision baseline and forecast] --> E[Evidence bundle]
  A[Actual track and fuel records] --> E
  O[Observations and model versions] --> E
  E --> V[Independent assessment]
  V --> H[Hold or reject]
  V --> L[Eligible benefit ledger]
  L --> C[Annual airline claim]
  C --> R[Authorized review and settlement]
```

Freeze the feasible ordinary baseline before acceptance of the avoidance option. Preserve authenticated operational events, actual trajectory, fuel records, forecast artifacts, and observation-quality fields. Reconstruct baseline and flown-path effects with paired meteorological scenarios and consistent aircraft assumptions. Include extra CO2 and relevant modeled non-CO2 effects; report time-horizon sensitivity. Distinguish forecast-time expected benefit from post-flight assessed benefit.

A verifier can assess probabilistic benefits using an approved methodology, but it cannot directly observe the unflown baseline. Satellite nondetection is not a zero-impact label. Exclude or hold unverifiable cases according to predefined rules; assess uncertainty rather than selectively picking favorable weather reconstructions.

Use a transactional ledger (Cloud SQL/PostgreSQL), backed by append-only signed evidence/event records in object storage; BigQuery is for analysis rather than authoritative credit settlement. Unique flight/segment benefit identifiers and a cross-program claim registry prevent overlapping claims. Corrections generate reversing/adjusting entries; they never overwrite payment history. Airline totals must reconcile to flight-level eligibility and source documents.

## Illustrative incentive rule

Proposed amount = minimum of approved incremental cost plus admin allowance, per-flight cap, and conservative net benefit multiplied by an approved payment rate. The included Python uses hypothetical parameters and externally supplied review flags. It does not authenticate reviewers or determine scientific validity. A real program needs statutory authority, budget rules, methodology governance, authenticated reviewer roles, appeals, audit sampling, and eligibility decisions before any amount becomes payable.

## Access and operations

Separate airline commercial data by tenant and verifier role. Use workload identity, Secret Manager, least-privilege service accounts, object retention policies, encryption, and access logs. Preserve enough artifacts to reproduce an assessment. Provider licensing and airline data-sharing agreements must permit the intended commercial/government uses; the publicly available Google attribution and detection products have noncommercial restrictions distinct from forecast licensing.

Do not set retention, credit rates, legal tax treatments, production SLOs, or mandatory reporting rules by analogy alone. These are unresolved program decisions. Estimate compute/storage from measured bytes, regions, flight levels, and retention; set spend limits before a cloud pilot. This package creates no cloud resources.
