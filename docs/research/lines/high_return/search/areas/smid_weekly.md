# Area `smid_weekly`: weekly rules on US small and mid caps, and breadth gates

State: 27 Dec 2026, one agent. 16 ideas, 44 variants, 115 rows in `scripts/research/search/smid_weekly/trials.csv` (57 screen rows, of which 13 repeat a
run after a mistake of mine; 56 checks; 2 void notes). **No candidate.** Everything is **screened, in-sample**; nothing after 31 December 2021 was loaded.
The plan, fixed before any figure, is at the end. Picks do not change when later days are cut away (`check_ahead.py`, all 24 score variants; not run for SW15 and SW16).

## What I learned about this area (read first)

1. **A one-week holding time cannot pay for itself in these stocks.** Such a book turns over about 40 times a year and pays 14 points a year at the desk's cost, about 7 at the
   measured spreads. The best weekly signal here earned 3.7 points before cost (t 1.2). Holding four weeks in tranches costs 1 to 4 points.
2. **The published short-horizon effects are not there before cost either:** industry lead of large firms, unusual volume, 52-week high, industry momentum over one
   and four weeks, strength on the worst days. Industry momentum over four weeks has the wrong sign (-4.4 points before cost), as in `x_rs_short_map` (same stocks, same years).
3. **The owner's idea, strong on the market's worst days:** the plain form buys calm stocks (beta 0.71) and trails by 4.7 points; after beta +1.0 before cost, -1.3 after.
4. **One thing seen with hindsight:** the best fifth by 12-1 momentum among Russell 2000 members *outside* the S&P 1500 made 8.1 points a year more than that list after cost (t 1.7),
   above it in all five years. In the S&P 600 and 400 there is nothing, and the 40 strongest names fail. Not a candidate (see SW14).
5. **The breadth washout `IN42` does not hold before 1999.** On 49 published industries it gives +1.5 points (t 2.3) from 1999 to 2021, the years in which it was found, but -0.5 (t -1.0)
   from 1927 to 1998, and -1.2 (t -2.7) from 1950 to 1974. Counting single stocks instead of sectors adds nothing measurable.
6. **Five years see little.** The smallest effect a stock rule had to have was 3.5 to 17 points a year, mostly 5 to 10. Published long-only effects are 1 to 3. So "dropped"
   means "no sign of a usable gain", not "shown to be zero".

## Table

Stock rules: a year, after cost, against the equal weight of the same eligible stocks (about 1,350 to 1,500 names; no cost charged to it); mean of the five weekdays. "Detectable" = 2.8 standard errors.
At double cost subtract the cost column again. Lists: before cost, against the same list; "R" = Russell 2000 outside the S&P 1500.

