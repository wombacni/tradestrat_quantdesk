# QuantDesk: project plan

_Last updated: 13 Dec 2026_

## 1. Goal

One place to **build, test and track** systematic strategies over time:

- start with three families: **pairs trading**, **momentum**, **ETF vs constituent basket**
- every strategy is a config entry plus a small Python module, so adding one is cheap
- results are recomputed automatically every trading day on free data
- every change (code, parameters, design) is a git commit and is visible on the dashboard
- the dashboard is a fast, minimal static site on GitHub Pages: no server, no database, no cost

Non-goals for now: live trading, intraday/tick data, paid data feeds. Each is a later phase
(see roadmap) and the architecture leaves room for it.

## 2. Architecture

```
                ┌──────────────────────── GitHub Actions (pages.yml) ───────────────────────┐
 push to main   │                                                                           │
 or weekday ──► │  1. restore price cache (actions/cache)                                   │
 22:30 UTC      │  2. quantdesk.pipeline                                                    │
                │       config/strategies.yaml                                              │
                │          → data.load_prices()   Yahoo (yfinance), Stooq fallback          │
                │          → strategies.<family>.run()  → target weights                    │
                │          → backtest.run_backtest()    → net returns (t+1, with costs)     │
                │          → metrics.summary()          → JSON in site/data/                │
                │  3. scripts/build_changelog.py  → site/data/changelog.json                │
                │  4. scheduled runs append history/metrics.csv and commit it               │
                │  5. upload site/ → deploy to GitHub Pages                                 │
                └───────────────────────────────────────────────────────────────────────────┘
                                                    │
                                   https://<owner>.github.io/tradestrat_quantdesk/
```

Why this shape:

- **Static site + precomputed JSON.** GitHub Pages only serves files. Computing in Actions and
  publishing JSON keeps the site instant and free, and keeps all logic in testable Python.
- **One backtest convention for every strategy.** Strategies return *target weights at the close
  of day t*; the engine applies them to day *t+1* returns and charges costs on turnover. This one
  rule removes the most common source of look-ahead bias, and a unit test enforces it.
- **Config-driven.** Parameters live in `config/strategies.yaml`. A config hash is shown on each
  strategy page and recorded in `history/metrics.csv`, so you can tie any result to the exact
  parameters that produced it.
- **No front-end build step.** Plain ES modules and hand-written SVG charts (~250 lines). Nothing
  to upgrade, nothing to break; it loads in well under a second.

### Tracking changes over time

Three layers, from fine to coarse:

1. **Git history** of code and config. The Changelog page renders it with tags
   (`config`, `strategy`, `engine`, `dashboard`, `docs`, `ci`, `data`).
2. **`history/metrics.csv`**, appended by every scheduled run: date, strategy, config hash, git
   sha, CAGR, Sharpe, max drawdown, YTD. The Changelog page charts Sharpe over time. A jump
   that lines up with a config hash change is a parameter change, not the market.
3. **`CHANGELOG.md`**, short human release notes for meaningful milestones.

Workflow suggestion: make strategy changes on a branch and open a PR. CI runs lint, tests and a
synthetic smoke run. Merge to `main` and the dashboard rebuilds with real data.

## 3. Data (summary, details in [DATA.md](DATA.md))

| Need | Source (free) | Notes |
|---|---|---|
| Daily adjusted closes, US stocks & ETFs | Yahoo Finance via `yfinance` | Primary. Unofficial, rate-limited; one batched call per day is fine. |
| Fallback prices | Stooq CSV | Per-ticker fallback when Yahoo misses a ticker. |
| ETF holdings | Fitted from returns (NNLS) | Avoids look-ahead from today's holdings file. Issuer CSVs (iShares, SPDR) are an optional later input. |
| Risk-free rate | FRED `DTB3` (planned) | For excess-return Sharpe and cash yield. |
| Upgrade path | Tiingo / Alpaca / Polygon / EODHD | Free tiers with an API key, stored as an Actions secret. |

## 4. Dashboard (summary, details in [DASHBOARD.md](DASHBOARD.md))

- **Overview**: equal-weight portfolio KPIs vs SPY, growth-of-$1 for all strategies with
  1Y/3Y/5Y/All range, strategy table with sparklines, correlation heatmap.
- **Strategy page**: KPIs, equity vs benchmark, drawdown, rolling Sharpe, monthly-returns
  heatmap, current positions, parameters, plus a family-specific panel
  (pair z-scores and diagnostics; momentum ranking and rebalance history; ETF basket weights,
  spread z-score, tracking error).
- **Changelog**: metric history chart and the commit timeline.
- Dark by default with a light theme, colour-blind-validated palette, hover tooltips everywhere.

## 5. Roadmap

### Phase 0: foundation ✅ (this commit)
- Engine, backtester, metrics, three strategy families, five configured strategies
- Static dashboard, Actions pipeline, daily refresh, metric history, changelog page
- Plan and documentation

### Phase 1: make the research trustworthy
- Risk-free rate from FRED: excess-return Sharpe, cash earns T-bill yield
- Walk-forward / out-of-sample split shown on every strategy (in-sample shaded)
- Parameter-sensitivity heatmaps (e.g. entry z × lookback) to spot overfitting
- Trade list per strategy (entry/exit, holding period, P&L), and realistic short-borrow cost
- Survivorship-bias-aware universes (point-in-time index membership where obtainable)

### Phase 2: more strategies
- **Pairs:** automated pair *discovery* (cointegration screen within sectors), Kalman-filter
  hedge ratio instead of rolling OLS
- **Momentum:** volatility-scaled cross-sectional momentum on single stocks, residual momentum
- **ETF:** premium/discount to NAV (where issuers publish daily NAV), sector-dispersion trade
- **Stat-arb:** PCA residual mean reversion on a sector universe
- **Short-term reversal**, **risk parity** as a diversifying benchmark

### Phase 3: portfolio layer
- Combine strategies with risk parity / volatility targeting, show marginal contribution
- Regime panel (trend, volatility, rates) and per-regime performance

### Phase 4: toward live (optional)
- Paper trading via Alpaca's free paper API, compare live fills with backtest
- Intraday data for the ETF strategy, which is where most of the real edge lives

## 6. Setup checklist

1. Settings → Pages → Source: **GitHub Actions** (the deploy workflow needs this).
2. GitHub Pages on a **private** repository requires a paid GitHub plan (Pro, Team or
   Enterprise). On the free plan, either make the repository public or keep it private and run
   the dashboard locally.
3. Optional secret `STOOQ_API_KEY` if Stooq starts requiring a key for its CSV endpoint.
4. Run the workflow once by hand (Actions → "Build data & deploy dashboard" → Run workflow).
