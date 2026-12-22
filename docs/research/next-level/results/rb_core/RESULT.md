# rb_core: Tier C, falsified

**Stocks, Treasuries, gold and commodities, each weighted by the inverse of its volatility, monthly, no leverage. It earned a positive excess return in every sample, with 60 to 70% of the
swings of a 60/40 portfolio. But it does not beat 60/40 per unit of risk: it was better before 2019, equal since, and lower in the US from 1979 to 2004.** The pre-registration asked it to beat 60/40 in
both older samples; it did so in one. It stays useful as a yardstick and a calm core, not as a source of extra return.

Excess Sharpe ratios (return above T-bills per unit of volatility), net of costs, signal on yesterday's close, average of all cells, 95% intervals:

| Period | rb_core | 60/40 | 60% stocks, 40% bills | rb_core without gold |
|---|---|---|---|---|
| Development, Dec 2005 to 2018 | 0.75 (0.24 to 1.29) | 0.58 (0.05 to 1.25) | 0.41 (-0.09 to 1.02) | 0.75 (0.23 to 1.35) |
| Locked, 2019 to 18 Dec 2026 | 0.65 (0.03 to 1.32) | 0.65 (0.02 to 1.29) | 0.72 (0.14 to 1.37) | 0.38 (-0.21 to 1.05) |
| US futures and market, Jul 1979 to 2004 | **0.35** (-0.06 to 0.79) | **0.56** (0.19 to 1.00) | 0.50 (0.09 to 0.92) | 0.60 (0.17 to 1.05) |
| UK futures, Jun 1985 to Mar 2024 | 0.41 (0.10 to 0.70) | 0.34 (0.08 to 0.61) | 0.27 (0.02 to 0.54) | 0.44 (0.15 to 0.75) |

| Difference in Sharpe | against 60/40 | volatility | largest loss, rb_core and 60/40 |
|---|---|---|---|
| Development | +0.17 (-0.46 to 0.65) | 6.2% and 10.4% | -15% and -32% |
| Locked | 0.00 (-0.45 to 0.42) | 7.5% and 11.5% | -16% and -21% |
| US before ETFs | -0.21 (-0.51 to 0.14) | 7.7% and 10.6% | **-37%** and -30% |
| UK | +0.06 (-0.19 to 0.34) | 6.6% and 11.1% | -29% and -36% |

The last two rows are excess returns (futures), so their losses are measured against T-bills.

## What decided it

- **Falsifier 1** (ruling C2.3: above 60/40 in both replication sets): missed in the US set, 0.35 against 0.56. On the lenient reading (one of two is enough) it would not be met.
  The interval of the difference includes zero, so this is not proof that the rule is worse, only that the claim "better than 60/40" has no support.
- **Falsifier 2** (interval over development plus locked includes zero): not met, 0.71 (0.27 to 1.13).

**Gold is hindsight.** It cost 0.25 of Sharpe in the US set, did nothing in development and in the UK, and added 0.27 after 2019. Without gold the locked Sharpe is 0.38.
Commodities (DBC) lowered the Sharpe in development (0.56 to 0.64 with, 0.85 to 0.94 without) and raised it slightly after 2019.

## The nine criteria (bench)

Criteria alone give **Tier B** under both verdicts of amendment A4 (six cells, so the overfitting gate does not apply); the falsifier makes it C.

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Net interval above zero, double cost | yes: 0.24 to 1.29; 0.74 at double cost |
| 3 | Adds something | **no**: alpha t against 60/40 is 1.83 (needed 2.0); a mix with SPY gains 0.28 (-0.06 to 0.55) |
| 4 | Trial count | **no**: deflated Sharpe 0.93 on 15 own trials (needed 0.95). The count includes the benchmarks and the versions without gold; on the six cells alone it is 0.97 |
| 5 | Locked period | yes: 0.65 against 0.75 |
| 6 | Replication | yes, positive in both sets (t 1.65 and 2.50); 60/40 is too |
| 7 | Plateau, concentration | all 6 cells positive; largest year 24%; positive without the best 10 days |
| 8 | Tradable | yes: whole shares on 100,000 USD give 0.75, tracking error 0.02% a year |
| 9 | Re-implementation | identical: correlation 1.0000, Sharpe gap 0.000 |

- **It is exposure, not skill.** Against SPY, IEF, GLD and DBC together the alpha is 0.1% a year (t 0.45) in development and 0.2% (t 0.45) in the locked period.
  Confirmatory p-value (A9, alpha against SPY in development): 0.012.
- Mix with SPY in the locked period: gain 0.00 (-0.33 to 0.26).
- Turnover 0.5 to 0.6 a year with ETFs; costs are irrelevant (break-even at 235 times the assumed cost).
- Correlation in the locked period: SPY 0.55, IEF 0.56, GLD 0.75; the six paper books 0.29 (meanrev_etf_opt) to 0.56 (mom_rot_sectors).
- Smallest Sharpe that development could detect: 0.75; locked period: 0.93. The samples cannot settle a difference of 0.1 or 0.2.
- By a third of the sample, the lead over 60/40 lies before 2010 (the crisis year 2008: -1% against -19%). From 2012 to 2017 it earned less than 60/40 every year.

## Judgement

Use it as the benchmark that other sleeves must improve on, and as a possible calm core for someone who wants smaller swings and accepts lower returns (7.7% a year in the locked period against
10.2% for 60/40). It is no reason to expect more return per unit of risk. Do not remove or keep gold because of these numbers: its effect changed sign from sample to sample.

## Limits

- US set: the stock leg is the published market portfolio at 5 bp a side; futures prices are the last sample of the day. 7 orders per cell were skipped for lack of a price (UK: 76, mostly UK holidays); the leg then kept its weight.
- Rolling futures costs 0.16% (US) and 0.13% (UK) a year; it is included.
- The locked period is short and holds one bad year for bonds (2022: -11.5% excess against -18.3% for 60/40).
- With all trials of the programme counted, the deflated Sharpe is 0.00.

No bug was found in the rule. Statistics: `result.json`, `dev_summary.json`, `locked_summary.json`, `replication_*_summary.json`. Code: `scripts/nl/tests_rb_core`,
`scripts/nl/reimpl_rb_core`, `scripts/nl/finish_t2`. Daily paths and weights: `data/store/nl_results/rb_core/`, not in git.
