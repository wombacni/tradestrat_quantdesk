# cross_asset-r09: recomputation of two grounds (checker, 1 January 2027)

Program: `scripts/research/center/cross_asset/check_r09.py`, written from the page and the settings, run and saved before
the lead's program or tables were opened. 1991 to 2021, nothing later loaded. No new setting or rule was tried.

**Verdict.** Europe agrees. Goods futures does **not** agree cell by cell: the lead's program loses real daily returns.
No answer on "does merit last" changes, and the map stays dead. One reading of one answer does change: whether merit in
Europe can be collected depends on which error is meant.

| Figure (lead / checker) | Europe | Goods futures |
|---|---|---|
| Correlation of the yearly merit cells | 1.0000 | 0.900 (0.999 on the lead's choices) |
| Mean merit, before cost | 4 countries within 0.008 | 0.054 / 0.072 |
| Link at 1 to 5 years, before cost | .191 .112 .150 .110 .070 / .190 .111 .153 .108 .068 | .050 .008 -.020 .002 .001 / .080 -.005 -.017 .028 -.009 |
| Link, before cost | 0.127 / 0.126 | 0.008 / 0.015 |
| Link, after cost | 0.190 / 0.189 | 0.010 / 0.019 |
| Family mean taken off, before cost | 0.084 / 0.084 | 0.000 / 0.023 |
| Family mean taken off, after cost | not reported / 0.109 | not reported / 0.025 |
| Chance if nothing lasts, before cost | 0.0005 / 0.0005 | 0.34 / 0.24 |
| Error of the link (years and families) | 0.043 / 0.043 | 0.039 / 0.046 |
| Halves, before cost | .125, .103 / .123, .103 | .040, -.035 / .060, -.038 |
| Best third, next year, after cost | 0.212 (error 0.086) / 0.217 (0.248) | -0.033 (0.086) / -0.057 (0.196) |
| The same less all rules | 0.391 (0.064) / 0.398 (0.139) | 0.121 (0.067) / 0.100 (0.143) |

Checker's after-cost links at 1 to 5 years: Europe .233 .163 .220 .188 .139; goods .083 -.011 -.009 .032 .000.

## Differences and causes

1. **Goods: returns are lost (a fault in `r09_build.goods`).** It drops weekend rows, then days with fewer than five
   markets. 793 days of 1991-2021 go (683 of them weekend days), 5,041 market-days, 2.3%. The loader takes each return from the row before, so the
   move into a dropped row vanishes: it is not carried to the next day. Silver over 1991-2021 grows 1 to 1.63 on all
   rows and 1 to 0.40 on the lead's; Brent 2.96 against 6.69. The fix is to compound those returns into the next session.
   The lead's own program with only that fix: link 0.021 before cost, 0.025 after, 0.019 with the family taken off, best third
   -0.072, less all +0.078. Still nothing: **no verdict changes**. `countries` and `currencies` drop rows in a like way;
   not checked here.
2. **Goods, the rest (0.985 to 0.999).** The lead asks a price on the signal day and every month of a seasonal window;
   I asked neither (half the months). The last 0.999 is windows of 90% or 80% of the days and the residual swing.
   Calendar rule, and trades against drifted or target weights, are smaller readings.
3. **Europe, small.** The lead's residual swing takes two degrees of freedom, mine one: merit 1.4% smaller. The lead
   weighs a pair of years by the root of both years' family weights, mine by the weights over common rules (+0.001).
4. **Error of "can be collected".** The lead draws blocks of years only (I get his 0.086 and 0.062 that way); I drew
   families too, as for the link. With families, the best third in Europe is 0.9 errors above zero, so it is not a "yes"
   by itself (less all rules stays at 2.8). The page does not say which error; the lead's choice matches his made-up
   worlds before the look. "Yes" holds for these 23 rules, not for another draw of rule families. Say so on the page.

## Does the program use anything not known at the time?

No signal, weight, market line, slope or swing does. Two small or stated things: `cost_months` fills a month without a
trading figure with the rule's mean over **all** years (first month of a book, which never has a merit, or a gap: no
visible effect); and share turnover of 2016-2021 and today's cost are put on the whole past (both stated on the page).
The currency gap uses a month-end policy rate from the next day on, which is in order (the docstring says "a month before").

## Guesses in my reading (the page does not say)

Windows of rules (given to me by the lead: 12_7 as 252 to 126, which its own formula a x 21 would make 147); least days
in a window and least months of a seasonal cell; which days are sessions of a ground of many markets; trades against
drifted weights; no filter on the published months by company count; family places and pair weights; how blocks and
families are drawn; error as a standard deviation (lead: half the middle 68%); "best third" as a third of family weight.
The page should define these, and report the after-cost figure with the family taken off.
