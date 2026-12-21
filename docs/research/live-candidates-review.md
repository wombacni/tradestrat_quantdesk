# Live-candidate audit: five strategies before the Alpaca paper forward test

Audit date 2026-12-21. Read-only: records in `history/snapshots/local-2026-12-14/`, store `data/store/`
(no file edited, no order placed, no API called). Every number comes from a record file or a script in
the appendix. "Frozen rule" = the parameters in each `meta.json` `frozen_params`, which is what the
forward test would trade; the record's headline `ret` is a walk-forward path with parameters
re-chosen each fold, which is a different thing (finding F2).

## Verdicts

| Strategy | Verdict | One-line reason |
|---|---|---|
| mom_rot_ndx100 | Forward-test with a dashboard caveat | Clean holdout reproduces exactly, but 5 names, 44% vol, -42% DD, holdout return is 68% five tech names; no significant edge over QQQ. |
| mom_rot_sp500 | Forward-test with a dashboard caveat, small size, not at full size next to ndx100 | Same engine; daily returns 0.77-0.82 correlated with ndx100; meta.json omits `weighting: inv_vol`; one wrong-company price series was held. |
| mom_rot_sectors | Forward-test with a dashboard caveat (lowest priority, "null reference") | IR 0.05 / 0.16, 8 of 17 folds positive; the industry-ETF list was chosen with hindsight. Cheap and liquid, so no reason to block. |
| dual_momentum_etf | Do not forward-test as a candidate (optional: run as a labelled risk-control reference) | IR below zero in every window, 1 of 14 folds positive, 0 of 24 grid cells positive even in-sample; holdout max DD -25.6% vs SPY -24.5%. |
| portfolio_core | Forward-test with a dashboard caveat, but instead of its components, not on top of them | Best Sharpe (0.97 / 1.07) but 59-78% of the weight is ETF reversal and the rest is the two momentum books already listed; DSR 0.62 on 554 trials. |

## Findings, ranked

1. **The holdout is the only clean evidence for the frozen rule, and it rests on a handful of names.** In the
   2022+ holdout the top 5 contributors supply 68.0% (ndx100: WDC, PLTR, NVDA, STX, MU) and 69.1%
   (sp500: WDC, SNDK, PLTR, MU, NVDA) of total contribution; the top 10 supply 101% / 95%. Zeroing the top 3
   names takes CAGR from 26.1% to 11.3% (ndx100) and 31.0% to 10.2% (sp500) (`a5_conc.py`).
2. **The headline is not the rule being traded.** The frozen rule on the development days is in-sample:
   ndx100 34.5% CAGR against the record's walk-forward 24.7%; sp500 12.4% against 11.5% (`a3b.py`). Only the
   2022+ holdout is out of sample for the frozen parameters, and it was read once. Also, the sp500
   `meta.json` `frozen_params` leave out `weighting: inv_vol` (it is in `design_answers`): equal weight gives
   37.1% holdout CAGR, inv_vol reproduces the record (31.0%) to 5e-9 per day (`a3c.py`). ndx100 reproduces exactly.
3. **Survivorship is large before 2019 and small after.** 25% of index members had no price in the dev
   window, 4% in the holdout. Rough overstatement of the dev-window stock results: 1-4 points a year
   (inference, see section 1).
4. **The risk/return chart mixes windows.** ndx100 vol 29% (walk-forward) vs 44% (holdout); sp500 CAGR 11.5%
   vs 31.0%. Label the window on the chart.

## 1. Survivorship and data bias

Index members without a price on the day (`a2_survivorship.py`, per-date, from the membership files):

| Year | ndx100 members / with price / missing | sp500 members / with price / missing |
|---|---|---|
| 2007 | 99 / 51 / 48% | 490 / 300 / 39% |
| 2010 | 99 / 59 / 40% | 493 / 338 / 31% |
| 2013 | 100 / 66 / 34% | 497 / 367 / 26% |
| 2016 | 105 / 78 / 25% | 504 / 407 / 19% |
| 2019 | 103 / 93 / 10% | 505 / 446 / 12% |
| 2021 | 102 / 93 / 9% | 505 / 463 / 8% |
| 2024 | 101 / 97 / 4% | 503 / 482 / 4% |
| Mean, dev window (ndx100 2010-03..2021, sp500 2005..2021) | 25.2% | 25.6% |
| Mean, holdout 2022+ | 3.8% | 4.2% |
| Membership intervals with no price file | 78 of 310 (70 of 271 tickers) | 425 of 1,261 (414 of 1,182 tickers) |

