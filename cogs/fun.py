import os
import random
from contextlib import closing
from pathlib import Path

import aiohttp
import discord
from discord.ext import commands

from common import Cog, card, cog_method, need, say

REACTION_DIR = Path(__file__).resolve().parents[1] / "assets/reactions"

TEXT = {
    "8ball": [
        "The magic eight-ball says yes.",
        "Ask again after a snack.",
        "The signs point to maybe.",
    ],
    "compliment": [
        "Your curiosity makes the server brighter.",
        "Thanks for making room for other people.",
    ],
    "cute": ["Today's mascot is a sleepy red panda."],
    "dare": [
        "Draw a cat using only three lines.",
        "Invent a friendly greeting from another planet.",
    ],
    "fakeban": ["Fictional joke: a rubber duck bans Monday from the calendar."],
    "hack": ["Fictional joke: the cardboard terminal prints HELLO, POTATO."],
    "horny": ["A brass band plays a very enthusiastic horn solo. 🎺"],
    "howgay": [
        "You chose the rainbow celebration. 🌈 Only you get to describe your identity."
    ],
    "lesbian": ["You chose the pride celebration. 🌈 Your labels are yours to choose."],
    "intelligence": ["Puzzle break: what has keys but opens no locks? A piano."],
    "iplookup": ["Networking trivia: 192.0.2.1 is reserved for documentation."],
    "ship": [
        "Today's fictional pairing: tea and biscuits.",
        "Today's fictional pairing: socks and sandals.",
    ],
    "spank": ["A percussionist taps a tambourine. 🥁"],
    "token": ["Board-game token of the day: a tiny silver penguin."],
    "truth": [
        "Which fictional place would you visit first?",
        "What skill would you like to learn?",
    ],
    "wizz": [
        "Fictional joke: a stage magician turns the server logo into a paper hat."
    ],
}
ACTIONS = [
    "hug",
    "kiss",
    "cuddle",
    "pat",
    "slap",
    "tickle",
    "poke",
    "wave",
    "dance",
    "cry",
    "laugh",
    "smile",
    "blush",
    "wink",
    "thumbsup",
    "clap",
    "bow",
    "salute",
    "facepalm",
    "shrug",
    "sleep",
    "eat",
    "drink",
    "run",
    "kill",
    "bite",
    "highfive",
    "punch",
    "handhold",
    "bonk",
    "stare",
    "pout",
    "bored",
    "shoot",
]
CARTOONS = {
    "kill": "a video-game character respawning",
    "shoot": "a camera taking a photo",
    "punch": "a cartoon boxing glove hitting a cushion",
    "bite": "a cookie taste test",
    "slap": "slapstick comedy",
    "kiss": "a cartoon blowing a kiss",
    "cuddle": "two plush toys",
    "handhold": "a team friendship circle",
    "spank": "a tambourine",
}


async def media(bot, query, sticker=False):
    key = os.getenv("GIPHY_API_KEY")
    if not key:
        return None
    endpoint = "stickers" if sticker else "gifs"
    async with bot.http_client.get(
        f"https://api.giphy.com/v1/{endpoint}/search",
        params={"api_key": key, "q": query[:100], "rating": "g", "limit": 8},
    ) as r:
        r.raise_for_status()
        hits = (await r.json())["data"]
        return random.choice(hits)["images"]["original"]["url"] if hits else None


def text_handler(name):
    async def invoke(self, ctx, *, question: str = ""):
        need(len(question) <= 300, "Keep the prompt under 300 characters.")
        if name in {"howgay", "lesbian"}:
            need(not question, "Use this celebration for yourself without a target.")
        await self.send_animation(ctx, card(name, random.choice(TEXT[name])), name)

    return invoke


def action_handler(name):
    async def invoke(self, ctx, member: discord.Member = None):
        subject = CARTOONS.get(name, name)
        text = (
            f"{ctx.author.display_name} chose the {name} reaction"
            + (f" for {member.display_name}" if member else "")
            + "."
        )
        await self.picture(
            ctx,
            "Cartoon reaction",
            subject + " wholesome cartoon",
            text,
            fallback=name,
        )

    return invoke


def install_pair(namespace, group, name, callback, description):
    def guarded():
        # Separate callback wrappers would share decorator metadata. Attach the cooldown to each command instead.
        return commands.CooldownMapping.from_cooldown(2, 6, commands.BucketType.member)

    cog_method("Fun.play_" + name)(callback)
    cmd = group.command(name=name, description=description)(callback)
    cmd._buckets = guarded()
    namespace["group_" + name] = cmd
    alias = commands.command(name=name, help=description)(callback)
    alias._buckets = guarded()
    namespace["prefix_" + name] = alias


