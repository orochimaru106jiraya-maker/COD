import unittest
from types import SimpleNamespace as Obj

from cogs.events import matches


class EventTests(unittest.TestCase):
    def test_matching(self):
        cfg = {
            "trigger": "HELLO",
            "case": False,
            "partial": True,
            "channel": 2,
            "role": None,
        }
        msg = Obj(content="hey hello!", channel=Obj(id=2))
        self.assertTrue(matches(cfg, msg))
        cfg["case"] = True
        self.assertFalse(matches(cfg, msg))
