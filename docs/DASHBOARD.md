# Dashboard design

## v0.6 globe

- `site/assets/globe.js` draws the background: land dots from a 2° Natural Earth mask (public domain,
  embedded as a 1° bitmask, 10.8 kB), great-circle arcs between 14 financial centres with travelling pulses.
  Canvas 2D at the display frame rate (time-based), dots batched into 8 depth bands, paused when the tab is hidden, a single still frame with reduced motion.
- Rotation map selection is click/tap based (works the same on touch and mouse), cleared by a tap outside.

## v0.4 polish

- **Fixed viewport.** Pinch and double-tap zoom are disabled (viewport meta plus iOS gesture
  blocking); horizontal overflow is clipped and every page is checked at 320–430 px widths.
  The view keeps its height while the next tab renders, so the screen no longer jumps.
- **Names first.** Sectors and tickers are written out (Technology, Health care, Coca-Cola / PepsiCo);
  the ticker follows in small mono type. Chart labels use the short names in `config/market.yaml`
  (`short_names`); strategy tickers are named in `config/names.yaml`.
- **Statistics in usable units.** See docs/MARKET.md, "Units: per day and per month".
- **Rotation map** zooms to where sectors are now, clips old trails and places labels without overlaps.
- **Haptic feel.** Cards have depth and press feedback (scale on tap, lift on hover), views fade in,
  Android devices get a short vibration on taps (iOS Safari does not allow it).
- **Living background.** Slowly drifting light and a gliding grid, GPU-only transforms; switched off
  when the system asks for reduced motion.

## Principles (v0.3 redesign)

Based on current dashboard and mobile fintech practice: the 5-second rule (the most important
state is visible without scrolling), progressive disclosure, and cards or list rows instead of wide
tables on phones.

- **Mobile-first.** On iPhone there is a bottom tab bar (Market · Strategies · History) with
  safe-area insets, plus sticky segmented sub-tabs so nothing important sits far down the page.
  On desktop the same tabs move to the top bar. The site can be added to the home screen
  (web manifest and Apple touch icon).
- **At a glance first, detail on demand.** Each page opens with a pulse strip or stat tiles. Deeper
  views sit behind tabs (Overview / Rotation / Volatility; Performance / Signals / Returns /
  Setup). Explanations are hidden behind small (i) buttons instead of paragraphs.
- **Techy but quiet.** Near-black canvas with a faint grid fading out under the header, hairline
  borders, no heavy shadows, one accent blue. Geist for UI text and **Geist Mono for every number**
  (tabular figures, so columns align). Both fonts are self-hosted (SIL OFL).
- **One colour = one strategy, everywhere.** Status colours are reserved: orange = beyond 2σ,
  green/red = up/down.
- **Touch-ready charts.** Tap and drag anywhere on a chart for the crosshair and tooltip; vertical
  scrolling still works. Charts shrink on narrow screens.
- **One y-axis per chart.** Different units get separate charts.

## Tokens (`site/assets/style.css`)

| Role | Dark | Light |
|---|---|---|
| Canvas / card / raised | `#07080a` / `#0e1013` / `#15181c` | `#f5f6f8` / `#ffffff` / `#f2f3f5` |
| Ink / secondary / faint | `#eceef1` / `#9097a1` / `#5c636e` | `#0d0f12` / `#5d6470` / `#9aa0aa` |
| Accent | `#4c9bff` | `#1f6fe5` |
| Up / down / unusual | `#3ecf6e` / `#f2555a` / `#ff8a4c` | `#0f8a3c` / `#d23b40` / `#d9621f` |
| Series 1-8 | validated categorical palette (blue, orange, aqua, yellow, magenta, green, violet, red) | same hues, stepped for light |

## Pages

**Market (home)** · "What stands out" sentences; regime tiles (S&P move in σ, VIX and its
percentile, VIX term structure, S&P realized vol, sector correlation, breadth); sector rotation map
next to the "where the money is going" table; intraday sector-vs-S&P chart; risk-appetite spreads
with z-scores; volatility monitor (all assets, range bars for the normal volatility range, 2σ
flags); asset drill-down with Bollinger bands, a forward expected-move cone, daily σ-move bars,
realized vol against its normal range, and the volatility cone. Methods: [MARKET.md](MARKET.md).

**Strategies** · KPI tiles for the equal-weight portfolio (with SPY underneath for context),
growth-of-$1 chart for portfolio + benchmark + every strategy, strategy table with 2-year
sparklines, correlation heatmap.

**Strategy** · lifecycle status tag, KPI tiles, how it works, equity vs benchmark, drawdown, rolling 6-month Sharpe, a family panel,
monthly-returns heatmap, current positions, rules, research, and an Evolution card (Sharpe per
daily run and every config version the strategy went through).

| Family | Panel |
|---|---|
| Pairs | pair table (z, β, cointegration p, half-life, position, trades, P&L); click a row for its z-score chart with entry/exit bands and its P&L |
| Trend pullback | holding / setup counts, win rate (open trades marked to market), watchlist with stage pills and a pullback bar against the buy zone, latest trades |
| Opening | hit rate, profit factor, t-stat, how often the opening bias held, sample-size note, latest 20 sessions |

Every strategy page opens with a one-paragraph **How it works**. Tabs: Performance · Signals ·
**Setup** (the rules as a numbered stepper with the trigger values as chips, the research papers
behind it, the Evolution card, raw parameters collapsed) · **Research** (best in-sample vs
out-of-sample Sharpe, deflated Sharpe, an IS-vs-OOS scatter of every parameter set, ranked table
with the live set marked) · Returns.

All times are shown in Berlin time (CET/CEST). The Overview has a **Trading hours** card: ten
major exchanges on a 24-hour timeline for today, with a now-line, open/closed state and the next
open or close (regular sessions incl. Asian lunch breaks; public holidays are not modelled).

**Changelog** · Sharpe of each strategy over successive daily runs, and the git commit timeline
with tags.

## Tech

Plain HTML + ES modules, no framework, no build step. `charts.js` is a ~250-line SVG line/area
chart with crosshair tooltip and a sparkline helper. Data is fetched from `site/data/*.json`.
Hash routing (`#/`, `#/m/rotation`, `#/m/vol/<ticker>`, `#/strategies`, `#/s/<id>/<tab>`, `#/history`) works on GitHub Pages without server rewrites.

If the dashboard outgrows this (e.g. interactive parameter sweeps in the browser), the upgrade path
is Vite + a small framework, with the same JSON contract.