All 78 and 425 missing intervals ended before 2026 (the names left the index). Matches `coverage.csv` (year-end
shares, e.g. ndx100 57% in 2007, 93% in 2021).

**Size of the bias.**

- The only measurable anchor is the equal-weight basket vs an ETF that holds all members (`a3_ewbias.py`).
  No Nasdaq-100 equal-weight ETF is in the store, so only the S&P 500 is measured:

  | Window | `bench_ew` of covered S&P 500 members | RSP (all members) | Gap |
  |---|---|---|---|
  | 2007-03..2012 | 6.9% | 3.4% | 3.5 pts |
  | 2013..2018 | 12.5% | 11.1% | 1.3 pts |
  | 2019..2021 | 24.9% | 23.4% | 1.6 pts |
  | 2022..2026 | 8.1% | 7.2% | 0.8 pts |
  | 2010-03..2021 | 16.2% | 14.5% | 1.7 pts (RSP fee 0.2% is inside the gap) |

  Missing names therefore earned roughly 7 points a year less than covered names (1.7 / 0.25), and about 10 in
  2007-12. Direction: the stock results are **overstated**.
- Estimate for the five-name books (inference, not measured): bias = missing share (0.25) x relative
  selection propensity (0.5 to 1; failures had weak momentum, acquired names often strong) x return gap of 7 to 15
  points = **about 1 to 4 points a year in the dev window, under 0.5 in the holdout** (4% missing).
  The record's `bench_ew` is biased the same way, so IR against the equal-weight basket is only partly
  affected.
- Sensitivity to which names exist (`a6_thin.py`, drop a random 25% of tickers, 40 draws, frozen rule):

  | Book | Window | Full universe | Thinned mean (sd) | Range |
  |---|---|---|---|---|
  | ndx100 | dev 2010-21 CAGR | 34.5% | 29.1% (4.0) | 19.3-37.7% |
  | ndx100 | holdout CAGR | 26.1% | 15.8% (8.6) | -0.1-34.7% |
  | sp500 | dev 2010-21 CAGR | 17.7% | 18.2% (2.5) | 11.6-25.1% |
  | sp500 | holdout CAGR | 31.0% | 29.0% (6.4) | 15.2-46.2% |

  The result depends on whether a few mega-winners are in the list; the spread from the missing-name set
  (+-4 to +-9 points) is larger than the excess over the benchmark.
- **Ticker reuse.** Detected cases (`a2_survivorship.py`, `a12_reuse.py`, `a13_ep.py`, `a14_scan.py`):
  - `EP` (S&P 500, El Paso 2003-2012): the store series is a penny stock ($0.03 to $3.20 raw close) with
    25 member-days of |return| over 50%. The sp500 book held it in 14 spells 2002-2011 (net contribution -0.2%
    of book total). Excluding it changes frozen CAGR 2005-21 from 12.4% to 13.1%, 2010-21 from 17.7% to
    17.5%, holdout unchanged. Small, but it proves the reuse check misses cases; `config/ticker_changes.yaml`
    has no `EP` entry.
  - Membership intervals whose price series starts more than 60 days after the interval start: 17 (ndx100) and 45
    (sp500), e.g. SNDK (old SanDisk 2007-2016, store series is the 2025 spin-off), FOX, CF, EA (one row in the
    store). No overlap with a wrong-company period was found for those held, since membership AND price is
    required; the late-start names simply count as missing.
  - Other 50% moves while a member are 2008-09 financials (GNW, AIG, HIG), PARA, VRTX and PDD: real.
  - Only 2 ndx100 and 17 sp500 tickers have store data ending before 2026-11, mostly reused tickers
    (AVB, EQR, EA), so there is no delisted sample in the store to measure the bias directly.

## 2. Concentration and risk

Out-of-sample paths from `returns.csv` (headline = `oos==1 & holdout==0`) (`a4_risk.py`):

