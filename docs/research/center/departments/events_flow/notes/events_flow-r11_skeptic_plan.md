# events_flow-r11: the skeptic on the plan (1 January 2027)

Before any return of a payment day. I computed sizes of moves over all days together (to 2014), calendars, and made-up moves laid on the real calendar. No signed mean of any kind of day, no price of 2015 or later. Scripts: scratchpad `ef11/skeptic` (`a.py`, `sim.py`, `cal.py`, `bill.py`). All sizes in hundredths of a per cent.

**Verdict: stands with these limits.** Clock, calendar and estimator are sound. Four sentences must be fixed before the run; none needs new data or more than minutes.

## MUSTS

**1. Line 5 can be computed in three ways, and they disagree.** (computed)
- "The working days directly before and after" does not say: same weekday and year as in line 1, all neighbours pooled, or each payment day against its own neighbours.
- 410 of the 849 payment days are Fridays. Their neighbours are Thursday and Monday, and Monday has no price at 3:00. So the pooled and the paired form mostly set Fridays against Thursdays. The page itself says Fridays have a pattern of their own.
- Made-up worlds **without** any payment-day effect, all Fridays 5 higher: the pooled form passes in 91 of 100, the paired in 95, the form within weekday and year in 50, as it should. All Fridays 5 lower and a true extra of 3.4: the paired form stops a good rule in 12 of 100.
- The form within weekday and year is clean but hardly a hurdle: 1,389 of the 1,950 other days (71%), and 247 of the 265 other Fridays, *are* neighbours. In no made-up world did it fail once lines 1 and 2 held.
- *Settle:* name the form within weekday and year (`next_to_pay` in `r11_calendar.py`) and say that it adds little, or show it without a line.

