import os
import tempfile
import unittest
from pathlib import Path

from database import db


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db.DB_PATH = Path(self.temp_dir.name) / "test.db"
        db.init_db()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_request_can_be_claimed_only_once(self):
        request_id = db.create_request(
            "create_github_issue", {"title": "Test issue", "body": ""}, "HIGH"
        )
        first = db.claim_for_execution(request_id)
        second = db.claim_for_execution(request_id)
        self.assertIsNotNone(first)
        self.assertIsNone(second)

    def test_rejected_request_cannot_be_claimed(self):
        request_id = db.create_request(
            "create_github_issue", {"title": "Test issue", "body": ""}, "HIGH"
        )
        self.assertTrue(db.reject_request(request_id))
        self.assertIsNone(db.claim_for_execution(request_id))
        self.assertEqual(db.get_request(request_id)["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
