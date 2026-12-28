# events_flow-r01: the skeptic on the result of `ef_gap_auction`

29 December 2026, 2017 to 2021 only. **C** = computed by me from `cases.parquet`, `market.parquet` and raw prints, **R** = read, **S** = suspected. "Before cost" = lead before cost, bp a day-mean.

## The skeptic

**1. I found no fault that made the loss (C).** Rebuilt from the cases: -6.1 before cost, -13.4 net. The same cases at the raw daily open and close: -11.6. No opening without a bar and no late exit is among the cases (the 4,267 are other stock-days). Last close over 1% off the raw close: 2 cases. Without dividend days -7.1. Without like stocks -7.7, so the yardstick does not make it.
The worst case by hand (DDD, 7 January 2021, sold short at the opening print of 12.36, closed at 22.96) agrees with prints and minute bars.

**2. "Zero before cost", not "a loss before cost" (C).** The median day is +9.1. Without the ten worst days the lead is +0.8, with single cases capped at 10% it is -0.1, with 5% of the days cut at each end -1.3. The minus sits in a few large moves that went on. **The no does not hang on them:** the best of these figures is still 6 bp short of the cost.

**3. S&P 600: a few huge moves that went on, not a fault, and not an even pattern (C).**
- Median day -8.5, median stock-day **+11.6**. The 20 worst of 943 days make 43,100 of the 54,500 bp in all. Ten names make 40 of the 58 bp, GME alone 13. Capped at 10% a case: -26 (error 12).
- By year: -7, -78, -29, -109, -60.
- Thin days weigh most: over all lists, leg-days with one stock stand at -34, with ten or more at +23. The list has 23% of the weight and gives -16 of the main -6.1; the other two give +10.

**4. "More traded later": confirmed, 5.2 bp (C).** 1,210 cases at -117; without them -1.0. Before the freeze I named 3 bp for every 100 and left the sign open. The -1.0 must not be quoted as the result: it sorts by what came after the entry. The net figure would still have been -8.3.

**5. The filter for results has a hole (C).** 7% of the stock-days have results filed between 9:20 of the day and day 3 (example: CRR, 27 April 2017, filed 11:03). Without them the main figure is -1.1; the S&P 600 does not change (-60). Some were out before the opening, others not until the evening, so this cut also knows the future. It cannot rescue the net.

**6. The error: 5.75, not 3.6, and I had called 3.6 about right.** The plan scaled stand-ins by the median range. In truth the cases move 1.7 times as much as like stocks (root mean square), 2.35 times in the S&P 600, against 1.3 by the median (C). 1% of the days make 24% of the variance. Moving together adds little.
At 13.5 bp the first condition alone would have passed **29 times in 100**, not 53. The test was weaker than stated, yet it decides: before cost the interval is -17.4 to +5.2, and 13.5 lies 3.4 errors above the estimate.

## What may be said

- **May:** "Orders chosen at 9:27 on these stocks earned nothing before cost and lost the cost. A lead of more than about 5 bp before cost is excluded at 95%." And, sharper: from the auction to the second minute +0.6, error 2.3 (C), so an overshoot of more than about 5 bp that is gone within two minutes is excluded too.
- **May not:** "The opening price does not overshoot in these stocks." The evening form shows +15 to the second minute and -7.5 after it. It covers gaps nobody saw at 9:27, includes stocks with results, and picks a print and buys at the same print. No error is stated, nobody can place it, and net it is +0.25. It says at most that what overshoots cannot be recognised at 9:27.
- **May not:** "The paper is refuted." Its 31 bp are long **and** short, about 15 a leg, S&P 500, 2011 to 2014, every stock weighted by its move. Our S&P 500 list has +7.0 (error 5.1): below it, but only 1.7 errors.
- **May not:** "The long leg loses, the short leg works." The legs were not to be judged apart, and March 2020 alone moves them by -387 and +237.

## The temptations

About 60 cuts in the table, about 40 more figures by me. Among 100 looks at nothing, one t of about 2.5 is normal.

| | figure | against the looks | plan of its own? |
|---|---|---|---|
| S&P 600 the other way round | about +50 net, t 3.0 | 0.17 after 60 looks; ten names; capped at 10% t 2.3 before cost | **no.** Not placeable either: no auction order buys only if the opening is **above** a price |
| short leg alone | +3.4 net, t 0.5 | nothing | **no** |
| S&P 400 | +8.7 net, t 1.0 | nothing | **no** |
| gaps with another filing, the other way round | about +31 net, t 2.7 | 0.4 after 60 looks | **no** read. It has a reason (news goes on), but `NC01` found -5 for rises with a filing from 10:01 on |

If half of the two larger figures were true, five unread years would show them in fewer than half of all tries. **None deserves unread years.**

**Verdict: stands.** AGAINST is right for the rule after cost. Add the limits of points 2 and 6: zero before cost, a weaker test than stated, and nothing said about gaps that could not be seen at 9:27.

My looks: other price source, dividend days, trimming and capping, S&P 600 by year, month, name and number of stocks, contribution of the lists, "more traded later", results filed soon after, size of moves against stand-ins. Scripts `r1.py` to `r4.py`, scratch folder of the session.
