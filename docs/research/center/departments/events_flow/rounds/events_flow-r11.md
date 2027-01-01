# events_flow-r11: the days on which a fixing must be large

Stage: `result_review`, all six lines of the one look hold; the next read is the head's decision. Opened 1 January 2027. Lead: `rc-lead`. **Sources, calendar and the first form of the plan were written before any price was opened, the plan as it now stands before any return of a payment day.** 2022 to 2026 are closed and not loaded.

## What I change after the last feedback

- **Units without a reading are listed before a run, with the reason** (round 10 lost six coins silently). Here: every payment day by year, and why one has none.
- **The cheapest question first.** The published size against today's cost is asked before the files are complete.
- **Figures already known stand in this first part,** also the one from the closed years that a blog has printed.

## The question

Does the dollar rise against the yen into the Tokyo fixing of 9:55 more on the days on which Japanese importers pay than on other days, and does it give that back after, by more than a small account pays to trade?

**Who pays:** the importer who must buy dollars that day at his bank's price of 9:55, whatever it is. His bank knows the order and buys before. **Nearest earlier work:** reading only, `momentum-r06` J7 (every day, every fix). Searches today for `gotobi`, `Tokyo fixing`, `fixing`, `yen`, `currency intraday`, `currency flow`, `fix dollar`, `importers`: no test on record.

## Sources read

