---
id: ath_trend
title: "Buy an index member at a new all-time high and hold it until it closes about ten average daily ranges below its high"
team: lead (design by a test agent), on the owner's request of 23 Dec 2026
published_evidence:
  - "Wilcox, Crittenden 2005, Does trend following work on stocks?, Blackstar Funds white paper, November 2005, https://www.cis.upenn.edu/~mkearns/finread/trend.pdf (read in full, 20 pages): 24,000 US securities with delisted, 1983 to 2004, as-traded price at least 15 USD; entry at the open after a close at or above the highest close in the stock's history, exit at the open after a close below a 10-ATR trailing stop; 18,000 trades net of 0.5% a round trip: 49.3% winners, average gain over average loss 2.56, average trade +15.2%, average holding 305 calendar days; stops of 8 to 12 ATR 'no material differences'; 74 to 1,668 positions on average per year; portfolio sizing not disclosed ('new entries are never skipped')"
  - "Zarattini, Pagani, Wilcox 2025, Does trend following still work on stocks?, version of 17 January 2025, SSRN 5084316, https://concretumgroup.com/wp-content/uploads/2026/02/Does-Trend-Following-Still-Work-on-Stocks.pdf (read in full, 37 pages; the 6 January version beside it): all US stocks with 24,000 delisted, 1950 to 2024, 66,000 trades net of 0.5%: 43.9% winners, average +0.50 initial risks (winners +1.90, losers -0.70), under 7% of trades make all the profit, 0.39 before 2005 and 0.31 after. Portfolio on Russell 3000 members, 1991 to October 2024, weight 30% / 42-day volatility / max(200, holdings), leverage to 2, resized daily, about 640 holdings and 115 to 120% exposure on average: 15.0% a year gross against 11.2%, Sharpe 0.85 against 0.54, largest loss 32% against 55%, alpha 6.2%, beta 0.66; net with 100,000 USD 2.5% a year, 13.0% with a turnover control that is not disclosed"
role: alpha
universe: S&P 500 members as of each date, one share class per company, as-traded close above 10 USD, at least 1,260 closes in the store
dataset: "data/store daily stocks (open, high, low, close) and meta/sp500_membership.csv; from 2011 also ext/us_stocks_delisted for members without a store series, joined by tests_ndx_leaders/stock_join.py with rules R1 and R2 of learned_weights_v2; SPY from ext/etf_daily"
dev_start: 2005-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: five_foreign_indices
    dataset: "ext/intl_stocks, members as of each date of FTSE 100, DAX, CAC 40, Nikkei 225, S&P/TSX 60, daily bars with high and low"
    start: 2006-01-02
    end: 2026-12-18
    evaluate_from: 2011-03-01
    reason: read once each by tech_momentum, risk_layer, ndx_leaders and learned_weights_v2 for rankings and stops on momentum books; no new-high entry and no hold-until-stopped rule was run on it. A panel of survivors, so it can falsify and cannot confirm
    costs: text
    cash: text
