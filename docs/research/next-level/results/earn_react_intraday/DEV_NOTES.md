# earn_react_intraday: development notes (24 Dec 2026)

**Built.** `scripts/nl/tests_earn_react_intraday/` (`data.py`, `rule.py`, `report.py`, `run_dev.py`,
`run_locked.py`, 11 tests on made-up bars incl. a look-ahead probe), `config/research/earn_react_intraday.yaml`.
No `run_replication.py`: no replication set exists. Code commit `cc24f77`.

**Data check, May 2018 to 2022.** 1,908 events, 1,903 kept, no file missing, probe ok (200 events, 800 cuts).
No entry fell back to the parent's fill; 7% to 17% of fills waited for a print (95th percentile 1 to 2 minutes).
Dropped: 1 identity (WGO, March 2020) and 4 without a day-1 bar. **Download fault:** where a holiday follows day 0,
the event-window file holds day 0 only (checked 2018-12-04, 2019-04-18, 2020-04-09). Such events drop.

**Development, mean difference per event against the parent's fill, against SPY, bp (95%):**
grid average -4.5 (-15.5 to 6.3); at double cost -9.5; before cost +0.5 (-10.5 to 11.3).
09:35 -2.3, 10:00 -10.7, 12:00 -4.7, 15:40 -0.2. The books with the moved entry: -0.012 Sharpe (-0.08 to 0.05).

**Falsifiers in development** (they are judged on the locked period): gross above zero (not met), difference at base
cost not above zero (met), gross positive in 2 of 5 years (not met by the letter).

**Ambiguities, my reading.**
1. "SPY from bar T": SPY is measured from the bar the stock's fill used, so both cover the same minutes.
2. The last regular minute (15:59) counts as no print: parent's fill, difference zero.
3. Split ratios allowed for k are listed in the config; a set series may jump if a split is recorded on day 1.
4. Books: on the entry day each taken trade adds 1/30 of its raw difference (first order, no compounding); the
   parent's development and locked books are joined, so the book restarts flat in January 2019.
5. Per-event rows carry no Sharpe in the registry. The deflated Sharpe is of the moved book, on the line's trials.
6. Year falsifier in development counts 2018 (May on) to 2022.

**Registry.** 12 rows (purpose `dev`, all with the grid key); the locked run adds 12. The rows were checked with the
engine's `check_cell` against a locked panel (test).

**For the reader** (not the developer).

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=$(PYTHONPATH=scripts/nl:. $PY -c "from bench import prereg; print(prereg.load('earn_react_intraday').sha256)")
$PY -m pytest -q scripts/nl/tests_earn_react_intraday
$PY scripts/nl/tests_earn_react_intraday/run_locked.py --reader "<name>" --hash $H --check   # then without --check
```

Decide before the read whether the holiday days are downloaded again (locked events would otherwise drop by the
same rule).
