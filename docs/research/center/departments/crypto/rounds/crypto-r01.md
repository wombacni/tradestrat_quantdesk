# crypto-r01

Started 28 December 2026. Lead: `rc-lead`. Stage: scouting.

## What I change after the last feedback

First round, so there is no feedback. How I read the charter:

- The owner's question comes first: can the book on American demand between coins be refined, and does the refined form hold. "No" is a full answer.
- Order: what faded, why, what is unread, then cards. The diagnosis describes a rule on record, on days to 31 December 2024. No return of a changed rule is computed before the gate.
- 2025 and 2026 are spent. The only later figures on this page are those already printed on the page of `coin_premia` or by `up_down_months.py`.
- A refinement needs a reason that explains the fade. A smaller fee, another window or another universe alone is a setting.
- The yardstick for every card is the same: who pays today, the smallest effect its sample can show at 80% power for exactly the contrast tested, turnover, what is left at 5, 10 and 25 bp a side and without the ten best days.

## Sources read

Two scouts and the data engineer; notes with every source and how much of it was read: [regions](../notes/crypto-r01_regions.md), [forces](../notes/crypto-r01_forces.md), [data sources](../notes/crypto-r01_sources.md).
The lead opened the Coinsight page himself (excerpt). Read in full: Zarattini and others 2025 and one paper on fund options (Zhang 2026). Everything else is an excerpt or an abstract.

## What faded in `America`

Days from April 2021 to 31 December 2024, no return of a rule computed. Mean daily rank correlation with the next five days, after market and volatility; error in brackets. Code `scripts/research/center/crypto/what_faded.py`, output in
[`notes/crypto-r01_what_faded.txt`](../notes/crypto-r01_what_faded.txt) and [`..._checks.txt`](../notes/crypto-r01_what_faded_checks.txt). With the coin list of the read the yearly figures printed on the result page come out again (0.070, 0.024, 0.050, 0.021).
The table uses the coin list of the development, as in the plan.

| Part | 2021 | 2022 | 2023 | 2024 | All | t | Change a year (t) |
|---|---|---|---|---|---|---|---|
| Price gap | 0.046 (0.019) | 0.002 (0.014) | 0.017 (0.015) | 0.004 (0.016) | 0.015 | 1.9 | -0.012 (-1.5) |
| Volume share | 0.054 (0.024) | 0.024 (0.016) | 0.049 (0.016) | 0.028 (0.020) | 0.038 | 4.0 | -0.004 (-0.4) |
| Both | 0.064 (0.020) | 0.017 (0.015) | 0.048 (0.014) | 0.021 (0.018) | 0.036 | 4.2 | -0.009 (-1.1) |

- **The price gap ranked coins in 2021 and hardly since.** At one day and at twenty days its decline has t -2.2 and -2.7. **The volume share carried the rest**, and its decline to 2024 cannot be told from chance at any horizon.
- **Coins:** the signal sits in the larger half of the coins (0.050 against 0.022). In 2024 the smaller half has nothing (-0.005).
- **Side:** both faded alike. The long third gained 0.18 of a daily deviation in five days in 2021 and 0.02 in 2024, the short third 0.12 and 0.02.
- **Horizon:** the next day faded first (0.033 to 0.006); at twenty days 0.103 to 0.032.
- **Kraken:** the same parts there are weaker (both 0.014, t 1.8) and near zero in 2024 (-0.008).
- **Caution:** even the fall of the whole score inside these years is not proven (t -1.1). Of about 70 slopes looked at, a handful pass t 2, which is what chance gives. What the parts did in 2025 and 2026 was not looked at.

## Why: four reasons checked, none explains it

