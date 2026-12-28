# models-r02, the skeptic on the result `ml_coin_week_rank`

29 December 2026. **Verdict: STANDS WITH LIMITS.** I found no error, no sign of a leak and no false price. The figures are right; the word SUSPECT stays because the plan says so, and its cause is now known: hurdle 9.3 asks a question that does not find errors.
**Without hurdle 9 the verdict would be STOP** (2 and 5 must be met and are missed; 3 is missed as well). Nothing about the read changes.

*Measured* = my scripts `scripts/research/center/models/skeptic/r02_result_build.py`, `_ladder.py`, `_money.py`, `_prices.py`. The rebuilt main, safe and rest books equal the saved daily series exactly (they use the frozen code, so this is no second reckoning; the checker does that). *Read* = `result.json`, plan, code. *Judged* = reasoning. "Error" = one standard error, whole weeks in blocks of four, 10,000 draws. "Points" = percentage points of return a year.

## Findings, by weight

| | What is wrong or at risk | What it changes | What settles it |
|---|---|---|---|
| 1 | The learners are not shown to beat the plain mean of the eight failed signals in the same form: +10 points, 95% -11 to +30 | the claim "learned models find more" is not earned | nothing on these years |
| 2 | The part beyond the eight fades: rank correlation 0.042, 0.022, 0.008; return +39%, +17%, -17% (2022, 2023, 2024) | hurdle 5 is missed for a good reason | nothing on these years |
| 3 | The constant of 30% overstates what is new, because the yardstick is another kind of book | quote 13% to 20%, not 30% | B below |
| 4 | 9.3 calls a book suspect for a lead that is half funding and costs, with a chance error larger than the lead | SUSPECT must not be read as "probably an error" | say so on the page |
| 5 | Half of the safe form's loss is one assumption: 4% between trigger and loss | "forced closing eats the return" is true only for this rule | C below |
| 6 | One coin on one day made 23% (UNFI, 7 June 2022) and lost 11.5% the day after | daily figures and the ten best days hang on it; the Sharpe ratio does not | say so on the page |

## A. Hurdle 9: no error; missed by what the condition asks

**C less D is 0.51 with an error of 0.66** (95% -0.76 to +1.82; measured). The limit of 0.5 was a coin toss. Two equally good forecasters would cross it in about 22 of 100 cases and then fail 9.3 in nine of ten: roughly one in five equal pairs is called suspect (judged, normal curve).

**Where the lead comes from** (points, mean of daily and half way):

| | C less D, return | C less D, Sharpe ratio |
|---|---|---|
| Price | 3.1 | +0.11 (error 0.66) |
| Funding (C receives 2.5, D pays 0.4) | 2.8 | +0.22 |
| Costs (C trades 0.59 a day against 0.67; 0.28 against 0.32) | 1.5 | +0.18 |

So the ordinary explanation holds: **on price the two are the same.** Weights are not the reason: both hold 55 coins, 36 effective ones, largest 6%, equally tilted to calm coins. The years differ: D is better in 2023, C in 2022 and 2024.

**Ranks.** 0.077 against 0.086, difference -0.009, error 0.014. To pass, ours had to lead by about 0.018.
- *The tested figure is mostly calm.* Minus own volatility alone has 0.113 with the same outcome (lesson 13 of the desk). Our mix agrees 0.30 with calm, hers 0.14.
- *After step 3, the scores the books really use:* ours **0.034**, hers **0.064**, difference -0.030, error 0.012. Her trees rank better, clearly.
- *In money it is the other way round* (B and E, seven days, less beta): best less worst fifth 73 bp for ours, 37 for hers; for the middle coin 52 and 85. **Ours earns on few large moves, hers on many small ones.** That is why ranks and money part company, and it is a warning about ours, not a sign of an error.
- *Horizon:* the rank correlation of C's weights rises from 0.024 (one day) to 0.044 (seven), D's is flat (0.055 to 0.064). Ours is slower, hence cheaper.

**Leak: no sign.** A leak would lift the ranking; ours is low and below hers. In the first seven days after the three January fits it is 0.10, 0.18, -0.08 (few weeks, no pattern). Filled a day later 81% is kept. The leak test before the freeze stands.

**The gap of 0.44 bp a day: explained in full.** The published outcome adds up the funding *rates*; the engine pays rate times the price at the stamp. That difference alone is 0.447; the rest is -0.005. The engine is right, the published way is an approximation. The largest gap (66 bp a day, part of 8 November 2022) is 64 bp of this kind: short FTT, sold at 22.02, ended at 1.59, high rates on a price that had collapsed. What is left at most is 30 bp (1 April 2022): 13 coins without a trade at the fill, because this check runs on the unfilled tables; the main form does not have that hole. The next two (10 and 11 June 2022) are one coin each without a trade at the fill (TLM, ICP). The condition could have failed for a reason that is no fault.

