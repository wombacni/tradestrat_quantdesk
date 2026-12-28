# models-r02, the quant: code of `ml_coin_week_rank`, proved on made-up markets

28 December 2026. Nothing frozen, nothing committed. No return, spread, rank correlation with later returns, volatility or hurdle of the real ranking was computed. The engine never ran on a real price.
On real tables ran only: steps 0 to 5 (counts), and the leak test (forecasts against forecasts).

## What stands

`scripts/research/center/models/week_rank/`

| File | Content |
|---|---|
| `wr_settings.py` | settings, the freeze gate, the refusal of any row after 31 December 2024 |
| `wr_inputs.py` | steps 0 to 5; tables opened as maps of the file |
| `wr_engine.py` | the book hour by hour, steps 6 to 13, and the safe form |
| `wr_sister.py` | panel, eight signals, trees, construction and two books of `coin_neutral` |
| `wr_figures.py` | figures of section 6, checks of hurdle 9, nine hurdles, verdict |
| `wr_run.py` | the 28 forms, files, register, `trials.csv` |
| `wr_madeup.py` | a made-up store in the real form, so that a trial run walks the real path |
| `leak.py` | the leak test of section 3 |
| `steps_only.py` | steps 0 to 5 on real tables, counts only |
| `test_week_rank.py`, `test_week_rank_leak.py` | 39 tests, about two minutes |

    P=<python>; R="$P scripts/research_center.py run -- $P scripts/research/center/models/week_rank"
    $R/wr_run.py --made-up <new folder>       # one minute, the same path on a made-up store
    $R/wr_run.py --real                       # refuses until the plan is frozen and the code committed

The gate sits in `wr_run.measure`, not only in the command line: on a store without the mark of a made-up one it asks `prereg.require_frozen` and compares settings, own code and all imported code with the frozen commit. A second run needs `--again "<fault>"`; both sets of rows stay.

## Counts on real tables (no return)

- Step 0: **48 contracts for 72 hours, 49 for 48 hours**, as the plan says; every one traded in the hour before, and its coin on spot in every hour.
- 6,575 decisions (24 March 2023, 12:00 is missing). The coins with a forecast are exactly those `make_grid` calls eligible: 720,184 coin-decisions; 644,939 after step 4.

| | Coins of step 1, mean (least) | Step 4 | A side | Empty parts | One perpetual under two coins |
|---|---|---|---|---|---|
| 2022 | 105 (42) | 84 (38) | 16 (7) | 0 | 0 |
| 2023 | 78 (39) | 74 (34) | 15 (6) | 0 | 0 |
| 2024 | 145 (91) | 136 (88) | 27 (17) | 0 | 0 |

- 32 seconds, 2.0 GB at most, including a regression as wide as that of the rest book (random numbers in place of the signals).

## What the tests show

**By hand, two or three coins, every figure worked out in the test:** gain, turnover and cost of one part; half-spread of the row before the fill, 20 bp where none is known; netting (only the change is traded; the same coins again cost nothing); funding sign, first and last stamp; a coin that dies (last close, three times the cost); a pause (marked at the last price, sold at the next trade); no trade at the fill; a missing and an empty decision; the cap, with longs taken off and with the part that is due; a short that triples (8% of equity at a cap of 4%, 1.6% with forced closing); forced closing at 13.60 and not at 13.59 for an entry at 10; mean entry price in six cases; free cash; the filled hole.
**Identities** on random markets with jumps, deaths and pauses, in five forms: equity change = gains + funding - costs, each day, to 1e-9; every piece of every part reckoned a second time from its own prices and stamps adds up to the net book, coin by coin and side by side, to 1e-9.
**Look-ahead:** prices, spreads, volume and funding after a moment replaced by noise: steps 1 to 5 and the equity before it do not move, to the last bit. One thing in the plan looks ahead by design: step 12 closes a coin after its last trade "within these tables". It moves only the day of a cost.
**The sister:** her signals belong to the hour of the decision; her two books marked hourly give her own daily tables.

| Made-up markets, 46 coins, 2022 to 2024 | Planted, a year | Found before costs | Costs | Net | Net Sharpe ratio |
|---|---|---|---|---|---|
| No effect, 10 markets, mean | 0 | -2.2% (error 5.6) | -7.4% | -9.6% | -0.35 |
| Planted ranking (0.06% a day for a score of 1), 6 markets | +45.6% | +48.2% (error 8.5) | -7.4% | +40.8% | 1.49 |
| The same, 150 coins, whole run | | +42.3%; published way of counting +42.8% | -7.1% | +35.1% | 2.34 |

