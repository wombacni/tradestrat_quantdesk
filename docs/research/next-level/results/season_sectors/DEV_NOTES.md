# season_sectors: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_season_sectors/` (rule, data, report, three runners, 21 tests); constants in
`config/research/season_sectors.yaml`. Development ran twice with identical numbers: 54 registry rows, 27 distinct
(4 cells, 23 comparison rows). The first run lost two statistics blocks because the cells carried the cost table
`{SPY: 2, *: 5}` instead of the pre-registered 5. Locked period and replication sets: not read (`--check` passes).

**Data check, 1998-12-22 to 2018-12-31, 5,038 sessions: passed.** No duplicates, gaps, non-positive prices or stale
runs; month ends agree with the calendar rules. Moves above 15%: XLF 6, XLE 2, XLK 1, none on a dividend or split
day. Adjusted closes carry the dividends to 1e-6 (the source's rounding; tolerance 1e-5).

**Ruling of the lead (23 Dec 2026).** The monthly 49-industry set counts at lag 0: the signal is the calendar, no
price of the fill day enters it (the reasoning of amendment A5).

**Unclear points and my reading.**
1. The row is dated the session before the last session of the month, taken from the panel's dates (at its end:
   holiday rules plus ten special closures). October 2012: row 26th, fill 31st.
2. First row: the list of the first day it earns (22 Dec 1998: winter).
3. "Paired difference positive": the sign of the point estimate.
4. Season spread: net, grid average. Half-year means: before costs, per `winter_start`.
5. Other start months: six-fund lists; a start's spread is its path minus the path six months later.
6. Rotation: also a row on the first day; French rows count as published two months late.
7. Monthly set: no cost in the first month; the mix pays none; no Halloween row.
8. Criterion 6 and falsifier 2: the spread from January 2007 (`readings`).
9. Tier inputs and confirmatory p: SPY and the mix; the weaker counts.
10. Readers' runs use `missing="hold"`; replication rows that are no grid cell hold the grid as parameter.

**For the reader** (commit the code first: the scripts refuse uncommitted code).

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=dea15d77c98e6f619acfef58c6eaee4c9df168f3c2f9631f1d3e8907960a7c0a
$PY scripts/nl/tests_season_sectors/run_locked.py --reader "<name>" --hash $H --check    # then without --check
for S in french_49_paper_lists french_17_named_sectors global_sector_funds; do
  $PY scripts/nl/tests_season_sectors/run_replication.py --set $S --reader "<name>" --hash $H --check
done                                                                                     # then without --check
```

Outputs: `locked.json` (falsifiers 1 and 3, criterion 5), `replication_<set>.json` (`readings`, and for the
49-industry set `reproduction_of_table_6`).
