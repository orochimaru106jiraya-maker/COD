import unittest

from cogs.fun import ACTIONS, Fun


class FunTests(unittest.TestCase):
    def test_prefix_and_slash(self):
        names = {c.qualified_name for c in Fun.__cog_commands__}
        for n in ACTIONS:
            self.assertIn(n, names)
            self.assertTrue("reaction " + n in names or "emote " + n in names)