| Record | Window | Days | CAGR | Vol | Sharpe | Max DD | Worst day | Worst month | % months up |
|---|---|---|---|---|---|---|---|---|---|
| ndx100 | headline | 2,983 | 24.7% | 29.2% | 0.90 | -38.7% | -15.8% (2020-03-16) | -22.1% (2012-05) | 63% |
| ndx100 | holdout | 1,241 | 26.1% | 43.9% | 0.75 | -41.8% | -11.3% (2025-03-10) | -30.9% (2026-07) | 52% |
| sp500 | headline | 4,280 | 11.5% | 28.7% | 0.52 | -65.8% | -15.5% (2020-03-16) | -19.0% (2018-10) | 59% |
| sp500 | holdout | 1,241 | 31.0% | 44.0% | 0.83 | -41.3% | -11.8% (2022-05-09) | -24.0% (2026-07) | 57% |
| sectors | headline | 4,280 | 10.0% | 25.6% | 0.50 | -48.2% | -15.9% (2020-03-16) | -17.7% (2020-03) | 63% |
| sectors | holdout | 1,241 | 10.9% | 29.9% | 0.50 | -34.6% | -9.7% (2022-05-09) | -20.0% (2022-06) | 62% |
| dual mom. | headline | 3,525 | 8.3% | 14.8% | 0.61 | -33.7% | -10.9% (2020-03-16) | -12.6% (2020-03) | 68% |
| dual mom. | holdout | 1,241 | 6.0% | 13.2% | 0.51 | -25.6% | -3.8% (2022-04-29) | -8.9% (2022-04) | 58% |
| portfolio_core | headline | 2,887 | 13.1% | 13.6% | 0.97 | -20.1% | -4.8% (2011-01-20) | -8.1% (2011-09) | 71% |
| portfolio_core | holdout | 1,278 | 15.1% | 14.1% | 1.07 | -14.9% | -5.8% (2025-04-04) | -7.6% (2022-06) | 65% |

Largest single-name contribution and top-5 share:

| Source | ndx100 | sp500 | sectors | dual mom. |
|---|---|---|---|---|
| Record `top_contributors` (whole path): top 1 / top 5 / top 10 | TSLA 11.0% / 41.1% / 59.9% | WDC 7.8% / 26.5% / 44.4% | XME 21.1% / 71.1% / 94.0% | SPY 47.7% / 100% / 100% |
| Rebuilt frozen rule, dev 2010-21 (in-sample): top 1 / top 5 | TSLA 14.9% / 44.4% | NVDA 13.1% / 38.9% | n/a | n/a |
| Rebuilt frozen rule, holdout: top 1 / top 5 / top 10 | WDC 17.9% / 68.0% / 101% | WDC 23.6% / 69.1% / 95.2% | n/a | n/a |
| Holdout CAGR with top 1 / 3 / 5 names zeroed | 19.8% / 11.3% / 4.9% (from 26.1%) | 21.4% / 10.2% / 5.4% (from 31.0%) | n/a | n/a |

Contribution = sum of weight x daily return per name, as a share of the book's total (`a5_conc.py`).

**Why 44% vol after 2021 (rebuilt frozen path).** ndx100 book vol 30.1% (2010-21) to 43.9%; sp500 28.3% to
44.0%. QQQ went 19.5% to 23.8%, so market volatility explains little. The holdings changed:
- average 63-day vol of the held names 40% to 55% (ndx100), 41% to 57% (sp500);
- average pairwise correlation of the five holdings 0.34 to 0.37 (ndx100), 0.30 to 0.38 (sp500);
- by year ndx100 vol was 36% (2022), 28%, 34%, 47% (2025), 66% (2026); 2025-26 holdings are AI and memory
  names (PLTR, APP, MSTR; MU, STX, WDC, SNDK), a single theme;
- holdout beta to QQQ 1.33 (ndx100), 1.18 (sp500); to SPY 1.59 and 1.49 (correlation 0.64 and 0.59 with SPY).

July 2026 lost -30.9% (ndx100) and -24.0% (sp500). Holdout troughs of the rebuilt frozen paths: ndx100 -41.8%
on 2026-07-29, sp500 -41.3% on 2025-04-04 (`a15_w.py`).

## 3. Statistical strength

