**No error found.** The figures of step 1 are what the frozen plan says. As evidence for the rule they are weak: a rule without any effect passes this step in 35 of 100.

# Skeptic, crypto-r02: the result of step 1 of `cr_new_perp_short`

29 December 2026. **C** computed by me, **R** read, **S** suspected. Plan `2d8863fc`, commit `f7fe5370`; program and plan have the sums I confirmed before the freeze. `run.py step1` was not started, no variant of the rule was computed, no file dated 2025 or later was opened.
Programs in `scripts/research/center/crypto/skeptic/`: `r02_result_raw.py` (all cases again from the raw zips, no line of `newperp/` used), `r02_result_look.py`, `r02_result_odd.py`.

## A. Errors

**None. (C)** I computed all 282 cases again from the raw hourly, 5-minute, funding and book files, chose the ten anew from the daily files, and did the same for the 256 weeks four weeks later.

| | Program | Mine | Greatest difference in one case |
|---|---|---|---|
| Net a case (D1) | +1.374% | +1.358% | 4.7 points, BTCST alone; else under 0.01 |
| Lead over four weeks later (D2) | +1.31% | +1.306% | the same case is not in it |
| Price of the short; costs | -0.12%; -0.32% | the same | none; 0.003 points |
| Forced closings | 17 | the same 17 | |

BTCST is no fault. Its last trade is of 12 March 2021, 02:00. The plan sells the ten at that hour, I held them to the exit.

**The 17 forced closings are real prices. (C)** The level fits the funding paid until then in every case (RARE 1.760 after 15.2 points paid, LUNA 1.945 after 4.2 received).
- 15 have spot in the archive. In 13 spot reached the level as well, in the two others it came within 1% (CYBER 0.994, FRONT 0.991). MOCA and MORPHO have no spot, but 1,206 and 29 closes at or above the level.
- **Three hang on a single 5-minute bar:** CYBER, FRONT and ETHFI. Each of these closed the bar below the level. The exchange goes by its mark price, so one or the other may have survived. The plan says so and calls it harsh. It is no error.

**The ten largest gains are real. (C)** All have 168 traded hours. For the five with spot, the short's gain on spot is the same within 0.3 points. The step of 36% in SWELL (14 November 2024, 03:00) came with seven times the volume of the hour before.
**Rates and units. (C)** No funding rate beyond 3%, no two payments in one hour. The two hourly moves beyond 50% (GAL in the fall of LUNA, CYBER) came with heavy trading and are moves, not units.
**Odd but right:** RAY's spot stood up to 36% above the perpetual on 27 August 2021, RARE's up to 20% on 18 August 2024. LOOM paid 50 points of funding in its week.

**Missing funding of ICP, TLM and BNX cannot turn a condition. (C)** D1 turns negative only if the three together had paid 3.9 stakes, D2 at 3.3. A short cannot lose more than its stake, so at most about 2.7 more were possible. D1 would then still be about +0.4%, and D2 above zero as well (their weeks four weeks later taken as they are). At the worst funding seen anywhere (LOOM) for all three it falls by 0.5 points.
But the hole is not neutral: TLM and BNX are two large losers (-37%, -63%) in rising coins, where shorts usually pay. The true mean is probably a little lower. The page's line "without the cases that lack a funding file: +1.67%" points the wrong way and should not be quoted as a robust figure.

**By section 6a nothing on my side stands against the order of the read.**

## B. Weaknesses, by weight

**1. Passing step 1 says little. (C)** Whole weeks of the real cases drawn 6,000 times:

| True state | D1 holds | D2 holds | Both |
|---|---|---|---|
| no effect at all | 43 | 50 | **35 of 100** |
| lag just pays the costs, no lead | 51 | 50 | 38 |
| as seen (1.70 before costs, lead 1.31) | 75 | 69 | 62 |

The step was made to stop, not to confirm. It has moved the odds by a factor of less than two.

**2. One week makes three quarters of the result. (C)** The week of 4 November 2024 has seven cases and brings 1.00 of the 1.37 points. Without it: net **+0.39%**, lead **+0.26%**. Both conditions would still hold, by a hair. Four of the ten largest gains lie in it, and 0.76 of its 1.00 points come from the ten, not from the shorts: DOGE and PEPE rose by 60 to 90% in that week.
November 2024 as a whole brings 0.53 (ten +1.13, shorts -0.59).

