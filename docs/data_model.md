# Data model

The implemented PostgreSQL warehouse has four static GTFS tables and one realtime observation table. See `sql/ddl/` for the schema definitions and [project status](project_status.md) for differences between the intended schema and the existing local database.

```mermaid
erDiagram
    ROUTES ||--o{ TRIPS : has
    TRIPS ||--o{ STOP_TIMES : contains
    STOPS ||--o{ STOP_TIMES : serves
    ROUTES {
        text route_id PK
        text agency_id
        text route_short_name
        text route_long_name
        integer route_type
    }
    STOPS {
        text stop_id PK
        text stop_name
        numeric stop_lat
        numeric stop_lon
    }
    TRIPS {
        text trip_id PK
        text route_id FK
        text service_id
        text trip_headsign
        integer direction_id
        text shape_id
    }
    STOP_TIMES {
        text trip_id PK,FK
        integer stop_sequence PK
        text stop_id FK
        text arrival_time
        text departure_time
    }
    VEHICLE_POSITIONS {
        bigint position_id PK
        text entity_id
        text trip_id
        text route_id
        text vehicle_id
        text vehicle_label
        numeric latitude
        numeric longitude
        numeric bearing
        numeric speed
        bigint vehicle_timestamp
        timestamp vehicle_datetime
        text ingestion_file
        timestamp ingested_at
    }
```

## Grain and keys

| Table | One row represents | Key |
| --- | --- | --- |
| `routes` | A route in the loaded schedule | `route_id` |
| `stops` | A stop in the loaded schedule | `stop_id` |
| `trips` | A trip in the loaded schedule | `trip_id` |
| `stop_times` | A scheduled trip-stop sequence | `(trip_id, stop_sequence)` |
| `vehicle_positions` | A vehicle observation at a source epoch timestamp | Generated `position_id`; intended unique `(vehicle_id, vehicle_timestamp)` |

`trips.route_id` references `routes`. `stop_times.trip_id` and `stop_times.stop_id` reference `trips` and `stops`. Realtime trip and route IDs are text fields without foreign keys; historical observations may refer to a different schedule snapshot after a static refresh.

`vehicle_id` and `vehicle_timestamp` are required in the intended realtime DDL. The loader rejects missing observation keys and uses `ON CONFLICT (vehicle_id, vehicle_timestamp) DO NOTHING`. The baseline inspection on 2026-12-21 found only the primary-key constraint. Task 110 subsequently applied and verified the observation uniqueness constraint and required key columns without changing any of the 229 observations. Other existing databases must apply the [migration](migrations.md).

## Refresh and time semantics

Static loading truncates and reloads the four schedule tables in one transaction, with rollback on failure. It does not preserve schedule history. Realtime loading appends observations in a separate transaction. The silver realtime CSV is a single overwritten snapshot; raw protobuf files preserve input history.

Schedule arrival and departure times remain text, including times beyond 24:00:00. Realtime source timestamps are Unix seconds and transformation creates UTC datetimes. Both database datetime columns currently use `TIMESTAMP` without timezone; migrate to an explicit timezone convention before service-day analysis.

## Validation and known gaps

The validation runner checks that all five tables have rows, realtime coordinates are present and within bounds, speeds are nonnegative, static relationships have no orphans, and realtime observation keys have no duplicates (13 checks total).

It does not yet verify freshness, missing realtime keys, static coordinate ranges, service calendars, or schema migration state.

Task 111 defines explicit CSV identifier types, preserves literal `NA`/`NULL` text, and converts missing values for database loading; see [task 111 details](milestone111.md).

Optional realtime speed/bearing fields still need presence-aware protobuf parsing. Remaining gaps are tracked in the [roadmap](project_status.md).

## Planned extensions

Service calendars and exceptions, versioned static feeds, trip updates, stop-time updates, and delay/reliability facts are not implemented. Prediction features require historical delay observations, service-day-aware joins, and a time-based evaluation split.
