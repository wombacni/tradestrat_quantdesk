# Area `pressure`: who is pressing (trade size, auctions, hours outside the session)

> **Fault found on 31 December 2026 (`momentum-r08`):** the thirds of swing in `scripts/research/search/pressure/lib.py` (line 95) are ranked only over shares whose close of the **same day** is at least 5 dollars. Cases that fall under 5 dollars during the day drop out without a word: knowledge of the evening. It makes short sales look worse and purchases better than they were (`P05` short on results: 11 of 1,806 cases, about 5 bp). No purchase of this area was taken up, so no verdict rests on it; none was computed again.

State: 27 Dec 2026, one agent. 12 ideas, 56 rows in `scripts/research/search/pressure/trials.csv`. **No candidate.** Everything is **screened,
in-sample**, February 2017 to December 2021 (P12: 2006 to 2021); nothing from 2022 on was loaded. The plan, fixed before any return, is at the end.

## What I learned about this area (read first)

1. **Without knowing who hit whom, pressure is hardly visible.** Trade size, guessed signed volume and auction share (P01, P03, P11) say almost nothing about
   the next 1 to 20 days in the S&P 1500: -5 to +17 bp against like stocks before costs, all |t| under 2, at a round trip of 16 bp. Trade counts matter at most after jumps (P02), and that did not repeat.
2. **Signing volume by the direction of the bar mostly repeats the price move.** Measured on eight coins, where the true buyer side is known (5-minute bars, 2021
   to 2024): the guess has the right sign on 68% of days (rank correlation 0.47). It follows the day's return far more closely (0.78) than true
   signed volume does (0.46). With the return held fixed only 0.21 is left. Stocks were not measured; there is no truth to compare with.
3. **High volume is followed by lower, not higher, returns** (P04): the published premium has the wrong sign in 2017 to 2021, mostly because of 2020.
4. **Evening and morning prices are only as good as their volume, but the open knows that already.** An after-hours move on real volume is kept to 92% at the
   next open, one on thin volume to 14%. In both cases nothing is left for a buyer at 9:31.
5. **The one figure that stands out is a warning, not a trade:** stocks that fall before the open on heavy volume on an earnings morning go on falling, and two
   thirds of that is over by 9:36. It is `intraday_stocks` IS02 C seen earlier.
6. **The crosses the owner bought hold no imbalance.** See "What the data can carry".

## What the data can carry

| data | what is there | what it cannot do |
|---|---|---|
| `ext/databento/crosses.parquet` | executed price and size of the opening and closing cross, Nasdaq-100, from May 2018 | **no imbalance side, no paired size, no indicative price, no publication times**: closing-order pressure before 16:00 cannot be tested. 3.6 years before the lock: P08 had 870 events, error about 5 bp, so only effects over about 10 bp would show; the cost is 12 |
| auction on the tape (bars 16:00 to 16:09) | size and price for all 2,259 stocks from 2016; price equals the official cross (median gap 0, 95% under 9 bp) | **its volume is at least twice the official cross** on nearly every stock-day (median 2.2), so the closing print looks counted twice. Inference: the daily `volume` of `alpaca_daily` and `us_panel` would then be about 10% too high. Use it only against the stock's own past |
| trades per minute | complete; median trade 106 shares in 2017, 58 in 2021 (large), USD 2,400 to 7,800 | the level falls every year: compare with the stock's own last 60 days. On busy days trades get larger, so "many small trades" hardly exists against ordinary days |
| pre-market bars | large: on 44% (2017) to 71% (2020) of days; mid and small: 15% to 36% | over 0.1% of a usual day's volume on only 6 to 16% of days in mid and small caps |
| after-hours bars (from 16:10) | large 60 to 69% of days, mid and small 21 to 33%, about one bar a day there | no signal for ordinary small-cap days; prices can be late reports |
| fills | a bar within five minutes of 10:01: 100% large, 98% mid, 93% small; at 9:31: 99, 93, 86% | USD 5,000 is under a tenth of the 10:01 bar in 55 to 70% of the trades |

Needs data: imbalance messages (Nasdaq NOII, NYSE order imbalances) and quotes, to know the side of a trade. Without them these ideas stay guesses:
P03 fully, P01 and P11 for the direction. P02, P04, P05, P06, P09, P10 and P12 do not need the side.

## Table

