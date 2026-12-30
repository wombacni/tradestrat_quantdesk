# masters-r06: the look at `ma_coin_trend_step`

**Not passed, so closed (30 December 2026).** The coins with a large price step earned a ratio of 1.04, the others 0.69. The lead of 0.35 is one error wide; the bar was 0.58. It would also have missed the earlier 0.43. This does not show that the condition is worthless: a true lead of this size cannot be told from chance in 3.8 years.

Plan: round page, "Plan of the one look". Code `scripts/research/center/masters/r06_step_split.py`, tests beside it, settings `config/research/ma_coin_trend_step.yaml`. Outputs of every stage and the daily series: store, `nl_results/center/ma_coin_trend_step/`. The bench was not used: the rule had to be imported unchanged from `coin_neutral`.

## Before the look

| Stage | Result |
|---|---|
| Preparation | whole rule 0.922 with an own loader; stopped once, because the plan was not yet on the page |
| Tests on made-up data | 18 passed: planted lead found, none without one, no price of day D changes the split of D, known steps, changes and leavers booked as planned |
| Price steps | 252 symbols that were ever in the 60. Five coins and CTKUSDT read a second time with own code on every fifth day: no difference |
| Check A | whole book 0.9216 (known 0.92) |
| Check B | largest gap of the sum 3e-17 a day |
| Coin-days without a measure | 0 of 336,000 |
| Error of the lead, link of the halves | 0.353; 0.85 |
| Swing a year, large and small half | 8.0% and 6.0% |
| **Bar** | **0.581** (1.645 errors, larger than 0.43) |

One test figure was followed up: with the same trend planted in both halves the lead was -0.40 errors in the mean of 40 draws. With 200 fresh draws it was +0.18, and dealing the steps the other way round turns the sign exactly. So it was chance, and no half is favoured. The mirror is now a test.

## The verdict, line by line

| Condition | Large | Small | Lead | Needed | Met |
|---|---|---|---|---|---|
| Lead | 1.04 | 0.69 | 0.35 | 0.58 | no |
| Lead, changes of half charged | 1.03 | 0.67 | 0.35 | 0.58 | no |
| More traded coins | 0.94 | 0.75 | 0.19 | above 0 | yes |
| Less traded coins | 1.05 | 0.50 | 0.55 | above 0 | yes |
| Checks A and B | | | | | yes |

## Shown beside

| | Whole | Large | Small |
|---|---|---|---|
| Gain a year after costs, on the whole account | 12.4% | 8.3% | 4.1% |
| Part of the gain | 100% | 67% | 33% |
| Swing a year | 13.5% | 8.0% | 6.0% |
| Largest loss | -15% | -9% | -8% |
| Costs a year; with changes charged | 2.0% | 1.1%; 1.2% | 0.8%; 0.9% |
| Money in the market, mean | 24% | 13% | 11% |
| Ratio 2021 (from March), 2022, 2023, 2024 | 0.03, 1.36, 1.60, 0.45 | 0.11, 1.60, 1.52, 0.70 | -0.07, 0.98, 1.52, 0.04 |

| | |
|---|---|
| Lead 2021, 2022, 2023, 2024 | 0.18, 0.62, 0.00, 0.66 |
| Lead at double cost | 0.35 |
| Error drawn from the real days | 0.338 |
| Unbroken stay of a coin in its half | middle 5 days, mean 31 days |
| Still in the same half after 30 and 365 days, among coins in the 60 | 87%, 68% |
| Rank link of the measure with the past 112 days, mean and size without sign | -0.36, 0.36 |
| Rank link with volume; with the deviation | -0.30; -0.15 |

## How to read it

- The link with past losses (-0.36) is below 0.5, but it is there: coins that have fallen do have larger steps. Part of the lead may be that.
- The large half holds two thirds of the gain partly because it swings more, so the share of the gain alone proves nothing.
- The lead is about three times larger among the less traded coins, where the cost estimate is weakest.
- Two readings where the plan leaves a word open, both fixed before the look: the middle is that of the coins with a measure (all had one, so it changed nothing), and a coin that leaves the 60 also keeps its last volume half for the cost of closing.
- The holes of February and April 2022 are in the book as in the known record.

**Next:** `rc-checker` recomputes from the page with own code. Nothing further here.
