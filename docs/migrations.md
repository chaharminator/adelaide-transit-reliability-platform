# Warehouse migrations

Schema creation and migration serve different purposes. The scripts in `sql/ddl/` drop and recreate tables; use them only for a fresh/disposable database. Migrations change an existing schema while preserving observations.

## Task 110: realtime observation keys

The loader uses `ON CONFLICT (vehicle_id, vehicle_timestamp) DO NOTHING`. PostgreSQL needs a non-deferrable unique constraint on that key to identify a repeated observation. The original local table lacked this constraint even though the loader already expected it.

`sql/migrations/001_vehicle_observation_key.sql`:

1. Takes an exclusive lock on `vehicle_positions`, waiting at most five seconds to acquire it. Reads and writes wait while the lock is held; run between ingestion jobs. For the current small local table this is a short operation, not an online large-table migration strategy.
2. Rejects null/blank vehicle IDs, null timestamps, and duplicate key groups. It reports counts and does not choose or delete records.
3. Adds `uq_vehicle_timestamp`, or verifies its definition if already present. An incompatible or deferrable constraint with that name causes a failure rather than being silently replaced.
4. Enforces `NOT NULL` on both key columns. Blank IDs are checked during migration; the existing loader rejects them on future loads. No new database-level blank-ID check is introduced here.

The SQL is a single atomic `DO` statement. The Python runner additionally owns the connection transaction: it commits on success and rolls back on failure. Rerunning the migration is supported; there is no migration-history table yet. No observation values or IDs are rewritten.

## Apply to the configured local database

From the repository root, activate `.venv` and configure `.env` using `.env.example`. The database and realtime table must already exist.

```bash
PYTHONPATH=src PGCONNECT_TIMEOUT=5 python scripts/run_migrations.py
PYTHONPATH=src PGCONNECT_TIMEOUT=5 python scripts/run_validation.py
```

PowerShell:

```powershell
$env:PYTHONPATH="src"
$env:PGCONNECT_TIMEOUT="5"
python scripts/run_migrations.py
python scripts/run_validation.py
```

For a fresh database, initialize both DDL files using the README instructions. The realtime DDL already includes the constraint; applying this migration afterward is harmless and tested.

If preflight fails, review the reported invalid or duplicate observations and decide how to correct them based on source evidence before rerunning. If lock acquisition times out, wait for the active job to finish and retry. No automatic deletion, merge, or constraint removal occurs.

## Run the integration tests

The tests are opt-in and use PostgreSQL credentials from the same configuration. The database user needs permission to create schemas. Each test creates a uniquely named `transit_test_*` schema, excludes `public` from its search path, and removes only its own schema afterward. The tests do not load data into the real warehouse.

```bash
PYTHONPATH=src TRANSIT_TEST_POSTGRES=1 PGCONNECT_TIMEOUT=5 python -m unittest discover -s tests -v
```

In PowerShell, set `$env:TRANSIT_TEST_POSTGRES="1"`, then run `python -m unittest discover -s tests -v` with the Python path configured above. Without the opt-in flag, the PostgreSQL tests are skipped; a skipped suite is not migration verification.

Coverage includes preserving every existing row, repeated migrations, rejecting null/whitespace/duplicate keys, rejecting incompatible/deferrable constraints, fresh DDL compatibility, transaction rollback, and running the actual realtime loader twice against the same synthetic CSV snapshot.

## Local execution evidence — 2026-12-21

- All eight PostgreSQL integration tests passed.
- Applied migration 001 to the existing local warehouse and reran it successfully.
- All 229 original observations compared equal across every column before and after both migration runs.
- Catalog verification confirmed `uq_vehicle_timestamp UNIQUE (vehicle_id, vehicle_timestamp)` and non-null key columns.
- The synthetic loader test inserted one observation on its first run and zero on its second.
- The documented migration runner succeeded, and all 13 warehouse validation checks passed after migration.

Task 110 is complete and merged. Identifier/null handling is
implemented and tested under task 111. Optional protobuf fields
remain task 112; fresh external feed ingestion remains task 116.
