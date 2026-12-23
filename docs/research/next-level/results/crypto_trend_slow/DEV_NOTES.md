# crypto_trend_slow: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_crypto_trend_slow/`: `rule.py` (the parent's channel and volatility functions; its book
rewritten for another volatility target, scaled shares and Xetra-only decisions, equal to the parent's with the
defaults), `data.py`, `run_dev.py`, `run_locked.py`, `run_replication.py`, tests. Constants:
`config/research/crypto_trend_slow.yaml`. Look-ahead probe ok for 41 books before any performance. 59 registry rows.
Daily paths: `<store>/nl_results/crypto_trend_slow/`.

**Data check.** Bitstamp BTC 4,121 and ETH 1,964 daily rows, 0 stamp mismatches against hourly bars; BTC 3 days
without a trade. The parent's saved development path is reproduced exactly (gap 0).

**Readings of what the text leaves open.**
1. Development warm-up is the parent's 451 days (the guard would have given all history; the file does not set
   `warmup_days`). Locked period: all history, as for the parent.
2. Falsifier "cost ... in development and in the locked period": met only if true in both; `cost_either_period` is
   reported beside it. Loss: either period. Weekday: both.
3. Equal exposure: k from the mean start-of-day exposure of the two grid averages, known afterwards; the cap on
   min(target / v, 1) stays before scaling.
4. Weekday rows: the state compared is the one at the last decision day.
5. Side reads run the rule only, so that all reads stay at 140 rows (59, 59, 8, 14). The parent's holding figures
   for those sets are in its `locked.json`.
6. Holes of Kraken coins are carried (C4.12); XLM has one of 178 days before 2022.

**Not run.** Locked period, replication set, side reads. `--check` of the replication loaded the 29 coins to
31 Dec 2021 (warm-up only: loader and day stamps, 0 mismatches; no signal or return).

**Commands for the reader** (from the worktree root, after the code is committed):

```
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=83c5752adf4ee2e70241a2f40e92547534b33c7d8c2dc9cc4d36ec3858a2a754
$PY scripts/nl/tests_crypto_trend_slow/run_locked.py "<reader>" $H --check
$PY scripts/nl/tests_crypto_trend_slow/run_locked.py "<reader>" $H
$PY scripts/nl/tests_crypto_trend_slow/run_replication.py "<reader>" $H --check
$PY scripts/nl/tests_crypto_trend_slow/run_replication.py "<reader>" $H
$PY scripts/nl/tests_crypto_trend_slow/run_replication.py "<reader>" $H --side
```

Commit `registry.csv` and `locked_reads.csv` after the reads.
