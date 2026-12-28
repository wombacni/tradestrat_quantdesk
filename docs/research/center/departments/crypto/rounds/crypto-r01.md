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
- **Caution:** even the fall of the whole score inside these years is not proven (t -1.1). Of about 70 slopes looked at, a handful pass t 2, which is what chance gives.

**Correction (head, 28 December 2026): the parts are on record for 2025 and 2026, and I had overlooked it.** The volume share alone stands in `results/coin_premia/result.json` (`us_share`: Sharpe 0.41, 5.8% a year, largest loss -21%, against 1.07, 12.9% and -11% for `America`), and `why_weaker.py` had printed the parts. Run again
unchanged ([output](../notes/crypto-r01_why_weaker.txt)), next five days, 2025 and 2026 together: volume share 0.005 (t 0.4), price gap 0.015 (t 1.4), both 0.012 (t 1.1). So **after 2024 it was the volume share that stopped ranking**, and the form the older years suggest did worse on the only later years there are.

## Why: four reasons checked, none explains it

| Reason | What it predicts | What the data say |
|---|---|---|
| Demand moved into American funds from January 2024 | a break at that date; Coinbase's share falls then | ranking 0.042 before, 0.019 after, t -1.1; the low of 2022 came earlier. Coinbase's volume against the Binance perpetual (median other coin) fell from 10.5% to 1.5% by mid 2023 and rose to 5.3% in 2024: the opposite timing |
| Market makers closed the gap | ranking falls when the gap narrows | the gap between coins did narrow, from 14 to 17 bp to 9 bp, but only from April 2024; the gap had stopped ranking in 2022, when it was widest. Months: correlation 0.1 |
| Coinbase's coins changed | newer coins rank worse | the reverse: coins there before April 2021 fell from 0.077 to -0.013, later ones 0.020 to 0.036. Strongest slope of all (t -2.9), one of about 70; no reason for it known |
| The gap was funding in disguise (perpetual against spot) | the part spot over perpetual carries it and dies | both halves of the gap are weak (t 1.7 and 2.2) and neither is clearly the one that died |

Past returns, volume jumps, funding, momentum and low volatility do not explain the score either (0.024 to 0.029 left of 0.036).

**Conclusion: `America` cannot honestly be refined.** "Volume share alone" is the only form the figures suggest, and it would be a setting picked on the years that show it, with no reason and no unread sample. In 2025 and 2026 it did worse than the unchanged rule.
Only days to come can judge: plan [`coin_america_forward`](../../../../next-level/prereg/coin_america_forward.md).

## What is unread

| Source | Could it decide? |
|---|---|
| Before April 2021 | No. 20 coins a day at Coinbase only from mid 2020 (32 dollar pairs by January 2021); Kraken had at most 9 liquid ones. Nine months could show a correlation of about 0.05 and would prove the past only |
| Other American venues | Gemini too thin with 364 days of history; Bitstamp closed to automated reading; Binance.US has files from 2019 with dead coins, but its terms are unread, a sample file was refused, and its years are known |
| Flows of the funds | No source open to automated reading. The scout's best excerpt: flows follow the price (0.54) and say nothing of the next five days (0.03) |
| Months to come | A rank correlation of 0.040 shows in one year, 0.020 in four, 0.012 (2025 and 2026) in about eleven |

**Terms of Coinbase and Gemini:** cleared by the owner on 28 December 2026: he read them himself; private use for research is allowed, raw data is never committed (`data/coin_exchanges.md`). For every other site the rule stands: terms first, and where use counts as consent, the owner decides.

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

## Conditions of the test (head, gate 1)

(a) The list of events comes from the spot pairs that ended in the archive; notices are then found for each, missing ones counted; the table is closed with its hash before a price of an event of 2025 or 2026 is opened.
(b) The claim is the lead over matched coins shorted on the same days; the plain short and the short against Bitcoin stand beside it. (c) The unit is the notice. (d) Funding, spread, squeezes and forced closing are in the headline.
(e) Events without a contract open to new positions at entry are out by rule, and counted. (f) One account rule fixed beforehand; twice the size as arithmetic. (g) Power for the lead over matched coins; if the read cannot decide, tell the head before the freeze.
(h) One form; the 13 events to 2024 serve the code path and the spread of outcomes.

