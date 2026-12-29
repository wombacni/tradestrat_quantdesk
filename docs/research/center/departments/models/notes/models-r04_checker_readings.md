# models-r04, checker: readings of `ml_coin_week_rank_unranked` before the freeze, and a recount of its list

29 December 2026. Read: the draft plan and its settings, both parent plans, `crypto_base.yaml`, `neutral.yaml`, the parents' frozen code and the sister's code. **Not opened:** `r04_unranked*.py`, `week_rank_unranked/`, `models-r04_counts.md`. **No return computed.** Closes of the development tables (to 2024) were read for the flag against made volume only; no open, high, low or close of 2025 or 2026. Code: `scripts/research/center/models/check/r04_list_recount.py`.

"Cells" = coin-days on the list at 00:00, 2022 to 30 November 2026 (about 173,000 in all).

## 1. Sentences with two readings

| # | Sentence | Readings | I take | Effect |
|---|---|---|---|---|
| 1 | "not in the parent's step 1 at h nor at any decision of the seven days before h" | (a) every decision in [h-7d, h]: at 00:00 that is **eight** daily eligibility rows; (b) seven daily rows (today and six before). **The table of section 2 is (b), see below** | (a): under (b) the parent still holds parts bought on day D-7 from 04:00 on, against "the parent holds no part of it" | **large** (as a defect: text and count disagree). 1,116 cells, 675 days; (-7d, h] and [-7d, h] are the same at 00:00 |
| 2 | "holes filled ... as there", and size "asked of the perpetual's bars" | list conditions on (a) the filled tables, (b) the unfilled ones, as the parent's eligibility and forecasts were. 48 and 49 contracts lack 72 and 48 hours in 2022, and "silent at most 2% of 720 hours" is 14 hours | (b) for the list, filled for the book and signals, as the parent did. Say it | **large for step 1:** 2022 Q1 29 against 26 a day; days under 20 coins 13 against 34. None from 2023 on (the read has no holes) |
| 3 | "one of the parent's six quality counts, now for the listed perpetuals" | hours of every contract ever listed in the half-year, or listed coin-days only; "perpetual and spot part" has no meaning for the 23 to 28% without spot (leave them out of it, or count the parent's spot coins); "opens far" and "bars hold" took spot and perpetual. The parent's function asks for spot names | listed coin-days; perpetual bars only; the spot count over pairs that exist | **large:** a STOP means no figure, and the reader may not decide this |
| 4 | "it must give the parent's published known part of 2022 to 2024 (30.6258%, the first version's engine)" | the program must run two engines: the first version's (twice the money) for this proof, the stakes engine for the test | as written. But then the stakes engine is not proved on 2022 to 2024, and neither is any new path (volatility and beta from the perpetual, the new list). Equal scores need the parent's table layout to reach 0.0001 | small for the figure; the proof proves less than it sounds |
| 5 | (not said) where step 1 of the parent comes from | at the start of 2025 the read's forecast file has no earlier days: the old file must supply the last week of 2024. A program that reads one file lets the parent's coins in: **97 coins against 73 on 1 January 2025**, 96 against 92 on the 7th. 2022: the parent's loader starts at 1 January 2022; 17 cells differ, all on days under 20 coins | both files; say it, and list the old file under the hashes | **large** for the first week of the read if forgotten, none in 2022 |
| 6 | "Size ... at the last midnight: a bar on each of 30 days, median ..." | the parent's function also asks for a trade in the last hour, a half-spread at midnight and (in step 1) a volatility; the list of the sentence leaves these out | the function as it is | small (26 cells) |
| 7 | "by its own function, asked of the perpetual's bars instead of the spot bars" | its flag needs size classes, which the parent ranks on spot plus perpetual among coins above the floor on either market; "instead of spot" can mean perpetual alone | the function's own `universe(w)["um"]` (spot plus perpetual) | small (7 cells) |
| 8 | "Age: trades on at least 60 days up to h" | calendar days with a trade, spans of 24 hours back from h, or the sister's 60 daily closes (carried 24 hours) | calendar days | small (0 cells at 00:00) |
| 9 | "Age", "a bar on each of 30 days", for ended, relisted and jumped contracts | counted per unit (a new column after a hole of 5 days or a jump) or per symbol | per unit, as the tables are | small |
| 10 | "its coin was not in the parent's step 1" | coin = asset (both markets' code, so 1000X = X, all units of a ticker) or the one contract the parent would have picked | asset | none seen: never two listed contracts of one asset on one day |
| 11 | "the 60 that coin_neutral's own filter gives at h" (at 04, 08, 16, 20 she never decided; at 00 alone in her screen, 00, 06, 12, 18 in her final) | her filter on days that end at h; or as of the last midnight; or her last own hour | days ending at h, as the parent did for her signals | small: moving her clock changes 0.6 to 0.8% of the cells |
| 12 | "her filter ... (30-day median at least 10 million dollars, 60 days, half-spread)" | rank of 60 among all perpetuals that pass her three, not among those that pass the size condition | all perpetuals | small as long as said (the other reading: 2022 Q1 22 instead of 26) |
| 13 | "beta by the same formulas, from the perpetual's hourly returns" | the parent's beta is made of **4-hour** returns over 60 days, taken at the last midnight: build those from the hourly closes, or regress hourly returns | 4-hour returns, as the formula is | small to medium (a regressor alone); write "from the perpetual's prices" |
| 14 | "beta against the mean of all perpetuals that meet the condition of size" | (a) the parent's own market series: eligible perpetuals of the day before, flags and half-spread included, parent's and sister's coins too; (b) the list; (c) the four size numbers alone | (a) | small |
| 15 | "Volatility" | hourly, 30 days, at h (not at midnight), as the parent's | as that | small |
| 16 | "a missing one counts as the middle; the score is the mean of the eight ranks" | ranks among those with a value, gap = 0, always divided by 8; or mean of the ones present | divided by 8 | small; 2022 a seven-signal book diluted by a zero, ranking unchanged by that |
| 17 | (not said) ties | "as the parent's step 3": seeded random order "called once on one table"; which rows and columns for the new list is not said, and means of eight ranks over few coins tie | all decisions of the span, all perpetual columns of the tables | small, but a second program cannot reach a correlation of 1 without it |
| 18 | "makes more than zero", "more than zero in 2023 and 2024 taken together" | mean daily net return times 365 (parent's "return") or compounded; the two years cut out of the one run from 2022, or a new run from 2023 | mean daily times 365, one run, days 1 January 2023 to 31 December 2024 | small, but decides STOP or GO near zero; write it |
| 19 | "how many coin-days and how much of the gain lie in such overlaps" | coin-days with a position of this book in a coin of the parent's step 1 that day; or one the parent really holds (fifths); gain before or after costs | step 1 that day, net | none on a verdict |
| 20 | "contracts first traded within the span", "without the three best coins", "with and without a spot pair" | contract or asset; spot series ever or live at h | asset for the three coins (parent); contract and "ever" for the others | descriptive |

## 2. Recount

**The plan's table is reproduced with unfilled tables and a window of seven daily rows:** all 20 quarters within 0.5 of the plan's (rounding), 33 days of 2022 under 20 coins, none later. By the text (window [h-7d, h]) the figures are slightly lower. Own reading (filled, window of the text) in the last column.

| Quarter | Plan | Seven rows, unfilled | Text, unfilled | Text, filled: middle / lowest |
|---|---|---|---|---|
| 2022 Q1-Q4 | 26, 33, 57, 70 | 26, 33, 57, 70 | 26, 33, 56, 70 | 29/11, 33/18, 56/45, 70/61 |
| 2023 Q1-Q4 | 61, 80, 103, 92 | 61, 80, 103, 92.5 | 60, 79, 103, 92.5 | 60/47, 79/62, 103/96, 92.5/78 |
| 2024 Q1-Q4 | 82, 109, 108, 109 | 82, 109, 108, 109 | 81, 109, 107, 109 | 81/28, 109/26, 107/90, 109/59 |
| 2025 Q1-Q4 | 135, 146, 182, 170 | 135, 146, 181.5, 169.5 | 135, 146, 181, 168 | 135/73, 146/133, 181/145, 168/133 |
| 2026 Q1-Q4 | 133, 115, 83, 99 | 132.5, 115, 83, 99 | 132, 115, 82.5, 98 | 132/100, 115/95, 82.5/58, 98/84 |
| days under 20 | 33 | 33 | 34 | 13 |

That the plan counted this way is my inference from the match; I did not open the code. **If the program being written has the same window, it departs from the text.**

**Inputs, share of coin-days (by quarter):** funding 99.3 to 100%; open interest now 98.5 to 100%; **open interest now and 7 days before 97.1% in 2024 Q1** (else 99.8 or more; the plan says 98 or more for "open interest"); account ratio 98.5 to 100%; top traders' ratio 0.7 to 38% in 2022 (plan: 1 to 36), 98.5 to 100% from 2023. "Exists" = a finite value above zero at h; for funding a stamp in the 7 days.

**No spot series at all:** 0% (2022), 0.8%, 8%, 22.8% (2025), 27.9% (2026). No spot trade in the 30 days to h: 0.3, 1.5, 11.7, 25.9, 28.8%. "About a quarter" holds.

**In the parent's step 1 within the following 7 days:** 3.1, 3.7, 6.6, 2.2, 1.5% of coin-days by year; a day's middle 1 to 3 coins by year, 0 to 4.5 by quarter, a tenth to nine tenths of the days 0 to 7, **most 44**. "1 to 5" is the usual day, not the bound. This counts membership of step 1, not what the parent buys.

**Two contracts of one asset on one day:** none.

**Coins:** 615 contracts, 606 assets ever listed. No share, metal, fund, fiat or index found among the names (from memory; `SPX` is the meme coin SPX6900, not the index; `PUMPBTC` is a protocol's own token as far as I know, not wrapped Bitcoin; recent Chinese-named and 2026 listings I cannot judge). 

**The flag against made volume (2022 to 2024, to 31 December 2024):** takes 56 of 82,147 coin-days (0.07%), all by the correlation rule, none by the trade-size rule. By year 0.01, 0.12, 0.04%. It hardly matters. For 2025 and 2026 my counts apply the trade-size rule alone (it needs no price), so they may be a little high.

## 3. To settle before the freeze

1. Row 1: state the window as decisions from h-7d to h, both ends, and count section 2 again; check the program against it.
2. Row 2: say on which tables the list is made.
3. Row 3: write the six counts out for a list without spot.
4. Row 5: name the old forecast file as the source of late 2024 and put it under the hashes.
5. Rows 13, 17, 18: one sentence each.
