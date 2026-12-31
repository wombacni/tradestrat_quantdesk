# crypto-r10, checker's recomputation (low resting bid), 31 December 2026
Own program `scripts/research/center/crypto/r10_check.py`, from the plan, the settings and the raw five-minute files only; no
file of 2025 or 2026 opened. Figures net of cost, in the store: `nl_results/center/crypto/r10_checker/`. **The sections down to
"My choices" were written before the look, its notes, the journal or the trials were opened.**

## First figures
| | 2021 and 2022 | 2023 and 2024 |
|---|---|---|
| a) Fills, whole market (by year) | 1,725 (1,331; 394) | 2,456 (710; 1,746) |
| Events; met by one lot; fills of one lot | 76; 40.1; 304 | 118; 38.3; 253 |
| Largest hour | 125, 4 Dec 2021 05:00 | 266, 9 Dec 2024 21:00 |
| Contracts that may be drawn, median hour | 131 | 208 |
| Mere touch; thin bar; standstill or own gap | 125; 1; 0 | 181; 0; 0 |
| Sold late; contract ended; sale bar under 100,000 $ | 0; 6 (LUNA, ANC); 7% | 0; 0; 31% |
| b) **Mean per event (lots)** | **+4.26%** | **+3.29%** |
| Range 5 to 95% | +2.66 to +5.81 | +1.78 to +4.66 |
| Without the five events that gave most | +3.07% | +2.14% |
| Bitcoin, same minutes (range) | +0.46% (+0.01 to +0.90) | +0.43% (+0.10 to +0.78) |
| Dead lines 1; 2; 3 | pass; pass; pass | pass; pass; pass |
| c) Mean per fill of the lots | +5.30% | +6.95% |
| Mean per event by year | 2021 +5.99%; 2022 -0.22% | 2023 +3.50%; 2024 +3.06% |
| Cost taken twice | +3.87% | +2.83% |
| Without the bids of 19 May 2021, 12:00 to 15:00 | +4.16% | (same as b) |
| d) Dollars a year, mean (5 to 95% of draws) | 8,056 (6,521 to 9,636) | 8,770 (7,764 to 9,948) |
| By year | 2021 +16,274; 2022 -163 | 2023 +4,436; 2024 +13,105 |
| Largest loss at 5-minute closes, median draw ($; of the peak) | 10,666; 27.8% | 1,733; 5.6% |
| Worst draw ($) | 12,243 | 2,824 |

e) Splits, mean per event over lots (fills of the market; events)
| | 2021 and 2022 | 2023 and 2024 |
|---|---|---|
| 1 to 3 contracts at their bid | +1.33% (266; 71); per fill of lots -2.19% | -0.24% (238; 108) |
| 4 to 50 | +8.08% (378; 24) | +6.53% (158; 13) |
| More than 50 | +6.28% (1,081; 11) | +7.63% (2,060; 12) |
| Out of step with spot | +4.22% (494; 30) | +6.56% (483; 38) |
| In step | +4.06% (1,223; 70) | +3.96% (1,770; 98) |
| No spot found | +9.30% (8; 5) | +3.80% (203; 40) |

Spot split: raw spot 5-minute files, matched by the coin name in `coins.csv`; six-hour middle = median of 72 ratios.
## f) Ten fills (seed 7, five a half), read again from the raw files by a second small reader: all ten agree
Reference = close of the bar whose open time is given (= 100, bid = 85). Fill and sale: open time of the bar.
| Contract | Reference bar | Fill bar: low, $ traded | Sale bar: open | Net |
|---|---|---|---|---|
| BCHUSDT | 2021-09-07 14:50 | 15:05: 80.5, 29.8m | 19:10: 93.4 | +8.7% |
| STORJUSDT | 2021-09-07 14:50 | 15:05: 75.6, 2.4m | 19:10: 94.4 | +9.9% |
| OCEANUSDT | 2021-11-26 07:50 | 08:25: 83.1, 1.8m | 12:30: 88.3 | +3.8% |
| OPUSDT | 2022-06-12 01:50 | 02:25: 84.2, 6.9m | 06:30: 91.6 | +7.6% |
| HBARUSDT | 2022-11-08 18:50 | 19:30: 83.2, 1.1m | 23:35: 99.7 | +16.1% |
| ACHUSDT | 2023-03-03 00:50 | 01:45: 84.5, 2.2m | 05:50: 90.5 | +6.3% |
| 1000BONKUSDT | 2023-12-15 20:50 | 21:55: 84.3, 22.5m | 02:00 next day: 84.0 | -1.3% |
| ARBUSDT | 2024-01-03 11:50 | 12:05: 79.3, 54.2m | 16:10: 100.0 | +16.5% |
| COWUSDT | 2024-11-06 14:50 | 15:40: 83.1, 10.4m | 19:45: 74.6 | -12.3% |
| CHESSUSDT | 2024-12-09 20:50 | 21:00: 84.4, 2.5m | 01:05 next day: 98.8 | +15.1% |

