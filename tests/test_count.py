import unittest

import test_core

from cogs.utility import record_count


class CountTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = test_core.StoreTests.asyncSetUp
    asyncTearDown = test_core.StoreTests.asyncTearDown

    async def test_turns(self):
        self.assertEqual(await record_count(self.db, 1, 2, 1, False), (True, 2))
        self.assertEqual(await record_count(self.db, 1, 2, 2, False), (False, 2))
        self.assertEqual(await record_count(self.db, 1, 3, 2, False), (True, 3))
        self.assertEqual(await record_count(self.db, 1, 2, 9, True), (False, 1))
