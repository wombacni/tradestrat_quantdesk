# Trend and turning-point toolkit: protocol of the comparison

Written on 28 December 2026, **before any tool was run on a market**. Seen before it: the tools on made-up prices (`tests/test_trend_toolkit.py`), and the dates and depths of
the indices' falls (needed for the classes in section 3; no tool involved). Development years only. Nothing here is a pre-registered test: these years were read by many earlier rules, among them
the present filter and the 10-month rule on exactly these indices (`portfolio.md`, fourth pass). So every figure is **in-sample**, and a choice made here is a choice, not a proof.

The parallel agent's candidate figures (`scripts/nl/tests_europe_smallcap_filter/selection*.csv`) exist and were **not opened**. Its settings file was read: the band of its exponential pairs is used here too.

## 1. The question, in the owner's words

"I also do not want to go out of the market at every small setback. It should be a good balance. Of course one always gives something away on re-entering, because one never finds the perfect entry
afterwards, but perhaps one finds a filter that keeps one out of the largest crashes." (28 December 2026, translated.)

So the aim is **not the fastest tool**. It is: stay in through ordinary corrections, be out for a large part of the large falls, fast or slow. The cost of coming back is accepted and must be stated.

## 2. Data

| Set | Series | Judged from | Note |
|---|---|---|---|
| US | US stock market, daily, July 1926 on, dividends in (French) | March 1928 | highs, lows from 1962 and volumes from 1950 of the S&P 500 index |
| Countries | 27 national indices, daily, local money (`gates_abroad.local_set`): Japan 1965, Canada 1979, Britain, Australia 1984, the rest 1987 to 2008 | two years later each | price indices plus 2.5% a year, except four; local cash |
| Growth, small | Nasdaq-100 (1985), Russell 2000 (1987), price indices plus 0.8% and 1.3% a year | two years later | T-bill |
| Bitcoin | Bitstamp, daily, August 2011 to 2024 | two years later | beside the rest, no part in any choice; cash earns nothing |

- Cut on reading at **31 December 2021**, Bitcoin at 31 December 2024. European small and mid-cap indices (FTSE 250, MDAX, SDAX, TecDAX) are in the store and are **not used**, because a test on European small companies is being prepared.
- Every tool is judged on the same days: from the 505th session of a series on (the regime models need two years).
- Four tools need highs and lows, one needs volume. They are run on the days that have them, beside the present filter on the same days, and **cannot be chosen**.

## 3. How it is measured

- **Trading.** State from the close of day t-1, traded at the close of day t, earning from t+1. **10 bp per unit moved** (20 beside it; 25, the cost of the European test, for the chosen form). Daily tools trade when the wanted share differs by a tenth or more. The present
  filter and the 10-month rule keep the desk's quarters (sessions 5, 10, 15, last).
- **Falls.** From a high to the lowest close before the index is 30% above that low or back at the old high. **Large: 20% or more; very large: 30% or more.** Also counted: 15% to 20%. **Fast**: four fifths of the fall (in logs) were reached within 84 sessions, four months; else slow. The order said
  "peak to trough within 3 months" and named 1987, 1998, 2011, 2018 and 2020 as fast. Read to the letter, 1987 (low on 4 December), 2011 and 2018 would be slow; this definition puts all five where the order wants them, and 1973-74, 2000-02, 2007-09 among the slow.
- **Ordinary setbacks**: falls of 5% to 10%, and of 10% to 15%, outside the larger falls.
- **Exits** are counted in full books: selling half counts one half. (The share is cut into 20 layers, each in or out.) An exit has a cost: the rise of the index until the money is back in, less interest, plus both trades, in log points. All costs of a tool add up to its distance from holding.
  - *Right alarm*: made between the high and the low of a large fall, and back in lower. *Late*: the same, but back in higher. *False alarm*: any other exit that comes back higher. *Small gain*: the rest.
- **Share of a large fall avoided** = 1 less (rule's loss from high to low / index's loss). **Time out** = mean share not held from the high to the low.
- **Rebound missed**: index's gain in the 126 sessions after the low less the rule's, in log points and as a share.
- **Speed**: index's loss by the exit; index's rise from the low by the re-entry.
- **Same average exposure**: the index held at the tool's own mean share, the rest in cash. *Gain* = mean return above it, points a year. This separates timing from holding less.
- **One vote per event.** Countries fall together. The unit of evidence is the calendar window of three years (..., 2004-06, 2007-09, ...), all markets in it together, as in the fourth pass. Shares per fall are averaged within a window and then over windows; costs, exits and gains a year are sums over all
  market-years. Intervals: windows drawn with replacement 20,000 times, the same draws for all tools, 95%. For "better than the present filter" across all tools at once: the interval widened to the largest of all tools' deviations (max-t).
- **Owner's measure**: return at least that of holding and largest loss at most two thirds of it, yes or no per market; share of 500 histories resampled from finished months (blocks of six); for the tools that run in milliseconds also the rule run again on 200 resampled US markets (blocks of a year).
- **Sub-periods**: to 1969, 1970-94, 1995-2009, 2010-21.
- **Noise**: (a) 60 random walks of 32 years with clustering volatility, fat tails and a stock premium; (b) the real series with their days shuffled in blocks of 21 sessions, and day by day, the same order in all countries (10 each; the slow models 2 each). A tool's gain at the same exposure must be near zero there.
  "Share avoided" is not zero on noise, because falls are picked afterwards: the noise figure is the yardstick.
- **Luck of the settings**: each tool's two neighbours (settings times 0.8 and 1.25). They are shown and never chosen.

## 4. The rule that picks "the faster form"

Fixed now. For every tool that runs on closes, all 30 stock markets:

| | Bound | Reason |
|---|---|---|
| B1 | exits outside falls of 10% and more cost at most **1.5 points a year** net | a quarter of what stocks earn above cash (5 to 6 points): more than that for alarms in ordinary weeks is a dear insurance |
| B2 | at most **2.0 exits a year** in full books | the owner does not want to leave at every small setback |
| B3 | growth at most **1.0 point a year** below holding, costs in | "a good balance"; it also keeps out tools that merely hold little |

**Score** = mean, over calendar windows, of half the share avoided plus half the time out, in falls of 20% and more. **Chosen: the highest score among the tools inside all three bounds.** Tie: all tools within 3 percentage points of the highest; among them the highest gain at the same average exposure.
If nothing is inside the bounds, all three are doubled once and this is said; if still nothing, the present filter stays.

**Sensitivity, not a search:** the choice with all bounds halved and doubled; without 2007-09; without Europe (the development figures the European test may quote); on the US alone; from 2010; with falls of 30% and more; and the share of 2,000 window draws in which each tool is chosen. If the choice changes easily, the report says that
the evidence picks a family and not a tool.

## 5. What "better than the present filter" means

A tool is *better beyond chance* on a measure only if the paired difference has a max-t interval above zero. Anything else is a point estimate. The verdict lists: score, share avoided in fast and in slow falls, gain at the same exposure, cost of false alarms.

## 6. Tools, and what counts as a look

46 single tools and 7 ensembles, one setting each (`config/research/trend_toolkit.yaml`, written before this page), run once. Every tool and set is a row in `scripts/nl/trend_toolkit/trials.csv`, neighbours and checks too. If a fault is found after the run, the run is repeated for all tools, the old rows are
marked VOID, and the fault is described in the results.