| Id | Rule | Status | Before cost | Cost | After cost (t) | Detectable | Turnover, names | S&P 400 / 600 / R |
|---|---|---|---|---|---|---|---|---|
| **SW14 c** | 12-1 winners alone (best third), 4 weeks | **interesting only in R, hindsight** | +3.2 | 1.1 | +2.1 (0.7) | 8.2 | 3x, 438 | -0.8 / -0.1 / +6.9 |
| SW14 a | the same, even path | dropped | +3.7 | 1.3 | +2.5 (0.8) | 9.1 | 4x, 219 | +1.9 / -4.6 / +11.0 |
| SW14 b | 6-month winners, even path | dropped | +4.2 | 1.7 | +2.5 (0.8) | 8.6 | 5x, 220 | -0.8 / +0.7 / +9.8 |
| SW11 a | Residual momentum, 13 weeks | not proven | +3.0 | 2.1 | +0.8 (0.4) | 6.4 | 6x, 269 | +2.4 / +2.8 / +5.0 |
| SW11 b | 4 weeks | dropped | 0.0 | 3.6 | -3.6 (-1.9) | 5.4 | 10x, 270 | +0.5 / -0.2 / +0.4 |
| SW11 c | 26 weeks | not proven | +2.8 | 1.6 | +1.2 (0.5) | 7.7 | 5x, 266 | -0.7 / +2.1 / +6.5 |
| SW07 a | Industry momentum, 4 weeks, held 4 | dropped, wrong sign | -4.4 | 3.6 | -8.0 (-3.3) | 6.7 | 10x, 259 | -6.9 / -2.1 / -2.7 |
| SW07 b | 26 weeks, held 4 | dropped | +2.6 | 1.6 | +1.0 (0.3) | 8.9 | 5x, 258 | -5.4 / +1.4 / +7.4 |
| SW07 c | 1 week, held 1 | dropped | -1.6 | 13.8 | -15.5 (-4.5) | 9.7 | 40x, 259 | -0.6 / -0.2 / -2.2 |
| SW06 a | Large firms' week leads small peers, 1 week | dropped | +1.6 | 14.1 | -12.5 (-3.1) | 11.5 | 41x, 193 | -0.8 / 0.0 / +2.9 |
| SW06 b | held 4 weeks | dropped | -1.1 | 3.6 | -4.7 (-2.4) | 5.5 | 11x, 193 | -1.3 / -2.4 / -0.3 |
| SW06 c | less the stock's own week, 1 week | dropped, cost | +3.7 | 13.8 | -10.1 (-3.2) | 8.8 | 40x, 193 | +1.7 / +2.4 / +7.2 |
| SW08 a | Last week's losers in the industry, 1 week | dropped, cost | +2.9 | 13.7 | -10.8 (-4.8) | 6.4 | 40x, 237 | +3.2 / +3.4 / +2.2 |
| SW08 b | 4-week losers, 4 weeks | dropped | +0.4 | 3.5 | -3.1 (-1.8) | 4.9 | 10x, 237 | +1.3 / +1.7 / -0.4 |
| SW08 c | a on heavy volume | dropped | -1.7 | 16.6 | -18.3 (-3.0) | 17.3 | 48x, 41 | -5.7 / +8.3 / -5.7 |
| SW12 a | Return on the ten worst market days of 63 | dropped | -3.0 | 1.8 | -4.7 (-1.3) | 10.2 | 5x, 273 | -3.5 / -2.1 / -3.2 |
| SW12 b | the same after beta | dropped | +1.0 | 2.2 | -1.3 (-0.7) | 5.5 | 7x, 271 | -2.3 / +2.2 / +1.1 |
| SW12 c | b less the other days | dropped | -0.6 | 2.3 | -2.9 (-1.6) | 5.2 | 7x, 271 | -1.7 / +1.4 / -2.3 |
| SW09 a | Near the 52-week high, 4 weeks | dropped | -1.1 | 2.1 | -3.2 (-0.8) | 10.6 | 6x, 265 | -3.7 / -4.4 / +4.1 |
| SW09 b | New high in the last week | dropped | -1.1 | 3.3 | -4.4 (-1.1) | 11.2 | 10x, 172 | -8.3 / -4.7 / +5.9 |
| SW09 c | a within industry | dropped | -0.5 | 1.6 | -2.0 (-0.7) | 8.6 | 5x, 253 | -2.2 / -2.7 / +3.3 |
| SW13 a | A week of unusual volume, 4 weeks | dropped | -1.1 | 3.7 | -4.9 (-3.9) | 3.5 | 11x, 271 | +0.9 / -1.6 / -1.6 |
| SW13 b | the same with a quiet price | dropped | -1.1 | 4.1 | -5.3 (-3.2) | 4.6 | 12x, 108 | 0.0 / -1.2 / -2.7 |
| SW13 c | yesterday's volume in the top tenth of 50 days | dropped | -0.7 | 4.2 | -4.9 (-3.8) | 3.7 | 12x, 166 | -0.1 / -2.0 / +0.7 |
| SW15 | Ridge on 15 scores, cost inside the choice, July 2018 on | dropped | -2.5 | 4.2 | -6.7 (-1.0) | 18.4 | 13x, 100 | not split |
| SW16 | Same weekday's best fifth, one session | dropped | +1.3 bp a day (t 0.9) | about 30 bp | - | - | daily | not split |

Universe over the same years: 14.0% a year from February 2017, largest loss -44%; IWM 12.1%. Every book fell 38% to 69%. **Low cost** (75th percentile of the
measured spreads, 6 to 11 bp a side): best SW14 b +3.3 (t 1.1); no weekly rule above zero (SW06 c -3.2, SW08 a -4.0).

After cost by year against the universe, best variant of each family (2016 is a part year; it is empty where the look-back is a year):

| | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | Without 2020 |
|---|---|---|---|---|---|---|---|
| SW14 a / b | | +1 / +1 | +2 / +7 | -2 / -4 | +7 / +5 | +5 / +3 | +1.3 / +1.8 |
| SW11 a / c | | +3 / +2 | +5 / +5 | -4 / -5 | 0 / -3 | 0 / +6 | +0.9 / +2.3 |
| SW07 b | -11 | -1 | 0 | +2 | +6 | +3 | -0.1 |
| SW12 b | | 0 | -1 | -3 | +1 | -3 | -1.9 |
| SW09 c | | +2 | +6 | -2 | -12 | -4 | +0.5 |
| SW08 b | -5 | -4 | -5 | -1 | +3 | -8 | -4.5 |
| SW06 b | -5 | -10 | -1 | -1 | -7 | -4 | -4.2 |
| SW13 a | -5 | -3 | -5 | -4 | -7 | -5 | -4.4 |

Breadth and calendar rules: lag 1, 5 bp a side, idle money in T-bills. "Gain" = a year, over the same fund at the same average share invested.

