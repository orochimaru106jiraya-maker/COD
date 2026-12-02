import unittest
from types import SimpleNamespace as Obj

from cogs.voice import Voice
from common import manageable


class VoiceTests(unittest.TestCase):
    def test_hierarchy(self):
        actor = Obj(id=4, top_role=5, guild=Obj(owner_id=1, me=Obj(id=2, top_role=6)))
        for ident, pos, result in [
            (1, 1, False),
            (2, 1, False),
            (3, 5, False),
            (3, 1, True),
        ]:
            self.assertEqual(manageable(actor, Obj(id=ident, top_role=pos)), result)

    def test_bulk_registered(self):
        self.assertIn("vcundeafall", {c.name for c in Voice.__cog_commands__})
