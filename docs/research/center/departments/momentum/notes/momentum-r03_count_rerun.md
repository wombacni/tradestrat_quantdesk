# momentum-r03: counts before the rerun of the best three

Quant, 29 December 2026. **Counts only: names picked and their doubts. No later return of a pick was computed or printed.**
Rule as frozen: S&P 500 members, best three by the past six months, signal at the last close of a month, fill at the next close, held six months.
Old = `run.load("2021-12-31")`, new = panel (repaired, `meta.json` 38930961ddc7, code 1573955b852a). **Repeated after the repair: no figure of sections 1 to 4 moved** against the first run (4cf283364088).
Code: `scripts/research/center/momentum/r03_count_rerun.py` (matrices: `r03_wide.py`), settings `config/research/mo_small_leaders_count.yaml`.
The same company in both sources is found by equal daily returns, not by symbol.

## Answer

1. **The old test saw about half of the index in its early years:** 48 to 55% of the members in 2000 to 2005, 58 to 68% in 2006 to 2010, 73 to 85% in 2011 to 2015, 91% in 2016, 99% from 2019. The new panel ranks 497 to 504 of 500 to 505 in every year.
2. **So the rerun is mostly another book until 2015.** July 2000 to 2015: 298 of 558 picks alike (53%); 2016 to 2021: 209 of 216 (97%).
3. **The only reason that counts is a missing price:** 262 of 267 new picks had no price in the old source; 4 lacked the full half year, 1 was a near tie. None differs by membership or by ranking value. Of 508 picks rankable in both, 5 differ by more than a point in the half year.
4. **The seven mended days change no pick.** They change 28 ranking values, the best of them on place 6. They matter only for what a holder of such a name earned.
5. **The new picks are clean:** 849 picks, no jump, spike, huge or over-the-counter mark in the half year, on the signal or the fill day; every fill day has volume; never two classes of one company among the three.
6. **55 picks end while held, all by takeover,** 54 with a known payment, 1 with the payment missing (2015). No bankruptcy, no delisting for cause, no move over the counter among the three best. The choice of the loss table therefore hardly matters for this rule.

## By year (three picks a month end)

| Year | Members ranked, new | old | Share old | Picks alike / all | New picks the old source had no price for | Other reasons | Taken over while held |
|---|---|---|---|---|---|---|---|
| 1998 (from June) | 497 | - | - | - / 21 | - | - | 0 |
| 1999 | 499 | - | - | - / 36 | - | - | 3 |
| 2000 | 498 | 242 | 48% | 5 / 18 (from July) | 13 | 0 | 5 |
| 2001 | 497 | 250 | 50% | 14 / 36 | 22 | 0 | 3 |
| 2002 | 500 | 258 | 52% | 13 / 36 | 23 | 0 | 2 |
| 2003 | 500 | 266 | 53% | 11 / 36 | 25 | 0 | 0 |
| 2004 | 499 | 270 | 54% | 16 / 36 | 20 | 0 | 3 |
| 2005 | 499 | 275 | 55% | 23 / 36 | 13 | 0 | 1 |
| 2006 | 498 | 289 | 58% | 21 / 36 | 15 | 0 | 3 |
| 2007 | 498 | 301 | 60% | 24 / 36 | 12 | 0 | 3 |
| 2008 | 498 | 315 | 63% | 15 / 36 | 21 | 0 | 2 |
| 2009 | 500 | 331 | 66% | 17 / 36 | 19 | 0 | 0 |
| 2010 | 499 | 342 | 68% | 24 / 36 | 12 | 0 | 2 |
| 2011 | 499 | 365 | 73% | 16 / 36 | 18 | 2 half year not full | 10 |
| 2012 | 498 | 393 | 79% | 23 / 36 | 13 | 0 | 3 |
| 2013 | 498 | 401 | 80% | 35 / 36 | 1 | 0 | 0 |
| 2014 | 500 | 410 | 82% | 19 / 36 | 17 | 0 | 4 |
| 2015 | 500 | 425 | 85% | 22 / 36 | 14 | 0 | 5 (1 payment missing) |
| 2016 | 503 | 458 | 91% | 31 / 36 | 3 | 2 half year not full | 3 |
| 2017 | 503 | 475 | 94% | 36 / 36 | 0 | 0 | 0 |
| 2018 | 504 | 484 | 96% | 35 / 36 | 1 | 0 | 1 |
| 2019 | 502 | 499 | 99% | 36 / 36 | 0 | 0 | 2 |
| 2020 | 504 | 501 | 99% | 36 / 36 | 0 | 0 | 0 |
| 2021 | 504 | 501 | 99% | 35 / 36 | 0 | 1 near tie | 0 |
| all | | | | 507 / 774 | 262 | 5 | 55 |

Month ends with all three alike 101 of 258, two 71, one 62, none 24. The mended table is identical. Counts of picks are not independent: a name stays among the three for several months.
Month ends and sessions are the same days in both sources (0 of 264 differ).

