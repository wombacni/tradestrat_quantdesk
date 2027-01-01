# events_flow-r12: plan of the first check, draft 2

Written 1 January 2027, mended the same night after the skeptic's seven musts ([his note](events_flow-r12_skeptic.md), "On the plan"), before any price of the eight quarters left alone was read. Program [`r12_check.py`](../../../../../../scripts/research/center/events_flow/r12_check.py), settings `config/research/ef_linked_coins.yaml`, tests `tests/test_ef_linked_coins_check.py`. The program refuses the quarters left alone while `word_of_the_head` is empty. It takes only the map whose hash stands in the settings (a copy lies in the store), writes its mark into `events_flow-r12_check.txt` before the first price is opened and its figures after, and never runs a second time.

## 1. The question

**A coin that rose alone falls back, a coin that rose with its circle does not.** The circle of a coin are the coins held by the same addresses. Does a book built on this earn after all cost on eight quarters nobody here has used for it, and does it earn **because of the circle** and not only because a coin's own move turns back? It does not ask whether owners make a better circle than theme: there the workshop itself is not sure (10.5 points, 0.9 errors).

Quarters: 2021 Q2, 2021 Q3, 2022 Q2, 2022 Q4, 2023 Q1, 2023 Q4, 2024 Q1, 2024 Q4. 2025 and 2026 stay closed.

## 2. The one rule

