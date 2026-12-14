import tempfile
import unittest
from pathlib import Path

import db
from structures import RescueRequest, RescueTeam


class DatabasePersistenceTests(unittest.TestCase):
    def setUp(self):
        self.original_db_path = db.DB_PATH
        self.temp_dir = tempfile.TemporaryDirectory()
        db.DB_PATH = Path(self.temp_dir.name) / "test_rescue_data.db"
        db.init_db()

    def tearDown(self):
        db.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_request_round_trip_and_update(self):
        request = RescueRequest(
            req_id="REQ-TEST",
            name="Test request",
            location="Zone A",
            disaster_type="Flood",
            severity="High",
            details="Test details",
            created_at="2026-10-13 10:00:00",
            status="Dispatched",
            assigned_team="Team A",
            dispatched_at="2026-10-13 10:05:00",
            resources_used=["Boat", "Medical Kit"],
        )
        db.save_request(request)

        loaded = db.load_requests()[0]
        self.assertEqual(loaded.req_id, request.req_id)
        self.assertEqual(loaded.status, "Dispatched")
        self.assertEqual(loaded.resources_used, ["Boat", "Medical Kit"])
        self.assertTrue(db.has_existing_data())

        loaded.status = "Completed"
        loaded.history_seq = 1
        db.save_request(loaded)
        reloaded = db.load_requests()[0]
        self.assertEqual(reloaded.status, "Completed")
        self.assertEqual(reloaded.history_seq, 1)
        self.assertEqual(db.next_history_seq(), 2)

    def test_team_and_resource_round_trip(self):
        team = RescueTeam(
            team_id="TEAM-TEST",
            name="Test team",
            team_type="Medical",
            status="Deployed",
            assigned_request="REQ-TEST",
        )
        db.save_team(team)
        db.save_resource("Ambulance", 6, 4)

        self.assertEqual(db.load_teams()[0].assigned_request, "REQ-TEST")
        self.assertEqual(
            db.load_resources()["Ambulance"],
            {"total": 6, "available": 4},
        )

    def test_reset_clears_saved_data(self):
        db.save_request(RescueRequest(
            "REQ-TEST", "Test", "Zone A", "Other", "Low", "", "2026-10-13"
        ))
        db.save_resource("Boat", 4, 4)

        db.reset_all()

        self.assertEqual(db.load_requests(), [])
        self.assertIsNone(db.load_resources())
        self.assertFalse(db.has_existing_data())


if __name__ == "__main__":
    unittest.main()