| Id | Rule | Status | Years | In | Gain (t) | Detectable | Remark |
|---|---|---|---|---|---|---|---|
| SW01 a | At most 11% of small and mid stocks over their 10-day mean, uptrend, IWM 3 days | cannot be judged | 2016-21 | 1% | -0.2 (-0.6) | 1.2 | 7 signal days |
| SW01 b | at most 20% | interesting, not proven | 2016-21 | 3% | +2.1 (1.9) | 3.1 | 35 signal days, 19 entries; 40 bp a day held against 6 |
| SW01 c | a, looked at weekly | dropped | 2016-21 | 2% | -0.3 (-0.2) | 3.3 | weekdays -1.7 to +1.4: a weekly look misses it |
| SW02 a, b | Zweig thrust, IWM 21 or 63 sessions | cannot be judged | 2016-21 | 4%, 13% | +0.4 (0.4), +1.6 (0.8) | 3.3, 5.6 | three thrusts |
| SW02 c | 200-day mean or thrust | dropped | 2016-21 | 83% | -1.2 (-0.2) | 15.6 | loss -23% against -41%, return 11.4% against 13.9% |
| SW03 a | IWM out under the 200-day mean (plain) | known, comparison | 2016-21 | 79% | -2.9 (-0.5) | 15.8 | loss -30% against -41% |
| SW03 b, c | out when under 40% of stocks are over their 200-day mean; both | dropped | 2016-21 | 89% | -2.7, -2.9 (-0.5, -0.6) | 14.4 | loss -29%; no better than plain; five entries |
| SW04 a | `IN42` rule on 49 industries, market held | **`IN42` not confirmed** | 1927-98 | 6% | -0.5 (-1.0) | 1.5 | 1927-49 +1.0 (1.1), 1950-74 -1.2 (-2.7), 1975-98 -1.5 (-1.2), 1999-2021 +1.5 (2.3) |
| SW04 b | the same, small companies held | dropped | 1927-98 | 6% | -1.8 (-2.7) | 1.8 | wrong sign |
| SW04 c | `IN42` on S&P 500 members (survivor bias), SPY | same sample as `IN42` | 2000-21 | 2% | +0.7 (1.9) | 1.0 | 98 signal days; 22 bp a day held against 3 |
| SW05 a, c | Equity put/call in its top tenth: hold IWM, SPY a week | dropped | 2004-19 | 11% | +1.7 (1.3), +1.3 (1.2) | 3.6, 2.8 | alpha t 0.3, -0.2; no live feed |
| SW05 b | in its bottom tenth: out of IWM | dropped | 2004-19 | 88% | -0.1 (-0.1) | 2.6 | |
| SW10 a | Turn of the month, IWM | dropped | 2000-21 | 19% | -1.2 (-0.6) | 5.6 | 4.6 bp a day in the window, 4.5 outside |
| SW10 b | IWM less SPY | dropped, wrong sign | 2000-21 | 19% | -2.7 (-2.6) | 2.9 | small companies lag at the turn of the month; about half of it is cost |
| SW10 c | Smallest fifth, published | history only | 1927-99 | 18% | +6.5 (6.3) | 2.9 | 21 to 27 bp a day in the window; 2000-21 +0.2 (0.1): gone |

## Entries

### SW14: winners, plain and with an even path (N15)            status: dropped as planned; one list interesting, not proven
- Group: momentum. Thesis: news that comes in small steps is underrated, so even winners go on; holders of jumpy winners pay.
- Evidence: Da, Gurun, Warachka 2014; Hong, Lim, Stein 2000 (both from memory). Desk: `US06` (40 names, monthly), `x_rs_smid_map`.
- Screen: an even path adds 0.4 points to plain winners. Nothing in the S&P 400 and 600.
- **Seen afterwards: Russell 2000 members outside the S&P 1500** (about 475 stocks, best fifth = 95, dead names in): 22.0% a year against 14.5% for the list and 12.1% for
  IWM; +8.1 points after cost (t 1.7, detectable 13.6), +6.7 at double cost, loss -43% against -45%. Years +5, +6, +8, +10, +10; without 2020 +7.5.
  Weekdays +7.9 to +8.4. Within industries +6.9 (1.5), without health care +8.1 (1.6), strict delisting table +7.9 (1.6).
- For it: 24 neighbours (four windows, two skips, three shares) all above zero, +3.4 to +13.9, median +9.1, t median 2.0. On the S&P 600 the same 24 have a median of +1.1, on the S&P 400 -0.9.
- **Against it:** (1) hindsight: one of 72 list readings, where the best worthless one reaches t 2.3 in the middle case and 3.2 in one of twenty (best seen: 3.2, before cost). (2) After market, size, the list
  itself and its calm stocks the alpha is +3.6 (t 0.7), with the S&P 400 and 600 winners added +5.2 (1.6). (3) **The 40 strongest names lost 1.5 points to the list**, and the first stock
  pass found +2.4 (t 0.4) with 40 names a month (`US06` b, R): the gain sits in the broad group. (4) Published small winners less all small: 2000-2009 +0.8 to +4.0, 2010-2016 +1.7, 2017-2021
  +3.4 to +5.1 before cost (t at most 1.4): these five years were kind to it.
- Reading: ordinary small-company momentum in a good stretch, perhaps stronger where the S&P profit screen keeps companies out. A fair forward figure is 1 to 3 points before cost.
- The owner's week, if it were ever used: 40 names drawn from the best fifth, ten renewed a week, about 7 orders a week at the close, turnover 4.2. Which 40 one draws decides: +3.4 to +13.8 points
  (5% to 95% of 60 draws, middle +8.6). Median price USD 29: whole shares leave 3% idle at USD 25,000 and 8% at 10,000. Median dollar volume USD 15M, a tenth below 4.4M.
- Verdict: no candidate. Next step: only a pre-registered read of 2022 on, on this list with the best fifth, the S&P 600 as the control. It would see about 13 points a year: it cannot confirm 3.

### SW12: strength on the market's worst days            status: dropped
- The owner's relative strength, only on falling days. Different from the two maps: they measure strength over all days of a window, none has a cell for falling days (test lists read).
- a is low volatility in costume (beta 0.71, alpha -0.3, t -0.1). b takes the beta out: +1.0 before cost (t 0.5). c, strong only when the market falls: -0.6. Holding up in falls says nothing about the next month.