**2. Line 6 can be read in two ways, and the plain reading is the wrong one.** (reasoned from the plan's own facts)
- "On the same days the dollar gains less against euro and pound than against the yen" reads as the plain mean on payment days. The source finds a yen pattern into 9:55 on **every** day, so a worthless payment day can pass.
- Bid prices turn the other way in EURUSD and GBPUSD. If quotes widen by 1 at 9:55, the dollar looks 0.5 weaker against the yen and 0.5 stronger against the euro: 1.0 against the rule. In the *extra* (payment less other days) this drops out.
- *Settle:* "extra of A for USDJPY larger than the mean of the extras of the dollar against euro and pound, signs turned, on days on which all three have a reading". Only USDJPY lay in the store when I looked; run `r11_clock.py` on the other two before line 6.

**3. The table of chances leaves out line 3, which is the hardest line.** (computed)
- By the page's own bill more than half of the published extra is *falls on other days*. Line 3 asks the payment days themselves for more than 2.0.

| True payment day / other day | lines 1 and 2 | line 3 | lines 1 to 4 |
|---|---|---|---|
| 2.9 / -3.9 (published, spread added back) | 100 | 84 | 84 |
| 1.45 / -1.95 (half of it) | 63 | 28 | **26** |
| 3.4 / 0 (same extra, all on payment days) | 60 | 94 | 60 |
| 0 / -3.4 (only other days fall) | 63 | 1 | 1 |
| 0 / 0 | 0.6 | 1 | 0.4 |

- So "62 in 100 at half the published size" is 26. The line is right (only payment days earn money), but a miss does not say that the effect is absent.
- *Settle:* put line 3 into the table, and write now what each miss means: 1, 2 or 4 missed = no extra shown; only 3 missed = perhaps an extra, but nothing to earn.

**4. One day of state intervention lies on a payment day, inside A.** (calendar computed; the event is public knowledge and named on the page)
- 18 March 2011 is the payment day for Sunday the 20th. The joint sale of yen began about 9:00 in Tokyo (from memory, check the hour), in the rule's favour, and has nothing to do with importers. The page names the day among the largest moves, but not that it is a payment day.
- A single payment day of 300 moves the extra by 0.35 and that of 2008 to 2014 by 0.70. Line 2 stands at 3.0.
- 15 September 2010 is a payment day too; that sale came after 9:55 (from memory) and so spoils C, not A.
- *Settle:* fix now that lines 1 to 4 must also hold without 18 March 2011, and show C without 15 September 2010.

## SHOULDS

1. **Say which years are fresh.** Ibaraki read August 2010 to July 2018, Bessho 2018 to 2020. Of 2015 to 2021 only 2021 was read by neither; "without 2018 to 2020" leaves 2015 to 2017, which Ibaraki saw in 7:00 to 10:00. The second read is a check, not a confirmation on unseen years. The freshest part for window A is 2000 to July 2010 (only the last five minutes are known there, from Ito and Yamada): show the extra of those years apart.
2. **Say how 2008 is shown.** It carries 26% of the squared error, 2009 13%, 2011 9%. It does not decide alone (error 1.25 with it, 1.16 without), but write down now: the extra without 2008, and without the five largest moves of either sign. No line, no other weighting afterwards.
3. **Line 1 is nearly empty beside line 2.** Two errors are 2.5, line 2 asks 3.0. Once line 2 holds, line 1 failed in 5 of 100 worthless worlds and in none with an effect. Harmless; do not count it as separate evidence.
4. **Chance of the second read.** About 420 payment days at an assumed swing of 18 give an error near 1.2, so it needs an extra of 2.0. At a third of the old size (about 1) it passes in roughly 1 of 5. Put it on the page.
5. **The published size is softer than 6.8.** A factor of 1.46 on 185 trades is compatible with 1.1 to 2.0 by luck alone. With fat tails the same factors give 2.2 and 6.1, not 2.5 and 6.8. Other days at -4.4 also sit badly with the third source, which has the dollar *rising* into 9:55 on all working days.
6. Small: the summer gap to the Federal Reserve's rate runs from 0.5 (2013), not 0.6. Before 2004 the table of US figures is noise; the page rightly claims it only from 2004.

## Checked and found sound

- **Clock, every year from 2000.** (computed) Against the Federal Reserve's noon rate the New York clock is the best of seven shifts (-3 to +3 hours) in **every quarter** from 2000 to 2014: gap 0.0 to 4.3, one hour off 2.0 to 16.3. For 2000 to 2002: 0.8 to 2.8 against 4.5 to 9.7. By month one exception, October 2006. The week's first bar stands at the same file hour in summer and winter in every year (19:00 to 2002, 17:00 after), as only a New York clock does.
- **Bar label = start of the bar.** The jump on US figures sits in the bar labelled 8:30 (4.9 and 5.1 against 1.8 and 1.7 a minute before), the one at 10:00 likewise. `price_at` at 9:55 takes the bar 9:54 to 9:55; checked on 15 July 2010. From 2003 on the bar that ends at 9:55 is the largest around the fixing; in 2000 to 2002 it does not stand out.
- **Calendar.** Ten months by hand, among them May and September 2009, March 2011, both turns of the year 2002/03 and 2003/04: right. 1,065 due dates, 4 fall on the 30th of the month before (30 Dec 2002, 30 Apr 2004, 30 Apr 2010, 30 Dec 2013), 1,061 days. Agrees with the ministry's days.
- **Estimator.** All 60 groups are filled: at least 4 payment days and 10 other days, Fridays at least 11 and 10. The feared groups of one or two days do not exist. In made-up worlds with fat tails and the real yearly swings: no bias (-0.05 to 0.01 at zero effect), true error 1.23, estimated 1.24.
- **False alarms.** A worthless effect passes lines 1 to 4 in 0.4 of 100.
- **Bill.** The source defines its factor as sum of gains over sum of losses, as the program does. 7 dollars on 100,000 is 0.7 and 0.3 hundredths of a yen at 157 is 0.2: right. At a house that asks 2.4 at 3:00, half of it is paid: about 1.2, near the assumed 1.0. "A part for a mixture, not a find" is fair.
