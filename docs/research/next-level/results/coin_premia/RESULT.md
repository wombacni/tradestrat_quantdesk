# American demand between coins earned money in the read but no longer ranks the coins; spot against perpetual failed

28 December 2026. Plan: [`coin_premia.md`](../../prereg/coin_premia.md), frozen and pushed before the read (commit `534ae34b`). Perpetuals on Binance; candles of Coinbase and Upbit. After costs and funding.

## The answer

| Book | Development Apr 2021-24 | **Read, January 2025 to December 2026** | 95% interval | p | Verdict |
|---|---|---|---|---|---|
| `America`: more long the coins Americans begin to trade and pay up for, short the others | 1.57 | **1.07** (12.9% a year, largest loss -11%) | -0.19 to 2.35 | 0.055 | **NOT SHOWN**, narrowly |
| `regions`: the same with two Korean signals | 1.23 | 0.61 (6.9%, -12%) | -0.69 to 1.95 | 0.19 | **NOT SHOWN** |
| `carry`: buy the coin, sell its perpetual, only when paid well | 3.16 | **-1.08** (-1.8% a year against T-bills) | -2.41 to 0.39 | 0.90 | **AGAINST** |
| Described: Korea alone | 0.07 | -0.67 | -1.83 to 0.59 | | |

- **`America` kept two thirds of its Sharpe ratio on unseen years, but not its power to rank (next section).** It missed the bar for the first of three claims (0.017) and also a plain 0.05. By year: 2025 +21.4%, 2026 +4.1%.
- **It is no older signal in disguise:** correlation with eight older signals between -0.2 and 0.2; after taking them out 1.39 (t 2.2). With the coin trend -0.05.
- **Carry is gone.** In 2026 only 3% of the capital found a pair that paid enough. The desk's older test and a published study had pointed that way.
- **Korea does not work**; its signals pulled `regions` down.

## Why `America` earned less: the signal faded (added later on 28 December, `why_weaker.py`)

**This corrects the first reading of this page, which said that the book had held.** The book is built to rank coins after taking out market and volatility. Rank correlation of its score with the next five days:

| 2021 | 2022 | 2023 | 2024 | **2025** | **2026** | 2021-24 | **2025-26** |
|---|---|---|---|---|---|---|---|
| 0.070 | 0.024 | 0.050 | 0.022 | **0.021** | **0.003** | 0.039 (t 4.7) | **0.012 (t 1.1)** |

- Over the next day 0.022 (t 4.8) became 0.001; over 20 days 0.061 became -0.002. Most of the fall came before the read: 2024 already had a third of 2021.
- **Where the money of 2025-26 came from:** the short side made 34% a year, the long side lost 21%, in a market where the mean coin lost 69% a year (sum of daily returns). Sharpe ratio 3.0 on days the mean coin fell, -0.6 on days it rose; in 2021-24 2.6 and 1.0. Beta was zero (-0.01).
- **Chance:** 60 random scores as slow as the real one, on the same coins, reached the result before funding and costs in 5% of the trials in 2025-26, in none in 2021-24.
- **Which part faded, and what does not explain it:** [`crypto-r01`](../../../center/departments/crypto/rounds/crypto-r01.md) (`coin_america_fade`). The volume share alone, described in the plan but left out of this page until 28 December: 0.41 in the read, 5.8% a year, largest loss -21%. A market filter on the book was no use (`coin_america_market_filter`).
- Read together: probably a real effect of 2021 to 2023 that is mostly gone. The fair expectation below is lowered to **0 to 0.6**.

## What stands behind `America` (description, rule unchanged)

| Check | 2021-24 | **2025-26** | All |
|---|---|---|---|
| Coinbase, as read (all coins fetched for the read) | 1.69 | **1.07** | 1.48 (t 3.7) |
| **The same rule on Kraken**, fixed before the verdicts were seen | 0.77 | **0.72** | 0.75 (t 1.8) |
| Recomputed by a second agent's own code from the plan | 1.58 | **1.11** (1.05 when sized before slowing) | |
| Fee 2, **10**, 25 bp a side | 1.82, 1.48, 0.83 | 1.23, **0.81, 0.03** | 1.62, 1.25, 0.55 |
| Filled a day later | 1.59 | 0.95 | 1.37 |
| 30 largest coins | 1.44 | 0.65 | 1.15 |
| Moves of a coin capped at 15% a day | 2.01 | 0.77 | 1.58 |

