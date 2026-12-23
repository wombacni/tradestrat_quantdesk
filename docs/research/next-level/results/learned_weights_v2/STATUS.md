# learned_weights_v2: status of Phase B (development)

Pre-registration frozen: hash 61a1a3c05bd3..., commit f09079c. Parent: `learned_weights` (stopped, no return read).
Test folder `scripts/nl/tests_learned_weights_v2/`, constants `config/research/learned_weights_v2.yaml` (the
unchanged constants stay in `config/research/learned_weights.yaml`). Environment for every command:
`export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`,
`PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`, run from the worktree root.

## Plan (fixed order)

1. Code: `data.py` (fetch with rule R2, data check with the R1 carries and R2 classes), `rule.py` (R1 carry,
   ridge estimator without constraint, books), `report.py`, `run_dev.py`, `run_locked.py`, `run_replication.py`,
   tests on made-up prices. Everything unchanged is imported from `tests_learned_weights` and
   `tests_ndx_leaders.stock_join`.
2. `$PY -m pytest -q scripts/nl/tests_learned_weights_v2` and `ruff check` on the folder.
3. `$PY scripts/nl/tests_learned_weights_v2/run_dev.py --check` (data check, R1 and R2 lists, probe; no reading).
4. `$PY scripts/nl/tests_learned_weights_v2/run_dev.py` (stop statistic first; if it stops, nothing more).
5. `DEV_NOTES.md`, hand-back. `run_locked.py` and `run_replication.py` are NOT run on real data by the developer.

## Progress log

- 23 Dec, Phase B started on the lead's go. Nothing run yet.
- 23 Dec, evening: a second agent took over (the first was stopped by accident). All files of the first agent
  were read against the frozen text and kept (config, `data.py`, `rule.py`, `report.py`, the three runners, tests).
  Fixed: `data.carries` took no bench name (one test failed). Added: a hand-computed estimator case, a test of the
  fit dating and purge, a test that no price after a fit date moves its weights or earlier features and that the
  target starts at the fill close, `report.turnover_block` (reading 5 from the lists, before any book is run), the
  readings printed in the registered order. 29 tests pass, ruff clean. No real data read yet, no registry row.
  Next (step 2 and 3): `$PY scripts/nl/tests_learned_weights_v2/run_dev.py --check`
  (data check with the R1 and R2 lists, then the look-ahead probe; no reading, no registry row).
- 23 Dec, evening: steps 2 and 3 done. `run_dev.py --check` on the development window: data check ok (210 month
  ends, 188 to 484 eligible, delisted-set names eligible in 78 months, up to 41). R1: 447 of 498 hole days inside
  delisted-set series carried, 51 left in 3 series; 29 Nov 2013 (a month end) 32 members ranked on the close
  before; fill day 1 Nov 2018 without a close for 25 members. R2: 8 listed moves; 5 rescaled as 2:1 splits
  (CERN 27 Jun 2011 and 1 Jul 2013, COG 26 Jan 2012, DISCA and DISCK 7 Aug 2014; DISCK at 2.96 times the median
  dollar volume, limit 3); ALXN and COG 15 Aug 2013 were set to zero by the join; RHT +45% on 29 Oct 2018 stays a
  real move. Look-ahead probe ok at 10 cut dates. No reading made, no registry row.
  Next (step 4): `$PY scripts/nl/tests_learned_weights_v2/run_dev.py`
  (stop statistic first, `stop_reading.json` written as soon as it exists; if it stops nothing more is computed;
  if `result.json` exists the run is finished: do not rerun).
- 23 Dec, evening: **steps 4 and 5 done: the development run is finished, the test did NOT stop.** Stop statistic
  (155 months): -0.638 (60-month cell, limit +0.9), -0.719 (240), -0.751 (960). Readings 2 to 6 computed in the
  registered order; `result.json`, `stop_reading.json`, `readings_2_to_5.json`, `probes.json` written; 7 registry
  rows (3 cells purpose dev, 4 comparison rows purpose robustness; no held series ended, so the two delisting rows
  beside were not run). **Do not rerun `run_dev.py`** (`result.json` exists; it refuses without `--overwrite`).
  Next (step 6 and 7): full pytest and ruff once more, `run_locked.py --check` and `run_replication.py --set osap
  --check` with `--reader check --hash 61a1a3c0...` (they read nothing), then `DEV_NOTES.md` and the hand-back.
- 23 Dec, evening: steps 6 and 7 done. `run_locked.py --check` and `run_replication.py --set osap --check` pass
  (nothing read; they warn that the code is not committed yet, which the read itself refuses); `--set foreign
  --check` refuses as intended until `locked.json` exists. `DEV_NOTES.md` written. 29 tests pass, ruff clean.
  Registry: 7 rows; `locked_reads.csv`: none for this test.

## Next

Nothing for the developer. For the lead: commit the code, then a different agent reads the locked period and the
two sets with the commands in `DEV_NOTES.md`. Handed back to the lead.

## Reader (reader-learned-v2), 23 Dec
- Step 1 done: review found no bug. Independent pandas recomputation of the dev rank correlations (all cells, composite, MOM, 155 months) and of the 2009 and 2015 fits agrees to 6 decimals; engine fit on data cut at the fit date identical; 29 tests and `run_dev.py --check` pass.
- Next: `run_locked.py --reader reader-learned-v2 --hash 61a1a3c05bd32115e4c41ce2a33506b69b9daca57638b76155f3c5671c0c0427 --check`, then without `--check`; then run_replication `--set foreign`, `--set osap` (each once; if in locked_reads.csv, use saved outputs).
- Steps 2 to 7 done (23 Dec): locked and both replication sets read (logged in locked_reads.csv; do not read again). Verdict: falsified in the locked period and abroad, Tier C. OSAP long side of RealizedVol corrected (registry rows marked invalid). RESULT.md, result_*.json, replication_*.json, site record, SITE_ENTRIES.md written; ruff clean, 29 tests pass. Nothing left for the reader. For the lead: paste the three SITE_ENTRIES blocks, rerun `finish_reader.py --record` after deleting the record folder, commit.