Per trade in bp. "Excess" = less other stocks of the same day, size group and volatility third over the same clock. "Net" after the half-spread on both sides, "2x" at double cost.
t: daily cohorts, Newey-West. Long side unless marked. Fill 10:01 of the next day for rules over days, 9:31 within the day, the close of t+1 for P04 and P09.

| id (map) | idea | status | trades a year | gross | excess (t) | net excess | 2x | excess by year 2017-21 | large / mid / small |
|---|---|---|---|---|---|---|---|---|---|
| P01 (N07) A | Large trades, flat price, 5 days | dropped | 12,932 | 43 | 1.0 (-0.7) | -15 | -32 | 5/-3/-1/9/-6 | 1/10/-7 |
| P01 B | the same, 20 days | dropped | 12,766 | 175 | 16.5 (0.9) | 0 | -16 | 10/17/10/45/-4 | 13/51/-12 |
| P01 C | with buying by bar sign, 5 days | dropped | 6,721 | 44 | 0.8 (-1.2) | -16 | -32 | 4/2/-1/1/-2 | -8/10/3 |
| P02 (N08) A | Jump up made by many small trades, 5 days | not proven, avoid rule at most | 179 | -72 | -54.8 (-1.2) | -77 | -99 | -29/-29/-27/-172/11 | -76/-39/-50 |
| P02 B | Jump up made by large trades | dropped | 197 | 69 | 25.8 (1.2) | 2 | -21 | 30/34/4/146/-83 | -81/51/51 |
| P02 C | Fall made by many small trades | dropped | 213 | -30 | -1.8 (0.7) | -24 | -45 | 4/65/51/-26/-156 | 24/-48/3 |
| P03 (N11) A | A week of buying, flat price, 5 days | dropped | 13,604 | 39 | 0.6 (0.0) | -17 | -34 | 0/6/1/-13/10 | -7/2/8 |
| P03 B | A week of selling, flat price, 5 days | dropped | 13,577 | 32 | -5.1 (-1.9) | -22 | -39 | -10/-10/1/-2/-6 | 1/-4/-13 |
| P03 C | A week of selling and a fall, 20 days | dropped | 7,112 | 82 | 10.4 (0.3) | -5 | -21 | -9/13/25/18/8 | 25/5/-11 |
| P04 (N13) A | High-volume day, 20 days | dropped, wrong sign | 49,719 | 73 | -13.9 (-1.9) | -23 | -31 | -4/12/-9/-78/9 | -7/-13/-21 |
| P04 B | High-volume week, 20 days | dropped, wrong sign | 10,123 | 121 | -20.6 (-2.0) | -29 | -38 | -5/13/-24/-80/-2 | -14/5/-37 |
| P04 C | High-volume day, ordinary return | dropped | 13,196 | 92 | -6.0 (-1.3) | -14 | -22 | -15/12/-12/-31/15 | -1/-8/-9 |
| P05 (N12) A | Down before the open, thin, to 10:31 | dropped | 3,461 | 4 | 0.6 (1.0) | -22 | -44 | 7/1/-3/1/-1 | 2/-5/6 |
| P05 B | the same, to the close | dropped | 3,467 | -5 | 2.4 (0.0) | -17 | -35 | 2/5/-3/7/-3 | 5/0/-3 |
| P05 C | Up before the open, heavy, to the close | dropped | 1,092 | 4 | 8.2 (0.5) | -8 | -25 | -1/15/18/6/7 | -2/-6/44 |
| P05 short | Down before the open, heavy, sold short | **interesting, not proven; not tradable as shown** | 897 | 22 | 21.0 (3.6) | 6 | -10 | 25/16/6/21/34 | 20/3/39 |
| P06 A | Up after hours, heavy, next session | dropped | 786 | -3 | -9.6 (-1.4) | -29 | -48 | 10/-5/8/-36/-8 | -19/4/-4 |
| P06 B | Down after hours, thin, next session | dropped | 855 | 4 | 2.3 (-0.5) | -16 | -34 | -5/2/3/3/6 | 5/5/-8 |
| P06 C | Down after hours, heavy, 5 days | dropped | 682 | -23 | -18.3 (-0.5) | -36 | -53 | -11/2/7/-19/-75 | -29/-48/30 |
| P07 (N09) A | Closing auction pushed down, next session | dropped | 2,730 | 4 | 2.7 (0.5) | -20 | -43 | 3/5/2/-3/6 | 2/1/6 |
| P07 B | auction price to next open (cannot be filled) | dropped | 2,884 | 6 | 0.8 (1.0) | -25 | -50 | 3/1/-2/-1/2 | 3/1/-1 |
| P07 C | next 10:01, 3 days | dropped | 2,839 | 12 | -1.7 (0.0) | -17 | -33 | 0/-2/1/-13/4 | -3/-4/2 |
| P08 (N09) A, B, C | the same, official crosses, Nasdaq-100 | dropped | 240 | 1, 6, 24 | -4.0, 1.9, -5.7 (-1.1, 0.3, -0.8) | -16, -10, -14 | -29, -23, -22 | A -/-4/0/-6/-8 | large only |
| P09 (N14) A | Small firms after their industry's large firms, week | dropped | 37,734 | 33 | 1.4 (-0.2) | -11 | -24 | -3/-17/29/-33/27 | small only |
| P09 B, C | day; large less small | dropped | 37,709; 31,996 | 8; 30 | 2.3 (0.5); -5.1 (-1.0) | -10; -18 | -23; -31 | 4/-4/3/8/1; 31/-5/-1/-47/-1 | small only |
| P10 A, B | Large opening cross under / over the pre-market price | dropped, too few | 46; 45 | 8; -22 | 9.9 (0.8); 6.5 (0.6) | -4; -5 | -17; -17 | A -/14/-24/35/9 | large only |
| P10 C | Large opening cross 1 sigma down, bought | dropped, wrong sign | 101 | -24 | -27.7 (-2.2) | -38 | -48 | -/24/-55/-24/-49 | large only |
| P11 (N10) A, B | Auction share high for a week, price up / down | dropped | 15,395; 15,771 | 23; 33 | -2.4 (-0.3); 4.1 (0.8) | -18; -12 | -34; -28 | B 0/-1/-6/15/11 | B 5/-1/9 |
| P11 C | all, 20 days | dropped | 30,762 | 126 | 6.9 (0.7) | -9 | -25 | 4/-23/-11/57/8 | 7/-3/17 |

