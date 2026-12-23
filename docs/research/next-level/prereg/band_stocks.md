---
id: band_stocks
title: Noise-band intraday trend on Nasdaq-100 stocks, slots to the strongest signals, long and flat
team: wave 4, on the owner's order of 23 Dec 2026; second version of intraday_band (amendment A13)
published_evidence:
  - "Zarattini, Aziz, Barbon 2024, Beat the market: an effective intraday momentum strategy for S&P500 ETF (SPY), SSRN 4824172: the band rule on SPY, not on single stocks; sources and replications as in intraday_band"
role: alpha
universe: stocks in the Nasdaq-100 on the day (point in time, delisted members included)
dataset: "Databento 1-minute trade bars with volume (stocks: Nasdaq prints; QQQ: NYSE Arca) and cross prices, through quantdesk/minute_store.py; ndx100_membership.csv; T-bill"
dev_start: 2018-05-01
dev_end: 2022-12-30
locked_start: 2023-01-03
locked_end: 2026-12-22
replication:
  - name: iwm_dia_2018_2026
    dataset: "Databento 1-minute NYSE Arca bars of IWM and DIA"
    start: 2018-05-01
    end: 2026-12-22
    reason: no band rule has been run on the minute bars of either fund
    grid: {}
    costs: {bps: 1, borrow_bps: 50, financing_spread: 0.025}
benchmark: QQQ
factors: []
headline: grid_average
grid: {slots: [5, 10, 20, 40]}
costs: {bps: 2, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "per slot, shares fixed at entry: (equity / slots) x min(1.5, 2% / 14-day daily volatility) / day's open"
alpha_t: 3.0
max_tier: B
side_reads:
  - name: after_the_paper
    dataset: "the same stock minute bars"
    start: 2024-05-01
    end: 2026-12-22
    ppy: 252
    lag: 1
falsified_if:
  - on the locked period the mean excess return before any cost is not above zero
  - on the locked period the break-even cost per side is below the stated 2 bp
  - on the locked period at base cost the mean excess return is below that of the equal-weight members held at the book's average exposure (this reading decides)
---
# band_stocks: the noise band on the stocks that move most

**Hypothesis.** A move outside its usual range for the time of day continues until the close in single Nasdaq-100
stocks too, and the largest such moves (news, one-sided orders) pay single-stock costs.

**The one change against `intraday_band`.** Its two funds become the index members, with limited slots for the
strongest signals. From this follow 2 bp a side instead of 1 and the wave's fill (close of the next minute, not open).

**Prior.** 0.30 that the locked excess return is above zero at base cost, 0.20 that it beats the members twin, 0.05 of
Tier B. Against it: the parent's turnover of 320 a year would cost 6.4% a year at 2 bp; the parent failed after
May 2024; the source never tested stocks.

## Costs, first

Per side, on traded value: **base 2 bp, double 4 bp**. Labelled rows: 1 bp; the parent's per-share model (0.0135
dollars a share); 100,000 USD in whole shares at the raw price with 1 USD an order. No quotes exist. Registered reading:
**break-even cost per side**.

## Data and granularity

**Needed:** to decide, minute bars with volume up to the check and 14 earlier sessions; to fill, the next minute and
the closing cross. **Available:** May 2018 to 22 Dec 2026. Only regular-session bars are used (09:30 to 15:59; early
close to 12:59). Volume and VWAP are Nasdaq's share of the tape. Prices are split-adjusted, not for dividends.

## Exact rule

- **Checks** every 30 minutes from 10:00 to 15:30 (early close: to 12:30). At check T only bars stamped before T count.
  P = close of the last such bar.
- **Open** = open of the first bar, which must be stamped before 09:35, else the name is out that day. **Previous
  close** = close of the last regular bar of the session before.
- s(HH:MM) = mean of |P(HH:MM) / that day's open - 1| over the last 14 sessions that have the minute before HH:MM, all
  within 20 sessions.
- Upper = max(open, previous close) x (1 + s). VWAP = volume-weighted mean of (high + low + close) / 3 over today's
  bars before T.
- **Signal at T:** P > max(Upper, VWAP). **Strength** = (P / max(open, previous close) - 1) / s: the move in units of
  the usual move, above 1 whenever there is a signal.
- **Candidate at T:** a member that day, signal at T, not held, 14 daily returns, and a bar stamped T-5 or later.
- **Slots, strictly in time order.** At each check: first, every held name without a signal is sold, which frees its
  slot (a held name with no bar since T-5 is kept). Then free slots go to the candidates of this check in order of
  strength (tie: ticker). A held name is never pushed out or resized. No slot is held back: nothing
  after T enters the choice. A candidate left without a slot, or sold earlier, competes again at
  any later check while its signal holds.
- **Fill:** close of the bar stamped T, else the next one (none: no entry; an unsold name leaves at the cross).
- **Exit:** everything still held is sold in the closing cross (order placed by 15:50; unconditional). Missing cross:
  last regular bar.
- **Size:** (equity at yesterday's close / slots) x min(1.5, 2% / v) / open, in shares; v = standard deviation of the
  14 daily returns of closing prices to the day before. Gross never above 1.5; nothing overnight; equity earns the
  T-bill rate. Two share classes of one company are two names.

## Periods and replication

Development 1 May 2018 to 30 Dec 2022, results from the first day with a full band. Locked 3 Jan 2023 to 22 Dec 2026,
read once. **Not blind, Tier B at most:** the parent read these years on SPY and QQQ, and the source covers data to
April 2024. The member bars have not been read by any version.

**Replication:** IWM and DIA, half each, the per-name rule without selection, 1 bp a side. Not SPY and QQQ: the
parent read them.

## Comparisons (registered rows, both periods)

1. QQQ buy and hold.
2. The parent on QQQ over the same days, its own fill and 1 bp; and again with this file's fill.
3. **Members twin:** all members of the day, equal weight, close to close, at the book's average exposure
   (time-weighted over session minutes), no cost.
4. The same held open to close only, so that the overnight return is out of both.
5. **Plain form, no selection:** every signal is taken, each at 1 / (number of members) of the account, also scaled to
   the headline's average exposure.
6. The published long and short form (short if P < min(Lower, VWAP), Lower mirrored; one slot list, strength by size).

**Readings.** Mean excess return and Sharpe with block-bootstrap intervals, the four cells, difference to comparisons
3 to 5, alpha and beta to QQQ, largest loss, trades a day, time in market, gain by check time, year table, share of
the gain from the best 10 days and top 5 names, break-even.

**Power.** Four locked years: Sharpe standard error about 0.5, so below about 1.0 is not distinguishable from zero
(80% power: 1.4). The sample mainly shows whether costs consume the gross result.

**Trials.** At most 40 rows; the deflated Sharpe counts the parent's rows too. **A later version** would change one
thing, for example admitting only names with unusual opening volume.
