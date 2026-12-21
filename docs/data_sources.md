# Data sources

These are the endpoints configured in the source code. Their current availability was not tested during the 2026-12-21 assessment.

| Feed | Configured URL | Usage |
| --- | --- | --- |
| Adelaide Metro GTFS static | https://gtfs.adelaidemetro.com.au/v1/static/latest/google_transit.zip | Schedule ZIP downloaded by `fetch_gtfs_static.py` |
| Adelaide Metro GTFS Realtime vehicle positions | https://gtfs.adelaidemetro.com.au/v1/realtime/vehicle_positions | Protobuf snapshots downloaded by `fetch_gtfs_realtime.py` |

## Local lineage

- Static downloads: `data/raw/adelaide_gtfs_static_<timestamp>.zip` (the current implementation writes directly under `data/raw/`).
- Extracted static files: `data/bronze/gtfs_static/`.
- Static silver CSVs: `data/silver/gtfs_static/{routes,stops,trips,stop_times}.csv`.
- Raw realtime snapshots: `data/raw/gtfs_realtime/vehicle_positions_<timestamp>.pb`.
- Realtime silver output: `data/silver/gtfs_realtime/vehicle_positions.csv`, overwritten on each transformation.
- PostgreSQL tables: `routes`, `stops`, `trips`, `stop_times`, `vehicle_positions`.

Raw files, silver outputs, and credentials are excluded from Git. Downloads use a 60-second HTTP timeout and raise on HTTP errors. Retries, feed freshness validation, retention policies, and run manifests are not implemented.

## Interpretation and limitations

Static analytics count trips across the loaded feed; service calendars are not yet loaded, so these counts do not establish the trips running on a particular date. `service_id` is retained for future calendar support. GTFS schedule times are stored as text, allowing values beyond 24:00:00.

Realtime observations describe vehicle locations. They do not establish stop arrival delays or on-time performance. Trip updates and stop-time updates must be implemented before reporting reliability metrics. Optional speed and bearing currently default to zero when omitted by the protobuf; this is a confirmed correctness issue in the roadmap.

Realtime transformation converts epoch timestamps to UTC. The warehouse currently uses timezone-naive timestamp columns; explicit timezone handling and Adelaide service-day logic remain to be implemented.

The local warehouse inspected on 2026-12-21 contains vehicle timestamps from 2026-09-20, so it must not be presented as a current live snapshot. Feed licensing, attribution requirements, and access limits still need to be recorded from the provider before publication or deployment.
