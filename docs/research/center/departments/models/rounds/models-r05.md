# models-r05: many small bets on US shares since 1999

Stage: `ideas_review`, opened and handed in on 30 December 2026. **No return of any rule or signal has been computed on this page.**

## What I change after the last feedback

Round 4 was one question, closed by its own rule, later years unread; that stays. Its weakness was the ground: 25 coins and three years. What I change:

1. **The line of chances comes first and is made of measured parts:** names a month, scatter of random books of the same breadth on the same shares, cost by year and size. Not an assumed swing.
2. **The arithmetic of turnover is written before the inputs,** because `ml_smid_rank_ls` and `x_rs_short_models` died there.
3. **Floors, limits and delays are read off the code of the panel, not off its description** (lesson 57).
4. **Sizes come from sources after 2003 and for shares that trade,** never from all shares with equal weights.

## Searches in the desk's memory

`learned ranking`, `reversal turnover`, `lottery`, `max skewness`, `continuity`, `borrow`, `ridge`, `anomalies cost`, `interactions`, `residual reversal`, `residual momentum`, `sharadar`. Nearest, and what each says to this round:

- `x_rs_short_models`, `ml_smid_rank_ls`: weekly, 2016 to 2021, about 1,000 names; 23 bp of edge against 42 bp of cost a week.
- `reversal_lowturn`, `sector_rel_reversal_*`, `resid_reversal_sp500`, SW06 to SW08: reversal within the industry fails in S&P members from 2012 and in small and mid caps 2017 to 2021, some before cost.
- `learned_weights`, `_v2`, `trend_factor`, `path_shape`: learned price rules on S&P 500 members alone, no ranking power in the late years.
- SW15 (ridge on 15 scores with cost inside, 2018 to 2021): -6.7 points a year. SW11 and SW14: small and mid winners +3 a year, not proven.
- `x_published_single_signals`: 176 published signals 2005 to 2021, about what chance gives.

## Sources read

Two scouts, about 12 papers each, and one paper by the lead. Notes: [`models-r05_what_is_left.md`](../notes/models-r05_what_is_left.md), [`models-r05_costs_borrow.md`](../notes/models-r05_costs_borrow.md). What decides:

| Source, how much read | What it says |
|---|---|
| **Li, Rossi, Yan, Zheng 2025, JFE 172** (lead: sections 3.6, 4, table 7), https://www.lehigh.edu/~xuy219/research/JFE_2025.pdf | The only one with **past returns alone**, learned as it could have been at the time, 1987 to 2019: long less short 0.78 to 0.98% a month, value weighted, Sharpe ratio 0.46 to 0.66 before costs. After costs -0.29 to -0.40, on cost estimates that run high after 2001 |
| Chen, Welch 2026, draft (part) | About 200 published effects after 2005 in the shares that make up 90% of the market: middle one 0.07% a month, Sharpe ratio 0.11; momentum family 0.01 |
| Azevedo, Hoegner, Velikov (part) | 320 inputs **with accounts**, 2005 to 2021: 1.07% a month, 0.83 after costs, Sharpe ratio 0.80 before costs. The kindest figure found |
| Green, Hand, Zhang 2017 (abstract) | Outside the smallest shares nothing since 2003 |
| Drechsler, Drechsler 2014, draft (part) | In the 80% of shares cheap to borrow, price rules earned about nothing in 2004 to 2013; the return sits where the fee is |
| Muravyev, Pearson, Pollet (search summary only) | 162 effects from 2006: 0.15% a month before fees, -0.02 after |

Not opened or refused: Medhat and Schmeling in full (its figures come from a search summary), Murray, Xia, Xiao, Avramov and others in full, a German study of S&P 500 members 1999 to 2021 (tuprints refused, site closed). No measured table of spreads by size and year exists in what we could open.

## The count

Full tables and what is assumed: [`models-r05_counts.md`](../notes/models-r05_counts.md).

- **The ground is large:** 1,690 to 2,560 names a month with 2 million dollars a day in prices of 2021; at 10 million still 810 to 1,790. Of the names of 1999 67% are gone by 2021, of those of 2009 41%. In 2000 8 of 100 went within a year, nearly all bought out; under 1 of 100 failed.
- **Breadth is not what is missing.** Books drawn by lot with a tenth on each side swing only 3.4 to 4.6% a year.
- **Slow holding does change the old arithmetic.** With a band (buy in the best tenth, sell when out of the best three) 18% of a side is bought a month, 2.2 round trips a year. Cost of both sides together about 0.7% a year since 2010, 1.1% in 2003 to 2009, 4.3% in 1999 and 2000. The weekly card paid 42 bp **a week**.
- **But the joints with the best names are the fast ones.** Links of ranks from month to month: strength 0.88, calm 0.99, near the high 0.80, largest days 0.50, last month times own activity 0.00, same month of earlier years -0.01. What a slow book holds is strength and calm, which the desk knows.
- **The worst tenth is not the mirror of the best:** 26% of it under 10 dollars (3%), swing 65% a year (33%).

