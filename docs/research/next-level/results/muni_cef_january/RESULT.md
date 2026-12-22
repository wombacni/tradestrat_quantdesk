# muni_cef_january: Tier C, falsified

**Municipal closed-end funds rose in most Januaries, also after costs, but the hedged gain missed its own threshold in development and shrank to a fifth afterwards.** Two of the three conditions that end the candidate were met.
No trade on 31 December 2026, no paper test.

Average over all 8 cells (all funds or the year's losers; entry at the last or fifth-last session of December; without and with a MUB short), net of 15 bp a side, excess over T-bills, 95% intervals. The sleeve is shown at 100% of the money; in an account it was meant to be 30%.

| Period or set | Januaries | Sharpe | Mean January, all cells | Mean January, hedged cells |
|---|---|---|---|---|
| Development, 2008 to 2019 | 12 | 1.10 (0.45 to 1.63) | 3.79% (t 2.3) | **3.13% (t 1.95)** |
| Locked, 2020 to 2026 | 7 | 0.48 (-0.67 to 1.54) | 0.99% (t 0.8) | **0.61% (t 0.6)** |
| Single-state funds, 2008 to 2026 | 17 | 0.65 (0.11 to 1.08) | 2.32% (t 1.9) | 1.83% (t 1.58) |
| National funds before MUB, 2002 to 2007 | 6 | 1.29 (0.32 to 2.28) | 2.31% (t 3.3) | no hedge existed |

## What decided it

- **Falsifier 1, met.** The hedged cells needed a t of 2 over the 12 development Januaries. They have 1.948. Counting the window from the day after the entry would have given 2.04; the start of the window had been fixed before (ruling C1), and it carries
  the entry cost. No rounding, no second reading.
- **Falsifier 2, met.** The locked mean of 0.61% is far below half of the development mean (1.56%). At double cost it is 0.01%.
- **Falsifier 3, not met.** State funds: t 1.58, needed 1.5.
- The tier program also gives C, because the locked Sharpe (0.48) is below half of the development Sharpe (0.55 needed).

| Hedged cells, % | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| January | 6.3 | **18.7** | 1.9 | -1.0 | 1.2 | 1.1 | 2.3 | 2.7 | 1.3 | 2.1 | -4.1 | 5.0 | 0.8 | 1.8 | -5.0 | 3.7 | 0.0 | 1.7 | 1.2 |

January 2009, after the crash, is nearly half of the hedged development total. When rates jumped (2018, 2022) the MUB short helped little, because the funds fell much more than the index.

## The nine criteria (tier program)

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Net interval above zero, double cost | yes: 0.45 to 1.63; 0.96 at double cost |
| 3 | Adds something | yes: alpha 3.7% a year against MUB (t 2.6); 30% sleeve beside SPY: Sharpe +0.08 (0.02 to 0.13). In the locked period +0.02 (-0.04 to 0.07) |
| 4 | Trial count | deflated Sharpe above 0.99 on 11 own trials; overfitting probability 0.03, reported only |
| 5 | Locked period | **no**: 0.48 against 0.55 needed |
| 6 | Replication | yes in both sets (t 1.9 and 2.4) |
| 7 | Plateau, concentration | all 8 cells positive; largest January 41% (limit 50%); without the best 10 days 21% instead of 54% in total |
| 8 | Tradable | not shown: shorting MUB and closing fills in these funds at Alpaca were not verified. Whole shares work: a 30,000 USD sleeve gives the same Sharpe (1.10), up to 36 positions, none rounded to zero |
| 9 | Blind re-implementation | identical: correlation 1.0000, Sharpe gap 0.000, same funds in all 48 selections |

## All cells, Sharpe

| | all, last | all, last, hedged | all, fifth | all, fifth, hedged | losers, last | losers, last, hedged | losers, fifth | losers, fifth, hedged |
|---|---|---|---|---|---|---|---|---|
| Development | 1.09 | 0.82 | 1.25 | 0.87 | 1.14 | 0.89 | 1.29 | 0.94 |
| Locked | 0.34 | 0.03 | 0.56 | 0.29 | 0.60 | 0.35 | 0.76 | 0.53 |

- The condition of the rulings holds: the `last_session` half has a positive net mean in both periods (3.45% and 0.73%).
- In the locked period all of the profit comes from the best 10 days: without them the total is -1.8% instead of +6.8%.
- Largest loss at 100%: -5% in development, -6.9% in the locked period. A9 p-value: 0.005 (alpha 3.7% a year against SPY, t 2.6). Against SPY and IEF together: 3.7%, t 2.5.
- Smallest January mean that 12 Januaries could have detected with 80% power: 4.6%. The sample is small, which is why the thresholds were set beforehand.
- Daily correlation: SPY 0.08 and 0.06, IEF -0.03 and 0.10, the six paper books between 0.02 and 0.08.
- With all 991 trials of the programme counted, the deflated Sharpe is 0.00.

## Judgement

A January rebound existed: four samples, all positive, and the older years agree with the published papers. What is missing is evidence that it is still worth trading. Since 2020 the hedged gain is 0.6% a January at full size, which is 0.2% of the account a year at a
30% sleeve, with a t of 0.6. The unhedged cells look better because they save the cost of the hedge and also hold the bond market itself. The replication sets do not rescue this: the older one ends in 2007, and the state funds live through the same Januaries as the main sample.

## Limits and bugs

- Only funds alive in 2026 are in the data, at most about half of those listed in 2011. The direction of the bias is unknown (`data/muni_cef.md`).
- Distribution amounts before 2011 were not checked against a second source. The missing distributions of BMN and NDMO are added by a documented overlay (C3).
- State funds: January 2010 and 2012 do not count, only 2 eligible funds each (C9). Several primary funds sit close to the volume limit of 500,000 USD, so small changes of that definition would change names.
- No bug was found after a result was seen. Before the run: the years first quoted in ruling C9 were wrong (the lead had misread a table) and were corrected; the code derives them itself.

Files: `dev.json`, `locked.json`, `replication_*.json`, the January tables and selections, `result.json`. Code: `scripts/nl/tests_muni_cef_january`, `scripts/nl/reimpl_muni_cef_january`, `scripts/nl/finish_t1`. Daily paths stay outside git.
