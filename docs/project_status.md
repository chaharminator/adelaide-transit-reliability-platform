# Project assessment and completion plan

Assessment date: 2026-12-21. Baseline commit: `f9dafe5`.

## Completion assessment

**Current stage: functional local warehouse prototype, not yet a reliability or delay-prediction product.** Static ETL, vehicle-position ETL, SQL analytics, and warehouse validation exist. The baseline schema blocker was resolved by task 110: the local warehouse now has the required observation uniqueness constraint, with all 229 observations preserved. A fresh end-to-end run is still pending task 116.

The original README includes cloud infrastructure, an API, orchestration, and prediction without acceptance criteria. A single completion percentage would imply a fixed scope that does not exist. Use the milestones below: the local foundation is partly verified; the core reliability product and operational delivery remain open.

| Area | Implemented | Verification / remaining work |
| --- | --- | --- |
| Static ingestion, extraction, transformation | Yes | Existing bronze/silver files; fresh download and full run pending |
| Static PostgreSQL loading | Yes | Four populated tables; identifier/null handling implemented and tested in task 111 |
| Vehicle-position ingestion and transformation | Yes | Parser fixture exercised; optional field handling is incorrect |
| Realtime PostgreSQL loading | Implemented; task 110 schema blocker resolved | Constraint installed locally; actual loader rerun verified in an isolated test schema; fresh feed run pending |
| Warehouse validation | Yes | All 13 existing checks pass on stored data |
| Static and vehicle SQL analytics | Yes | Queries reviewed; result/report verification pending |
| Automated tests and CI | Partial | 14 tests: six unit tests and eight PostgreSQL integration tests; broader coverage and CI remain tasks 114–115 |
| Reproducible setup | Partial | Local environment works; dependencies unpinned, no package metadata or container setup |
| Delay ingestion and reliability metrics | No | Trip updates, stop updates, calendars, and metric definitions required |
| Dashboard/API | No | No serving or presentation layer found |
| Scheduling and monitoring | No | Manual runner scripts only |
| AWS and prediction | No | Planned scope only |

## Numbered milestone tracker

Use the hundreds digit for the main milestone: `101` onward belongs to Milestone 1; `201` onward belongs to Milestone 2, and so on. IDs remain stable as work progresses. “Built” records existing implementation; final operational acceptance still requires the tests and fresh runs below. Fixes to existing components have their own IDs rather than erasing completed work.

**Current position: Milestone 1, task 111 implemented and tested;
awaiting commit, pull request, and merge. Task 112 is next after
merge.** See [task 111 details](milestone111.md).

