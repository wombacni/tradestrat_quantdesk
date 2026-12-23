---
id: short_term_mix
title: Four short-term signals in one score, bought in the top tenth and held until out of the top half
team: "lead (design by a test agent), wave 3 chosen by the owner on 23 Dec 2026"
published_evidence:
  - "Blitz, Hanauer, Honarvar, Huisman, van Vliet, Beyond Fama-French factors: alpha from short-term signals, Financial Analysts Journal 79(4), 2023, 96-117, doi 10.1080/0015198X.2023.2173492. The article and the SSRN text (4115411) were not opened (refused or paid)"
  - "Read instead: the same five authors, Robeco article of May 2022, https://cdn.uc.assets.prezly.com/dbe30eb4-6b9f-4e86-9633-a127867241f6/-/inline/no/20220530%20Beyond%20Fama-French%20-%20alpha%20from%20short-term%20signals%20May%202022%20-%20GB.pdf (all pages), and a summary of the paper, https://the7circles.uk/alpha-from-short-term-signals/"
  - "MSCI World large and mid caps, about 1,750 stocks, December 1985 to December 2021, signals ranked within region, long top quintile minus short bottom quintile, six-factor alpha a year, costs 25 bp per trade (figure read by eye): single signals about 6% gross, -2.5% net; composite about 12% gross, 3.5% net; composite bought in the top 10% and held to the top 50%, about 11.5% gross, 6.5% net. Break-even cost of the plain composite above 30 bp; turnover near 1,800% a year. Summary only: long-only about half of long-short; survives a delay of some days; weaker in North America than in Europe. No US or largest-stock figure was seen"
  - "Against, the desk's records: same_month_stocks (rank correlation -0.003 among S&P 500 members 2005 to 2018, premium absent from 2012); Dai et al. 2023 Table A2 (one-month industry momentum 0.09% a month, t 0.34, from May 2001)"
role: alpha
universe: S&P 500 members as of each date with a raw close above 5 USD, a 60-session median traded dollar volume above 20M USD, 22 closes to the decision day, a company number and a dated industry
dataset: "data/store daily stocks and meta/sp500_membership.csv; ext/us_stocks_delisted for members without a store series; ext/sec_fundamentals: ZipLime sec-8k-events, industry-classification and security-master"
dev_start: 2011-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: us_published_parts
    dataset: "ext/jkp portfolios__usa_all_factors_monthly_vw_cap (ret_1_0, ivol_ff3_21d, seas_1_1an, seas_2_5an, seas_6_10an) and ext/french 49_industry_portfolios, value weighted, monthly"
    start: 1951-07-31
    end: 2025-12-31
    reason: no test has read ret_1_0 or ivol_ff3_21d of this set or sorted industries on one month; seas_1_1an and seas_2_5an were read only inside eq_composite's average
    ppy: 12
    grid: {}
    costs: text
    cash: text
    lag: 0
  - name: developed_ex_us_parts
    dataset: "ext/jkp all_regions_all_factors_monthly_vw_cap, location developed, the same five factors"
    start: 1988-08-31
    end: 2025-12-31
    reason: no test has read these regional series
    ppy: 12
    grid: {}
    costs: text
    cash: text
    lag: 0
benchmark: the equal weight of all eligible stocks, reset monthly; SPY beside it
factors: [mkt_rf, smb, hml, rmw, cma, mom, st_rev]
headline: grid_average
grid: {}
costs: {bps: {SPY: 2, "*": 5}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: equal weights over all names held, reset at every monthly fill, long only, fully invested, no leverage
max_tier: B
falsified_if:
  - "locked period: the mean monthly rank correlation between the composite and the return from one fill to the next is not positive"
  - "locked period: the book's mean monthly net return at double cost (10 bp a side) is not above that of the equal weight of all eligible stocks"
---
# short_term_mix: four fast signals, traded slowly

**Why this test.** Rule 2 of `hunt_recent_papers.md`. The paper's fifth signal, analyst revisions, is not
available.

**What a composite can add.** Small, nearly unrelated rank correlations add up: four average signals give about
twice the correlation of one. It cannot make something out of zeros. Seasonality showed nothing here before 2019,
industry momentum is weak after 2001, the reversal is untested here.

**Prior.** 0.55 that the locked rank correlation is positive; 0.35 that the book beats the equal weight at double
cost; 0.05 that the correlation has t of 2 or more. Expected lead -1 to +1.5 points a year net.

**Mechanism.** Hurried sellers pay for the reversal; industry news spreads slowly; lottery buyers overpay for
jumpy stocks.

**Exact rule.**
- *Timing.* Decision day t: the last NYSE session of each month, first 31 December 2010. Orders fill at the close
  of the next session (lag 1).
- *Code.* `data.fetch` and `rule.market_of` of `scripts/nl/tests_reversal_lowturn/` (the joined panel with rules
  R1 and R2; its company, industry and filing definitions).
- *Universe U(t):* its peer set P(t), as in `universe` above.
- *Group* of a stock: its industry if U holds at least 5 of it, else its sector (same threshold), else all of U.
- *Reversal* A = -(IRR - X): IRR is the 21-session return minus the mean of the others in the group; X is the
  compound return over the sessions d0-1 to d0+1 of a results filing (8-K item 2.02) inside the last 21 sessions,
  minus SPY's, 0 without one; only filings with d0 on or before t (`industry_relative`, `window_sessions`,
  `announcement_return`).