| | ndx100 | sp500 | sectors | dual mom. | portfolio_core |
|---|---|---|---|---|---|
| Trials counted | 36 | 38 | 34 | 36 | 554 |
| Headline Sharpe [95% bootstrap] | 0.90 [0.39, 1.38] | 0.52 [0.07, 1.00] | 0.50 [0.13, 0.92] | 0.61 [0.20, 1.13] | 0.97 [0.51, 1.45] |
| IR vs benchmark [95%] | +0.27 [-0.38, +0.87] vs QQQ | +0.16 [-0.27, +0.61] vs SPY | +0.05 [-0.32, +0.44] vs SPY | -0.22 [-0.82, +0.17] vs SPY | -0.31 [-0.87, +0.23] vs SPY |
| Deflated Sharpe in the record | 0.17 | 0.20 | 0.20 | 0.03 | 0.62 |
| Holdout IR [95%] | +0.63 [-0.27, +1.43] | +0.71 [-0.17, +1.53] | +0.16 [-0.63, +0.92] | -0.32 [-1.01, +0.33] | +0.40 [-0.43, +1.25] |
| Walk-forward folds with test IR > 0 | 9 / 12 | 10 / 17 | 8 / 17 | 1 / 14 | n/a |
| Median / mean fold test IR | 0.17 / 0.21 | 0.08 / 0.22 | -0.07 / -0.03 | -0.93 / -0.74 | n/a |
| Mean train IR vs mean test IR | 0.57 vs 0.21 | 0.70 vs 0.22 | 0.46 vs -0.03 | 0.26 vs -0.74 | n/a |
| Folds where strategy CAGR beat benchmark | 8 / 12 | 7 / 17 | 6 / 17 | 1 / 14 | n/a |
| Grid cells (24) with in-sample IR > 0 | 79% | 100% | 58% | 0% | n/a |
| Chosen cell: in-sample IR / rank in grid | 0.69 / 1st | 0.37 / 3rd | 0.23 / 2nd | -0.08 / 2nd | n/a |
| Holdout vs headline: CAGR / vol / Sharpe | 26.1 vs 24.7 / 43.9 vs 29.2 / 0.75 vs 0.90 | 31.0 vs 11.5 / 44.0 vs 28.7 / 0.83 vs 0.52 | 10.9 vs 10.0 / 29.9 vs 25.6 / 0.50 vs 0.50 | 6.0 vs 8.3 / 13.2 vs 14.8 / 0.51 vs 0.61 | 15.1 vs 13.1 / 14.1 vs 13.6 / 1.07 vs 0.97 |

(Sources: `summary.json`, `meta.json`, `folds.json`, `sensitivity.json`, `a8_stats.py`.)

- **What the deflated Sharpe means here.** The script computes it on the excess-over-benchmark path (line 542 of
  `research_momentum_rotation.py`: `V.deflated_sharpe(oos - b_oos, all_sh, n_trials)`), so 0.17 reads "17%
  probability that the edge over QQQ is real after allowing for the best of 36 trials"; 0.95 is the
  repo's bar. I could not reproduce the exact numbers from saved files (`all_sh` is not stored; my approximation gives
  0.01 / 0.13 / 0.03 / 0.00, `a11_dsr2.py`); on the strategies' own returns the same function gives 0.42 / 0.64 /
  0.50 / 0.10. Every version is under 0.95. The raw Sharpe CIs exclude zero for the four single strategies,
  which mostly reflects owning equities, not skill.
- **Plateau vs peak.** ndx100's chosen cell is the best of 24 and sits on the edge of the grid (`top_n` 5 is the
  smallest value tried); neighbours in IS IR: top 10 0.50, top 20 0.38, 3-1 signal 0.46, trend 0.34. So it
  is a monotone trend toward concentration, not a plateau. sp500: top 5 buffer 2 0.49, top 10 0.48, top 20 0.27.
  Sectors: neighbours 0.06 to 0.27 around 0.23.
- **Folds.** ndx100 fold tests range from -1.90 to +2.15; a single fold (2020-21, +2.15) lifts the mean. Dual
  momentum fails in every fold except one.

## 4. Costs and capacity

`costs.json` (per side; 5 bp is 1x, 10 bp is 2x), walk-forward path:

