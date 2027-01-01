# models-r12: the checker's own recount

Own program `scripts/research/center/models/check/r12_recount.py`, from `models-r12_recount_plan.md`, `r12_classes.py` and the two data sheets. Funding and prices of the eight learning quarters only. Tezos rates: TzKT (tzkt.io), "Powered by TzKT API".

## 1. My figures, saved before any figure of the round was opened

Saved 1 January 2027, 23:18. Figures file: scratch `figures_primary.json`.

**Readings chosen where the plan is silent:** list = middle over the days with trade among the last 30 calendar days (at least 20); usual trade = middle of the list's own 30-day figure over the quarter before plus 31 days; 95% of payments = sum of the intervals of the payments found over the hours of the span; payments a year from the same; a gap row needs its own 90% and a funding file, not the 95%; error clustered by asset (CR1); dealt range = slope plus the middle 95% of the dealt slopes, the wider of the two taken; a hole in a dealt reward path filled from that coin's nearest quarter; B(a) takes the rows of the quarter (45 days listed, funding complete) and averages all hours of the quarter.

**A. Points lost per point of reward (minus the slope)**

| measure | lost | error | range that counts | two errors | dealt | word | coins (payers + chain) | rows |
|---|---|---|---|---|---|---|---|---|
| funding | 0.478 | 0.163 | 0.152 to 0.803 | 0.152 to 0.803 | 0.207 to 0.782 | a part | 34 (16 + 18) | 178 (79 payer) |
| gap | 1.041 | 0.265 | 0.454 to 1.653 | 0.511 to 1.571 | 0.454 to 1.653 | cannot be told | 31 (16 + 15) | 170 (79 payer) |

**Placebo: points of funding a year by which the group lies lower than chain coins**

| group | lower by | error | range | coins | rows |
|---|---|---|---|---|---|
| app | 1.38 | 1.94 | -2.95 to 5.45 | 45 (27 app) | 226 |
| joke | -6.41 | 2.69 | -11.78 to -1.04 | 35 (17 joke) | 129 |

**B. Reward after the tenth plus funding, % a year**

| quarter | coins | reward | funding | sum | bill | (a) cleared | (b) coins | (b) sum | (b) bill | (b) cleared |
|---|---|---|---|---|---|---|---|---|---|---|
| 2021Q1 | 6 | 8.87 | 73.71 | 82.58 | 8.5 | yes | KSM, DOT | 119.53 | 9.64 | yes |
| 2021Q3 | 6 | 8.86 | 17.67 | 26.53 | 8.5 | yes | KSM, AVAX | 32.21 | 9.64 | yes |
| 2022Q1 | 8 | 9.77 | 0.55 | 10.32 | 12.4 | no | ALGO, KSM | 12.65 | 13.54 | no |
| 2022Q3 | 10 | 11.17 | -4.34 | 6.82 | 12.4 | no | KAVA, ALGO, SOL | 12.95 | 13.54 | no |
| 2023Q2 | 13 | 10.10 | -1.76 | 8.33 | 18.5 | no | ATOM, KSM, KAVA, DOT | 4.62 | 19.64 | no |
| 2023Q3 | 13 | 9.83 | -1.74 | 8.09 | 18.5 | no | KSM, ATOM, DOT, KAVA | 12.09 | 19.64 | no |
| 2024Q2 | 13 | 8.33 | 8.43 | 16.76 | 18.3 | no | KSM, ATOM, DOT, NEAR | 20.21 | 19.44 | yes |
| 2024Q4 | 11 | 8.42 | 8.10 | 16.51 | 18.3 | no | DOT, ATOM, KAVA | 23.53 | 19.44 | yes |

(a) cleared in 2 of 8, worst 2022Q3 6.82. (b) cleared in 4 of 8, worst 2023Q2 4.62.

Coins held in (a):

