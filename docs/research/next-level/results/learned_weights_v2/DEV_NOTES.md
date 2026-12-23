# learned_weights_v2: development notes (23 Dec 2026)

**Result: no stop.** Mean rank correlation of the learned forecast with the fixed-sign composite, 155 months:
-0.64 (60-month cell, limit +0.9), -0.72 (240), -0.75 (960). Development counts neither for nor against; the
locked period and the foreign set decide. Numbers: `result.json`. 7 registry rows (3 cells `dev`, 4 comparisons
`robustness`).

**Built.** `scripts/nl/tests_learned_weights_v2/`, `config/research/learned_weights_v2.yaml`. New: the estimator
(`rule.solve`), R1 (`rule.carry`, `rule.us_market`), R2 (`data.apply_r2`), weights, holdings and turnover blocks,
the split at 2011, the verdicts. Reused from the parent: features, ranks, target, moments, forecasts, lists,
readings, statistics, foreign and OSAP code; the joined panel from `tests_ndx_leaders.stock_join`. A first agent
wrote most files and was stopped; the second checked them against the frozen text, kept them, fixed one function,
added tests and ran everything. 29 tests, ruff clean.

**Data check** (210 month ends, 188 to 484 eligible; probe ok at 10 cuts).
- R1: 498 hole days in delisted-set series, 447 carried, 51 left (9 runs of 6 or 11 sessions, 3 series). These
  names are eligible in 78 months (parent: 43), up to 41. On 29 Nov 2013, 32 members are ranked on the close
  before; on the fill day 1 Nov 2018, 25 have no close and leave that month's reading.
- R2: 8 listed moves. Five rescaled as 2:1 splits: CERN (27 Jun 2011, 1 Jul 2013), COG (26 Jan 2012), DISCA and
  DISCK (7 Aug 2014). ALXN and COG (15 Aug 2013) were set to zero by the join. RHT +45% (29 Oct 2018) stays real.

**Ambiguities and how I read them.**
1. R1 per session: the first two sessions of a longer hole are carried too; the name stays out while an
   uncarried session is in a window. It also carries two sessions past a series' end (22 cells, no member day).
2. DISCK passes R2's volume test narrowly (2.96 times the median, limit 3).
3. No held series ended, so the 0% and -100% rows beside were not run (they would equal the headline): 7 rows.
4. A month belongs to the side of 2011 on which its return ends (59 and 96). The 14 fits include 31 Dec 2018,
   which steers only a locked month.

**Commands** (environment as in `STATUS.md`; H = the frozen hash, 61a1a3c0...).
- Tests: `$PY -m pytest -q scripts/nl/tests_learned_weights_v2`. Development (done, do not rerun): `run_dev.py`.
- Reader, after the commit, in this order, each first with `--check`:
  `.../run_locked.py --reader <name> --hash H`, `.../run_replication.py --set foreign --reader <name> --hash H`,
  then `--set osap`.
