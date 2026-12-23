# reversal_open_funds: development notes

**Built.** `scripts/nl/tests_reversal_open_funds/` (`rule.py`, `data.py`, `report.py`, `run_dev.py`, `run_locked.py`,
`run_replication.py`, `synthetic.py`, 13 tests), `config/research/reversal_open_funds.yaml`. Fills by
`bench.events`; a second, vectorised copy of the book (used for the random placements) reproduces its daily returns to
4e-16. Look-ahead probe ok. Locked and replication data not read.

**Data check** (`data_check.json`): no missing bar, no open outside high-low, no zero-volume day in 2008-2021. Opens
equal to the previous close: 0.8% to 3.3% a year. Against the first minute bar from 2016: median gap 0.0 bp (SPY),
1.1 bp (QQQ); 99th percentile 18 and 9 bp. The other 22 funds' opens are unverified.

**How ambiguities were read.**
1. "Book's mean exposure": mean start-of-day exposure over all days, idle days included; one equal weight per cell,
   then averaged.
2. Each window starts flat: orders only from decisions on its first session or later.
3. Caps as the bench applies them: lowest IBS first; a refusal by gross can occur below 12 positions after drift.
4. Row 5 is one run (the exit level plays no part). Its exposure shows 0 because positions never cross a night.
5. Row 6 moves entries and sales; it reads the open before choosing the fill, so it is a diagnostic only.
6. Equal weight and SPY-at-beta: set at each month's last close, filled at the next close.
7. Random placements keep each fund's run lengths, with random gaps and random priority, same caps.
8. Deflated Sharpe: spread from the parents' corrected `trials.json` plus this test's rows; count 74 + 16.
9. Replication calendar: SPY's sessions.
10. Falsifier 2 is judged at the exposure frozen in development; the own-exposure figure is shown beside it.

**Worth knowing.** About a quarter of signals are refused by the caps (position cap mostly). Countries earn 2 to 4 bp
a trade, below their cost margin at double cost. The double-cost Sharpe is 0.07.

**Commands for the reader** (after the code is committed; run `--check` first):

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=0aa39fba8d5fce7549b98d8b2ec4a74c738a87e608ed5cc7e308cee36e215b44
$PY scripts/nl/tests_reversal_open_funds/run_locked.py --reader "<name>" --hash $H --check
$PY scripts/nl/tests_reversal_open_funds/run_locked.py --reader "<name>" --hash $H
$PY scripts/nl/tests_reversal_open_funds/run_replication.py --reader "<name>" --hash $H --check
$PY scripts/nl/tests_reversal_open_funds/run_replication.py --reader "<name>" --hash $H
```