- *Industry momentum* B: the mean 21-session return of the group, the stock included.
- *Seasonality* C: m is the calendar month after t. Monthly return as `month_returns` of
  `tests_same_month_stocks` on these closes; x = that return minus its mean over the stocks of U(t) that have it.
  C = mean of x for month m in the years 1 to 10 back, values present, at least 5.
- *Low own risk* D = minus the standard deviation of the residuals of the stock's last 21 daily returns regressed
  (with constant) on SPY's.
- *Score:* each signal as a percentile rank in U(t) (average rank for ties, higher is better, (rank - 0.5)/n);
  a missing C is 0.5. Composite = mean of the four.
- *Holding rule:* order U by score (ties by column name). Buy a stock that is in the first ceil(0.1 n). Keep a
  held stock while it is in the first ceil(0.5 n); sell it when it falls below or leaves U. Equal weights over all
  names held, reset at each fill.
- *Costs and endings:* 5 bp a side, 10 bp beside. Missing price `hold`. A series that ends while held takes -30%;
  0% and -100% beside it.

**Departures from the paper.** Long only, one US index, four signals; earnings days taken out of the reversal;
own risk against SPY, because factor files arrive weeks late.

**Comparisons, each a registered row, both periods, 5 and 10 bp.** (1) SPY. (2) Equal weight of U. (3) to (6) Each
signal alone under the same holding rule (C: only stocks with a value). (7) The composite with full monthly
replacement: the top tenth, nothing kept. (8) The composite with plain IRR in place of A.

**Readings, in this order.** (1) Data check; look-ahead probe. (2) Before any book return: monthly Spearman
correlation over U of score at t with the return from the fill after t to the next fill, composite and each part;
mean, Newey-West t, bootstrap interval; correlations between parts; a month belongs to the period where that
return ends. (3) Names held, turnover, cost, also for comparison 7. (4) Net return, excess Sharpe, paired
block-bootstrap differences, alpha against equal weight, SPY and seven factors, largest loss, beta, other
delisting returns, whole shares at USD 100,000.

**Periods.** 2011 to 2018 counts neither for nor against (missing failed companies favour a reversal); from 2019
judges. Not blind: desk tests have read these stocks and two signals.

**Replication** (one read, by another agent). No longer set has the composite; the parts' published long
sides, equally weighted, monthly. US: favourable JKP tercile minus the mean of the three, for ret_1_0 (tercile 1),
ivol_ff3_21d (1) and seasonality (3; mean of the horizons present); industries: the 10 of 49 French industries
with the highest last month minus the mean of all. Developed ex US: the same JKP factors (long minus short,
signed), no industry part. Gross, formed at the close where the return starts: flattering. Eras: to 1985, 1986 to
2011, from 2012. Reported, not a falsifier.

**Power** (assumed correlation spread 0.11). 95 locked months detect 0.023 at t 2; the book's lead cannot be
decided.

**Data granularity.**
- *Decided on:* daily closes and volumes to t, filing dates and acceptance times, dated industries. No open, high,
  low or intraday price.
- *Filled as:* closing-auction orders by 15:50 New York time on the session after t; the store has these closes.
- *Coarser than needed:* estimated acceptance times may shift a reaction day by one session, still inside the
  window. JKP and French are monthly at lag 0.

**Data warnings.** Delisted set: origin doubtful, no delisting returns, split rows missing before 28 March 2014.
Filings and industries are third-party builds. Delisted names lack 5 years of history until 2016 (neutral C).

**Trials.** 1 rule; at most 60 registry rows.

**If this version disappoints** (A13, own id, one change): drop seasonality.
