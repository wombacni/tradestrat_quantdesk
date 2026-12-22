# eq_composite: Tier C, falsified. Stage 2 is not justified

**Ten well-known stock signals, averaged, long only, did not beat the US market by an amount we can tell from zero: -0.24% a year in 2006 to 2018 and +0.56% a
year in 2019 to 2025, after assumed costs.** The test needed at least 1% a year in development. The figures are an upper bound (published portfolios that trade at the same close and include
small stocks), so a real account would have done worse. The weeks of work on company filings that a pass would have allowed are not worth starting.

Active return = composite minus the market of the same source. Net of 0.05% to 0.36% a year assumed cost, monthly data, 95% intervals.

| Period | Net active return a year | Sharpe of the active return | At double cost | Lower alpha t (two markets) |
|---|---|---|---|---|
| Development 2006 to 2018 | **-0.24%** | -0.20 (-0.81 to 0.32) | -0.44% | -0.97 |
| Locked 2019 to 2025 | +0.56% | 0.23 (-0.54 to 1.04) | +0.36% | 0.28 |

| Outside the US, 2006 to 2025 | Mean a year | Sharpe | Newey-West t |
|---|---|---|---|
| 11 countries, long **minus short**, before costs | +2.35% | 0.99 (0.51 to 1.50) | 3.59 |

## What decided it

| Falsifier | Needed | Found | Met |
|---|---|---|---|
| 1. Development | at least 1% a year and alpha t of 2 | -0.24% and -0.97 | **yes, on both** |
| 2. Locked period (ruling C11, either reading) | half of the development return, and half of the thresholds (0.5% and t 1) | +0.56%, t 0.28 | **yes** (t) |
| 3. Outside the US | t of 1.5 | 3.59 | no |

The first reading of falsifier 2 means nothing here, because the development return is negative. It changes nothing: falsifier 1 is enough.

## The parts

| Set of groups, average of both resets | JKP, dev | JKP, locked | OSAP, dev | OSAP, locked |
|---|---|---|---|---|
| All ten | +0.2% | +1.3% | -0.7% | -0.2% |
| Five fundamental groups | +1.1% (t 2.6) | +1.7% (t 1.8) | +0.4% (t 0.0) | +1.0% (t 0.3) |
| Five price groups | -0.7% | +0.9% | -1.7% | -1.3% |

- The fundamental groups on JKP data look good in both periods. That is one corner of the grid, seen afterwards, and the same groups built by OSAP show no alpha. Nobody may
  pick it now. Whoever wants to test it needs a new pre-registration and data that is not used here.
- The two sources agree on what the market did (0.99) and hardly on what the signals added (0.07 in development). The result of "the" composite depends on how the portfolios are built.
- In the locked period 2022 supplies more than twice the whole gain. Without the three best months, all in 2022, the sum is negative.
- Six-factor alpha (reported only): -0.4% a year (t -1.1) in development, +0.7% (t 1.6) in the locked period.

## Why the good result abroad does not help

It is a different object: it also earns on the short side, pays no costs, borrows for free and is not measured against a market. It says the signals sort stocks in all eleven countries. It does not say
that a long-only book beats its index. Amendment A5 does not count it for criterion 6 either, since the sorts use the price they trade at.

## The nine criteria (bench)

Tier C under both verdicts of amendment A4. By ruling C5.17 it could not have been anything else (lag 0, not tradable).

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Net interval above zero | no |
| 3 | Adds something | no: alpha t -0.97 |
| 4 | Trial count | no: deflated Sharpe 0.00 on 12 trials; PBO 0.02 (reported only) |
| 5 | Locked period | no: development was negative |
| 6 | Replication | not counted (A5) |
| 7 | Plateau, concentration | no: 6 of 12 cells positive |
| 8 | Tradable | no: published portfolios. No whole-share run |
| 9 | Re-implementation | yes: monthly correlation 1.0000, Sharpe gap 0.0001 |

Confirmatory p-value (A9): 0.83. Smallest active return the development sample could detect: about 1.0% a year. A true edge of a few tenths of a percent would stay invisible.
Monthly correlation of the active return, development and locked: SPY 0.12 and 0.00; paper books between -0.05 and 0.42.

## Judgement

The pre-registration expected a failure (prior 0.30) and got one. Averaging weak signals lowers noise but creates no return, and the long side of large, well-known signals has been about worth its costs
since 2006. Nothing here suggests a product for a 100,000 USD account.

## Limits

- Published portfolios of today's data vintage, lag 0, with small stocks. Costs are assumed turnover times 5 bp a side, not simulated trades.
- The JKP series are non-commercial (CC BY-NC); monthly figures here are combinations, not the source series.
- The read log names the commit of the pre-registration (`67f45ec`). The code that ran is `85b0d53`.
- The locked years were not blind in a wider sense: that value stocks came back in 2021 and 2022 was public and is mentioned in the pre-registration.

No bug was found in the rule. Files: `result.json`; monthly series in `data/store/nl_results/eq_composite/` (not in git). Code: `scripts/nl/tests_eq_composite`,
`scripts/nl/reimpl_eq_composite`, `scripts/nl/finish_t3`.