benchmark: SPY
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {stop_atr: [8, 10, 12]}
costs: {bps: {SPY: 2, "*": 5}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: 40 slots; an entry takes 1/40 of the account's value at the previous close and is never resized; no leverage (an entry that would lift the positions above 100% of the account is not made); idle cash earns the T-bill rate
max_tier: B
falsified_if:
  - "locked period: the book's net compound return is not above that of SPY and T-bills held at the book's average exposure, or its excess Sharpe is not above SPY's"
  - "locked period: the mean of the three cells' excess Sharpe ratios is not above that of the same book with a 3-ATR stop (then the width of the stop adds nothing)"
  - "locked period: the mean over the three cells of the cell's excess Sharpe minus the mean excess Sharpe of its ten random-entry books is not positive (then the new high adds nothing to the exit rule)"
  - "foreign set, from March 2011: the pooled book's net return is not above the equal weight of the same members held at the book's exposure, or the second or third comparison fails there"
---
# ath_trend: buy new all-time highs, sell only after a large fall

**Why this test.** System 1 of `docs/research/lines/high_return/notes/hunt_trend_systems.md`. Both papers were
read in full for this file. Closest entries and what differs: `qm_breakout`, `swing_sp500`, `swing_ndx100`
(stop-order entries, stops of 1 to 3 ranges, days to weeks; all lost); `risk_layer` (stops laid over monthly
momentum books: three ranges cost 0.25 of Sharpe, a 15% stop about two points a year); `tech_momentum` (weekly
trend filters, no better than plain momentum); `trend_restart` (futures); `idea_x3c` (this idea, rejected unread
for 650 holdings and an undisclosed turnover rule). Here the stop is the only exit, nothing is re-ranked or
resized, and positions last months to years.

**Prior.** 0.25 that the first falsifier is survived; 0.6 for the second; 0.5 for the third. Against: the paper's
own Table 1, compounded by me, gives +45% for its gross portfolio in 2019 to 2023 against +102% for the market
(2020: -0.1% against +24.1%), its edge is stated for 3,000 stocks, and for an index member ten ranges are only
about 13 to 31% (median daily range 1.4 to 3.7% of the price by year), close to the stop `risk_layer` found costly.

**Mechanism claimed.** Holders sell at the old high; a few stocks become very large winners; the stop removes
the rest cheaply.

**Exact rule.** Prices from `joined_panel("sp500", end, with_bars=True)`, imported, then R2; P = total-return close,
H and L = high and low on the same basis.
- *Range.* TR(t) = max(H(t), P(t-1)) - min(L(t), P(t-1)). ATR(t) = plain mean of the last 42 TR (at least 30
  present).
- *High.* A(t) = highest P from the series' first close through t.
- *Signal* at the close of t: member on t, first share class (list of `config/research/ndx_leaders.yaml`),
  as-traded close above 10 USD, at least 1,260 closes through t, neither held nor on order, P(t) >= A(t-1).
  First possible signal: 6 Jan 2005.
- *Entry.* Bought at the close of t+1 if, after that day's sales, fewer than 40 positions are open and the
  positions, marked at the close of t, plus 1/40 do not exceed the account. Several signals: highest
  P(t-21)/P(t-252) - 1 first, ties by ticker. A signal without a slot lapses; the stock can signal again on
  any later new high, also after a stop.
- *Stop.* S(t) = max(S(t-1), A(t) x (1 - ATR(t)/P(t))^m), m = `stop_atr`, started on the signal day. From the fill
  day on: P(t) < S(t) sells at the close of t+1. No other exit; a member that leaves the index is held until
  stopped.
- *Costs* 5 bp a side, double beside. A series that ends while held: -30% (`delisting`); 0% and -100% beside.
- *R1.* A hole of at most two sessions in a delisted-set series carries the last close for the counts; a day
  without its own close gives no signal, no range and no stop decision; orders wait (`missing="hold"`).

**Mine, not the papers'.** The papers hold every signal (640 names on average) and never skip an entry. The 40
slots are the 2025 floor of 200 names scaled from 3,000 stocks to 500; the momentum order among signals is the
hunt note's. Equal slots without leverage replace volatility sizing with leverage. The papers trade at the
next open; their 1 million USD volume floor is not applied (every member passes it, a judgement). *Universe:*
the papers use thousands of stocks, small ones included. The desk knows the members of each date only for the
S&P 500 (2000) and the Nasdaq-100 (2007), and has free prices of delisted stocks only from 2011.

**Comparisons, each a registered row.** (1) SPY. (2) SPY and T-bills at the book's mean exposure of the period,
a yardstick known afterwards. (3) Equal weight of all eligible members, monthly. (4) The 40 eligible members
with the highest 12-1 return, monthly. (5) The book with m = 3. (6) Random entry, ten draws a cell
(`numpy.random.default_rng(seed)`, seeds 0 to 9): on a day on which the cell's book has c signals the placebo
fills min(free slots, c) slots with members drawn evenly from the eligible ones it does not hold; same stop
with the highest close since the draw day in place of A. (7) No slots, the papers' breadth: at each month end
every stock between a signal and
its stop, at 1/max(40, N); stops sell daily. (8) The book with both fills at the next open, reported from 2008.
(9) The delisting variants.

**Readings.** Compound return and excess Sharpe against (1) and (2) with paired block-bootstrap intervals; alpha
against SPY and six factors; time invested; trades, holding period, share of winners, average gain over average
loss, result over initial risk (entry minus first stop), share of the total from the best 5% of trades; turnover
and cost; largest loss;
2008 (survivors), 2020, 2022; entries whose slot of 2,500 USD buys no whole share.

**Data granularity.**
(a) *The high.* The store starts on 3 Jan 2000, so A is the high since 2000, and since 2011 for delisted-set
series. Five years of closes are required before a signal. Against a true all-time high this gives more and
earlier signals in stocks that peaked before 2000; by 2019 at least 8 and mostly 19 years stand behind A.
Delisted-set series cannot signal before January 2016.
(b) *The stop.* The papers use no intraday stop: decided on the close, traded at the next open. Here both fills
are the next close (order by 15:50), 6.5 hours later; direction unknown, measured by row 8 (opens are doubtful
before 2008). Against a stop order working in the session, which the store cannot simulate for stocks, a
close-based stop gives back more on a day of a gap or a fall (8% of the paper's trades lost more than their
initial risk) and is not shaken out by an intraday low.
(c) *The range.* Counted today, no return computed: every member day with a close has a high and a low in
2000 to 2026 (two lows missing), none inverted; bars without any wick 1.6% in 2000, 0.2% or less from 2011.
Abroad every close has both.

**Periods.** Not blind. Development shows and does not judge: 277 of about 500 members can signal in 2005, 381 in
2015, and before 2016 all are survivors, which flatters every stock book against SPY. The locked period decides
(483 to 490 of about 505 can signal).

**Replication** (one read, another agent). Per country the same rule on its own sessions and currency, 8 slots,
no price floor, 10 bp a side, local call money, holes as in `tech_momentum`; first signals December 2010 to
February 2011; pooled = mean of the five daily excess returns, a closed market 0. Comparisons 3 to 6.
**No long history exists for a single-stock rule on free data**; the papers' samples (1950 and 1983) stand
for it. George and Hwang's 52-week-high portfolios in `ext/osap` are a different rule and are not re-read.

**Power.** About 45 trades a year per cell if holdings last as in the papers. Against SPY the tracking error is
perhaps 9% a year: the locked 8 years detect 9 points a year, the paper claims 4 to 6. The return claim cannot be
confirmed, and nothing is learned about small stocks; the falsifiers' signs and the trade statistics can be read.

**Trials.** 3 cells and at most 45 comparison rows per period, 40 abroad: at most 140.

**If it disappoints** (A13, one change): idle slots hold SPY instead of T-bills, since the papers name cash
after crashes as the weakness.