### SW11: residual momentum (one to six months)            status: not proven
- Before cost +3.0 (t 1.3) at 13 weeks and +2.8 (1.0) at 26, nothing at 4. It is steadier than plain winners (detectable 6.4 against 8.2), as published, but not better. In line with S3 of the smid map (+2.1 in half a year,
  not confirmed; same stocks and years, so no second proof). At double cost -1.3 and -0.3.

### SW08, SW06, SW16, SW13: one-week and event-like rules            status: dropped
- **SW08** Reversal within industries (price from USD 10, one day skipped by the lag): +2.9 before cost (t 1.2), about 6 bp a week against 27 bp of cost. Heavy volume does not help (41 names, detectable 17).
- **SW06** Followers in industries whose large firms rose: +3.7 before cost (t 1.2), 7 bp a week. Hou 2007 (from memory) found it in years when small companies were slower. Close cousin of SW08.
- **SW13** The high-volume premium (Gervais, Kaniel, Mingelgrin 2001, from memory) has the wrong sign; this one was measured well (detectable 3.5).
- **SW16** Same weekday: 1.3 bp a session.

### SW07, SW09: industry momentum, 52-week high            status: dropped
- Strongest industries of the last four weeks fall back: -4.4 before cost (t -1.9; S&P 400 -6.9, t -3.4). Same stocks and years as `x_rs_short_map`, so the same observation twice. Buying the weakest was not tested.
- Nearness to the high is calm stocks (beta 0.76) and lost 16 points in 2020; after beta 0.5 (t 0.1).

### SW15: learner with the cost in the choice (N17)            status: dropped
- The plan ran it only if the scores left something to combine; they hardly did, it was run once for completeness. 3.5 years, detectable 18: the design cannot find a modest edge. It lost 6.7 points, below zero in all four years.

### SW01, SW04: breadth washout (N19, N23)            status: SW01 not proven; `IN42` weakened
- The stock form with the sector threshold fires on 7 days in five years. At 20% it gives 40 bp a day held (t 1.9) on 19 entries. The rule needs a daily look; looked at once a week it is gone.
- The long test: published industries (value weighted), market of all listed stocks. From 1950 to 1998 a broad washout in an uptrend was followed by less than usual (1927 to 1949: by more, t 1.1). One caution: old daily index returns
  carry stale prices, which makes falls go on for a day; lag 1 removes a part of that, not all. So this does not refute `IN42` for today, but it takes away any claim that the cause is lasting.
- For the lead: `IN42` should be described as a dip effect of the years since 1999. S&P 500 members (98 signal days, same years) agree with it but are no independent proof.

### SW02, SW03, SW05, SW10: thrusts, second key, put/call, turn of the month            status: dropped or not to be judged
- Three thrusts and five exits cannot carry a verdict. The share of stocks over their 200-day mean gives the same exit as the index's own mean.
- The turn of the month was worth 6.5 points a year in the smallest companies up to 1999 (before their real cost) and nothing since.

## What these five years cannot judge

Thrusts (3 events), washouts at 11% (7 days), any trend or breadth gate (detectable gain 14 to 16 points), the learner (18), heavy-volume reversal (17), and every momentum form (6 to 11 against a likely 1 to 3).
Judged well enough to stop: unusual volume, one-week rules (cost), four-week industry momentum.

## Mistakes made here, and limits

- First run of SW04 c used a table with foreign holidays in it: 63 instead of 98 signal days. First range over weekdays of SW01 to SW05 was taken over the wrong period. Both are marked void in `trials.csv` and were run again.
- R figures were looked at after the main screen. The list before September 2019 is reconstructed (92% to 99% right). The five days on which the panel marks almost everything as doubtful were used.
- The equal weight pays no cost here. Averaging tranches ignores drift between them.

## For the next agent

Do not add more one-week stock rules on daily closes: the cost needs 27 bp a week and the best had 7. If small companies are wanted, the only open question is momentum outside the S&P 1500, and only locked years can speak on it.

## Plan, fixed before any figure (27 Dec 2026)

**Universe.** Members of the S&P 400, S&P 600 and Russell 2000 lists that were public on the day (`us_panel`, dead names included), price from USD 5, median dollar
volume of 63 sessions from USD 3M, one share class per company, not `suspect` on the signal day or the fill day. On the five days on which the panel marks
almost the whole market (12 Aug 2019, 9, 12, 16, 18 March 2020) the flag is ignored: it is a known fault of the flag. Signals from the first day the
look-back allows (2016 or January 2017), last return 31 December 2021. Nothing later is loaded.

**Timing.** Signal on the close of day t, filled at the close of t+1 (lag 1). One decision a week. Rules held four weeks run in four tranches, one renewed a week.
The headline is the mean over the five possible weekdays (Monday to Friday fills), with the best and the worst weekday beside it, so no weekday is chosen.

**Book of a stock rule.** Long the best fifth of the score, equal weight. For survivors only: the best 40 names, as the owner could hold them.
**Costs** a side: 5 bp from USD 100M a day, 15 bp from USD 15M, 20 bp below; double beside; gross and the break-even beside.
**Against** the equal weight of all eligible stocks, run through the same machine without cost (same bounce of closing prices), and against IWM.
**t** by a month-block bootstrap (the larger error of 1-month and 3-month blocks). **Smallest detectable effect** = 2.8 standard errors (80% power, 5% two-sided).
A stock rule goes on only with t over 2 against the universe after cost, above zero in four of five years and without 2020.

