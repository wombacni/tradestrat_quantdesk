# Buying last year's best S&P 500 stock: the picture is arithmetically right and mostly the luck of January

**Correction, 29 December 2026:** the figures for 2001 to 2014 below rest on prices that lack half of the early members. With all of them the best three of the past half year made 3.1% a year instead of 12.2%, and only the index's money from June 2001 to 2021 ([`best_stock_d1`](../best_stock_d1/RESULT.md)).

28 December 2026, on the owner's request. Plan: [`best_stock.md`](../../prereg/best_stock.md), frozen before the run to December 2026 (commit `cb884457`). Not blind: the picture itself shows the result. Tier C at most.

## The answer

**Claim** (mean of the best 1, 2 and 3, 12 months watched and held, all twelve starting months): **NOT SHOWN.** December 2015 to 11 December 2026 22.6% a year against 13.4% for SPY, Sharpe ratio 0.66 against 0.67, largest loss -55%, t of the monthly lead 1.05 (p 0.15). A second agent's own code: 22.6%, 0.66, 1.04.

**The picture rebuilt:** 10,000 became 5.58 million (picture: 5.14), the same twelve stocks, with a fall of 75% on the way. Sandisk had been listed since February 2025 only; with a full year required the pick is Western Digital and 3.4 million is left.

**The same rule by starting month, 2015 to 2026, best one, 10,000 became**

| January | February | March | April | May | June to October | November | December | Median | SPY |
|---|---|---|---|---|---|---|---|---|---|
| **3,388,763** | 208,561 | 244,341 | **893** | 1,265 | 16,270 to 26,991 | 72,681 | 139,647 | 23,169 | 41,667 |

In 2001 to 2014 the January start turned 10,000 into 993. A random pick among the ten best each January had a median of 57,000; 5% passed 370,000.

## The variations (return a year, mean of all starting months)

| Watched, held | 2015-26: best 1 | best 2 | best 3 | best 5 | 2001-14 (flattered): best 1 | best 2 | best 3 |
|---|---|---|---|---|---|---|---|
| 12, 12 months | 20.8 | 23.7 | 22.7 | 21.6 | 6.1 | 9.8 | 9.7 |
| **6, 6** | 18.6 | 27.1 | **27.8** | 26.5 | 11.4 | 11.6 | 12.2 |
| 6, 12 | 14.6 | 21.3 | 23.3 | 23.4 | 14.0 | 12.0 | 13.1 |
| 12, 6 | 19.3 | 23.7 | 22.5 | 20.9 | 6.4 | 7.2 | 7.6 |
| 3, 3 | 23.7 | 22.5 | 20.4 | 18.2 | 2.6 | 1.3 | 4.2 |
| SPY | 12.6 to 13.4 | | | | 5.7 to 6.6 | | |

100 cells in 2015-26: 68 beat SPY in return, 31 in Sharpe ratio, none with a lead of t above 2 (most 1.66). Watching 24 months or holding one month was poor. The table is `grid.csv` in the store.

## Best three of the past half year, held half a year (description, chosen after the grid had been seen)

| June 2001 (or 2015) to | 10,000 became | A year | Sharpe | Largest loss | SPY |
|---|---|---|---|---|---|
| 2001 to 2014 | 47,396 | 12.2% | 0.47 | -71% | 5.7%, 0.30, -55% |
| 2015 to 2026 | 167,699 | 27.8% | 0.77 | -52% | 12.9%, 0.65, -34% |
| **2001 to 2026** | **846,119** | **19.0%** | **0.62** | **-71%** | 87,873; 8.9%, 0.45, -55% |

- **It does not hang on the starting month:** each of the six starts beat SPY in 2015 to 2026 (57,000 to 267,000 against 40,000) and over the whole time (176,000 to 1,450,000 against 88,000); in 2001 to 2014 five of six did.
- **Nor on one name alone, but the lead shrinks:** without NVIDIA 21.0% a year since 2015 (Sharpe 0.64, t 0.9), without NVIDIA, Sandisk, Palantir and Tesla 18.3%. To the end of 2024 18.7% against 13.2%.
- The lead over SPY over all years has t 1.84, and this is one of 100 cells.
- **A market filter did not help.** Only while SPY stood above its 200-day mean (T-bills otherwise, fixed before the run): 2001-14 21.5% and -37% instead of 12.2% and -71%; 2015-26 13.7% and -52% instead of 27.8% and -52% (t of the difference -2.9). Over all years 17.9% against 19.0%, Sharpe 0.65 against 0.62.

## Elsewhere (agent on Sonnet, the 12, 12 rule unchanged, survivors only abroad)

| 2015-26, best 1 / 3, a year | FTSE | DAX | CAC | Nikkei | TSX 60 | US industries (49) |
|---|---|---|---|---|---|---|
| Book | 14 / 11 | 18 / 16 | 10 / 10 | 14 / 20 | 14 / 12 | 18.1 / 14.9 |
| Equal weight, or market | 5 | 7 | 8 | 12 | 14 | 14.3 |
| t of the lead | 1.0 / 0.9 | 1.1 / 1.2 | 0.5 / 0.8 | 0.2 / 0.8 | 0.0 / -0.3 | 0.5 / 0.1 |

US industries 1927 to 2014, free of the survivor gap: best three 13.7% a year against 9.5% (t 2.8), Sharpe 0.52 against 0.40, largest loss about that of the market. **Winners have led for a long time; the lead of one single stock cannot be told from luck.** The half-year form was not run on its own abroad by name; across the grid short windows trailed in 2009 to 2014 and led in 2015 to 2026.

## Faults

- **Seven false days** (found on 28 December 2026 by `mo_narrow_or_wide`): splits and spin-offs without a row in the delisted set count as falls; one of them, Cabot Oil in January 2012, was held by the best three. Not mended here, the figures of this page stand as read. In the later test the repair raised the best three in six parts from 14.4% to 15.1%
  a year (June 2001 to 2021, after costs). The loss table for dead stocks is all but empty in this code; in that test it had no effect.
- **A stock counted twice.** The first run held Sandisk twice in 2026 (two sources joined by ticker instead of by interval; Baker Hughes, Johnson Controls and CBS likewise). Found by the lead and by the second agent independently, mended after the run; a check now stops such pairs. Claim before: 21.8% a year, Sharpe 0.64, t 0.91. The verdict is the same.
- **Dates.** Figures begin when all starting months run: 12, 12 in December 2015 and January 2002, 6, 6 in June 2015 and June 2001. With January to November 2015 the claim is 20.4% against 12.7% (t 0.94).
- **Before 2016** a half to a fifth of the members have no price. The second agent puts the flattery at 1 to 4 points a year (judgement). No pick since 2001 died while it was held; 933 picks were checked, no false price moved one of the top places except Cabot Oil in 2011 (missing).
- Moderna's rise of 177% on 19 August 2026 is not confirmed by a second source. It does not enter a holding return of the picture.