P12 (N21), crowded speculators, five funds in equal parts, a year, 5 bp a side, against the same average share always held: A hold only when washed out +0.9% (t 1.1;
2006-13 +0.1, 2014-21 +1.7; nearly all from the oil fund); B leave when crowded -0.4% (t -0.6); C follow the 4-week change -1.7% (t -1.4). All dropped.

Gross figures over days contain the market's rise (2017 to 2021 was a bull market); the excess is the figure to read. P08 and P10 trades a year count from May 2018.
Where the mean per trade and the t have different signs, a few crowded days carry the mean; the t gives each day the same weight.

## Entries worth reading

### P05 short: heavy selling before the open            status: interesting, not proven, not tradable as shown
- Thesis:  holders react to bad results through the morning; the first sellers are not the last.
- Rule:    last pre-market price at least 0.75 sigma under the close, pre-market volume over 2% of a usual day; short at 9:31, back at the close.
- Screen:  21 bp excess (t 3.6), positive in all five years, net 6, at double cost -10. The best of about 55 looks and planned only as a mirror.
- Share of the first minutes: from 9:36 only 8 bp are left, from 10:01 7 bp.
- Cuts made **after** the first look: earnings mornings 55 bp (net 40, 25 at double cost, t of the net 2.3), of which 20 are left at 9:36 and 7 at 10:01; other mornings -3. Down 10% or more:
  80 bp, 56 left at 10:01 (net of the 9:31 trade 59, t 1.8), but there US rules allow short sales only above the best bid (Rule 201, from memory).
- Reading: the same effect as IS02 C. For the owner a **rule for buyers**: do not buy a stock that is falling on earnings in the first minutes. Bought at 10:01 and held 5 days it earns -7 bp against like stocks (t 0.1), so there is no rebound to wait for either.
- Next step: none without quotes; any test belongs with IS02 C.

### P02: who made the jump            status: not proven
- Thesis:  a jump made by many small trades is a crowd and is paid back; one made by large trades goes on.
- Classes: planned against all stocks of the day; that left 58 events, because trades get larger on every busy day. Changed, after seeing the counts only, to the lowest and highest fifth of the busy
  jumps of the 250 sessions before. Both versions are in `trials.csv`.
