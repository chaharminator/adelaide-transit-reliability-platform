# Adelaide Transit Reliability & Delay Prediction Platform

## Problem Statement

Public transport delays affect commuters, businesses, students, and transport planners. However, raw transit data is difficult to use directly because it is fragmented across static schedule data, realtime vehicle updates, and future trip delay feeds.

This project solves that problem by building an end-to-end data engineering platform that collects, processes, stores, and prepares Adelaide Metro transit data for reliability analysis and delay prediction.

The platform is designed to help answer questions such as:

* Which routes have the most scheduled activity?
* Which stops are associated with high vehicle activity?
* Which vehicles are active in realtime?
* Which routes currently have live vehicle position records?
* Which routes are most frequently delayed? *(future stage)*
* Which stops are associated with recurring delays? *(future stage)*
* What time periods have the highest delay risk? *(future stage)*
* What is the expected delay for a route at a given time? *(future stage)*

At the current stage, the project supports static schedule analysis and realtime vehicle position ingestion. Delay calculation will be added later using GTFS Realtime trip updates and stop time updates.

---

## Solution

The project builds a data engineering pipeline using Python, SQL, PostgreSQL, and a medallion-style local data lake structure.

The current system ingests Adelaide Metro GTFS static data and GTFS Realtime vehicle position data, stores raw files locally, transforms selected files into cleaned silver-layer datasets, and loads structured data into PostgreSQL.

Future stages will extend the project with AWS S3, AWS Glue, Amazon Athena, Docker, FastAPI, orchestration, and a small machine learning component for delay prediction.

---

## Current Project Status

**Assessment (2026-12-21):** the local static and vehicle-position warehouse foundation is implemented. All 13 existing warehouse checks pass against stored data. Realtime observations are from 2026-09-20; a fresh end-to-end run is still required. Task 110 subsequently installed and verified the required realtime uniqueness constraint in the local warehouse, preserving all 229 observations. Existing clones/databases should follow the [migration instructions](docs/migrations.md).

Delay calculation, reliability metrics, and prediction are not implemented. See the [assessment and prioritized roadmap](docs/project_status.md) for verified evidence, blockers, and milestone acceptance criteria.


The project currently supports two local data pipelines:

1. Static GTFS schedule pipeline
2. Realtime GTFS vehicle positions pipeline

### Completed Components

* GTFS static feed ingestion
* Raw, bronze, and silver local data layers
* Static GTFS ZIP extraction
* Static GTFS transformation using pandas
* PostgreSQL schema for static GTFS tables
* Static GTFS PostgreSQL loading
* GTFS Realtime vehicle positions ingestion
* Raw protobuf storage for realtime vehicle positions
* Realtime vehicle positions silver transformation
* Realtime vehicle positions PostgreSQL loading
* Separate runner scripts for static and realtime pipelines
* Data source documentation
* Data model documentation
* Static schedule analytics SQL queries
* Realtime vehicle-position analytics SQL
* Warehouse validation runner (13 checks)
* Realtime duplicate-handling code (requires the database constraint; see roadmap)

### Current PostgreSQL Tables

Static GTFS warehouse tables:

* `routes`
* `stops`
* `trips`
* `stop_times`

Realtime GTFS table:

* `vehicle_positions`

---

## Architecture Diagram

```mermaid
flowchart TD
    A[Adelaide Metro GTFS Static Feed] --> B[Static Ingestion Script]
    B --> C[Raw Layer<br/>data/raw<br/>GTFS ZIP File]
    C --> D[Extraction Script]
    D --> E[Bronze Layer<br/>data/bronze/gtfs_static<br/>Extracted GTFS .txt Files]
    E --> F[Static Transformation Script<br/>pandas]
    F --> G[Silver Layer<br/>data/silver/gtfs_static<br/>Cleaned CSV Tables]
    G --> H[PostgreSQL Static Warehouse<br/>routes, stops, trips, stop_times]

    I[Adelaide Metro GTFS Realtime<br/>Vehicle Positions Feed] --> J[Realtime Ingestion Script]
    J --> K[Raw Realtime Layer<br/>data/raw/gtfs_realtime<br/>Protobuf .pb Files]
    K --> L[Realtime Transformation Script<br/>pandas]
    L --> M[Silver Realtime Layer<br/>data/silver/gtfs_realtime<br/>vehicle_positions.csv]
    M --> N[PostgreSQL Realtime Table<br/>vehicle_positions]

    H --> O[Analytics SQL]
    N --> O

    O --> P[Future FastAPI Service]
    P --> Q[Transit Reliability Insights]

    O --> R[Future Delay Feature Engineering]
    R --> S[Future SageMaker Delay Prediction Model]

    G --> T[Future AWS S3]
    M --> T
    T --> U[Future AWS Glue Crawler]
    U --> V[Future Amazon Athena]
```