**False prices: none found.** The 40 largest coin-days of the main form agree with the coin's spot price, largest distance 4.6 points. Funding rates lie within -3% and +2%; nothing beyond.

## B. "Is this the failed book again?" About half to two thirds of it, yes

| What is held against the main form | Left a year | t | Share |
|---|---|---|---|
| `neutral`, `trend`, mean coin (hurdle 5) | 30.0% | 2.3 | 75% |
| **the known part: the eight signals, same coins, same form** | **19.5%** | 2.1 | **48%** |
| known part, `neutral`, `trend`, mean coin together | 18.4% | 2.1 | 46% |
| **the rest book itself** | **12.8%** | 1.3 | **32%** (95% -26% to 79%) |

- **Why 30 and 13 differ.** `neutral` holds other coins (60 largest) with other weights (by volatility, beta zero, own risk target). Its weekly correlation with the *known part* is only 0.62. What it misses of the same signals falls into the constant. With the matching yardstick the constant is 19.5%, and the first half of hurdle 5 would have been missed too (described; the frozen condition was met).
- The rest book is a little too hard: it pays more costs (10.0 against 8.3 points) and loses the funding (0.4 against 11.0), since funding is one of the eight. On price alone it keeps 22 of 38 points.
- **The truer answer is the rest book, with 13% to 20% as the range.** Its error is large: in 17 of 100 draws it holds half or more. Its Sharpe ratio is 0.64 (error 0.49).
- It is the rest that fades: Sharpe ratio 1.79, 0.86, -0.95. **All of the money of 2024 came from the known part** (25%; main 18%, rest -17%).

*Honest conclusion:* the book is the failed one in a wider form plus something of its own that was good in 2022 and gone by 2024. "Something new" is not shown.

## C. The safe form: 25.6 points

| Piece | Points |
|---|---|
| Cap alone | 7.7 |
| Forced closing alone | 17.6 |
| Both together, extra | 0.3 |

Inside the closings of the safe form (18.3 points given up against holding to the planned end, piece by piece; measured):

| | Points |
|---|---|
| Closed at 36%, booked at 40% | **12.6** |
| The price came back afterwards | 5.7 |
| *of the 18.3:* closings owed to an old entry price (478 of 644) | 14.3 |
| *of the 18.3:* closings a fresh price would have made too | 4.0 |

- In 57% of the closings the hour itself ended back inside the 36%; these cost 14.6 points. A quarter of the closings saved money. The old entry price is an upper bound: some of those coins would have been closed later anyway.
- 367 of 644 closings fall into 2024; PEPE, PEOPLE, ENS and SHIB were closed ten to twelve times each.
- **Fair or harsh? Harsher than a real isolated margin, but not absurd** (judged, no source opened). Right: the mean entry price stays, the margin is lost. Harsh: an exchange closes on its mark price, not on the last trade of a spike; the whole gap of 4% is lost each time; nobody adds margin or renews the position. Kind: closing always succeeds, no slippage beyond 40%, no closing of winners by the exchange.
- With one common margin for the account the main form would never have been near a closing: exposure 1.85 times equity, 2.5 at most, largest loss 24%. Its own danger is another: the largest short was **18% of equity**; tripled in an hour it costs 36%.
- **The miss is a hair:** 14.6% against 15%, error 12.7 points. It carries no information by itself. Hurdle 5 carries the stop.

## D. What carries the money

| | 2022 | 2023 | 2024 | All |
|---|---|---|---|---|
| Price, long parts | -99 | +94 | +45 | +14 |
| Price, short parts | +152 | -58 | -22 | +23 |
| Funding, long parts | +9 | +13 | -11 | +4 |
| Funding, short parts | -1 | +8 | +14 | +7 |
| Net, after costs | 53 | 50 | 18 | 40 |
| Mean coin | -115 | +84 | +24 | -2 |

- **Sides:** both earn over the three years, never both on price in one year. It is a spread, not a bet on the market (own beta -0.00).
- **Weather:** weeks sorted by the mean coin, from the worst fifth to the best: 75%, 57%, 24%, 31%, 21% a year. Best in falls, above zero everywhere. Calm, middle and wild months: 69%, 10%, 41%, no order.
- **Size classes** (read): large -3, middle 19, small 24 points. Yet the form on the 60 largest makes 48%: "large" is a third by spot volume, not the 60 largest.
- **Coins:** 148 of 305 above zero. Ten best 42 points, ten worst -26.
- **The best fifth is not good, it is lucky in the right place:** its middle coin does -133 bp in seven days less beta, no better than the third fifth (-124); its mean is +32. The worst fifth is bad in both (-187 and -54). Best less worst: 86 bp in the mean, 53 in the middle.
- **Days:** ten best 55% of the return. Ten worst take 41% away; without both, 35.5% a year are left. Hurdle 6 cuts one side only, so its 18.4% is a hard figure, not a fair one.
- **7 June 2022:** +23.2%, of it 19.1 from UNFI, which rose 4.5 times (3.42 to 18.78; spot the same). Next day -11.5%. Without that day alone 32.5% a year, Sharpe ratio 1.25; without 4 to 12 June 35.7% and **1.42**. The ratio does not need it.

