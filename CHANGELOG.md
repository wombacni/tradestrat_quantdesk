# Changelog

Human-written release notes. Every individual commit is also listed on the dashboard's
Changelog page, and `history/metrics.csv` records how results change run by run.

## 0.8.0 · 2026-12-13

- Deployment versions every CSS and JavaScript reference with the commit id, so a browser never mixes old and new files after a release.
- **Dashboard re-skin** to the approved "calm terminal" design: headline sentence generated from the data, one market table at a time (Unusual, Equities, Commodities, Rates, Sectors) with a Selected panel and Backdrop gauges, plain text tabs, Geist and Geist Mono, graphite palette with one blue note colour (no orange), light and dark. The background globe is back and shows the ten exchanges (green while open); the Trading hours card is replaced by a status button ("5 open") with a list in Berlin time (popover on a laptop, bottom sheet on a phone). Strategies page is evidence first (result dot on its 95% range) and every strategy page opens with an Evidence block. See docs/DASHBOARD.md
- **Research results on the site:** `summary.json` per snapshot folder, an append-only `history/lab_log.csv` (`python -m quantdesk.lab record`) and `site/data/lab.json` written by the pipeline; the five finished runs (pairs, pullback, US and DAX opening range) are the first entries, weak ones included
- **Local data store** for research (`data/store/`, Parquet): daily OHLCV with split- and
  dividend-adjusted prices plus the raw close, 1-minute intraday bars in exchange time, universe,
  point-in-time S&P 500 membership and T-bill rates. Built once with `scripts/fetch_data.py`
  (Yahoo, Alpaca, Dukascopy; CSV and Bloomberg adapters), packed into GitHub release assets and
  used with `python -m quantdesk.pipeline --source local`. See docs/DATA.md
- Local data download checked against the live services: new iShares holdings URL, FRED
  reachable again (no custom User-Agent), intraday bars drop US half-day after-hours trades and
  DAX CFD quotes on Xetra holidays, the Alpaca step is skipped cleanly without keys, and the
  market page's futures and world indices are part of the download universe
- Research "trades" now counts round trips (position openings) instead of days on which a weight
  changed: strategies report `extras["n_trades"]` (a pairs spread entry is one trade), daily
  strategies without it fall back to counting openings from the weights. The Parameter sets
  column is labelled "Trades" for every strategy (was "Moves" for daily ones)
