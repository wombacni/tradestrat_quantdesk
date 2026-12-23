# short_term_mix: result (23 December 2026). Tier C, falsified

Figures are net of 5 bp a side unless said; Sharpe is over the T-bill.

**The rule.** Each month end, rank S&P 500 stocks on four signals: one-month reversal against the industry (results
days taken out), the industry's last month, the same calendar month in past years, and low own risk (small recent
swings not explained by the index). Buy the top tenth of the average rank, keep a stock until it leaves the top half,
equal weights, fill at the next close. Holdings carry on from 2010 into 2019, built from earlier data only.

**Expected.** Four weak, unrelated signals add up. Prior: 0.55 that the ranking works since 2019, 0.35 that the book
beats holding all eligible stocks equally at double cost.

**Came out.**

| a year, Sharpe | 2011-2018 (flattered) | 2019-2026 |
|---|---|---|
| book | 9.9%, 0.72 (10 bp: 9.3%) | 10.7%, 0.49 (10 bp: 10.1%, 0.46) |
| all eligible stocks, equal weight | 10.8%, 0.71 | 13.2%, 0.58 |
| SPY | 11.1%, 0.77 | 15.6%, 0.70 |
| own risk alone | 12.0%, 0.91 | 11.8%, 0.57 |
| reversal alone | 9.2%, 0.54 | 13.0%, 0.50 |
| industry momentum alone | 7.9%, 0.53 | 10.7%, 0.46 |
| seasonality alone | 8.9%, 0.55 | 11.0%, 0.45 |
| replaced in full each month | 9.2%, 0.66 | 10.3%, 0.47 |

- Monthly rank correlation of the score with next month's return: -0.005 (t -0.5) in development, +0.001 (t 0.1,
  95% -0.022 to 0.024, 96 months) since 2019. No part has one since 2019 either (largest t: reversal 0.7).
- Book minus equal weight, mean month since 2019: -0.21 points at 5 bp (t -1.5), -0.25 at 10 bp (95% -0.54 to
  +0.03). Alpha against seven factors -3.7% a year (t -1.6). Largest loss -36% (equal weight -40%, SPY -34%).

**What drives the composite.** Low own risk, which did best alone in development, is a low-volatility tilt: its book
swung 17% a year against 20% for the equal weight, with a beta of 0.8 to it (2019 on). The composite inherits much of
this (18%, beta 0.87), and its daily returns move closest with that part (correlation 0.97). The other three added no
ranking. Seasonality and reversal also failed in their own tests.

**Costs.** The book trades 11 times its value a year, 0.54% a year at 5 bp; replaced in full, 21 times and 1.05%. The
band saves cost, but there is no edge to protect.

**Replication** (published portfolios, gross, long side only in the US, bought at the fill-day close, so flattering). US, 1951 to 2025: the average of the parts beat its baseline by 0.17 points a month (t 9.4), but
0.26 to 1985, 0.11 in 1986 to 2011, 0.07 from 2012 (t 1.85). Developed markets outside the US, long minus short,
1988 to 2025: +0.25 (t 3.8); from 2012 +0.07 (t 1.0). It has mostly faded.

**Verdict.**
- Falsifier 1 (rank correlation not positive): not met, but the figure is indistinct from zero.
- Falsifier 2 (book not above the equal weight at double cost): **met**, by 0.25 points a month.
- Tier C (cap B). Criteria failed: 3 (alpha t 0.34 against the benchmark, needed 2), 4 (deflated Sharpe 0.93, needed
  0.95). Not shown: 6 (the replication sets use the fill-day price, so they do not count), 9. Passed: 1, 2, 5, 7, 8.

**Check.** Own code gives the same names in every development month, the same rank correlations and Sharpe 0.717.

**Technical.** The first read of the US replication set crashed while loading, before any figure: one French industry
has a hole in 1943-44. The lead allowed one re-read (A15); only the loading start changed (1945; judged from 1951).
The run's own tier step failed; the tier was computed afterwards (`finish_reader.py`, `result_tier.json`).

**Not shown.** Nothing about small stocks, the short side, the paper's fifth signal
(analyst revisions) or trading more often than monthly. Eight years cannot separate a lead of a point from nothing.

No second version: the one in the pre-registration (drop seasonality) has no support, since no other part ranked
stocks either.
