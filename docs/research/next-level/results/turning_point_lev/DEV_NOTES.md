# turning_point_lev: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_turning_point_lev/`: `rule.py`, `readings.py` (losses, growth parts, episodes, clusters,
sign test), `data.py`, `report.py`, `run_dev.py`, `run_locked.py`, `run_replication.py` (four sets, side read,
verdict), 27 tests; constants in `config/research/turning_point_lev.yaml`. Development ran once: 38 registry rows
(19 per fund). Locked period, replication sets and side read: not read. Both readers' scripts were run with `--check`
only (replication loaders: dates and shapes, no return).

**Data check, 1993-01-29 to 2018-12-31, 6,528 sessions: passed.** No duplicates, gaps, non-positive prices or stale
runs; month ends agree with the holiday rules. Two settings of the check were fixed on what it found: Martin Luther
King Day 1994 to 1997 was a session (the rules call it a holiday), and the dividend identity holds to 1.5e-6
(tolerance 1e-5).

**Unclear points and my reading.**
1. "On its own sessions": every instrument runs on its own dates through `engine.simulate_cells`, after the checks
   of `engine.run_weights`; results start at its first fill (QQQ: 3 Apr 2000, no flat year in its rows).
2. Month ends come from the series' sessions; only the last day of the data asks the NYSE rules (funds).
3. k: mean start-of-day exposure, opening day included. b: OLS slope on the index's own excess return. Both rounded
   to 0.01.
4. "Worst 5% of months": calendar months, count rounded up.
5. Episodes: the window start counts as a high; a high is regained at equal or above; a win needs a strictly
   smaller loss.
6. Growth is log growth a year: difference = mean part + variance-drag part. 5,000 paired draws, block the larger
   of the two paths' (about 145 days).
7. Falsifier (a) compares the four-cell average with the average of the four constant-k rows.
8. The 1.0% financing rows are derived, first order (base weights).
9. Bench: all rows on locked or replication panels carry that purpose; comparison rows carry the grid as parameter.
10. Readers' runs: a date without a price is no session of that series; a failing series is recorded, the others run.
11. Tier inputs: benchmark is the 1-times row; own trials 38.
12. Not written: the knowledge-base entry.

**For the reader** (commit the code first: the scripts refuse uncommitted code).

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=3f3f2d88da11f2288af67e106e047a99814a1da9b5861b3d8a18e9e7ee1cf829
$PY scripts/nl/tests_turning_point_lev/run_locked.py --reader "<name>" --hash $H --check
$PY scripts/nl/tests_turning_point_lev/run_locked.py --reader "<name>" --hash $H
$PY scripts/nl/tests_turning_point_lev/run_replication.py --reader "<name>" --hash $H --check
$PY scripts/nl/tests_turning_point_lev/run_replication.py --reader "<name>" --hash $H
```

Outputs: `locked.json`, `replication_<set>.json`, `side_us_market_1969_1992.json`, `replication.json` (verdict).
