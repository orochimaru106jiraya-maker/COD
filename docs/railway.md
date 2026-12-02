# Deploy Aurora on Railway

1. Create a service from this repository. Use the repository root as the service root. Python dependencies are in `requirements.txt`. The included `railway.json` starts `python main.py`.
2. Attach a persistent volume mounted at `/data`. Set `DATABASE_PATH=/data/aurora.db`, `HOSTING_PLATFORM=railway` and the private `DISCORD_TOKEN` service variable. Choose a timezone and command prefix if needed.
3. Run one replica. Stop any other service using the same bot token. Aurora uses Discord's outbound gateway connection and needs no HTTP port or public domain.
4. Deploy. Inspect the logs for a successful gateway connection, use `/help`, add a task with `/todo add`, then redeploy and verify it with `/todo list`. A missing task after redeployment warrants checking the volume mount and database path.
5. Take an operator snapshot before updating the application or its schema. Keep a copy outside the service volume.

[Discord installation](discord.md) · [Backup procedures](recovery.md)
