import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from dashboard import app as web

class AnalyticsTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        database = Path(self.temp.name) / "test.db"

        db_patch = patch.object(web, "DB", database)
        db_patch.start()
        self.addCleanup(db_patch.stop)

        self.client = web.app.test_client()

        response = self.client.get("/api/state")
        self.assertEqual(response.status_code, 200)

    def test_analytics_reports(self):

        actions = [
            "arrive",
            "arrive",
            "close",
            "guest",
            "leave",
            "open",
            "close"
        ]

        for action in actions:
            response = self.client.post(
                "/api/state",
                json={"action": action},
                headers={"X-GaragePilot": "simulation"}
            )
            self.assertEqual(response.status_code, 200)

        response = self.client.get("/api/analytics")

        self.assertEqual(response.status_code, 200)

        data = response.get_json()

        for report in [
            "summary",
            "daily",
            "hourly",
            "adoption",
            "monthly",
            "duplicates"
        ]:
            self.assertIn(report, data)
            self.assertTrue(data[report])
            print(f"PASS: {report}")

        summary = data["summary"][0]

        self.assertEqual(summary["total_events"], 7)
        self.assertEqual(summary["total_openings"], 2)
        self.assertEqual(summary["automated_openings"], 1)
        self.assertEqual(summary["manual_openings"], 1)
        self.assertEqual(summary["denied_events"], 1)
        self.assertEqual(summary["automation_percentage"], 50.0)

        print("\nAll KPI calculations verified.")

    def test_empty_database(self):
        response = self.client.get("/api/analytics")
        self.assertEqual(response.status_code, 200)

        summary = response.get_json()["summary"][0]

        self.assertEqual(summary["total_events"], 0)
        self.assertIsNone(summary["automation_percentage"])

if __name__ == "__main__":
    unittest.main()
