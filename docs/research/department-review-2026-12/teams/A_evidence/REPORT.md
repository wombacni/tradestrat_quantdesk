# Team A: how strong is the evidence?

## Question
How credible are the eight best records, and how long must the paper test run to settle them?

## What we did
Re-analysis of the published daily returns to 11 Dec 2026, lag 1 (15:40 form: signal at 15:40), net of recorded costs, above T-bill. Exploratory, not pre-registered; no strategy variant was run. Stationary bootstrap (21-day blocks, 5,000 draws), Newey-West (21 lags), 6 factor models x 3 windows, 3 prior widths plus 4 sensitivities; all are in the CSVs. "Alpha ratio" = alpha / residual volatility against SPY (QQQ for ndx100): the measure of skill once market exposure is removed.

Our figures match all 16 record windows (headline and holdout) within 0.002. `vix_term_regime` publishes no daily file, so the 21 Dec file was used, less the T-bill.

## Findings

**1. The Sharpe ratios are mostly the stock market.** SPY itself scored 0.78 over the core book's window.

| Record | Sharpe, full [95%] | before 2022 | 2022 on | Alpha/y (t) | Alpha ratio | Worst drawdown | Best 10 days, share of profit |
|---|---|---|---|---|---|---|---|
| meanrev_etf_opt_1540 | 0.78 [0.39, 1.18] | 0.80 | 0.77 | 2.0% (1.6) | 0.48 | -5% | 71% |
| orb_dax_futures | 0.57 [-0.01, 1.14] | 0.26 | 0.89 | 6.2% (1.9) | 0.62 | -22% | 65% |
| portfolio_core | 0.86 [0.42, 1.30] | 0.99 | 0.53 | 3.9% (1.7) | 0.41 | -22% | 21% |
| portfolio_multi | 0.95 [0.49, 1.42] | 1.15 | 0.49 | 0.45% (2.4) | 0.59 | -2% | 23% |
| mom_rot_ndx100 | 0.82 [0.38, 1.27] | 0.99 | 0.61 | 6.5% (1.2) | 0.30 | -45% | 25% |
| mom_rot_sp500 | 0.55 [0.17, 0.94] | 0.56 | 0.59 | 7.0% (1.4) | 0.28 | -65% | 30% |
| meanrev_etf_opt | 0.65 [0.23, 1.11] | 0.79 | 0.26 | 2.2% (1.1) | 0.29 | -17% | 41% |
| vix_term_regime | 0.63 [0.15, 1.11] | 0.92 | 0.01 | 1.5% (0.7) | 0.18 | -34% | 27% |

The 15:40 reversal earned 96% of its alpha in 2020 and 2022. Without those two years its alpha is 0.06% a year (t 0.07); the remaining Sharpe of 0.60 is market exposure. Skew and kurtosis are in `stats.csv`.