## My choices where the plan's words are open
"Five events that gave most" = largest contribution to the figure (by highest mean instead: without five +3.38 and +2.64%).
24-hour volume: 288 bars up to and with the reference bar, gaps as zero, no minimum age. A SETTLED bar equal to the plain
symbol's is dropped (BNX, 42,582). Ended contract: exit nil, usual cost, place free at the first full hour after the planned sale.
"Cost twice": 0.15% and the 1% both. "At their bid": a traded low at or under it (no 0.5%, no 100,000 $). Account: cost booked
at the fill, loss = peak less equity, a year = half's sum / 2. Event's year = its first fill's. A sale after the cut of a half:
the plan is silent (no case).
## Put beside the look (added after the figures above; none of them changed)
| 2021-22 / 2023-24 | Checker | Look |
|---|---|---|
| Fills | 1,725 / 2,456 | 1,725 / 2,456 |
| Mean per event | 4.26 / 3.29% | 4.30 / 3.25% |
| Without the five | 3.07 / 2.14% | 3.11 / 2.09% |
| Bitcoin | 0.46 / 0.43% | 0.45 / 0.43% |
| Per fill of the lots | 5.30 / 6.95% | 5.30 / 6.93% |
| Dollars a year | 8,056 / 8,770 | 8,058 / 8,758 |
| Largest loss, of the peak | 27.8 / 5.6% | 27.6 / 5.5% |

**Agrees.** Fill by fill (`look1.parquet`, `look2.parquet`): all 4,181 match; sale return, Bitcoin, cost, crowd count and event
number are the same (largest gap 2e-7; reference price differs only by the table's rounding). Dead lines: all pass in both.
Causes of the gaps:
- Figure, range, without five (up to 0.05 points): the lottery. Five other seeds of mine give 4.26 to 4.36 and 3.23 to 3.30%.
- Largest loss (0.2 points): the look books half the cost at the fill and half at the sale, I all of it at the fill.
- **2023 and 2024 by year** (3.19 and 3.37 against 3.50 and 3.06%): one event runs over new year (4 fills in 2023 at -7%, 2 in
  2024 at +34% net). The look cuts it by the year of the fill, I keep it whole in 2023. By fill year my lots give 3.26 and 3.37%.
  The plan does not say; both readings are fair.
- **Spot split: the look is at fault (a side figure, decides nothing).** `r10_look.py`, `world()`, keys spot coins by
  "coin/number" alone: MATIC and POL, EGLD and ERD, GAL and G, AAVE and LEND, LUNA and LUNC overwrite each other, and a restarted
  contract (/1) finds no spot /0. So 115 and 279 fills stand as "no spot price"; by name there are 8 and 203. The fault takes 107 and
  76 fills (101 and 22 by the doubled keys). Where both have a flag, they never differ; with the look's flags on my lots its figures
  come back (the rest is lottery: its own lot gives 4.96 to 5.12% out of step over six seeds). Correct 2021-22: out of step
  4.22% (494), in step 4.06% (1,223), not 5.12% (468) and 4.26% (1,142).
- "A middle hour 124" in the plan is the mean (123.9; median 131). 2023-24: mean 209.6, median 208.
Also open in the plan: the largest loss has no base. In 2021-22 the median draw loses 10,666 $, which is 27.8% of the peak but
43% of the 25,000 dollars. By the plan's words 2022 alone (under 1%) makes the first half "carried by 2021".