| bp per side | ndx100 Sharpe / CAGR / IR | sp500 Sharpe / CAGR / IR | sectors Sharpe / CAGR / IR | dual mom. Sharpe / CAGR / IR |
|---|---|---|---|---|
| 0 | 0.93 / 25.6% / 0.31 | 0.54 / 12.2% / 0.20 | 0.52 / 10.5% / n/a | 0.63 / 8.5% / n/a |
| 5 (1x) | 0.90 / 24.7% / 0.27 | 0.52 / 11.5% / 0.16 | 0.50 / 10.0% / 0.05 | 0.61 / 8.3% / -0.22 |
| 10 (2x) | 0.88 / 23.8% / 0.23 | 0.50 / 10.7% / 0.13 | 0.49 / 9.6% / 0.03 | 0.60 / 8.1% / -0.24 |
| 20 | 0.83 / 22.0% / 0.15 | 0.45 / 9.3% / 0.06 | 0.46 / 8.7% / n/a | 0.57 / 7.6% / n/a |
| 40 | 0.73 / 18.4% / -0.01 | 0.37 / 6.6% / -0.07 | 0.39 / 7.0% / n/a | 0.51 / 6.7% / n/a |

Turnover per year (walk-forward / holdout): ndx100 13.4x / 12.3x, sp500 12.7x / 14.5x, sectors 7.4x / 6.3x,
dual momentum 4.1x / 6.1x. portfolio_core Sharpe 0.97 at 1x, 0.89 at 2x. Costs are not what threatens
these strategies; the ndx100 excess over QQQ shrinks from +3.2 points (5 bp) to +0.5 at 20 bp.

Execution on Alpaca (what I could and could not verify; no API call was made):
- Orders are market-on-close, decided 12-25 minutes before the close (`config/paper.yaml`). The backtest decides on
  the official close and trades at that close, so the live signal uses a 15:35-15:48 price. For a monthly
  six-month-return ranking this is small, but it is a real gap and the forward test should log it.
- MOC and fractional shares: I believe Alpaca accepts fractional orders only as day orders, not `cls`
  (not verified here). If so, MOC means whole shares.
- Whole-share rounding at 10% slots (ndx100 sleeve 0.5, five names): median pick price $126, p90 $536, p99 $1,740,
  2022+ p90 $916, max $2,691. Current rebuilt ndx100 picks include REGN at $1,041, so one share is 10% of an
  account at $10.4k. A $100k paper account rounds the p90 name by about +-4.6% of the slot; below about $25k
  the book cannot hold five names at 10%. sp500 inv_vol weights run 5% to 40% per name (median max weight 27%, p95 34%), so
  the realised slot is not 10%.
- Liquidity: 63-day median dollar volume of picks is $382M (ndx100) and $169M (sp500); 0.2% of ndx100 picks and
  5.3% of sp500 picks are under $20M (approximate, adjusted close times volume). Irrelevant at paper size.
- ETFs: all sector, industry and dual-momentum ETFs in the store are ordinary US-listed ETFs with 63-day dollar volume
  of $58M (IYT) to $33.8B (SPY); the smallest are IYT $58M, OIH $93M, KBE $121M, XME $147M, XHB $188M, ITB $217M.
  The dual-momentum frozen rule holds only SPY, EFA or AGG. The sector books hold three of 26 ETFs (XLRE from 2015, XLC from
  2018). Tradability and fractionability of each should be confirmed against `GET /v2/assets` before the start (not done).
- Hindsight in the sector universe: `INDUSTRY_ETFS` is a fixed list of 15 ETFs chosen today (SMH, SOXX, XBI, IBB,
  GDX, XME, ...); the top contributors are XME 21%, SMH 18%, GDX 15%, XLE 10%, IBB 7%. ETFs that closed or lost
  assets are not in it.
- Minimum account for the current paper design (two sleeves of 50%, five names at 10%): about $25k for ndx100
  with whole shares, $100k for tidy sizing; a standalone ndx100 book at 20% per name would need about $5.2k for one
  REGN share, $50k for tidy sizing.

## 5. Overlap

Daily-return correlation on common out-of-sample days (2010-09..2026-12, 4,224 days for the four, 4,095 with core)
(`a4_risk.py`):

