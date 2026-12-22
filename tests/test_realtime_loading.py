from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from transit_pipeline.loading import load_realtime_to_postgres as loader


class RealtimeLoadingTests(unittest.TestCase):
    def test_loader_preserves_identifiers(self):
        with tempfile.TemporaryDirectory() as directory:
            silver = Path(directory)
            csv_file = silver / "vehicle_positions.csv"

            csv_file.write_text(
                "entity_id,trip_id,route_id,vehicle_id,vehicle_label,"
                "latitude,longitude,bearing,speed,vehicle_timestamp,"
                "vehicle_datetime,ingestion_file\n"
                "0001,0002,003,0042,007,"
                "-34.9,138.6,90,0,1700000000,"
                "2023-11-14T22:13:20Z,sample.pb\n"
            )

            connection = MagicMock()

            with (
                patch.object(loader, "SILVER_REALTIME_DIR", silver),
                patch.object(
                    loader,
                    "execute_values",
                    return_value=[(1,)],
                ) as insert,
            ):
                loader.load_vehicle_positions(connection)

            records = insert.call_args.args[2]

            self.assertEqual(
                records[0][:5],
                ("0001", "0002", "003", "0042", "007"),
            )

    def test_loader_distinguishes_missing_speed_from_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            silver = Path(directory)
            csv_file = silver / "vehicle_positions.csv"

            csv_file.write_text(
                "entity_id,trip_id,route_id,vehicle_id,vehicle_label,"
                "latitude,longitude,bearing,speed,vehicle_timestamp,"
                "vehicle_datetime,ingestion_file\n"
                "e1,t1,r1,v1,NULL,-34.9,138.6,,,1700000000,"
                "2023-11-14T22:13:20Z,sample.pb\n"
                "e2,t2,r1,v2,Bus B,-34.9,138.6,0,0,1700000001,"
                "2023-11-14T22:13:21Z,sample.pb\n"
            )

            connection = MagicMock()

            with (
                patch.object(loader, "SILVER_REALTIME_DIR", silver),
                patch.object(
                    loader,
                    "execute_values",
                    return_value=[(1,), (2,)],
                ) as insert,
            ):
                loader.load_vehicle_positions(connection)

            records = insert.call_args.args[2]
            self.assertEqual(records[0][4], "NULL")

            self.assertIsNone(records[0][8])
            self.assertEqual(records[1][8], 0)

            self.assertIsNone(records[0][7])
            self.assertEqual(records[1][7], 0)


if __name__ == "__main__":
    unittest.main()