**Breadth and calendar rules** (`breadth_gates` ideas are included):

| Id | Map | Rule | Variants |
|---|---|---|---|
| SW01 | N19 | Washout: few stocks above their 10-day mean while the equal weight of the universe is above its 200-day mean; hold the universe (IWM) | a: 11% or fewer above (the stock form of 8 of 9), checked daily, held 3 days, lag 1; b: 20% or fewer; c: weekly: washed (11%) on any of the last 5 days, held the next 5 sessions |
| SW02 | N19 | Zweig thrust: 10-day mean of the share of advancing stocks goes from under 40% to over 61.5% within 10 days; hold IWM | a: 21 sessions; b: 63 sessions; c: weekly gate: in IWM if above the 200-day mean or within 63 sessions of a thrust |
| SW03 | N22 | Share of stocks above their own 200-day mean as second key to the trend filter, weekly, IWM or T-bills | a: out if the index is under its 200-day mean (plain, the comparison); b: out if the share is under 40%; c: out only if both |
| SW04 | N23 | The IN42 rule on published industries before the sector funds existed: at least 8/9 of 49 industries under their 10-day mean, market above its 200-day mean, 3 days, lag 1 | a: market held, 1927 to 1998; b: small companies held (smallest two size fifths), 1927 to 1998; c: S&P 500 members instead of industries, 2000 to 2021 (survivor bias stated), SPY held |
| SW05 | N20 | Equity put/call ratio, 2003 to 2019, weekly, held 5 sessions | a: 5-day mean in the top tenth of its year: hold IWM; b: in the bottom tenth: out of IWM; c: a with SPY |
| SW10 | - | Turn of the month in small caps: last session and first three | a: IWM 2000 to 2021; b: IWM less SPY; c: smallest size fifth, published, 1927 to 1999, less the other days |

**Stock rules**

| Id | Map | Score (best fifth bought) | Variants |
|---|---|---|---|
| SW06 | N14 | Last week's return of the large firms (Russell 1000, top half by dollar volume) of the same industry, at least 5 such firms | a: held 1 week; b: held 4 weeks; c: that return less the stock's own (small firms that have not followed), 1 week |
| SW13 | N13 | Unusual volume: week's volume against the 50 sessions before | a: held 4 weeks; b: the same among stocks whose week's return was in the middle 40%; c: yesterday's volume the highest tenth of its last 50 days (paper's daily form; all such stocks bought) |
| SW14 | N15 | Smooth winners: best third by past return, of these the half with the most even path (sign of days) | a: 12-1 months; b: 6 months less a week; c: 12-1 best third alone (the plain comparison) |
| SW08 | - | Losers against their industry (US industry groups with 5 or more eligible stocks) | a: last week, held 1 week; b: last 4 weeks, held 4 weeks; c: a, only with the week's volume over 1.5 times usual. Price from USD 10 in all three |
| SW09 | - | Nearness to the 252-day high | a: held 4 weeks; b: new high in the last week, all bought, 4 weeks; c: a within industry |
| SW07 | - | Past return of the stock's industry (small and mid stocks) | a: 4 weeks, held 4; b: 26 weeks, held 4; c: 1 week, held 1 |
| SW11 | - | Residual momentum: return left after market and industry (betas from 252 days), last week skipped, over its own volatility, held 4 weeks | a: 13 weeks; b: 4 weeks; c: 26 weeks |
| SW12 | - | Strength on the ten worst market days of the last 63 | a: plain return on those days (expected: low beta in costume); b: after the stock's beta; c: b less the same on the other days (strong only when it falls) |
| SW16 | N16 | Same weekday's mean return over the past 52 weeks, held that one session | a: gross figure in bp a day against the cost |
| SW15 | N17 | Learner that chooses holdings with the cost inside | run last, one form, only if the scores above show anything to combine |

How SW12 differs from the maps: `x_rs_smid_map` and `x_rs_short_map` measured strength over all days of a window, against sector and market; no cell of theirs
looks at the market's falling days alone (their test lists were read). N18 (reversal without a filing) is not repeated: `ev03`, `IS06`.

---

# Second pass: small-company momentum on published long history

27 Dec 2026, second agent. Question: does `SW14 c` (12-1 winners among Russell 2000 members outside the S&P 1500, +8.1 points a year, t 1.7, 2017 to 2021) hold on data it was not found on?
Plan, costs and the rule for the verdict were fixed first (`p2_plan.yaml`). 131 new rows in `trials.csv`, marked `P2` (127 with figures on returns, 3 without, 1 void). Nothing after 31 December 2021 was
used. Points a year = mean monthly difference x 12, arithmetic. **Verdict: no pre-registered test.**

## In plain words

1. **Small winners did beat other small companies for ninety years, and by less and less.** Second-smallest fifth, where these names sit: +6.6 points a year from 1963 to 1993 (t 5.3), +3.6 to 2009 (t 1.3),
   +2.9 from 2010 to 2021 (t 1.4), and only +1.7 (t 0.9) from 2010 to 2016, before the years in which the desk found it.
