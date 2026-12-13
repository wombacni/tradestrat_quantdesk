# Dashboard design

A calm terminal: graphite and white, one market table at a time, a sentence that says what the day
was, and numbers that explain themselves. When in doubt, show less. The approved mock-up is
`design/concept-terminal-modern.html`.

## Principles

- **A headline sentence per page**, generated from the data (the biggest move in "times a normal
  day", the sector leaders, the S&P 500 volatility level, how many results passed). Never hard-coded;
  a quiet day gets a quiet sentence.
- **One table at a time.** Market tabs: Unusual, Equities, Commodities, Rates, Sectors. The selected
  row is inverse video; the Selected panel next to it gives one plain sentence and a chart (the
  price history in the JSON for that asset; no chart when there is none).
- **Numbers explain themselves.** Every figure has a plain label; where the meaning is not obvious
  (times a normal day, basis points, Sharpe ratio, information ratio, deflated Sharpe, 95% range)
  it has a short explanation on the (i) button or in the Selected sentence.
- **Colour means one thing.** Green/red = direction only. One soft blue (`--note`) marks anything
  unusual (beyond 2 times a normal day, the top or bottom 5% of the year). No orange or amber, no
  gradients on panes, no glow. Series colours for multi-line charts are a separate categorical
  palette (never traffic-light colours), 3:1 or better on both pane colours.
- **Geist for text, Geist Mono for every figure** (tabular). Both self-hosted in
  `site/assets/fonts/` (SIL OFL). Panes are 16px-rounded, rows 46-54 px, hairline borders.
- **Phone first.** Header (brand, find box, status button, theme) on one row at 375 px; bottom tab bar
  (Market, Strategies, History) with the iOS safe area, page padded so it never covers content;
  tables drop their least important column (the "3.3x" figure); tab rows scroll sideways without a
  scrollbar; touch targets are 44 px (small controls extend their hit area); charts keep the
  crosshair by touch while vertical scrolling works; tooltips are clamped to their chart; no
  horizontal page scroll at any width. Pinch and double-tap zoom are blocked; the manifest and
  `theme-color` use the background colour. Order on a phone: headline, table, Selected, the rest.
- **Keyboard.** `/` focuses find, left/right switch table, up/down move the selection, Escape clears.
- **No framework, no build step.** `charts.js` and everything else are dependency-free.

## Tokens (`site/assets/style.css`)

| Role | Dark | Light |
|---|---|---|
| Page / pane / raised / hairline | `#0e0f11` / `#15171a` / `#1d2024` / `#25282d` | `#f4f4f2` / `#ffffff` / `#f0f0ed` / `#e4e4e0` |
| Ink / muted | `#edeef0` / `#8d939c` | `#101114` / `#686d75` |
| Selection (inverse video) | ink on `#edeef0`, text `#0e0f11` | `#101114`, text `#ffffff` |
| Note (unusual) | `#9db2ff` | `#3d5bd9` |
| Up / down | `#58d39b` / `#ff7b72` | `#0a8548` / `#d4382f` |
| Globe land dots | `#3a3f46` | `#c2c2bc` |
| Series 1-8 | `#6ea8fe #2dd4bf #b197fc #f783c5 #c5d86d #56c2e6 #cbbfa8 #a3a9b3` | `#2f6bd6 #0e8f82 #7550e0 #d0357f #728a0e #0a7ba0 #8a7b5f #6b7280` |

`--accent`, `--warn` and `--hot` remain as aliases of `--note` for the family panels in `app.js`.
Default theme: the saved choice, else dark.

## Background globe and exchanges

- `site/assets/globe.js` draws a slowly turning globe of grey land dots (2° Natural Earth mask,
  public domain, embedded as a bitmask) behind the page. Panels are opaque, so it shows in the margins
  and behind the headline: right of the headline on a laptop, behind and above it, dimmer, on a phone.
  Canvas 2D, time-based, batched into 8 depth bands, paused when the tab is hidden, one still frame
  for reduced motion, device pixel ratio capped at 2.
- **Exchange markers:** one per exchange in `EXCHANGES` (`site/assets/exchanges.js`: NYSE, Xetra,
  LSE, Euronext, SIX, JPX, HKEX, SSE, NSE, ASX) at its city. Green with a soft halo while open, small
  and grey while closed, hidden on the far side; refreshed every 30 seconds. Six faint arcs remain.
- **Status button** (top right): a green dot and "5 open", or a grey dot and "all closed". It opens
  the exchange list: open exchanges first (soonest close first), then closed ones (soonest open first),
  each with its city and the time it closes or next opens **in Berlin time**, plus a footnote that
  public holidays are not modelled. A popover under the button on a laptop (also on hover, Escape and
  outside click close it, reachable by keyboard); a bottom sheet with a scrim on a phone (tap outside,
  tap or swipe the handle). There is no exchanges panel and no map in the page.
  `?now=2026-12-11T14:30:00Z` on the URL previews the sessions at another moment.

## Pages

**Market** · tabs Overview / Rotation / Volatility (plain text tabs, no box).
*Overview*: headline, the tabbed market table (tap the period at the top of a column to cycle Today,
1 week, 1 month, This year; Sectors cycle Today, 5 days, 20 days) with the Selected panel,
**Backdrop** (typical S&P 500 day, VIX, sector correlation, share above the 50-day average, each as a
dot on its past-year range from the 1-year percentiles in `market.json`; a reading without range data
shows the value only) and **What stands out** (the signal sentences). *Rotation*: rotation map, flows,
today vs S&P 500, risk-appetite spreads. *Volatility*: per-asset drill-down (`#/m/vol/<ticker>`) with
expected ranges, daily moves against a normal day, normal-move history, volatility by horizon, and
the list of all assets. Methods: [MARKET.md](MARKET.md).

**Strategies** · "evidence first". One row per strategy: the dot (result on unseen years) on a line
(95% range) against a zero mark, a one-line verdict ("Not proven · +0.14 at double cost"), the figure,
and a **vs SPY** tag where the figure is an information ratio against the benchmark. Fed by
`data/lab.json` (below). Strategies in the live config without a result show "Not yet evaluated on
the large data set"; a result whose id is not in the live config still appears, without a link. Below:
growth of $1 in this build's backtest (SPY dashed) and the correlation matrix. The old portfolio KPI
tiles that averaged unlike strategies were removed.

**Strategy** · the **Evidence** block first (verdict sentence, the dot-and-range graphic, the figure,
95% range, figure at doubled costs, variants tried, deflated Sharpe, unseen years, source and run
date, caveats, and "how this result changed" once the log has more than one row), then How it works,
the backtest figures of this build, and tabs Performance · Signals · Setup · Research · Returns.

| Family | Panel |
|---|---|
| Pairs | pair table (z, β, cointegration p, half-life, position, trades, P&L); click a row for its z-score chart with entry/exit bands and its P&L |
| Momentum pullback | holding / setup counts, win rate, holding days of winners and losers, watchlist of the leaders with stage pills and the pullback (in ATR) against the buy zone, latest trades with exit reason |
| Opening | hit rate, profit factor, t-stat, how often the opening bias held, sample-size note, latest 20 sessions |

Every strategy page opens with a one-paragraph **How it works**. Tabs: Performance · Signals ·
**Setup** (the rules as a numbered stepper with the trigger values as chips, the research papers
behind it, the Evolution card, raw parameters collapsed) · **Research** (best in-sample vs
out-of-sample Sharpe, deflated Sharpe, an IS-vs-OOS scatter of every parameter set, ranked table
with the live set marked) · Returns.

**History** · research results over time (every row of `history/lab_log.csv`), Sharpe of each
strategy's backtest per daily run, and the git commit timeline with tags.

All times are shown in Berlin time (CET/CEST).

## Research results: `summary.json`, `lab_log.csv`, `lab.json`

The overview and the Evidence blocks are fed by committed files under `history/`, so the Pages build
needs no local data store. Weak results are kept on purpose.

1. **`history/snapshots/<run>/<strategy_id>/summary.json`**: written by the research script when a
   run finishes (folders without one are ignored). Fields, all required:

   | Field | Meaning |
   |---|---|
   | `id`, `name`, `family` | strategy id (as in `config/strategies.yaml`), display name, family label |
   | `verdict` | `pass` (lower bound above 0, positive at double cost, deflated Sharpe at least 0.95), `inconclusive` (positive but fails a check), `no_edge` (the range straddles zero), `lags_benchmark` (information ratio vs the benchmark not positive), `loses` (negative, most of the range below zero) |
   | `verdict_text` | one plain sentence for the Evidence block |
   | `metric` | `sharpe` or `information_ratio` |
   | `benchmark` | `"SPY"` or `null` |
   | `point`, `lo`, `hi` | the out-of-sample figure and its 95% bootstrap interval |
   | `double_cost` | the same figure at double trading cost, or `null` |
   | `deflated_sharpe` | or `null` |
   | `n_trials` | variants counted in the deflated Sharpe |
   | `period` | `[start, end]` of the out-of-sample span |
   | `source` | e.g. "Local store, Yahoo daily bars" |
   | `run_date` | `YYYY-MM-DD` |
   | `caveats` | short list of strings (survivorship, costs not modelled, ...) |

   A strategy that appears in several snapshot folders uses the newest `run_date`.
2. **`python -m quantdesk.lab record`** scans the snapshot folders and appends a row to
   **`history/lab_log.csv`** (`date,id,metric,point,lo,hi,double_cost,verdict,source,note`) when a
   summary is new or its numbers or verdict changed since the strategy's last row; it does nothing
   when nothing changed. Commit the log with the snapshots: it is how the development is shown.
3. **`python -m quantdesk.pipeline`** (every source, also the GitHub build) writes
   **`site/data/lab.json`**: `{generated_at, strategies: [summary + history rows]}`, most credible
   first (verdict, then lower bound). `python -m quantdesk.lab build` writes only that file.
   `history/metrics.csv` and `history/research/` keep their own roles.

## Tech

Plain HTML + ES modules, no framework, no build step. `charts.js` is a dependency-free SVG
line/area chart with crosshair tooltip (mouse and touch), a rotation scatter and the Selected
panel's one-line chart. Data is fetched from `site/data/*.json`. Hash routing (`#/`, `#/m/rotation`,
`#/m/vol/<ticker>`, `#/strategies`, `#/s/<id>/<tab>`, `#/history`) works on GitHub Pages without
server rewrites. Modules: `app.js` (router, Strategies, Strategy, History), `market.js`,
`exchanges.js` (sessions, shared), `exchange-list.js` (status button and list), `globe.js`, `util.js`.

If the dashboard outgrows this (e.g. interactive parameter sweeps in the browser), the upgrade path
is Vite + a small framework, with the same JSON contract.
