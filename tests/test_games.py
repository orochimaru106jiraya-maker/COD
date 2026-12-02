import unittest

from cogs.games import Entry, draw


class GameTests(unittest.IsolatedAsyncioTestCase):
    async def test_entry_view(self):
        self.assertTrue(Entry().is_persistent())

    def test_draw(self):
        self.assertEqual(draw([1, 2, 2], 5, [1]), [2])
        self.assertEqual(draw([], 1), [])
