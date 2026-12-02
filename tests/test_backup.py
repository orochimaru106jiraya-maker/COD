import unittest

from discord.ext.commands import BadArgument

from cogs.backup import digest, validate


class BackupTests(unittest.TestCase):
    def test_checksum_schema(self):
        data = {"version": 1, "guild": 3, "roles": [], "channels": [], "settings": {}}
        self.assertEqual(validate(data), data)
        old = digest(data)
        data["settings"]["token"] = "invalid"
        self.assertNotEqual(digest(data), old)
        with self.assertRaises(BadArgument):
            validate(data)
