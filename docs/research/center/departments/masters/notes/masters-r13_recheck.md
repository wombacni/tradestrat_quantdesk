# masters-r13: recount

## Blind figures

Written 2027-01-02 03:40 CET, before any of the round's figures or other programs were opened. Program: `scripts/research/center/masters/recheck_r13.py`. Points a year before cost, error in brackets, 77 learning months.

| Single sign (in the sign's direction) | points a year (error) | company-months above the line 2009-2021 |
|---|---|---|
| silent | 0.42 (0.81) | 27442 |
| control (direction of silent) | 0.02 (1.21) | 20089 |
| buy | 0.98 (0.96) | 23316 |
| kept | 1.07 (2.04) | 6390 |
| free_sale | 2.61 (0.90) | 16515 |
| sold_early | -0.49 (2.01) | 10121 |
| gift | 0.64 (1.10) | 5959 |
| silent_buyer | 0.92 (2.06) | 3377 |
| short_plan | 3.18 (1.70) | 7613 |
| quiet | 2.41 (1.02) | 57546 |

| Book | bought | sold behind | both | freed of the two moves | shares (market, wild less calm) |
|---|---|---|---|---|---|
| joint | 1.74 (0.74) | 1.98 (0.81) | 3.72 (0.83) | 4.47 (0.82) | -0.033, +0.009 |
| price book (looser like shares) | 1.82 (1.66) | 3.43 (1.41) | 5.25 (2.30) | 1.37 (2.27) | +0.202, -0.181 |
| joint, looser like shares | 1.37 (0.77) | 1.94 (0.78) | 3.31 (0.98) | 3.75 (0.98) | -0.021, +0.014 |
| price book, full like shares (not asked for) | 1.74 (1.66) | 2.65 (1.61) | 4.39 (2.24) | 0.42 (2.26) | +0.199, -0.153 |

Joint book, companies bought and sold: 615 and 811 in June 2015 (middle of 2009-2021); 560 and 846 in the middle learning month; median month 2009-2021 518 and 821. Above the line: median 2479 companies.

Choices where the words were open:
1. Business days = weekdays, trade day to filing day; the 0-10 window is applied to every P, S, M, X line that makes a sign or a habit (gifts 3-60); holdings, "some form", quiet and the veto on disposals take every line.
2. "No plan" = footnote without 10b5 (or 10b-5). Tax words: `\btax`, `withh`. Habit = purchase or sale (P or S) for buy and free_sale.
3. Pot = security title, direct or indirect, nature of indirect ownership; last count of each by trade day, then acceptance; never expires.
4. `sold_early` as `kept`: known on the later of day 14 and the filing of the exercise; only sales on file by then count; only sales without plan count toward the 90%.
5. `silent`: "some form of his accepted after the 10th" means any line of that person at that company; the control needs only the two years and a sale this month on file by t.
6. `short_plan`: a full date within 80 characters after adopt/enter/establish/dated (or 60 before adopted/entered into).
7. A holding month belongs to the half year of its month, although it ends with the fourth session of the next.
8. Score of the joint book takes a sign of m, m-1, m-2 whether or not the company was above the line then.

## Step 2: comparison (2027-01-02 04:20 CET)

The blind figures above stand unchanged. Points a year (error). "Aligned" = my program with the round's readings switched on one by one.

| Figure | mine, blind | round | mine aligned | note |
|---|---|---|---|---|
| silent | 0.42 (0.81) | 0.4 (0.8) | 0.40 | |
| control | 0.02 (1.21) | 0.0 (1.2) | 0.03 | |
| buy | 0.98 (0.96) | 1.2 (1.0) | 1.00 | the round's fault, below; settled 1.0 |
| kept | 1.07 (2.04) | 0.8 (2.0) | 0.82 | reading |
| free_sale | 2.61 (0.90) | 2.3 (0.9) | 2.41 | reading |
| sold_early | -0.49 (2.01) | -1.0 (2.1) | -1.07 | reading |
| gift | 0.64 (1.10) | 0.7 (1.1) | 0.64 | |
| silent_buyer | 0.92 (2.06) | 1.3 (1.9) | 1.19 | reading |
| short_plan | 3.18 (1.70) | 3.0 (1.6) | 2.92 | reading |
| quiet | 2.41 (1.02) | 2.4 (1.0) | 2.41 | |
| joint bought | 1.74 (0.74) | 1.4 (0.8) | 1.39 | |
| joint sold | 1.98 (0.81) | 2.3 (0.9) | 2.21 | |
| joint both | 3.72 (0.83) | 3.6 (0.9) | 3.60 | |
| joint both, freed | 4.47 (0.82) | 4.4 (1.1) | 4.23 | error: see below |
| price book, loose | 5.25 (2.30) | 5.6 (2.3) | not run | |
| joint, loose | 3.31 (0.98) | 3.2 (1.0) | not run | |
| joint less price | -1.9 (2.6) | -2.4 (2.6) | | |

No point figure differs by more than half its error. The case lists and monthly series did, so the causes were traced all the same.

Monthly series of the joint book (bought, sold, both), correlation with the round's: blind 0.969, 0.962, 0.963 (Sharpe of bought 0.85 against 0.66); the round's case lists in my matching 0.9994, 0.998, 0.995 (matching and returns agree; single signs 0.9998 to 1.0000); my lists aligned 0.991, 0.9945, 0.991, Sharpe within 0.03. Both sides, blind against round: Sharpe 1.67 against 1.58, worst fall -2.3 against -2.7 points. Companies bought and sold, middle month 2009-2021: 518 and 821; round about 509 and 803.

Company-months above the line, 2009-2021 (blind / round / aligned): silent 27442 / 27682 / 27649; buy 23316 / 22962 / 23288 (round with price series mended 23208); kept 6390 / 5838 / 5835; free_sale 16515 / 18175 / 18122; sold_early 10121 / 7186 / 7144; silent_buyer 3377 / 3683 / 3683; gift 5959 / 5925 / 5959 (before lateness was counted to acceptance); short_plan 7613 / 7650 / 7650; quiet 57546 / 57538 / 57543.

Faults of the round's programs:
1. `r13_signs.prices`: `stack()` keeps the empty prices (pandas 3), then `drop_duplicates(["cik","when"])` takes whichever symbol comes first. At companies with several symbols the price on the trade day is then missing and the purchase is dropped: 48% of that series is empty, 426 of my 451 "price missing" purchases are at such companies. With `dropna` first, `buy` has 246 more company-months and leads by 1.0 (0.97), not 1.2; it still passes its line (0.83 and one error), barely. Joint book with this mended: both about -0.08, freed about -0.11.
2. `free_sale`: the veto "within ten days after an exercise" uses exercise forms accepted after t. A look ahead, about 30 company-months, no weight.

Faults of mine: the ending rule did not count takeover payments as a reason on file (mended, no figure moves at two decimals). In the blind run I also printed figures nobody asked for: the price book over the full like shares, 4.39 (2.24), and "freed" for the two loose-yardstick books (1.37 and 3.75). They are looks; taken out of the program.

Readings the words leave open (each switched on in turn; neither side wrong unless said):
- Habit: the round counts trades filed late too; the words say a line counts only within ten business days. (silent, silent_buyer, about 300 each.) The words should say so.
- Exercises: the round lets the shortest option of the day decide the time to run, and asks no 10,000 dollars for `sold_early`. (kept 5838 against 6390; sold_early 7186 against 10121.) Both missing from the words.
- `free_sale`: holdings ("pots"). I split by security title, the round does not, and it adds in order of filing, as of the last sale. This is nearly the whole gap of 1800 company-months; what is left (189 and 136) is other holdings totals. The round's way is the more likely one: titles change their spelling and leave dead pots behind.
- `short_plan`: which words introduce the day of adoption. With the round's pattern the lists are identical.
- Lateness counted from the filing date (mine) or the acceptance (round); tax words (46 cases).
- Freed error: the round widens it for the fitted shares (4.4, error 1.1). The words do not say. The same widening on my series gives 1.03 against 0.82. The round's is the more careful.
- Small remainders not traced: silent 33 and 66, buy 88 and 8, sold_early 42, quiet 5, free_sale as above.

Checked by hand from the raw lines (no loader of either program): cases of `free_sale` and `sold_early`, shared and one-sided. They agree with the rules as each program reads them; the one-sided `sold_early` cases are days with options of different length.

Conclusions:
1. Both sides more than three errors above zero: yes (blind 4.5; round 4.0 to 4.1; freed 4.0 with the widened error; loose yardstick 3.4 mine, 3.2 round).
2. The price book leads the joint book on the looser yardstick: yes as a point figure (1.9 mine, 2.4 round), no as a difference that is established (error 2.6).
3. `free_sale` and `quiet` reach 2 points and two errors: yes, both ways of reading (free_sale 2.3 to 2.6, quiet 2.4; ratios 2.4 to 2.9). `short_plan` misses on the error (1.9).

Not checked: the lot and seed, look 29 (scores dealt by lot), looks 11 to 18, freed by side, half-year splits, own and like returns, turnover and cost, the price book month by month, the company link and the prices against their sources.