---

## Local Data Pipeline Overview

```mermaid
flowchart LR
    A[GTFS Static ZIP] --> B[Raw Layer]
    B --> C[Bronze Layer]
    C --> D[Silver Static CSVs]
    D --> E[PostgreSQL Static Tables]

    F[GTFS Realtime Protobuf] --> G[Raw Realtime Layer]
    G --> H[Silver Realtime CSV]
    H --> I[PostgreSQL vehicle_positions]
```

---

## Tech Stack

Current stack:

* Python
* pandas
* requests
* GTFS Realtime protobuf bindings
* SQL
* PostgreSQL
* psycopg2
* python-dotenv
* Git/GitHub

Planned stack:

* Docker
* FastAPI
* AWS S3
* AWS Glue
* Amazon Athena
* Amazon SageMaker
* Orchestration tool such as Prefect or Airflow

---

## Project Structure

```text
adelaide-transit-reliability-platform/
│
├── data/
│   ├── raw/
│   │   ├── gtfs_static/
│   │   └── gtfs_realtime/
│   │
│   ├── bronze/
│   │   └── gtfs_static/
│   │
│   └── silver/
│       ├── gtfs_static/
│       └── gtfs_realtime/
│
├── docs/
│   ├── data_sources.md
│   └── data_model.md
│
├── scripts/
│   ├── run_static_pipeline.py
│   └── run_realtime_vehicle_positions_pipeline.py
│
├── sql/
│   ├── ddl/
│   │   ├── create_gtfs_tables.sql
│   │   └── create_realtime_tables.sql
│   │
│   └── analytics/
│       └── gtfs_static_analysis.sql
│
├── src/
│   └── transit_pipeline/
│       ├── ingestion/
│       │   ├── fetch_gtfs_static.py
│       │   ├── extract_gtfs_static.py
│       │   └── fetch_gtfs_realtime.py
│       │
│       ├── transformation/
│       │   ├── transform_gtfs_static.py
│       │   └── transform_gtfs_realtime.py
│       │
│       └── loading/
│           ├── load_silver_to_postgres.py
│           └── load_realtime_to_postgres.py
│
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

---

## GTFS Static Pipeline

The static pipeline refreshes Adelaide Metro schedule and reference data.

It downloads the latest GTFS static ZIP file, extracts GTFS text files into the bronze layer, transforms selected files into cleaned silver-layer CSV tables, and loads the static warehouse tables in PostgreSQL.

### Static Pipeline Flow

```text
Adelaide Metro GTFS Static Feed
        ↓
Raw ZIP download
        ↓
Bronze extracted text files
        ↓
Silver cleaned CSV tables
        ↓
PostgreSQL static warehouse
```

### Static GTFS Files Used

| File             | Purpose                                                                     |
| ---------------- | --------------------------------------------------------------------------- |
| `routes.txt`     | Contains public transport route information.                                |
| `stops.txt`      | Contains stop names and geographic coordinates.                             |
| `trips.txt`      | Contains individual trip records linked to routes and services.             |
| `stop_times.txt` | Contains scheduled arrival and departure times for each trip-stop sequence. |

### Static Silver Tables

* `routes`
* `stops`
* `trips`
* `stop_times`

### Static PostgreSQL Tables

* `routes`
* `stops`
* `trips`
* `stop_times`

---

## GTFS Realtime Vehicle Positions Pipeline

The realtime vehicle positions pipeline captures a point-in-time snapshot of live Adelaide Metro vehicle locations.

It downloads the GTFS Realtime vehicle positions protobuf feed, saves the raw `.pb` file, parses the protobuf records, transforms them into a cleaned silver CSV, and appends the records into PostgreSQL.

### Realtime Pipeline Flow

```text
Adelaide Metro GTFS Realtime Vehicle Positions Feed
        ↓
Raw protobuf .pb file
        ↓
Parsed vehicle position records
        ↓
Silver vehicle_positions.csv
        ↓
PostgreSQL vehicle_positions table
```

### Realtime Fields Captured

The realtime vehicle positions pipeline currently captures:

* `entity_id`
* `trip_id`
* `route_id`
* `vehicle_id`
* `vehicle_label`
* `latitude`
* `longitude`
* `bearing`
* `speed`
* `vehicle_timestamp`
* `vehicle_datetime`
* `ingestion_file`

### Realtime PostgreSQL Table

* `vehicle_positions`

Each row in `vehicle_positions` represents one vehicle location snapshot at a point in time.

The table also includes:

* `position_id`: generated primary key
* `ingested_at`: database load timestamp

---

## Running the Pipelines Locally

Run commands from the repository root. On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
export PYTHONPATH=src
```

