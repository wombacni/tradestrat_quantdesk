# turnover_continuation: development notes (2011-01-03 to 2018-12-31; counts neither for nor against)

**Built.** `scripts/nl/tests_turnover_continuation/` (6 tests), `config/research/turnover_continuation.yaml`; universe, panel and calendar imported from `reversal_lowturn`. Numbers: `result.json`, `first_reading.json`, `data_check.json`, `probes.json`; daily paths in `data/store/nl_results/turnover_continuation/`. 29 registry rows (a locked run adds 29, replication 1: 59 of the cap of 60).

**Data check.** Universe 307 / 368 / 452 names a month, none without TO1; held (median) 15 and 30 (the text's 19 and 37 are for 2019 on). Probe ok, 9 signals.

**First reading** (95 months). High two fifths -0.005 (t -0.4), low -0.038 (t -2.2), difference +0.033 (t 2.0).

**Headline.** Sharpe 0.53 (-0.10 to 1.19), 9.4% a year (8.3% at 10 bp); equal weight of H 0.53, 9.1% (8.7%). Alpha against H 0.9% (t 0.4). No held series ended, so the delisting variants equal the headline.

**Readings of ambiguities.**
1. The month's U is the parent's U with TO1.
2. 12-1 momentum needs every close from t-252 to t.
3. Value weights: N moved to t's share basis (splits since filing), times raw close.
4. "Information Technology": the filed, SIC-based sector TECH (not GICS; telecom stays), removed before the sort.
5. Forward returns: -30% for a series ending inside the month.
6. Comparisons hold as many names as the cell's book (one run per cell). Industry-relative: parent's IRR, highest in H.
7. Bar and confirmatory p use the H equal weight; DSR 2 trials.
8. Every registry row carries `grid`.

**For the reader** (commit the folder and yaml first; the read refuses otherwise). From the worktree root:

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=67f6c5a0527d83ce79a773e273365aca5732c6033b2c5495f1dcf8033a7b5aba
D=scripts/nl/tests_turnover_continuation
$PY $D/run_locked.py --reader "<name>" --hash $H --check      # then without --check
$PY $D/run_replication.py --reader "<name>" --hash $H --check # then without --check
```
`--check` of run_locked takes several minutes; it passes all 29 rows through the engine's locked grid check.
