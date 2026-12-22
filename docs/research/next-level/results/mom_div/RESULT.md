# mom_div: Tier C, falsified. It is calmer than the five-name book, not better

**Momentum with 30 to 100 large US stocks earned what the market earned, no more. It did not beat the live five-name book per unit of risk, neither in 2005 to 2021 nor in 2022 to 2026.** It moves much
less than five names do. But putting only part of the money into the five-name book lowers the risk in the same way, and in both periods that would have earned more (table below).
By ruling C16 a candidate that meets one of its own falsifiers is Tier C. This one meets two.

Excess Sharpe ratios after 5 bp a side, decided on yesterday's close, 95% intervals. "mom_div" is the average of all six cells.

| | Development 2005 to 2021 | Locked 2022 to 11 Dec 2026 |
|---|---|---|
| **mom_div** | **0.50** (0.10 to 0.98) | **0.37** (-0.33 to 1.08) |
| mom_div at double cost | 0.49 | 0.35 |
| Five-name book, lag 1 | 0.60 (0.18 to 1.05) | 0.59 (-0.14 to 1.38) |
| All eligible stocks, equal weight, no costs | 0.58 (0.19 to 1.15) | 0.30 (-0.43 to 1.03) |
| SPY | 0.55 (0.15 to 1.07) | 0.39 (-0.35 to 1.22) |

| Alpha of mom_div a year (t) | Development | Locked |
|---|---|---|
| against SPY | -0.2% (-0.1) | +1.1% (0.2) |
| against equal weight | -0.6% (-0.3) | +3.1% (0.6) |
| against six factors, reported only | -1.6% (-1.3) | -4.2% (-1.4) |

## What decided it

| Falsifier | Found | Met |
|---|---|---|
| 1. Big winners outside the US from 2010 on, after 1% a year cost, must be positive | -0.55% a year (t -0.3) | **yes** |
| 2. Better Sharpe than the five-name book in both periods (C5.5) | -0.10 (-0.28 to 0.13) and -0.22 (-0.62 to 0.20) | **yes**, in both |
| 3. Residual cells better than raw cells in both periods | Sharpe +0.00 and +0.02, mean return lower in both: a tie | no; it would only have dropped the residual signal |

The gaps in falsifier 2 lie inside the noise. The data do not show that five names are better, only that the broad book is not.

The older US set is clearly positive: +3.3% a year in 1927 to 2004 (t 3.0). Outside the US it was +1.8% before 2010 (t 0.7, shown only) and nothing after.

## The lower risk, and what it is worth

| | mom_div | Five names | Difference (95%) |
|---|---|---|---|
| Volatility, development | 21% | 30% | 8.9 points (7.3 to 10.5) |
| Volatility, locked | 21% | 44% | 22.7 points (16.9 to 28.8) |
| Largest loss, development | -54% | -67% | 13 points (-6 to 23) |
| Largest loss, locked | -22% | -42% | 19 points (11 to 38) |
| Largest single position ever | 5% | 47% | |

The honest comparison is at equal risk. Here the five-name book gets only the share of the account that gives it the volatility of mom_div, and the rest sits in T-bills:

| | Share in five names | Return a year | mom_div | Largest loss | mom_div |
|---|---|---|---|---|---|
| Development | 71% | 12.4% | 10.2% | -53% | -54% |
| Locked | 48% | 15.4% | 10.0% | -22% | -22% |

This is arithmetic on the saved paths and no tested rule: the share is known only afterwards, and the small cost of holding it constant is left out. It says that the calm of mom_div can be had by simply
holding less of the other book. What it cannot replace is the protection against one company failing overnight, which the data show badly because failed companies are missing.

The five-name result itself is fragile: 2026 alone brought +95%, and the four largest contributors of the locked period were WDC, SNDK, PLTR and MU. That is no proof for five names.

## The nine criteria (bench)

By the criteria alone it would be Tier B in both volume versions; the falsifiers make it Tier C. The PBO gate of amendment A4 does not apply below 8 cells, so both verdicts are the same.

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Net interval above zero | yes, but SPY passes that too |
| 3 | Adds something | **no**: lower alpha t -0.3 (needed 2.0) |
| 4 | Trial count | yes: deflated Sharpe 0.96 on 61 own trials; 0.00 on all trials of the programme |
| 5 | Locked period | yes: 0.37 against 0.50 |
| 6 | Replication | yes in the US before 2005, no outside the US |
| 7 | Plateau, concentration | yes in development: all six cells positive, largest year 24%. In the locked period 2026 supplies 52%, and without the ten best days the excess return is negative |
| 8 | Tradable | yes: whole shares on 100,000 USD give 0.50 against 0.50 in development and 0.37 against 0.37 in the locked period |
| 9 | Re-implementation | yes: correlation 1.0000, Sharpe gap 0.0004 |

- **Whole shares:** possible, not exact. In the locked period 30% of the small positions of the full book round to zero and 15% stays in cash. With the n = 30 cells it is 4% and 8%.
- **Confirmatory p-value (A9):** 0.62.
- **Smallest detectable Sharpe:** 0.64 in development, 1.0 in the locked period, which cannot settle much on its own.
- **Daily correlation, development and locked:** SPY 0.92 and 0.82, live S&P momentum book 0.82 and 0.84, the other paper books 0.44 to 0.84.

## Two volume versions, and the bugs found

- **Look-ahead in the 20M dollar filter.** It first used adjusted close times volume. Dividends paid later shrink old dollar volumes, so 49 names a day were wrongly left out in 2004. The team lead had proposed that
  definition (C5.2). It was found by the re-implementer and by the developer, and corrected by C11: the volume a trader saw decides, the first version is shown beside it. All numbers above are the deciding
  version. The first one gives 0.50 in development and 0.37 in the locked period, and the same verdict.
- **The first correction was incomplete.** It still contained dividends paid after 2021. Its 7 registry rows are marked invalid.
- **Stocks without 36 months of history** were ranked in two ways. C19 settled it from the text; the other way gives the same Sharpe within 0.001.

What was known when C11 was made: the re-implementer's development figures of the first version, which reached the lead before the developer's own run.

## Limits

- **Survivorship.** About 44% of index members had no price in 2005, 9% in 2020 (store audit) and 1% to 7% in the locked years. No held stock ever stops trading in this data, so the -30% delisting rule never acted. All stock levels, equal
  weight and five names included, are probably too high.
- With n = 100 there were only about 240 to 250 eligible names in 2004 and 2005, so that cell hardly selects in those years.
- 27 large price steps in development could not be explained as split or dividend. They could change at most 29 of the eligibility decisions.
- The read log names the commit of the pre-registration (`67f45ec`). The code that ran is `624fb9f`.

## Judgement

Do not replace the five-name book by this one on the strength of these numbers, and do not trade it as an addition: it is about 0.9 correlated with SPY and adds no return. If five names feel too risky, a smaller share is the
simpler answer. `multi_premium` keeps it as a sleeve only because its roster was frozen before.

Files: `result.json`; daily paths and weights in `data/store/nl_results/mom_div/` (not in git). Code: `scripts/nl/tests_mom_div` (`held.py` for `multi_premium`), `scripts/nl/reimpl_mom_div`,
`scripts/nl/finish_t3`.
