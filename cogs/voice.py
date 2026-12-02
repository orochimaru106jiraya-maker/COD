import discord
from discord.ext import commands

from common import Cog, cog_method, confirmed, log, need, say, target_ok


def channel_access(ctx, channel, permission):
    for actor in (ctx.author, ctx.guild.me):
        need(
            getattr(channel.permissions_for(actor), permission),
            f"{permission} is required in {channel.name}.",
        )


def action(name, permission, change, mass=False, move=False, pull=False):
    async def apply(self, ctx, source, members, destination):
        need(source, "Join or select a voice channel first.")
        channel_access(ctx, source, permission)
        if destination:
            channel_access(ctx, destination, permission)
            channel_access(ctx, destination, "connect")
        if mass and not await confirmed(
            ctx, f"Apply {name} to eligible members of {source.name}?"
        ):
            return
        channel_access(ctx, source, permission)
        if destination:
            channel_access(ctx, destination, permission)
            channel_access(ctx, destination, "connect")
        done = skipped = 0
        for m in members:
            if (
                not target_ok(ctx.author, m, self.bot)
                or not m.voice
                or m.voice.channel != source
            ):
                skipped += 1
                continue
            try:
                if move or pull or change is None:
                    await m.move_to(destination, reason=f"{name} by {ctx.author.id}")
                else:
                    await m.edit(**change, reason=f"{name} by {ctx.author.id}")
                done += 1
                log.info(
                    "voice=%s guild=%s actor=%s member=%s source=%s destination=%s",
                    name,
                    ctx.guild.id,
                    ctx.author.id,
                    m.id,
                    source.id,
                    getattr(destination, "id", None),
                )
            except discord.HTTPException:
                skipped += 1
        await say(ctx, f"Updated {done} members. Skipped or unavailable: {skipped}.")

    if mass and pull:

        async def invoke(self, ctx, source: discord.VoiceChannel):
            dest = ctx.author.voice and ctx.author.voice.channel
            need(dest and dest != source, "Join a different destination channel.")
            await apply(self, ctx, source, list(source.members), dest)
    elif mass and move:

        async def invoke(
            self, ctx, source: discord.VoiceChannel, destination: discord.VoiceChannel
        ):
            await apply(self, ctx, source, list(source.members), destination)
    elif mass:

        async def invoke(self, ctx, source: discord.VoiceChannel):
            await apply(self, ctx, source, list(source.members), None)
    elif move:

        async def invoke(
            self, ctx, member: discord.Member, destination: discord.VoiceChannel
        ):
            await apply(
                self, ctx, member.voice and member.voice.channel, [member], destination
            )
    else:

        async def invoke(self, ctx, member: discord.Member):
            dest = ctx.author.voice and ctx.author.voice.channel if pull else None
            need(not pull or dest, "Join a destination channel first.")
            await apply(
                self, ctx, member.voice and member.voice.channel, [member], dest
            )

    invoke.__doc__ = f"Apply {name} to {'eligible channel members after confirmation' if mass else 'one connected member'}."
    cog_method("Voice." + name)(invoke)
    return commands.hybrid_command(name=name)(
        commands.has_guild_permissions(**{permission: True})(invoke)
    )


def visibility(name, flag, value):
    async def invoke(self, ctx, channel: discord.VoiceChannel):
        channel_access(ctx, channel, "manage_roles")
        key = f"voice:{channel.id}:{flag}"
        overwrite = channel.overwrites_for(ctx.guild.default_role)
        if value is False:
            if await self.db.get(ctx.guild.id, key) is None:
                await self.db.set(ctx.guild.id, key, {"old": getattr(overwrite, flag)})
            setattr(overwrite, flag, False)
        else:
            saved = await self.db.get(ctx.guild.id, key)
            need(saved is not None, "Aurora has no previous overwrite to restore.")
            setattr(overwrite, flag, saved["old"])
        await channel.set_permissions(
            ctx.guild.default_role,
            overwrite=overwrite if not overwrite.is_empty() else None,
            reason=f"{name} by {ctx.author.id}",
        )
        if value:
            await self.db.set(ctx.guild.id, key, None)
        await say(ctx, f"Updated {flag} for @everyone in {channel.mention}.")

    cog_method("Voice." + name)(invoke)
    return commands.hybrid_command(
        name=name, description=f"Change or restore {flag} on a voice channel."
    )(commands.has_guild_permissions(manage_roles=True)(invoke))


class Voice(Cog):
    for stem, perm, fields in [
        ("kick", "move_members", None),
        ("mute", "mute_members", {"mute": True}),
        ("unmute", "mute_members", {"mute": False}),
        ("deafen", "deafen_members", {"deafen": True}),
        ("undeafen", "deafen_members", {"deafen": False}),
        ("move", "move_members", None),
        ("pull", "move_members", None),
    ]:
        for mass in (False, True):
            name = "vc" + stem + ("all" if mass else "")
            if name == "vcundeafenall":
                name = "vcundeafall"
            locals()[name] = action(
                name, perm, fields, mass, stem == "move", stem == "pull"
            )
    vclock = visibility("vclock", "connect", False)
    vcunlock = visibility("vcunlock", "connect", True)
    vcprivate = visibility("vcprivate", "view_channel", False)
    vcunprivate = visibility("vcunprivate", "view_channel", True)

    @commands.hybrid_group(fallback="show", invoke_without_command=True)
    @commands.has_guild_permissions(manage_roles=True)
    async def vcrole(self, ctx):
        """Show the default voice role access mode."""
        await say(ctx, await self.db.get(ctx.guild.id, "vc_mode", "connect"))

    @vcrole.command()
    @commands.has_guild_permissions(manage_roles=True)
    async def config(self, ctx, mode: str):
        """Set default grants to connect or view_connect."""
        need(mode in ("connect", "view_connect"), "Choose connect or view_connect.")
        await self.db.set(ctx.guild.id, "vc_mode", mode)
        await say(ctx, "Saved the default role access mode.")

    async def role_access(self, ctx, channel, role, grant):
        channel_access(ctx, channel, "manage_roles")
        need(
            not role.is_default()
            and not role.managed
            and role < ctx.guild.me.top_role
            and (ctx.author == ctx.guild.owner or role < ctx.author.top_role),
            "Choose a manageable role.",
        )
        overwrite = channel.overwrites_for(role)
        overwrite.connect = True if grant else None
        if not grant or await self.db.get(ctx.guild.id, "vc_mode") == "view_connect":
            overwrite.view_channel = True if grant else None
        await channel.set_permissions(
            role,
            overwrite=overwrite if not overwrite.is_empty() else None,
            reason=f"Voice access by {ctx.author.id}",
        )
        await say(ctx, f"Updated access for {role.name} in {channel.name}.")

    @vcrole.command()
    @commands.has_guild_permissions(manage_roles=True)
    async def add(self, ctx, channel: discord.VoiceChannel, role: discord.Role):
        """Grant configured voice access to a role."""
        await self.role_access(ctx, channel, role, True)

    @vcrole.command()
    @commands.has_guild_permissions(manage_roles=True)
    async def remove(self, ctx, channel: discord.VoiceChannel, role: discord.Role):
        """Clear a role's explicit connect and view permissions."""
        await self.role_access(ctx, channel, role, False)


async def setup(bot):
    await bot.add_cog(Voice(bot))
