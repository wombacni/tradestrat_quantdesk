# Changelog

Human-written release notes. Every individual commit is also listed on the dashboard's
Changelog page, and `history/metrics.csv` records how results change run by run.

## 0.8.0 · 2026-12-13

- **Local data store** for research (`data/store/`, Parquet): daily OHLCV with split- and
  dividend-adjusted prices plus the raw close, 1-minute intraday bars in exchange time, universe,
  point-in-time S&P 500 membership and T-bill rates. Built once with `scripts/fetch_data.py`
  (Yahoo, Alpaca, Dukascopy; CSV and Bloomberg adapters), packed into GitHub release assets and
  used with `python -m quantdesk.pipeline --source local`. See docs/DATA.md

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
