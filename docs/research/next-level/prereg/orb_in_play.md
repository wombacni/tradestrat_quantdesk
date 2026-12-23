---
id: orb_in_play
title: Opening-range breakout on Nasdaq-100 members in play, long and flat, gone by the close
team: wave 4, on the owner's order of 23 Dec 2026
published_evidence:
  - "Zarattini, Barbon, Aziz 2024, A profitable day trading strategy for the U.S. equity market, SSRN 4729284 (the author's abstract page read; the full text was NOT read, its host answered 403): over 7,000 US stocks, 2016 to 2023, top 20 in play, net Sharpe 2.81, alpha 36% a year"
  - "QuantConnect research post 18444 (read as an extracted summary): the rule on the 1,000 most liquid stocks, 2016 only, Sharpe 2.40, no cost or slippage modelled; a user reports that other years look poor"
  - "Against: mql5.com blog 776235 (read as an extracted summary): the authors' earlier index rule on five index CFDs, 2015 to June 2026: 0.05 to 0.13 initial risks a trade before cost, none distinguishable from zero after it"
role: alpha
universe: Nasdaq-100 members on the day (meta/ndx100_membership.csv), delisted ones included
dataset: "Databento 1-minute bars with volume and cross prices of Nasdaq-100 members, Nasdaq prints, through quantdesk/minute_store.py; T-bill"
dev_start: 2018-05-01
dev_end: 2022-12-30
locked_start: 2023-01-03
locked_end: 2026-12-22
replication:
  - name: funds_iwm_dia
    dataset: "Databento 1-minute bars of IWM and DIA, NYSE Arca prints"
    start: 2018-05-01
    end: 2026-12-22
    reason: bought on 23 Dec 2026; the desk's opening-range and band rules read minute bars of SPY, QQQ and the DAX only
    grid: {min_rel_volume: [1.0]}
    costs: {bps: 1, borrow_bps: 50, financing_spread: 0.025}
benchmark: SPY
factors: []
headline: grid_average
grid: {max_names: [10, 20], min_rel_volume: [1.0, 2.0]}
costs: {bps: 2, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "each selected name has a slot of 1/max_names of equity at the previous close; unused slots stay in T-bills; gross at most 1"
max_tier: B
falsified_if:
  - on the locked period at base cost the grid-average mean excess return is not above zero
  - on the locked period at base cost it is not above that of the exposure twin (comparison 2)
  - on the locked period, before cost, the mean result per trade in initial risks is not above that of the same rule on the names least in play (comparison 3)
---
# orb_in_play: follow the first break of the busiest openings

**Prior** (owner's order). 0.25 that falsifier 1 is passed; 0.04 of Tier B. Against it: `open_us_orb` lost to
costs, found stops of 0.05 ATR a cost trap, and busy openings hurt QQQ; `intraday_band` was weak. **Different here:**
single stocks, chosen by opening volume.

**Mechanism claimed.** News brings an order imbalance that takes longer than minutes to absorb; opening volume marks
it.

## Costs, first

Per side on traded value: **base 2 bp, double 4 bp**. For a stock with a daily range of 2.5%, the stop is 25 bp away:
a base round trip costs 0.16 initial risks, double 0.32. That is as large as the gross edge reported on indices.
Spreads are widest after the open, so 2 bp may be too low; there are no quotes. Reading: **break-even cost per side**.

## Exact rule (New York time; bars stamped at their start)

1. **Range:** bars 9:30 to 9:34: open of the first, high, low, close of the last. No 9:30 bar: skip the name.
2. **Relative volume (RV):** volume of these bars / its mean over the stock's previous 14 sessions (all 14 needed).
3. **ATR:** simple mean of the true range of the previous 14 regular sessions, from the same bars.
4. **Selection:** members with unadjusted previous close above 5 USD, unadjusted ATR above 0.50 USD and
   RV >= `min_rel_volume`; the `max_names` highest RV (ties: ticker order).
5. **Direction:** range close above open: long; below: short; equal: none. **The headline trades longs only**; slots
   of the others stay empty.
6. **Entry:** the first bar from 9:35 whose high exceeds the range high triggers; fill at the **close of the next
   bar**. Last trigger 15:48. One entry a day per name.
7. **Stop:** fill price - 0.10 ATR. The first later bar with a low at or below it triggers; fill at the close of the
   next bar. Last trigger 15:49.
8. **Exit:** otherwise the closing cross (order sent by 15:49).

Early closes shift the times in 6 to 8. A missing bar: the next existing one. A missing cross: the last regular bar's
close. Shorts mirror.

## Data granularity

**Needed:** minute bars with volume to decide; the price just after to fill. **Store:** minute bars, not yet
inspected. Coarseness and its bias:

- Nasdaq prints only: RV compares a stock with itself, so a stable share cancels; a changing share adds noise.
- Volume must be split-adjusted like prices, or every split day looks in play. The developer tests this.
- Filling a minute late: worse than a resting stop order when moves continue, better when they snap back. Stopped
  losses can exceed one initial risk.
- The paper's average-volume filter is omitted because its value could not be checked.
- Twenty of 100 large companies is far less selective than 20 of 7,000; hence the RV floor of 2 in the grid. A failure
  here does not refute the paper for small stocks.

## Periods and replication

Results start once 14 sessions exist. No one here has read these stocks' minute bars, but **not blind**: their daily
returns were read to 2026, and the paper covers 2023. Hence the cap at B.

**Funds:** ranking makes no sense on two funds: each has a slot of one half and trades when RV >= 1. SPY and QQQ are
left out because opening-range rules have read them. Weak evidence: a fund has no company news.

## Comparisons (registered rows, both periods)

1. SPY; all members at equal weight.
2. **Exposure twin:** the equal-weight members, close to close, at the book's time-weighted average exposure (flat
   minutes and nights as zero), no cost.
3. **Least in play:** the same rule on the `max_names` lowest RV, no floor.
4. Long and short, as published.
5. Resting stop orders from 9:36: filled at the level, or at the bar's open if beyond it; the stop works from the next
   bar.
6. Stop of 0.25 ATR.
7. Whole shares on 100,000 USD, at least 1 USD a fill.
8. 0.0035 USD a share as the only cost (best case).

**Why long only.** Shorting needs a margin account and borrowable shares, not verified for the owner. Long only at
gross 1 needs neither, nor intraday leverage.

**Readings.** Excess return and Sharpe with block-bootstrap intervals; trades a day, win rate, result in initial risks
(day-clustered interval), stop overshoot, exposure, turnover, alpha and beta to SPY, year table, top five names,
break-even.

**Power.** Four locked years: Sharpe standard error about 0.50; significant above about 1.0, 80% power at 1.4. With a
true net Sharpe of 1, falsifier 1 fires in about 2% of cases; falsifier 2 somewhat more often. Falsifier 3 uses
thousands of trades and is the sharpest test of the idea. A Sharpe between 0 and 1 stays undecided.

**Trials.** At most 45 rows, each with both grid keys. **If it disappoints:** a second version changes one thing: a
wider stop if row 6 shows costs were the cause, or earnings days only.
