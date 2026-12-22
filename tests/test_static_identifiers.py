"""Task 111: demonstrate why identifiers must survive CSV parsing unchanged."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from transit_pipeline.transformation import transform_gtfs_static as static


class StaticIdentifierTests(unittest.TestCase):
    def test_route_identifiers_keep_leading_zeros(self):
        with tempfile.TemporaryDirectory() as directory:
            bronze = Path(directory)
            (bronze / "routes.txt").write_text(
                "route_id,agency_id,route_short_name,route_long_name,route_type\n"
                "001,01,007,Example route,3\n"
                "NA,01,NULL,Another route,3\n"
            )
            with patch.object(static, "BRONZE_GTFS_DIR", bronze):
                routes = static.transform_routes()

        self.assertEqual(routes.iloc[0]["route_id"], "001")
        self.assertEqual(routes.iloc[0]["agency_id"], "01")
        self.assertEqual(routes.iloc[0]["route_short_name"], "007")
        self.assertEqual(routes.iloc[0]["route_type"], 3)
        self.assertEqual(routes.iloc[1]["route_id"], "NA")
        self.assertEqual(routes.iloc[1]["route_short_name"], "NULL")


if __name__ == "__main__":
    unittest.main()
