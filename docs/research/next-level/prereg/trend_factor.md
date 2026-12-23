---
id: trend_factor
title: Trend factor on moving averages of 3 to 1,000 days among S&P 500 members
team: "lead (design by a test agent), wave 3 of 23 Dec 2026, chosen by the owner"
published_evidence:
  - "Han, Zhou, Zhu, A trend factor, working paper of October 2013 (published 2016, JFE 122(2)). Read: introduction, data and method, the size double sort and the alternative-lag table, text extracted from the PDF. CRSP, Sept 1927 to Dec 2012, best fifth minus worst about 1.6% a month, gross. Three-factor alpha of the spread: smallest size fifth 2.75%, largest 0.48% (t 4.6); best fifth alone among the largest 0.27% a month. That version uses lags of 1 to 200 days"
  - "The published lag set (3 to 1,000 days): second hand, from a 2026 public replication (thereplication.substack.com, read) and hunt_trend_systems.md. JFE text not read. The replication has 0.17% a month for 2015 to 2026, corrected by its author to about 4.8% a year (Sharpe about 0.5)"
  - "OSAP signal documentation: the published sample is 1930 to 2014, price above 5 dollars and size above the lowest NYSE tenth, equal-weighted fifths, 1.63% a month"
role: alpha
universe: S&P 500 members as of each date, raw close above 5 USD, 60-session median traded dollar volume above 20M USD, 1,000 sessions of history
dataset: "data/store daily stocks and meta/sp500_membership.csv; from 2011 also ext/us_stocks_delisted for members without a store series"
dev_start: 2005-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: five_foreign_indices_us_weights
    dataset: "ext/intl_stocks, members as of each date of FTSE 100, DAX, CAC 40, Nikkei 225, S&P/TSX 60"
    start: 2010-02-01
    end: 2026-12-18
    reason: never ranked by these eleven signals. Read by tech_momentum, risk_layer, ndx_leaders and learned_weights_v2 for other rules, so not untouched. Survivors
    costs: text
    cash: text
  - name: osap_trend_factor
    dataset: "ext/osap TrendFactor, the paper's signal on the complete US stock history; value-weighted deciles and the quintiles screened at NYSE size 20%, monthly"
    start: 2015-01-31
    end: 2025-12-31
    reason: after the published sample; no finished test of this line read it (team G's read of 176 long-short series 2005 to 2021 may include it)
    ppy: 12
    grid: {}
    costs: text
    cash: text
    lag: 0
benchmark: plain 12-1 momentum, top 50 under the same book rule; equal weight of all eligible and SPY beside it
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {estimator: [smoothed_ols, ridge]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: 50 names at 1/50 each, reset monthly, long only, no leverage
max_tier: B
falsified_if:
  - in the locked period the forecast's mean monthly rank correlation with realised returns is not positive
  - in the locked period the paired monthly difference of rank correlations, forecast minus 12-1 momentum, is not positive
  - in the locked period the forecast, after 12-1 momentum is taken out of it, has no positive mean rank correlation
  - abroad, with the US coefficients, the forecast's mean rank correlation is not positive
  - on OSAP 2015 to 2025 the value-weighted best decile does not beat the mean of the ten deciles
---
# trend_factor: many horizons at once

**Why this test.** The owner chose it. The paper's claim: short (reversal), medium (momentum) and long (reversal) horizons, weighted by a monthly cross-sectional regression, carry much more than 12-1 momentum alone.

**What differs from today's failures.** `learned_weights_v2` learned five metrics of horizons up to a year, refitted yearly on an expanding window: nothing ranked from 2019 (-0.005), and yearly refits chased sign flips. `tech_momentum` fixed three time frames by hand and added nothing to plain momentum. Here: eleven horizons up to four years, coefficients re-estimated monthly and averaged over 12 months, so a flip passes in faster.

**Why the prior is low all the same.** Same stocks, same inputs in kind (past prices), same years in which even momentum ranked nothing. The paper's effect is about six times weaker among the largest stocks, comes largely from small volatile ones, and has faded since publication. The averaging can chase noise too. Prior: 0.70 falsified, 0.25 tie, 0.05 pass. Expected locked rank correlation 0.00.

**Mechanism.** Investors anchored on different horizons under-react; least in large, well-covered stocks.

**Signals** at decision day t, the second-to-last NYSE session of a month (the paper's choice). P is the total-return close. For L = 3, 5, 10, 20, 50, 100, 200, 400, 600, 800, 1000: A(L,t) = mean of P over the L sessions ending at t, divided by P(t).

**Eligible at t:** the universe above. The series starts at or before t-999 and each window has at least 95% of its closes (after R1). Panel: `stock_join.py` of `ndx_leaders`; rules R1 and R2 of `learned_weights_v2`, imported unchanged.

**Cell 1, smoothed regression (the paper).** At each t, over the stocks eligible at the previous decision day s: r = P(t)/P(s) - 1 (a series ending in between: its last close) regressed by least squares on an intercept and the eleven A(L,s). Coefficients are averaged over the last 12 regressions, the latest ending at t. Forecast: A(L,t) times the averaged coefficients, no intercept.

**Cell 2, ridge.** Each A(L) is standardised across stocks each month (z) and r demeaned (y). Over all M regression months so far: S = mean of (1/N) z'z, g = mean of (1/N) z'y, w = (S + (60/M) I)^-1 g. Re-estimated monthly, no window, nothing tuned (60 is the least-shrunk penalty of `learned_weights_v2`). Forecast z(t)'w.

**Timing and book.** First regression January 2004 (1,000 sessions from 3 Jan 2000), first forecast December 2004, so returns start January 2005; 261 eligible names at the end of 2003, about 490 from 2019. Top 50 by forecast, ties by ticker, 1/50 each, all reset monthly, no buffer. Orders at the close of the last session, one session after t (lag 1). 5 bp a side, 10 beside. Missing price: order skipped. A held series that ends: -30%; 0% and -100% beside.

**Comparisons, registered rows, same rule:** 12-1 momentum P(t-21)/P(t-252) - 1; equal weight of all eligible; SPY (2 bp).

**Order of readings (fixed).** Rank correlation: Spearman across eligible stocks of a forecast at t with the return from that month's fill close to the next. "Forecast" = mean of the two cells' correlations; book headline = average of two books.
1. Rank correlation of each cell and of momentum, paired differences, Newey-West t and bootstrap interval. Development (168 months), then locked (95).
2. The same after each forecast's monthly regression on momentum.
3. Coefficients by lag: size, sign changes; what the books buy.
4. Turnover.
5. Last: net Sharpe, paired differences to the three baselines, alphas, largest loss.

Development counts neither for nor against (failed companies are missing); the locked period judges. **Outcomes:** falsified if any falsifier is met; pass if none and the difference to momentum has t of 2 or more; otherwise tie. No paper book changes.

**Replication** (one read each, by another agent). Abroad: signals on each exchange's sessions from 2006; both cells use the US coefficients of the same month; one pooled ranking; top 50; fill at the first later close with every exchange open; 10 bp a side; local call money. OSAP: decile 10 minus the mean of ten; beside it quintile 5 of the size-screened set. Gross: context for the source.

**Data granularity.** Decided on daily closes to t; filled by a close order placed by 15:50 New York time the next session. Nothing else. The store holds these from 2000, abroad from 2006; the delisted set only from 2011. OSAP is monthly at lag 0, which flatters.

**Data warnings.** Not blind. Stock-store coverage is about half the index in 2003; delisted-set names become eligible only from 2014, so development is mostly survivors. New listings are excluded for four years. R2 rescaled four probably real moves (MRO, WPX, CHK 2020; SBNY 2023). The delisted set is of doubtful origin and has no delisting returns. Levels include dividends. Extreme A values of fallen stocks can steer the regression; nothing is winsorised, as in the source.

**Power.** With a monthly spread of 0.10, a locked mean of about 0.02 gives t of 2; a difference to momentum needs about 0.025. Sharpe differences are not decidable.

**Trials.** At most 28 rows: 9 development, 9 locked, 6 abroad, 4 OSAP.

**If it disappoints.** If the locked rank correlation is positive but costs eat the book: `trend_factor_v2`, one change, hold a name while in the top 150. If not positive: the line stops.
