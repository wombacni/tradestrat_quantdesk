# Team F: when are returns earned? Overnight, intraday, calendar

All results are EXPLORATORY, computed by us, on data to 2021-12-31 only. Nothing after that date was evaluated.

## Question
Is there structure in the timing of returns that a retail account can reach with market-on-open and market-on-close orders?

## What we did
- Scripts: `sessions.py` (all tests), `followup.py` (run after seeing the first results), `make_figures.py`. Every test: `t_all_tests.csv`.
- 265 tests in the main run, plus 30 follow-up looks. The 265 include 34 that use an impossible same-close signal, kept only as upper bounds.
- Costs per side: 2 bp SPY, QQQ, IWM, DIA, TLT, GLD; 5 bp other ETFs (project protocol). Minute-bar momentum: 1 bp a side; DAX: 3 points a round trip (CFD) and 1.5 points (futures, the assumption in docs/STRATEGIES.md).
- Cost evidence: the 2 bp figure is the protocol's assumption, not a measured auction cost. In 2016-2021 the official SPY close differed from the last minute bar by 0.1 bp on average (standard deviation 3.1 bp). So we also show 0.5 bp a side.
- Sharpe ratios are above the T-bill. Opens from Yahoo look unreliable before 2010 (XLU shows +27% overnight and -19% intraday a year), so 2010-2021 is the main period.

## Findings

**1. The overnight premium exists gross and disappears at 2 bp.** 2010-2021:

| | Overnight, gross a year | Intraday, gross a year | Net Sharpe, 2 bp | Sharpe at 0.5 bp | Buy and hold | Break-even per side |
|---|---|---|---|---|---|---|
| SPY | 10.0% | 5.4% | -0.06 | 0.63 | 0.88 | 1.9 bp |
| QQQ | 14.2% | 6.6% | 0.30 | 0.92 | 1.05 | 2.7 bp |
| IWM | 14.6% | -0.3% | 0.30 | 0.88 | 0.63 | 2.8 bp |

Two auctions a day at 2 bp cost about 10% a year. SPY and QQQ trail buy and hold even at 0.5 bp. Every sector ETF, EFA and EEM is clearly negative at 5 bp. Conditions tradable at lag 1 (down day, high VIX, low IBS) did not rescue it: no 2010-2021 net t exceeds 1.5.

**2. The IBS reversal is mostly not an overnight trade.** Four index ETFs, 2010-2021, same-close signal, gross: overnight 7.2 bp (other days 3.8), intraday 5.6 bp (other days 0.0). So 56% of the gross return comes overnight, but only 37% of the excess over other days. With a realistic 15:49 signal (SPY and QQQ, 2016-2021, 257 days) the overnight leg is 1.2 bp (t 0.2) and the next session 13.2 bp (t 2.3). Selling at the next open would probably give up the edge. The sample is small.

**3. Intraday momentum fails on SPY and QQQ and is visible on the DAX.** The first half hour predicts nothing usable on SPY (-0.6 bp a trade gross) or QQQ (+0.7 bp), 2016-2021; net Sharpe -1.21 and -0.56. The broader version (return from the prior close to 30 minutes before the close) earns 2.6 bp gross on the DAX (t 4.8, October 2013 to 2021), against 1.0 and 1.7 bp on SPY and QQQ (t 1.2 and 1.6).
- DAX net Sharpe, filled one minute later: 0.83 [0.10, 1.55] at 1.5 points, 0.51 without 2020, -0.07 at 3 points.
- 2017, 2019 and 2021 lose at 1.5 points. Break-even is 2.6 points a round trip.
- This was picked after seeing 15 momentum variants. The data is a broker CFD bid series.

**4. Calendar effects, SPY 2010-2021:**

| | bp a day | Other days | t of difference | Net Sharpe |
|---|---|---|---|---|
| Turn of month (-1 to +3) | 8.0 | 5.5 | 0.5 | 0.47 |
| FOMC day | 15.9 | 5.6 | 1.0 | 0.32 |
| FOMC day with press conference | 31.1 | 5.5 | 2.0 | 0.58 |
| Jobs report day | 12.0 | 5.6 | 0.7 | 0.27 |
| CPI day | -1.8 | 6.3 | -1.0 | -0.21 |
| Option-expiry week | 3.1 | 6.8 | -0.9 | 0.18 |

Buy and hold was 0.88. The SPY FOMC-day return fell from 26.9 bp (2010-2015) to 4.7 bp (2016-2021). The night before the meeting still earned 12.4 bp (t 2.3, 95 events), but 8 nights a year at 8.4 bp net is 0.7% a year, and proving it at 80% power needs about 250 events, or 31 years. No weekday stands out.

**5. Multiple testing.** Of the 231 tradable tests, none has a net return that passes Benjamini-Hochberg at 10% or Bonferroni. Testing event days against other days, 2 of 168 pass, both FOMC days in 2000-2009 (EFA, EEM). The DAX gross t of 4.8 exceeds the Bonferroni line of 3.7; its net t (2.3) does not.

## Literature (eleven sources, in `LITERATURE.md`)
Published evidence points the same way. The overnight drift was about zero in 2021-2025 (Boyarchenko, Larsen, Whelan, NY Fed 2026). The pre-FOMC drift was essentially gone after 2015 (Kurov, Wolfe, Gilbert 2021) and the turn of the month after 2001 (Han, Han, Tian 2025). Intraday momentum was found in more than 60 futures over 1974-2020 (Baltussen et al. 2021); we found no study of its later decay.

## Verdict
Ranking by net evidence:
1. DAX last half hour (futures only)
2. Night before FOMC (too rare to prove)
3. Unconditional overnight (cost-bound, below buy and hold in SPY and QQQ)
4. Turn of month (no difference from other days)
5. SPY/QQQ intraday momentum, day of week, expiry week, CPI and jobs days (nothing)

**This corner does not deserve a research line.** It deserves at most one pre-registered test, the DAX rule, and only if the owner is willing to trade futures: we know of no route through the Alpaca account.

The half-page pre-registration sketch is in `PREREG_SKETCH.md`.

## Recommended next steps
1. Use the IBS leg result: keep the close-to-close exit; do not move to a next-open exit. No cost.
2. Measure real auction fills in the paper account against the official close and open. It decides finding 1 and the IBS rule. Low effort, no data cost.
3. Optional: the DAX test. About one session of work; a second futures dataset is needed for replication.
4. Close the overnight, turn-of-month, FOMC, weekday and expiry ideas.

## Chart data
- `chart_sessions.csv`: return and Sharpe (gross) by asset, segment and period.
- `chart_calendar.csv`: calendar effects; `t_stat` is the event-minus-other-days difference; `net_sharpe` is after costs.
- `chart_dax_last_half_hour_years.csv`: DAX rule by year.
