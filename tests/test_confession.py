import unittest

from cogs.confession import Published, Review, SubmitPanel, public_card


class PrivacyTests(unittest.IsolatedAsyncioTestCase):
    async def test_public_payload(self):
        obj = public_card(2, "I love hiking", 123).to_dict()
        self.assertNotIn("author", obj)
        self.assertEqual(obj["description"], "I love hiking")
        self.assertEqual(obj["title"], "Community confession #2")
        self.assertTrue(
            all(v().is_persistent() for v in (SubmitPanel, Review, Published))
        )
