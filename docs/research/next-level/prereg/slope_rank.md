---
id: slope_rank
title: "Clenow's Stocks on the Move: S&P 500 names ranked by regression slope times R-squared, sized by average true range, bought only in an up market"
team: "lead (design by a test agent), wave 3 of 23 Dec 2026"
published_evidence:
  - "Clenow, A. 2015, Stocks on the Move (book, not read; rules taken from the two pages below)"
  - "Koker, T. 2019, https://teddykoker.com/2019/05/momentum-strategy-from-stocks-on-the-move-in-python/ (read: rules)"
  - "TuringTrader, https://turingtrader-com.web.app/portfolios/clenow-stocks-on-the-move (read: rules; its performance table did not load)"
  - "Against: QuanterLab retest, https://quanterlab.com/research/clenow-s-stocks-on-the-move-tested-apart-ten-years-after-the-book (read)"
role: alpha
universe: S&P 500 members as of each decision date, one share class per company, a close in at least 100 of the last 102 sessions
dataset: "data/store daily stocks (high, low, close) and meta/sp500_membership.csv; ext/us_stocks_delisted for member intervals without a store series; ^GSPC from ext/index_daily; SPY from ext/etf_daily"
dev_start: 2002-01-02
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
warmup_days: 520
replication:
  - name: five_foreign_indices
    dataset: "ext/intl_stocks, members as of each date of FTSE 100, DAX, CAC 40, Nikkei 225, S&P/TSX 60, daily high, low and close"
    start: 2006-01-02
    end: 2026-12-18
    evaluate_from: 2008-01-02
    reason: "read by tech_momentum, risk_layer, ndx_leaders and learned_weights_v2 (and, being written now, ath_trend) for other rules; no regression-slope ranking or range sizing was run on it; survivors only, so it can falsify and cannot confirm"
    costs: text
    cash: text
  - name: french_49_industries_1927_1999
    dataset: "ext/french 49_industry_portfolios_daily, value weighted; market Mkt-RF plus RF"
    start: 1926-07-01
    end: 1999-12-31
    evaluate_from: 1927-07-01
    reason: "no slope ranking was run on industry histories; ind_trend read the 48-industry daily file from 1946 for a channel rule; long history of complete portfolios, not tradable, an adaptation of the rule"
    costs: text
    cash: text