Edit `.env` with your PostgreSQL connection settings, create the configured database, and initialize the tables before loading. The SQL files in `sql/ddl/` **drop existing tables and their contents**. Use them only for an empty/disposable database; they are not migrations. For an existing database, run `PYTHONPATH=src python scripts/run_migrations.py` to install or verify `uq_vehicle_timestamp` without losing observations; see [migrations and tests](docs/migrations.md).

For a new empty database, run both DDL files through your PostgreSQL client with error stopping enabled. For example, after replacing the database/user with your configured values:

```bash
psql -h localhost -U postgres -d adelaide_transit_db -v ON_ERROR_STOP=1 -f sql/ddl/create_gtfs_tables.sql
psql -h localhost -U postgres -d adelaide_transit_db -v ON_ERROR_STOP=1 -f sql/ddl/create_realtime_tables.sql
python scripts/run_static_pipeline.py
python scripts/run_realtime_vehicle_positions_pipeline.py
python scripts/run_validation.py
```

The static pipeline replaces the four static warehouse tables in a transaction. Realtime loading appends observations and skips existing `(vehicle_id, vehicle_timestamp)` keys when the required constraint is installed. Validation requires all five tables to contain data.

On Windows PowerShell, activate the environment and set the Python path:

```powershell
$env:PYTHONPATH="src"
```

### Run Static GTFS Pipeline

```powershell
python scripts\run_static_pipeline.py
```

This pipeline refreshes the static GTFS warehouse tables:

* `routes`
* `stops`
* `trips`
* `stop_times`

### Run Realtime Vehicle Positions Pipeline

```powershell
python scripts\run_realtime_vehicle_positions_pipeline.py
```

This pipeline appends a new realtime vehicle position snapshot into PostgreSQL.

### Run Only Static Transformation

```powershell
python src\transit_pipeline\transformation\transform_gtfs_static.py
```

### Run Only Realtime Transformation

```powershell
python src\transit_pipeline\transformation\transform_gtfs_realtime.py
```

---

## Environment Variables

Database credentials are stored in a local `.env` file.

Create a `.env` file using `.env.example` as a template.

Example:

```text
POSTGRES_HOST=localhost
POSTGRES_DB=adelaide_transit_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password_here
POSTGRES_PORT=5432
```

The `.env` file should not be committed to GitHub.

---

## Current Analytical Questions Supported

The current warehouse can answer static schedule questions such as:

* How many routes, stops, trips, and stop time records were loaded?
* Which routes have the most scheduled trips?
* Which stops have the highest scheduled stop activity?
* Which trips have the highest number of stop sequences?
* Which routes generate the most scheduled stop events?

The realtime table can answer vehicle activity questions such as:

* How many live vehicle position records were collected?
* Which routes currently have active vehicle records?
* Which vehicles were moving or stopped at ingestion time?
* What was the latest reported position for each vehicle?
* When was each vehicle position recorded by the source feed?
* When was each vehicle position loaded into PostgreSQL?

---

## Current Scope

The current project supports:

* Static GTFS schedule ingestion
* Static GTFS transformation
* Static PostgreSQL warehouse loading
* Realtime vehicle position ingestion
* Realtime vehicle position transformation
* Realtime PostgreSQL append loading
* Basic analytics SQL

The project does not calculate delays yet.

Delay calculation requires GTFS Realtime trip updates and stop time updates, which will be added in a future stage.

---

## Planned Future Features

Future stages of the project will add:

* GTFS Realtime trip updates ingestion
* Stop time updates transformation
* Delay event table
* Route reliability metrics
* Stop-level delay metrics
* Extended validation (freshness, required identifiers, timestamps, and static coordinates)
* Dockerized pipeline environment
* FastAPI endpoints for reliability insights
* AWS S3 raw and silver data storage
* AWS Glue Data Catalog
* Amazon Athena query layer
* Orchestration with Prefect or Airflow
* SageMaker delay prediction model

---

## Documentation

* [Task 111: Identifiers and Missing Values](docs/milestone111.md)
* [Warehouse Migrations and Tests](docs/migrations.md)
* [Project Assessment and Roadmap](docs/project_status.md)
* [Data Sources](docs/data_sources.md)
* [Data Model](docs/data_model.md)


