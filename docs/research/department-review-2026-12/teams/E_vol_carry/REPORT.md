# Team E: volatility risk premium, VIX roll, carry

## Question
Is there a better-paid premium for a retail account in option selling, the VIX futures roll or cross-asset carry?

## What we did
Exploratory, not pre-registered. Data cut at 2021-12-31 on load. 10 rules or funds, 25 result rows with cost levels, sub-periods and benchmarks, all in `all_results.csv`. Script: `run_e.py`; crash comparison: `check.py`.

**Departure from the brief.** `docs/research/next-level/data/INDEX.md` puts the Cboe files (PUT, BXM, BXMD, CNDR, PPUT and VX futures) **on hold** until the owner decides: "no test uses them". It limits the pysystemtrade futures prices to pre-registered tests. We computed nothing on either; we only listed their columns, coverage and a few sample rows. So there are **no own results for PUT, BXMD, CNDR, PPUT or same-contract VX futures**. Substitutes: buy-write ETFs PBP (from 2007-12) and XYLD (from 2013-06), VIXY/SVXY, currency ETFs, ECB and FRED series. The funds include real fees and fills.

Sharpe ratios are in excess of T-bills; intervals are 95% block bootstrap; alphas are monthly with Newey-West t.

## Findings

**1. Option selling: no premium beyond equity beta in these funds.**

| | Period | Sharpe | SPY | Max loss | Equal-beta blend | Beta | Alpha a year (t) |
|---|---|---|---|---|---|---|---|
| PBP | 2007-12 to 2021 | 0.32 (-0.10 to 0.83) | 0.58 | -43% | -38% | 0.67 | -2.8% (-1.7) |
| XYLD | 2013-06 to 2021 | 0.62 (0.02 to 1.41) | 0.94 | -33% | -29% | 0.83 | -3.8% (-1.9) |

- Adding back a 0.75% fee (our assumption) leaves PBP at 0.37, alpha -2.2% (t -1.3).
- Crashes: in Feb-Mar 2020 PBP lost 33%, like SPY; its equal-beta blend lost 24%. It then regained 32% against SPY's 57%. In 2008-09 to 2009-03: -38%, blend -33%. Feb 2018 was mild (-1.5%).
- VIX squared minus the next 21 days' realised variance: 116 variance points in 1993-2007 (t 6.9), 83 in 2013-2017 (t 4.1), **0.1 in 2018-2021 (t 0.0)**. The median stayed positive; the tail took it all back.
- Frictions: about 0.05 USD average at-the-money SPY spread, 0.60 in stress (tastytrade), 0.12-0.13 for XSP (TradeStation, contract not specified). Both come from search excerpts. Our arithmetic for monthly selling at half the spread is roughly 1 to 3 bp of notional a month, so costs are not the main problem. SPY options can be assigned early; XSP is cash-settled.

**2. VIX roll: mostly equity beta.** Short VIXY at 5% of equity, reset daily, only when VIX < VIX3M at t-1. Cost 5 bp a side, 3% borrow (assumption), no interest on short proceeds.

| | Sharpe | Alpha a year (t) |
|---|---|---|
| 2011-2021 net (gross 0.80, double cost 0.67) | 0.74 (0.22 to 1.29) | +0.25% (0.4) |
| 2011-2017 | 0.98 | +0.6% (1.0) |
| 2018-2021 | 0.38 (-0.53 to 1.31) | -0.7% (-0.6) |
| Same exposure through SVXY | 0.72 | 0.0% (-0.1) |

- SPY's Sharpe over 2011-2021 was 0.88. At this cap the rule earned about 2.2% a year over bills, with a -4.2% maximum loss.
- Worst day -1.7% (5 Feb 2018: the lagged signal was still "on"); worst month -2.3% (Feb 2018).
- SVXY held outright lost 88% on 5-6 Feb 2018. Its leverage fell from -1x to -0.5x afterwards; -0.5x still lost 62% peak to trough by 2021. XIV was terminated and is missing from the store, which flatters any ETP test.

