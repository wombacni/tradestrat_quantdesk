# tech_energy_barbell: reader's status (reader-tech-energy)

Resume file. If `docs/research/next-level/locked_reads.csv` holds a row for `tech_energy_barbell`, that read is
spent: do not read again, use the saved outputs (`locked.json`, `side_after_the_claim.json`, `replication.json` here;
daily paths in `data/store/nl_results/tech_energy_barbell/`).

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=baa1015f0e5ca6c398f8f4eff8a669ecb5aad8913f4e5890ee728bcce959df28
```

## Done

1. **Review (23 Dec, 14:05 UTC): no bug that changes numbers.** Code read against the pre-registration; 22 tests
   pass; both `--check` runs pass. The reader recomputed the development period with plain numpy (no engine, no
   `rule.py`): the 12 cells agree to 2e-17 a day, grid average 0.3059, January 0.3137, SPY 0.2891, the 36 pairs to
   5e-7, the pair's ranks 26 (Sharpe) and 22 (compound return), never-reset gain 0.94 points a year.
   Notes for the result: the bench does not count a lag-0 replication for criterion 6 (the French set is
   pre-registered at lag 0, constant weights, no signal); the tier interval uses 2,000 draws, `result.json` 5,000.

2. **Locked read and side read: DONE, 23 Dec 14:05 UTC, logged in locked_reads.csv. Do not read again.** Outputs
   `locked.json`, `side_after_the_claim.json`. Locked 2019-01-02 to 2026-12-18: grid average 0.818 (0.277 to 1.473),
   January 0.835, SPY 0.721, difference +0.097 (-0.269 to 0.517); rank 2 of 36 by Sharpe, 1 by compound return.

3. **Replication read: DONE, 23 Dec 14:06 UTC, logged. Do not read again.** Output `replication.json`. French
   1926-07 to 1998-11: pair 0.454 (0.228 to 0.760), market 0.436, return difference +1.4 points a year (t 1.65);
   rank 31 of 66 by Sharpe, 17 by compound return.
4. **Verdict files: DONE.** `result_locked.json`, `result_replication.json`, `result_tier.json`, written by
   `$PY scripts/nl/tests_tech_energy_barbell/finish_reader.py` from the saved paths (reads nothing, can be rerun).
   Tier C: criteria 2, 3, 4 fail; falsifier 3 (pair ranks do not carry: Spearman -0.23) is met.

5. **`RESULT.md`: DONE.**
6. **Site record: DONE** (`history/snapshots/local-2026-12-23/tech_energy_barbell/`, with `returns.csv`: the writer's
   disclosure check allows the daily file). Local build `$PY -m quantdesk.pipeline --source synthetic` shows the id in
   `site/data/lab.json` and `site/data/lab/tech_energy_barbell.json`.

7. **Knowledge base: DONE.** Entry `tech_energy_barbell` (group followups), tables rendered. `check` reports no
   problem for this id.
8. **`ruff check`: clean** on `scripts/nl/tests_tech_energy_barbell/`.

The reader's work is finished. Nothing is committed.

## Open for the lead (outside the files the reader may write)

A record in a new run folder is the first of its kind for a bench test, and four repository tests fail because of it
(`pytest -q tests`):

1. `config/audit_verdicts.yaml` has no entry for `tech_energy_barbell` (`test_evidence`, `test_site_records`), and the
   record's summary must carry it as `audit`. After adding the entry: delete the uncommitted folder
   `history/snapshots/local-2026-12-23/tech_energy_barbell/` and run
   `$PY scripts/nl/tests_tech_energy_barbell/finish_reader.py --record` (it copies the entry in; `retire` sets the stage).
2. `site/assets/strategy-notes.js` has no Method note for the id (`test_lab`). Text for it: the rule and the reasons are
   in the pre-registration, the risks in `RESULT.md` under "Review, limits".
3. `scripts/knowledge_base.py`, `expected_ids`: it looks only at the newest run folder. With `local-2026-12-23` the 52
   records of `local-2026-12-22` are no longer required to have an entry and the guard `len(need) >= 60` fails
   (31 now). It should take every id of every run folder.
4. Commit `docs/research/next-level/locked_reads.csv` (two new rows; git is its only backup).

Not caused by this test: eight result folders of running tests have no knowledge-base entry yet, and
`tests/test_cache_identity.py` names `tests_ndx_leaders/rule.py:73` and `tests_same_month_stocks/rule.py:280`.

Site, for the result to be shown well: `quantdesk/lab.py` passes only the standard summary fields, so the tier, the
falsifiers, the pair ranks, the reset gain, the 1926 replication, the January cell and the months after the claim
(all in `summary.json`) do not reach `site/data/lab.json`. The page shows the development Sharpe 0.31 (-0.08 to 0.75),
"no edge", the locked figure 0.82 and the curves. The family `fixed_mix` is new and shows as "Fixed mix".

Bench: `registry.own_trial_sharpes` keeps the latest row of a configuration, so a side read's rows (purpose
robustness, same hypothesis and parameters) replace development figures in the deflated Sharpe (0.80 became 0.42 here).

Disclosure: the writer's check allowed `returns.csv` (no fund reaches 90% of the exposure). It holds the daily return
of a known mix of two funds; with one fund's public prices the other's can be worked out. The rule looks at one
instrument at a time (docs/RESULTS.md says so). If that is too open, write the record with `statistics_only=True`.
