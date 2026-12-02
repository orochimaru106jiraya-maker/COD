# Feature coverage

Aurora registers every prefix command in the project specification. Discord exposes 206 slash actions under 66 top-level commands. The registry contains 279 prefix paths including groups and alternate names. The interactive help checks the caller's permissions before listing commands.

| Area | Implementation | Operational boundary |
| --- | --- | --- |
| Voice | Individual and bulk kick, mute, deafen, move and pull. Channel locks, privacy and role overwrites. Confirmation for mass member actions, hierarchy checks and per-target logs. | Discord evaluates effective channel permissions. Explicit role or member overwrites can still grant access when @everyone is denied. Unlock and unprivate restore the previous @everyone value saved by Aurora. |
| Giveaways | Creation form, configurable title, channel, role, duration and winner count, persistent entry button, scheduled ending and reroll. Final results edit the original message. | Membership and required role are checked at draw time using the guild member cache. Keep Server Members intent enabled. Deleting the giveaway message prevents publication there. |
| Guess the number | Per-channel games, configurable ranges and hint limits, cooldowns, persisted wins and rankings. | Guesses are integer text messages in the game channel. |
| Fun and roleplay | All requested names, opt-in pride celebrations, fictional joke commands and general-audience reactions. | Weather, translation and media require the configured provider. Text reactions remain available when media is unavailable. |
| Birthdays | Private or public month/day, server timezone, channel, title, body, image, color, opt-in pings, temporary birthday role and test announcements. | Only public records are announced. February 29 matches leap years. The scheduler claims each date before posting to prevent duplicates. A crash or ambiguous delivery during that interval can miss an announcement. |
| Role requests | Persistent panel and requests, prerequisites, manual review, optional automatic approval, cooldowns and named/colorable role creation. | Aurora grants manageable community roles with no guild-wide permissions and checks elevated channel overwrites. Use the server's own moderation system for privileged staff roles. |
| Autoresponders | Exact/partial matching, case control, enable flags, per-trigger cooldowns and role/channel restrictions. | One matching response per human message, in trigger-name order. |
| Logging | Category routes, disabling, repair, member, message, channel, role, voice, server, asset and invite events. Audit entries carry Discord's actor ID when supplied. | Raw edit/delete logs record message IDs without copying private text. Audit entries are separate events, and actor attribution can be absent. |
| Activity | Daily, weekly, monthly and all-time rankings. Voice filters, message cooldowns, channel rankings, score adjustments, excluded IDs, paginated views, daily announcements and a configurable live board. | Voice samples cover observed connected time. Disconnect clears sessions, so downtime earns no credit. The last partial minute before an abrupt crash may be lost. |
| Invites | Live use counts for visible active invites and moderator-verified invite relationships using `/scores attribute`. | The member-join event omits the invite code. Expired invites and exact automatic member-to-inviter attribution are unavailable. |
| Backups | Owner-scoped create, list, preview, transfer, export, import, verification and additive recovery with confirmation. Full SQLite snapshot and restore are available to the host operator. | Discord configuration coverage and rollback details are in the recovery guide. Original message IDs, members and integrations cannot be recreated from a configuration snapshot. |
| Counting | Serialized sequential counts, alternating users, configurable reset, anti-spam, streaks, achievements, optional milestone role and rankings. | Global rankings show contribution totals without identifying members across servers. |
| Ignore | Parent commands, channels, users and role/user bypasses. Recovery access to ignore settings for administrators. | Core permissions still apply to bypass users. |
| Void | Private text archive, confirmation before source deletion, item history and restored copies. | Copies are bot-authored. Attachments, stickers, polls and embeds are excluded. Discord controls message authorship, timestamps and IDs. |
| To-do | Personal tasks with IDs, pagination, removal and confirmed clearing. | Slash replies are ephemeral. Prefix results use DMs, which require the member to allow them. |
| Confessions | Private submission modal, persistent panels, configurable publication, staff approval, reporting, cooldowns and moderation history. | Public posts omit author identity. Rate-limit records expire separately. Review-channel messages follow Discord's retention; restrict that channel to staff. An ambiguous publication is held for inspection to avoid double-posting. |

## Verification

The clean Python 3.12 install passed 24 offline tests. Dependency verification, Ruff checks and command-registry validation also passed. Live Discord, third-party provider requests and hosting-provider deployments remain unverified.

Run `python -m unittest discover -s tests -v` from the repository root. The suite uses actual SQLite files, migrations, transactions, discord.py cogs and command parsing. It substitutes local Discord objects for gateway and HTTP traffic. It covers registration bounds, prefix dispatch, permission checks, ignored aliases, rollback, restart, entry deduplication, eligibility, winner publication retries, timezone boundaries, duplicate birthday prevention, counting turns, activity ranking, backup validation and recovery, persistent views, and confession privacy.

For live acceptance, install the application in a test guild, check its gateway-ready log, run one prefix and one slash command, submit and review a confession, complete a short giveaway across a restart and verify a persistent task after a host redeployment. Optional provider calls and real Discord permission enforcement require the corresponding services.

[Command reference](commands.md) · [Configuration and data recovery](recovery.md)
