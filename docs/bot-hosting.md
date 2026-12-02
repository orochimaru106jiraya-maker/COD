# Deploy Aurora on Bot-Hosting.com

1. Create a Python server with Python 3.11 or newer. Upload the repository contents into its working directory. The entry file is `main.py` at the root.
2. Select `requirements.txt` for dependency installation or run `python -m pip install -r requirements.txt` using the server's Python environment. Set the startup file to `main.py` or set the launch command to `python main.py`, depending on the panel template.
3. Set `DISCORD_TOKEN` in the panel's private environment settings. If the template uses a local `.env`, restrict its access to trusted server operators. Set `HOSTING_PLATFORM=bot-hosting` and point `DATABASE_PATH` at persistent storage under the server directory, such as `./data/aurora.db`.
4. Start one worker. Check the console for `gateway_ready`. Run `/help`, add a task, restart the server and verify that the task persists. Confirm the host's retention policy before reinstalling or migrating the server.
5. Stop this worker before starting another host with the same token. Take an operator snapshot and download it before replacing the server files.

[Discord installation](discord.md) · [Backup procedures](recovery.md)