| Source | Read | What it says |
|---|---|---|
| Ito, Yamada 2016, [Puzzles in the Tokyo fixing](https://business.columbia.edu/sites/default/files-efs/imce-uploads/Research/Research_Papers/WP_352.Ito-Yamada.Tokyo_Fixing_Puzzles.pdf) | section 5, tables 2 to 6, figure 6 | Traded interbank prices, 1999 to 2013, 4,111 days. Five minutes long before 9:55 and five minutes short after: 1.8 hundredths of a per cent a day before cost, "slightly above the transaction cost". By day of the month (dates not moved, read off the figure by me): 5th 2.6, 10th 3.3, 15th 2.8, 20th 2.5, 25th 0.9, 30th 1.8, 31st 4.1. Mean of the six dates 2.3, of the others about 1.7 |
| Bessho, Sugimoto, Suzuki 2023, [arXiv 2301.13204](https://arxiv.org/abs/2301.13204) | whole | Same platform, 2018 to 2020, Tuesday to Friday, date moved to the working day before. Buy 3:00, sell 9:55, spread paid: 185 payment days, 60% won, wins to losses 1.46; on other days 41% and 0.51. Sell 9:55, buy back 12:00, only after a rise until 9:00: 113 days, 57%, 2.09. No sizes in money, only curves. One author works at a currency broker |
| Ibaraki University and Monex, 2019, in [ZAi FX](https://zai.diamond.jp/articles/-/319691) | article, by a page reader | August 2010 to July 2018, hourly bars. 7:00 to 10:00 on payment days: up in 58%; Fridays that are payment days, 3:00 or 5:00 to 10:00: up in 63.4%. **Entry at 8:00 or 9:00: nothing sure.** Other days: nothing |
| Krohn, Mueller, Whelan, [version of July 2022](https://www.wu.ac.at/fileadmin/wu/d/ri/isk/VSFX_2022/Paper/Session_III_1a_Krohn__foreign_Exchange_Fixings_Returns_Around_The_Clock_0712.pdf) | sections IV, V, tables I to V | Every day, 1999 to 2019. Yen, long dollar from New York's close to 9:55 and short until 2:00 New York: 5.0 a day on Japanese working days, 1.3 on 304 Japanese holidays (no fixing). Average of all currencies: 2014 to 2019 about a third of 2010 to 2013 (0.6 against 3.5 before the fix) |
| **Against:** a [blog](https://www.pondaichi-act2.tech/gotobi-anomaly-usdjpy-verified/) | by a page reader | Hourly prices, 29 November 2023 to 16 September 2026, 8:00 to 10:00: payment days **-1.9** hundredths of a yen (199 days), other days +1.1 (465 days). After 10:00 until 15:00: -1.3 against +0.6. The only count after publication, and it has the opposite sign before the fix |

Read as a search summary only: Melvin and Prins 2015 on the London fix at month end (direction from the month's share returns; size not found). Not read: Akiyama and others, JAFEE 2021 (Japanese, not found). Kobe thesis 2023: the file forbids copying, left alone. New refusals: `forexfactory.com` and `theinvestorscentre.co.uk` (403).

**In short, for:** a payer with a reason, three groups see it on three sets of years, it vanishes on Japanese holidays. **Against:** in the last ten minutes, where the reason is strongest, the payment days add only about 0.6; the sure results start at 3:00 or 7:00; the daily pattern shrank to a third after 2013; after publication a count finds nothing.

## The calendar

- **Payment day:** the 5th, 10th, 15th, 20th, 25th and 30th; if that is a Saturday, Sunday or day without banks, the last Japanese working day before. Two dates on one day count once. February has no 30th and gets no sixth day.
- **Japanese working days:** written from the law in `r11_calendar.py`: national holidays with their moves, and 2 and 3 January and 31 December, on which banks are closed by law. Checked against the days on which the Ministry of Finance published its bond table (`ext/jgb_mof`, 2000 to 2021): **no day differs.** All of it was known at least weeks before: the two equinoxes are announced in February of the year before, the special days of 2019 and 2020 were law in 2018, those of 2021 in late 2020.
- 2000 to 2014: 1,061 payment days, 71 a year, 332 of them moved; 2,623 other working days. **452 of the payment days are Fridays** (43%), because weekends move to Friday. Fridays have a pattern of their own in two sources, so days are compared within the same weekday and year, never as a plain difference.

**Two further calendars, named with their reason, and what becomes of them:**

| Calendar | Reason | Cases a year | Verdict by the bill, before any price |
|---|---|---|---|
| Last Japanese working day of the month, Tokyo fixing | bills "payable at month end"; highest bar in the source (31st: 4.1) | 12, of them 6.6 payment days anyway | Even 5 a day is 0.6% a year before cost. Shown as one row for the reason, no rule |
| Last working day of the month, London fixing at 16:00 | funds that hold foreign shares renew their currency cover; direction known from the month's share returns | 12 | Even 10 a day is 1.2% a year. Not pursued |

Days after a large move of shares and oil payers: no date known beforehand, or no source that says which days. Not pursued.

## The plan (written before any price)

**Windows, Tokyo time.** Price = close of the last one-minute bar that ends by the named time, at most five minutes old; else the day has no reading.

| | Window | Why this one |
|---|---|---|
| **A, decides** | buy 3:00, sell 9:55, Tuesday to Friday | the rule of the source with the best result; Mondays have no price at 3:00 |
| B, beside it | buy 7:30, sell 9:55, Monday to Friday | the hours in which Tokyo's banks work; no night, no Monday gap |
| C, beside it | sell 9:55, buy back 12:00, Monday to Friday | does it give back? |

A alone decides. B and C explain and cannot save it.

**Comparison days:** all other Japanese working days of the same weekday in the same year. *Extra* = mean over these groups of payment day less other day, weighted by the number of payment days; its error from the spread of single days within the groups (unequal spreads allowed).

**Cost today, a round trip: 0.9 hundredths of a per cent, taken as 1.0.** An international account with raw prices: 0.3 hundredths of a yen spread (broker's table of May 2026, seen in a search summary) is 0.2 at 157 yen, and 7 dollars commission on 100,000 dollars there and back (broker's page, search summary) is 0.7. Japanese houses ask only the spread: [Gaika ex](https://www.gaikaex.com/gaikaex/spread/common_fx/pdf/spread_rate_min.pdf?20260428) 0.1 hundredths of a yen for 99.94% of the time from 30 November to 24 December 2026, all hours; [another](https://www.fxtrade.co.jp/pdf/fxtf_gx_spread.pdf) 0.0 from 9:00 on, but 3.8 (2.4 hundredths of a per cent) from 3:00 to 9:00, which is when A buys. A broker with a minimum fee an order is useless for a small account. No figure for the minute of 9:55 itself was found. Holding over New York's close adds or costs the interest difference for one night (about +0.7 at today's rates, before the broker's cut); left out, and said so.

**Lines for the years to 2014. One missed: dead.**

| | Line |
|---|---|
| 1 | Extra of A at least 2.0 errors above zero |
| 2 | Extra of A at least **3.0** (three round trips) |
| 3 | Payment days themselves, A, above zero at double cost (2.0 a trade) |
| 4 | Extra above zero in both halves, 2000 to 2007 and 2008 to 2014 |
| 5 | Extra against the working days directly before and after (that are no payment days) above zero |
| 6 | On the same days and hours the dollar gains less against euro and pound (their mean) than against the yen |

**If all hold, one read of 2015 to 2021:** extra at least 1.65 errors above zero; payment days above zero after one round trip; and the extra above zero also without 2018 to 2020, which the source has already published. 2022 to 2026 stay closed.

**Shown beside it, no lines:** B, C, month ends, Fridays apart, moved dates apart, payment dates that fall on a Japanese holiday (no fixing, so nothing should happen), the result by year, money a year and largest loss on a fully paid account.

## The files, checked before any return of a special day

Written before the check: the source names no origin and gives bid prices only. One published figure allows a test of exactly our minute: on traded interbank prices, **all** days of 1999 to 2013 together, five minutes long before 9:55 and five minutes short after it gave 1.8 (highest and lowest 1% cut off). The same sum is taken once on our files, all Japanese working days of June 2000 to 2013 together, without any split by kind of day. Between 0.9 and 2.7: the files show the fixing as the traded prices did. Outside: they cannot carry a question of this size, and the round stops.

**Result of that check: sound.** 1.41 (error 0.10) on 3,205 of 3,339 days, against 1.8 in traded prices. The same sum half an hour or an hour earlier or later gives between -0.14 and 0.00. So these bid bars show the fixing at the right minute, a little weaker than the traded prices.

**The site's word on the clock is wrong, and that would have spoilt the look.** It says "Eastern Standard Time without daylight saving". The data keep New York's clock *with* daylight saving (`r11_clock.py`):

| Proof, USDJPY | If the clock is New York's | If the site were right |
|---|---|---|
| minute of the largest jump on US figures (8:30 New York), 2004 to 2014 | 8:30 in every month but one (July 2005, unclear) | 7:30 in summer: never so |
| middle gap to the Federal Reserve's noon rate in summer, 2000 to 2014 | 0.5 to 2.8 | 4.0 to 9.7 |
| the weeks in March and November in which only America has changed its clock, 2007 to 2014 | 0.0 to 4.0 | 3.8 to 25 |

With the site's clock every price of eight months a year would have been taken an hour early: bought at 2:00 and sold at 8:55, before the fixing. Whoever uses HistData files (also the refused request `ma_index_minutes_2012_2015`) must know this.

**From 2019 on the clock changes on Europe's dates, not America's** (five hours behind London): in the weeks between the two changes New York's clock leaves a gap of 2.0 to 17, the corrected one 0.4 to 0.7, in USDJPY and EURUSD alike. This touches about three weeks a year of the years to confirm and none of the years to find. Found after the skeptic had read the page, mended in `r11_bars.py`.

**The other two pairs** (EURUSD, GBPUSD, needed for line 6 only): same clock in every year, summer gap to the noon rate 0.5 to 3.5 against 3.9 to 13.9 under the site's word. Two bars of EURUSD in 2001 carry nonsense (1965, and one below zero); bars under half or over twice the year's middle are left out. AUDUSD was not needed and not loaded.

**Loaded:** 66 files, 0.18 GB, no refusal, nothing of 2022 or later.

**Other faults.**
- Before 2003 the bars are thin: 22 of 60 minutes between 9:00 and 10:00 in 2000, 47 in 2001, 49 in 2002, 57 and more from 2003 on.
- Level against the Federal Reserve's noon rate: middle size 0.5 to 2.9, 99 of 100 days within 2 to 18. Until 2009 our quotes stand 1 to 3 *above* it, from 2011 on a little below. So side or source of the quotes changed about 2010. A constant shift drops out of a move within a day.
- 15 jumps of more than 40 that turn back within a minute, none at a minute the plan uses. The largest moves of the windows fall on known days: 15 September 2010, 18 March, 4 August and 31 October 2011 (the Bank of Japan sold yen), October 2008.
- **Bid only:** if dealers widen their quotes at 9:55 by 1, the bid stands 0.5 lower. That makes A look worse and C better by this much, on all kinds of days. Only a wider quote on payment days than on others would touch the extra; that cannot be seen here. The site's tick files carry both sides; they are outside the approved request.

**One change to the plan, made here before any return of a special day:** at 7:30 quotes come seldom before 2003, so the entry of B may be up to 15 minutes old. A, C and every other price stay at five minutes.

## Cases and chances (to 2014; sizes of moves over all days together, no mean, no split)

| | Payment days asked | without a reading | used | other days used | error to expect of the extra |
|---|---|---|---|---|---|
| A, Tuesday to Friday | 898 | 49, of them 36 in 2000 to 2002 | 849 | 1,950 | 1.25 |
| B | 1,032 | 78, of them 60 in 2000 to 2002 | 954 | 2,380 | 0.83 |
| C | 1,032 | 44, of them 30 in 2000 to 2002 | 988 | 2,472 | 0.85 |

Reasons for no reading: Mondays have no price at 3:00 (134 payment days, never asked for A); the files begin on 31 May 2000; thin quotes before 2003; about one day a year after 2005 (Christmas and New Year, other markets shut). Payment dates on a Japanese holiday, Tuesday to Friday: 14 in fifteen years. Too few to say anything, shown all the same.

| True extra of A | 2 errors (line 1) | 2 errors and 3.0 (lines 1 and 2) |
|---|---|---|
| 6.8, what the source's figures come to | 100 in 100 | 100 in 100 |
| **3.4, half of it** | **76** | **62** |
| 2.5 | 50 | 34 |
| 0.6, what the last ten minutes show in the other source | 6 | 3 |

## The bill, from published figures only (`r11_bill.py`)

Neither paper prints money. From wins to losses, and the size of moves in those years:

- A on payment days of 2018 to 2020: about **2.5** a trade after the interbank spread, other days -4.4, extra 6.8 with an own error of 1.7. More than half of the extra comes from *falls on the other days*, which earn a buyer nothing.
- Ibaraki 2010 to 2018, 7:00 to 10:00, up on 58% of days: about 3 a trade before cost.
- C after a rise until 9:00: about 3.3 a trade on 38 days a year.
- **Money a year on a fully paid account at today's cost: A 1.0%, A and C together 2.0%; at 1.0 more a trade 0.4% and 1.0%.** Swing of such a year 1.5%. Five times the money borrowed would make it 10% with a swing of 7%, if the best published years came back. The daily pattern shrank to a third after 2013, and the one count after publication is negative.
- So at its published best this is **a part for a mixture, not a find.**

## The skeptic on the plan, and the plan as it now stands

[Report](../notes/events_flow-r11_skeptic_plan.md): stands with limits. Clock right in every quarter from 2000 to 2014 against seven shifts, calendar right by hand, estimator without bias (true error 1.23, estimated 1.24), a worthless effect passes lines 1 to 4 in 0.4 of 100. Four musts, all taken over. **No return of a payment day had been seen by anybody when this was written. Where it differs from the plan above, this section counts.**

| | Line, years to 2014, window A | Changed |
|---|---|---|
| 1 | extra at least 2.0 errors above zero | |
| 2 | extra at least 3.0 | |
| 3 | payment days themselves above 2.0 a trade before cost (so above zero at double cost) | said more exactly |
| 4 | extra above zero in 2000 to 2007 and in 2008 to 2014 | |
| 5 | **lines 1 to 4 hold also without 18 March 2011** | new: the states' joint sale of yen that morning (jump of 121 in the bars at 9:00) fell on a payment day, in the rule's favour |
| 6 | the extra against the yen is larger than the mean of the extras of the dollar against euro and pound (signs turned so that a rising dollar is a gain), same groups, only days on which all three pairs have a reading (836 payment days, 1,907 others) | was open to two readings |

- **Neighbour days are shown, no longer a line:** same weekday and year, comparison days cut to those next to a payment day. 71% of the other days are such neighbours, so it is no hurdle; and any other way of pairing confuses Fridays with payment days.
- **What a miss means, fixed now.** 1, 2, 4 or 5 missed: no extra shown, dropped. Only 3 missed: perhaps an extra, but nothing to earn, dropped all the same. Only 6 missed: a dollar effect, not the importers; dropped, and said so.
- **Shown beside it:** B, C (with and without 15 September 2010, the sale of yen after 9:55), month ends, Fridays apart, moved dates, holidays, by year; the extra of June 2000 to July 2010 apart, **which no source has read for this window**; without 2008; without the five largest moves of either sign.
- **The read of 2015 to 2021 is a check, not a confirmation on unseen years:** the sources have read 2010 to 2020; only 2021 is fresh. With an extra at a third of its old size it passes about 1 time in 5.

**Chances again, with line 3** (the skeptic's made-up worlds):

| True move on payment days / other days | lines 1 and 2 | line 3 | lines 1 to 4 |
|---|---|---|---|
| 2.9 / -3.9, the published size | 100 | 84 | 84 |
| **1.45 / -1.95, half of it** | 63 | 28 | **26** |
| 3.4 / 0, the same extra, all of it on payment days | 60 | 94 | 60 |
| 0 / 0 | 0.6 | 1 | 0.4 |

So the 62 in the table above is too kind: **half the published size would pass in 26 of 100.** That is under the handbook's 50, but at full size it is 84. With fat tails the published figures come to 2.2 and 6.1 instead of 2.5 and 6.8.

## Ideas and decisions

| Card | Lead's order | In a line |
|---|---|---|
| [`ef_gotobi_fix`](../../../ideas/ef_gotobi_fix.yaml) | 1, one look at 2000 to 2014 | dollar into the Tokyo fixing on payment days; 1 to 2% a year at the published best |
| month end, Tokyo and London fixings | not put forward | 12 days a year: 0.6% and 1.2% a year at sizes nobody has shown |

**Advice:** take the look, because the files lie here, no closed year is touched and it costs minutes; expect a small part at most. Odds: 1 in 3 that lines 1 and 2 hold, 1 in 6 that all six do, 1 in 20 that anything is left for a small account after the read of 2015 to 2021.

## The head's word before the look (1 January 2027, no return of a payment day seen)

1. **Approved:** `r11_look.py --approved`, once, June 2000 to 2014, window A decides, the six lines as they stand in "the plan as it now stands".
2. What stands beside it (B, C, parts, years) decides nothing and is no second chance. If A misses and C shines, the words are "C was not asked".
3. Tick files with bid and ask: not now. Only if all six lines hold do I approve a small sample, and then on years to 2014.
4. Even if all hold: 1 to 2% a year on a fully paid account is a part for a mixture. Nobody calls it a strategy that beats the market.

## Results: the one look (1 January 2027, 12:30 UTC, plan `3a2fc2ec`)

**All six lines hold.** Full output: [look](../notes/events_flow-r11_look.txt). Sizes in hundredths of a per cent.

| | Line, window A, June 2000 to 2014 | Asked | Found | |
|---|---|---|---|---|
| 1 | extra of payment days over other days, in errors | 2.0 | 4.14 | holds |
| 2 | the extra itself | 3.0 | 5.50 (error 1.33) | holds |
| 3 | payment days themselves, before cost | 2.0 | 7.05 (error 0.95) | holds |
| 4 | extra in 2000 to 2007 and in 2008 to 2014 | above 0 | 3.2 and 7.7 | holds |
| 5 | lines 1 to 4 without 18 March 2011 | the same | extra 5.17, 4.02 errors, payment days 6.72 | holds |
| 6 | extra against the yen over that against euro and pound | larger | 5.50 against 1.39 and 1.56 | holds |

**Money on a fully paid account, one round trip at 1.0: 3.6% a year (2001 to 2014), largest loss 3.3%** (running sum of finished trades; the loss inside a night was not measured). By year 2000 on: 1.5, 0.7, 0.4, 3.2, 4.2, 4.8, 3.6, -0.9, 4.0, -0.8, 5.5, 8.9, 3.8, 9.3, 3.2.

**Two sentences belong to this money.** It charges today's cost to old years; with the higher costs of those years (the skeptic's assumption) it is 2.9%. And the sources' figures for 2018 to 2020 come to about 1% a year: **that is the size to expect, not 3.6%.**

**The cleanest part:** June 2000 to July 2010, which no source had read for this window: extra 4.55, error 1.67, payment days 5.0.

**Beside it, without a say:**

| | Extra | Error | |
|---|---|---|---|
| B, 7:30 to 9:55 | 2.1 | 0.8 | smaller than A |
| C, 9:55 to 12:00, dollar's move | -1.9 | 0.8 | it gives back more on payment days |
| A, neighbour days only | 5.3 | 1.4 | |
| A, Fridays / Tuesday to Thursday | 6.1 / 5.0 | 2.3 / 1.4 | not a pattern of Fridays |
| A, without moved dates | 4.9 | 1.2 | |
| A, without 2008 / without the five largest moves of either sign | 4.7 / 4.6 | 1.2 / 1.2 | |
| A, month ends that are no payment days (61) | -2.0 | 5.1 | says nothing |
| A, payment dates on a Japanese holiday (13) | mean -0.6 | 6.7 | says nothing; promised in the plan, forgotten in my program, taken by the skeptic |

**The yardstick that hurts:** buying on *every* Tuesday to Friday would have made about the same money at a cost of 1.0 (3.5% a year), because other days rise by 0.8 and there are three times as many. At a cost of 2.0 it is 1.6 against 3.0. The payment days matter because they save three quarters of the trades.

## The skeptic on the result

[Report](../notes/events_flow-r11_skeptic_result.md), 52 figures, all entered as checks. **Stands with these limits; no error found.** Calendars shifted by one to four days show nothing at two errors; of 5,000 calendars drawn by lot none reaches 5.5; buying at 3:05 or 3:30 still gives 5.2 and 4.5, so a single bad quote did not make it; without the ten best days 4.0.

**What he took away is the reason.** The extra arises from 3:00 to 9:00 (6.1, error 1.2). In the last 55 minutes, when banks should be buying, it is -0.6 (0.7). In the four hours before we buy it is already 5.7 (2.1). Only the larger give-back just after 9:55 fits the story. So "importers' orders push the dollar into the fixing" is **not shown**. Others who buy ahead of a known date would leave the same trace, and that ends sooner once everybody knows. **No earlier hour of purchase may be tried on these years:** it was seen here.

## The recomputation

[Report](../notes/events_flow-r11_checker.md): own code from the raw files, own clock, calendar from the ministry's days. Extra 5.496, error 1.327, payment days 7.049, every line and every year of money the same. One payment day by hand (2 May 2012): -2.12 on paper, -2.12 in the program. Both use the same files, so a fault of the source would show in neither.

## Corrections to the sections above (they are left as written)

- "Wider quotes at 9:55 make A look worse and C better": **wrong for C.** C sells at the bid of 9:55, so a wider quote makes it look worse too. For A the measured move is bid less bid; what comes off is the whole spread at 3:00, and wider quotes at 9:55 work against the gain.
- In the sources, "the daily pattern shrank to a third after 2013": the average of all currencies fell to a fifth before the fixing and to a third after it.
- The blog's count runs from 8:00 to 10:00, hours in which our years show little extra either. It is weaker evidence against window A than the first part of the page makes it.

## A lesson for the desk: a source's word about its own clock is a claim

HistData states on two pages (FAQ and file specification) that its files keep "Eastern Standard Time without daylight saving". They do not: New York time with daylight saving to 2018, changed on Europe's dates from 2019 on. An official rate taken at a known minute (the Federal Reserve's noon rate) proved it in a minute of computing: gap 0.5 to 2.8 against 4.0 to 9.7. With the site's word we would have sold at 8:55 all summer and read a different question. **Before any minute data are used: compare them with an official price of a known minute, for summer, winter and the weeks between the two clock changes, year by year.**

## What the next step should be (the head decides)

**May be said:** from June 2000 to 2014 the dollar rose more against the yen between 3:00 and 9:55 on payment days than on other days; no error was found; worth one check on 2015 to 2021. **May not be said:** confirmed, tradable today, beats the market, 3.6% a year to expect, caused by importers.

**The read of 2015 to 2021, mended before anybody has seen a figure of it.** Same rule A, same estimator, once:

| | Line | Changed |
|---|---|---|
| a | extra at least 1.65 errors above zero | |
| b | payment days at least **3.0** a trade before cost (about 1.2% a year after it) | was "above zero after one round trip": a worthless rule meets that in 43 of 100 |
| c | extra above zero also without 2018 to 2020 | |

- **24 June 2016, the morning of the British vote, is a payment day.** It stays in the deciding figures, whatever it did; the result without it stands beside them.
- **Files first, without any split by kind of day:** the clock of the three pairs is checked for 2015 to 2021 (middle gap to the noon rate 1.3 or less in every year and season, with the mended clock). The five-minute sum at 9:55 is shown and stops nothing, since the sources say it shrank.
- **What a miss means:** a or c missed: the pattern did not last, closed. Only b missed: perhaps still there, too small to earn, closed as a strategy.
- It is a check and not a proof: the sources read 2015 to 2020. Only 2023 and later can show whether it outlived its publication, and those years are closed.
- Chance to pass a, c and the old, softer b (the skeptic's made-up worlds): at the size found here 94 to 100 in 100, at half 48 to 75, at a third 29 to 43, without any effect 4 to 5. With the new b all of these are lower; not computed.

**The tick sample, if the head allows it:** USDJPY, one month a year from 2003 to 2014 drawn by lot, 12 files, only the spread at 3:00 and 9:55, payment days and other days apart. It decides the cost, not the effect.

**Lead's odds now:** 1 in 2 that the read of 2015 to 2021 passes, 1 in 6 that a small account has something left from it today.

## The frozen plan for 2015 to 2021 (ordered by the head on 1 January 2027)

[`ef_gotobi_fix_later`](../../../../next-level/prereg/ef_gotobi_fix_later.md) replaces the sketch above. Same rule, lines a, b, c, three words fixed beforehand. No return of a payment day after 2014 was computed for it.
- **Files checked first:** clock right in every year and season, also after 2019; one day a year without a trade; nothing stops the read ([output](../notes/events_flow-r11_later_checks.txt)).
- **Chances in 100 of "held":** 99 at the size of 2000 to 2014, 56 at half, 20 at a third, 1 without an effect, 27 to 31 at the sources' 2.5 a trade, because line b is meant to fail there. If the morning of the British vote cost 250, an example and no figure anybody looked up, half the size would hold in 32 instead of 56.
- **New beside the old years** (proof of the program, every figure of the look again): largest loss with falls inside the night 4.3%. Buying on every Tuesday to Friday made as much money, 3.5%, but with a loss of 16.3%; its ratio above bills is 0.41 against 0.80 when idle money earns nothing.
- **Skeptic on this plan, one pass** ([report](../notes/events_flow-r11_skeptic_later.md)): rule, lines and chances sound; six musts on what happens when something goes wrong, all taken over: the weaker word counts if the two programs differ, our program runs first and his unchanged after it, one way to mend a fault, a start mark, prices pinned, one yardstick named.
- **Tick files:** request [`ef_fx_ticks_spread`](../../../data_requests/ef_fx_ticks_spread.yaml) lies ready, program `r11_ticks.py` refuses until it is approved.

## The head's order for the later years (1 January 2027)

The plan [`ef_gotobi_fix_later`](../../../../next-level/prereg/ef_gotobi_fix_later.md) is read and accepted as it stands, with line b at 3.0 and 24 June 2016 inside. I order the one read of 2015 to 2021 by an `rc-checker` who had no part in this round, in the order of its section 7. Tick files (`ef_fx_ticks_spread`, 2010 to 2021, spread only) are approved for the case "held" and for no other. 2022 to 2026 stay closed whatever comes out.

**The read was made the same day, once: HELD on the later years.** Extra 5.67 (error 1.45, t 3.91), payment days 5.73 a trade, extra without the years of the sources 5.16 (t 2.55); two programs, same 427 days, same word, also without 24 June 2016. After one round trip of 1.0: 2.9% a year on a fully paid account, above zero in each of the seven years, largest loss 1.5% on finished trades and 2.7% inside the night. Output: [`read.txt`](../../../../next-level/results/ef_gotobi_fix_later/read.txt), [`READER.md`](../../../../next-level/results/ef_gotobi_fix_later/READER.md).

## After the read of 2015 to 2021: the cost, and the plan for 2022 to October 2026

Result page: [`ef_gotobi_fix_later`](../../../../next-level/results/ef_gotobi_fix_later/RESULT.md). Word: **held on the later years.**

**The cost** ([output](../notes/events_flow-r11_ticks.txt), twelve months of bid and ask by lot). On payment days of 2014 to 2021 the spread at 3:00 was 0.28 in the middle and 0.58 on nine of ten days, at 9:55 0.28 and 0.54; other days the same. With a fee of 0.70 a small account pays 1.0 in the middle and 1.3 on nine of ten days, far under 2.9. Until 2013 the spread alone was 2.0 to 3.6: the money shown for 2000 to 2014 was not to be had. Not covered: which house it is, storms, slip.

**The plan** [`ef_gotobi_fix_now`](../../../../next-level/prereg/ef_gotobi_fix_now.md), program `r11_now.py`. Same rule, cost 1.3; words STILL ALIVE, WEAKER, GONE in numbers; the years since February 2023 can take STILL ALIVE away; 13 official days of intervention named, 14 windows, 8 of them payment days, all in the deciding figure. Chances of STILL ALIVE: 85 at the size of 2015 to 2021, 30 at half, 13 at a third, 1 at nothing, 6 if it died with its publication.
**Skeptic, one pass** ([report](../notes/events_flow-r11_skeptic_now.md)): rule, lines and words tight; seven musts on the files, all taken over: a load counts only when closed, 2026 as one file is foreseen, files compared with what was loaded, a stop ends the plan, the clock is checked by month, how idle money is counted stands in the text, 14 windows and not 13.
No page, size or file of the source for 2022 or later was opened.

## The head's order for 2022 to October 2026 (1 January 2027, before any price of these years)

1. **Closed years are opened** for the plan [`ef_gotobi_fix_now`](../../../../next-level/prereg/ef_gotobi_fix_now.md), as it stands. The rule held twice, its cost is measured and can be paid, and its publication lies inside these years: nothing else can say whether it lives.
2. **Idle money:** I decide for the desk's rule that holds for every record (`docs/RESULTS.md`): it earns the bill rate, on payment days nothing. That is softer than in the plan before, and I know it. The reason is that A17 is to be the same for all strategies; the harder figure is printed beside it and goes into the first paragraph of the result.
3. Interventions stay in the deciding figure.
4. `ef_gotobi_fix_later` is **not** named Passed before this read, whatever its figures meet.
5. The read is made by an `rc-checker` who had no part in this round nor in the read before, in the order of section 8.


**The read of 2022 to October 2026 was stopped by a file check, before any return** (1 January 2027): 44 of 199 asked days of 2023 have no price, 5 in 100 were allowed. Clock, gaps to the noon rate and false jumps are in order; 2022, 2024, 2025 and 2026 pass. By section 5 and 7 of the plan this ends `ef_gotobi_fix_now`: **no word, neither for nor against the rule.** Output: [`read.txt`](../../../../next-level/results/ef_gotobi_fix_now/read.txt). No figure of these years is known to anybody here, so a new plan may be written; it says in its first lines that it is the second attempt and why.

## Why the first attempt at 2022 to October 2026 was stopped, and the second plan

**The cause, by the times of the bars alone** ([count](../notes/events_flow-r11_cover.txt); `r11_cover.py` loads the time column and no other): **whole hours are missing in the source's file. It is not our reading.** From late February to late July 2023 about every second hour between 18:00 and 9:00 Tokyo time has no bar. On 43 of 44 days the hour before 3:00 is gone, on one the hour before 9:55. Nothing is doubled there, the clock is right. Of the asked days of 2023, 9 of 60 payment days and 35 of 139 others have no price: not alike.

**The second plan** [`ef_gotobi_fix_now2`](../../../../next-level/prereg/ef_gotobi_fix_now2.md), program `r11_now2.py` around the unchanged `r11_now.py`. Missing minutes of seven month files (February to July 2023, October 2024) are built from the same source's ticks; the 5% by year stays; new checks that both kinds of day miss alike and that ticks equal bars; a stop ends the question for good, in the program too. On twelve open months every one of 359,180 common minutes is equal. Chances move by at most one point.
**Skeptic, one question** ([report](../notes/events_flow-r11_skeptic_now2.md)): no change lets knowledge in or makes a good word easier. Three musts, taken over: months go by the file's clock (1 March lies in the file of February), a stop leaves a mark that no note opens, and the page says that the new limits were set with the counts known.
**Warning:** in the open months the ticks never hold a minute that the bars lack. The hours may be missing there too.

**The branch, ordered by the head on 1 January 2027, after the cause was known and before any price of these years was seen:** if after filling only counts of days are missed, in 2023 or in all, 1 March to 31 July 2023 is left out whole, both kinds of day, and all checks run again; one more miss ends the question. Every other check stops at once. It leaves 273 of 298 payment days, 205 of 230 since February 2023.
**Skeptic on the branch alone** ([report](../notes/events_flow-r11_skeptic_branch.md)): no return can open it. Four musts, taken over: what it does to the chances (two to three points less where the trade lives, up to two more where it is weak), the largest loss is on the kind side, wrong files are refused before the start mark, the order stands here and in the journal. Beside the result everything is shown once more with the 41 days of the span that have a price.

## The head's order for the second and last attempt (1 January 2027, before any price of 2022 or later)

Plan [`ef_gotobi_fix_now2`](../../../../next-level/prereg/ef_gotobi_fix_now2.md), read and accepted as it stands, with the branch I ordered and with its sentence that the branch is not wholly free of favour: it gives up to two points back where the trade is weak. 28 July 2023 stays left out with the span and is shown alone; the dates were mine and I do not trim them now that somebody has remembered what happened that day. The read is made by an `rc-checker` who had no part in the round nor in the two reads before. There is no third attempt.

**The read was made the same day, once: WEAKER.** By the branch, 273 payment days: extra 1.15 (error 2.14), payment days 1.74; since February 2023 0.70 and 0.53. All three lines missed, in two programs. 0.25% a year at the measured cost, all of it from 2022. [`RESULT.md`](../../../../next-level/results/ef_gotobi_fix_now2/RESULT.md).

## Feedback of the head

**Closed on 1 January 2027: a real pattern that has nearly gone.** It is the first rule of this center that passed a look, an attack and a frozen read on later years, and it died on the next ones.

- **Very good:** the clock. The source's own word about it was wrong, and the whole round would have been noise. The cost measured on ticks before the last years were opened. Every outcome worded before it was known. The own warning that the ticks would not fill the holes.
- **Good:** the file check that stopped the first attempt. It cost an hour and kept a year with holes, just the one of the publication, out of a verdict.
- **Weak:** the check should have been tried on the times of the bars before the first freeze; that needs no price. And the page's "nothing is doubled" was wrong, 355 minutes are.
- **The first odds were 1 in 12** that a small account earns something worth having. After two good reads the lead stood at 1 in 3 and I hoped for more. The first odds were the better ones, as with the low bids.
- **What we know now:** a published pattern with a known date and no wall around it does not wait for us. Ask of the next one: what keeps others from taking it?
- **Where next:** not here. The unchanged rule may be looked at again on days to come, not before the end of 2028, and only if somebody asks.

