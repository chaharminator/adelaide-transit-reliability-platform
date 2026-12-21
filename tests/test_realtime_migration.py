"""Opt-in PostgreSQL tests; each test owns an isolated, disposable schema."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

import psycopg2
from psycopg2 import sql

from transit_pipeline.loading import load_realtime_to_postgres as loader
from transit_pipeline.migrations.migrate_warehouse import (
    MIGRATION_FILE,
    apply_vehicle_observation_migration,
)


@unittest.skipUnless(
    os.getenv("TRANSIT_TEST_POSTGRES") == "1",
    "Set TRANSIT_TEST_POSTGRES=1 to test against PostgreSQL configured in .env.",
)
class RealtimeMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = loader.get_connection()
        self.schema = "transit_test_" + uuid4().hex
        self.addCleanup(self.cleanup_schema)
        with self.connection.cursor() as cursor:
            cursor.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(self.schema)))
            # Exclude public so a missing fixture cannot resolve to the real warehouse.
            cursor.execute(
                sql.SQL("SET search_path TO {}, pg_catalog").format(sql.Identifier(self.schema))
            )
            ddl = (MIGRATION_FILE.parents[1] / "ddl/create_realtime_tables.sql").read_text()
            create = "CREATE TABLE vehicle_positions" + ddl.split("CREATE TABLE vehicle_positions", 1)[1]
            cursor.execute(create)
            cursor.execute("ALTER TABLE vehicle_positions DROP CONSTRAINT uq_vehicle_timestamp")
            cursor.execute("ALTER TABLE vehicle_positions ALTER COLUMN vehicle_id DROP NOT NULL, ALTER COLUMN vehicle_timestamp DROP NOT NULL")
        self.connection.commit()

    def cleanup_schema(self):
        try:
            self.connection.rollback()
            with self.connection.cursor() as cursor:
                cursor.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(self.schema)))
            self.connection.commit()
        finally:
            self.connection.close()

    def seed(self, records):
        with self.connection.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO vehicle_positions (vehicle_id, vehicle_timestamp) VALUES (%s, %s)",
                records,
            )
        self.connection.commit()

    def rows(self):
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT * FROM vehicle_positions ORDER BY position_id")
            return cursor.fetchall()

    def assert_rejected_without_changes(self, message):
        before = self.rows()
        with self.assertRaisesRegex(psycopg2.Error, message):
            with self.connection:
                apply_vehicle_observation_migration(self.connection)
        self.assertEqual(before, self.rows())
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM pg_constraint WHERE conrelid = 'vehicle_positions'::regclass AND conname = 'uq_vehicle_timestamp'")
            self.assertEqual(cursor.fetchone()[0], 0)

    def test_migration_preserves_rows_and_can_be_repeated(self):
        self.seed([("bus-A", 1700000000), ("bus-B", 1700000000)])
        before = self.rows()
        for _ in range(2):
            with self.connection:
                apply_vehicle_observation_migration(self.connection)
            self.assertEqual(before, self.rows())
        for values in [(None, 1700000001), ("bus-C", None), ("bus-A", 1700000000)]:
            with self.assertRaises(psycopg2.IntegrityError):
                with self.connection:
                    with self.connection.cursor() as cursor:
                        cursor.execute("INSERT INTO vehicle_positions (vehicle_id, vehicle_timestamp) VALUES (%s, %s)", values)

    def test_duplicate_keys_stop_migration_without_deleting_rows(self):
        self.seed([("bus-A", 1700000000), ("bus-A", 1700000000)])
        self.assert_rejected_without_changes("duplicate observation key groups")

    def test_missing_and_blank_keys_stop_migration(self):
        for record in [(None, 1700000000), ("", 1700000000), ("   ", 1700000000), ("\t\n", 1700000000), ("bus-A", None)]:
            with self.subTest(record=record):
                with self.connection.cursor() as cursor:
                    cursor.execute("DELETE FROM vehicle_positions")
                self.connection.commit()
                self.seed([record])
                self.assert_rejected_without_changes("missing or blank keys")

    def test_incompatible_existing_constraint_is_not_replaced(self):
        with self.connection.cursor() as cursor:
            cursor.execute("ALTER TABLE vehicle_positions ADD CONSTRAINT uq_vehicle_timestamp UNIQUE (vehicle_timestamp)")
        self.connection.commit()
        with self.assertRaisesRegex(psycopg2.Error, "incompatible definition"):
            with self.connection:
                apply_vehicle_observation_migration(self.connection)
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid = 'vehicle_positions'::regclass AND conname = 'uq_vehicle_timestamp'")
            self.assertEqual(cursor.fetchone()[0], "UNIQUE (vehicle_timestamp)")

    def test_deferrable_unique_constraint_is_rejected(self):
        with self.connection.cursor() as cursor:
            cursor.execute("ALTER TABLE vehicle_positions ADD CONSTRAINT uq_vehicle_timestamp UNIQUE (vehicle_id, vehicle_timestamp) DEFERRABLE")
        self.connection.commit()
        with self.assertRaisesRegex(psycopg2.Error, "incompatible definition"):
            with self.connection:
                apply_vehicle_observation_migration(self.connection)

    def test_fresh_schema_and_migration_are_compatible(self):
        with self.connection.cursor() as cursor:
            ddl = (MIGRATION_FILE.parents[1] / "ddl/create_realtime_tables.sql").read_text()
            cursor.execute(ddl)
        with self.connection:
            apply_vehicle_observation_migration(self.connection)
        self.assertEqual(self.rows(), [])

    def test_existing_loader_skips_repeated_snapshot(self):
        with self.connection:
            apply_vehicle_observation_migration(self.connection)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "vehicle_positions.csv").write_text(
                "entity_id,trip_id,route_id,vehicle_id,vehicle_label,latitude,longitude,bearing,speed,vehicle_timestamp,vehicle_datetime,ingestion_file\n"
                "entity-A,trip-A,route-A,bus-A,Bus A,-34.9,138.6,90,10,1700000000,2023-11-14 22:13:20,sample.pb\n"
            )
            with patch.object(loader, "SILVER_REALTIME_DIR", path):
                for _ in range(2):
                    with self.connection:
                        loader.load_vehicle_positions(self.connection)
                    self.assertEqual(len(self.rows()), 1)

    def test_migration_changes_roll_back_with_caller_transaction(self):
        self.seed([("bus-A", 1700000000)])
        before = self.rows()
        with self.assertRaisesRegex(RuntimeError, "simulated failure"):
            with self.connection:
                apply_vehicle_observation_migration(self.connection)
                raise RuntimeError("simulated failure")
        self.assertEqual(before, self.rows())
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM pg_constraint WHERE conrelid = 'vehicle_positions'::regclass AND conname = 'uq_vehicle_timestamp'")
            self.assertEqual(cursor.fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