class Fun(Cog):
    @commands.hybrid_group(invoke_without_command=True)
    async def fun(self, ctx):
        """Games, jokes and optional online providers."""
        await say(ctx, "Use help fun to browse commands.")

    @commands.hybrid_group(invoke_without_command=True)
    async def reaction(self, ctx):
        """Send a friendly cartoon reaction."""
        await say(ctx, "Use help reaction to browse actions.")

    @commands.hybrid_group(invoke_without_command=True)
    async def emote(self, ctx):
        """More cartoon expressions and gestures."""
        await say(ctx, "Use help emote to browse actions.")

    for key in TEXT:
        install_pair(
            locals(), fun, key, text_handler(key), "Get a playful " + key + " response."
        )
    for index, key in enumerate(ACTIONS):
        install_pair(
            locals(),
            reaction if index < 20 else emote,
            key,
            action_handler(key),
            "Share a cartoon " + key + " reaction.",
        )

    async def send_animation(self, ctx, embed, name):
        if ctx.channel.permissions_for(ctx.guild.me).attach_files:
            with closing(discord.File(REACTION_DIR / f"{name}.gif")) as file:
                embed.set_image(url=f"attachment://{file.filename}")
                await ctx.send(embed=embed, file=file)
        else:
            embed.set_footer(
                text="Enable Attach Files for Aurora to show this animation."
            )
            await ctx.send(embed=embed)

    async def picture(self, ctx, title, query, text, sticker=False, fallback=None):
        await ctx.defer()
        embed = card(title, text)
        if fallback and ctx.channel.permissions_for(ctx.guild.me).attach_files:
            await self.send_animation(ctx, embed, fallback)
            return
        try:
            url = await media(self.bot, query, sticker)
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError):
            url = None
        if not fallback and query.strip().casefold() in {
            *TEXT,
            *ACTIONS,
            "weather",
            "translate",
        }:
            fallback = query.strip().casefold()
        if url:
            embed.set_image(url=url)
        elif fallback:
            await self.send_animation(ctx, embed, fallback)
            return
        else:
            embed.set_footer(
                text="Media unavailable. Check the provider configuration or try another search."
            )
        await ctx.send(embed=embed)

    @commands.hybrid_command()
    @commands.cooldown(2, 10, commands.BucketType.member)
    async def gif(self, ctx, *, query: str):
        """Search G-rated GIFs with the configured GIPHY key."""
        await self.picture(ctx, "GIF search", query, query)

    @commands.hybrid_command()
    @commands.cooldown(2, 10, commands.BucketType.member)
    async def image(self, ctx, *, query: str):
        """Search for a G-rated sticker image."""
        await self.picture(ctx, "Sticker search", query, query, True)

    @commands.hybrid_command()
    @commands.cooldown(2, 10, commands.BucketType.member)
    async def weather(self, ctx, *, city: str):
        """Look up current temperature and wind by city name."""
        need(
            os.getenv("WEATHER_PROVIDER") == "open-meteo",
            "Weather is unavailable. Configure WEATHER_PROVIDER=open-meteo.",
        )
        await ctx.defer()
        try:
            async with self.bot.http_client.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": city[:100], "count": 1},
            ) as r:
                r.raise_for_status()
                found = (await r.json()).get("results", [])
            need(found, "City not found.")
            place = found[0]
            async with self.bot.http_client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": place["latitude"],
                    "longitude": place["longitude"],
                    "current": "temperature_2m,wind_speed_10m",
                },
            ) as r:
                r.raise_for_status()
                data = (await r.json())["current"]
            await self.send_animation(
                ctx,
                card(
                    place["name"],
                    f"{data['temperature_2m']} °C · wind {data['wind_speed_10m']} km/h · {data['time']} UTC",
                ),
                "weather",
            )
        except (aiohttp.ClientError, TimeoutError, KeyError, ValueError):
            await say(ctx, "Weather provider unavailable.")

    @commands.hybrid_command()
    @commands.cooldown(2, 10, commands.BucketType.member)
    async def translate(self, ctx, language: str, *, text: str):
        """Translate text using the configured LibreTranslate HTTPS endpoint."""
        url = os.getenv("TRANSLATE_URL", "")
        need(
            url.startswith("https://"),
            "Translation is unavailable. Configure TRANSLATE_URL.",
        )
        need(
            0 < len(text) <= 1500 and language.isalpha() and len(language) <= 8,
            "Use a language code and up to 1500 characters.",
        )
        await ctx.defer()
        try:
            async with self.bot.http_client.post(
                url,
                json={
                    "q": text,
                    "source": "auto",
                    "target": language,
                    "api_key": os.getenv("TRANSLATE_API_KEY", ""),
                },
                allow_redirects=False,
            ) as r:
                r.raise_for_status()
                await self.send_animation(
                    ctx,
                    card("Translation", (await r.json())["translatedText"]),
                    "translate",
                )
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError):
            await say(ctx, "Translation provider unavailable or language unsupported.")


async def setup(bot):
    await bot.add_cog(Fun(bot))
