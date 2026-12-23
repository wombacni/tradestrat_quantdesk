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
