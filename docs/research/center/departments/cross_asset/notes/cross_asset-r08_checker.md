# cross_asset-r08: blind recount of the pay day (checker, 31 December 2026)

## My figures, written before anything of the quant was opened
Own code from the plan (scratch `cross_asset/checker/recheck_r08.py`). Leads in basis points; "c" = cases equal, "d" = days equal; t in brackets.
Cases: all 1,501; rule (ten a day) 1,270 on 397 days; by year rule 53 / 536 / 681, all 62 / 638 / 801. Mean cost 7.8.

| | c | d |
|---|---|---|
| lead before cost | 7.3 (0.96) | 7.6 (0.79) |
| after cost | -0.5 (-0.07), error 7.6 | -0.3 (-0.03), error 9.6 |
| after twice the cost | -8.3 (-1.09) | -8.1 (-0.85) |
| without 15 Feb to 30 Apr 2020, after cost (1,146) | -0.5 (-0.07) | -0.2 (-0.02) |
| 2019, after cost | -19.1 (-1.59) | -19.3 (-1.33) |
| 2020, after cost | 6.7 (0.41) | 20.6 (1.03) |
| 2021, after cost | -4.7 (-0.79) | -16.6 (-2.39) |
| window 10 earlier (773) / pay day of the same, before cost | 15.1 / 11.4 | 0.2 / 9.7 |
| window 10 later (1,228) / pay day of the same | 3.1 / 8.7 | -1.8 / 8.1 |
| sessions 1, 2, 3 after, before cost | 15.2, -2.0, -1.9 | 17.3, -15.9, -10.0 |
| all cases, after cost | -0.6 | -0.9 |
| month's edge / 14th to 16th / other days, after cost | -10.6 / 5.7 / 3.6 | -13.3 / -9.0 / 5.8 |

Six rules: all six missed (rule 5 has no value, the gain after cost is negative; the exception does not apply). Word: **miss**.
Account, ten places, once the cost, fixed stakes: 2.7% a year, largest loss 24.7%, Sharpe 0.18 (compounded 1.6%, 23.2%); twice the cost -1.6% a year.

Choices where the page is silent (each switched; lead after cost stays between -0.5 and 0.0 c): amounts held against the second vendor or not (+0.5);
cut with price and dollar mean on which day; 10% limit in the cut; ex-day before the pay date or its session; split between ex and purchase; own ex-day on the pay day.
**One choice matters:** must a share pass the price and volume filter on the window day too? Without (my headline) rule 3 reads window earlier 15.1; with it -1.8 and later -4.9, and rule 3 flips to passed. The word does not change.
Also chosen: a like share needs trade the session before; 20-session mean counts no-trade days as zero; pay days of all checked rows, special too, clear a window; account return is the raw one.

## Comparison (opened after the figures above; then the program, to name the causes)
| | quant | mine, blind |
|---|---|---|
| cases all / rule / days | 1,506 / 1,273 / 397 | 1,501 / 1,270 / 397 |
| before cost c / d | 7.4 / 7.6 | 7.3 / 7.6 |
| after cost c / d (errors) | -0.4 / -0.3 (7.6 / 9.6) | -0.5 / -0.3 (7.6 / 9.6) |
| twice the cost; without spring | -8.2; -0.4 | -8.3; -0.5 |
| 2019 / 2020 / 2021 after cost c | -19.1 / 6.7 / -4.5 | -19.1 / 6.7 / -4.7 |
| window earlier / later (pay day of same) | 15.1 / 3.0 (11.3 / 8.8) | 15.1 / 3.1 (11.4 / 8.7) |
| sessions 1 to 3 after, c | 15.0 / -2.2 / -2.0 | 15.2 / -2.0 / -1.9 |
| account once: a year, largest loss | 1.6%, 23.2% | 1.6%, 23.2% (compounded) |
| rules met; word | none; miss | none; miss |

Case by case: all 1,501 of mine are among the quant's; return, yield, cost and rank equal to the last digit. Daily correlation 0.9999 (net lead and account).
With the causes below switched into my code: 1,506 / 1,273, no case on one side, every lead, like count and window equal; 7.40 before and -0.39 after cost.

Causes of the gap, all from details the page does not settle:
1. **Two amounts on one ex-day.** The program adds them for the case, but not for the cut of the quarter before nor for a like share's yield (one row each). Its cuts are a little lower:
   the 5 extra cases (3 of the rule) and most differences in like shares. I hold adding to be right (same yield on both sides); the effect is 0.1 bp.
2. **A like share that ends on the day** gets no booked return in the program and drops out of the mean (17 cases, at most 2 bp each); so does one case in session 1 after (1,267 against 1,268).
   Point 3 speaks of booking by reason; booking is right. Effect on the means below 0.01 bp.
3. **Filters of details:** the program asks price two sessions before and a trade the day before the ex-day for the cut, and a trade the day before a window day. Mine did not at first. Harmless.

SPY beside the account checked from the fund table: 25.3% a year, largest loss 33.7%: agrees. Not recomputed: the auction prints (774 cases), the plan's power lines, "middle case".
Unclear in the plan: whether a window day needs the price and volume filter (rule 3 flips if it does: -1.8 and -4.9); own ex-day on the pay day appears only under "What falls out";
adding of two amounts is not stated; the account's compounding is not stated (fixed stakes: 2.8% a year, largest loss 24.7%). In the quant's note "inf of the gain ... up to nan" should read "not defined, no gain".

agrees