1. **When:** 00, 06, 12 and 18 UTC of every day.
2. **Map:** shared owners of the last three windows that ended at least eight days before the Monday of the week, less what size and age explain (`cross_asset-r10`, mended). **No list of exchange wallets is used,** so no address is left out because of something written later.
3. **Coins:** on that map; perpetual with more than 10 million dollars a day (30-day middle) (annex, 3), at least 30 days old; a price now and 24 hours ago; at least 20 such coins.
4. **Own move** over 24, 48 and 72 hours: log move, freed across coins of a constant and of beta (180 days to the map's day), cut at 5 x 1.48 x the middle size.
5. **Circle's rises** over the same hours: mean of the other coins' own moves above zero, weighted by the positive part of the links.
6. **Score** for each of the three spans: place of the circle's rises less place of the own move (places on a bell curve, equal values share). The rule's score is the mean of the three, or of those the quarter already allows.
7. **Book:** buy the highest fifth, sell the lowest, equal stakes, equal scores share; each of the four daily rankings is a part held for 72 hours, number of coins untouched. Half of the account long, half short, fully paid, stakes not raised.
8. **Fill:** hourly close one hour after the ranking. No bar, no order; no bar at the end, out at the next bar. A contract that ends is booked at its last price.
9. **Cost:** 5 bp fee and the coin's own half-spread of that hour on every dollar traded; funding as paid.
10. Each quarter starts empty and is closed at its end. No past move reaches into a quarter that is not open.

**Why this form, and by what.** "Rises" and not "the whole move of the circle": link 4, where falls told nothing (t -0.3). One to three days averaged, and owners alone: by a rule written down before six last looks; the average with theme and like movement failed it. The map without lists: by reason, it had the lower figure of the two. **Chosen after 90 looks on the learning quarters.** The other form, "whole move less own", had 20.5% and 1.47 there; its chances stand beside in section 5.

## 3. Yardsticks, same coins, hours, cost

- **The own move alone,** turned round: known, tried here before, half of the book.
- **200 shuffled twins:** names exchanged by lot within thirds of usual trade, each coin keeping its lot over all quarters, the own move untouched. They say what a wrong map would bring.

## 4. The lines. All five, or it has not held

| | Line | Counted |
|---|---|---|
| 1 | Yearly ratio at least 0.7 | after all cost, by day, 365 days |
| 2 | Above zero at twice the cost | funding in, cost doubled |
| 3 | Better than 95 of 100 twins | both after all cost |
| 4 | Ahead of the own move alone by more than one error | both after all cost, by calendar week |
| 5 | Above zero in at least five of the eight quarters | after all cost |

## 5. The chances, before

Weeks of the workshop drawn again in blocks of four, 20,000 times, two years; the gain before cost set as named, the cost left as it is ([figures](events_flow-r12_trial.txt)). **These weeks hold no great shock,** so lines 1 and 5 will be met less often than here.

| What is true | After cost a year | Lines 1 / 2 / 3 / 4 / 5 met, in 100 | **HELD** | Pays, circle not shown | Circle hinted, money missed | Not shown |
|---|---|---|---|---|---|---|
| All as in the workshop | 24% | 96 / 93 / 98 / 70 / 98 | **65** | 27 | 5 | 2 |
| Half of it | 6% | 28 / 19 / 63 / 41 / 58 | **9** | 10 | 32 | 50 |
| A third of it | 0% | 8 / 5 / 43 / 31 / 32 | **2** | 3 | 28 | 67 |
| Own move whole, circle adds as little as in the four late quarters | 15% | 73 / 61 / 74 / 28 / 88 | **17** | 43 | 10 | 29 |
| Own move whole, circle tells nothing | 2% | 13 / 8 / 13 / 2 / 40 | **0** | 8 | 1 | 91 |
| Nothing at all | -12% | 0 / 0 / 13 / 16 / 4 | **0** | 0 | 11 | 89 |

*The form with the circle's whole move instead of its rises:* HELD in 46, 5, 1, 14, 0 and 0 of 100.

**Read it so:** a wrong yes is next to impossible; a yes would weigh a lot. A no will say little about a rule of half the size, because such a rule hardly pays. That is meant: cost takes 12 points a year, and what is half as large is not worth holding. Line 3 alone is met in 13 of 100 by a map that tells nothing, not in 5; line 4 stands beside it for that.

**My odds that all five hold: 1 in 9.** That it earns anything after cost: 6 in 10 (the skeptic: 65 in 100).

## 6. What speaks against it, known now

- **What the circle adds has shrunk.** Lead over the own move alone: 26 points a year in the four early learning quarters, 3 in the four late ones, -7.7 in the last. In the late ones the money came from the own move.
- 2023 brought 2% in the workshop. Cost is a third of the gain. Six hours of delay cost a fifth of it, a day two thirds.
- Five coins bring 27 of 49 points, five others take 28.
- The own move of coins was read on all of 2021 to 2024 by other books here. Fresh is only the circle.

## 7. Days of great shocks

May 2021, Luna (May 2022), FTX (November 2022) and the bank failures of March 2023 lie in these quarters. **They stay in.** The workshop knows no such days; its worst day was -5.1%.

- **One coin can be up to 6.8% of the account on one side** (37 coins on the list; 6 to 7% in the quarters of May 2021, Luna and FTX). The number of coins stands still for three days, so a sold coin that doubles costs 7% and weighs double. FTT stood on this map: held on its way down it costs as much.
- So one coin can make a day of -7%, two or three in one circle 10 to 15%. **I reckon with a worst day of about 10% and a largest loss of 20 to 30%,** above the figures of section 5, which come from weeks without a shock. A larger one is no reason to leave days out.
- The half-spread of such hours is an estimate from five-minute bars; real fills would be worse. Line 2 is there for that.

## 8. The words

| Lines | Word | What it means and what follows |
|---|---|---|
| all five | **HELD** | On eight quarters left alone the rule earned after cost, and a circle of coins that belong together added to the own move. Whether owners make that circle better than theme is not said; the theme's book is named in the same sentence. Not a depot. Next: a frozen plan for 2025 and 2026, on the head's written order only |
| 1, 2 and 5, not 3 and 4 both | **PAYS, CIRCLE NOT SHOWN** | The book earned, but the map is not shown to matter. The idea of this round is closed; what earned is the own move turning back, which others here have read on these years |
| 3 and 4, not 1, 2 and 5 all | **CIRCLE HINTED, MONEY MISSED** | A hint that the map tells something, no more: it comes up in about 11 of 100 cases when nothing at all is true. The rule is closed; no cheaper form is tried on these quarters |
| else | **NOT SHOWN** | Closed |

One line missed is missed, whatever the distance. No second form, no other span, tie, side or set of coins on these quarters, whatever the figures beside it show. Figures beside it, without a say: circle alone, whole move of the circle, one day only, theme, like movement, filled six hours later, years, worst days.

## 9. After a HELD

The judge would be 2025 and 2026, read by seven rules before, never for this. Needed: transfers of some 190 days (two days a week), read in passing at about 65 MB a day from Amazon's open bucket, 12 to 15 GB, about 1 GB kept, half an hour to eight hours by the speed of the line; and the contracts of the coins listed since. The prices lie in the store, closed. Fewer days may do (a map half a year older kept four fifths of the gain in an older form), but that was not tried with fewer days.

**The wall, asked the other way round.** What does one need? All transfers of a chain, cleaned, in a map; some 50 orders a day of about 200 dollars; the nerve to sell what has just run. None of it is beyond a small firm, and the book could carry millions. So either few have looked, or the wage is for holding single coins against the crowd for three days. Gain by year in the workshop: 25, 39, 2 and 32% in 2021 to 2024, of which the circle's part, as a lead over the own move, 26 points early and 3 late. **That looks more like something that is running out than like a wall.**

## 10. After the run

Blind recount by `rc-checker` from this plan alone, from the raw bars and from the window files of the map (who moved what, as numbers; he works out the links himself), then a reader who had no part. The result goes on the page as it is.

## Annex: exact readings (for the recount)

1. **Bars** carry their end. A bar that ends at 00:00 belongs to the day before. Quarters are cut by that.
2. **Map's day** = the Monday of the week in which the last hour before the ranking lies, less eight days.
3. **On the list** = at the end of a day: middle of the daily dollars traded over 30 days (at least 20 with trade) above 10 million, 30 days with trade so far, trade on that day. Asked twice: on the **map's day**, and on the day **before the one that holds the last hour before the ranking** (so at 00:00 of 5 May it is 3 May). Stable coins and basket contracts are out.
4. **Links.** Files `people/month_*.parquet`: who (number), coin, side (0 got, 1 sent; 2 is left out). Coins of a window: on an Ethereum contract (`r05_count.homes`, groups A and B), on the list on at least half of its days, at least 50 people with two or more of the coins (repeated until it stands still). On each side a person with k coins gives each pair 1/(k-1); O = sum over both sides; E = what the counts alone give (`r10_map.chance`), also by side. O and E of the three newest windows that end by the map's day are added on the coins of the newest. Regress log((O+1)/(E+1)) over pairs on a constant and, as sum and as distance of the pair, log number of people, log usual trade, log age of the perpetual in days; and on both only on Ethereum, one of them only (`r10_map.left`), all taken from the newest window. The weight is the rest where it is above zero. No map day before 25 January 2021.
5. **Beta:** daily log moves of the 180 days that end on the map's day, against the equal mean of the coins on the list on the map's day; at least 60 days, held between 0 and 3, unknown = 1. A coin with less than that stands on the list all the same.
6. **Own move:** least squares across the coins of the ranking that have a price at both ends; at least 20 of them for a span, else the span is left out.
7. **Place:** inverse normal of (rank - 0.5)/n, equal values share the mean rank. Circle's place is counted among the coins with at least one link above zero to a coin present; a coin without one has no score.
8. **Mean of the spans** coin by coin over those it has (a coin without a bar 48 or 72 hours ago gets the mean of the rest).
9. **Stakes:** n = coins with a score; a side holds 0.2 n coins, a broken one in part; each of 12 parts is a twelfth of half the account; number of coins = stake over the fill price. A ranking whose fill would fall on or after the last bar of the quarter is dropped; what stands then is sold at that bar.
10. **Half-spread** of the fill hour; where missing the 99th percentile of the table. Trades of parts that fall together net out.
11. **Twins:** thirds by usual trade on the map's day among all coins of the map; inside a third the coins stand in the order of their lot (one number a coin for all quarters) and each takes the links of the next.
12. **Lines:** days run from 00:00 to 24:00 UTC, all 731 count, also without a position; weeks run from Monday to Sunday, broken ones count. An error of line 4 is the scatter of the weekly differences over the root of their number.