**2. mom_rot_ndx100 is not demonstrably more than QQQ plus momentum.** Against QQQ and the momentum factor: alpha 4.2% a year, t 0.86 (QQQ beta 1.21, momentum beta 0.44); from 2022, 5.4%, t 0.47. Survivorship (1 to 4 points a year in the project's audit) could absorb much of that. One caveat the other way: against the academic six factors, which do not contain the Nasdaq tilt, alpha is 10.8%, t 2.1. We trust the QQQ version because QQQ is what the owner could hold instead. The core book: 2.3%, t 1.1 on QQQ plus momentum.

**3. The paper test cannot settle any of this.** Years for 80% power (5%, one-sided):

| Record | Sharpe above zero: at estimate / at half | Alpha above zero: at estimate / at half |
|---|---|---|
| meanrev_etf_opt_1540 | 10 / 41 | 27 / 109 |
| orb_dax_futures | 19 / 76 | 16 / 65 |
| portfolio_core | 8 / 33 | 36 / 145 |
| portfolio_multi | 7 / 27 | 18 / 72 |
| mom_rot_ndx100 | 9 / 37 | 71 / 283 |
| mom_rot_sp500 | 20 / 81 | 77 / 306 |
| meanrev_etf_opt | 14 / 58 | 73 / 290 |
| vix_term_regime | 16 / 63 | 199 / 795 |

Twelve months detect only a true Sharpe of 2.5, six months 3.5. If the estimates were true, a 12-month alpha test would still find them only 7% to 15% of the time. One year with an alpha ratio of +1 moves the core book's P(alpha ratio > 0.3) from 43% to 48%; a year of -1 moves it to 34%. Paper trading does test fills, costs, missed orders and code.

**4. Multiple testing.** With 16 years of data, a deflated Sharpe of 0.95 needs a Sharpe of about 1.3 (5,015 trials) or 1.2 (1,450 distinct trials). No record gets there. Closest: portfolio_multi (deflated 0.68 at 1,450 trials), core (0.55), ndx100 (0.50). SPY scores 0.42 in the core book's window, so closeness mostly reflects market exposure. On alpha, no record exceeds 0.16.

**5. Shrinkage.** Prior centred at 0, sd 0.4 for Sharpe and 0.3 for alpha ratio.

## Verdict
Ranked by the stressed column: double cost, development years at half weight, 2.5 points a year off the two stock momentum books. We chose these stresses after seeing the data.

| Rank | Record | Shrunk Sharpe | P(Sharpe > 0.3) | P(alpha ratio > 0.3) | Same, stressed |
|---|---|---|---|---|---|
| 1 | meanrev_etf_opt_1540 | 0.62 | 96% | 43% | 37% |
| 2 | orb_dax_futures | 0.37 | 62% | 53% | 35% |
| 3 | portfolio_core | 0.65 | 96% | 43% | 21% |
| 4 | portfolio_multi | 0.71 | 98% | 64% | 19% |
| 5 | mom_rot_ndx100 | 0.62 | 94% | 26% | 16% |
| 6 | mom_rot_sp500 | 0.45 | 80% | 27% | 15% |
| 7 | meanrev_etf_opt | 0.49 | 83% | 26% | 9% |
| 8 | vix_term_regime | 0.45 | 77% | 15% | 6% |

The high P(Sharpe > 0.3) is largely the equity premium in a strong period. On 2022-on data alone it is 42% for the core book and 48% for ndx100. Ranks 1 and 2 are close, as are 3 to 6. DAX fell from 0.49 to 0.23 at double cost and cannot be traded on Alpaca; multi has 1% volatility and hindsight-chosen parts.

**What would change our mind:** the 15:40 rule showing alpha outside 2020 and 2022 on untouched markets or earlier intraday data; momentum alpha with t above 3 against QQQ plus momentum on survivorship-free data; DAX surviving real futures quotes and double cost.

## Recommended next steps
1. **Adopt written rules for the paper books now** (hours). See below.
2. **Test the 15:40 reversal on more history** (days to weeks; needs pre-2016 or non-US intraday data). This adds evidence faster than waiting.
3. **Survivorship-free test of stock momentum** (needs delisted prices).
4. **Judge new ideas on alpha ratio, not Sharpe** (hours).

### Proposed rules
- **Execution, monthly:** pause and repair if average slippage exceeds twice the assumed cost after 30 fills.
- **Tripwire:** suspend at a 12-month drawdown beyond the record's 1% bootstrap level: ndx100 -55%, sp500 -55%, sectors -47%, dual momentum -36%, core -27%. Reversal: about -14%, a rough doubling of the two-ETF figure (-7%) because the live book holds four.
- **Futility, yearly:** stop if forward alpha t is below -1.
- **Promotion:** only if forward alpha t exceeds 2.33 after at least two years.

Simulated: a book with no alpha is stopped 28% of the time within 3 years and promoted 4% within 10. A good book (alpha ratio 0.5) is wrongly stopped 10% within 3 years and promoted 32% within 10. A sequential test (0 against 0.5) leaves 41% to 65% undecided after 10 years. **Continuing is therefore a judgement, not a result.**

## Chart files
`chart_sharpe_ci.csv` Sharpe, interval, sub-periods, shrunk values. `chart_power.csv` years needed. `chart_rolling.csv` monthly rolling 3-year Sharpe.
