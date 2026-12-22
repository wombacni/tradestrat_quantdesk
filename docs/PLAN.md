# QuantDesk: project plan

_Last updated: 22 Dec 2026_

> **Direction, 22 Dec 2026.** After a review of all results the owner set the research direction: a two-part
> book (a return-seeking part, where return from market exposure is acceptable if named as such, and a modest
> uncorrelated part), technical and momentum work stays open, the method is unchanged, Bloomberg data later,
> no live data. Three new research lines: small-cap quality, futures trend and carry, closed-end fund discounts.
> The record is [research/department-review-2026-12/DECISION.md](research/department-review-2026-12/DECISION.md);
> it takes precedence over the roadmap in section 5 where they differ.

## 1. Goal

Two halves, one app:

- **Market** (home page): a statistical market overview. Where money is rotating (sectors,
  styles, risk appetite, intraday leaders and laggards) and how unusual today's moves and
  volatility are relative to adaptive ranges. Details in [MARKET.md](MARKET.md).
- **Strategies**: one place to **create, test, evaluate and refine** systematic strategies over time:

- start with three families: **pairs trading**, **momentum**, **ETF vs constituent basket**
  (Dec 2026: momentum and ETF basket replaced by **trend pullback** and **opening** strategies, plus a
  parameter-research layer; see STRATEGIES.md)
- every strategy is a config entry plus a small Python module, so adding one is cheap
- results are recomputed automatically every trading day on free data
- every change (code, parameters, design) is a git commit and is visible on the dashboard
- the dashboard is a fast, minimal static site on GitHub Pages: no server, no database, no cost

Non-goals for now: live trading, tick data, paid data feeds (intraday bars are used only for the market page). Each is a later phase
(see roadmap) and the architecture leaves room for it.

## 2. Architecture

```
                ┌──────────────────────── GitHub Actions (pages.yml) ───────────────────────┐
 push to main   │                                                                           │
 or schedule ──►│  1. restore price cache (actions/cache)                                   │
 (hourly + close)│  2. quantdesk.pipeline                                                    │
                │       config/market.yaml → market.build_market() → market.json, market/*  │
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

1. **Git history** of code and config. The History page renders it with tags
   (`config`, `strategy`, `engine`, `dashboard`, `docs`, `ci`, `data`).
2. **`history/metrics.csv`**, appended by every scheduled run: date, strategy, config hash, git
   sha, CAGR, Sharpe, max drawdown, YTD. The History page charts Sharpe over time. A jump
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
| Research store (local) | Yahoo daily (~7,000 US tickers from 2000), Alpaca 1-min QQQ/SPY (2016+), Dukascopy 1-min DAX CFD (2013+), S&P 500 membership, FRED DTB3 | Downloaded once on a PC with `scripts/fetch_data.py`, moved via a GitHub release, read with `--source local`. Provider-agnostic Parquet format; Bloomberg / CSV adapters for later. |
| Upgrade path | Bloomberg / Norgate / Polygon / EODHD | Plug in as a provider of the local store (`quantdesk/providers/`). |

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

### Phase 0.5: market overview ✅
- Market home page: volatility ranges (EWMA σ, 2σ flags, normal vol range, vol cone, expected-move
  cone), sector rotation (RRG-style map, volume share, time-of-day RVOL, intraday leaders),
  risk-appetite spreads, regime (VIX term structure, correlation, breadth)
- Hourly intraday refresh during US hours
- Strategy lifecycle status (research → testing → paper → live → retired) and per-strategy
  version history

### Phase 0: foundation ✅
- Engine, backtester, metrics, three strategy families, five configured strategies
- Static dashboard, Actions pipeline, daily refresh, metric history, changelog page
- Plan and documentation

### Next for the market page
- Per-stock drill-down inside a sector (which constituents drive the rotation)
- Implied-vol data per asset (needs a paid or keyed source) to compare implied vs realized
- Alerts (e-mail / Telegram) when a ≥ 2σ move or a volatility regime break happens
- Live intraday via browser-side polling of a keyed data API, if hourly is not enough

### Phase 1: make the research trustworthy
- Risk-free rate from FRED: excess-return Sharpe, cash earns T-bill yield
- Walk-forward / out-of-sample split shown on every strategy (in-sample shaded)
- Parameter-sensitivity heatmaps (e.g. entry z × lookback) to spot overfitting
- Trade list per strategy (entry/exit, holding period, P&L), and realistic short-borrow cost
- Survivorship-bias-aware universes (point-in-time index membership where obtainable;
  S&P 500 membership is in the local store since Dec 2026, delisted prices still need a paid vendor)

### Phase 2: more strategies
_Superseded on 22 Dec 2026 by the research lines in the decision record (see the note at the top). The list
below is kept as history; several items were tested since and failed (pairs discovery, residual momentum,
short-term reversal, sector strategies)._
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