Coinbase and Kraken books correlate 0.35. In the read, without the ten best days 0.20 is left. The all-years column contains the years `America` was picked on.

## What a private client pays (looked up 28 December 2026, orders at the market, first tier)

| Exchange | Fee a side | Source | Trend; America; half and half, 2025-26 |
|---|---|---|---|
| Hyperliquid | 4.5 bp | its documentation | 0.82; 1.10; 1.38 |
| Binance | 5 bp (4.5 paid in BNB) | its FAQ, updated 1 May 2026; the fee table did not load | 0.81; 1.07; 1.35 |
| Bitget | 6 bp | its support page of April 2025; the fee table did not load | 0.79; 1.02; 1.30 |
| Kraken, OKX, Backpack in the EU | 5 bp | a comparison site, 25 December 2026; not confirmed on their own pages | as Binance |
| One Trading | 20 bp below 10,000 dollars a month, then 8 | its fee page | |
| Kraken "Perps" in the app | 25 bp | its fee page | 0.31; 0.03; 0.26 |

Each further basis point costs the trend 0.25% and America 0.55% of the money a year. Prices of the study are Binance's; other exchanges have fewer coins and wider spreads, which is not measured. Bitget has taken no new clients from Germany since 16 January 2026
(its own notice); that Binance has served no new EU clients since July 2026 is reported by a third party only. ESMA said on 24 February 2026 that perpetuals probably fall under its rules for CFDs (at most 2:1 for private clients). Trend held 0.24 of the money on average (most 0.68), America 0.88 (most 2.02).

## Beside the coin trend (description, not a claim of the plan)

| Half and half | Sharpe | Return a year | Largest loss |
|---|---|---|---|
| 2021-24 | 1.71 | 16.1% | -10% |
| **2025-26**, both rules fixed before | **1.35** (-0.05 to 2.73) | 11.9% | -8% |
| April 2021 to December 2026 | 1.59 (0.79 to 2.34) | 14.6% | -10% |

Every year was positive (2024: 4.2%). The pair was put together after both reads had been seen, because both had held: it flatters.

**A fair expectation for `America` is 0 to 0.6 at exchange fees of 5 to 10 bp and nothing at 25 bp** (first written as 0.5 to 1.0, before the look at the ranking).

## Faults on the way

- **Figures were seen too early.** The first run stopped at coins with Chinese names. A description script of mine then printed preliminary figures for 2025 and 2026 (carry -1.08, America 0.72 with coins still missing) before the frozen script had finished. After that only the name encoding was mended and the
  missing coins fetched; rules, thresholds and settings are those of the freeze.
- **A hole in the perpetuals** (27 February to 1 March and 2 to 3 April 2022, about 48 coins, found by the second agent) flattered carry in 2022: marked only when both sides traded, development is 4.8% a year instead of 5.3%, and 2022 -0.1% instead of 1.8%. No such hole in 2025 and 2026.
- "Before costs" of `carry` in the plan (5.01) also leaves out the T-bill interest given up.
- **The second agent got other figures for `regions`:** 1.02 in development and 1.15 in the read (0.94 when sized first), against 1.23 and 0.61. The plan did not say in which order size and slow trading apply, nor what happens to coins that leave the universe. A book that moves this much with such details is not firm. `America` moved little.

## Looked at and left out before the plan

| Idea | Result after costs, 2021-24 |
|---|---|
| Selling 30-day variance on Bitcoin and Ether (Deribit index) | 0.31, Bitcoin alone 0.64; before costs 0.77. Worst day 16 standard deviations. Dropped |
| Funding between Binance and Bybit perpetuals | up to 4.0, but +0.7% and +0.5% in 2022 and 2023, 4.1% in 2024 on the money. Shelved; the read above speaks against it |

## Limits

- No tier: Tier C by the protocol. A candidate to watch, not a proof. Coinbase and Upbit are read to 24 December 2026; only months to come can test the rule again.
- Upbit serves living pairs only. Coinbase also serves delisted ones.
- Short positions in small coins, forced closing, exchange failure, taxes, larger orders and access from Germany are not modelled.

**Open point, 29 December 2026:** by its file names the archive's funding ends with November 2026, while prices go on to 24 December. Funding is probably missing in the last three weeks of this read (about 21 of 720 days). Not checked, so that these days are not opened for it; the effect should be small.
