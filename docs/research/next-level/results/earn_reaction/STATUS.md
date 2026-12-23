# earn_reaction: status of Phase B (development)

Pre-registration frozen (hash cb4df6582762, commit aa0c92e). Rulings of the lead: see the go message
(volume condition as written, delisted set allowed with `acknowledge_unapproved=True`, OSAP set at lag 1).

- 23 Dec 15:10: nothing written yet. Next: `scripts/nl/tests_earn_reaction/` (data.py, rule.py, report.py,
  run_dev.py, run_locked.py, run_replication.py, test file), `config/research/earn_reaction.yaml`.
- 23 Dec 15:22: written: `config/research/earn_reaction.yaml`, `scripts/nl/tests_earn_reaction/` with
  `data.py`, `rule.py`, `report.py`, `run_dev.py`. The whole path runs on made-up data (probe, books,
  statistics). Nothing run on real prices yet except the build of the reduced panel (counts only).
  Next: `test_earn_reaction.py`, then
  `QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store /Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python scripts/nl/tests_earn_reaction/run_dev.py --probe-only`,
  then the same without `--probe-only` (writes registry rows: only once the tests pass), then
  `run_locked.py`, `run_replication.py` (written, not run), `DEV_NOTES.md`.
- 23 Dec 15:37: `test_earn_reaction.py` (22 tests pass), `run_locked.py`, `run_replication.py` written;
  ruff clean. Look-ahead probe on the reduced development panel passed for all five signal forms
  (`probes.json`). Next (writes about 33 registry rows, run once):
  `QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store /Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python scripts/nl/tests_earn_reaction/run_dev.py`
  then `DEV_NOTES.md` and the hand-back. If `result.json` exists, the run is done: do not run it again.
- 23 Dec 15:51: **development run done** (`result.json`, `probes.json`; 33 registry rows; daily paths, trades
  and event lists in `data/store/nl_results/earn_reaction/`). Do NOT run `run_dev.py` again (it refuses without
  `--overwrite`; a rerun would add registry rows). Next: `DEV_NOTES.md`, a last lint and test run, hand-back.
  `run_locked.py` and `run_replication.py` are for the reader only.
- 23 Dec 16:00: `DEV_NOTES.md` written. Running: the two reader preflights with `--check` (they read nothing);
  log in the scratchpad. Next: hand-back to the lead. Nothing else is open on the developer's side.
- 23 Dec 16:10: both reader preflights (`--check`) pass; 22 tests pass; ruff clean. **Phase B is complete on the
  developer's side and handed back to the lead.** Open for the lead: commit `scripts/nl/tests_earn_reaction/`,
  `config/research/earn_reaction.yaml`, this folder and `registry.csv`; then a reader runs `run_locked.py` and
  `run_replication.py` (commands in `DEV_NOTES.md`). The locked and replication data have not been read.
