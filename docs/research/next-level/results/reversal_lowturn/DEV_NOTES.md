# reversal_lowturn: development notes (2011-01-03 to 2018-12-31; counts neither for nor against)

**Built.** `scripts/nl/tests_reversal_lowturn/` (rule, data, report, run_dev, run_locked, run_replication,
9 tests), `config/research/reversal_lowturn.yaml`. Numbers: `result.json`, `data_check.json`, `probes.json`;
daily paths in `data/store/nl_results/reversal_lowturn/`. 21 registry rows.

**Data check.** Universe 307 / 368 / 452 names a month (min/median/max), as pre-registered. Median a month:
28 peers without a share count, 1 outside the turnover screen, 14 without a CIK, 92 on the sector
fallback. Members with a price: 82% (2011) to 99% (2018). Probe ok, 7 signals.

**Headline.** Excess Sharpe 0.75 (0.21 to 1.34), 10.6% a year (9.6% at 10 bp); equal weight of the same quiet
stocks 0.86, 11.7%. Rank correlation 0.008 (t 0.9); plain reversal R ranks better than S (difference -0.029,
t -2.0).

**Readings of ambiguities.**
1. The sector group also needs 5 members of P, else all of P (never needed).
2. The 60-session median needs all 60 values, after R1.
3. R1-carried closes and dollar volume feed signal and eligibility; turnover averages reported volume only.
4. Delisted-set split factor: split rows, the join's repaired jumps and R2.
5. CIK: tickers with `.` or `/` written `-`; labels plus file name; ties by smallest CIK. The rule as written
   uses spans up to 400 days after t and whole-file observation counts: a mild identity look-ahead the probe
   cannot test.
6. Share count: values above zero, one per filing day (latest end). Events: first acceptance of a day.
7. Forward returns: -30% for a series ending inside the month; ended names leave months 2 and 3.
8. Plain and control hold as many names as the cell's book (one run per cell).
9. Bar and confirmatory p use the low-turnover equal weight as benchmark; DSR trials 2 and 42.
10. Replication readings are gross of cost.

**For the reader** (commit the folder and yaml first; the read refuses otherwise). From the worktree root:

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=c698f2c64ba7dfc401355147d2e57a7965d82084dd30fe832cd86f505fb4a117
D=scripts/nl/tests_reversal_lowturn
$PY $D/run_locked.py --reader "<name>" --hash $H --check      # then without --check
$PY $D/run_replication.py --reader "<name>" --hash $H --set french_big_losers --check
$PY $D/run_replication.py --reader "<name>" --hash $H --set french_big_losers
$PY $D/run_replication.py --reader "<name>" --hash $H --set osap_streversal_losers
```
`--check` of run_locked takes a few minutes (data check, a short probe, made-up run).
