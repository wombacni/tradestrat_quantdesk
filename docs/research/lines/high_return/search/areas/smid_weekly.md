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
