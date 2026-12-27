# 0010: Backups

Date: 2026-12-27 · Status: Accepted

## Situation

A database copy without the photos is incomplete, because items of type `other` depend on them. Copying all photos every
day wastes space.

## Decision

- The daily job writes a directory per day with a database copy, made with SQLite's backup function and checked, and all
  files as hard links. If links are not possible, files are copied.
- The directory gets its final name only when it is complete.
- The newest 14 are kept, counted and not by age.
- A failed backup is reported in the daily message, next to the reminders.

## Consequences

- A snapshot has the same structure as the data directory. To restore, copy it back.
- Stored files must never be changed in place, or the change reaches the backups. The plugin only adds and deletes files.
- If the job pauses for weeks, the old snapshots stay.
- The snapshots are on the same disk. They do not replace a server backup.
- Deleted items stay in the backups for up to 14 more runs.

## Rejected

- **Compressed archives.** They need the full space every day, and photos hardly shrink.
- **Uploading to another place.** That belongs to the server's backup, not to this plugin.
