# ind_trend: Tier C, falsified

**Trend on 48 US industries, long or cash, five rules times two sizings, all averaged. The idea works as a way to avoid long declines, but the
industries add nothing we can see since 2000: one trend signal on the whole market did just as well.** The pre-registration said that this outcome ends the
candidate (falsifier 2). It gets no ETF version and no paper test.

Excess Sharpe ratios, net of 5 bp a side, signal on yesterday's close, 95% intervals:

| Period | ind_trend | B1: always invested | B2: same rules on the market alone |
|---|---|---|---|
| Development 2000 to 2018 | 0.61 (0.19 to 1.02) | 0.45 (0.01 to 0.94) | 0.61 (0.15 to 0.99) |
| Locked 2019 to Oct 2026 | 0.55 (-0.11 to 1.17) | 0.66 (0.11 to 1.37) | 0.59 (-0.08 to 1.24) |
| 24 countries 1995 to 2026 | 0.94 (0.48 to 1.36) | 0.64 (0.20 to 1.12) | **0.98** (0.56 to 1.42) |
| US 1946 to 1999 | 1.03 (0.69 to 1.37) | 0.65 (0.28 to 1.03) | 0.89 (0.50 to 1.28) |

| Difference in Sharpe | against B1 | against B2 |
|---|---|---|
| Development | +0.16 (-0.10 to 0.42) | +0.00 (-0.16 to 0.14) |
| Locked | -0.10 (-0.50 to 0.23) | -0.04 (-0.23 to 0.15) |
| Countries | +0.30 (-0.01 to 0.62) | **-0.04** (-0.20 to 0.13) |
| US 1946 to 1999 | +0.38 (0.20 to 0.57) | +0.15 (0.08 to 0.21) |

## What decided it

- **Falsifier 2** (ruling C4.1: must beat B2 in development and in the country set): missed in the country set, 0.941 against 0.981. In development the lead was
  0.004, which is nothing. The gap of 0.04 is well inside the noise: the data do not show that industries are worse, only that no benefit is visible.
- **Falsifier 1** (must beat always-on holding in the same two sets): not met, it did. After 2018 it did not: 0.55 against 0.66.
- The clear lead over B2 exists only before 2000. The pre-registration had warned about those years (daily index returns were positively autocorrelated then).

## The nine criteria (bench)

Tier C under both verdicts of amendment A4.

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Net interval above zero, double cost | yes: 0.19 to 1.02; 0.58 at double cost |
| 3 | Adds something | only through the diversifier route: SPY and T-bills plus this, Sharpe +0.24 (0.04 to 0.41). Alpha t against B1 is 1.86, below 2.0 |
| 4 | Trial count | deflated Sharpe 0.98 on 22 own trials; PBO 0.09 |
| 5 | Locked period | yes: 0.55 against 0.61 |
| 6 | Replication | yes in both sets (t 4.5 and 6.1), but always-on holding is positive there too |
| 7 | Plateau, concentration | all 10 cells positive; largest year 26% |
| 8 | Tradable | not shown: published portfolios have no tradable price (C4.8) |
| 9 | Re-implementation | identical: correlation 1.0000, Sharpe gap 0.000 |

No criterion failed, and the candidate is still rejected: the bar asks whether a rule earns money, the falsifier asks whether *this idea* is the reason. It is not.
In the locked period the gain of the SPY and T-bill mix is gone as well (-0.04, -0.29 to 0.18), and the alpha against SPY is 0.3% a year (t 0.1).

- Alpha in development: 4.1% a year against SPY (t 2.9), 3.9% against the market factor (t 2.8). Confirmatory p-value (A9): 0.0019.
- Largest loss, locked period: -13% against -38% for B1 and -19% for B2, with 67% invested on average.
- Smallest Sharpe the development sample could detect: 0.60. The locked period: 0.90, so it cannot settle much on its own.
- Daily correlation, locked period: SPY 0.68, IEF 0.00, the six paper books 0.32 to 0.60 (highest: dual_momentum_etf).
- Turnover 7.4 a year (buys plus sells); break-even cost 84 bp a side.

## Judgement

What is left is market timing with a long moving window. It cut the largest loss in every sample and had a lower Sharpe than holding in the last eight years. That
is a statement about risk, not a source of return. B2 was a benchmark, never a candidate, and is not promoted after its result was seen.

## Limits

- French portfolios: not tradable, no spreads by industry, today's vintage. US years before June 1952 have Saturday sessions but are annualised with 252.
- Country indices: local currency, price indices plus a flat 2.5% dividend allowance, not buyable at these closes. A few large moves were not checked against a second source.
- The development run used the 261 sessions before 2000 as warm-up, which also lie in the 1946 to 1999 set. No performance was computed on them.
- With all trials of the programme counted, the deflated Sharpe is 0.00.

No bug was found in the rule. Files: `dev_*/dev.json`, `read_*/{locked,country_indices,us_1946_1999}.json`, `result.json` (the site record is written centrally later). Code: `scripts/nl/tests_ind_trend`,
`scripts/nl/reimpl_ind_trend`, `scripts/nl/finish_t4`. Daily paths stay outside git (licence).