| Reason | What it predicts | What the data say |
|---|---|---|
| Demand moved into American funds from January 2024 | a break at that date; Coinbase's share falls then | ranking 0.042 before, 0.019 after, t -1.1; the low of 2022 came earlier. Coinbase's volume against the Binance perpetual (median other coin) fell from 10.5% to 1.5% by mid 2023 and rose to 5.3% in 2024: the opposite timing |
| Market makers closed the gap | ranking falls when the gap narrows | the gap between coins did narrow, from 14 to 17 bp to 9 bp, but only from April 2024; the gap had stopped ranking in 2022, when it was widest. Months: correlation 0.1 |
| Coinbase's coins changed | newer coins rank worse | the reverse: coins there before April 2021 fell from 0.077 to -0.013, later ones 0.020 to 0.036. Strongest slope of all (t -2.9), one of about 70; no reason for it known |
| The gap was funding in disguise (perpetual against spot) | the part spot over perpetual carries it and dies | both halves of the gap are weak (t 1.7 and 2.2) and neither is clearly the one that died |

Past returns, volume jumps, funding, momentum and low volatility do not explain the score either (0.024 to 0.029 left of 0.036).

**Conclusion: `America` cannot honestly be refined.** "Volume share alone" is the only form the figures suggest, and it would be a setting picked on the years that show it, with no reason and no unread sample.

## What is unread

| Source | Could it decide? |
|---|---|
| Before April 2021 | No. 20 coins a day at Coinbase only from mid 2020 (32 dollar pairs by January 2021); Kraken had at most 9 liquid ones. Nine months could show a correlation of about 0.05 and would prove the past only |
| Other American venues | Gemini too thin with 364 days of history; Bitstamp closed to automated reading; Binance.US has files from 2019 with dead coins, but its terms are unread, a sample file was refused, and its years are known |
| Flows of the funds | No source open to automated reading. The scout's best excerpt: flows follow the price (0.54) and say nothing of the next five days (0.03) |
| Months to come | A rank correlation of 0.040 shows in one year, 0.020 in four, 0.012 (2025 and 2026) in about eleven |

**Terms of Coinbase:** the page refused (403) and was not worked around. The interface's own documentation says that use of the data means agreeing to those terms. The stored candles, on which `America` rests, were fetched under terms nobody here has read. Nothing more should be
fetched there until the owner has read them. The data engineer's report also says that Gemini's agreement counts as accepted by use; he made 13 requests there, which should not be repeated without the owner's word.

## Ideas and decisions

1. [`cr_delisting_short`](../../../ideas/cr_delisting_short.yaml): the one the lead wants to test. Request `cr_delisting_notices`.
2. [`cr_america_refined`](../../../ideas/cr_america_refined.yaml): not proposed for a test; rejection advised.
3. [`cr_trend_held_size`](../../../ideas/cr_trend_held_size.yaml): the sample cannot decide it; rejection advised.

| | Turnover a year | Cost at 5, 10, 25 bp a side |
|---|---|---|
| Delisting short, 37 coins a year at 5% of the money each, with hedge | 7.4 times the money | 0.4, 0.7, 1.9 points, plus the spread of a thin coin (about 0.6 points at an assumed 15 bp) |
| Trend, size fixed at entry | 23 times (on record 30, one part) | 1.2, 2.3, 5.8 points (on record 1.5, 3.0, 7.5) |
| `America` | 55 times | 2.8, 5.5, 13.8 points |

What is left without the ten best days is a figure of performance. For the new ideas it does not exist before the head's approval; for `America` the result page has it: 0.20 in 2025 and 2026.

**Dropped before a card:** spot instead of the perpetual for the long side of the trend (coins in an upward trend paid funding of +24.5, -7.6, -14.9 and +11.1% a year in 2021 to 2024, on 0.11 of the money: about nothing); breakout ensembles
(LT07, LT36: another setting, and the published history charges no funding and fills at the signal's price); shorts before token unlocks (no free source that shows what was known when; against similar coins the fall is 2.6% for established ones); new perpetuals sold short
(on record, 0.31); buying after forced closings (the evidence speaks against it); supply growth (139 coins, not as known at the time, terms with the owner); a rule on fund flows.

## Plan of each screen

## Results

## The skeptic

## The recomputation

## What the next round should do

## Feedback of the head