## What the frozen rule leaves open on the new panel (to be fixed in the note of the rerun)

1. **After a takeover.** The old code keeps the last price less the loss as dead money, without interest, to the end of the six months. Keep it: 55 picks (6%) are concerned. New is that the payment is known (old: last price).
2. **One payment missing** (2015): the panel books 0% on the last close. Say so.
3. **Share classes.** The frozen rule ranks lines, not companies. 4 to 10 members a month belong to companies with two ranked classes; 3 of 849 picks were not the panel's `primary` class. Leaving `primary` out keeps the rule as frozen.
4. **Near ties.** No exact tie of place 3 and 4, but in 52 of 283 month ends they lie within one point: rounding of a source can swap a name there.
5. **Listed within the half year:** 1.4 members a month have no price at the start and are not ranked, as in the old code (`short = False`).
6. **One pick was a member at the signal and no longer at the fill.** The frozen text takes members of the signal day.
7. **SPY and bills before 2000.** The old store begins in January 2000. The bought funds hold SPY from 31 December 1997; T-bills are there.
8. **First start.** First ranking possible at the end of June 1998 (base 31 December 1997), all six parts from December 1998. 1998 has few vanished companies; begin in 1999.
9. **C cut to the names B could price** is well defined by return identity; from 2000 to 2015 it leaves out about 45% of the picks of C.

## 5. How far the books can lie apart by chance

Asked for by the lead for the plan of the rerun. **Taken only from the half year before each month end:** names held in the six parts after that month's renewal (a third of a sixth each, ended names as idle money), daily returns to that close, every mean out. No return after a month end entered, no mean left the function (`apart`).
B = old prices, C = panel, cut = C ranked only among names B could price. Before the month of January 2001 B has no six parts, so spans from 1999 have no figure for it.

Swing a year of the difference (root mean square); then the error of a yearly mean, alone and times 1.25, in points:

| Held | Years | C less B | C less cut | cut less B | C less SPY | B less SPY | Book of C not in B |
|---|---|---|---|---|---|---|---|
| Jan 1999 to May 2001 | 2.4 | - | - | - | 35.8; 23.0, 28.8 | - | - |
| **Jun 2001 to 2014** | 13.6 | **15.6; 4.2, 5.3** | 15.6; 4.2, 5.3 | 1.7; 0.5, 0.6 | 22.7; 6.2, 7.7 | 22.1; 6.0, 7.5 | **46%** |
| Jan 1999 to 2015 | 17.0 | - | - | - | 24.6; 6.0, 7.5 | - | - |
| Jun 2001 to 2021 | 20.6 | 13.0; 2.9, 3.6 | 12.9; 2.9, 3.6 | 1.5; 0.3, 0.4 | 21.7; 4.8, 6.0 | 21.4; 4.7, 5.9 | 34% |

By year held 60 to 69% of the book differs in 2001 to 2004, 25 to 59% in 2005 to 2012, 16% in 2013, 40% in 2014 and 2015, 18% in 2016, 0 to 3% after.

**The cut answers one question sharply:** cut less B has an error of about half a point, so "is the other price source to blame" can be told. "Did the missing companies flatter" (C less cut) is as blurred as C less B itself.

**Chance in 100, C less B, June 2001 to 2014** (error alone; times 1.25):

| True difference a year | 0 | -1 | -2 | -3 | -4 |
|---|---|---|---|---|---|
| two-sided 95% interval wholly below zero | 2; 2 | 4; 4 | 7; 6 | 11; 8 | 15; 11 |
| measured -1 or lower | 41; 43 | 50; 50 | 59; 57 | 68; 65 | 76; 71 |

So "flattered" cannot be shown by an interval, and a measured -1 says next to nothing: it comes in 41 to 43 of 100 cases with no difference at all.

**Chance in 100 that the book's measured Sharpe ratio falls below SPY's** (error alone; times 1.25):

| Span | Correlation | Error of the difference | true 0.50 against 0.40 | 0.45 against 0.45 | 0.35 against 0.45 |
|---|---|---|---|---|---|
| Jan 1999 to May 2001 | 0.65 | 0.54; 0.67 | 43; 44 | 50 | 57; 56 |
| Jan 1999 to 2015 | 0.71 | 0.19; 0.23 | 30; 33 | 50 | 70; 67 |

Formula of Jobson, Korkie, Memmel (from memory). The error hangs on correlation and years; the book's swing (46% to May 2001, 34% to 2015; SPY 22 and 20%) cancels out.

**Which way the estimate is off: probably a little too high.** A held name swings 61% a year in the half year before its choice and 55% in windows that end five months later: the rise itself is a wild time. Names bought before a takeover also calm down. Against that: losses come in clusters and months are not independent, for which the 1.25 stands. The 12 widest of 252 windows carry 25% of the variance; the normal approximation is fair, not exact. Differences are arithmetic, not compounded.
