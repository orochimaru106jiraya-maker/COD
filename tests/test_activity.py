import unittest
from datetime import UTC, datetime

from cogs.activity import boundary


class ActivityTests(unittest.TestCase):
    def test_local_reporting(self):
        now = datetime(2026, 12, 1, 4, tzinfo=UTC)
        self.assertEqual(boundary("monthly", "Asia/Kolkata", now), "2026-11-30T18:30")
        self.assertEqual(boundary("weekly", "Asia/Kolkata", now), "2026-11-29T18:30")
