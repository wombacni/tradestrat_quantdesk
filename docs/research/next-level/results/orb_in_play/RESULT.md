# orb_in_play: opening-range breakout on busy Nasdaq-100 stocks (Tier C)

**The rule lost money in 2018 to 2022, earned a little over T-bills from 2023, far less than the market, and nothing at double cost; how the order is filled decides much of it.**

Rule: at 9:35 the 10 or 20 members with the highest opening volume against their own 14-day average get a slot (floor 1 or 2 times). If the first five minutes closed up, buy after the first break of their high, filled at the close of the next minute; stop 0.10 ATR lower; sell at the closing cross at the latest. Longs only, 2 bp a side, average of the four settings.

## Figures (return a year above T-bills, 95% interval)

| Book | 2018-22 | 2023-26 | IWM and DIA 2018-26 |
|---|---|---|---|
| Rule | -2.5% (-4.8 to -0.2), Sharpe -1.02 | +2.3% (-0.4 to 5.2), Sharpe 0.79 | -0.6% (-2.4 to 1.2) |
| Double cost | -5.1% | -0.2% | -1.6% |
| Before cost | 0.0% | +4.8% (2.1 to 7.8) | +0.4% |
| Same exposure, held all day in the members | +0.6% | +0.7% | +0.4% |
| Least busy names | -3.7% | -3.6% | none |
| Resting stop orders | +1.6% | +5.0% (2.0 to 8.4) | +0.9% |
| SPY | +10.3% | +14.2% | +12.1% |

From 2023 the book returned 7.1% a year in all, T-bills included; SPY 19.2%. Largest loss 1.6%.

**Expected:** a prior of 0.04 for Tier B. **Development:** all four settings negative. **Locked period:** all four positive, none with an interval clear of zero. 2023 and 2024 lost to T-bills (-0.6%, -1.1% a year); 2025 and 2026 carry the result. Without the best 10 days it is negative, and five names supply two thirds of it. Alpha against SPY 1.7% a year, t 1.2. **Funds:** nothing.

## Costs

Break-even from 2023 is 3.9 bp a side, against 2 bp assumed; in development it was zero.

## Falsifiers (locked period)

1. Mean excess return not above zero: **not fired** (+2.3%).
2. Not above the same-exposure book: **not fired** (2.3% against 0.7%; difference -1.1 to 4.6). With nights counted as zero exposure the twin is smaller still.
3. Not above the least busy names, before cost, per trade: **not fired** (+0.13 against +0.01 initial risks; difference 0.12, -0.03 to 0.28).

None fired, but margins 2 and 3, like the average itself, are within chance.

## Verdict: Tier C (cap B)

Failed criteria 2, 3, 4, 5, 6, 7 and 8 (all but 1 judged on development, or with no passing set); 9 not shown. Confirmatory p 1.00.

## The fill

| Result per trade before cost, initial risks | 2018-22 | 2023-26 |
|---|---|---|
| Next-minute fill (headline) | -0.01 | +0.13 (-0.01 to 0.28) |
| Resting stop orders | +0.20 | +0.33 (0.16 to 0.50) |

A person can place both. A buy stop resting at the range high is a normal order type, and the protective stop can rest too; the headline is a market order about a minute after the break is seen. The resting row is an **upper bound**: it charges no slippage at the level and does not check the stop inside the entry minute.

## What the test does not show

- Nothing about the published study's small stocks: 20 of 100 large companies is far less selective than 20 of 7,000.
- Not blind: these stocks' daily returns had been read, and the paper covers 2023.
- Volume is one exchange's; no quotes; no independent re-implementation from the text (the reader's own fill loop, written after reading the code, matched development exactly).

## One second version

The locked period keeps the picture: resting orders are about 0.2 initial risks a trade better in both periods. The one version worth a pre-registration (parent `orb_in_play`, only if the owner asks): **resting stop orders with a stated slippage on every fill**, with the stop also checked inside the entry minute. All periods here are then seen data, so it needs a forward paper test.

Figures: the JSON files here; code `scripts/nl/tests_orb_in_play`.
