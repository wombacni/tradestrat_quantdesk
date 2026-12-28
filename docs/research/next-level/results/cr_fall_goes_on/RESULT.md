# Shorting coins after a deep fall: stopped in development, 2024 lost money

**The rule made 7.0% a year after costs from 2022 to 2024, with a largest loss of 10.1%. The test ended there: 2024, named beforehand as the warning sign, lost 4.7%.** Three collapses of 2022 (LUNA, ANC, FTT) carry the gain. Without the three best cases 1.7% a year is left, which cannot be told from zero.

**What the miss means:** it refutes the size of the effect first seen (2.7% net a case), not half of it. A smaller effect is neither shown nor refuted.

Step 1 of the plan [`cr_fall_goes_on`](../../prereg/cr_fall_goes_on.md), frozen and pushed before the run (commit `ba01f21c`), run once on 28 December 2026. By the plan 2020 and 2021 stay closed for this rule, and 2025 and 2026 were not opened.

## The rule

A coin loses 20 or 30% against the median coin within one, two or three days. Its perpetual is sold short, five similar coins that did not fall are bought for the same money, held two, four or six days, with a stop at +20%. The result is the average of the 18 settings, 10% of a setting's money a case, for an account of 100,000 dollars on Binance.

## The answer

| 2022 to 2024, after costs, funding and stops | Money a year | Largest loss |
|---|---|---|
| **Main form** (90% interval -1.2 to +15.8%) | **+7.0%** | **-10.1%** |
| 10 bp a side; 25 bp a side (5 bp above) | +6.3%; +4.5% | -10.6%; -12.6% |
| Without the three best cases | +1.7% | -10.1% |
| Twice the size, as arithmetic | +13.9% | -20.3% |

| Condition to go on | |
|---|---|
| Net mean above zero, one-sided p at most 0.10 | yes, 0.085 |
| Largest loss at most 50% | yes |
| Above zero without LUNA, FTT, SRM, ANC, RAY | yes, +1.7% a year |
| Above zero without the three best cases | yes, +1.7% a year |
| **2024 alone above zero** | **no, -4.7%** |
| At least 12 of 18 settings above zero | yes, 18 |
| Above zero if exchanges close shorts by force in a crash | yes, +6.7% a year |

| Year | Pair | Without the five collapses | Falls |
|---|---|---|---|
| 2022 | +14.0% | -1.7% | 59 |
| 2023 | +11.6% | +11.6% | 48 |
| **2024** | **-4.7%** | **-4.7%** | 117 |

One member of the team knew a relative figure of 2024 before the freeze (last section). The error of that year is 10 points, so the loss itself is not proven either.

## What is behind it

- **The short earned (+7.6% a year), the five matched coins did not (-0.7%).** But without the five collapses the short makes 0.9% a year.
- **A quarter of the entries were stopped,** each at a cost of about 19% net: 35% of them in 2022, 8% in 2023, 28% in 2024. The good year 2023 is the year without rebounds.
- **223 falls, 1,684 entries.** A deep fall counts in up to 18 settings. An entry brought 2.2% net, a fall 1.0% before costs (-0.8 to +2.8%).
- **"18 of 18 settings" is one fact, not eighteen:** they move together (0.74). In 2024 six were above zero.
- **Contracts that ended while held brought 11 of the 20.9 points,** nearly all of it LUNA, ANC and FTT held to the last trade. Whether an exchange would have left such a short open is doubtful.

**Why the first sight was better.** The skeptic had seen 5.6% in four days. It shrinks to 3.4% when only the first day of a fall counts, matched coins must not have fallen themselves, falls after delisting notices are in and the stop works; to 2.7% after costs, and to 0.2% in 2024. (Two-day falls of 30%, described after the result.)

## What must not be read into it

- 2022 and 2023 as "good years": 2022 was three coins.
- "2024 was only the coins with a delisting notice." Nine such falls lost 4.9 points, as much as the whole year. That was found by looking at the losses; a filter on notices, depth, stop or market state tried on these years again would prove nothing.

## Checks

- **Recomputed** by `rc-checker` with own code from the plan: 6.95% a year, largest loss 10.14%, all 1,684 entries the same, daily correlation 1.000; every condition the same. One sentence of the plan about the hour of the half-spread can be read in two ways; that moves 0.04 points a year.
- **The 30 largest rises after falls,** listed without the test's code: no loss is missing. 22 were cases that day (one kept out by the cap), 8 lay in the quiet days after a case.
- **The skeptic** found no fault in the code and holds the stop to be right.

## The leak before the freeze

A faulty script showed the skeptic that 2024 lay about 3.4% a case below the rule's three-year mean. He reported at once that he knew something, not what. Afterwards he advised to drop an interval from the first condition, which would have made it easier; the head set p at most 0.10 instead, and it held. The 2024 condition was older than the leak and unchanged. The outcome is the same with or without his advice.

## Limits

One exchange. The order book within 1% is known for a fifth of the fills, elsewhere the least seen (36,000 dollars) is assumed. Forced closing of winning shorts is covered only for hours in which the average coin fell 15%. Coins of 2022 to 2024 had been read for the first sight, so these years could never have proved the rule.

Money at work was 6% on average, long and short together, and 88% at most; idle money earned nothing.

Files: [`result.json`](result.json), [`settings.csv`](settings.csv); output [`step 1`](../../../center/departments/crypto/notes/crypto-r01_falls_step1.txt), [`recomputation`](../../../center/departments/crypto/notes/crypto-r01_falls_check.txt), [`skeptic`](../../../center/departments/crypto/notes/crypto-r01_skeptic_plan.md); code `scripts/research/center/crypto/falls/`.