- 2021Q1: ADA, AVAX, DOT, KSM, SOL, XTZ
- 2021Q3: ADA, AVAX, DOT, KSM, SOL, XTZ
- 2022Q1: ADA, ALGO, ATOM, AVAX, DOT, KSM, SOL, XTZ
- 2022Q3: ADA, ALGO, ATOM, AVAX, DOT, KAVA, KSM, POL, SOL, XTZ
- 2023Q2: ADA, ALGO, APT, ATOM, AVAX, DOT, ETH, INJ, KAVA, KSM, POL, SOL, XTZ
- 2023Q3: ADA, APT, ATOM, AVAX, DOT, ETH, INJ, KAVA, KSM, POL, SOL, SUI, XTZ
- 2024Q2: ADA, APT, ATOM, AVAX, DOT, ETH, KAVA, KSM, NEAR, POL, SOL, TIA, XTZ
- 2024Q4: ADA, APT, ATOM, AVAX, DOT, ETH, KAVA, KSM, SOL, TIA, XTZ

**The bill recounted** (2 x (T-bill + 4) + 0.38): 2021 T-bill 0.05, bill 8.47; 2022 T-bill 2.02, bill 12.43; 2023 T-bill 5.07, bill 18.52; 2024 T-bill 4.97, bill 18.32. The plan's 8.5 / 12.4 / 18.5 / 18.3 hold.

**Raw values checked against the source:** funding of every row, table against the raw monthly files (largest difference of a sum 2e-9); close and dollar volume of four perpetuals and four spot pairs for a month each (relative difference 6e-8, float32); five Tezos rates rebuilt from TzKT's daily file (within 0.25 points).

## 2. Compared with the round's figures (opened after section 1 was saved)

| figure | quant | checker | same? |
|---|---|---|---|
| funding lost (error; range; word) | 0.48 (0.16; 0.16 to 0.80; a part) | 0.48 (0.16; 0.15 to 0.80; a part) | yes |
| gap lost | 1.04 (0.26; 0.44 to 1.64; cannot be told) | 1.04 (0.26; 0.45 to 1.65; cannot be told) | yes |
| coins, rows (funding; gap) | 34, 178; 31, 170 | 34, 178; 31, 170 | yes |
| app lower than chain | 1.37 (1.90; -2.8 to 5.6) | 1.38 (1.94; -3.0 to 5.4) | yes |
| joke lower than chain | -6.41 (2.59; -11.6 to -1.2) | -6.41 (2.69; -11.8 to -1.0) | yes |
| B(a), eight quarters, cleared | 82.6, 26.5, 10.3, 6.8, 8.3, 8.1, 16.8, 16.5; 2 of 8 | the same; 2 of 8 | yes |
| B(b), eight quarters, cleared | 119.5, 32.2, 12.6, 12.9, 4.6, 12.1, 20.2, 23.5; 4 of 8 | the same; 4 of 8 | yes |
| coins held, (a) and (b) | as listed | the same names every quarter | yes |
| worst quarter, over the bill, (a); (b) | -10.4; -15.0 | -10.4; -15.0 | yes |

**Row by row** (their table built with `r12_reward.table`, learning quarters only): 575 rows on both sides, none on one
side alone. Correlation of funding 1.0000, gap 0.9998, trade 1.0000, reward 1.0000. A monthly series, Sharpe ratio and
number of trades do not exist here: both results are cross-sections.

**Differences and their causes** (none moves a word):

| difference | cause | who is right |
|---|---|---|
| placebo errors 2 to 4% smaller in the quant's | `r12_reward.fit` clusters with n/(n-1) only, without (N-1)/(N-k) | either; the plan names no correction |
| ends of dealt ranges by about 0.01 (gap), 0.15 (app) | random dealing; mine taken as it falls, theirs made even on both sides | either |
| funding of single rows (mean 0.006 points, up to 1.1) | their span starts one hour early: it takes the bar that ends at 00:00 of the first listed day, which belongs to the day before | checker |
| trade control (mean 0.005 in the log) | their window is 32 days of the quarter, not 31 | checker |
| ICP gap 2021Q3 and 2022Q1: theirs +341 and -332% a year, mine none | **fault in `r12_reward.payments`:** an empty hour (no file) is "not 0", so it counts as a payment every hour, the step becomes 1 hour and the gap is multiplied by 8 times too much. The funding is rightly empty. No effect: ICP has no reward rate and falls out. It would bite at any rated coin with a missing file | checker |
| LPT 2023Q3 gap (-483 against -524), LUNA2 gap only in mine | payments a year from the middle step or time-weighted; their pair wants the same ticker (LUNA2USDT against spot LUNAUSDT) | either; both coins have no rate |

