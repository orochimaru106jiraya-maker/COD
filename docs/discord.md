# Discord setup

1. In the Discord Developer Portal, create an application named Aurora and open its Bot settings. Store its bot token in your host's private `DISCORD_TOKEN` setting. Invite the application to a test server you manage.
2. Enable **Server Members Intent** and **Message Content Intent**. Member lookup, role eligibility, prefix commands, autoresponses, counting and text guesses depend on these. Voice activity uses the standard Guild Voice States intent.
3. On the Installation page, enable guild installation and choose `bot` and `applications.commands`. Use the installation link to add Aurora.
4. Allow members to use application commands in the selected channels. Place Aurora's highest role above the roles and members it should manage.

| Feature | Bot permissions |
| --- | --- |
| Commands, announcements, panels and games | View Channel, Send Messages, Embed Links and Read Message History. Allow Send Messages in Threads when using threads. |
| Backup download | Attach Files |
| Voice moderation | Move Members, Mute Members, Deafen Members and Connect in relevant voice channels |
| Role requests, birthday rewards, counting rewards and voice overwrites | Manage Roles and appropriate role hierarchy |
| Configuration recovery | Manage Channels and Manage Roles |
| Void archive | Manage Messages in the source and view, history, send and embed access in both channels |
| Audit actor records | View Audit Log |
| Invitation use totals | Manage Server for reading guild invites. Invite events also depend on channel access and Discord permissions. |

Start the worker and look for `gateway_ready` in its log. Global commands are registered during login and Discord clients can take time to show changes. Use `!help` to check the prefix path independently.

Slash inputs and modals are preferable for personal details. Prefix arguments are ordinary channel messages even when Aurora replies by DM. Public-facing anonymous confession messages omit the submitter. The Discord interaction and host are still part of the trust boundary. Keep the staff review channel visible only to the intended reviewers.