**3. The new coins did not fall; the ten rose. (C)** Price of the short -0.12% (error 2.1), price of the ten +2.20% (error 1.2).
- "Fell behind the most traded coins" is right in arithmetic. "Falls in the week after its first perpetual" is not: over all cases the short alone lost 0.50%.
- The typical coin that was not closed by force did fall, by 9.5% in the median. The 17 that doubled ate it all. This is a trade that wins 69 of 100 times and rests on how often a coin doubles.
- The long leg is a holding of the most traded coins of the month, in years when these rose. No single coin carries it (SOL 0.35, SUI 0.31, XRP 0.29 points).
- A part of the 1.70 before costs is not about new perpetuals: the same trade earned 0.99 four weeks later and 0.81 with old coins on a like day.
- **For the read:** if the most traded coins fall in 2025 and 2026, the shorts must earn what the ten brought here. The split has to stand beside the word, as planned.

**4. The read will most likely not decide. (C)** 265 cases from the new coins of 2023 and 2024, real scatter with the forced closings:

| True effect before costs | CONFIRMED | WORTH WATCHING | NOT SHOWN | AGAINST |
|---|---|---|---|---|
| **1.70%, as seen in all cases** | **14** | 8 | 46 | 32 |
| 1.70%, scatter 1.25 times | 13 | 8 | 46 | 34 |
| 3.9%, the plan's full size | 42 | 13 | 38 | 8 |
| 5.07%, as seen in new coins | 58 | 13 | 26 | 3 |
| none | 4 | 4 | 34 | 57 |

If development shows the true size, AGAINST is twice as likely as CONFIRMED.

**5. Known -1.9%, new +4.75%. (C)** The gap is 6.7 points with an error of 4.3, t 1.55.
- *May be said:* the plan expected more from new coins (5.5 against 2.25%) before any figure was seen; the judged crowd is nearly all new; what was seen does not speak against that order.
- *May not be said:* that new coins are shown to work (p 0.085, one of 13 lines beside the claim), that 4.75% is to be expected in the read, or that the known coins may be left out. The claim stays: all cases of the read.
- By year the new coins read +0.4, +11.7, +4.5 and +5.0, on 14, 7, 32 and 86 cases. The -9.7 and +4.0 points from the ten in 2021 and 2024 show how much of it is the market.
- 154 of the 271 judged names never had a spot pair at Binance, against 34 of 298 in these years (plan, section 2). No figure of step 1 closes that gap.

**6. The account's 10% a year needs three words beside it. (C)**
- **The sum is right:** 260 cases x 2,500 dollars = 9,989 dollars in four years, on 25,000.
- **It is no growth rate.** Gains are not staked again; it is 10% of the first 25,000. With the 7,182 dollars that had to be paid in to keep five places full, it is 7.8% of the money really needed.
- **58% of it came in November and December 2024.** Until the end of October 2024 the account had earned 4,190 dollars, about 4% a year. At the end of 2023 it stood at 21,518, on 29 January 2024 at 17,566.
- The largest loss of 37% is measured from a top that contains gains. Longest time below an old top: 367 days.
- **The loan line misleads.** 22.9% is more than twice 10.0%, with a better ratio, because the forced closing at 1.43 cuts each loss at half of the doubled position. That is a stop, not the loan, and it was looked at beside twelve other lines. No choice may rest on it. Its long leg is never closed by force and pays no interest.
- The interval of the ratio, -0.61 to +1.35, is the honest summary of the account.

**7. Wording on the page.** "goes on" should be followed by: *"Both conditions hold by less than one error. A rule without effect passes in 35 of 100."*

## Checked and sound

Signs, funding stamps, the ten and their order, half-spreads, impact from the 42 stored books, D2 with its own ten, the sum and the years of the account, `step1.json` bound to the freeze. The error of 2.08 is the one the plan expected (1.95 and a little more from forced closings).
**Not checked:** the like days (comparison 2) and the marks of the account inside a day.

## Looks at outcomes, for `trials.csv`

All on 2021 to 2024, after the result, as description: recomputation of 282 and 256 cases; 17 forced closings and 10 gains against spot; points by coin of the ten; points by week and for November 2024; without the week of 4 November 2024 (net, lead); year by kind (8 cells, three figures); new less known; median of the coins not closed by force; funding by case; account by year, before November 2024, skipped cases; chances of step 1 (6 rows) and of the read (10 rows).