**Whole path:** SUSPECT (the published figures are not those of a made-up market), GO (with settings that fit), STOP for each of the hurdles 1 to 8 missed alone, a missing figure counts as a miss, the branch of `--real` with register and files in a folder of its own.

## Sentences of the plan that can be read in two ways, and what is built

| Plan | Readings | Built |
|---|---|---|
| Sections 3 and 8: SUSPECT "if the main form reaches 1.6 and hurdle 9 fails", or "hurdle 9 missed, whatever the others say" | two rules | section 8: always SUSPECT |
| "At least half of the main form's return" when that return is zero or below | met by a loss, or missed | missed |
| Hurdle 9.2 "on average within 0.5 bp a day" | mean of the signed gaps, or of their sizes | signed mean decides; size and largest are printed. For each dollar the part was meant to buy, not for each dollar filled |
| Cap: "if the new part would bring the net short above 4%" | with or without the part that leaves at the same fill | without it: the position after the fill |
| Free cash: which equity, which forms | equity at h or at the fill; also in form 8 | equity at h; only in the safe form (6), not in "forced closing alone" (8) |
| Free cash: even without the new part the margins pass 90% | | the part stays empty |
| Forced closing between decision and fill of a part | the part may take the coin or not | not: it was decided before the closing |
| Forced closing in an hour with a funding stamp | paid or not | not paid: the position is gone |
| Step 12: a coin silent at the end of the tables | dead or paused | dead if no later trade is in the tables |
| Step 3: "all decisions" of the random order | 6,576 clock hours or 6,575 existing decisions | the 6,575; touches equal scores only |
| 60 largest: median over 30 days of a young perpetual | days before its first trade missing or zero | zero |
| E, "our form" | with step 3 or without | with step 3, over the common coins (her trees know no others), as B has it |
| 9.3: rank correlation with "the next seven days" | return, or net of beta | as in section 6: less funding, less beta times the mean of the common coins; ours is the mix, as in C |
| Interval "blocks of four weeks" | fixed or random length | the bench's: random length, mean 28 days; for 9.3 whole weeks in fixed blocks of four |
| Trees of C and D | fitted on filled or unfilled tables | filled; D0 unfilled |
| Classes and "60 largest inside" | at the decision or by day | list of 00:00 of the day, last known for coins no longer in step 4 |
| "Published spread" (9.1) | which outcome, which coins | `describe.py`, column `spread_on_perpetuals`: neutral over all eligible spot coins, fifths among those with an outcome on a perpetual, 00:00, less funding and beta; its own random order of ties, as published |
| "Her trees" | trees alone, or half trees and half equal weights (`tree_book`) | alone: the register has 0.55 (daily) and 0.71 (half way) for them, 1.21 and 1.22 for the halves |
| "Filled 24 hours later" | exit later too, or not | later too: seven days are held |
| Leak test: noise "from 8 January, 00:00 on", forecasts "of 1 to 8 January" | the bar that ends at 00:00 is noise or not | not: bars that end after it. Compared are the decisions to 8 January, 00:00 (43) |
| Newey-West | with or without the small-sample factor | the bench's, with it |
| "The coin trend", SPY beside | which series, which days | the rebuilt `trend` book; SPY on its trading days, root of 252 |
| Sharpe ratio | above T-bills or not | of the positions: the plan pays nothing on idle money. The same number as "above T-bills" if the collateral earns them |

## Seen while building, for the head

- **Forced closing may cost more than the 10 points assumed in the table of chances.** The skeptic counted moves within seven days of a part's own fill. The plan closes at 36% from the *mean entry price of the net position*, and a position that is renewed for weeks keeps an old entry price ("a decrease leaves it"). On the made-up market of 150 coins: 138 closings in three years, 3.6 points a year.
- The margin is reckoned on entry prices; an open loss does not reduce free cash in the plan, on an exchange it does.
- D0 (0.55 and 0.71) and the published spreads can only be checked after the freeze. If one of them misses by plumbing, the verdict is SUSPECT; section 8 allows mending a fault and repeating.

## Leak test: run on real data, **passed** (forecasts against forecasts, no return)

