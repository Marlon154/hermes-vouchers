# Decisions

One file per decision: the situation, what was decided, what follows from it, and what was rejected. Decisions are not
rewritten. If one changes, add a new file and set the old one's status to "Replaced by NNNN".

| | Decision |
|---|---|
| [0001](0001-new-plugin-for-the-webapp.md) | Write a new plugin for the Webapp instead of the old dashboard |
| [0002](0002-stable-plugin-interface.md) | Use Hermes' stable plugin interface and require Hermes 1.0.0 |
| [0003](0003-one-barcode-library.md) | Read and draw barcodes with zxing-cpp only |
| [0004](0004-draw-only-exact-barcodes.md) | Redraw a barcode only if the result is identical |
| [0005](0005-decode-camera-frames-on-the-server.md) | Decode camera frames on the server |
| [0006](0006-offline-copy.md) | Offline copy per device, opt-in, 7 days |
| [0007](0007-data-model.md) | SQLite, codes as text, money as cents, computed balances |
| [0008](0008-masking-and-pins.md) | Mask codes in lists, reveal PINs one at a time |
| [0009](0009-reminders.md) | One daily reminder message without a language model |
| [0010](0010-backups.md) | Daily snapshots with hard-linked files, keep 14 |
| [0011](0011-agent-asks-before-saving.md) | The agent asks before saving and cannot delete |
| [0012](0012-api-returns-json-only.md) | The API returns JSON only, also for files |
| [0013](0013-scope.md) | What is left out |
| [0014](0014-versions-and-releases.md) | Semantic versions, one tag per release, `main` always usable |

New files use this form:

```markdown
# NNNN: Title

Date: YYYY-MM-DD · Status: Accepted

## Situation
## Decision
## Consequences
## Rejected
```