- Screen:  the signs fit (crowd -55 bp, large trades +26, five days), but t is 1.2 on each side, about 200 events a year, and 2020 decides. Most of the crowd's loss falls on the first day (from the next close on only -10).
- Second look on 533 Russell stocks a day that are not in the first table (daily counts, next open): crowd -46 bp a trade but +40 by day (2021 alone -448), large trades -5. **Not confirmed.**
- Reading: perhaps an avoid rule; no trade for a long account.

### P04: the high-volume premium            status: dropped, wrong sign
- Evidence: Gervais, Kaniel, Mingelgrin 2001 (from memory). Desk: heavy trading reverses.
- Screen:   Russell 1000 and 2000, S&P 400 and 600, 1,860 stocks a day: -14 bp in 20 days after a high-volume day (t -1.9), low-volume days -1. Small caps -21 to -37. Without a price move -6. The first five days hold little of it (-3).
- Reading:  supports the desk's finding, weakly (2020 is most of it). Heavy volume is no reason to buy.

### P03: signed volume (guessed)            status: dropped
- A week of selling on a flat price is followed by -5 bp (t -1.9), not a recovery. After a fall, heavy selling volume adds nothing: 10 bp in 20 days against 23 for the same fall without it (t of the difference -2.5).
  So research note 12's idea (buy after forced selling) does not beat plain reversal here. With the measured error of the sign this is a test of the guess, not of true order flow.

### P09: large firms lead small ones            status: dropped
- Evidence: Hou 2007 (from memory). 53 industries a day with three large and three small firms. Even filled at the signal's own close (not possible) the week earns 0.4 bp and the day 2.6 bp over like stocks. The lead is gone.

## Owner's day

No candidate, so no routine to propose. For orientation: rules over days would mean orders at 16:01 German time; P05 at 15:31, in the minute with the widest spreads.

## For the next agent

Do not spend time on: trade size, trade counts, auction share or bar-signed volume as a signal of its own in the S&P 1500; the high-volume premium; industry lead and lag.
Open, all need data: imbalance messages before the close; quotes or signed trades; both exist at Alpaca or Databento and were not pulled.

## Method, checks, changes

- Costs: half-spread fitted by `intraday_stocks` on the desk's quotes, by stock, day and time; at 9:31 the 9:35 value is used, which is kind to P05 to P07 and P10. P04, P09: the 15:40 value both ways. Second look of P02: three times that at the open.
- `check.py`: 400 random forward returns replayed from the raw files, no difference. `check2.py`: all later data replaced by noise, no event of P01 to P03, P05 to P07 or P11 changed. P04, P08, P09, P10 and P12 were not put through that test.
- Left out: early closes, days the panel marks as doubtful (among them 9, 12, 16 and 18 March 2020), mornings with a split, spin-off or large dividend.
- Dead companies are in, with the panel's delisting table. Size groups follow the index lists of each day. 22 of 2,259 series have no panel return.
- Overlapping signals are charged a full round trip each time, which is hard on P01, P03, P04 and P11. Before costs they show no edge either.

## Files

`scripts/research/search/pressure/`: `reduce.py` (one row per stock and day, two single-thread parts, 2 minutes), `build.py` (members, panel returns; needs the tables of `intraday_stocks` in the scratch folder), `lib.py`,
`s00_measure.py`, `s00b_measure.py` (data checks, coins), `s01_days.py` (P01 to P03, P11), `s02_offhours.py` (P05 to P08, P10; `P05 cuts` for the later cuts), `s03_panel.py` (P04, P09), `s04_cot.py` (P12), `s05_jumps.py` (second look of P02), `check.py`, `check2.py`, `trials.csv`.

## Plan written BEFORE any return was looked at (27 Dec 2026)

Only bar counts, field names and the shape of the off-hours bars had been checked before this was written.

**Data.** `ext/alpaca_minutes` (whole tape, trades and volume per minute), cut at 2021-12-31 in the reader; stocks that were members of the S&P 500,
Nasdaq-100 (group 1), S&P 400 (2) or S&P 600 (3) on the day, dead ones included, 1 Feb 2017 to 31 Dec 2021, price at least USD 5, median traded at
least USD 5M a day. Returns over days: `us_panel` total-return closes with its delisting table. `ext/databento/crosses.parquet`: Nasdaq-100, 1 May 2018
to 2021. P04 and P09: `us_panel` with the Russell 1000 and 2000. P11: `futures_proxies/clean/cot_legacy` and `etf_daily`.

