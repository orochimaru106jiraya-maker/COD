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


class AnimationCoverageTests(unittest.IsolatedAsyncioTestCase):
    async def test_offline_art_for_every_fun_and_roleplay_command(self):
        from unittest.mock import AsyncMock, MagicMock, patch

        from cogs.fun import TEXT

        cog = Fun(MagicMock())
        with patch.dict("os.environ", {"GIPHY_API_KEY": ""}):
            for name in [*TEXT, *ACTIONS]:
                for command in (
                    getattr(cog, f"prefix_{name}"),
                    getattr(cog, f"group_{name}"),
                ):
                    with self.subTest(command=command.qualified_name):
                        ctx = MagicMock()
                        ctx.defer = AsyncMock()
                        ctx.author.display_name = "Aurora"

                        async def capture(*, embed, file, name=name):
                            self.assertEqual(file.filename, f"{name}.gif")
                            self.assertEqual(
                                embed.image.url, f"attachment://{name}.gif"
                            )
                            self.assertIn(b"NETSCAPE2.0", file.fp.read())

                        ctx.send = AsyncMock(side_effect=capture)
                        await command.callback(cog, ctx)
                        ctx.send.assert_awaited_once()
