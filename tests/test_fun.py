import unittest

from cogs.fun import ACTIONS, Fun


class FunTests(unittest.TestCase):
    def test_prefix_and_slash(self):
        names = {c.qualified_name for c in Fun.__cog_commands__}
        for n in ACTIONS:
            self.assertIn(n, names)
            self.assertTrue("reaction " + n in names or "emote " + n in names)


class PunchTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_provider_sends_bundled_gif(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        cog = Fun(MagicMock())
        ctx = MagicMock()
        ctx.defer = AsyncMock()

        async def check_send(*, embed, file):
            self.assertEqual(embed.image.url, "attachment://punch.gif")
            self.assertEqual(file.fp.read(3), b"GIF")

        ctx.send = AsyncMock(side_effect=check_send)
        with patch.dict("os.environ", {"GIPHY_API_KEY": ""}):
            await cog.prefix_punch.callback(cog, ctx)
        ctx.send.assert_awaited_once()
