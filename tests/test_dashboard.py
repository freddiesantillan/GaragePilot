"""Exercise the Flask API against a fresh temporary database per test."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from dashboard import app as web


class DashboardTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        database = patch.object(web, "DB", Path(folder.name) / "test.db")
        database.start()
        self.addCleanup(database.stop)
        self.client = web.app.test_client()

    def act(self, action):
        response = self.client.post(
            "/api/state", json={"action": action},
            headers={"X-GaragePilot": "simulation"},
        )
        self.assertEqual(response.status_code, 200)
        return response.get_json()

    def test_dashboard_loads(self):
        self.assertIn(b"GaragePilot", self.client.get("/").data)

    def test_guest_cannot_open(self):
        result = self.act("guest")
        self.assertFalse(result["opened"])
        self.assertEqual(result["counts"], [1, 0, 1])

    def test_reconnect_after_close(self):
        self.assertTrue(self.act("arrive")["opened"])
        self.act("close")
        duplicate = self.act("arrive")
        self.assertFalse(duplicate["opened"])
        self.assertEqual(duplicate["recent"][0][1], "Duplicate arrival ignored.")
        self.act("leave")
        self.assertTrue(self.act("arrive")["opened"])

    def test_new_client_reads_saved_state(self):
        self.act("open")
        saved = web.app.test_client().get("/api/state").get_json()
        self.assertTrue(saved["opened"])
        self.assertEqual(saved["counts"], [1, 1, 0])

    def test_unknown_action_rejected(self):
        response = self.client.post("/api/state", json={"action": "typo"},
                                    headers={"X-GaragePilot": "simulation"})
        self.assertEqual(response.status_code, 400)
