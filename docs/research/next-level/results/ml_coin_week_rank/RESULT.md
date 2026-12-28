# ml_coin_week_rank, step 1: money on paper, but most of it is the book that already failed

**The learned ranking of coins, long the best fifth and short the worst, made 40.3% a year with a largest loss of 23.8% in 2022 to 2024, after costs. It does not earn a look at 2025 and 2026: verdict SUSPECT, four of nine hurdles missed.**
**Warnings carried from the gate:** missed are 2 (safe form), 3 (2024 alone), 5 (the part beyond the failed book) and 9 (no error found). Without hurdle 9 it would be STOP.

One run on 28 December 2026, plan frozen before it (`ccb212b795`). Net after 5 bp a side, measured half-spread and funding. 8 January 2022 to 31 December 2024. Return a year = mean day times 365.

| | Return a year | Largest loss | Sharpe ratio | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|
| **Main form** (positions of 1.85 times the money) | **40.3%** | **23.8%** | **1.38** (0.47 to 2.37) | 53% | 50% | 18% |
| **Safe form** (cap on shorts, forced closing) | **14.6%** | **25.5%** | **0.53** | 33% | 20% | -9% |
| Rest book (eight failed signals taken out) | 12.8% | 23.8% | 0.64 | 39% | 17% | -17% |
| Bitcoin | 42.0% | 66.7% | 0.77 | | | |
| Coin trend (`coin_neutral`) | 15.5% | 14.3% | 0.92 | | | |
| SPY | 10.7% | 23.4% | 0.61 | | | |

## The gate, line by line

Set by the head of research before any figure existed: 1, 2, 5, 6 and 9 must be met, of 3, 4, 7 and 8 at most one may be missed.

| | Asked | Found | Met |
|---|---|---|---|
| **1** must | Sharpe ratio 1.3 at 5 bp, 0.9 at 10 bp | 1.38; 1.17 | yes |
| **2** must | safe form 15% a year; largest loss up to 50% | **14.6%**; 25.5% | **no** |
| 3 | 2024 alone 0.8 | 0.71 | no |
| 4 | 60 largest perpetuals 0.8 | 1.52 | yes |
| **5** must | regression on the failed book, trend, mean coin: t 2.0; half of the return | 2.34; 75% | yes |
| | rest book: half of the return; Sharpe ratio 0.8 | **32%; 0.64** | **no** |
| **6** must | above zero without the ten best days; half left without the three best coins | 18.4% a year; 60% | yes |
| 7 | each of the six decision hours 0.8 | 1.28 to 1.41 | yes |
| 8 | rank correlation above zero each year; 2024 half of before | 0.044, 0.038, 0.032; 77% | yes |
| **9** must | code: published spreads within 1 bp, her trees within 0.02 | 0.00 and 0.00; 0.001 and 0.001 | yes |
| | money: parts against the published outcome, 0.5 bp a day | 0.44 | yes |
| | forecasts: if more than 0.5 above her trees, then a better ranking too (p 0.10) | 0.51 above; **p 0.75** | **no** |
| | fills: a day later at least 60% left before costs | 81% | yes |

## What stops it

**1. Half to two thirds of it is the failed book.** `coin_neutral` (eight simple signals) had -0.27 in 2025 and 2026.
- With those eight signals taken out one by one, 12.8% a year is left of 40.3%. The regression says 30%, but its yardstick holds other coins with other weights. Against the same eight signals in the same form 19.5% is left (t 2.1). **13% to 20% is the fair range for what is new.**
- **What is new fades:** 39%, 17%, -17% by year; rank correlation 0.042, 0.022, 0.008. All the money of 2024 came from the eight signals.
- The learned mix is **not shown to beat the plain mean of the eight signals** in the same form: +10 points a year, 95% -11 to +30.

**2. Held with a margin for each coin, too little is left.** The cap costs 7.7 points, forced closing 17.6. Of 644 closings, 478 were owed to an old entry price (a position that is renewed keeps it).
The miss is 0.4 points with an error of 12.7; alone it says nothing. The rule is probably harsher than an exchange: 12.6 of 18.3 points lost in closings are the assumed step from the trigger (36%) to the loss (40%).

**3. "Suspect" does not mean "probably wrong".** No error, no leak and no false price was found. The condition that failed compares our forecasts with the trees of `coin_neutral` in her own way of holding: 0.51 better in the Sharpe ratio, with a chance error of 0.66. The limit of 0.5 was a coin toss: about one in five pairs of equally good forecasters would be called suspect. **My limit was a coin toss,** a weak condition in my plan.
- *Where the lead comes from:* funding 0.22, lower costs 0.18, price 0.11. **On price the two are the same.**
- *Why ranks and money part company:* our ranking earns on few large moves, hers on many small ones. After volatility and beta are taken out, hers ranks better (0.064 against 0.034).