## Plan of each screen

No screen in this round. The test has its own plan: `docs/research/next-level/prereg/cr_delisting_short.md`.

## Results

## Screen of 28 December 2026, evening: a market filter on `America` (owner's wish)

Card [`cr_america_market_filter`](../../../ideas/cr_america_market_filter.yaml), settings `config/research/cr_america_market_filter.yaml`, code `scripts/research/center/crypto/market_filter.py`. **Written before any figure.** The frozen forward plan and the paper book are not touched: this is a new rule.

**In plain words.** The book is long some coins and short others, in equal amounts. The owner's question: does it do better if it holds fewer longs while the market falls and fewer shorts while it rises?

**Rule.** The finished positions of `America` (one part, decided 00:00, filled 01:00 UTC, coin list of the read) are taken as they are. State from closes of 00:00 UTC, known at the decision. Falling: longs times m. Rising: shorts times m. Nothing else is changed: no new sizing, no slow trading of the filter; the filter's own trades pay fee and half-spread, funding follows the
position. EMA with weight 2/(n+1), started at the first close; Bitcoin from August 2017, so warm in 2021.

| State | Rising when |
|---|---|
| **A, the owner's** | EMA 20 above EMA 200 |
| B | close above EMA 200 |
| C | EMA 50 above EMA 200 |
| D | share of six pairs (10, 20, 50 against 100, 200) that say so; the cut moves in steps: longs times 1 - (1 - m) x share falling, shorts times 1 - (1 - m) x share rising |
| E | as A, on the mean coin of the universe instead of Bitcoin |

**Band around the slow EMA** (added by the owner the same evening, before any figure: the pair sometimes crossed slightly and turned back). Rising when fast / slow - 1 is above +b, falling when below -b. Inside the band either KEEP (the old state stays) or NEUTRAL (no filter, the book runs unchanged). The band, like the pair, was chosen by looking at Bitcoin's chart.

| State | Bands | Inside | Strength m | Forms |
|---|---|---|---|---|
| A | 0, 3, 4, 5% | KEEP and NEUTRAL (the same at 0) | 0.75, 0.5, 0.25, 0 | 28 |
| B, C, D, E | 0, 4% | KEEP | 0.5 | 8 |

**Main form: A, band 4%, KEEP, m = 0.5.** All 36 are shown and counted; the middle of the table is quoted beside the best.

