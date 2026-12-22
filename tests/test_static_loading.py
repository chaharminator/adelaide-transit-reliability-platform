from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from transit_pipeline.loading import load_silver_to_postgres as loader


class StaticLoadingTests(unittest.TestCase):
    def test_loader_preserves_route_id(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_file = Path(directory) / "routes.csv"
            csv_file.write_text("route_id\n001\nNA\n")

            connection = MagicMock()

            with patch.object(loader, "execute_values") as insert:
                loader.load_csv_to_table(
                    connection,
                    csv_file,
                    "routes",
                    ["route_id"],
                )

            records = insert.call_args.args[2]
            self.assertEqual(records[0][0], "001")
            self.assertEqual(records[1][0], "NA")

    def test_loader_converts_missing_values_to_none(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_file = Path(directory) / "routes.csv"
            csv_file.write_text(
                "route_id,route_long_name\n"
                "001,\n"
            )

            connection = MagicMock()

            with patch.object(loader, "execute_values") as insert:
                loader.load_csv_to_table(
                    connection,
                    csv_file,
                    "routes",
                    ["route_id", "route_long_name"],
                )

            records = insert.call_args.args[2]

            self.assertEqual(records[0][0], "001")
            self.assertIsNone(records[0][1])

    def test_loader_preserves_nullable_integers(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_file = Path(directory) / "trips.csv"
            csv_file.write_text(
                "trip_id,direction_id\n"
                "T001,0\n"
                "T002,\n"
            )

            connection = MagicMock()

            with patch.object(loader, "execute_values") as insert:
                loader.load_csv_to_table(
                    connection,
                    csv_file,
                    "trips",
                    ["trip_id", "direction_id"],
                )

            records = insert.call_args.args[2]

            self.assertEqual(records[0][1], 0)
            self.assertIsInstance(records[0][1], int)
            self.assertIsNone(records[1][1])

if __name__ == "__main__":
    unittest.main()
