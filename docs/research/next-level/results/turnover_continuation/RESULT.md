# turnover_continuation: result (23 December 2026). Tier C, falsified on both counts

Reader: reader-sonnet-turnover_continuation. Figures are net of 5 bp a side unless said; Sharpe is excess of the T-bill.

**The rule.** Each month end take the fifth (or two fifths) of S&P 500 stocks with the highest share turnover over the
last 21 sessions. Buy the fifth of that group that rose most over the same month. Fill at the next close, equal
weights, long only. Two cells, averaged.

**Expected.** Heavy trading marks disagreement about real news, prices underreact and the move goes on. Prior: 0.55
that the rank correlation is higher among heavily traded than quiet stocks since 2019, 0.35 that the book beats
holding the heavily traded group at double cost.

**Came out.**

| a year, Sharpe | 2011-2018 (flattered) | 2019-2026 |
|---|---|---|
| book | 9.4%, 0.53 (10 bp: 8.3%) | 14.1%, 0.54 (10 bp: 12.9%, 0.50) |
| same heavily traded stocks, equal weight (baseline) | 9.1%, 0.53 | 14.5%, 0.55 (10 bp: 14.2%) |
| same sort, no turnover cut | 7.1%, 0.44 | 9.5%, 0.38 |
| SPY | 11.1%, 0.77 | 15.6%, 0.70 |

- Monthly rank correlation of last month's return with next month's: development -0.005 among heavily traded, -0.038
  among quiet, difference +0.033 (t 2.0). Since 2019: 0.002 and 0.007, difference **-0.005** (t -0.4, 95% -0.031 to
  +0.019, 96 months). In the second month the heavily traded group reverses (-0.033, t -2.1).
- Book minus baseline, mean month since 2019: -0.10 points at 5 bp (t -0.3), **-0.16 points at 10 bp** (95% -0.96 to
  +0.60). Both cells lag their group.
- Tracking error against the baseline 14% a year. Largest loss -34% (baseline -46%, SPY -34%). Alpha against seven
  factors +1.8% a year (t 0.4).
- Without technology stocks the book led its baseline by 0.7 points a year at 10 bp (t 0.15): nothing.
- Delisting at 0% or -100% does not change the order.

**Costs.** The book trades 20 times its value a year, 0.99% a year at 5 bp; the baseline 0.31%.

**Replication** (plain form only, no turnover cut, gross, lag 0). French's big past winners against the mean of the
large-stock portfolios, 1926 to 2026: **-0.19 points a month** (t -2.4), that is, large winners reversed; from 2017
+0.10 (t 0.3). This says nothing about the turnover split.

**Verdict.**
- Falsifier 1 (rank correlation difference not positive): **met**, -0.005.
- Falsifier 2 (book not above the heavily traded group at double cost): **met**, by 0.16 points a month.
- Tier C (cap B). Failed: 2 (interval of the Sharpe includes zero), 3 (alpha t 0.36 against the baseline), 4 (deflated
  Sharpe 0.84 on 27 registered trials; 0.93 on the 2 cells in development), 6 (no replication), 7 (one year supplies 51%). Not
  shown: 9. Passed: 1, 5, 8. Criteria 2 to 4 and 7 rest on development data.

**Check.** Own code reproduces the development rank correlations exactly and the book and baseline returns within 0.1
points a year. Share counts are used from their filing dates. Caveat, inherited from `reversal_lowturn`: the
ticker-to-company table reaches up to 400 days past the decision day (about 1% of member months); it changes no price,
but can change which names are held. The paper's body was not read by the designer: abstract and second-hand
descriptions only.

**Technical.** Before the read: the delisting, no-technology and whole-share rows carried a purpose a locked panel
refuses, which would have crashed the run after the read was logged (the developer's `--check` did not test it). Fixed
in `report.py` (commit e887750), no development number changed. The run's own tier step failed (it passes locked books
as development evidence); the tier was computed afterwards (`finish_reader.py`, `result_tier.json`).

**What the test does not show.** It does not rule out continuation in heavily traded stocks: with 14% tracking error
eight years cannot detect a few points a year. It says nothing about the short side, value-weighted deciles, smaller
stocks or other markets.

No second version is named: the one in the pre-registration (wait five sessions) would need a reason in the result, and
neither the first month nor the second shows continuation.
