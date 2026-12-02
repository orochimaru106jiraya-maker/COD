# Aurora

Aurora is a Discord community bot for voice management, giveaways, games, birthdays, role requests, activity rankings and community utilities. Guild configuration lives in Discord. SQLite stores progress across restarts. Cosmic ki baddie can continue handling anti-raid and anti-nuke protection.

## Run locally

Use Linux and Python 3.11 or newer. The hosted configuration selects Python 3.12.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp -n .env.example .env
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python main.py
```

Set `DISCORD_TOKEN` in the host's private environment settings or your local ignored `.env` before starting the worker. The tests create temporary databases and exercise Discord operations through local test doubles. Run one worker per token. Separate development and production workers need separate bot applications.

| Setting | Purpose |
| --- | --- |
| `DATABASE_PATH` | Writable SQLite file, default `./data/aurora.db`. Use persistent storage on your host. |
| `COMMAND_PREFIX` | Prefix for text commands, default `!`. |
| `DEFAULT_TIMEZONE` | IANA timezone used for reporting, default `Asia/Kolkata`. Birthday and leaderboard setup accept server-specific timezones. |
| `LOG_LEVEL` | Python log level, default `INFO`. |
| `HOSTING_PLATFORM` | Deployment label, default `auto`. Both hosts run the same worker. |
| `PROTECTED_MEMBER_IDS` | Optional comma-separated member IDs excluded from individual and bulk voice actions. |
| `GIPHY_API_KEY` | Enables G-rated GIF and sticker searches. Fun and roleplay commands include bundled animations. Give Aurora Attach Files permission to display them without a provider key. |
| `WEATHER_PROVIDER` | Set to `open-meteo` for city geocoding and current conditions. |
| `TRANSLATE_URL`, `TRANSLATE_API_KEY` | HTTPS LibreTranslate translation endpoint and optional key. Submitted translation text goes to that provider. |

## Start in a server

1. Install Aurora with the bot and application-command scopes. Enable Server Members and Message Content intents. See [Discord installation](docs/discord.md).
2. Run `/help` to browse available commands. Search for a category or command and select a page. Prefix help is delivered by DM.
3. Try `/gtn start` in a game channel, then post guesses. Try `/gstart` to open the giveaway form. Use a short giveaway to check entries and scheduled delivery.
4. Set destinations and permissions for the features your server uses. Run `/birthdaysetup`, `/setup create`, `/logger setup`, `/scores setup`, `/counting channel` and `/confession setup` as appropriate.

[Command reference](docs/commands.md) · [Feature coverage and limits](docs/coverage.md) · [Backup and recovery](docs/recovery.md) · [Railway](docs/railway.md) · [Bot-Hosting.com](docs/bot-hosting.md)

## Project layout

`main.py` owns startup and gateway lifecycle. `cogs/` contains the ten feature modules. `database/manager.py` applies numbered SQL migrations and serializes SQLite transactions. `database/recovery.py` provides operator snapshots and restore. `tests/` covers registration, domain rules, persistence, privacy and restart behavior.