`leak.py`, noise in all tables from 8 January 2024, 00:00, for two weeks; what lies later is not opened. That is as hard as noise: the stored forecasts had it.

| | Asked | Found |
|---|---|---|
| a | ridge and trees, choices and fits made again on 779,480 rows, give the 6,369 stored forecasts at all six hours exactly | largest difference **0**, same choices, same number of rows |
| b | five stored networks give theirs from noisy inputs, within 0.0001 | largest difference **0.00000009** |
| c | network seed 1 fitted again, noisy and clean, agree equally well with the stored | **0.8350 and 0.8350**: the two fits are the same |
| d | last outcome a January fit may see, hours before its first decision, reckoned a second time from the trades | **26** in 2022, 2023 and 2024, at each holding time; asked 24 |

- *0.835, not 1.* A network fit on the graphics chip repeats only up to rounding, and rounding carries far: the same fit from first weights moved by a ten millionth agrees by 0.69 with the unmoved one. Other seeds agree by 0.40 to 0.66 with seed 1. So 0.835 is no sign of a leak, but (c) is a weak test for a small one; (a) and (b) are the sharp ones. For step 2: a single network fit cannot be repeated exactly on another machine.
- *Memory.* The way of the earlier check needs about 7 GB (estimate). Three changes bring it to **3.9 GB** (a guard ends the program at 4.0): inputs year by year, the network's hourly bars in a file (0.5 GB, deleted), inner values of the network worked out twice. Each gives the same numbers to the last bit (tests). Nothing was lost by it. Seven minutes a build.
- The first tries stopped at the guard or for want of chip memory and gave no figure of (c); (a) and (b) came out the same each time.

## Expected for the real run

About **2 to 2.5 GB** (steps 0 to 5 and the widest regression measured: 2.0) and **6 to 8 minutes**: 2 minutes for a market of 150 coins, more for 395 perpetuals, twelve daily panels and the hash of the tables (32 GB read once). It writes under 0.3 GB of scratch into `nl_results/center/ml_coin_week_rank/work` and deletes it.
Left behind: `daily.parquet` (net, double cost, before costs, T-bill, exposure; main and safe form) and `all_forms.parquet` in the store; `result.json`, `forms.csv`, `hurdles.csv`, `months.csv` in the result folder.

## Size of step 2, on paper (nothing built, no file of 2025 or later opened; names and sizes from the archive's list)

| | |
|---|---|
| Raw files to read, 2025 and 2026 | 11.4 GB zipped, 0.46 million files: hourly bars 0.7, 5-minute bars 6.8 (spot for the first five minutes of each quarter and for half-spreads, perpetuals for half-spreads only), positioning 3.9 (349,000 small files) |
| Coins | about 530 on spot, 750 perpetuals |
| Written | **about 1.5 GB**: hourly tables 1.0 (17,350 hours), inputs of 2020 to 2026 0.5; plus a scratch file of 1.4 for the network's bars |
| Memory | **3 to 4 GB** if the inputs of the new decisions are built on tables from late 2023 on and the network is fitted in the thrifty way; the old way 9 to 10 |
| Time, tables | 30 to 60 minutes with two processes (**estimate, not measured**; the small files decide) |
| Time, fits | from `fits.csv` and the stored choices, scaled by rows: January 2025 (1.1 million rows) 14 minutes for the choice, 20 to 30 for five seeds; January 2026 (1.45 million) 18 and 27 to 40. Ridge and trees 2 minutes. **Together 1.5 hours, 2 with the thrifty way** |
| Can be reused | the development tables for all of 2020 to 2024 (inputs again in 2 minutes; the fit of January 2025 needs nothing else); `nl_results/coin_neutral/panel` (daily, to 2026) for the sister's two books and for her signals at 00:00 and 12:00, not at 04, 08, 16 and 20 |
| Must be written | a loader that may open 2025 and 2026 under an entered read (`tables.py` refuses), and a list of token swaps after 2024 |
| What the lean way loses | inputs scaled by the past year or summed from the first day differ in the last digits if the tables start later; the trees may then move a coin at a threshold. Nothing else |

## Not independent of the checker

After the code was finished I read `models-r02_checker_readings.md` in this folder. I changed no code for it and added six lines to the table of readings. The checker and I differ in three places: the part that leaves counts under the cap (he: yes), a part decided before a forced closing (he: it enters), the rank test of 9.3 (he: not net of beta). The head may settle them before the freeze; each is one line of code.