**Compared with**
1. `America` unchanged.
2. `America` unchanged plus the bet the filter makes: each day the filter's net position less the parent's, held in the mean coin (equal parts of the universe), and once more in Bitcoin's perpetual. Book and bet trade as one position a coin; fees, spread and funding charged; also shown before costs, because a lead that exists only after costs is saved trading.
3. `America` smaller all the time, by the ratio of average gross size of filter to parent in that period (plain size only: its Sharpe ratio is the parent's by construction).
4. Half and half: `America` unchanged and the coin trend on record (on record at 5 bp only).

**The filter adds a market bet and with it risk:** deviation and largest loss in plain size stand first; then all is scaled to the parent's volatility of the period.

**What comparison 2 measures, by arithmetic and before any figure.** Filter = parent - (1 - m) x the cut side. Parent plus bet = parent - (1 - m) x the same money in the mean coin. The difference, before costs, is minus (1 - m) x what the cut coins make beyond the mean coin (in points; the Sharpe ratios can differ, as the two swing differently). So **the filter beats the plain bet only where the book's own choice of coins fails on the side
that is cut**: longs worse than the mean coin while the market falls, shorts better than it while the market rises. If the choice works, the filter must lose against comparison 2, and the simpler thing is the book with a trend bet beside it.

**Years.** April 2021 to 29 December 2024 first: complete, with its reading, written down. Then the same table for 2025 and 2026 under the title "seen data": the book's rising and falling months there are known, and the pair was found by looking at the chart. That part decides nothing, and nothing is chosen after it.

**Reading, first match counts.** Lead = difference of Sharpe ratios on the same days, 2021 to 2024, after 5 bp, with a 90% interval from 5,000 paired draws of blocks of 60 days on average, widened on made-up series until it holds in 90 of 100. "The bets" are the mean coin and Bitcoin of comparison 2.
- **NO USE:** the main form's lead over 1, or the middle lead over 1 of the 36, is zero or below.
- **BETTER** (a candidate to be watched on days to come, no proof): the intervals of the main form's leads over 1 and over both bets lie above zero; it leads both bets before costs too, and comparison 4; the middle of the 36 is ahead of 1 and of its own bets; at equal volatility the largest loss is no larger than the parent's; the lead over 1 in points stays above zero
  without the best market phase.
- **A TREND BET WITH ANOTHER NAME:** ahead of 1, but the lead over at least one bet is zero or below: the plain bet does as well. Whether even the bet helps is open if the interval over 1 holds zero, and is then said.
- **NOT DECIDED:** everything else.

**Printed with it:** changes of each state and the number of phases; the smallest lead visible at 80% power, from the deviation of the difference alone; points by phase for main form less 1 and less 2, and the result without the best one (phases shorter than 10 days join the one before); how many days and how far from the top or bottom the pair turned; Bitcoin alone since 2012 (`ext/crypto`, read before for trend rules):
how often the 28 days after a day in each state went that way; money a year, largest loss, turnover, 5, 10 and 25 bp; rising and falling months of the mean coin; the main form with the state a day later.
**All crossings** of EMA 20 and EMA 200 on Bitcoin since 2017, from Bitcoin alone: date; whether the pair turned back within 30 days; which of these each band (3, 4, 5%, KEEP) would have avoided; for the others, how many days later and at what distance in price the band saw the turn. Binance spot from March 2018 on, when its EMA 200 is warm; before that Bitstamp.

**The skeptic's attack on this plan** ([note](../notes/crypto-r01_skeptic_plan.md), "Market filter, plan") is worked in: the bet net of the parent's own position, costs apart, wider intervals, short phases joined, state E without a look ahead, comparison 4 in the reading. One change against his wording: a trend bet needs no proof of the lead over 1. He puts the smallest visible lead at about 1.2 Sharpe:
with a handful of phases only a very large effect could show, so NOT DECIDED or a trend bet is what to expect.

### Result of the market filter: NO USE

Run after the plan was final, 2021 to 2024 saved before the seen years were computed. Outputs: [`2021 to 2024`](../notes/crypto-r01_market_filter_2021_24.txt), [`seen 2025 and 2026`](../notes/crypto-r01_market_filter_seen_2025_26.txt), [recomputation](../notes/crypto-r01_market_filter_check.txt).

| After 5 bp | A year | Deviation | Sharpe | **Largest loss** | Seen 2025-26: a year, Sharpe, largest loss |
|---|---|---|---|---|---|
| `America` unchanged | 20.2% | 11.9% | **1.69** | **-9.4%** | 12.9%, 1.07, -10.6% |
| **Main form** (EMA 20/200, 4% band, KEEP, half) | **24.4%** | 18.5% | **1.32** | **-21.9%** | 12.2%, 0.57, -16.6% |
| Unchanged plus the same bet in the mean coin | 29.6% | 20.7% | 1.43 | -18.9% | 10.1%, 0.44, -14.3% |
| Unchanged plus the same bet in Bitcoin | 29.5% | 16.5% | 1.79 | -14.3% | 17.7%, 1.01, -16.3% |
| Held smaller, same average size | 15.2% | 9.0% | 1.69 | -7.0% | 9.7%, 1.07, -7.9% |
| Half `America`, half coin trend | 16.1% | 9.4% | 1.71 | -10.2% | 11.9%, 1.35 |
| Middle of the 36 forms | 21.0% | 18.5% | 1.05 | -26.1% | Sharpe 0.50 |
| Best of the 36 (4% KEEP, three quarters) | 22.3% | 13.3% | 1.68 | -11.0% | (best there: 3% NEUTRAL, three quarters, 0.98) |

- **None of the 36 forms has a better Sharpe ratio than the unchanged book, in either period.** The stronger the cut, the worse: at m = 0 the largest loss is over 50%.
- Lead of the main form over 1: -0.37 (-1.75 to 0.95); over the bet in the mean coin -0.11 (-0.38 to 0.18), in Bitcoin -0.47 (-1.24 to 0.24). **That the filter does harm is not proven either:** the smallest visible lead is 1.3.
- **Why.** The book had no market position, so there was no market risk to take away. Cutting one side creates a position of 0.2 of the money, and it cuts coins that were chosen well: on the money cut they beat the mean coin by 6.2 points a year before costs.
- **Phases:** five in 2021 to 2024. February 2023 to December 2024 brought 14.9 of the 16.0 points of extra money; without it 1.1 are left.
- **Falling months** of the mean coin: 1.4 points a month with the filter, 1.7 without. **Rising:** 2.7 against 1.7.
- **The band does what the owner expected of it.** 29 crossings since 2017, 11 turned back within 30 days; bands of 3, 4, 5% avoided 8, 10, 10 of them and saw the real turns a median 5, 6, 8 days later. It lifts the filter from 1.17 to 1.32, not above the unchanged book. The pair itself turned late: with the 4% band Bitcoin was 24 to 53% away from its top or bottom when the state changed (seven changes, 2021 to 2026).
- **Bitcoin alone since 2012:** 61% of the 28-day spans after a rising state were positive, 47% after a falling one were negative (all days: 56% positive on the state's side). It says something about rises, little about falls. Read before for trend rules.
- At 25 bp a side the filter leads by 0.08: saved trading, not skill.
- **What serves the wish better:** the coin trend beside the book. Half and half had the largest loss of the unchanged book and in 2025-26 a Sharpe ratio of 1.35. This is on record since `coin_premia` and was put together after both had been read.

**Recomputed** by `rc-checker` with own code from the plan: main form and both bets agree in every figure, daily correlation 1.000000. Not checked by him: other forms, intervals, crossings.

## Card of 28 December 2026: `cr_fall_goes_on`

The hint below became a card: [`cr_fall_goes_on`](../../../ideas/cr_fall_goes_on.yaml), figures in [`crypto-r01_fall_card.txt`](../notes/crypto-r01_fall_card.txt) (`fall_card.py`). Returns were used only for cells the skeptic had already seen. On the way a fault: one case, the largest loss of all (-60%, second life of the symbol BNX), was missing from the skeptic's forced-closing figures and from my first
run, because its name did not match the 5-minute table; it is in now.

**Approved as a test** (head, 28 December 2026). Plan: [`cr_fall_goes_on`](../../../../next-level/prereg/cr_fall_goes_on.md). Two corrections to the card: with the stop at 20% and the five sold with it the seen cell gives 8.2 and 4.8%, not 8.7 and 5.2; and "35 or 12% a year" counted one setting only, the average of the 18 gives 19 or 6% on the same size. A third to the delisting section above:
"more than 30% in two days" was a logarithm, 26% in ordinary per cent.
The checker's readings of the plan ([note](../notes/crypto-r01_fall_readings.md)) are answered in its section 9. He also found that the table called depth holds an imbalance and no dollars, that the archive has holes in February and April 2022, and that funding files end with November 2026.

## Result of `cr_fall_goes_on`: stopped in development

**+7.0% a year after costs from 2022 to 2024, largest loss -10.1%; 2024 alone -4.7%, and that condition ended the test.** Six of seven conditions held. Three collapses of 2022 carry the gain; without them 1.7% a year is left. It refutes the size first seen, not half of it.
Everything on the result page: [`cr_fall_goes_on`](../../../../next-level/results/cr_fall_goes_on/RESULT.md). Recomputed by the checker: all 1,684 entries the same. The skeptic found no fault and put the leak on the page. 2020, 2021, 2025 and 2026 were not opened.

## The skeptic

Full note: [`crypto-r01_skeptic_plan.md`](../notes/crypto-r01_skeptic_plan.md).

**Delisting short: not put forward for the freeze.** Coins that lost more than 30% in two days without any notice went on trailing their five nearest coins by 5.4% in four days (2022 to 2024, error 1.9, five collapses left out; 9.3% with them). Seven of the 12 known events had fallen that much, and their matches 21 points less. The lead over
matched coins would therefore show the fall and not the notice. Against equally deep falls the read sees 11% at 80% power; the vendor's figure leaves about 10% if it holds in full (found in about 70 of 100 cases) and 2% if half of it does (11 of 100). New notices alone need ten years or more to show 5% (twenty and more with the yardstick's own error). My first planning figure of 5.5% overlooked this.
Also on the way: Binance closes the perpetual mostly four to seven days after the notice, so 55 coins in 18 notices could be held for 3.9 days on average, not six; for 81 of 88 coins a tag or a vote had made the risk public weeks before; the vendor's sample is largely the same notices.

**Forward plan of `America`:** three faults mended (branches of the second form, missing data, one pinned function for the ranking), and one found by myself while mending: 12 to 27% of the universe never had a pair at Coinbase, so the first limit for missing candles would have blocked every look. A second reading asked for four more repairs (one data rule, checked by the program before any figure; one program for ranking and money; a fixed list of perpetuals; a guard against early looks); all are in.

## The recomputation

`rc-checker`, own code: the market filter's main form and both bets ([check](../notes/crypto-r01_market_filter_check.txt)) and step 1 of `cr_fall_goes_on` ([check](../notes/crypto-r01_falls_check.txt)) agree in every figure. The figures of `coin_premia` to 2024 were reproduced twice, and 2,771 stored candles of December 2024 equal a new download exactly.

## What the next round should do

**What this round leaves**

| Question | Answer |
|---|---|
| Can `America` be refined? | No. Forward plan `coin_america_forward`, first look after 31 December 2027 |
| Does a market filter help it? | No, none of 36 forms |
| Short after a delisting notice | Not decidable; rejected before a locked price was opened |
| Size of the coin trend fixed at entry | Rejected, not decidable |
| Short after a deep fall | Stopped in development |

**Not again:** a filter on 2022 to 2024 for deep falls; `America` in any new form on days to 2026; the delisting short. Nine falls after such notices, seen after the result, lost 4.9 points in 2024: that speaks against it as well.

**Where to look next, in my order**
1. **The coin trend, the one thing that held.** The charter's question is open: when does it pay and when does it stop? It earns by letting shorts and longs run for weeks. This round's short holds were hit by rebounds: a quarter of the entries were stopped.
2. **Buyers of the dip are visible in the positions** (accounts long to short double within two days, open interest falls after). As a state for the trend's own short side this is unread; it needs a reason for the sign and a card that counts this round's looks.
3. Coins of 2025 and 2026 were not opened for deep falls and stay closed for them.

**For the way of working:** ask for years and for single cases before a first sight becomes a card. The first sight here counted days twice, left out notices and was not shown by year. Second: whoever tries out power on real outcomes must centre them within each year, or he sees the result.

## Feedback of the head

29 December 2026. **Outcome: `useful_negative`.** Five questions about coins, five answers, no new strategy. Each no is worth having: the owner knows that `America` is not to be refined, that a market filter makes it riskier, and that falls of small coins do not pay outside of a few collapses.

- **Good.** "No" in the first sentence where a yes was hoped for. The skeptic's placebo turned the delisting idea into the right question before a locked year was opened. The team put the case that hurt its own idea (BNX, -60%) into the figures, reported its leak at once, and wrote the condition on 2024 before anybody knew it. The market filter was answered with the comparison that matters to the owner:
  the same bet beside the book.
- **Weak.** The first sight of the fall was believed too long: it counted days twice, left out the falls after notices and had never been cut by year. One table of years and single cases on the card would have saved half of the evening. Two access rules were broken early on (Gemini, crypto.news); later they were kept.
- **Kept as lessons 41 and 42.** Years and single cases before a first sight becomes a card. Whoever measures power on real outcomes centres them within each year.
- **Where next.** The coin trend, the one thing that held: when does it pay, and can its state be seen in time? Its months of 2025 and 2026 are read; what can judge is other exchanges' older coins and the days to come. A new idea first, if there is one with many bets and a payer; the trend second.
- **Where not.** Filters on falls, notices or stops on 2022 to 2024. Any new form of `America` before 2028.