benchmark: SPY
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {resize_phase: [0, 1]}
costs: {bps: {SPY: 2, "*": 5}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: weight = 0.001 x close / ATR20 per name, no leverage, idle cash at T-bills
alpha_t: 3.0
max_tier: B
falsified_if:
  - "locked period: the headline's mean daily net return at double cost, minus that of SPY held with T-bills at the headline's average exposure, is not positive. Development counts neither for nor against"
  - "locked period: the headline's excess Sharpe ratio at double cost is not above that of the plain 12-1 momentum row"
---
# slope_rank: Stocks on the Move, as published

**Why this test.** System 5 of `hunt_trend_systems.md`. Closest records: `mom_rot_sp500`
(ranks past return, 5 names, monthly; its trend filter lowered the information ratio), `ndx_leaders` (own move
against the index, 10 names, a 10/25 band, monthly, fully invested), `risk_layer` (volatility sizing and index
filters on other books; no gain beyond holding less). New: the score, range sizing,
a buy-only filter, weekly exits.

**Against.** QuanterLab's variant (monthly, 20 names held while in the top 100, inverse volatility, 0.1% cost) made
7.5% a year in 2015 to 2025 against 13.4% for SPY; without its market rule 9.9%; ranked on speed alone 5.8%. Its early lead came mostly from 2008. Not as published.

**Prior.** 0.15 that the headline beats SPY at equal exposure from 2019; 0.70 that its largest loss is smaller than
SPY's; 0.02 that alpha has t of 3. Expected: less return than SPY, smaller falls.

**Mechanism.** A steady rise is noticed more slowly than a jumpy one; range sizing keeps volatile names small.

**Exact rule.**
- *Days.* Fill day F: each week's Wednesday, or the next session if closed; decision day d = the session before F.
  Orders fill at the close of F (lag 1).
- *Panel.* `tests_ndx_leaders/stock_join.joined_panel("sp500", end, with_bars=True)`, second share classes dropped,
  then R1 (a hole of at most two sessions in a delisted-set series carries the last high, low and close) and R2
  (`tests_learned_weights_v2`; high and low rescale with the close).
- *Score.* Ordinary least squares of ln(close) on t = 0..89 over the 90 closes to d, slope b;
  score = (exp(252 b) - 1) x R-squared. All members with a score are ranked, ties by ticker; the top fifth is the
  best floor(N/5).
- *Disqualified:* close below the mean of the last 100 closes, or any one-day close-to-close move above 15% in
  absolute value among the last 90.
- *ATR20.* Mean over 20 sessions of max(high - low, |high - previous close|, |low - previous close|).
- *Each week, in this order.* (1) Sell a holding that is outside the top fifth, closes below its 100-day mean, or
  has left the index. (2) In resize weeks (weeks counted from Monday 1 Jan 2001; phase = count mod 2) set every
  holding to 0.001 x C / ATR20 of equity, all scaled down pro rata if the sum exceeds 1. (3) If ^GSPC closes above
  its 200-day mean, walk down the top fifth and buy each name not held and not disqualified at that weight; stop at
  the first that does not fit into the cash. No forced sale on the index filter; weights drift in between.
- *Headline:* mean of the two resize phases.
- 5 bp a side, also doubled. Missing price: hold. A held series that ends: -30%, with 0% beside it.

**Comparisons, each a registered row in development and locked.**
1. SPY, total return.
2. SPY and T-bills at the headline's average exposure (frozen from development; in the locked period also its own).
3. *Equal weight:* the headline's names each week at equal weights summing to the headline's exposure.
4. *No index filter:* the headline without the condition in step 3.
5. *Plain 12-1:* at each month's first decision, the best names by P(d-21)/P(d-252) - 1 among members with 253
   closes, as many as the headline then holds; each week equal weights summing to the headline's exposure.
6. The `ndx_leaders` board rule on S&P 500 members, unchanged, over these periods.

**Readings.** Headline minus rows 2 (system), 3 (sizing), 4 (filter) and 5 (ranking), with block-bootstrap
intervals, at base and double cost; largest loss against rows 1 and 2; turnover, names, exposure, years.

**Replication** (one read each, by another agent; rows 2 to 5 with the set's market in place of SPY).
- *Foreign:* rule unchanged per index, no R1/R2; market and filter = the equal-weight basket of members as in
  `ndx_leaders`; 10 bp a side and local cash as in `tech_momentum`; pooled as the mean of the five books' excess
  returns.
- *Industries:* close-only levels, so ATR20 = mean absolute daily change over 20 sessions (smaller than a true range:
  larger positions, fewer names); all other numbers unchanged; filter on the market level; no leaving of the index.

**Data granularity.**
- *Decided:* daily high, low and close through d, the index close, membership as of d. No open or intraday price.
- *Filled:* close orders placed by 15:50 New York on F. As the book: Wednesday trades on Tuesday's data.
- *In the store:* daily high, low and close for every member day of the joined panel, 2000 to 2026.
- *Coarser:* industries lack highs and lows (direction above); membership counts from the effective day (new names
  ranked late); no delisting returns.

**Data warnings.** Not blind: momentum on these members was read to 2026. Before 2011 survivors only
(about half the members in 2002), which flatters every stock row and not SPY. The delisted set is of doubtful
origin. Membership is Wikipedia's change log, patched.

**Power.** At an assumed 9% tracking error against row 2, eight locked years detect about 9 points a year: a return
gain is probably undecidable.

**Trials.** At most 80 registry rows.

**If the first run disappoints** (A13, one change per version, this file as parent): keep a holding while it ranks
in the top 100 (QuanterLab's band); or decide monthly.