2. **After costs about one point is left,** and nothing at double cost. In the decades when the effect was large, trading ate it.
3. **It is somewhat stronger in small than in large companies, but that is not proven for the size he would trade:** +1.6 points (t 1.7) over 1963 to 2021. It is clear only for the smallest fifth
   (+3.5, t 3.2), where costs take more than all of the gain.
4. **It is not a micro-cap trap.** Equal and value weights agree, and only 16% of the SW14 c names are in the smallest fifth. He could trade them without moving the price. The gain is too small, not too hard to reach.
5. **It does not serve the wish "return of holding with clearly less fall".** From 2010 on small winners returned 16.5% a year after costs with a loss of -50%; the plain market 15.3% with -34%.
   The market filter made it worse in these years (13.8%, -51%).
6. **Abroad it depends on the place:** strong in Europe (+8.3, t 4.4, 2010 to 2021) and Asia-Pacific (+11.9, t 4.5), weak in Japan (+2.0, t 0.9) and North America (+2.3, t 1.2).

## 1. What the published data holds

| Set | Sort | From | Companies in fifth 2, and in its winners (June 2021) | Mean size of fifth 2, June 2021 |
|---|---|---|---|---|
| `ext/french`, US | 5 x 5 by market value and return of months 12 to 2, value and equal weights, monthly; daily file formed daily | Jan 1927 | 574, 139 | USD 1.9 bn (fifth 1: 0.3 bn) |
| North America | the same (monthly); daily file by days 250 to 20 | Nov 1990 | 611, 178 | 2.9 bn |
| Europe | | Nov 1990 | 613, 194 | 1.1 bn |
| Japan | | Nov 1990 | 601, 98 | 0.4 bn |
| Asia-Pacific without Japan | | Nov 1990 | 499, 162 | **0.3 bn** |
| `ext/osap` | `Mom12m` in 2 x 3 form (`ports_ff93style`) | Jul 1927 | halves only | |
| `ext/jkp` | past-return factors by country, **no size split**: not usable here | | | |

- Dead companies are inside by construction. US limits are fifths of the **NYSE** companies, so the smallest fifth holds most small Nasdaq names (about 1,540 of 3,250 companies in June 2021). Abroad the limits follow each
  region's own market (from memory), so "fifth 2" is not the same size everywhere. The month between signal and trade is left out in the sort, so no order depends on that day's close.
- **Not everything was unseen.** The first pass had read US winners in fifths 1 to 3 from 1963 (value weighted), `portfolio` the top tenth of all US stocks and the largest winners abroad, `de_stocks` Europe's fifths 2 to 5.
  New: 1927 to 1962, equal weights, the comparison with the true group, Japan and Asia-Pacific small winners, costs, losses, filter.

## 2. Winners less their own size group, before cost (t)

| US | 1927-62 | 1963-93 | 1994-2009 | **2010-21** | 2010-16 |
|---|---|---|---|---|---|
| Fifth 1 (smallest), value / equal weights | +2.2 (0.6) / +0.8 (0.2) | +8.2 (6.5) / +6.5 (4.9) | +7.6 (2.4) / +6.0 (1.9) | **+2.4 (1.2) / +3.4 (1.7)** | +1.7 (0.8) / +3.3 (1.4) |
| **Fifth 2** | +5.5 (2.5) / +5.6 (2.5) | +6.6 (5.3) / +6.6 (5.3) | +3.6 (1.3) / +3.8 (1.3) | **+2.9 (1.4) / +2.7 (1.3)** | +1.7 (0.9) / +1.3 (0.6) |
| Fifth 3 | +4.3 (2.0) / +4.7 (2.2) | +7.2 (5.2) / +7.2 (5.2) | +2.4 (0.9) / +2.5 (0.9) | +1.7 (0.8) / +2.0 (1.0) | +0.4 (0.2) / +0.3 (0.1) |
| Fifth 4 | +6.6 (3.4) / +6.6 (3.4) | +5.8 (4.0) / +6.0 (4.2) | +2.1 (0.7) / +2.0 (0.7) | +0.7 (0.4) / +1.0 (0.5) | -0.6 (-0.3) / -0.3 (-0.1) |
| Fifth 5 (largest) | +4.1 (2.5) / +5.0 (2.8) | +5.3 (3.1) / +5.0 (3.3) | +1.7 (0.7) / +2.5 (0.9) | +0.5 (0.2) / +0.4 (0.2) | +1.0 (0.4) / +1.3 (0.6) |

- 95% range of fifth 2 in 2010 to 2021: -1.2 to +7.1 (value), -1.5 to +7.0 (equal). Above its group in about four of five years. Less the **market**: +3.7 (t 1.0) before cost, +2.1 (t 0.6) after.
- Market risk explains none of it: the slope of the advantage on the own group is about zero from 1994 on.
- **Smaller is better?** Fifth 2 less fifth 5: +1.4, +1.3, +1.8, +2.4 in the four periods, no t above 1.1; 1963 to 2021 together +1.6 (1.7) value, +1.7 (2.0) equal weights. Fifth 1 less fifth 5: +3.5 (3.2), +2.4 (2.2).
- Second copy of the data (`ext/osap`, halves, group weighted by number): small winners +2.5 (2.2), +0.5 (0.3), **+0.2 (0.1)** in the last three periods. Coarser (top 30%, small half) and less favourable.

