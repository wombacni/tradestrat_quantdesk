# ndx_gold_mix: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_ndx_gold_mix/`: `rule.py` (weights: constants on calendar dates), `data.py` (fetches,
data checks, the two monthly sets), `report.py` (probe, runs, statistics), `run_dev.py`, `run_locked.py`,
`run_replication.py`, 53 tests on made-up prices. Constants: `config/research/ndx_gold_mix.yaml`. Development ran
once, 18 Nov 2004 to 31 Dec 2018: 34 registry rows (12 plain cells as `dev`; 12 cells at 1.3, eight comparison
books and two stored reference paths as `robustness`). The locked period and both long sets were not run; of the
long sets only dates were looked at (399 months, no gap).

**Data check.** Six funds, 3,553 sessions, no gap, no stale run; month ends agree with the holiday rules. The first
check stopped the run: adjusted returns differ from close and dividend by up to 2e-6 (rounding). The tolerance was
set to 1e-5 before any performance was computed. GLD is checked for paying no dividend.

**Probe.** 32 books pass. All are calendar-only: no price can move a weight, so the probe cannot show a reaction;
a test shows it finds a leaking rule. The January cell equals an independent recomputation exactly.

**Readings of unclear points.**
- Statistics count from the first day the mix is held (22 Nov 2004); the bench's tier inputs use the whole window.
- k = volatility of each exposure's 12-cell average over QQQ's, daily net returns, four decimals: 0.6742 and
  0.8852. QQQ at k, reset each January, drifts and realises slightly less volatility than the mix.
- Five-year windows start with the first full calendar year; earlier months join the first window.
- "Loss over QQQ's largest drawdown": from the day after its peak to its trough.
- Monthly sets: the reset row is dated two months before the reset month, so the lag-1 fill is the last value
  before it. First fill 30 September 1971; results from October 1971.
- Gold from January 1999: the month's compounded same-contract futures return plus French RF.
- Locked and replication panels accept one registry purpose; each row's note says what it is.
- The World Bank gold check runs at the read.

**For the reader** (not the developer; the runners refuse uncommitted code):

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=b71f36ef1c7b177d6fd728f1194dea3f0631b23a5795598fc55311f4a135e48c
$PY -m pytest -q scripts/nl/tests_ndx_gold_mix
$PY scripts/nl/tests_ndx_gold_mix/run_locked.py --reader "<name>" --hash $H --check
$PY scripts/nl/tests_ndx_gold_mix/run_locked.py --reader "<name>" --hash $H
for S in nasdaq_gold_1971_2004 market_gold_1971_2004; do
  $PY scripts/nl/tests_ndx_gold_mix/run_replication.py --set $S --reader "<name>" --hash $H --check
  $PY scripts/nl/tests_ndx_gold_mix/run_replication.py --set $S --reader "<name>" --hash $H
done
```
