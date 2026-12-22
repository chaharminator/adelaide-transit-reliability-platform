from pathlib import Path

from transit_pipeline.loading.load_realtime_to_postgres import get_connection


MIGRATION_FILE = (
    Path(__file__).resolve().parents[3]
    / "sql/migrations/001_vehicle_observation_key.sql"
)


def apply_vehicle_observation_migration(connection) -> None:
    """Apply task 110's migration inside the caller's transaction."""
    with connection.cursor() as cursor:
        cursor.execute(MIGRATION_FILE.read_text())


def migrate_warehouse() -> None:
    """Commit the migration on success, or roll back every change on failure."""
    connection = get_connection()
    try:
        with connection:
            apply_vehicle_observation_migration(connection)
        print("Migration 001 complete: realtime observation keys are unique and non-null.")
    finally:
        connection.close()