The bill recounted agrees (8.47, 12.43, 18.52, 18.32).

## 3. What would change a word: three cuts (`r12_recount.py --cuts`), and one side check

1. **One coin left out at a time** (34 runs for funding, 31 for the gap). Funding: 0.38 (without INJ) to 0.56 (without
   KSM), "a part" in all 34. Gap: 0.95 to 1.20; "cannot be told" in 28, "all" in 3 (without ALGO, BCH or XMR).
2. **180 days with trade** in place of 30. Funding 0.50 (0.19 to 0.80), a part. Gap 1.08 (0.41 to 1.74), cannot be told.
3. **A level for each coin** beside the level for each quarter (only changes inside a coin count; two errors, no
   dealing). Funding 0.72 (0.46 to 0.99), a part. Gap 2.24 (0.77 to 3.70), "all" by the rule, and far above 1 in the
   middle figure.

Side check (a fourth run, said as such): B(b) choosing only among coins on the list on day 30 gives the same values and
4 of 8, so the look-ahead in the rows does not matter here.

The gap's word hangs on a hair: two errors alone give 0.51 to 1.57, which reads "all"; the dealt range begins at 0.45.
The plan takes the wider, so "cannot be told" is right.

## 4. Faults, by weight

1. **The gap's figure of the look inside coins is not on the round page.** Section 10 gives "-1.9 with an error of 1.2"
   for funding only. The same look gave **-11.2 with an error of 1.75 for the gap** (`models-r12_look1.txt`): far from
   1, with the opposite sign. It rests mostly on SOL's start in the heat of February 2021, but it belongs beside
   "the market seems to price the whole reward into the gap".
2. **That sentence is not carried.** The gap's range (0.44 to 1.64) holds the funding figure 0.48 as well as 1, so the
   data do not tell "whole into the gap" from "half into the gap". No placebo was fixed or run for the gap. The story
   of the exchange's rule is possible, not shown.
3. **"About half of the reward is taken out of funding"**: the number is reproduced and "a part" is firm (all cuts).
   "About half" is only the middle figure: the range runs from a sixth to four fifths, and other cuts give 0.36 to
   0.72. The size of the effect (0.48 x 9.5 points of reward = about 4.5 points of funding) is no larger than what the
   placebo leaves open between groups with no reward at all (apps -3 to +5; jokes 6.4 points apart from own-chain
   coins). The cut with a level for each coin supports the direction without that weakness; the three dated events do
   not (cannot be told). Say: "a part is taken out, middle figure about half, between coins; not settled by a dated
   change of reward".
4. **Section 11, "the best fourth ... was no better off"** is wrong for the rate it held: (b) lies above (a) in 7 of 8
   quarters (all but 2023Q2), and above its higher bill by more in 7 of 8. It holds only for the account over the whole
   quarter, where (b) is better in 3 of 8. Its reward is 2.6 to 7.8 points higher, not "4 to 7".
5. **Code:** the ICP fault above; the early hour; the 32nd day. No figure of the answer moves.
6. **Small:** `models-r12_look1.txt` prints the placebo as "points for each point" and puts the words of the
   pass-through on it; they are points of funding a year, and the plan gives them no word. Section 10 still says the
hedge passed "by a hair in early 2022" (middle figures); by the means of section 11 it missed that quarter.

**Unclear in the plan:** which 30 days the list takes the middle over; what the "usual trade" is; how 95% is counted
when the interval changes inside a quarter, and "payments a year" with it; how the dealt range is centred and what a
coin without a rate in a quarter is dealt; the clustering correction; whether B takes the rows of A (listed 45 days,
known only at the quarter's end); whether "worst quarter" is the lowest sum (2022Q3, 6.8) or the lowest against the
bill (2023Q3, -10.4; (b) 2023Q2); the placebo's rule (apps 5 points or more apart spoils the answer) stands in the
round page, not in the recount plan. In 2021Q1 the reward is the mean of the running quarter, not known beforehand.
