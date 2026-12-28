---
id: coin_premia
title: "Demand from Korea and America between coins, and spot against perpetual, January 2025 to December 2026"
team: "lead session of 28 Dec 2026, on the owner's request of that day"
published_evidence:
  - "Makarov, Schoar 2020, trading and arbitrage in cryptocurrency markets: price gaps between regions (memory)"
  - "Schmeling, Schrimpf, Todorov, crypto carry, BIS working paper 1087 (abstract read by the desk)"
  - "Borri and others, arXiv 2510.14435 (read in part by the desk): carry negative in 2025"
role: alpha
universe: "as coin_neutral: the 60 perpetuals on Binance with the largest median dollar volume of 30 days; carry: every coin with 5 million a day on spot and perpetual"
dataset: "Upbit and Coinbase daily candles; ext/crypto_archive: Binance spot daily bars, perpetuals (hourly bars, funding)"
dev_start: 2021-04-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "regions and America: zero after costs, no net money or beta; carry: T-bills"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "regions and America: 15% volatility a year by their own past, gross at most 3; carry: at most a tenth of the capital a coin, no loan on the whole"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "each of the three claims: AGAINST if the net Sharpe ratio is zero or below"
  - "each: NOT SHOWN unless its one-sided p passes Holm at 5% over the three and the figure at double costs is above zero"
  - "regions and America also need half of their development Sharpe ratio (0.62 and 0.79)"
---
# coin_premia: one read of 2025 and 2026

**Status.** Written 28 December 2026. The owner asked on that day for further strategies and said that he can trade perpetuals. No candle of Upbit or Coinbase and no spot price of Binance from 2025 on had been opened.

**Not blind in one respect.** The perpetuals' prices and funding of 2025 and 2026 were read for `coin_neutral` a few hours earlier. Nothing seen there says how coins with much American or Korean demand did, but it was seen that the
market fell, that most of the eight older signals failed, and that funding was charged to the trend book. A published study found carry negative in 2025. Tier B is therefore the most either can reach.

**Plainly.** Do coins do better after Americans begin to trade more of them, and worse after Koreans do? And does a buyer of the coin who sells the perpetual earn more than T-bills, if he enters only when he is paid well and stays?

## 1. What is new

No desk test has used prices or volumes of another exchange. Nearest: B1 and `flow` (who pays the spread on Binance). For carry: `co01` held Bitcoin and Ether always, or the five best coins with a weekly change, which cost all it earned. New here is staying in a pair until its funding ends.

## 2. Data

Daily candles that end at 00:00 UTC, against the perpetual's price at the same moment. Coins of Coinbase that were later delisted are still served; **Upbit serves living pairs only** (4 of 37 coins that died on Binance by 2024 have one), so the Korean
signals see survivors. A coin whose gap to Binance is mostly above 5% over 30 days is taken for another coin of the same name and left out. Spot closes and volume: archive files of Binance; spot half-spread = 1.1 times that of the perpetual (measured 1.01, in 2024 1.11).

## 3. Rules

**Scores (the larger, the more long), for the coins with a pair on that exchange, at least 20 of them.** Gap = log price there over Binance, less the median gap of the day. Share = log dollar volume there over Binance's, less the day's median.
Korea: 1 minus the 7-day mean gap; 2 minus (7-day mean share less the mean of the 60 days before). America: 3 the 3-day mean gap; 4 the 7-day mean share less the mean of the 60 days before.

**`regions`.** Mean of the four ranked scores, missing ones zero. **`America`.** The scores 3 and 4 alone. Weights, neutrality and size as the book `neutral` of `coin_neutral` (score over volatility, no net money, no net beta, 15% volatility by the book's own past),
one part decided at 00:00 and filled at 01:00; each day a fifth of the way to the target, and only for coins off target by more than half a mean position. 5 bp and the measured half-spread a side, funding paid and received.

**`carry`.** For each coin with a median of 5 million dollars a day on both sides: gain a year on the money = (14-day mean funding x 365) / 1.3333. Enter when that, less a round trip spread over 30 days, less the T-bill rate, is above 10%; leave when the
funding is below 3% a year. Decided at 00:00, filled at 00:00 a day later. Money: one dollar for the spot leg, a third for the perpetual; each pair gets the same capital, at most a tenth; money not in pairs earns T-bills, money in pairs does not. The result is
the excess over T-bills on all the capital. 10 bp a side on spot, 5 on the perpetual, plus half-spreads.

Settings: `config/research/coin_premia.yaml`; code: `scripts/research/coin_premia/read.py`, `regions_screen.py`, `engine_screen.py`, `spot_raw.py`, `fetch_regions.py`.

## 4. Development, April 2021 to December 2024

| | regions | America | carry | Korea (described) |
|---|---|---|---|---|
| Return a year, volatility | 15%, 12% | 18%, 12% | 5.3% over T-bills, 1.7% | 1%, 14% |
| Sharpe net; before costs; at double costs | 1.23; 1.50; 0.97 | 1.57; 1.84; 1.29 | 3.16; 5.01; 2.21 | 0.07; 0.24; -0.10 |
| t | 2.4 | 3.1 | 2.9 | 0.1 |
| Largest loss | -14% | -10% | -1.2% | -32% |
| Sum 2021, 2022, 2023, 2024 | 9, 26, 8, 15% | 30, 16, 22, 2% | 12.6, 1.8, 1.2, 4.2% | -11, 23, -17, 8% |

Probes of the four scores before sizing (1.35): a day later 1.16, 30 largest coins 1.28, moves capped at 15% 1.98, random halves of the coins 0.49 to 1.46, without the ten best days 0.87; correlation with the failed neutral book -0.02 and with the coin
trend 0.04; after taking out eleven older signals 1.22 (t 2.4). **Such probes say nothing about whether an effect lasts** (lesson 31): the neutral book passed them all and failed.

**Looks before this plan.** Regions: 10 rows and 19 probes; the equal weight of the four was fixed before the first look, `America` was picked after it. Carry: 12 rows of an engine with three legs, then this pair alone. Also looked at and left out: short variance
on Bitcoin and Ether (24 rows, 0.31 after costs), Binance against Bybit perpetuals (18 rows and 18 probes; up to 4.0, but nearly nothing in 2022 and 2023).

## 5. The read and its verdicts

One read, 1 January 2025 to 21 December 2026. Three claims, Holm at 5% on one-sided Newey-West p (10 lags; carry 30). **CONFIRMED** if p passes, the figure at double costs is above zero and, for `regions` and `America`, the Sharpe ratio is at least half of development.
**AGAINST** if it is zero or below. Else **NOT SHOWN**. Described: Korea, `us_share` alone, quarters, without 10 and 11 October 2025, half and half with the coin trend.

**Power.** 720 days confirm a true Sharpe ratio of 1.23 in about 34 of 100 cases at the first step of Holm, 1.57 in about 53, 0.62 in about 10. NOT SHOWN is no proof against a book.

Not tested: failure of an exchange, forced closing of the perpetual after a jump (the spot leg gains the same, but on another account), larger orders, access from Germany.
