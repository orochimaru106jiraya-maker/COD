# Backup and recovery

## Full application database

An operator snapshot includes personal tasks, birthdays, role requests, queued confessions, archive copies and activity records. Restrict access to the resulting file. The SQLite backup API includes committed WAL changes and verifies database integrity.

```sh
python -m database.recovery snapshot ./data/aurora.db ./data/aurora-snapshot.sqlite
```

Use a fresh destination filename for every snapshot. Move a copy to protected storage outside the host. Before restoring, stop the worker and verify that source and destination point to the intended files.

```sh
python -m database.recovery restore ./data/aurora-snapshot.sqlite ./data/aurora.db
```

Restore checks the source, obtains the same local database lock used by the worker and takes a pre-restore snapshot of an existing destination. Its name ends in `.pre-restore`. Move that file to protected storage before a subsequent restore. Restart the worker to apply any pending migrations. A file lock coordinates processes sharing that database on one host. Operators must still coordinate token use between hosts.

## Discord configuration snapshots

The **server owner** can run `/backup create`, inspect it with `/backup info`, check it with `/backup verify` and download JSON privately with `/backup export`. Import validates the version, object counts, types, size and SHA-256 checksum. A checksum detects accidental changes. Import files only from trusted owners. Transfer requires ownership of both guilds.

Use `/backup preview` before `/backup load`. Load presents a confirmation, takes a pre-restore configuration snapshot, creates missing manageable roles and supported channels, and reapplies supported Aurora settings. It records new Discord IDs for later retries. Creation skips a channel when a required parent or permission target cannot be resolved. Discord API operations are individual requests. If recovery is interrupted, review the audit log and preview again before retrying. A crash precisely between a Discord creation and its local checkpoint can require manual reconciliation.

Snapshots include role names, colors, permissions, hoist and mention settings, text and voice channels, categories, parent references and applicable overwrites. Portable Aurora settings cover birthday presentation, voice access mode, counting configuration and log routes. Full application state is covered by the operator snapshot above. Discord recovery is additive. Existing channel or role edits, exact role positions, thread histories, messages, members, integrations and managed roles are outside its scope. For rollback, use the audit log to identify newly created objects and review them before manual removal.
