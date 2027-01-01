# events_flow-r11: the days on which a fixing must be large

Stage: `scouting`, opened 1 January 2027. Lead: `rc-lead`. **The sections down to "What the sources already say about the size" were written before any price was opened.** 2022 to 2026 are closed and not loaded.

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