## The chances

Size of the source, 40% taken off after publication, one-sided 5%. "Half" is the same at half the size.

| 2010 to 2021, a year | Neutral, a dollar each side | Neutral, fully paid | Long only, over the whole list |
|---|---|---|---|
| Before costs | 7.1; half 3.5 | 3.5; 1.8 | 3.5; 1.8 |
| Trading, fees, interest lost on the short money | 2.4 | 1.2 | 0.3 |
| **Left, over T-bills or over the list** | **+4.7; +1.1** | **+2.3; +0.6** | **+3.2; +1.4** |
| Chance in 100 to see it | 49; 11 | the same | 58; 21 |
| Expected Sharpe ratio; chance to show the 0.75 of Passed | 0.47; 0.11 and 16; 1 | the same | below the market's 1.03 |
| Money a year | 5.1; 1.6% | 2.8; 1.0% | 16.5; 14.5%, SPY about 15% |
| Largest loss (judgement) | 30 to 40% | 15 to 20% | 55 to 60% |

- **2022 to 2026:** T-bills pay 3.8%, and a small account gets nothing on the money from its shorts. Neutral, fully paid: +0.6 and -1.1 points; chance to see it 9 and 2.
- **2003 to 2009** (1999 to 2002 are the first fit), no decay: neutral seen in 60 and 10, long only in 77 and 29. These years flatter: small companies led the index then.
- **The bar itself:** to show 0.75 in twelve years four times out of five, a rule needs a true Sharpe ratio after costs of about 1.0. No source for liquid US shares has that, **not even with accounts** (0.80 before costs).

## Ideas and decisions

1. **`ml_us_long_rank`**, long only. The best of the three, and still not good: about level with SPY in money, more swing, condition P4 missed even if the source is right.
2. **`ml_us_neutral_rank`**, neutral. The honest arithmetic says that it does not earn enough after 2010, and nothing since T-bills pay again. Advice: reject.
3. **`ml_us_busy_month`**, last month's winners at high turnover. The best joint by its sources; it cannot be built for the design years (shares outstanding are not in the bought prices), and at its swing it would be seen in 14 to 20 of 100. Advice: reject.

**The lead's advice: no test of any of the three.** Odds, a judgement: at most 5 in 100 that the first ends as Passed, 2 in 100 for the second. The ground is wide enough and the costs are now small; what fails is the size of the effect against its own swing.
Looked at and not written as a card: the whole list without its worst tenth (gain about 0.4 points a year, no money over SPY); long the best against an index sold short (swing of the lead without its return).

## Extension of the head: thin shares, 0.1 to 2 million dollars a day

**Decisions, 30 December 2026:** the three cards are rejected on this arithmetic. The head then asked for the shares no fund can hold. Card `ml_us_thin_shares`; tables [`models-r05_thin_counts.md`](../notes/models-r05_thin_counts.md), sources [`models-r05_thin_sources.md`](../notes/models-r05_thin_sources.md).

**It dies at the Sharpe ratio, not at the cost.** Trading is cheaper than feared: 0.18% a side by an estimate scaled to trade data, 0.42% by the desk's own measurement of 2016 to 2021, so 0.6 to 1.5 points a year at 1.8 round trips. There are 810 to 1,460 names a month from 2003 on. But 150 of them drawn by lot already swing 7.1% a year against the index of small companies, and a real choice more (9% assumed). A ratio of 0.75 then needs a lead of 6.8 points a year **after** costs. The largest long-leg figure we found is 8.8 points before costs, from 1990 to 2011; with 40% lost since, 3.4 to 4.3 are left after costs in 2010 to 2021 (ratio 0.38 to 0.48, seen in 37 to 51 of 100 cases), at half the size 0.8 to 1.7 (seen in 9 to 16). Unhedged, on top of the index fund's 12.7% a year, that is 16 to 17% against 15.0% for SPY, at half the size about 14%; the index fund itself lost 59% in 2007 to 2009.

- **What the no hangs on:** the 40%. No source measures the long leg after 2003. With nothing lost the ratio would be about 0.8. Two sources speak for a loss of that order or more: the middle effect over all shares fell by 60% after 2005, and independent effects in microcaps from 25 to 8 in 2003.
- **What would fake a yes:** a yardstick of thin shares renewed every month is lifted by the bounce between bid and ask, about 1 point a year even from 5 dollars (Asparouhova and others), so it must be held like the book. 0.3 to 1.6% of the names a year go over the counter and 0.2 to 1.0% fail (2003 on); booking those too kindly by half is worth at most half a point.
- **Room:** 150 stakes of 1,000 dollars are at most 1% of a day's trading in every name, about 0.2% in the middle one; at 5% of a day the book holds about 750,000 dollars. Room is no obstacle for him.

