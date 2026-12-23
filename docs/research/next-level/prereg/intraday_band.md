---
id: intraday_band
title: Noise-band intraday trend on SPY and QQQ, long and flat, gone by the close
team: wave 3, on the owner's choice of 23 Dec 2026
published_evidence:
  - "Zarattini, Aziz, Barbon 2024, Beat the market: an effective intraday momentum strategy for S&P500 ETF (SPY), SSRN 4824172, version of 3 February 2025 (read: sections 2 to 4.6, tables 1 to 6): SPY May 2007 to April 2024, 19.6% a year, volatility 14.3%, Sharpe 1.33, largest loss 25%, beta -0.07"
  - "Paz Serpa 2026, independent replication (read: repository README): matches in sample (Sharpe 1.34); May 2024 to March 2026 Sharpe 0.39, 4.8% a year"
  - "curupira.dev 2026, the same rule on US500 and US100 CFD bid and ask minutes 2013 to 2026 (read: the post): since May 2024 US500 -2.0% a year at quoted spreads, US100 +12.8%"
  - "giovannibrusco 2026, replication on SPY and ES (read: repository README): Sharpe 1.11 in sample, about 0 recently"
role: alpha
universe: SPY and QQQ, each half of the account
dataset: "data/store/intraday, 1-minute trade bars with volume, regular session, SPY and QQQ; ext/etf_daily for buy and hold; T-bill"
dev_start: 2016-01-04
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication:
  - name: dax_cfd_2013_2026
    dataset: "data/store/intraday/_iGDAXI, Dukascopy Germany 40 CFD 1-minute bid bars"
    start: 2013-10-01
    end: 2026-12-11
    reason: the bars were read by the desk's opening-range and last-half-hour rules, never by a band rule
    grid: {}
    costs: text
benchmark: SPY
factors: []
headline: grid_average
grid: {fund: [SPY, QQQ]}
costs: {bps: 1, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "shares fixed at the open: equity x min(1.5, 2% / 14-day daily volatility) / open"
max_tier: B
side_reads:
  - name: after_the_paper
    dataset: "the SPY and QQQ minute bars"
    start: 2024-05-01
    end: 2026-12-11
    ppy: 252
    lag: 1
falsified_if:
  - on the locked period at base cost the mean excess return a year is not above that of the funds held at the book's average exposure
  - on the locked period the mean excess return at double cost is negative
  - on the locked period the break-even cost per side is below the stated 1 bp
---
# intraday_band: follow a move that leaves its usual range, out by the close

**Prior** (the owner chose the test). 0.35 that the locked mean excess return is above zero at base cost; 0.15 that
it beats the twin; 0.05 of Tier B or better. Against it: the opening range on QQQ lost about two thirds of its gross
result to costs (`open_us_orb`, lesson 12); first-half-hour momentum showed nothing (`x_intraday_momentum_us`); the
rule gives up the overnight return (`x_overnight_only`); replications report decay.

**Mechanism claimed.** An unusually large move shows an order imbalance that continues, helped by dealers' hedging.

## Costs, first

Per side, on traded value: **base 1 bp, double 2 bp**, as in the desk's earlier minute test. Labelled rows: **best
case** 0.5 bp; the desk's per-share intraday model (half a one-cent spread, 0.005 slippage, 0.0035 commission, dollars
a share); the paper's 0.0045 dollars. The store has no quotes. Registered reading: the **break-even cost per side**
(excess return zero; equal to the twin).

## Data granularity

**Needed:** to decide, minute bars with volume up to the check and the previous 14 sessions; to fill, the price just
after it.

**Store.** SPY and QQQ from 4 Jan 2016 to 11 Dec 2026, 2,752 sessions, 22 early closes (at most 210 bars). Of 2,730
full days, 2,723 (SPY) and 2,724 (QQQ) have all 390 bars; 74 and 115 minutes are missing in all. No bar lacks volume.
No bars before 2016.

**Exact rule**, per fund:
- Checks every 30 minutes from 10:00 to 15:30 (early close: 12:30). The price P is the close of the last bar complete
  at the check (stamped at least one minute before it).
- s(HH:MM) = mean over the previous 14 sessions that have that minute of |P(HH:MM) / that day's open - 1|. The open is
  the open of the first bar.
- Upper = max(open, previous close) x (1 + s); Lower = min(open, previous close) x (1 - s). Previous close is the last
  bar's close, not adjusted for dividends.
- VWAP = volume-weighted mean of (high + low + close) / 3 over today's complete bars (the paper gives no formula).
- Position after each check, as published: long if P > max(Upper, VWAP); short if P < min(Lower, VWAP); else flat.
  **Headline: long or flat.**
- Fill: market order at the **open of the next bar** (stamped at the check time, or the next existing one), never the
  bar that gave the signal. A held position is not resized.
- Out at the close of the session's last bar.
- Size: shares fixed for the day = equity at yesterday's close x min(1.5, 2% / v) / open; v = standard deviation of the
  fund's previous 14 daily returns. No overnight position, so no financing; equity earns the T-bill rate.

**Coarseness and its bias.** The closing auction is missing (last bar against official close: about 1 bp); a
market-on-close order must be sent before 15:50. A minute's first trade as a retail fill flatters by up to
spread and delay.

**Bench.** `bench/intraday.py` takes only signals from bars complete 20 minutes before the close, filled at that
close; it cannot trade inside the day. The developer adds in the test folder a fill simulator from
`panel.extra["bars"]` to daily net, double-cost and excess returns, with a look-ahead probe (change every bar from a
check on; positions and fills up to it must not change), a hand-computed test with an early close and a missing
minute, registry rows (`bench.registry`) and statistics (`bench.stats`). `lag` 1 here means the next minute.

## Periods and replication

Split as in `dip_overlay`. **Not blind:** these bars were read to 2026 by
other rules, the paper's sample covers the data to April 2024, and replication figures after it are quoted above.
Side read: May 2024 on.

**DAX set:** same rule; session 09:00 to 17:30, checks 09:30 to 17:00; from October 2013. CFD tick volume is zero in
29% to 64% of bars in 2013 to 2015 and is not exchange volume, so the VWAP is replaced by the equal-weighted mean of
(high + low + close) / 3. Cost 1.5 index points a side (the desk's 3 points a round trip), double 3. Bid quotes only.

## Comparisons (registered rows, both periods)

1. Buy and hold of SPY and QQQ, half each (and SPY alone).
2. **The twin:** the same funds held close to close at the book's average exposure (time-weighted over session
   minutes, flat minutes as zero).
3. The published long and short form at the 1.5 cap.
4. The paper's sizing (cap 4), long-short and long-flat.
5. The plain form: constant size 1 without volatility sizing.
6. `open_us_orb` from its record, not rerun.

**Account.** Shorting needs a margin account; that the owner can use one with US funds from Germany is not verified.
Hence the long-and-flat headline (also lesson 6).

**Readings.** Mean excess return and Sharpe with block-bootstrap intervals, difference to the twin, alpha and beta to
SPY, largest loss, trades a day, time in market, long and short legs, year table, break-even.

**Power.** About five locked years: the Sharpe standard error is near 0.45, so only a Sharpe above about 0.9 is
distinguishable from zero. The sample can decide whether costs consume the gross result.

**Trials.** At most 40 rows. **If it disappoints:** a second version changes one thing, for example trading only when
VIX is above its one-year median.
