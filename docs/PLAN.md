# QuantDesk: project plan

_Last updated: 27 Dec 2026 (status after the crypto programme and the strategy search; the rest as of 25 Dec)_

> **Goal and direction, 22 Dec 2026.** The goal of the desk is to find strategies that outperform the market and
> to test them so that the result can be trusted. After a review of all results the owner set the direction: for
> now a momentum strategy with high returns, where return from market exposure is acceptable if named as such,
> with rules that limit drawdowns; a book that pairs it with a more balanced, uncorrelated mix as the second
> part; technical and momentum work stays open; the method is unchanged; Bloomberg data later; faster strategies
> on intraday data as a later option. Three research lines were started the same day (small-cap quality, futures
> trend and carry, closed-end fund discounts).
> The record is [research/department-review-2026-12/DECISION.md](research/department-review-2026-12/DECISION.md);
> it takes precedence over the roadmap in section 5 where they differ. What is being worked on now is in
> [WORKPLAN.md](WORKPLAN.md); how the direction developed is in [research/HISTORY.md](research/HISTORY.md).

## 1. Goal

**Find trading strategies that beat the market, and test them thoroughly enough that a good result can be
trusted.** Otherwise one could hold the market and do nothing. The careful method below is the means to that end.
As of 29 Dec 2026 four strategies are Passed, worth a live paper trade but not proven (`config/passed.yaml`), and none has
reached Tier A; the closest candidates and what each has and has not
shown are in the README and in the decision record (sections 2 and 9).

Because the current focus is a return-seeking momentum strategy, two things are always reported side by side and
named: whether a strategy beat its index in return, which more market exposure can achieve, and whether it earned
more than a blend of that index and T-bills at the same exposure, which is alpha.

One repository, three parts:

- **Market** (home page of the site): a statistical market overview. Where money is rotating (sectors, styles,
  risk appetite, leaders and laggards) and how unusual today's moves and volatility are relative to adaptive
  ranges. Details in [MARKET.md](MARKET.md) and [SECTOR_RADAR.md](SECTOR_RADAR.md).
- **Strategies**: one place to create, test, judge and retire systematic strategies. Every tested idea keeps its
  record, whether it worked or not; the index of all of them, with what is still untried and unseen, is
  [research/KNOWLEDGE_BASE.md](research/KNOWLEDGE_BASE.md). The bar a strategy has to pass is in
  [research/next-level/PROTOCOL.md](research/next-level/PROTOCOL.md), section 6.
- **Paper book**: six frozen research results run forward in an Alpaca paper account since 22 Dec 2026, to measure
  execution, not to prove an edge ([PAPER_WORKFLOW.md](PAPER_WORKFLOW.md)).

How the work is done:

- every strategy is a config entry plus a small Python module, so adding one is cheap
- a new idea is pre-registered and approved by the owner before its first backtest; results are judged on
  tradable timing (lag 1), after costs, against a benchmark, with every trial counted
- the site is recomputed by scheduled jobs on free data and served as static files: no server, no database
- every change (code, parameters, design) is a git commit and is visible on the dashboard

Not goals for now: live trading with real money, strategies that depend on speed or an information advantage,
paid data feeds (owner, 22 Dec 2026; the one exception since, ordered by him, is the Databento minute bars).
Strategies that trade more often on 1-minute or 5-minute bars have been tested since 23 Dec; none passed.

The first plan (13 Dec 2026) named three families, pairs trading, momentum and ETF against its constituent basket,
on daily data only. Momentum and the ETF basket were replaced the same day by trend pullback and opening strategies;
the history is in [research/HISTORY.md](research/HISTORY.md).

## 2. Architecture

```
            ┌────────────────────── GitHub Actions ───────────────────────────────────────────┐
 market     │ pages.yml  (every 30 min on weekdays, close run 45 min after the NYSE close)    │
 clock,     │  1. quantdesk.feeds.run     Twelve Data, Yahoo, official feeds → cross-checked  │
 push or ──►│                             cache on the orphan branch market-cache             │
 dispatch   │  2. quantdesk.radar build   sector radar, once a day (close run)                │
            │  3. quantdesk.pipeline      config/market.yaml     → market.json, market/*      │
            │                             config/strategies.yaml → strategies/<id>.json       │
            │                             history/snapshots/     → lab.json, lab/<id>.json    │
            │  4. scripts/build_changelog.py → changelog.json                                 │
            │  5. quantdesk.paper record, build (close run) → paper.json                      │
            │  6. close run commits history/metrics.csv, history/paper/, data-quality log     │
            │  7. upload site/ → Cloudflare Pages, behind a login (docs/HOSTING.md)           │
            │ paper.yml  (22 min before the close) paper trade → market orders, Alpaca        │
            │ market-clock.yml      starts the runs on time (GitHub's own schedule is late)   │
            │ ci.yml                lint, tests, synthetic pipeline, paper-book change gate   │
            └─────────────────────────────────────────────────────────────────────────────────┘
                                                │
                     https://<project>.pages.dev (login; GitHub Pages is switched off)

 Research (local, never in Actions): data/store/ (Parquet, git-ignored) → research scripts
            → history/snapshots/<run>/<strategy>/ and docs/research/ (results only, committed)
```