## Inputs, if the head wants the first card tested all the same

Ranks inside the list less the mean of the industry group, from days to the close of t. Payers are reasons from the literature, not findings.

| | Input | Who pays | Source | When it is a data fault instead |
|---|---|---|---|---|
| 1 | Return of 12 months less the last | holders who sell winners early | Jegadeesh, Titman 1993 | wrong split, spin-off not booked |
| 2 | The same against industry and market | as 1, without the bet on the market | Blitz, Huij, Martens 2011 | industry code is today's |
| 3 | Near the year's high | holders who fix on the old high | George, Hwang 2004 | one spike sets the high |
| 4 | Calm over a year | those who may not borrow and buy wild shares | Ang and others 2006 | a share under offer or without trade looks calm |
| 5 | Mean of the five largest days of a month | buyers of lottery tickets | Bali, Cakici, Whitelaw 2011 | bounce between bid and ask at low prices |
| 6 | Return of years 2 and 3, turned round | those who gave up on losers | De Bondt, Thaler 1985 | reverse splits |
| 7 | Mean of the other calendar months | none named; best left in Chen, Welch | Heston, Sadka 2008 | needs years on file: favours the old |
| 8 | Dollars traded against the own year | hurried traders | Gervais and others 2001 | Nasdaq's double count to 2003 |
| 9 | Price moved per dollar traded | those who need to get out of thin shares | Amihud 2002 | bounce, stale days |
| 10 | Dividend raised or begun in a year | slow readers of a promise | Michaely, Thaler, Womack 1995 | dates a day late |
| A | 1 x even path | those who overlook small steps | Da, Gurun, Warachka 2014 | days without trade count as even |
| B | last month x 8 | sellers in need (quiet), slow readers (busy) | Medhat, Schmeling 2022, with another measure of turnover | as 5 and 8 |
| C | 5 x market up over a year | gamblers after good years | Fong, Toh 2014 | |

Sources in this table are from memory except A, B and Chen and Welch.

## Draft of the plan's main points for the first card (not a plan, nothing frozen)

1. **List:** as in the count, 2 million dollars a day in prices of 2021; endings booked by reason; a share off the exchange is sold there.
2. **Training:** first fit on decisions of 1999 to 2002, refit each January on all years before, a gap as long as the target. **Target:** return of the next three months less market (by past beta) and industry mean, over the share's own swing, so that calm alone earns nothing (lesson 13). Strength of the ridge chosen inside the past only.
3. **Headline, one:** ridge on inputs 1 to 10 and joints A to C, best tenth, band 10/30, equal stakes, filled at the close a day later, costs by period and place, long only. Beside it, never in its place: equal weights, ridge without joints, boosted trees; the neutral book; 1.5 times and twice the cost.
4. **Yardsticks:** the whole list at equal weights with the same costs, and SPY.
5. **Stop on 2003 to 2009:** lead over the list after costs not above 3.3 points a year, or not above zero without its best year, or the ridge not above equal weights by more than their own swing says: then 2010 to 2021 stays closed. A rule without any skill passes the first part in about 7 of 100 cases, the source's full size in 82, half of it in 36.
6. **One run on 2010 to 2021:** claim is the lead over the list, one-sided 5%. Seen in 58 of 100 cases at full size, together with the stop at most 48; at half at most 8.
7. Every table by year; rank correlation by year; the book without its three best names.

## What the next round should do

1. **Not rank liquid US shares by price again,** in any form, unless a source shows a Sharpe ratio near 1 after costs and after 2005 for them.
2. Before a ground is given out, ask for that ratio and not for the number of names: with twelve years a true 1.0 is needed.
3. Three data facts for all teams on `ext/sharadar/panel`: no shares outstanding, so no turnover and no market value; interest on short money is lost to a small account; the short side of price rules sits in shares under 10 dollars that swing 65% a year.

## Feedback of the head

**Verdict, 30 December 2026: useful negative.** Four cards, none tested, no year touched.

- *Good:* the chances rest on measured parts (names, turnover with a band, swing of books drawn by lot), the kind and the careful reading stand side by side, and the lead advised against his own cards. The sentence that a rule needs a TRUE ratio of about 1.0 to show 0.75 in twelve years is worth more than a test; it goes to all departments.
- *Weak:* the answer hangs on one assumption, that 40% of a published size is lost. It has two sources behind it, but was not varied in the main table. Several sources were read as excerpts only.
- *Where next:* not ranking US shares by price, liquid or thin. Something where the two sides of a trade are tied to each other, so that the swing is small by construction and a modest gain can be seen. That goes to `cross_asset` now.
- *Where not:* another list of inputs on the same prices.
