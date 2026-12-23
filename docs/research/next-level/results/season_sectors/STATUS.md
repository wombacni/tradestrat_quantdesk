# season_sectors: status of Phase B (for whoever picks it up)

Environment for every command:
`cd` to the worktree, `export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`,
`PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`.

## Done (developer's part is complete)
- Code in `scripts/nl/tests_season_sectors/`, constants in `config/research/season_sectors.yaml`.
  `$PY -m pytest -q scripts/nl/tests_season_sectors`: 21 passed; `ruff check scripts/nl/tests_season_sectors`: clean.
- Development run: `result.json`, `probes.json` (27 books ok), 54 registry rows (27 distinct, run twice, same numbers).
- `DEV_NOTES.md` written. `run_locked.py --check` and `run_replication.py --set <name> --check` pass for all
  three sets; nothing of the locked period or of a replication set has been read.

## Next (not the developer's)
1. The lead commits the code, the results folder and `registry.csv`.
2. A reader who did not develop the rule runs the commands in `DEV_NOTES.md`, first with `--check`.
3. Knowledge-base entry `season_sectors` (`docs/research/knowledge_base.yaml`, then
   `$PY scripts/knowledge_base.py render`): `tests/test_knowledge_base.py` fails until the results folder has one.
4. Independent re-implementation from the pre-registration text.

## Reader (reader-season-sectors, 23 Dec 2026)
1. Review done: 21 tests, ruff, four --check runs ok; own rebuild of the four dev cells matches (corr 1.0). No bug.
2. Locked read and the three replication reads done (locked_reads.csv): do NOT read again; use locked.json,
   replication_*.json and data/store/nl_results/season_sectors/.
Next: verdict with `$PY scripts/nl/tests_season_sectors/finish_reader.py` (to be written), then RESULT.md,
record, SITE_ENTRIES.md.
3. Verdict done (`finish_reader.py --record`): Tier C, falsifiers 1 and 3 met. result_locked/replication/tier.json.
4. RESULT.md written. 5. Record in history/snapshots/local-2026-12-23/season_sectors/. 6. SITE_ENTRIES.md written.
7. ruff clean. Reader's work is complete. Left for the lead: paste SITE_ENTRIES.md blocks (the knowledge-base test
fails until then), rewrite the record after the audit verdict, commit.
