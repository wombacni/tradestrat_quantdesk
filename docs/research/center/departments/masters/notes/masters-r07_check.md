# masters-r07: checker's recount (31 December 2026)

Own code: `scripts/research/center/masters/recheck_r07_counts.py`, figures saved before the lead's files were opened.
No mean, sign or lead of a rule is printed. Rows after 2021 are filtered at reading.

**Verdict.** Count A does not agree: the lead's chances are too high (a fault, named below). Count B agrees in shape and level.

## A. Can new markets decide the claim? 2010-2021
| | checker | lead as written | lead with 12 years |
|---|---|---|---|
| yearly swing, source book / new book | 6.23 / 8.50 | 5.84 / 7.86 | 6.50 / 8.76 |
| size (1.05 x source swing) | 6.54 | 6.13 (count.py: 5.73) | 6.83 |
| error (new swing / root 12) | 2.45 | 2.04 | 2.53 |
| chance in 100, full / half size | 85 / 38 | 91 / 44 | 85 / 38 |
| same, after costs (lead's file) | not counted | 89 / 39 | 82 / 33 |

All 36 source names have at least 750 changes (lowest 1,497), so none is left out. The lead uses 35: CHF falls a hair below the middle step.
New markets with three or more listed years grow from 9 (2010) to 20 (2018): the early years are thin.

## Faults in the lead's code
| where | fault | effect |
|---|---|---|
| r07_count.py 132, 144; r07_count2.py 16, 36, 41 | `yrs = len(days)/252` on the union calendar, which has 3,757 rows with 629 weekend rows: 14.9 "years" for 12 | every chance too high: 91/44 is 85/38; yearly cost in count2 is 0.34, not 0.27 |
| r07_count.py table, restated with 12 years | rebuild 96/52, new large 88/41, no rates 82/36 | about 92/45, 81/35, 74/31; own step over time 21/11 becomes 19/10; inside new 63/26 becomes 55/23 |
| r07_count.py 82; r07_count2.py 19-20; r07_small_account.py 34, 59 | shift of 2 ROWS of the union calendar: after a weekend row or holiday the stake is filled at the market's own last close (lag 0), on 17.4% of gain days | harmless for these swings; **a look-ahead if `books()` is reused for returns**. Shift on each market's own days |
| r07_count.py 135 against r07_count2.py 24 | two "source sizes" in one note (sum / 35 against mean of listed) | 5.73 and 6.13 |
| r07_small_account.py 51, 59 | swing = row deviation x root 252 with about 313 rows a year | printed swing, "a year above bills" and the 10% target are off by a factor 1.11 (true target about 11.2%); ratios before costs unaffected; cost weighs about 11% too much |
| r07_count.py 47-49 | whole file read, then cut at 2021 | no row after 2021 used; the plan asks filtering at reading |
| r07_small_account.py 16-20 | micro grains ($5, $10, $60 a point) and Nikkei micro (10 yen) rest on unopened search summaries; they are not in instrumentconfig (it has only the $10 mini grains). Dates 2025 and 2023 | not covered by an opened source; none existed in 2010-2021 |
| r07_small_account.py 18-20 | Eurex Micro Euro STOXX 50 (1 euro a point, 2021) not listed; from my own knowledge, not verified | would help small accounts |

No mean of any book is printed in the three files. "A year above bills" and "largest loss" come from the assumed size, not from returns.

## Is the step large? Is it a new market?
- Grid on which 99% of prices lie, over daily swing: all 20 are above the source's 0.016 except two. VIX 0.013 and SOFR under 0.001 on the file's grid; at the exchange's tick (0.05 and 0.0025) they are 0.065 and 0.045. The file holds off-grid values there.
- My middle of the source's markets is 0.020 (99% grid) or 0.012 (strict common divisor). The strict form fails for US bonds and AUD (converted or middle prices). The lead set ticks by hand (r07_count.py 31-33).
- Highest link of weekly price changes with a source market: NIKKEI400-TOPIX 0.99; SOFR-US5 0.94 (before 2018 SOFR futures did not trade: a stand-in history); CAD5-CAD10 0.91; EURO600-DAX/CAC 0.90; EU-BANKS-IBEX 0.86; EU dividend, oil, telecom, utilities 0.70-0.82; EURCHF is EUR less CHF; US-STAPLES 0.76, US-PROPERTY 0.66 with S&P; V2X, VIX -0.7 with equities.
- So NIKKEI400, SOFR, CAD5 and EURO600 are in truth the source's own markets again. INR, RUR, ZAR, MUMMY, JP-REALESTATE are the clearest new ones. The chance of 85 is not a chance on 20 independent new markets.

## B. Whole contracts, fully paid, 19 markets: ratio left, in 100 of the unrounded 19, before costs
| account | checker all 19 | lead code all 19 | checker best n (n) | lead code best n (n) | lead after costs, as written (n) |
|---|---|---|---|---|---|
| 10,000 | 8 | 8 | 50 (4) | 49 (4) | 36 (5) |
| 25,000 | 50 | 48 | 73 (7) | 71 (6) | 58 (6) |
| 100,000 | 75 | 75 | 82 (7) | 80 (10) | 69 (14) |
| 200,000 | 86 | 87 | 87 (14) | 89 (18) | 79 (18) |

The curve over n is flat from 7 upwards at 100,000 and 200,000, so the best n is not firm. Contract values match the lead's table.

**What flatters:** the best n is picked on the same years; micro contracts are used years before they existed and their spreads are guessed; one edge for every market; rounding and holding cost nothing before costs. Constant 2021 values cut both ways (Nikkei was dearer in 2021 than before).

## Unclear in the plan
- "36" names written as 35. "Days" of the calendar not said (I took weekdays, holiday zero, shift on each market's own days).
- "Smallest grid" is not usable with off-grid prices. No rule for how the factor of 0.8 meets the cut (my two ways differ by at most 3 points).
- "Ratio left" for n markets: against the 19 (used) or against the same n (then one market keeps 97-99: meaningless).
- The size is carried per market. Carried as a ratio of 1.05 of the new book itself, the chances would be 98 / 57.