**Words.** TS = shares per trade in the continuous session 9:31 to 15:49 (auctions and late prints left out). rs = ln TS less its median over the 60
sessions before. sigma = standard deviation of daily returns over the 60 sessions before. Signed volume = dollar volume of a minute times the sign of
the close against the last minute's close (a GUESS; its error is measured on coins, where the true buyer side is known). Auction = bars 16:00 to 16:09.

**Clock.** Signals use bars complete by the decision. Rules over days: decided after the close of t, filled at the open of the first bar at or after
10:01 of t+1 (also shown: open, 9:31, close of t+1), sold at the close. Rules within the day: filled at the open of the 9:31 bar or later. No bar within
five minutes: no trade. Size: USD 5,000 a trade; share of trades where that is under 10% of the fill bar's volume.

**Costs.** Half-spread by stock, day and time as fitted by `intraday_stocks` on the desk's quotes; double beside it. **Comparison:** other stocks of
the same day, size group and volatility third over the same clock (placebo with the same timing), and the plain version of the idea. t from
daily cohorts, Newey-West with the holding time as lag. Headline: long side alone.

**Kept only if** net of the comparison is positive at double cost, t over 3, four of five years positive, not only in the smallest third.

| id | map | idea | variants (fixed) |
|---|---|---|---|
| P01 | N07 | Large trades, flat price | mean rs of 5 days in the top tenth of its group, 5-day return within 0.5 sigma x sqrt 5 of the group: A hold 5 days; B hold 20; C as A with positive signed volume over the 5 days. Plain: flat price, normal TS |
| P02 | N08 | Who made the jump | trades at least 3 times the 20-day median: A up 2 sigma, rs in the bottom fifth (crowd), 5 days, avoid or short; B up 2 sigma, rs in the top fifth, 5 days; C down 2 sigma, rs in the bottom fifth, 5 days. Plain: the same jump, all rs |
| P03 | N11 | Signed volume over a week | z of the 5-day signed share against the 60 days before: A top tenth, flat price, 5 days; B bottom tenth, flat price, 5 days; C bottom tenth and down 1 sigma x sqrt 5, 20 days (against the same fall without selling volume) |
| P04 | N13 | High-volume premium | A day's volume among the 5 highest of 50, hold 20; B week's volume the highest of 10 weeks, hold 20; C as A with a return inside the middle 40% of the day. Filled at the close of t+1 |
| P05 | N12 | Pre-market move with and without volume | last pre-market price at least 0.75 sigma from the close; thin = pre-market dollars under 0.1% of a usual day, heavy = over 2%: A down thin, 9:31 to 10:31; B down thin, 9:31 to the close; C up heavy, 9:31 to the close (short mirrors shown) |
| P06 | (N03) | After-hours move | 16:10 to 20:00 move of at least 0.75 sigma; thin as above, heavy over 1%: A up heavy, next 9:31 to close; B down thin, the same; C down heavy, next 9:31 held 5 days |
| P07 | N09 | Closing auction off the last price | auction share at least twice its 20-day median, auction price against 15:59 in the lowest tenth of the group in sigma: A next 9:31 to close; B auction price to the next open (upper bound, cannot be filled); C next 10:01 held 3 days. Plain: the same gap without a large auction |
| P08 | N09 | The same with the official crosses, Nasdaq-100 | A, B, C as P07 |
| P09 | N14 | Large lead small in an industry | small firms (S&P 600, Russell 2000) in the best fifth of industries by the return of their large firms: A week, hold 5; B day, hold 1; C large less small return of the week, hold 5. Filled at the close of t+1. Plain: the small firms' own industry return |
| P10 | - | Opening cross, Nasdaq-100 | cross size at least 3 times its 20-day median: A cross at least 0.25 sigma under the last pre-market price, 9:31 to 10:31; B 0.25 sigma over it, 9:31 to close; C cross 1 sigma under the last close, 9:31 to close |
| P11 | N10 | Closing-auction share high for a week | 5-day share over the 60-day median, top tenth: A with a rising price, 5 days; B with a falling price, 5 days; C all, 20 days |
| P12 | N21 | Crowded speculators (CFTC) | net non-commercial over open interest, z over 3 years, traded at the first close after publication day; S&P, Treasuries, gold, oil, euro funds: A hold only if z under -1; B hold unless z over 1.5; C hold if the 4-week change is positive |

