# momentum-r03: counts before the rerun of the best three

Quant, 29 December 2026. **Counts only: names picked and their doubts. No later return of a pick was computed or printed.**
Rule as frozen: S&P 500 members, best three by the past six months, signal at the last close of a month, fill at the next close, held six months.
Old = `run.load("2021-12-31")`, new = panel (`meta.json` 4cf283364088, code 0182bf207b5a, before the repair of units and nine endings; **not repeated on the repaired panel**, SAVE came first. The repair touches neither prices nor members, so no pick should change; one run of 15 seconds shows it).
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
