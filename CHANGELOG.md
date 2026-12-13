# Changelog

Human-written release notes. Every individual commit is also listed on the dashboard's
Changelog page, and `history/metrics.csv` records how results change run by run.

## 0.1.0 · 2026-12-13

Initial foundation.

- Python engine: data loader (Yahoo Finance with Stooq fallback, cache, synthetic mode),
  next-day-execution backtester with turnover costs, performance metrics
- Strategies: pairs trading with cointegration gate (5 pairs), sector-rotation momentum,
  multi-asset time-series trend, ETF-vs-basket tracking-error stat-arb on XLK and XLE
- Static dashboard: overview, per-strategy pages, changelog; dark and light themes
- GitHub Actions: CI (lint, tests, smoke run) and a weekday data build that deploys to Pages
- Docs: plan, data, strategies (with assessment of arbitrage and market making), dashboard design