Why this shape:

- **Static site + precomputed JSON.** The host only serves files. Computing in Actions and
  publishing JSON keeps the site instant and free, and keeps all logic in testable Python. The browser never
  calls a data API, so no key reaches the client.
- **One backtest convention for every strategy.** Strategies return *target weights at the close
  of day t*; the engine applies them to day *t+1* returns and charges costs on turnover. Since 21 Dec 2026 the
  headline of any rule that needs the day-t close uses lag 1 (signal through t-1, fill at the close of t), because
  closing orders must be in by 15:50 ET. Unit tests enforce both.
- **Two data paths, kept apart.** The site runs on live free feeds with cross-checks
  ([DATA_LAYER.md](DATA_LAYER.md)). Research runs on a large local store that is never committed
  ([DATA.md](DATA.md)); only results and descriptions are published, because the repository is public.
- **Config-driven.** Parameters live in `config/strategies.yaml`, research grids in `config/research/`. A config
  hash is shown on each strategy page and recorded in `history/metrics.csv`, so any result can be tied to the
  parameters that produced it.
- **No front-end build step.** Plain ES modules and hand-written SVG charts. Nothing to upgrade, nothing to break.

### Tracking changes over time

1. **Git history** of code and config. The History page renders it with tags
   (`config`, `strategy`, `engine`, `dashboard`, `docs`, `ci`, `data`).
2. **`history/metrics.csv`**, appended by the close run: date, strategy, config hash, git sha, CAGR, Sharpe, max
   drawdown, YTD. A jump that lines up with a config hash change is a parameter change, not the market.
3. **`history/snapshots/<run>/`**: one folder per research run, never edited afterwards
   ([RESULTS.md](RESULTS.md)). `local-2026-12-22` holds the corrected records.
4. **`docs/research/next-level/registry.csv`**: the trial register, one row per configuration whose performance
   was looked at.
5. **`docs/research/knowledge_base.yaml`**: one entry per hypothesis, tested or only considered.
6. **`CHANGELOG.md`**, short human release notes.

Changes go through a branch and a pull request; CI runs lint, tests and a synthetic smoke run; the owner approves
merges. A change to a paper book needs the owner's explicit yes ([PAPER_WORKFLOW.md](PAPER_WORKFLOW.md)).

## 3. Data (summary, details in [DATA.md](DATA.md) and [DATA_LAYER.md](DATA_LAYER.md))

| Need | Source (free) | Notes |
|---|---|---|
| Market page: 27 US ETFs and FX | Twelve Data Basic, primary | 8 credits a minute, 800 a day; values cross-checked against Yahoo and, with a key, Finnhub |
| Market page: indices, futures, VIX, volume | Yahoo Finance via `yfinance` | Unofficial, rate-limited; also the cross-check for the ETFs |
| Yields and policy rates | US Treasury, Bundesbank, ECB, NY Fed | Official daily values; FRED (API key) as a cross-check |
| Strategies on the site | Yahoo daily, cached | The daily Pages job cannot reproduce the research runs; research records are read from `history/snapshots/` |
| Paper account | Alpaca paper API | Orders at 15:38 ET for the close; daily bars respect the free plan's 15-minute limit |
| Research store (local) | Yahoo daily (about 6,600 US tickers from 2000), Alpaca 1-minute QQQ and SPY (2016 on), Dukascopy 1-minute DAX CFD (2013 on), S&P 500 membership, FRED DTB3 | Downloaded once with `scripts/fetch_data.py`, read with `--source local`. Every write is checked; `scripts/data_version.py` names the state of a dataset |
| US stocks with the dead ones (local) | Alpaca daily bars from 2016, read through the checked panel `quantdesk/us_panel.py` | Members of S&P 500/400/600 and Russell lists by quarter |
| Minute bars (local) | Databento (Nasdaq-100 stocks, May 2018 on, bought); Alpaca (funds, large, mid and small cap members, 2016 on, free) | [DATA.md](DATA.md). Never committed |
| External research sets (local, `data/store/ext/`) | French, AQR, OSAP, JKP factor libraries, 1,454 ETFs, 54 indices, futures samples, Cboe indices and VIX futures, crypto, municipal closed-end funds, calendars and more | One data sheet each: [research/next-level/data/INDEX.md](research/next-level/data/INDEX.md). Never committed |
| Known gap | Delisted stocks before 2016, point-in-time fundamentals, dead closed-end funds, real futures bars | In the daily store 25% of index members are missing in 2005 to 2021, so the older stock records can be too good |
| Later | Bloomberg | Adapter stub `quantdesk/providers/bloomberg.py`; API if available, otherwise a manual export |