| Fifth 2, value weights | 1990-2009 | **2010-21** | After cost, 60 bp a side | At double cost |
|---|---|---|---|---|
| Europe | +9.5 (3.9) | **+8.3 (4.4)** | +3.5 (1.9) | -1.3 |
| Asia-Pacific without Japan | +6.8 (2.2) | **+11.9 (4.5)** | +7.2 (2.7) | +2.4 |
| Japan | -0.5 (-0.2) | +2.0 (0.9) | -2.8 | -7.6 |
| North America | +6.9 (1.9) | +2.3 (1.2) | -2.4 (at US cost +0.7) | -7.2 |

Equal weights give the same picture (Europe +8.7, Asia-Pacific +12.2, Japan +2.0, North America +2.0). Large companies: +1.5, +0.9, +0.7, +1.8, none with t above 1.
Asia-Pacific's fifth 2 are companies of USD 0.3 bn on average: 60 bp is probably far too kind there. Europe agrees with `DE01` (same data, so no second proof).

## 3. Costs

**The turnover in the task (0.9 to 1.0 a year) is too low.** Measured on the desk's stocks, 2017 to 2021, best fifth renewed monthly: **4.0 to 4.1 a year one way in fifth 2**, 3.8 to 3.9 in fifth 3, 3.1 to 3.7 in fifths 4 and 5. The same figure
was used for all years and regions (assumption). Fifth 1 shows 6.1, but on only 114 stocks, most of it stocks crossing the limit; with 4.0 it still loses (below).

| US, value weights: advantage after cost (at double cost) | 1963-93 | 1994-2009 | 2010-21 | Cost a side, bp |
|---|---|---|---|---|
| Fifth 1, turnover 4.0 | -11.8 | -2.0 | -2.4 | 250, 120, 60 |
| **Fifth 2** | -3.7 (-14.1) | -0.4 (-4.4) | **+1.3 (-0.3)**; equal weights +1.1 (-0.6) | 130, 50, 20 |
| Fifth 3 | -0.4 (-8.0) | +0.2 (-2.1) | +0.5 (-0.6) | 100, 30, 15 |
| Fifth 4 | +0.6 (-4.5) | +0.7 (-0.6) | 0.0 (-0.7) | 75, 20, 10 |
| Fifth 5 | +1.1 (-3.1) | +0.9 (+0.1) | +0.1 (-0.2) | 60, 12, 5 |

- 2010 on: the desk's own charges (5, 15, 20 bp by volume); 10 and 60 bp are mine. The cost check measured less for small stocks at the close (median 4.4 bp, 75th percentile 7.8), without price impact and without dead names.
- Earlier years **from memory and rough:** Stoll and Whaley 1983 (about 6.8% a round trip in the smallest tenth, 2.7% in the largest), Novy-Marx and Velikov 2016 for the shape. 1927 to 1962 at 100 to 300 bp: negative in every fifth.
- Literature, from memory: Lesmond, Schill and Zhou find the profit gone after costs; Frazzini, Israel and Moskowitz find a large manager's own costs far lower. With modern spreads the cost is no longer what decides: the gross effect has shrunk to
  2 or 3 points. The group is charged nothing for being held.

## 4. Losses, and the market filter

Value weights, month ends, before cost: winners / own group / market.

| | Fifth 1 | **Fifth 2** | Fifth 5 |
|---|---|---|---|
| Largest loss 1927-2021 | -76 / -89 / -84% | **-78 / -90 / -84%** | -77 / -83 / -84% |
| from 1963 | -59 / -71 / -50 | -57 / -63 / -50 | -50 / -49 / -50 |
| from 2010 | -38 / -41 / -20 | -39 / -37 / -20 | -17 / -18 / -20 |
| July and August 1932 | +80 / +185 / +83 | **+78 / +160 / +83** | +38 / +79 / +83 |
| March to May 2009 | +26 / +54 / +26 | **+17 / +42 / +26** | +8 / +24 / +26 |

**Held without a short side, small winners do not fall harder than small companies; they miss the rebound.** The known crashes of 1932 and 2009 are mostly the losers that a short seller holds. The price is long stretches behind:
at worst 42% behind their own group (1933), 33% since 1994.

The desk's filter (turning point, four tranches, `pf_stagger` S1; my code gives its known 14.5% and -62% again), fifth 2, daily, after cost:

| | Winners | **With filter** | Same mean share held | Own group held | Market held |
|---|---|---|---|---|---|
| US 1994-2021 | 13.2%, -60% | **13.2%, -51%** | 12.4%, -56% | 12.2%, -61% | 10.9%, -55% |
| US 2010-2021 | 16.5%, -50% | **13.8%, -51%** | 16.0%, -49% | 15.2%, -48% | 15.3%, -34% |
| US 1928-2021, before cost | 17.6%, -72% | 17.4%, -65% | 15.8%, -65% | 14.2%, -79% | 9.4%, -84% |
| Europe 1992-2021 | 14.6%, -61% | 13.6%, -40% | 12.7%, -54% | 9.4%, -68% | 7.8%, -62% |
| Europe 2010-2021 | 14.4%, -42% | 9.0%, -40% | 12.0%, -35% | 9.7%, -44% | 7.1%, -36% |

