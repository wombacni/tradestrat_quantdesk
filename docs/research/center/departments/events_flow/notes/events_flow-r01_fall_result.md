# events_flow-r01: figures of the screen `ef_results_fall_short`

28 December 2026, quant. Plan: [round page](../rounds/events_flow-r01.md), second form. Prices to 31 December 2021 only. Figures, no judgement.
Settings `config/research/ef_results_fall_short.yaml`; code `scripts/research/center/events_flow/fall_{common,step0,yard,run,hand,test}.py`; looks in `trials.csv` beside it; tables in the store, `nl_results/center/ef_results_fall_short/`.
Bp a case; errors clustered by day; "t" = figure over its error.

## Step 0

525 cases and 72.4 bp (t 3.6), years 151, 54, 80, 13, 47: met. 330 days, at most six signals a day. Easy-borrow stand-in 445 cases, as the skeptic counted.

## Ladder (525 signals; a signal not filled = 0)

| | before cost | after 7 bp | after 14 bp | other stocks, same minutes | SPY | lead over the others |
|---|---|---|---|---|---|---|
| (a) seen form | 72.4 (t 3.6) | 65.4 (t 3.2) | 58.4 | 4.2 | -0.9 | 68.3 (t 3.6) |
| (b) exit in the closing auction | 71.6 (t 3.5) | 64.6 (t 3.2) | 57.6 | 4.2 | -0.8 | 67.4 (t 3.5) |
| (c) sold at the open of 10:02, without the rule | 66.0 (t 3.3) | 59.0 (t 2.9) | 52.0 | 3.8 | -1.0 | 62.2 (t 3.3) |
| (d) the plan | 36.7 (t 2.1) | 31.1 (t 1.8) | 25.5 (t 1.4) | 1.5 | -1.7 | 35.2 (t 2.1) |

Price of waiting, (c) less (d): 29.3 (error 8.9, t 3.3).

## Filled against not filled (from the limit to the close, before cost)

| | cases | mean | median | the same cases sold at 10:02 without the rule |
|---|---|---|---|---|
| filled | 423 (81%) | 45.6 (error 21.9, t 2.1) | 37 | 46.0 |
| not filled | 102 (19%) | 196.6 (error 44.1, t 4.5) | 194 | 149.1 |

A filled case after 7 bp: 38.6 (t 1.8). Time to fill, bars 10:02 to 10:11: 77, 9, 4, 3, 2, 1, 1, 1, 1, 1%. Highest price between fill and close: 10% or more against us in 12 filled cases (2.8%), 20% and 30% in none.

## The plan by part (a signal, after 7 bp)

| part | signals | filled | figure | t |
|---|---|---|---|---|
| 2017 | 104 | 80% | 97.5 | 2.2 |
| 2018 | 139 | 82% | 23.7 | 0.7 |
| 2019 | 119 | 78% | 19.1 | 0.6 |
| 2020 | 68 | 87% | -4.3 | -0.1 |
| 2021 | 95 | 78% | 9.5 | 0.3 |
| without 2020 | 457 | 80% | 36.4 | 1.9 |
| without the ten best days | 493 | 80% | -5.3 | -0.4 |
| S&P 500 or Nasdaq-100 | 227 | 80% | 4.9 | 0.2 |
| S&P 400 | 208 | 82% | 42.6 | 1.6 |
| S&P 600 | 90 | 79% | 70.8 | 1.4 |
| stand-in for easy borrowing (unproven) | 445 | 80% | 29.7 | 1.8 |

- Bar 10:02 opens above the limit in 200 signals (199 filled): 10.6 a filled case after cost (t 0.4). The plan with these counted as not filled: 27.1 (t 2.3); taken out of the count instead: 43.8.
- Fill only when a bar goes 10 bp above the limit: 77% filled, 21.9 (t 1.2).
- Each day counts once: 21.4 (error 15.6).

## Account (five places of a fifth, no interest on idle money)

| | after 7 bp | after 14 bp |
|---|---|---|
| return a year | 6.0% | 4.7% |
| largest loss (daily closes) | 8.8% | 9.6% |
| volatility | 8.4% | 8.4% |
| Sharpe ratio (nothing earned on idle money, nothing taken off) | 0.74 (5% to 95%: 0.13 to 1.28) | 0.59 |
| worst day | -3.7% | -3.8% |
| worst case, of the position | -16.4% | -16.5% |
| 2017 / 18 / 19 / 20 / 21 | 20.8 / 4.6 / 4.3 / -0.8 / 1.7 | 19.4 / 2.9 / 3.0 / -1.6 / 0.6 |

421 positions, 86 a year; the account is turned 17 times a year one way; 77% of days without a position; two signals left out as sixth of a day.

## Hurdle

| condition | figure | asked | |
|---|---|---|---|
| a signal after 7 bp | 31.1 | at least 50 | not met |
| each day once | 21.4 | at least 35 | not met |
| without the ten best days | -5.3 | above 0 | not met |
| stand-in for easy borrowing | 29.7 | at least 25 | met |
| account a year | 6.0% | at least 5% | met |
| account, largest loss | 8.8% | at most 20% | met |

## How unclear steps were read (the harder way; the other way was not tried)

- **Closes between two cents** (178 of 525 limits). The sale is booked at the plan's price, close plus one cent; the fill is tested against the next whole cent above, because an order stands at whole cents.
- "Without them" (bar 10:02 above the limit): counted as not filled, so 0; the other figure stands beside it and is not used.
- "Ten best days": the ten with the largest sum of all signals. "Price from 10 dollars": the last close, as in step 1.
- Sale of (c) as in the seen form: first bar from 10:02, at most five minutes later (all 525 had the bar 10:02).
- Other stocks: all that pass step 1 on the same list and day, from the open of the minute of the fill. A signal not filled has 0 on both sides.
- The highest price after the fill takes the whole bar of the fill. The largest loss is on daily closes, not within the day.

## Checks

- 14 tests on hand-made bars before the run (touch, one cent but under 2 bp, open above the limit, no trade at 10:00, none from 9:56 on, last live bar, bars 10:01 and 10:12, traded against adjusted price, halt over the close, more than five a day).
- Made-up prices: without an effect the engine loses a little (0 to 14 bp a signal, the way the price runs before the order is live) and nothing after the bar of the fill (-0.8 bp, six seeds); a planted fall of 100 bp comes out as 65, a planted rise as -97.
  The first form of this test expected zero from the limit on and failed; the test was corrected, not the engine.
- Ten random cases beside their raw bars: limit, minute of the fill, exit and result agree in all ten.
- The two exits (official close, last regular bar): median 1.2 bp apart, 95% within 13, largest 62. None over 1%, so that list is empty.
- No halt over the close, no signal without an order, one without a trade in the 10:00 minute.
- Three closes (STX twice, DNB once) are missing in the daily store: average price of the auction bar instead.
