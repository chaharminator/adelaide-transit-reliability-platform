# Task 111 — Preserve identifiers and missing values

## Problem

Pandas inferred numeric types for identifiers, removing leading
zeros. Its default missing-value rules also interpreted literal
text such as "NA" and "NULL" as missing.

Missing numeric values could cause integer columns to become
floating-point columns.

## Changes

- Defined explicit text types for static and realtime identifiers.
- Used nullable Int64 types for static integer columns.
- Applied static column types during transformation and loading.
- Disabled pandas' default missing-value tokens and explicitly
  treated empty CSV fields as missing.
- Converted pandas missing values to Python None before static
  database inserts. The realtime loader already performed this
  conversion.

## Verification

All 14 tests passed, including eight PostgreSQL integration tests.

Six unit tests verify static transformation and static/realtime
loading behaviour. Loader tests intercept database calls; the
transformation test uses a temporary input file.
They cover leading zeros, literal NA/NULL text, missing values,
nullable integers, and zero versus missing speed/bearing.

Run the full suite from the repository root with the project environment
and PostgreSQL configured:

```bash
PYTHONPATH=src TRANSIT_TEST_POSTGRES=1 PGCONNECT_TIMEOUT=5 .venv/bin/python -m unittest discover -s tests -v
```

Without `TRANSIT_TEST_POSTGRES=1`, the eight database tests are skipped.
The database tests use disposable schemas as described in [migrations](migrations.md).

## Scope

The warehouse was not refreshed with external feed data.

Optional protobuf field handling remains task 112. This task fixes
CSV interpretation; it does not fix how the protobuf parser
interprets absent fields.

## Status

Implemented and tested on milestone/111-identifiers-and-null-values.
Awaiting commit, pull request, and merge.
