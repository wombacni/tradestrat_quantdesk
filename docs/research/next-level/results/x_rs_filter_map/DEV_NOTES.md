# x_rs_filter_map: development notes

**Commands** (worktree root, `QUANTDESK_STORE` set), all `scripts/nl/tests_x_rs_filter_map/run_map.py`: `--stage check`, `--stage calibrate
--panels 30`, `--stage confirm`, `--stage run`, `--stage learn`. Two processes. The learn stage needs `scikit-learn` and `torch`; its tests are
skipped where they are missing.

**Split guard.** Rule R2 rescaled three delisted-set series after 1 January 2016, and Alpaca shows all three as real moves: MRO and WPX on
9 March 2020, CHK on 13 March 2020. All three are exempted, no other case was found. Base-event counts did not change.

**Closing prices differ between sources.** MRO on 9 March 2020: Alpaca's daily bar closes at 4.08, its last regular minute bar at 3.59, the
delisted set at 3.63. Alpaca's daily close should be compared with a second source before anything is built on it.

**Noise check** (30 made-up panels of each kind, 200 placebo runs): 4.0% of p-values below 0.05 with equal volatility, 7.8% with unequal
volatility (winner share 12%, intraday 15%).

**How open points were read, fixed before the run**
- The SECTOR placebo uses the line of the whole sector; the filter itself leaves the stock out.
- A placebo partner is drawn by stock, so stocks with many events weigh a little less.
- A results day more than 280 sessions ago counts as "no filings found".
- The last day of the data is not taken as a month end (as in the first map): 33 level events of December 2021 are not in the counts.
- Ties in a model's score are broken by a fixed random number.

**MARKET is untested.** In the search half fewer than 12 months have events with SPY below its 200-day average, so its nine tests got p = 1. That
could have been counted before the freeze and was not.

**After the freeze** only the test file changed (three skips where `scikit-learn` or `torch` is missing). No bug was found in the run and
nothing was rerun.
