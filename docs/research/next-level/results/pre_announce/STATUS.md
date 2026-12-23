# pre_announce status
- done: code, tests, probe, data check, development run (result.json, 22 registry rows), DEV_NOTES.md,
  run_locked.py --check and run_replication.py --check passed (nothing read).
- next: lead reviews and commits; then another agent does the two one-time reads.
- command: see "For the reader" in DEV_NOTES.md.

## Reader (reader-sonnet-pre_announce)

- Review before the read: development headline, baseline, readings, expected month and hit rate recomputed with own
  code: equal. Registry rows of a locked and a replication run tried against the engine's check on made-up panels: ok.
- **Locked and replication read once** (`locked.json`, `replication.json`; do NOT read again). Tier C.
  `result_*.json`, `RESULT.md`, `SITE_ENTRIES.md`, record in `history/snapshots/local-2026-12-23/pre_announce/`,
  shared entries written. Nothing committed.
- Open for the lead: the reused-symbol fault of the delisted set (see RESULT.md), also in `earn_reaction`'s loader.