## 4. Dashboard (summary, details in [DASHBOARD.md](DASHBOARD.md))

Four boards of tiles; each tile opens a full view with its own address.

- **Desk**: what matters today, across everything.
- **Markets**: a time on every price, volatility ranges, sector rotation, risk appetite, trading hours, and the
  eleven S&P 500 sectors with the large stocks that behave unusually (sector radar).
- **Research**: one row per record with its test result, the audit's advice (improve, hold, retire), what was
  unseen, when the rule trades and how many settings were tried; a tearsheet per record; the thirteen
  pre-registered ideas of December 2026 with the report; the research log, results over time and the commit
  timeline.
- **Paper**: the six books, one page per book, the netted account, orders, fills and slippage against the
  official close.
- Bento design, dark or light, phone first.

## 5. Roadmap

The original phases, with what became of each. The current work list is [WORKPLAN.md](WORKPLAN.md) ("How to resume" says
where things stand); the direction is the decision record named at the top.

| Phase (plan of 13 Dec 2026) | Status on 27 Dec 2026 |
|---|---|
| 0: engine, backtester, metrics, static dashboard, Actions pipeline | Done (13 Dec) |
| 0.5: market overview, hourly refresh, lifecycle status | Done (13 Dec); since then the multi-source data layer (21 Dec) and the sector radar (22 Dec) |
| 1: make the research trustworthy (risk-free rate, walk-forward, sensitivity, trade lists, point-in-time universes) | Done and taken further: validation toolkit (13 Dec), results contract (14 Dec), tradable timing (21 Dec), audit and corrected records, pre-registration protocol and trial register (22 Dec), checked US stock panel with dead companies (24 Dec). Open: delisted prices before 2016 |
| 2: more strategies (pairs discovery, residual momentum, short-term reversal, sector strategies, risk parity) | Tested, none passed. Pairs discovery, stock and index reversal, sector-relative rules, VIX rules, swing setups, momentum rotation, thirteen pre-registered ideas, four follow-up tests, the tests of 23 to 27 Dec (coins included) and about 300 screened ideas are in the knowledge base. Not tested from the old list: Kalman hedge ratio, PCA residual reversal, ETF premium to net asset value |
| 3: portfolio layer | Two books recorded (`portfolio_core`, `portfolio_multi`); three VIX overlays on six strategies (18 tests) improved none of them; the review's team D found the portfolio layer the most sensible place to work, with no edge shown. A rebuild of the core book needs a pre-registration |
| 4: toward live | Paper trading on Alpaca runs since 14 Dec (two books) and 22 Dec 2026 (six books). Live trading is not planned |

Still open for the market page: implied volatility per asset (needs a paid or keyed source), alerts on unusual
moves, live intraday in the browser. None is scheduled.

## 6. Setup checklist

1. Hosting, secrets by name and what runs where: [HOSTING.md](HOSTING.md). GitHub Pages is switched off.
2. This repository is public; what must not be public is in the private repository named there.
3. Repository secrets, all optional (without them the build degrades to Yahoo and the official feeds, and the paper
   job sends nothing): `TWELVEDATA_API_KEY`, `FINNHUB_API_KEY`, `FRED_API_KEY`, `ALPACA_API_KEY`,
   `ALPACA_SECRET_KEY`, `STOOQ_API_KEY` (smoke test only).
4. Run the workflow once by hand (Actions → "Build data & deploy dashboard" → Run workflow).
5. Local work: see the README, "Run it locally".
