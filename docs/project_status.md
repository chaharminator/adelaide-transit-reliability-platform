# Project assessment and completion plan

Assessment date: 2026-12-21. Baseline commit: `f9dafe5`.

## Completion assessment

**Current stage: functional local warehouse prototype, not yet a reliability or delay-prediction product.** Static ETL, vehicle-position ETL, SQL analytics, and warehouse validation exist. The foundation is substantial, but realtime loading has a schema blocker and a fresh end-to-end run has not been demonstrated in this assessment.

The original README includes cloud infrastructure, an API, orchestration, and prediction without acceptance criteria. A single completion percentage would imply a fixed scope that does not exist. Use the milestones below: the local foundation is partly verified; the core reliability product and operational delivery remain open.

| Area | Implemented | Verification / remaining work |
| --- | --- | --- |
| Static ingestion, extraction, transformation | Yes | Existing bronze/silver files; fresh download and full run pending |
| Static PostgreSQL loading | Yes | Four populated tables; identifier/null handling needs correction |
| Vehicle-position ingestion and transformation | Yes | Parser fixture exercised; optional field handling is incorrect |
| Realtime PostgreSQL loading | Code exists, currently blocked locally | Missing observation uniqueness constraint required by `ON CONFLICT` |
| Warehouse validation | Yes | All 13 existing checks pass on stored data |
| Static and vehicle SQL analytics | Yes | Queries reviewed; result/report verification pending |
| Automated tests and CI | No | No committed test suite or workflow found |
| Reproducible setup | Partial | Local environment works; dependencies unpinned, no package metadata or container setup |
| Delay ingestion and reliability metrics | No | Trip updates, stop updates, calendars, and metric definitions required |
| Dashboard/API | No | No serving or presentation layer found |
| Scheduling and monitoring | No | Manual runner scripts only |
| AWS and prediction | No | Planned scope only |

## Evidence collected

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

- [ ] Add a migration that checks existing observation keys and adds `uq_vehicle_timestamp` without dropping the table. Define handling for duplicates/null keys before applying it; do not silently delete observations.
- [ ] Preserve text identifiers and labels through every CSV read, including both loaders; normalize pandas missing values to SQL `NULL` and preserve nullable integer fields.
- [ ] Parse optional protobuf fields with field-presence checks; missing speed/bearing must remain null. Handle absent positions, timestamps, and empty feeds explicitly.
- [ ] Define explicit UTC storage and source freshness rules; distinguish historical activity from current vehicle state in SQL results.
- [ ] Add unit tests for identifier preservation, nullable values, omitted protobuf fields, and malformed/empty input.
- [ ] Add PostgreSQL integration tests for initial schema setup, migration, rollback, and loading the same realtime snapshot twice with unchanged observation count.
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

The first implementation deliverable is **the realtime schema migration plus a PostgreSQL rerun test**, followed by identifier/null and protobuf parsing fixes. Avoid running the existing destructive DDL scripts against the current warehouse.
