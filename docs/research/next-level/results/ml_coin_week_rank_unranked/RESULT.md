# ml_coin_week_rank_unranked: stopped. On the days the rule left a coin out, its eight signals lost money

**Same signals, same weeks: an answer here and the parent's yes are not two independent answers.**
**The word is STOPPED: -9.0% a year after costs in 2022 to 2024, largest loss 42.2%, positions fully paid, nothing borrowed.** Without 2022 it is -0.5%. Both had to be above zero. The read of 2025 and 2026 is not made; those years stay unopened for this list.

Three limits belong beside the word.
(1) **Not other coins, but the same exchange's coins on other days:** days on which the confirmed rule passed them over, mostly because they trade too little on the spot market.
(2) It tests the eight simple signals, **not the learned rule that was confirmed and runs in the depot.**
(3) A loss of this size lies within chance (t -1.0). Shown is that the signals earned nothing here, not that they work the wrong way round.

One run on 29 December 2026, plan frozen before it (`821a2a261e`, plan `a5021dd66cc6`), 8 January 2022 to 31 December 2024 (1,089 days). Net of 5 bp a side, measured half-spread and funding. Return a year = mean day times 365.

| Fully paid | Return a year | Largest loss | Sharpe ratio | 2022, 2023, 2024 |
|---|---|---|---|---|
| **The form of this test** | **-9.0%** | **42.2%** | **-0.61** (-1.98 to 0.81) | -26.2%, -18.7%, +17.6% |
| Twice the costs | -13.7% | 46.8% | -0.93 | -30.7%, -23.4%, +12.6% |
| Stress (margin 10%) | -11.2% | 44.9% | -0.75 | -27.1%, -22.9%, +16.0% |
| Twice the money, each coin on its own margin | -26.5% | 74.9% | -0.91 | -76.5%, -40.2%, +36.0% |
| Twice the money, one shared margin, no forced closing | -5.6% | 61.7% | -0.19 | -46.6%, -22.7%, +51.5% |
| *Beside it: the same signals on the coins the rule did rank, same days* | about +15% (half of the published 30.6%, which used twice the money) | | | |

## What happened

- **It is not the costs.** Before costs, with funding received, the book made -4.2% a year. Costs were 4.8%, funding brought 4.1%.
- **The shorts lost.** The short parts lost 27.8 points a year before costs, the long parts made 23.5. 45 shorts were closed because the coin had about doubled, worth 5.6% of the money a year (the confirmed rule in the same years: about 3.2%).
- **The ranking did not rank.** The link of the score with the week to come was below zero in 6 of 12 quarters, five of them in 2022 and 2023.
- **2024 was good and is no find.** +17.6% in one of three years; January to March alone made 27.9 points, the rest of the year lost. No year may be picked out after the figures.

## Beside the word, no gate

- **Link with the parent's books:** daily correlation 0.30 with its book, 0.27 with its known part. The constant beside both is -14.4% a year (t -1.6).
- **Overlaps:** 3.1 of 75.8 held coins a day stood in the parent's list too (4% of coin-days); they brought -0.1 points a year.
- **Never on either list up to that day:** 2.7 coins a day, -0.7 points a year.
- **Contracts first traded in 2022 to 2024:** +5.6 points a year; older ones -14.6.
- **Without a spot pair:** -0.8 points a year, on 4% of the coin-days.
- **Without the three best coins** (BEL, RAY, FLOKI): -15.8% a year.
- **Charge beside the fee:** 2.7 bp a side.

## Is there an error? None that touches the word

- **A second person** rebuilt list, score and book from the plan's text before he opened these figures ([note](../../../center/departments/models/notes/models-r04_checker_step1.md)): the same coins at all 492,652 places, daily correlation 0.9999999, -8.968 against -8.972% a year, the same 45 stakes lost, the same word. He checked every signal's sign and four positions by hand against the raw bars. For size, beta, the order of equal scores and the engine he used frozen or earlier code, not his own.
- **The program** first gave the parent's published figure of these years (30.6258% a year) exactly.
- **A sentence of the plan is wrong.** It says "nothing with fewer than 20 coins". The frozen function also asks for five coins in each fifth, so **the real floor is 25.** That emptied 192 decisions of 2022. By the sentence as written the book makes -9.4%; the word is the same.
- No skeptic attacked this result; the head of research did not ask for it after a stop.

## What follows, as written before

- **No read, no other form, no second look at this list.** That holds for 2024, for new contracts and for the shorts left out.
- **The depot's choice is not widened** with these coins. The depot goes on unchanged: it runs the learned form on the parent's list.
- **What we expect of the depot: about 6.5% a year instead of 7.5%,** the figure the plan set for a stop. A judgement, not a measurement.
- *A guess, not tested:* the signals may need coins that also trade a lot on the spot market. The desk found and chose them on just such coins, so their record there may flatter them.

## Limits

One exchange, one run on development years. In 2022 the top traders' ratio is missing on 82% of coin-days, and 13 days have fewer than 20 coins. Fills at the open plus half-spread. Positions the exchange closed on the winner's side, caps on open interest and notices of delisting are not in the data. The five forms share the same picks.

Files: `step1/result.json`, `step1/forms.csv`; plan [`ml_coin_week_rank_unranked.md`](../../prereg/ml_coin_week_rank_unranked.md); code `scripts/research/center/models/week_rank_unranked/`. Daily series only in the store.