**Funding, 11.0 points.** Real: rates from the exchange's archive, within its limits, paid at stamps while the position was held; a holder would have got them. But:
- **6.8 of 11 points come from 0.4% of the pieces** (3% or more of their size in a week). TRB, LOOM, UNFI and BLZ alone give 5.7, of it 4.7 in September and October 2023, when longs were paid up to 3% every four or eight hours in a squeeze. Earning it means being long in exactly the coin that everybody is forced out of, in small size.
- The everyday rate (up to 0.01%) nets 1.0 point: shorts get 6.6, longs pay 5.6.
- By year 8, 22 and 3 points. **2024 has 3.** Eleven a year is no forecast.

## E. Against the verdict, for the idea

- No error was found where the plan calls it suspect. All sharp parts of hurdle 9 hold: published spreads to 0.001 bp, her trees to 0.002, money part by part, fills.
- Six hours alone 1.28 to 1.41; filled a day later 1.15; at 10 bp and twice the spread 1.10; both halves of the time above zero (35% and 46%).
- The ranking is above zero in each year (0.044, 0.038, 0.032) and fades slowly.
- Against the known part in the same form something is left with t 2.1.
- The three misses are close, with large errors: safe form 53 of 100 draws at 15% or more, 2024 alone 50 of 100 at 0.8 or more, rest book 39 of 100 at 0.8 or more. **A stop here says "not enough shown", not "shown to be nothing".**

**Would claim too much, for the book**
- "40% a year" without: 1.85 times equity in positions, no margin rule, mean day times 365, 95% interval of the Sharpe ratio 0.47 to 2.37, largest loss 23.8%.
- "Three quarters of the return is new" or "beyond the failed book with t 2.3".
- "Learned models beat the simple signals."
- "Better forecasts than the sister's trees." On price the same, in ranks worse.
- "It works even better in large coins." 60 largest less main: +0.14, error 0.30, with a loss of 32% instead of 24%.
- "Monthly fits are better": +0.10, error 0.27. "The cap costs nothing": less return, and -0.14 in the ratio, error 0.09.
- *What may be said:* the result does not hang on small coins, on the yearly fit or on uncapped shorts. None of the three is a better book, and none may be chosen now.

**Would claim too much, against it**
- "The result is suspect, so probably wrong" or "a leak is likely".
- "Forced closing destroys the strategy": half of that is the 4%, and most closings hang on old entry prices.
- "It is only the failed book": in 83 of 100 draws the main form beats the known part.
- "Ten days made half of it" without the ten worst beside it.
- "Funding is an artefact": it was paid.
- "The ranking is worthless."

## F. Departures from the plan

**None that moves a figure.** Plan hash, settings and code equal the frozen commit `ccb212b795`; the freeze was pushed at 23:48:37, the run started at 23:49:11; one run, 28 rows in the register, a start row in `trials.csv`. Two labels to know:
1. `wr_run.rows_of` / `register` give every row the span 8 January 2022 to 31 December 2024. Forms 19 to 26 end on 29 December, D0 (24, 25) begins on 2 July 2021. The figures are right, the span in register and `trials.csv` is not.
2. `hurdles.csv` prints the verdict of the *hurdle* beside every *condition*: the largest loss of the safe form (met) and six of the seven conditions of hurdle 9 (met) read "False". The page must not copy that column.

## Described checks (performance figures not in `result.json`)

1. C less D: chance error after costs. 2. The same before costs and on price alone; price, funding, costs apart.
3. Rank correlations of our mix and her trees by year. 4. The same after step 3. 5. Calm alone.
6. Weights of C and D against the next 1, 3, 5, 7 days, ranks and bp.
7. Rank correlation by month and in the first week after each fit.
8. The gap of 9.2 split into funding and the rest.
9. Main on known part (three regressions); rest on `neutral`, `trend`, mean coin; rest on known; main on rest and known.
10. Chance errors of rest over main, main less rest, main less known.
11. Rank correlation of rest and known part by year.
12. Price and funding apart for safe form, cap, forced closing, rest, known part.
13. Forced closings piece by piece, in form 6 and form 8. 14. The 4% between trigger and loss.
15. Price and funding by side and year. 16. By coin. 17. Funding by coin, day, size of rate, size of piece.
18. Ten best and ten worst days; without both. 19. Weeks by the mean coin; days by past volatility. 20. Two halves of the time.
21. Mean and middle coin of each fifth: main form, B, E.
22. Without 7 June 2022; without 4 to 12 June 2022; that day in eleven other forms.
23. Seven forms less the main form, chance errors. 24. Chance errors of hurdles 2, 3 and the rest book.
25. Forty largest coin-days against spot.

None is a new version of the book, and none may be passed on as one. They are not in `trials.csv`; the head or lead enters them.