- Validation toolkit `quantdesk/validation.py`, one yardstick for all strategy work: walk-forward
  out-of-sample folds with embargo and plateau (grid-neighbourhood) selection, stationary block
  bootstrap CI for Sharpe, probabilistic and deflated Sharpe (moved from research.py, checked
  against the paper's example), parameter-plateau report and a JSON-safe `validate()` summary.
  Defaults in the new `validation:` section of config/strategies.yaml. Not yet on the dashboard
- New strategies **Pairs · Cointegration discovery** and **Pairs · Distance baseline (Gatev)**
  (family `pairs_auto`): pairs found automatically every month among same-sector S&P 500
  members, ETF themes and share-class twins; 12-month formation, 6-month trading, hedge ratio,
  mean and sigma fixed at formation, Benjamini-Hochberg FDR across all tests of a date, time
  stop at 2x half-life. Judged out of sample on the local store (2001-2026, results in
  `history/snapshots/local-2026-12/`): cointegration Sharpe 0.35 at 5 bp (CI 0.02-0.71) but
  0.11 at 10 bp and 2% average exposure; distance negative. Not a credible edge after costs,
  status research. New `scripts/run_validation.py` writes such snapshots for any strategy;
  the walk-forward switch cost now scales with gross exposure when given
- **Momentum pullback · Stocks** rebuilt as a short-term swing strategy: daily leaders by
  52-week-high nearness among point-in-time S&P 500 members (local store), a 2-8 ATR pullback
  from a recent high, 10/20 EMA cross up, next-day fill, failure exit after 5 days, 10-day EMA
  trailing exit for working trades, 20 slots with idle capital in SPY. The old version never
  sold (median holding 5 years) and its profit came from today's winners list. Researched on
  2001-2021 in five design questions, 2022-2026 held out (85 trials, results in
  `history/snapshots/local-2026-12/pullback_stocks_st/`): out-of-sample active return vs SPY
  negative (IR -0.38, CI -0.76 to 0.02), held-out years -3.5% a year vs SPY. No credible edge,
  status research. New `scripts/research_pullback.py`; Signals tab shows the new stages
- **Opening range breakout** (QQQ, DAX) rebuilt and re-tested on 1-minute bars (QQQ/SPY
  2016-2026, DAX CFD 2013-2026): new fill simulator (fills on 1-minute bars, stop and entry
  gap-through fills, worse outcome on same-bar ambiguity, no target fill in the entry bar; the
  old code filled gapped stops at the stop price), explicit costs in cents / index points per
  order type, unlevered and 1%-risk / 4x sizing, the Zarattini & Aziz (2023) open entry, ATR or
  range stops, close / target / trailing exits, gap, relative-volume and ATR-regime switches,
  data-hole days skipped and counted. The 2023 paper replicates gross on QQQ (+603% vs +676%,
  24% hit rate) but costs take about two thirds of it and after publication its Sharpe is
  0.3-0.5 (CI across zero). Walk-forward over 180 sets, 2024-2026 held out and read once
  (`history/snapshots/local-2026-12/open_*`): no credible edge after costs on QQQ, SPY or the
  DAX; status research. New `scripts/orb_research.py`; the dashboard shows the strategy's own
  cost per side
- **Qullamaggie swing setups** (family `qullamaggie`: `qm_breakout`, `qm_episodic_pivot`,
  `qm_parabolic_short`, status research): daily-bar version of Kullamägi's breakout, episodic
  pivot and parabolic short with its own event-driven fill simulator (buy-stops, entry-day stop
  stand-in, partial sale, break-even, 10-day trail, spread/slippage/commission model, borrow
  cost), judged on all 5,886 stocks in the local store with a 2024-2026 holdout
  (`scripts/research_qullamaggie.py`, snapshots `qm_*`). Verdict: no credible edge over SPY
  after costs for any setup; all three lose in the held-out years, and the store's
  survivorship bias favours the long setups. Dashboard panel with the trade profile in R; the
  pipeline passes daily OHLCV to families that need it (`PANEL = True`) and runs their own
  returns. See docs/STRATEGIES.md 3b
- **Mean reversion**, two new research families, each with rules and pass/fail criteria fixed
  before any result (`scripts/research_meanrev.py index | stocks`, snapshots
  `meanrev_index_etf/`, `resid_reversal_sp500/`):
  - **Next-day reversal in SPY/QQQ/IWM/DIA** (IBS < 0.2, RSI(2), 5-day long-short, IBS × VIX):
    FAIL. Best is IBS, with 2008-2026 alpha 4.3% a year (t 2.2). It beats exposure-matched
    buy-and-hold and random entries and survives a 15:50 signal (84% of its Sharpe). Its
    alpha t falls to 1.3 at double cost, and its 2017-2026 alpha is t 0.7.
  - **Weekly residual reversal in S&P 500 stocks**: FAIL on every criterion (2012-2026 net
    Sharpe −0.34 at 5 bp, break-even 2.8 bp per side, worse than raw reversal).
  - Generic "Reversal" signal panel on the dashboard. The daily build runs the close-only
    RSI(2) rule; IBS needs OHLC.
- S&P 500 point-in-time membership now resolves renamed tickers: `config/ticker_changes.yaml` maps 31 old symbols (ANTM, BLL, FB, BK, MMC, ...) to the ticker the store holds, with dates and sources; `members_on()` returns store tickers (`original=True` keeps the file's label). Coverage of members with prices rose by 1.6-4.0 points per era; pairs and pullback snapshots re-run on it

## 0.7.1 · 2026-12-13

- Removed the strategies **Trend pullback · Indices (long-term)**, **Opening · US intraday momentum**
  and **Opening · DAX intraday momentum**; the opening family now only has the range breakout
- Strategies overview: the one-sentence description under each name is gone (still on the strategy
  page under "How it works")

## 0.7.0 · 2026-12-13

- New strategies: **trend pullback** on index ETFs (long-term, 50/200 MA) and on US large caps
  (short-term, 20/50 MA): strong run, correction of at least a third, MA cross back up, exit below
  the correction low
- New **opening strategies** for the US and European open: intraday momentum (first 30 minutes →
  last 30 minutes) and opening range breakout, on 5-minute bars stored day by day
- Removed: sector-rotation momentum, multi-asset trend and both ETF-vs-basket strategies
- Pairs: mean-reversion half-life filter on top of the cointegration gate
- **Parameter research** after every close: grid search, out-of-sample check, deflated Sharpe ratio,
  saved to `history/research/`; new Research tab
- Strategy pages: "How it works", visual rule stepper on Setup with the papers behind each strategy
- All times in Berlin time; new **Trading hours** card on the Overview

## 0.6.1 · 2026-12-13

- Globe: continents at 1° resolution (~7,000 dots sized to read as solid shapes), smooth 60 fps animation,
  dots batched per depth band; card backdrop blur removed so the page stays fluid over the animation

## 0.6.0 · 2026-12-13

- Background: a slowly turning globe made of data points, with arcs and pulses between financial centres
  (Natural Earth land mask, canvas, ~30 fps, paused in background tabs, still frame for reduced motion)
- Rotation map: tap a sector to keep it selected (trail highlighted, others dimmed); tap elsewhere to clear
- Tech accents: dot-matrix backdrop, glowing active controls, translucent cards

## 0.5.0 · 2026-12-13

World markets board on the Overview.

- Markets card by category: Equities (S&P 500, Nasdaq 100, Euro Stoxx 50, DAX, FTSE 100, Nikkei 225,
  Emerging markets), Commodities (gold, silver, Brent, WTI), Bonds (US 2Y/10Y/30Y, Bund 2Y/10Y)
- 1D / 1W / 1M / YTD switch; yields in % with changes in basis points; 2× normal-day badge
- Indices and commodities get full volatility pages; new yield sources: US Treasury CSV, Bundesbank

## 0.4.0 · 2026-12-13

Polish: usable statistics, written-out names, haptic design.

- Volatility shown as a normal daily / weekly / monthly move, today's move as a multiple of a normal day,
  next-month 68% / 95% price ranges, Low–Extreme levels, big days vs expected, VIX implied daily move
- Sector and ticker names written out everywhere (market and strategy pages)
- Rotation map without overlapping labels; volatility list as two-line rows with wrapping filter chips
- No pinch zoom, no horizontal overflow, no layout jump when switching tabs
- Animated background, card depth, press feedback and view transitions

## 0.3.0 · 2026-12-13

Redesign: mobile-first, minimal and technical.

- Bottom tab bar on iPhone (Market · Strategies · History), sticky sub-tabs, home-screen install
- Market split into Overview (pulse strip, regime tiles, signals, sector heatmap, biggest σ moves),
  Rotation and Volatility tabs; explanations moved behind (i) buttons
- Strategies as cards with sparklines; strategy pages split into Performance / Signals / Returns / Setup
- Geist and Geist Mono (self-hosted), new colour tokens, touch-enabled chart crosshair
- Shorter rule-based signals (title + one data line)

## 0.2.0 · 2026-12-13

Market overview becomes the home page; strategies move to their own tab.

- Market page: adaptive volatility ranges (EWMA σ moves with 2σ flags, realized vol vs its
  1-year normal range, percentiles, Bollinger bands, forward expected-move cone, volatility cone),
  sector rotation (RRG-style map, dollar-volume share shift, time-of-day adjusted RVOL,
  intraday leaders/laggards), risk-appetite spreads with z-scores, regime tiles (VIX, VIX term
  structure, correlation, breadth), and a rule-based "What stands out" summary
- Strategies tab: lifecycle status per strategy and an Evolution card with config versions
- Hourly refresh during US market hours; metric history is still recorded once a day
- Config hash now changes only when a strategy's family or parameters change
- Docs: `docs/MARKET.md`

## 0.1.0 · 2026-12-13

Initial foundation.

- Python engine: data loader (Yahoo Finance with Stooq fallback, cache, synthetic mode),
  next-day-execution backtester with turnover costs, performance metrics
- Strategies: pairs trading with cointegration gate (5 pairs), sector-rotation momentum,
  multi-asset time-series trend, ETF-vs-basket tracking-error stat-arb on XLK and XLE
- Static dashboard: overview, per-strategy pages, changelog; dark and light themes
- GitHub Actions: CI (lint, tests, smoke run) and a weekday data build that deploys to Pages
- Docs: plan, data, strategies (with assessment of arbitrage and market making), dashboard design