## What the gap was

Before the run the arithmetic said 2.1, the related trees had 0.55 to 0.71.
- **2.1 to 1.38: volatility.** The return came as expected (40% against 37%), but the book swings 29% a year and not 17.6%. My figure came from monthly means and was wrong.
- **The ladder** (00:00, to 29 December 2024): all perpetuals 1.42; the same on the 55 common coins 1.03; in her construction 1.40; her trees there 0.89; her trees in our form 0.27. Largest step: the forecasts, 0.51, within chance. Her figure rises from 0.63 to 0.89 by the change of years and coins alone.

## What carries the money

- **A spread, not a bet on the market.** Own beta 0.00. It made 75% a year in the fifth of weeks in which coins fell most, 21% in the best.
- **Funding: 11 of 40 points.** It was really paid. But 6.8 of them come from 0.4% of the pieces, squeezes in a few coins in September and October 2023; in 2024 it was 3 points.
- **Few large moves.** The ten best days are 55% of the return (without them 18.4% a year; without the ten best and ten worst 35.5%). On 7 June 2022 one coin (UNFI) made most of +23%, and -11.5% followed the next day.
- **The largest short was 18% of the money;** had it tripled within an hour, 36% would have been lost.
- **Not a book of fallen coins:** 17% of the worst fifth had lost 30% or more in 28 days, 12% of all coins.
- *Not to be chosen now:* the 60 largest perpetuals (47.8%, 1.52) and the monthly fits (47.1%, 1.48) look better than the main form; the leads are +0.14 (error 0.30) and +0.10 (error 0.27).

## The skeptic

[Note](../../../center/departments/models/notes/models-r02_skeptic_result.md): **stands with limits.** 25 described checks, none a new version. His case for the idea: every decision hour, a later fill and doubled costs hold up, the ranking is above zero in each year, and all three misses lie within chance. **The stop says "not enough shown", not "nothing there".**

## The recomputation

A second person built the whole step again from the plan and the settings alone, own code (`scripts/research/center/models/check_week_rank/`, [note](../../../center/departments/models/notes/models-r02_checker.md)). **He agrees, with named differences.**

| | Return a year, own and run | Sharpe ratio, own and run | Daily correlation |
|---|---|---|---|
| Main form | 40.25%, 40.25% | 1.380, 1.380 | 1.00000 |
| Safe form | 14.62%, 14.62% | 0.535, 0.535 | 1.00000 |
| Rest book | 12.85%, 12.81% | 0.644, 0.641 | 1.00000 |
| Known part | 30.74%, 30.63% | 1.021, 1.018 | 0.99994 |
| Her trees in her way, daily; half way | 10.1%, 9.8%; 11.3%, 11.1% | 0.802, 0.777; 1.012, 0.995 | 0.9994; 0.9997 |

- **Hurdles 1 to 8: the same yes and no.** Regression 30.0% with t 2.34, 644 forced closings and the money check of 0.442 bp are the same too.
- **Hurdle 9, and with it the word, hangs on 0.010.** He found our forecasts 0.489 above her trees, the run 0.510; the condition begins at 0.5. **By his figure the condition is not asked, hurdle 9 is met and the word is STOP.** The cause is one sentence of my plan: over which coins her score is ranked. He took her own 60, the run the common coins. Both readings give the same figures in both programs; he calls the run's the better one.
- **The registered verdict stays the run's: SUSPECT. By the plan there is no read either way,** because hurdles 2 and 5 are missed in both.
- Two faults of his own he found and mended, one before and one after opening the run's result; both stand in his note.
- *Not recomputed:* SPY, size classes, sides, months, the stress of a tripling short, the share of fallen coins, and the skeptic's figures.

## Limits

- One exchange, three years that the desk had read before, one factor behind most coins. The week-ahead horizon was chosen after its published spread was seen.
- Forms 19 to 26 end on 29 December 2024 and forms 24, 25 begin in July 2021; the register gives all rows one span. `hurdles.csv` shows the verdict of the whole hurdle beside each condition.
- Two holes in the archive (26 February and 1 April 2022, 48 and 49 perpetuals) were filled from spot. Filling them moves the two books of `coin_neutral` by nothing that matters: 1.694 to 1.689 and 0.922 to 0.931.
- Not modelled: larger orders, exchange failure, winners closed by the exchange.

## What follows

2025 and 2026 stay closed for this plan. By it there is no second version on these years. **On 28 December the owner asked to go on with it all the same**, as amendment A13 of the protocol allows: `ml_coin_week_rank_v2`, with one change in how positions are held, is planned apart and counts its own trials.

Files: `result.json`, `forms.csv`, `hurdles.csv`, `months.csv`; plan [`ml_coin_week_rank.md`](../../prereg/ml_coin_week_rank.md); code `scripts/research/center/models/week_rank/`. Daily series only in the store.
