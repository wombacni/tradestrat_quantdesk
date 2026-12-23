# learned_weights: status of Phase B (development)

Pre-registration frozen: hash 63902e9b406d..., commit 1a345e6. Test folder `scripts/nl/tests_learned_weights/`,
constants `config/research/learned_weights.yaml`. Environment for every command:
`export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`,
`PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`, run from the worktree root.

## Done

- 23 Dec, 15:15: resumed after the usage pause. Nothing was written before the pause. The joined panel is imported
  from `tests_ndx_leaders.stock_join` (ready), the foreign loader from `tests_ndx_leaders.intl_loader`.

## Progress log

- 23 Dec, about 15:20: `config/research/learned_weights.yaml`, `data.py`, `rule.py`, `report.py`,
  `test_learned_weights.py` written; 26 tests on made-up prices pass, ruff clean. No real data read yet.
  Next: `run_dev.py` (step 4). Command once it exists:
  `$PY scripts/nl/tests_learned_weights/run_dev.py` (it runs data check, probe, then the stop statistic first).
- 23 Dec, about 15:22: `run_dev.py` written; started
  `$PY scripts/nl/tests_learned_weights/run_dev.py > /private/tmp/claude-501/s/458681496549/scratchpad/lw_run_dev.log 2>&1`.
  If interrupted: rerun the same command (add `--overwrite` only if `result.json` exists and the run was
  incomplete; registry rows of an incomplete run must then be marked invalid first).
  Next after it: `run_locked.py`, `run_replication.py` (written, tested on made-up data, not run).
- 23 Dec, about 15:26: `run_locked.py`, `run_replication.py` written; 28 tests pass (made-up data only), ruff clean.
  `run_dev.py --check` on the development window: data check ok (210 month ends from 31 Jul 2001, 188 to 478
  eligible names; names from the delisted set eligible in 43 months only, see DEV_NOTES), look-ahead probe ok at
  10 cut dates. No reading made yet, no registry row.
  Next: the development run itself: `$PY scripts/nl/tests_learned_weights/run_dev.py`
  (stop statistic first; `stop_reading.json` is written as soon as it exists). If `result.json` exists the run
  is finished: do not rerun.
- 23 Dec, 15:28: **development run finished: the test STOPPED at the first falsifier** ("learning changes nothing":
  0.985 for the 60-month cell, limit 0.9). `result.json`, `stop_reading.json`, `probes.json`, `DEV_NOTES.md` written;
  3 registry rows without a number. Readings 2 to 6 were NOT computed and must not be: do not rerun `run_dev.py`.
  The locked period and both replication sets stay unread (`run_locked.py` and `run_replication.py` refuse).

## Next

Nothing to run. Hand-back to the lead (done when this line is followed by "handed back"). Open for the lead's ruling:
the stop came from the fallback clause (13 of 14 fits had b0 <= 0), see `DEV_NOTES.md`.

- 23 Dec, 15:40: handed back to the lead.
- 23 Dec, later: the lead accepted the stop. `RESULT.md` (with the section "Second version") and `SITE_ENTRIES.md`
  (knowledge-base entry, audit verdict; no site record, no Method note) written. Nothing left to do for this test.