- Gain of the filter over the same share held, US: +0.6 points from 1994 (t 0.4), -2.0 from 2010 (t -1.2). It does not see a fall of five weeks (2020).
- **The owner's measure** (return at least that of holding, loss at most two thirds) against the market is missed in every US period and in fifths 2, 3 and 5. Europe meets it for 1992 to 2021 and misses it from 2010.
- **Not independent evidence for the filter:** it was built on US winners of 1928 to 2021. The portfolios differ, the signal and the market falls are the same. Europe, Japan and Asia-Pacific had been used to check it with large winners.
- The daily file is formed daily, the tables above monthly: the advantage agrees from 2010 (+2.9 both), and is higher daily in 1994 to 2009 (+5.2 against +3.6), so the 1994 row flatters.

## 5. Bridge to what he could trade

- **Where the SW14 c names sit:** 16% in published fifth 1, **48% in fifth 2**, 29% in fifth 3, 7% in fifth 4. Limits estimated from the published mean sizes (about USD 0.4 to 0.8 bn, 1.8 to 2.8, 4.5 to 7.0; the
  files give no limits); with the NYSE 20th percentile of `ext/jkp`, 17% are below it. Market value from filings, known for 98%: median **USD 1.4 bn**, a tenth under 0.5 bn.
- **Trading volume:** median USD 15 M a day, a twentieth under 3.7 M. With 40 names an order is USD 625 to 2,500 for an account of 25,000 to 100,000: at the median 0.004% to 0.016% of a day's volume, in the thinnest twentieth 0.07%.
  **Size is no obstacle.** What limits him is the spread and whole shares (3% to 8% idle, first pass).
- **Published advantage at this size mix:** 2010 to 2021 **+2.3 (value) and +2.5 (equal weights) before cost**, 95% range -1.4 to +6.1; 2010 to 2016 +1.2; 2017 to 2021 +3.8 and +4.3. SW14 c showed +9.5 before cost in those last years:
  a kind stretch explains about 4 points, the rest is not in the published portfolios and is best taken for luck of this list.
- The desk's own stocks in the same fifths, 2017 to 2021 before cost (seen years): fifth 2 +6.4 (t 1.2), fifth 3 +5.7 (1.4), fifth 4 -1.4, fifth 1 -6.8 (t -0.9, 23 names), equal weights. No t above 2 except value-weighted fifth 5 (+9.1, 41 names, published -0.6).
- **So the first agent's "1 to 3 points before cost" stands. After cost: about 1 point** (cost of SW14 c 1.4 points a year), perhaps 1.7 at the measured spreads.

## 6. Verdict

The rule was: a test only if all four hold in fifth 2.

| Condition | Found | |
|---|---|---|
| Net at least +2 points, US 2010-21, both weights | +1.3 and +1.1 | fails |
| Not below zero at double cost | -0.3 and -0.6 | fails |
| Net above zero in three of four regions | two (three if North America pays US cost) | fails |
| Expected t of at least 1.65 in the locked years | 0.2 to 0.5 | fails |

- **Status: `SW14 c` dropped as a lead for a test.** Real as history, too small today, and it carries more loss than the market. It is not shown to be zero.
- **What 2022 on could settle:** 60 months at a tracking error of about 10.6% a year (from the first pass: error 4.8 points over 4.9 years). At +1 net the expected t is 0.2, at +1.7 it is 0.4. A fair chance (80%) of seeing one point
  needs some 900 years, of seeing 2.3 points 170. A good result there would prove nothing, a bad one neither. Reading them would only use them up.
- **How this relates to the desk's verdicts:** agrees with `US06` and `US14` (no long-only edge in single US stocks) and with `ff_f5` (long legs keep about a quarter after publication; here fifth 2 keeps 2.9 of 6.6). It does not touch the
  two momentum books (large companies, five names, `benchmark_beta`), but the published advantage of large winners since 2010 is +0.5 (t 0.2): no support for them either.
- **If he wants small-company momentum anyway,** it is a taste, not an edge: 40 names from the best fifth, a quarter renewed each week, no market filter, at most a small share of the book, on paper, beside a small-company fund.
- **The one place where momentum still shows is Europe's smaller companies** (+8.3 before cost, t 4.4, hardly less than before 2010). It is not tradable at Alpaca, dies at double the assumed cost, and the desk lacks the prices: that is `DE01`, "needs data", parked with the
  owner. The published European series from 2022 would show at t of about 2.8 whether the gross effect goes on, if it kept its size; it says nothing about what he would keep. Nothing was started.

## Method, limits, mistakes

- Files: `p2_plan.yaml` (plan), `p2_bridge.py`, `p2_published.py`, `p2_losses.py`, `p2_check.py` (written after the tables: size mix, pooled gradient, fifth 1 at turnover 4.0, filter check). The bridge was run before any return table, to choose the fifth.
- Own group = all five portfolios of the fifth, weighted by number (and mean size). It contains the winners themselves (about a quarter). Against the published size fifths, formed yearly, it correlates 0.98 to 0.999 and differs by at most 0.5 points a year.
- t and ranges from month blocks of 1 and 3, the wider one. About 70 US and 110 regional differences were read, and as many against the market: single t values around 2 mean little; the reading rests on the pattern.
- Costs before 2010 and all regional ones are assumptions. Equal weights rebalanced monthly gain a little from bouncing prices in the smallest fifth, on both sides of the difference.
- Three starts stopped at a punctuation error in the plan file before any figure; only punctuation was changed. Not rebuilt by a second person.