| ID | Deliverable | Status |
| --- | --- | --- |
| 101 | Repository structure, configuration template, and local data layers | Built |
| 102 | Static GTFS download and ZIP extraction | Built |
| 103 | Static transformation into four silver CSV tables | Built; identifier fixes implemented in task 111 |
| 104 | Static PostgreSQL schema and transactional loading | Built; populated warehouse verified; identifier fixes implemented in task 111 |
| 105 | Realtime vehicle-position download and raw protobuf storage | Built; current feed access pending 116 |
| 106 | Realtime parsing and silver CSV output | Built; optional-field fixes tracked under 112 |
| 107 | Static and vehicle-position analytics SQL | Built; fresh result verification pending 116 |
| 108 | Warehouse validation runner | Verified: 13 existing checks pass |
| 109 | Baseline assessment, roadmap, and documentation correction | Complete; DDL comma fixed and scratch-tested |
| 110 | Preserve existing data while migrating realtime observation constraints; prove duplicate-safe loading | Complete: migration applied, 229 observations preserved, eight integration tests pass |
| 111 | Preserve text IDs and correctly load nullable values | Implemented; all 14 tests pass; awaiting commit and merge |
| 112 | Correct optional realtime fields and explicit empty/invalid-feed handling | Next after task 111 merge |
| 113 | Define and implement UTC storage, freshness rules, and historical/current SQL semantics | Todo |
| 114 | Automated unit and PostgreSQL integration tests, including rollback and reruns | Todo; add focused tests alongside 110–113 |
| 115 | Reproducible dependency/setup process and CI | Todo |
| 116 | Fresh end-to-end runs, repeated snapshot loading, validation, and analytics evidence | Todo |
| 117 | Final Milestone 1 documentation/Git review and acceptance | Todo |
| 201 | Verify trip-update source, access, licensing, and attribution | Todo |
| 202 | Ingest and store trip/stop updates with lineage and observation keys | Todo |
| 203 | Load service calendars, timezone information, and versioned static schedules | Todo |
| 204 | Match updates to service-day schedules and handle exceptions/unmatched data | Todo |
| 205 | Define delay estimates versus observed arrival evidence | Todo |
| 206 | Define on-time thresholds, coverage, and minimum sample sizes | Todo |
| 207 | Implement and verify reliability SQL; document results and close Milestone 2 | Todo |
| 301 | Build the reliability dashboard; add API if required | Todo |
| 302 | Add scheduling, retries, logs, run history, and alerts | Todo |
| 303 | Containerized setup and deployment/recovery runbook | Todo |
| 304 | Screenshots, findings, reproducible demo, and Milestone 3 acceptance | Todo |
| 401 | Define cloud need, architecture, cost limits, and retention | Optional |
| 402 | Collect sufficient historical delay observations for prediction | Optional |
| 403 | Train/evaluate a baseline and model using chronological splits | Optional |
| 404 | Add managed training/deployment if justified; document extension acceptance | Optional |

Each completed task records its change, verification, and relevant documentation in Git. A main milestone closes only when its acceptance criteria below are met. Milestones 1–3 define the initial portfolio product; Milestone 4 is optional.

## Baseline assessment evidence (before tasks 110–111)

- GitHub fetch succeeded; `main` matched `origin/main` (zero ahead/behind). Working tree was clean before this assessment.
- Existing Python environment: Python 3.14.2. All five direct dependencies import, and `pip check` reports no broken requirements. This confirms the local installation, not a reproducible clean installation.
- All 16 Python source/runner files passed syntax parsing.
- The existing validation runner passed 13 checks with zero failures.

| Warehouse table | Rows |
| --- | ---: |
| `routes` | 720 |
| `stops` | 9,163 |
| `trips` | 24,967 |
| `stop_times` | 953,206 |
| `vehicle_positions` | 229 |

- Vehicle source datetimes span `2026-09-20 03:22:09` to `03:22:42`; latest database load is `2026-09-20 13:22:49.348350` as returned by timezone-naive database columns. The warehouse is not a current live feed.
- Catalog inspection found only `vehicle_positions_pkey`, with no unique observation constraint. Zero duplicate rows is not proof that reruns are idempotent.
- Running the original realtime `CREATE TABLE` in a temporary transaction failed with a syntax error: missing comma before the unique constraint. The comma was corrected during this assessment. No existing warehouse schema was migrated.
- The corrected DDL passed a temporary-table PostgreSQL check: the first observation inserted one row and repeating the same observation inserted zero rows. The test transaction was rolled back.
- An isolated `routes.txt` fixture with route ID `001` became numeric `1` during transformation.
- A synthetic protobuf with omitted speed/bearing produced `0.0` for both fields. Missing speed can therefore be misclassified as a stopped vehicle.
- Existing warehouse data was not refreshed or replaced. Temporary database checks were rolled back. Feed availability, full pipeline execution, API behavior, and cloud deployment were not tested.

## Milestone 1 — Make the local foundation reliable

Complete this before expanding the feature set.

