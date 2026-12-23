# state_switch: developer notes (development only; locked and replication data not read)

**Built.** `scripts/nl/tests_state_switch/` (`rule.py`, `data.py`, `report.py`, `run_dev.py`, `run_locked.py`,
`run_replication.py`, 12 tests on made-up prices), constants `config/research/state_switch.yaml`. Momentum list:
`ndx_leaders.parent_weights`; reversal states: `dip_overlay` code; panel: `stock_join`.

**Readings of ambiguities.**
1. Every book is bought at the close of the session before the first evaluation day.
2. Reversal states start "off"; the first session can turn them on (as `dip_overlay`).
3. Month-end resizing only while ON; OFF trades only on a change of a fund's state or of QQQ's.
4. Comparisons (rows 2, 4, QQQ, equal exposure) fill at lag 1, the same closes as the switch.
5. Equal exposure: mean start-of-day exposure over all days. QQQ at beta is reset monthly.
6. Published set: ^GSPC on = 100% (stands for both funds); the decile is traded at lag 1 like the rest (the
   front matter's lag 0 refers to its internal sort); 1% a year is taken off its level.
7. -30% / 0% rows for switch, filter and momentum.
8. The bench's tier step compares cost keys; the run's "*" is the front matter's "stocks". `report.py` renames the
   key on a copy after checking equality (tier inputs and confirmatory p only; no number changes).

**Data check** (2016 to 2018): no problem. 38 decisions, 85 to 99 eligible names; 39 member-days without a close;
delisted set agrees with the store on 99.5% of 9,995 name-days; no minute-bar holes at the cutoff. The panel
starts 2 January 2014.

**Probe:** 12 books passed.

**Registry:** 40 rows, 20 distinct configurations, each run twice (the first run's tier block failed on point 8;
identical numbers).

**Reader** (not the developer; commit the folder and config first):

```
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=efa1aad3624920fa645f5fe9d8fe459805565627d11567a1864e7e9736c0fa84
$PY scripts/nl/tests_state_switch/run_locked.py --reader "<name>" --hash $H --check   # then without --check
$PY scripts/nl/tests_state_switch/run_replication.py --set survivor_years_2008_2015 --reader "<name>" --hash $H --check
$PY scripts/nl/tests_state_switch/run_replication.py --set published_winners_1972_2007 --reader "<name>" --hash $H --check
```

All three `--check` forms pass (with the expected warning on uncommitted code). The published loader has only had
its schema and date filter checked, never its data.
