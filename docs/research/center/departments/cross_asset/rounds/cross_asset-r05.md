# Round cross_asset-r05: one book out of the parts that held

30 December 2026. Stage: `scouting`. **No return, ratio or curve of a joint book was computed for this page; two slips are named under "Slips".**

## What I change after the last feedback

- **Gates before returns, as in round 4.** The parts, their links and the arithmetic come first; the rule for the weights is written before any joint figure.
- **I look for what speaks against my own find first:** what a part is worth in its fair expectation, what it costs to hold it beside an index held in full, what happens if the exchange fails.
- **Memory first:** `audit_combinations`, `portfolio_core`, `portfolio_multi`, `multi_premium`, `search_portfolio`, `x_rebuilt_books`, `line_high_return`, `idea_hr_stacked_book`, `three_books.py` read before anything was counted.

## The rule for the weights, first version (30 December 2026, before the arithmetic and before any joint return; points 4, 5 and 7 are replaced below)

1. **Core:** the index fund with 100% of the net worth (SPY; the same rule once with QQQ).
2. **Coin account:** 10% of the net worth at the exchange, borrowed from the broker against the fund (T-bills plus 2.5 points, the desk's standing charge). It is the margin of all parts together, and it is the most that may lie at an exchange.
3. **Parts:** `ml_coin_week_rank_v2`, the trend book of `coin_neutral`, the American book of `coin_premia`. Each runs unchanged on a stake of **20% of the net worth**. Equal stakes are nearly equal risk, because the three swing alike (14, 13 and 12% a year), so no past swing has to be estimated.
   All parts together get 60%, however many they are: **a fourth part takes its share from the others, it adds none.**
4. **Reset once a month,** first New York session: fund back to 100%, account back to 10%, stakes back to 20%. Gains of the coins buy fund, losses sell fund. In between nothing is topped up.
5. **Brake,** looked at once a day at 00:00 UTC, acted on an hour later: (a) the account is below 5% of the net worth of the last reset: all parts to half until the next reset; (b) it is below 2.5%: all parts closed until the next reset; (c) the positions together are larger than eight times the account: all cut alike to eight times.
6. **No choice by past return, ever.** A part leaves only when its own frozen rule stops (fewer than 25 coins, for example); its stake stays empty then.
7. Taxes are left out; so are the exchange's own closing of winning positions and any order limit.

**Why not in it.** `multi_premium` is no neutral book but 83% long funds; it would need a loan for its whole size. `ndx_gold_mix` is another core, not a part. **Neighbours, as a check, two:** half the size (stakes 10%, account 5%); the account paid out of the fund instead of by a loan (fund 90%, account 10%).
**Why 20% and 10%.** The three books hold 2.1 times a stake on average and 3.4 at most (`notes/cross_asset-r05_gross.txt`), so 42% and 67% of the net worth, 4 and 7 times the account. At a maintenance margin of 10%, twice what the desk assumes for small contracts, that binds 4 and 7 of the 10 points.

## The answer of this stage

**With gains the skeptic and I can stand behind, the stack leads the index by about 1.7 points a year, and by about 1 point when the risks of the exchange are charged in full: on the head's line for stopping, not above it.** With the middle of the ranges on the parts' own pages it is 3.1.
All of it needs a loan and one shared margin account, 4 dollars of positions for each dollar in it. Fully paid, the owner's main form, there is no lead: -4.2 points a year if the coins take the place of the fund (-2.8 at the higher gains), -1.6 if all is borrowed.
**It cannot be proved in useful time:** some 25 years for a t of 1.65 at 1.7 points, 7 years at 3.1.

## Nearest earlier work, and what is new

| Earlier | What it was |
|---|---|
| `audit_combinations`, `portfolio_core`, `portfolio_multi`, `x_rebuilt_books` | mixes in place of the index; smaller loss, no lead. The best mix of one span said little about the next (rank link 0.13) |
| `multi_premium`, `search_portfolio`, `PORTFOLIO_PROPOSAL.md` | calm books expected to earn less than SPY |
| `line_high_return`, **`idea_hr_stacked_book`** | the stack itself, by arithmetic, with the premia book on top: +0.6 to +1.9 points before tax; parked by all six panel members. No live stacked fund beat its index (PIMCO 10.70 against 10.91% a year since 1995) |
| `three_books.py`, "Beside the coin trend" on the page of `coin_premia` | joint figures of trend with America and of trend with two other books **were seen before**: so two of the three parts are no fresh pair |

New: the second source is neutral coin books that need margin and no loan of their whole size, and the ranking has never been put beside the other two.

## 1. `multi_premium` and `mom_div` (by reading and by splitting the finished record, `notes/cross_asset-r05_premium.txt`)

**The word Passed can stand. It does not hang on `mom_div`: without it the book is as good.**

| | 2009 to 2018 | 2019 to 11 Dec 2026 |
|---|---|---|
| Sharpe ratio with, without `mom_div` | 1.09, 1.00 | 0.78, **0.80** |
| the same at double costs | 1.01, 0.92 | 0.70, 0.73 |
| SPY; 60/40 | 0.79; 0.98 | 0.70; 0.64 |
| Alpha to SPY with, without, points a year | 2.8, 3.0 | 1.6, 2.2 |
| Share of `mom_div`: mean, most | 8%, 11% | 7%, 10% |
| Its part of the gain above bills | 1.0 of 4.8 points | 0.7 of 4.3 |

- **Which years, which list.** The book stands on 2009 to 2026. `mom_div` picks from the S&P 500 members of each day, but only those with a price in the old store: 44% of members had none in 2005, 9% in 2020, 1 to 7% from 2022.
- **What `mom_div_d1` settled:** February 2017 to December 2026 with 80 added companies, -0.4 points a year (-1.1 to 0.2), unchanged. **Open: 2009 to January 2017,** eight of the ten years of development.
- **How bad could it be?** Flattery of 4 points a year (the rough figure on the page of `best_stock_d1`; that rule buys three names, this one 30 to 100) costs the book 0.3 points a year and brings 1.09 to 1.02. To fall to SPY's ratio `mom_div` would have to be flattered by **17 points** a year, to that of 60/40 by 6.
- **P2** met (0.78 of 1.09; more if the early figure falls). **P3** not touched, later years only. **P4** met against SPY under every sensible flattery; the lead over 60/40, named beside it, is thin and could go. **P5** not touched: the futures set holds no shares. **P6** met.
- **A second list of survivors in it:** `muni_cef_january` knows only living funds. Without it 1.03 and 0.76: nothing hangs on it either. Leaving out both at once was not computed.
- **A rerun `mom_div_d2`** on `ext/sharadar/panel`: one frozen plan by A16, the old rule on the panel's list (the matching of companies exists in `scripts/research/best_stock/rerun_d1.py`), then `multi_premium` 2009 to 2018 with the new part; a skeptic, a checker, one row in the count. It would spend the first reading of this rule on 1999 to 2015 of the vanished companies.
  It could lower the record of `mom_div` and the thin lead over 60/40. **It can hardly change the word, and this round does not need it.** The owner's standing rule on better data still asks for it one day.

Two weak points for `config/passed.yaml` (the head's file): "One part, about 8% of the book, was built to 2016 on a list that lacks vanished companies. Without that part the figures are the same."

## 2. The parts

Swing a year and largest loss on each part's own years. "Fair" is the gain a year on a stake: from the part's page, and the figure of the skeptic, which I take.

| Part | Years | Costs inside | Fair by its page | **Reckoned with** | Swing | Largest loss | Money it needs | If the exchange fails |
|---|---|---|---|---|---|---|---|---|
| Coin ranking `ml_coin_week_rank_v2` | 2022 to Nov 2026, of these 2025 and 2026 unseen | 5 bp a side, half-spread, funding | 6 to 7% | **5%** | 14% | 11% | holds 0.91 of the stake, most 1.19 | margin lost |
| Coin trend, `coin_neutral` | Mar 2021 to Dec 2026 | the same | ratio 0.5 to 0.9, so 7 to 12% | **6.2%** | 14% | 17% (16% in the read) | 0.26, most 0.68; net money -0.6 to +0.6 of a stake | margin lost |
| Coins, American demand, `coin_premia` | Apr 2021 to Dec 2026 | the same | ratio 0 to 0.6, "little or no gain" | **1.2%** | 12% | 11% in the read | 0.92, most 1.94 | margin lost |
| `multi_premium` | 2009 to Dec 2026 | 2 to 15 bp, loan at bills + 2.5 | ratio 0.5: 2.5% above bills | not stacked: the loan takes 2.5 | 5% | 10% | 83% long funds, its whole size | none |
| SPY as core | 2004 to Dec 2026 here | none | 5.4 points above bills in growth | the same | 19% | 56% (above bills) | 100%; margin rule: at least 25% own money | none |
| QQQ as core | same | none | no figure on file; taken as SPY | the same | 22% | 54% (above bills) | the same | none |
| Nasdaq with gold as core | Nov 2004 to Dec 2026, monthly from 1971 | yes | less money than QQQ, 18 against 21% | no lead, not used | 15% | 34%, 48% before 2004 | 100% | none |

- **Real rules.** Loan against a fund: the owner's own part at least 25% of the fund's value (FINRA rule 4210), half for new purchases (Regulation T). With a loan of 10% only a fall of 87% would call it. Interactive Brokers names its benchmark plus 1.5 points for the first 100,000 dollars (search extract, undated), Alpaca 6.75%; reckoned with bills 4.25 + 2.5 = 6.75%.
  Exchange: own money must stay above the maintenance margin of all positions, 0.4 to 3% for most contracts, 5% common for small ones at the end of 2026, single ones 10 to 17% (`models-r02_margin_rules.md`, a third party's table). Raised at short notice.
- **Exchange failure.** No insurance. Of 80 Bitcoin exchanges founded 2010 to 2015, 38 had closed by a study of 2018 (search extract); large ones fail less often, no yearly rate for them is known. Reckoned with 1 in 100 a year, and 3 in 100 beside it.

## 3. Links between the parts (`notes/cross_asset-r05_links.txt`; 10 January 2022 to 30 November 2026, 1,222 sessions)

| | Day | Month (58) | Quarter (19) |
|---|---|---|---|
| Ranking with SPY | -0.01 | -0.12 | -0.47 |
| Trend with SPY | -0.17 | 0.02 | -0.10 |
| America with SPY | -0.05 | -0.30 | -0.42 |
| `multi_premium` with SPY | **0.69** | **0.79** | 0.72 |
| Ranking, trend | 0.11 | 0.07 | **0.55** |
| Ranking, America | 0.12 | 0.21 | **0.46** |
| Trend, America | 0.09 | 0.22 | **0.38** |

| Mean on the ten worst of SPY (how often it fell) | SPY | Ranking | Trend | America | `multi_premium` |
|---|---|---|---|---|---|
| Days | -4.3% | +0.5% (1) | +0.8% (3) | +0.5% (2) | -0.9% (10) |
| Months | -6.1% | +3.4% (2) | +1.1% (5) | +2.6% (1) | -1.8% (10) |

- **The coin books do not fall with the index.** The gains in its worst months are ten cases of one era and are used nowhere: no year like 2008 and no March 2020 is in it.
- **`multi_premium` is no neutral book.** It fell on each of the ten worst days and months.
- **By the day nearly free of each other, by the quarter not.** Good and bad quarters come together (few quarters; at the edge of chance). Days on which all three fell by more than a daily swing: 9, against 2 expected. Three parts are not three independent chances.
- **Shared coins and signals.** Trend and America hold a third of the smaller book's money in the same coin on the same side and a third on opposite sides; netting saves 14% of the positions. The ranking's eight signals are those of the failed `neutral` book, among them the momentum of 28 days, which is one of the trend's five spans; America's two signals are its own. All three earned with shorts in a market where the mean coin fell.
- **A find beside it:** the desk's records of `coin_neutral` and `coin_premia` carry each day one day late (`research_record.py`, `_perpetuals`: the row's money is made on the day of the decision, from 01:00 UTC on). No Passed condition moves; the daily link with SPY on the site is too small (trend -0.17, not -0.11). `three_books.py` has the same lag. Confirmed by the skeptic.

## 4. The rule, second version (after the skeptic, still before any joint return; sizes unchanged)

1. to 3. as above: fund 100%, coin account 10% on a loan, three stakes of 20%, a fourth part shares the 60%. **Least net worth 125,000 dollars:** the ranking needs a stake of 25,000, or its orders fall below the exchange's smallest.
4. **Reset** at the close of the first New York session of a month; the coin stakes change at the next 01:00 UTC. Each part keeps its own ledger, as if alone, so its stake grows and shrinks with it inside the month. The ranking sizes new parts by the new stake and leaves living ones alone (seven days); the other two change at their next decision.
5. **One position a coin** in the account, the sum of the three books. **Every short of the ranking carries a stop order at 1.9 times its mean entry:** there the tested, fully paid form loses its stake; a shared account would let it run on.
6. **A stop against errors, no protection against a jump,** looked at every hour: (a) if a margin of 10% of all positions binds more than 60% of the account, all targets are multiplied by one factor that brings it back to 60%, until the next reset; (b) if the account is below 2.5% of the net worth, everything is closed. The first version's halving at 5% is dropped: it would lock a loss in without a reason.
7. **After (b), or if the exchange fails, nothing is refilled without the owner's word.** So 10% of the net worth, plus the gains of the running month, is the most the exchange can take.
8. No choice by past return, as before. Left out: taxes, slips of tether against the dollar.

## 5. The arithmetic (`notes/cross_asset-r05_arithmetic.txt`; assumed gains, measured swings and links)

Against SPY; against QQQ the figures are the same to a tenth. Swing of the lead 5.0 points a year. Loan 0.68, exchange failure 0.10, resets 0.03 points a year are taken off.

| Gains of the coins | Lead a year | On 125,000 dollars | Ahead after 1, 3, 5 years, of 100 |
|---|---|---|---|
| Middle of the pages' ranges (6.5, 9.6, 3.6%) | +3.1 | +3,900 | 72, 81, 85 |
| Lower end of the pages' ranges | +1.8 | +2,200 | 63, 69, 72 |
| **Reckoned with (5, 6.2, 1.2%)** | **+1.7** | **+2,100** | **62, 68, 71** |
| the same, one account in 20 years lost to forced closing | +1.2 | +1,500 | |
| and the exchange failing 3 times in 100 years instead of 1 | +1.0 | +1,200 | |
| and a quarter of the coins' gains taxed | +0.4 | +400 | |
| Half of the pages' middle | +1.2 | +1,500 | 59, 65, 69 |
| Half of the figure reckoned with | +0.4 | +600 | 53, 56, 57 |
| **Nothing there** | **-0.8** | **-1,000** | 44, 39, 36 |
| *Ten points more SPY for the same loan* | *+0.4* | *+600* | |

- The chances count an error of 2 points a year in the coins' gain (my judgement), except in the rows of half and of nothing; the row "half of the pages' middle" is from the first run of the program.
- **Break-even:** the coins may earn a third of the figure reckoned with; below that the loan eats it.
- **Largest loss in five years, drawn from 2022 to 2026:** SPY 24% (one in twenty 39%), the stack 22% (35%), at zero gains 23% (39%); QQQ 33% (53%), the stack 31% (50%). No help worth the name. **By hand:** a March 2020 (-34%) with a lost coin account is about -44%, a 2008 (-55%) about -65%.
- **Coin account:** worst day -1.3% of the net worth by daily closes, worst 21 days -3.2%; never below 7% of the net worth by the hour, positions at most 5.7 times the account. Enough at a margin up to 15%; at 20% it fails in 6 of 59 months (skeptic, by the hour).
- **The worst joint day:** 10 October 2025. The longs alone lost 8.3% of the net worth in ten minutes; the shorts paid for it. Had the exchange closed all winning shorts first, the account would have been gone or nearly. How likely that is nobody has published.
- **Neighbours:** half the size halves everything (+0.8, swing 2.5; needs 250,000 dollars). The account paid out of the fund: +1.2.
- **The place for a fourth part** (`crypto-r06`): it takes from the others, so it raises the lead only if it earns more than their mean, about 4% on a stake. Otherwise it only steadies.

## 6. Plan for days to come, main points (card `ca_stacked_book`)

- **Watched:** nothing new is opened. The three books already run in simulated depots; the stack is a sum over them by the rule above, with the loan charged. Beside it SPY, QQQ and 110% SPY. The trend runs there on prices of another exchange (Bitget): to be named, or worked out on Binance's files.
- **Judged:** once at the end of 2027 and once at the end of 2028, **not before the frozen looks of `ml_coin_week_rank_forward`**, which use the same days.
- **What two years can decide:** the assumptions. The rule falls if one of these is met: daily link of the three together with SPY above 0.3; their swing above 7.5 points a year; the stop of point 6 pulls once; loan and margin cost more than 1.2 points a year; two of the three parts stopped by their own rules.
- **What they cannot decide:** the lead. After two years a t above 1.65 comes in 12 of 100 cases if the figure reckoned with is true, in 3 if nothing is there. The coins together end below zero in 24 of 100 and in 50. A loss after two years stops it all the same: that is prudence, no proof.

## The skeptic (`notes/cross_asset-r05_skeptic.md`): stands with limits

Taken over: his gains as the figure to reckon with, the fully paid form first, forced closing of winners, brake, refill, ledger, stop orders, least size, chances with the error of the gains in them. I checked his fully paid figures and the loan (the same) and mended the month he found missing in `r05_links.py`.
His attacks on the alignment of the days and on the fully paid series in a shared account failed. No second person has rebuilt links and arithmetic line by line; he recomputed the main figures.

## Slips

- The skeptic's scratch script printed the running money of the three coin books together, means included, for 20 hours (10 October 2025, 7 June 2022). He quotes no figure and sent me none.
- A command of mine printed the first row of the record of `coin_neutral` (one day of March 2021) from the private clone on the screen. It is in no file.

## What the lead advises

1. **No joint history.** All its years are read, two of the parts were seen together, and it would show the test gains and not the fair ones. It could only flatter.
2. **No depot proposal to the owner now.** About a point a year for a shared margin of four times and 10% of the fortune at an uninsured exchange is no offer to somebody who asked for stakes fully paid.
3. Close the round as `useful_negative`, or, if the head wants it, freeze the rule and let the sum run beside the three depots at no cost.
4. **What would change the answer:** parts that earn 8% or more on a stake in a fair reading. A calmer mix of what is there does not.

## Feedback of the head

**Verdict, 30 December 2026: useful negative.** No joint return was used for the decision.

- *Good:* the arithmetic came before the curve. A joint history from 2021 on would have looked splendid and meant nothing; the table with half gains and with none says it plainly. The reading of `multi_premium` settles an open question: the word Passed stands.
- *Weak:* the skeptic's scratch script printed what the plan forbade, and one row of a private record reached a screen. Both were owned up to. Nobody rebuilt the figures; for a "no" of this kind that is enough.
- *Where next:* nothing until a part fairly earns 8% or more on its stake (`crypto-r06` may bring one).
- *Where not:* other weights, other cores.
- The records of `coin_neutral` and `coin_premia` seem to be dated one day late. It moves no verdict; it goes to the open points of the work plan, because the records of running books are not changed in passing.
- *Added the same evening:* a second person checked the dates. True for America, only half true for the trend; a plain shift would make that record worse ([note](../../../../notes/coin_record_dates.md)).
