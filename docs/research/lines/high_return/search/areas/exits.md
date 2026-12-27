# Area `exits`: stop-losses, trailing stops and other exits on the momentum books

State: 28 Dec 2026, one agent. 18 rules in six ideas, 734 rows in `scripts/research/search/exits/trials.csv`. **No candidate. The plain book stays.** Everything is **screened, in-sample**;
prices and returns end on 31 December 2021. The plan (`plan.yaml`) was written before the first return.

**Not the first look, and not blind.** The order said nobody had tested exits here. The desk did, on 22 December: `risk_layer` (pre-registered) put trailing stops, a time stop and a drawdown rule on the same two
five-name books, survivors only, **and read 2019 to 2026**. Verdict: falsified, stops cost return. New here: dead companies, re-entry, kinds of fill, moving-average exits, replacement of losers, 94 years of industries.

## In plain words: the owner's question

**Does a stop per position help somebody who holds 10 to 20 momentum stocks? It makes no measurable difference to what he earns for the risk he takes, and it probably costs a little return.**

1. **A stop is mostly a way of holding less.** Mean of the six stops against the plain book held at the same average size: 0.0 points a year with 10 names (-3.6 to +3.5), -0.6 with 20 names (-4.1 to +3.6).
2. **It cut the fast crash of 2020 and missed much of the rebound.** 10% stop, 20 names: -22% instead of -39%, then +14% instead of +41%. Over both together -10% against -14%; with 10 names -11% against -2%.
3. **In the long fall of 2008 it hardly helped:** -46% instead of -52% with 10 names, although 29% of the money was out on average (survivors only, see Data). A stop sells, the monthly rebalance buys the next stock, and that one falls too.
4. **What kind of exit is worth using?** None is shown to be. If he wants a stop for his own peace of mind, a **wide** one, looked at once a day after the close (15% to 20% under the purchase or month's starting price), was the
   cheapest here: 0 to 1 point a year against the same size held. Tight ones and those that shift the money into the remaining stocks are the risky kind.
5. **If he wants smaller losses, the simplest tool is to hold less of the book.** The market filter remains the desk's only form with long support; stops add nothing measurable on top of it.

**What the published claims leave out for a private investor**

- **The fill.** A stop is a trigger, not a price. A stock that opens 20% lower is sold 20% lower. A resting order with the broker lost 1.9 (10 names) and 1.4 points a year (20 names) to gaps compared with a sale at the stop price.
- **A resting order was worse than waiting for the next close:** 22.6% against 25.5% a year (10 names), 4.8% against 7.9% (20 names). Lows within the day set off 44% more sales, many of which the close would not have confirmed.
- **The way back in.** About 60% of the stocks sold stood higher a month later. Without a fixed rule for buying again the figures here do not apply.
- **The comparison.** "Smaller loss" always follows from holding cash. Ask what the same cash share would have done without a rule.
- Every sale can also be a taxable event, and it brings gains forward. Not calculated.

## Data: what was clean

| | Members with a price | Used for |
|---|---|---|
| S&P 500, Nasdaq-100, from 2016 | **98% to 100%**, dead companies with their last payment | the verdict: 10 names from Aug 2016, 20 names from Feb 2017, to 2021 |
| S&P 500 before 2016 | 56% (2005), 64% (2008), 79% (2015): **survivors** | shown beside, never judged. Missing dead names make stops look worse than they are |
| Nasdaq-100 before 2016 | 52% (2007) to 70% (2015) | the same |
| 48 published US industries, 1928 to 2021 | complete, dead companies in | a stand-in for long history. It has no single-stock gaps, and nobody could buy it |

- The breadth agent was right, and `us_panel` itself starts in 2016 (not 2005, as the order assumed); it holds no S&P 500 list. The index join is the one of `reruns_wave1`.
- **What this leaves:** five years with two sharp, short falls (end of 2018, 2020) and strong rebounds. **2008-09, 2011 and 2015-16 can only be seen on survivors or on industries.**
- Two panel faults for the lead: `us_panel` shows WestRock at -84% on 16 May 2016 (marked doubtful; the price fell 7%) and TEGNA at -78% on 1 June 2017 (**not marked**; the price fell 35%, on a spin-off). No book here held them or ranked them near its cut-off.

## Books and rules

- **M10**: half Nasdaq-100, half S&P 500, five names each: the live rules, frozen (`config/paper.yaml`). **P20**: the 20 best of the S&P 500 by months 12 to 2, equal weight. Replications: P20 on the S&P 400 and 600. **I5**: five best of 48 industries.
- Monthly rebalance at the last close. Signal on yesterday's close, sold at today's: **gaps are suffered in full**. 5 bp a side (15 small, 10 industries). Money stays in T-bills until the next month end unless stated.
- **"Same size"** = the plain book at the rule's average invested share, rest in T-bills. Interval: months drawn in blocks of 1 and 3, the wider one.
- Fixed beforehand: "clearly improves" needs an interval above zero on M10 or P20, both halves positive on both, and not below zero on the industries.

## Table: clean years

Return a year and largest loss; in brackets the same size held. Gain = points a year against it (95%).

| Rule | M10 | Gain | Halves | P20 | Gain | Halves | I5, 1928-2021: gain |
|---|---|---|---|---|---|---|---|
| **Plain** | **30.4%, -33%** | | | **9.8%, -39%** | | | 11.0%, -84% |
| a1 stop 10% under the month's start | 25.5, -25 (27.9, -30) | -1.8 (-6.9 to 2.7) | +3 / -6 | 7.9, -27 (9.4, -36) | -1.6 (-6.7 to 3.7) | +1 / -4 | -0.3 (-1.3 to 0.8) |
| a2 the same, 15% | 28.8, -26 (29.2, -31) | -0.3 (-3.6 to 3.0) | +2 / -2 | 8.9, -31 (9.6, -38) | -0.8 (-4.1 to 2.5) | 0 / -2 | -0.7 (-1.5 to 0.1) |
| a3 20% under the purchase | 29.4, -29 (29.9, -32) | -0.4 (-2.4 to 1.5) | +1 / -2 | 9.8, -32 (9.7, -38) | 0.0 (-1.4 to 1.5) | 0 / 0 | -0.2 (-0.9 to 0.4) |
| b1 trailing, 3 true ranges | 24.7, -20 (25.3, -27) | -0.2 (-6.3 to 5.7) | +1 / -1 | 8.0, -25 (8.6, -32) | -0.6 (-5.8 to 6.0) | -3 / +1 | -0.3 (-2 to 1) |
| b2 the same, money to the others | 32.9, -26 (29.6, -32) | +3.2 (-4.4 to 11.2) | +4 / +3 | 8.7, -32 (9.8, -38) | -1.1 (-8.4 to 7.0) | +1 / -3 | **-2.7 (-4.6 to -0.8)** |
| b3 trailing, 5 true ranges | 27.1, -26 (28.3, -30) | -0.7 (-4.2 to 2.5) | +2 / -3 | 9.8, -29 (9.4, -36) | +0.3 (-3.0 to 5.0) | -3 / +3 | -0.4 (-1 to 1) |
| c1 no new high in 4 weeks | 29.7, -34 | -0.5 (-5.7 to 4.5) | +1 / -2 | 7.2, -44 | -2.4 (-6.6 to 1.9) | -7 / +1 | +0.5 (-0.5 to 1.6) |
| c2 in 8 weeks | 29.7, -33 | -0.6 (-3.2 to 2.1) | +1 / -2 | 9.3, -39 | -0.5 (-3.8 to 2.6) | +2 / -2 | +0.3 (-0.6 to 1.3) |
| c3 in 13 weeks | 30.5, -33 | +0.1 (-0.9 to 1.2) | -1 / +1 | 9.6, -39 | -0.2 (-2.6 to 2.0) | -2 / +1 | +0.5 (-0.1 to 1.1) |
| d1 under the 50-day mean | 14.2, -17 (16.4, -18) | -1.8 (-9.0 to 5.4) | -5 / +2 | 2.4, -20 (5.9, -19) | -3.3 (-9.6 to 3.1) | -8 / 0 | **+2.3 (0.3 to 4.2)** |
| d2 under the 100-day mean | 20.2, -22 (23.7, -26) | -2.8 (-8.3 to 2.3) | -2 / -3 | 3.5, -21 (7.5, -26) | -4.0 (-10.6 to 2.8) | -7 / -2 | +1.7 (-0.2 to 3.6) |
| d3 50-day, bought back daily | 16.5, -29 (20.5, -22) | -3.2 (-11.1 to 4.7) | -8 / +2 | 1.5, -21 (7.3, -25) | -5.6 (-12.1 to 1.5) | -7 / -4 | +0.9 (-1.1 to 2.9) |
| e1 worst fifth replaced weekly | 36.7, -32 | +4.8 (-0.9 to 11.2) | +3 / +7 | 6.8, -40 | -2.9 (-6.3 to 0.3) | -1 / -5 | -1.0 (-2.0 to 0.1) |
| e2 the same, losers only | 33.8, -31 | +2.6 (-3.2 to 9.2) | +2 / +4 | 5.8, -41 | **-3.8 (-6.8 to -1.1)** | -1 / -6 | **-1.2 (-2.2 to -0.3)** |
| e3 worst two fifths | 28.0, -35 | -1.6 (-7.7 to 4.7) | -2 / -1 | 5.6, -41 | -4.1 (-8.9 to 0.2) | +1 / -8 | **-3.2 (-4.5 to -2.0)** |
| f1 half the book after -15%, back at a high | 23.8, -24 (26.7, -29) | -2.3 (-7.3 to 2.4) | -1 / -4 | 5.1, -33 (8.4, -30) | -3.0 (-7.2 to 1.3) | +1 / -6 | +0.1 (-1.0 to 1.3) |
| f2 back after 63 sessions | 25.3, -24 (27.7, -30) | -2.0 (-6.8 to 2.3) | +2 / -6 | 10.0, -28 (9.4, -36) | +0.2 (-4.0 to 4.7) | +2 / -1 | +0.3 (-0.9 to 1.5) |
| f3 after -25%, back at a high | 23.3, -30 (28.5, -31) | -4.1 (-10.6 to 1.0) | -4 / -4 | 4.4, -39 (8.9, -33) | -4.2 (-8.8 to 0.0) | -2 / -6 | -0.2 (-1.5 to 1.1) |
| *control: whole book ranked weekly* | 28.2, -36 | -1.6 (-9.2 to 5.6) | +2 / -5 | 8.2, -41 | -1.5 (-5.8 to 2.5) | +1 / -4 | -1.0 (-2.2 to 0.2) |

- **No rule meets the condition.** Of 108 gains in the clean years (18 rules, six book cuts) 36 are positive; one interval lies above zero (e1 on the Nasdaq five, +7.5) and four below. By luck alone about three on each side.
- **Largest loss against the same size:** the six stops lost 4 to 9 points less in the clean years, which means in March 2020. No interval excludes zero (a1: M10 -6 to +7, P20 -7 to +10). On the survivors of 2005 to 2016 they lost 1 to 15 points **more**.
- **By book:** N5 and S5 alone agree with M10 for the stops. S&P 400: mean of the six stops -3.1 (-6.0 to -0.7). S&P 600: +0.4 (-5.7 to 8.4), blurred by violent moves of 2021 (GameStop was among the 40 best ranked; whether it decided the figure was not checked).
- **What these years can see:** 2 to 7 points a year for the plain stops, 7 to 11 for tight trailing, mean and replacement rules. A cost or a gain of one point stays invisible.

**Turnover, cost, whipsaws**

| | Turnover a year, M10 / P20 | Cost, points a year | Sold | Bought back within 63 sessions | of these at a higher price | All sales: higher 21 sessions later |
|---|---|---|---|---|---|---|
| Plain | 6.6 / 4.4 | 0.7 / 0.4 | | | | |
| a1 | 7.5 / 5.6 | 0.8 / 0.6 | 123 / 200 | 63 / 134 | 54% / 60% | 59% / 61% |
| a2 | 7.1 / 5.1 | 0.7 / 0.5 | 75 / 106 | 37 / 74 | 57% / 58% | 61% / 63% |
| b1 | 8.6 / 7.8 | 0.9 / 0.8 | 266 / 519 | 138 / 372 | 55% / 54% | 52% / 55% |
| b2 | 13.5 / 14.7 | 1.4 / 1.5 | as b1 | | | |
| d1 | 5.9 / 5.1 | 0.6 / 0.5 | 237 / 426 | 65 / 198 | 91% / 88% | 57% / 59% |
| d3 | 12.0 / 11.5 | 1.2 / 1.2 | 499 / 942 | 365 / 772 | 73% / 73% | 56% / 58% |
| e1 | 12.7 / 10.7 | 1.3 / 1.1 | 390 / 708 | 230 / 521 | 57% / 56% | 56% / 57% |

Stops with the money in cash add only 3% to 77% to turnover, since they mostly bring a sale forward. Spreading the money doubles or triples it. At these costs trading is not what sinks them: at double cost the gains move by 0.0 to 1.4 points.
The d rows buy back higher almost by construction: they wait until the price is above its mean again.

## Falls and rebounds

Return in the stretch. 2018 and 2020 clean; earlier M10 and P20 survivors only; I5 clean throughout.

| | M10 plain | a1 | b1 | d1 | e1 | P20 plain | a1 | b1 | I5 plain | a1 | b1 | d1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Jan 2008 to Feb 2009 | -52 | -46 | -48 | -11 | -48 | -60 | -51 | -57 | -45 | -39 | -44 | -4 |
| **Mar to May 2009** | +9 | +8 | +6 | -1 | +8 | +4 | +3 | -2 | +11 | +3 | +4 | -2 |
| Jul to Sep 2011 | -19 | -18 | -17 | -2 | -16 | -21 | -20 | -20 | -14 | -16 | -13 | -5 |
| Oct to Dec 2011 | +12 | +11 | +3 | 0 | +13 | +13 | +12 | +4 | +6 | +7 | -1 | -3 |
| Jul 2015 to Feb 2016 | -10 | -19 | -17 | -11 | -1 | -5 | -12 | -14 | -9 | -12 | -13 | -5 |
| Mar to May 2016 | +10 | +11 | +7 | +3 | +9 | +7 | +7 | +6 | +10 | +6 | +9 | +6 |
| **Oct to Dec 2018** | -25 | -19 | -16 | -11 | -22 | -24 | -21 | -18 | -19 | -19 | -15 | -7 |
| **Jan to Mar 2019** | +28 | +28 | +27 | +8 | +30 | +16 | +15 | +13 | +11 | +11 | +10 | +4 |
| **20 Feb to 23 Mar 2020** | -29 | -22 | -13 | -9 | -27 | -39 | -22 | -16 | -41 | -18 | -13 | -7 |
| **24 Mar to end of May 2020** | +38 | +15 | +21 | +9 | +38 | +41 | +14 | +22 | +48 | +26 | +26 | +2 |

- The tight trailing stop did well over 2020 as a whole (M10 +5% against -2%, P20 +3% against -14%) and badly in 2011 and 2015-16, where it sold into falls that turned. That is why its sum is zero.
- October 1987 on industries: the 10% stop saved little (-26% against -28%), the trailing one a lot (-3%), probably because it had already sold in the weeks before.

## With the market filter on top

Filter = turning point in quarters (`pf_stagger`). Gain of the rule against the filtered book at the same size:

| | a1 | a2 | b1 | b2 | d1 | e1 | f2 |
|---|---|---|---|---|---|---|---|
| M10 (filtered: 25.6%, -31%) | -1.3 | 0.0 | -0.4 | +3.6 (-4 to 11) | -0.5 | +4.5 (-1 to 11) | +0.9 |
| P20 (5.7%, -40%) | -0.3 | +0.2 | -0.8 | -1.2 | -1.7 | -2.9 | +1.4 (-2 to 6) |
| I5 (11.4%, -69%) | -0.4 | -0.5 | -0.4 | -2.0 | +1.7 (0.0 to 3.4) | -1.1 | +0.1 |

- **Stops add nothing measurable once the filter is there.** They do not replace it either: on the industries the filter took the largest loss from -84% to -69% at no cost in return; the 10% stop to -74% for 0.4 points a year less return.
- **Be fair to the filter's weak side:** in the clean years it cost 4.8 points a year on M10 and 4.1 on P20 and saved almost no loss (-31% against -33%, -40% against -39%). It is no help in short crashes. Its support is the long history (`portfolio.md`), not these years.

## Han, Zhou, Zhu: the claim with honest fills (`hzz.py`, `hzz.csv`)

- **Read** (working paper, text extracted from the PDF, not every page). 1926 to 2013, equal-weighted tenths by months 7 to 2. This version's headline is a **15%** stop (worst month of winners less losers -49.8% to -17.4%); at 10% -15.4%. The -11% to -12% of the
  order is from another version of the abstract. Winners alone at 10%: 1.24% to 1.74% a month, worst month -33% to -18%.
- **The suspicion that it fills at the stop does not hold for this version.** It waits a day, then sells at a limit half the stop distance *below* the stop, or at the close if the high stays below it.
- Rebuilt on all members of the S&P 400, 600 and the Russell 1000 and 2000, dead names in, August 2016 to 2021 (65 months), before cost:

| | Winners: mean month, worst month | Change a year | Winners less losers: mean month, worst month | Change a year |
|---|---|---|---|---|
| No stop | 2.02%, -22.4% | | 0.92%, -10.8% | |
| 10%, sold **at the stop price** | 1.63%, -8.9% | -4.7 (-15 to 5) | 1.03%, -9.6% | +1.3 (-9 to 12) |
| 10%, resting order (gaps suffered) | 1.45%, -9.9% | -6.9 (-17 to 3) | 0.54%, -9.9% | -4.6 (-14 to 6) |
| 10%, the paper's own fill | 1.67%, -14.2% | -4.3 (-11 to 2) | 0.30%, -15.9% | -7.5 (-15.5 to -0.2) |
| **10%, next close** | 1.64%, -13.7% | -4.6 (-13 to 2) | 0.23%, **-22.1%** | -8.3 (-19 to 1) |
| 15%, next close | 1.83%, -17.5% | -2.3 (-6 to 1) | 0.26%, -25.9% | -8.0 (-18.6 to -0.1) |

- **What is left: the smaller worst month of the winners, yes (-22% to -14%). The higher return, no:** lower in every row for winners. These changes are against the full book, not the same size.
- For winners less losers the fill decides: 9.6 points a year between "at the stop" and "next close". With honest fills the worst month got *worse*, because stops leave the two sides unequal.
- **Limit:** in these years the unstopped long-short book had no crash of the 1932 or 2009 kind. So this says nothing about the paper's main claim for such months; it says that the extra return was not there from 2016 to 2021.

## Entries

### ex_a, ex_b: stops per position            status: dropped
- Group: risk control. Thesis: a holding that falls goes on falling. Edge: needs trends in single stocks over days to weeks; on the other side are buyers of dips. Against it: single stocks tend to bounce over days, and gaps.
- Evidence: Han, Zhou, Zhu (read, see above); Kaminski, Lo 2014 (as quoted in `risk_layer`). Desk: `risk_layer`, `ath_trend` (a wide stop beat a tight one). Agrees with both.
- Instruments: US shares; a daily look after the close and an order for the next close, about 23 to 41 extra sales a year for the 10% stop, 14 to 22 at 15%. Verdict: no measurable difference at the same size.
- `b2` looks best on M10 (+3.2) and is the worst rule on the S&P 400 (-7.3, -13.8 to -1.6) and below zero on the industries. Not followed.

### ex_c: time stop            status: dropped
- No effect at 13 weeks, because the ranking already removes such names. At 4 weeks it doubles as faster trading. On industries +0.3 to +0.5, inside chance.

### ex_d: exit under the stock's own mean            status: dropped for stocks; known premium on industries
- Holds cash about half of the time and gives up 7 to 15 points a year against the plain book. Against the same size -1.8 to -5.6 on M10 and P20. **On industries +2.3 (0.3 to 4.2), but +3.8 before 1975 and +0.7 after:** the trend premium of broad portfolios, which the market filter takes too. In 1929 to 1932 it made +34% against -71%.

### ex_e: losers replaced weekly            status: dropped
- The best figure of the area on M10 (+4.8) and on the Nasdaq five (+7.5, 0.7 to 16.4). It fails wherever else it was looked at: P20 -2.9, S&P 400 -4.1 (-7.9 to -0.5), industries -1.0, the same Nasdaq book in 2007 to 2016 +0.1. One hit among 108 looks. Speed alone (the weekly control) gives -1.6.

### ex_f: half the book after a loss            status: dropped (second time, after `pf_dd_rule`)
- Published winners 1928 to 2021, plain 14.0%, -84%: f1 +0.3 (-1 to 1), f2 -0.1, f3 +0.2 points at the same size, loss 4 to 10 points smaller. On the clean years -2 to -4 on M10. "Back at a new high" sat out the whole rebound of 2020. The market filter does more (14.6%, -62%).

## Verdict and next step

- **No candidate, no pre-registration.** The momentum book stays without position stops, with the market filter if the owner wants smaller losses in long falls.
- **What 2022 on could settle: hardly anything.** Five more years would see differences of about 5 to 7 points a year for a 10% or 15% stop; the measured ones are 0 to 2. And stops on these two books were already read there by `risk_layer`.
- The one gap is **2000 to 2015 with dead companies**: 2008-09 is the case for and against stops, and it cannot be judged here. If the long US history (`DATA_US_HISTORY.md`) is ever bought, rerun `run.py` unchanged. The owner has said he buys no data now.
- For the lead: the knowledge base needs an entry for this area (I may not write it).

## Checks, deviations, faults

- The plain N5 and S5 equal the desk's stored clean series on all 1,366 days (largest gap 0.3 bp). The 10% and 15% stops on N5 were rebuilt with separate code for all three fills: largest gap 0.2 bp a day. Look-ahead: later prices replaced by noise, nothing changes up to the day after the cut (19 forms, 3 dates).
- **A fault of mine:** in the first run the true-range ratio for industries was not a number, so b1 to b3 never fired on I5. Marked VOID in `trials.csv`, rows kept, run again. Stock books were not touched by it: their results are the same in both runs.
- Added after the main table: `extra.py` (intervals for the loss, counts, the mean of six stops, the rebuild). No new rule.
- While looking up a file format I listed the column names of a stored holdings table that runs to December 2026 (ten tickers seen, no dates, no prices). No decision used it.
- Industries have closes only: their true range is the close-to-close move times 1.89, the ratio measured on S&P 500 members.
- Not modelled: taxes, whole shares, trading halts, wider spreads in a crash (the real cost of a stop then).
- Code: `xdata.py` (panels, scratch only), `engine.py`, `run.py`, `hzz.py`, `extra.py`, `check.py`. Tables: `results.csv`, `crashes.csv`, `losses.csv`, `hzz.csv`. All together about three minutes on one thread.
