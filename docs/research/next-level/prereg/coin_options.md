---
id: coin_options
title: "Straddles on coins sold at the volatility sellers really got: SOL, XRP, BNB and Bitcoin, Ether, January 2025 to December 2026"
team: "lead session of 28 Dec 2026, on the owner's request for volatility strategies in markets with few large participants"
published_evidence:
  - "Carr, Wu 2009; Bollerslev, Tauchen, Zhou 2009, variance premium of shares (memory)"
  - "Alexander, Imeraj 2021, Bitcoin variance premium (memory)"
role: alpha
universe: "options on SOL, XRP, BNB (group small) and BTC, ETH (group large) on Deribit, 20 to 45 days to expiry, near the money"
dataset: "Deribit option trades near the money"
dev_start: 2024-12-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "zero after costs: hedged daily, no view on the market"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "vega proportional to 1 / volatility, a thirtieth sold each day, coins of a group at equal weight; scale is free, the Sharpe ratio is judged"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "small, large: AGAINST if the net Sharpe ratio is zero or below"
  - "small, large: NOT SHOWN unless the one-sided p passes Holm at 5% over the two and the figure at double costs is above zero"
---
# coin_options: one read of 2025 and 2026

**Status.** Written 28 December 2026. No option trade and no value of the volatility index of 2025 or 2026 had been opened by this desk, except that a scout agent computed medians of quoted spreads from the live screen of 28 December 2026. **The prices of the five coins in these years have been read before** (`coin_neutral`).

**Plainly.** Whoever sells insurance on small coins should be paid more, because fewer professionals compete for it. Is that so at the price sellers really got?

## 1. What is new, and why these years may be opened

`x_coin_straddle` missed its bar on Bitcoin and Ether (0.83, t 1.8), because the price at which one can sell was known for three days only, and closed 2025 and 2026 for that form. Its entry says when to reopen: a record of real prices over months. Deribit's trade history
from late November 2024 is such a record. Nothing of the kind exists for 2021 to 2024, so there is **no development period worth the name**; December 2024 only served to try the code. No setting was chosen by a result.

## 2. Rules

Trades of the last 12 hours before 00:00 UTC (small) or 2 hours (large), 20 to 45 days to expiry, strike within 8% (small) or 5% (large) of the index, block trades left out. **Sold at the median implied volatility of the trades that a seller started**, that is at the bid; at least two such trades, otherwise nothing is
sold that day. Position: a thirtieth of a 30-day straddle at the money, held to its end, marked each day at the median volatility of all trades (kept up to ten days). The book of each coin is hedged once a day at 00:00 UTC with the perpetual on Binance, which pays and receives funding.

Costs: 0.03% of the underlying for each option (at most 12.5% of its price), 0.015% at delivery, 5 bp on each change of the hedge. Double costs: all of these twice, and sold a further distance between middle and bid lower.

Groups: `small` = SOL, XRP, BNB, `large` = Bitcoin, Ether, equal weight of the coins. Settings: `config/research/coin_premia.yaml`, `option_trades`; code: `scripts/research/coin_premia/options_read.py`, `fetch_options.py`.

## 3. The read and its verdicts

One read, 1 January 2025 to 24 December 2026. Two claims, Holm at 5% on one-sided Newey-West p (30 lags). **CONFIRMED** if p passes and the figure at double costs is above zero; **AGAINST** at zero or below; else **NOT SHOWN**. Described: each coin, years, correlation with the coin trend, days with a sale.

**Power.** Two years confirm a true Sharpe ratio of 1 in about 30 of 100 cases, of 2 in about 80. NOT SHOWN is no proof against it.

**Simplifications.** A 30-day straddle at the money is priced at the volatility of nearby strikes and expiries; one volatility for all strikes; sizes at the bid are not known, so capacity is not measured; no margin calls. Days without trades are often calm or wild days, which may flatter or hurt.
