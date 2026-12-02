import unittest
from datetime import UTC, datetime

from cogs.community import RolePanel, local_day


class BirthdayTests(unittest.IsolatedAsyncioTestCase):
    async def test_midnight(self):
        instant = datetime(2026, 2, 1, 20, tzinfo=UTC)
        self.assertEqual(str(local_day("Asia/Kolkata", instant)), "2026-02-02")
        self.assertTrue(RolePanel().is_persistent())