- [x] **110:** Add a migration that checks existing observation keys and adds `uq_vehicle_timestamp` without dropping the table. Define handling for duplicates/null keys before applying it; do not silently delete observations.
- [x] Preserve text identifiers and labels through every CSV read, including both loaders; normalize pandas missing values to SQL `NULL` and preserve nullable integer fields.
- [ ] Parse optional protobuf fields with field-presence checks; missing speed/bearing must remain null. Handle absent positions, timestamps, and empty feeds explicitly.
- [ ] Define explicit UTC storage and source freshness rules; distinguish historical activity from current vehicle state in SQL results.
- [ ] Add unit tests for identifier preservation, nullable values, omitted protobuf fields, and malformed/empty input.
- [x] **110:** Add PostgreSQL integration tests for initial schema setup, migration, rollback, and loading the same realtime snapshot twice with unchanged observation count. Broader pipeline testing remains under 114.
- [ ] Provide a reproducible dependency/setup process and CI that runs tests against PostgreSQL. Keep credentials and generated data outside Git.
- [ ] Verify current feed access, then run static ingestion → extraction → silver → warehouse, realtime ingestion → silver → warehouse twice, and warehouse validation. Record timestamps and counts.

**Acceptance:** a clean checkout can initialize a disposable database and run both pipelines using the documented commands; tests and CI pass; a repeated realtime snapshot inserts no duplicates; failures preserve the prior committed warehouse state. Retain reproducible run evidence in documentation.

## Milestone 2 — Deliver the core reliability product

- [ ] Verify the provider's current trip-update endpoint and record access, licensing, attribution, and rate limits.
- [ ] Capture trip and stop-time updates with raw lineage, feed timestamps, ingestion timestamps, service dates, and stable observation keys.
- [ ] Load `calendar.txt`, `calendar_dates.txt`, and agency timezone information; retain static feed versions needed to join historical observations.
- [ ] Handle Adelaide service days, daylight-saving transitions, times beyond 24:00:00, cancellations, skipped stops, and unmatched trips. Keep missing observations distinct from zero delay.
- [ ] Define prediction-versus-observed-arrival semantics. Feed-provided delay estimates must be labelled as estimates; measure actual punctuality only where arrival evidence supports it.
- [ ] Define on-time thresholds, coverage denominators, and sample-size rules in documentation before publishing route/stop/day metrics.
- [ ] Add tested SQL models for delay distributions, route and stop reliability, peak-period comparisons, and coverage.

**Acceptance:** one sample route/service day can be traced from raw updates through schedule matching to independently checked metrics; unmatched and missing observations are reported; the same input produces the same results.

## Milestone 3 — Make the portfolio result usable

- [ ] Build a small dashboard showing route reliability, stop delays, coverage, and freshness. Use an API only if the chosen interface needs it.
- [ ] Add scheduling, bounded retries, structured logs, run history, and failure/freshness alerts.
- [ ] Add a containerized local setup and deployment runbook with backup, recovery, retention, and configuration guidance.
- [ ] Add screenshots, a sample analysis with limitations, architecture aligned with implemented components, and a short demo walkthrough.

**Acceptance:** a reviewer can reproduce the demo from a clean checkout, understand the findings and their limitations, and identify a failed or stale pipeline run.

## Milestone 4 — Optional cloud and prediction extension

- [ ] Choose a concrete cloud requirement before implementing S3, Glue, or Athena; document cost and retention decisions.
- [ ] Collect sufficient historical delay observations before training a model.
- [ ] Establish a simple prediction baseline and chronological train/validation/test splits without future-data leakage; report error and coverage by route/time period.
- [ ] Add SageMaker only if managed training/deployment serves the agreed project scope.

**Acceptance:** cloud operations are reproducible and cost-bounded; any model improves on a documented baseline on held-out future periods. These extensions do not block completion of the local reliability portfolio project.

## Git and documentation workflow

Use one small branch per deliverable, with a focused commit and recorded validation. Keep this checklist current as acceptance criteria are met. Update README/setup instructions and the data model in the same changes that alter behavior or schema. Record database migrations in version control; Git commits alone do not update an existing database. Push completed branches and keep CI green before merging.

Task 110 is complete and merged. Task 111 is implemented and tested,
awaiting commit, pull request, and merge. Next is task 112: optional
protobuf fields and invalid/empty-feed handling. Avoid running the
destructive DDL scripts against the existing warehouse.
