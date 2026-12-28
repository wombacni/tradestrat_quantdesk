---
id: coin_neutral
title: "Two books on coin perpetuals that do not need a rising market: eight signals between coins, and trend long and short, January 2025 to December 2026"
team: "lead session of 28 Dec 2026, on the owner's request of that day"
published_evidence:
  - "Liu, Tsyvinski, Wu 2022, common risk factors in cryptocurrency: momentum and size between coins (memory)"
  - "Moskowitz, Ooi, Pedersen 2012, time series momentum; Liu, Tsyvinski 2021 for coins (memory)"
  - "Koijen, Moskowitz, Pedersen, Vrugt 2018, carry (memory); on coins the funding rate is the carry"
  - "Ang and others 2006; Bali, Cakici, Whitelaw 2011: low volatility and lottery demand in shares (memory)"
  - "Desk: crypto_map B1 and B4, crypto_models (a real ranking, books held long only)"
role: alpha
universe: "USD-margined perpetuals on Binance, dead ones included: the 60 with the largest median dollar volume of 30 days, at least 10 million a day, at least 60 daily bars"
dataset: "ext/crypto_archive: Binance USD-margined perpetuals (hourly and 5-minute bars, funding, metrics)"
dev_start: 2021-03-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "zero after costs: both books hold no net position on purpose or change sides"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "each book in four equal parts decided at 00, 06, 12 and 18 UTC, scaled to 15% volatility a year by its own past, gross exposure at most 3; both together half and half"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "both together: AGAINST if the net Sharpe ratio is zero or below"
  - "both together: NOT SHOWN unless the one-sided p is at most 0.05 and the Sharpe ratio at least half of the development figure of 1.70"
  - "neutral and trend, each alone, by Holm at 5%: the same reading with 1.69 and 0.92"
---
# coin_neutral: one read of 2025 and 2026

**Status.** Written 28 December 2026 before any price, funding rate or position figure of 2025 or 2026 was opened. The owner asked on that day for a search that goes on until strategies with a real edge are found, and
had said on the same day that the lead decides when a candidate deserves the locked years.

**Plainly.** The desk showed that coins can be ranked, and then held only the good ones, in a market where the average coin fell. Do the same signals pay when the bad coins are sold short on
perpetuals, with funding and costs charged? And does trend, long and short over many coins, pay beside it?

## 1. What is new against earlier tests

`crypto_map` tested each signal alone, long only, and its plan never counted shorts. `crypto_models` ranked with learned models and held long only (books -11% to -14% a year). Its page kept later
versions for a new plan on the owner's word. `crypto_trend` and T1 held coins long or not at all.

## 2. Data and universe

Hourly bars of perpetuals. A coin counts on a day when its median dollar volume of the last 30 days is at least 10 million USD, it has at least 60 daily closes, a spread estimate, and is among the 60 largest by that median.
A day ends at the decision hour. A hole of more than five days starts a new coin. A jump beyond threefold between two bars that follow each other is a move of the market and is booked; after a pause in trading it is read as a new unit of the price and
starts a new coin. The read lists every such jump; if one follows a pause, the panel is built once more with it booked (`NEUTRAL_BOOK_ALL=1`) and both figures are shown. A coin that stops trading is closed at its last price.

## 3. Rules

Decision at hour h in {0, 6, 12, 18} UTC on data to h; fill at the close of the bar that ends at h+1; held to the same fill a day later. Prices are closes at h.

**Signals (the larger, the more long).** 1 minus the mean daily funding of 7 days. 2 log return from 29 to 1 days ago over the 30-day deviation of daily log returns. 3 minus that deviation.
4 minus the largest daily return of 28 days. 5 minus the 3-day mean of the log ratio of accounts long to short. 6 the 3-day mean of log top-trader ratio (count) less the log ratio of all accounts. 7 minus the 7-day log change of open
interest. 8 taker purchases less sales over volume, 7 days. Positioning values are the last ones stamped at least five minutes before h, at most an hour old.

**`neutral`.** Each signal is ranked over the eligible coins, the rank centred and divided by the number of coins; a missing value counts as zero; the mean of the eight is the score. Weight = score / deviation, less its regression on a constant and beta in
the metric of inverse variance, so that money and beta sum to zero; gross exposure 1. Beta: 60 days against the mean return of the eligible coins, a quarter of the way to 1, between 0 and 3.