| | ndx100 | sp500 | sectors | dual mom. | core |
|---|---|---|---|---|---|
| ndx100 | 1 | 0.77 | 0.57 | 0.58 | 0.81 |
| sp500 | 0.77 | 1 | 0.71 | 0.58 | 0.82 |
| sectors | 0.57 | 0.71 | 1 | 0.61 | 0.66 |
| dual mom. | 0.58 | 0.58 | 0.61 | 1 | 0.65 |

Holdout only: ndx100-sp500 0.82, ndx100-core 0.84, sp500-core 0.85.

- ndx100 and sp500 frozen books hold the same symbol on the same day: 81.7% of days in 2010-21 (1.5 common names on
  average, 18% of days with 3 or more), 82.9% in the holdout (1.8 names, 29% with 3 or more), and 100% of days in
  the last 12 months (2.9 common names, 67% of days with 3 or more; weight overlap 53%) (`a7_overlap.py`). 86 of
  101 current ndx100 members are also S&P 500 members.
- `portfolio_core` is P3: inverse volatility of ndx100 momentum, sp500 momentum and ETF reversal (`meanrev_etf_opt`),
  month-end weights. Mean weights: 20.5% / 20.2% / 59.3% in 2010-21, 14.8% / 14.7% / 70.5% in the holdout, last
  11.2% / 11.0% / 77.8% (2026-12-11) (`a8_stats.py`).
- Double counting if core runs next to the stand-alone books in one account: with, say, 100% core, 20% ndx100
  and 20% sp500, the effective ndx100 exposure is 11% + 20% = 31% and sp500 11% + 20% = 31%, i.e. 62% in two
  books with 0.77-0.82 correlation, and the same names are bought twice (netting by symbol in one account is
  required). The core's diversification (ETF reversal at 59-78%) is diluted. Separate paper accounts, or running
  the core as the only account, avoids this.
- The current `paper.yaml` is not the core: it is ndx100 50% plus ETF reversal 50% (fixed, not inverse volatility),
  the closest implemented relative of P3, which weights ETF reversal about 70% in the holdout.

## 6. Pre-registered follow-up tests (no parameter changes)

1. Live-versus-model tracking error per book (fill price vs close, signal time vs close) over the first 3 months.
2. A fixed rule for the dashboard: show each book's top-5 contribution share and the beta to QQQ/SPY beside CAGR.
3. Re-run the sp500 and ndx100 frozen books with a delisted-inclusive vendor (e.g. a point-in-time dataset) before
   quoting any pre-2019 stock number.
4. Pre-register a minimum evidence bar for the paper phase (e.g. 12 months, IR vs QQQ/SPY interval reported, not a
   pass/fail on return) so that a single strong or weak half-year does not decide.
5. Add `weighting` and the `EP` reuse entry to the records/config as a data fix (a change request, not made here).

## Appendix: scripts

All in `/private/tmp/claude-501/s/519547233580/scratchpad/` (run through `run.sh`, which sets
`QUANTDESK_STORE` and `PYTHONDONTWRITEBYTECODE=1`).

| Script | Produces |
|---|---|
| `a1_rebuild.py` | Rebuilds the frozen 6-1 top-5 books (ndx100 equal, sp500 inv_vol) and checks them against the record's holdout (max abs daily diff 3.8e-9 and 4.5e-9) |
| `a2_survivorship.py` | Missing share per date, intervals without price file, late-start and delisted-in-store lists |
| `a3_ewbias.py`, `a3b.py`, `a3c.py` | `bench_ew` vs RSP; headline vs frozen path; sp500 weighting diagnosis |
| `a4_risk.py` | Vol, worst day/month, max DD, correlations (`a4_risk.csv`) |
| `a5_conc.py` | Contribution shares, top-name removal, 2022+ vol decomposition |
| `a6_thin.py` | Random 25% universe thinning, 40 draws |
| `a7_overlap.py`, `a8_stats.py` | Holdings overlap, core weights, fold and grid statistics |
| `a9_cap.py` | Pick prices, dollar volume, ETF liquidity |
| `a10_dsr.py`, `a11_dsr2.py` | Deflated Sharpe cross-checks |
| `a12_reuse.py`, `a13_ep.py`, `a14_scan.py` | Ticker-reuse and data-artefact scans, EP exclusion test |
| `a15_w.py`, `a16_top.py` | Weight spread of the books; top-contributor sums from `meta.json` |
