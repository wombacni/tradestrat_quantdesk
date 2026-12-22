# Team E2: rerun on Cboe data

Exploratory. Prices cut at 2021-12-31 on load. Hold lifted by `DECISION.md` section 8. **8 rules, 48 result rows, none dropped** (`all_results.csv`; script `run_e2.py`). Sharpe is in excess of T-bills with 95% bootstrap intervals; alpha is monthly, Newey-West t.

One bug fixed after the first run: three days missing in the index files dropped returns. `all_results_before_gapfix.csv` keeps the old rows; no sign changed.

## 1. Option-strategy indices

Index levels ignore fills and fees, and much early history is back-calculated. Haircut (our assumption): 0.25% a year per monthly option leg, so 1% for CNDR's four legs.

2007-12-28 to 2021-12-31 (SPY Sharpe 0.58):

| | Sharpe gross | After haircut | Max loss (blend) | Beta | Alpha a year, gross (t) | Alpha 2018-21 (t) |
|---|---|---|---|---|---|---|
| PUT | 0.46 (0.00 to 1.07) | 0.45 | -37% (-37%) | 0.66 | -0.8% (-0.5) | -4.4% (-1.3) |
| BXM | 0.38 (-0.07 to 0.96) | 0.37 | -40% (-38%) | 0.68 | -2.1% (-1.3) | -5.6% (-1.5) |
| BXMD | 0.50 (0.05 to 1.05) | 0.49 | -46% (-45%) | 0.83 | -0.9% (-0.8) | -3.4% (-1.3) |
| CNDR | -0.08 (-0.55 to 0.42) | -0.21 | -20% (-8%) | 0.15 | -2.2% (-1.1) | -5.7% (-1.5) |
| PPUT (buys puts) | 0.65 (0.19 to 1.09) | 0.63 | -37% (-37%) | 0.65 | +1.6% (0.7) | +5.0% (1.0) |

- Before 2013 PUT and BXMD had alphas of +2.4% and +2.2% (t 0.9 and 1.3). No option-selling index has a significant positive alpha in any period, including BXMD and CNDR from 1993 (t 1.0 and 0.7).
- PPUT is no hidden winner: alpha was -2.5% (t -3.3) in 2013-2017, and in 2018-2021 it mainly profited from halving the 2020 crash loss.

Crashes, index against equal-beta SPY/T-bill blend, in %:

| | 2008-09 to 2009-03 | Feb 2018 | 19 Feb to 23 Mar 2020 | Rebound to Aug 2020 |
|---|---|---|---|---|
| PUT | -35 / -32 | -2.2 / -2.3 | -29 / -23 | 29 / 36 |
| BXM | -37 / -33 | -1.4 / -2.4 | -30 / -24 | 27 / 37 |
| BXMD | -42 / -40 | -2.4 / -3.0 | -32 / -28 | 39 / 46 |
| CNDR | -5 / -8 | +1.5 / -0.4 | -9 / -5 | -1 / 7 |
| PPUT | -27 / -32 | -3.8 / -2.3 | -11 / -23 | 36 / 35 |

## 2. VIX roll on real contracts

Same signal (VIX < VIX3M at t-1), -5% of equity reset daily, same-contract returns, roll 5 trading days before expiry. Fills at the settle need a trade-at-settlement order. Cost: one tick plus an assumed 2.50 USD a contract, per side.

2011-01-05 to 2021-12-31 (SPY Sharpe 0.88):

| | Gross | Net | Double cost | Alpha net (t) | Worst day | Worst month | Net 2018-21 |
|---|---|---|---|---|---|---|---|
| Front month, contango | 0.42 | **0.27** (-0.25 to 0.90) | 0.11 | -1.4% (-1.3) | -5.6% | -6.6% | -0.05 |
| 30-day M1/M2, contango (VIXY's mix) | 0.54 | 0.39 (-0.13 to 1.00) | 0.24 | -0.8% (-0.8) | -4.8% | -5.5% | 0.04 |
| Front month, always short | 0.42 | 0.31 (-0.24 to 0.91) | 0.20 | -2.1% (-2.6) | -5.6% | -4.7% | -0.07 |

**The cap failed.** On 5 Feb 2018 the front contract rose 113% and cost 5.6% of equity, above the 5% limit, with the signal still on. VIXY closed at 16:00 and showed only +34% that day; the futures settled at 16:15. My VIXY result therefore understated the worst day and flattered the rule.

## 3. Old against new

| Rule | Substitute | Cboe data | "Not worth it" |
|---|---|---|---|
| Option selling | PBP 0.32, alpha -2.8% (t -1.7); XYLD from 2013 0.62, -3.8% (-1.9) | PUT 0.46, -0.8% (-0.5); BXM 0.38, -2.1% (-1.3) | **Stands**: the shortfall is smaller and not significant, but there is still no premium beyond equity beta. |
| VIX roll, contango | VIXY 0.74, +0.25% (0.4) | Front month 0.27, -1.4% (-1.3); 30-day 0.39, -0.8% (-0.8) | **Stands, more firmly**: real contracts did worse, and the loss cap can be breached. |
| VIX roll, always | VIXY 0.61, -0.9% (-1.2) | 0.31, -2.1% (-2.6) | **Stands, more firmly**: alpha is significantly negative. |

Nothing weakens or flips, so no pre-registered test is proposed.

## Limits
Fourteen years with few crashes cannot exclude a small premium. Index closing times are undocumented. Whole contracts would round the 5% position. Nothing from 2022 on was computed.