**`trend`.** Score = mean sign of the returns of 7, 14, 28, 56 and 112 days. Weight = score / deviation, divided by the sum of 1 / deviation over the eligible coins.

**Size.** Each part is scaled so that its own volatility (exponential, span 60, at least 40 days, known two days before) is 15% a year; gross at most 3. `both` = half and half, daily.

**Costs.** 5 bp a side plus the measured half-spread (`crypto_base.costs`), on every change of weight; funding is paid and received at its stamps. Parts are not netted against each other, which overstates costs. Idle cash earns nothing.

Settings: `config/research/neutral.yaml`; code: `scripts/research/neutral/crypto_read.py`, `crypto_books.py`, `crypto_signals.py`, `crypto_raw.py`.

## 4. Development, March 2021 to December 2024 (not blind: the desk had read these years for several of the signals)

| | neutral | trend | both |
|---|---|---|---|
| Return a year, volatility | 21%, 12% | 12%, 14% | 17%, 10% |
| Sharpe net; before costs; at double cost | 1.69; 2.42; 0.97 | 0.92; 1.07; 0.78 | 1.70; 2.25; 1.14 |
| t (Newey-West) | 2.8 | 1.7 | 2.9 |
| Largest loss | -19% | -15% | -12% |
| Sharpe 2021, 2022, 2023, 2024 | 3.6, 1.1, 1.8, 0.7 | 0.0, 1.4, 1.6, 0.5 | 2.6, 1.6, 2.1, 0.8 |

Probes of the neutral score (one part, unscaled, net Sharpe 1.35): 30, 40, 100 coins 1.89, 1.47, 1.31; filled a day late 0.88; 10 bp a side 1.00; without any one signal 0.80 to 1.64; decision at 6, 12, 18 hours 1.56, 1.62, 1.33; 60 trials
with other coins' scores: mean 0.33 before costs. The plan keeps 60 coins and all eight signals, not the best of these.

**Recomputed before the freeze** by a second agent from sections 2 and 3 alone, own code: Sharpe net 1.73, 0.91 and 1.72 (neutral, trend, both), before costs 2.47, 1.06, 2.28, at double cost 1.00, 0.77, 1.15; no use of later data found. Two of its findings
changed this plan: the jump rule of section 2 (before, every threefold jump started a new coin; booking them moves the figures by +0.02), and this warning: **open interest and the positioning ratios cover about 2% of coin-days from January to November 2021,
and the top traders' ratio is missing in most months of 2022.** The best year, 2021, is therefore a book of five signals. The full eight have been tested on 2023 and 2024 only, and there the neutral book earned 1.8 and 0.7.

**Looks before this plan:** 18 single-signal rows, 24 probes, 12 learned-weight rows, 7 rows of listings and trend, 3 of decision hours. Tried and left out: young perpetuals sold short (0.31), ridge weights (0.44), a slower book (0.94).

## 5. The read and its verdicts

One read, 1 January 2025 to 21 December 2026 (last decision). First `both`: **CONFIRMED** if the net Sharpe ratio is at least 0.85 and the one-sided Newey-West p (10 lags) at most 0.05; **AGAINST** if it is zero or below; else **NOT SHOWN**.
Then `neutral` (0.845) and `trend` (0.46), each the same way with Holm at 5%.
Described only: a book in which half of the score comes from boosted trees refitted each month (`crypto_tree.py`), quarters, market correlation, funding and cost shares.

**Power.** Over 720 days a true Sharpe of 1.70 is confirmed in about 78 of 100 cases, one of 0.85 in about 33. NOT SHOWN is therefore no proof against the books.

**Known beforehand about these years.** Coin trend on Bitcoin and Ether alone lost against T-bills in 2025 and 2026 (`crypto_trend`). In October 2025 many smaller coins fell sharply within an hour; exchanges closed positions by force. Fills at hourly
closes on that day are optimistic or pessimistic by an unknown amount; the result is therefore shown without 10 and 11 October 2025 as well.
Not tested: whether the owner may trade these contracts, exchange failure, forced closing, larger orders.