**3. Carry: weak in what can be tested.**
- G10 currencies, long 3 / short 3 on lagged 3-month rates: Sharpe 0.35 (-0.08 to 0.79) from 2002-07, 0.18 from 2010. Reference rates, not tradable quotes.
- Six currency ETFs, 2 against 2: -0.28, alpha t -2.7.
- IEF only when the curve is upward: 0.52, against 0.56 for holding IEF.
- Three to six assets cannot test cross-asset carry. That needs individual contracts in 40+ markets. The project's own `xs_premia` futures replication, which mixes value, momentum and yield, faded to 0.12 after October 2012.

**4. Literature**
1. Dew-Becker & Giglio 2025, Chicago Fed WP 2025-17 (full text searched): break around 2010, option alphas since then near zero. The strongest evidence here; it agrees with our numbers.
2. Same authors 2023, NBER WP 31833 (excerpt): traded option returns converged to synthetic ones.
3. Cboe PUT factsheet, Sept 2025 (excerpt): since 2007 PUT 6.7% a year, Sharpe 0.49, beta 0.61; S&P 500 10.7%, 0.60.
4. Israelov & Nielsen 2015, FAJ (abstract): the short-volatility part of covered calls had a Sharpe near 1.0 but under 10% of the risk.
5. Wysocki 2025, arXiv 2508.16598: at-the-money put selling had in-sample drawdowns above 60-80%; one out-of-sample year only.
6. BIS Quarterly Review, March 2018: XIV lost 84%; rebalancing drove the VIX spike.
7. Augustin, Cheng & Van den Bergen 2021, FAJ (abstract): feedback loop in short-volatility products.
8. Vilkov et al., 0DTE paper (seminar abstract, summary): 0DTE open interest does not propagate volatility. We found no study showing that 0DTE growth caused the decline.
9. Beckmeyer, Branger & Gayda 2023 (press summary): retail 0DTE traders lose on average.
10. Koijen et al. 2018, JFE (excerpt): carry Sharpe about 0.7 per asset class, 1.1 diversified; weak in global recessions.

We found no study of the VIX roll after 2018.

**5. Infrastructure.** Alpaca paper accounts have options on by default (Level 1 cash-secured puts, Level 3 spreads); SPX, XSP and VIX options in paper since July 2026, without index market data at launch. Its option history starts only in February 2024. Bid/ask end-of-day history: historicaloptiondata.com SPY 2005+ **455 USD**, SPX 1990+ **849 USD**. ORATS from 199 USD (we read this as monthly), history from 2007. Norgate futures 270 USD a year, about 100 markets, individual contracts. Not established: prices for Cboe DataShop, OptionMetrics and Massive (Polygon) options; a complete free source.

## Verdict

| | Verdict | Main way to blow up |
|---|---|---|
| Option selling | **Not worth it** as a source of alpha | A fast crash: full loss down, capped rebound |
| VIX roll | **Not worth it** | An overnight VIX spike before a lagged signal reacts |
| Carry, ETFs and FX | **Not worth it** | Funding-currency jump (CHF, Jan 2015) |
| Carry, futures | Worth a test only **after buying data** (Norgate, 270 USD a year); low priority | Joint unwind in a recession |

Limits: samples are short, so small positive alphas cannot be excluded. Buy-write funds are close to, not the same as, put-writing. The own data stop in 2021.

## Next steps
1. Owner decides on the Cboe hold. If lifted, rerun section 1 on PUT/BXMD/CNDR and section 2 on VX contracts: about half a day of work, no cost. We expect it to confirm, not overturn.
2. Check Norgate's market list and terms, then pre-register one diversified futures carry test. A broker for futures is also needed; whether Alpaca offers them was not checked.
3. Do not build options infrastructure for return. Revisit only for hedging.

## Chart data
`chart_vrp.csv`: statistics per series and period. `chart_vrp_equity.csv`: monthly growth of 1, each series from its own start, to 2021-12.
