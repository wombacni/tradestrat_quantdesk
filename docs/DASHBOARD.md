# Dashboard design

## Principles

- **Minimal, quiet chrome; data is the loudest thing on the page.** Hairline borders, no shadows
  except on tooltips, one accent per strategy.
- **Dark by default**, light as a selected theme (toggle in the top bar, remembered per browser).
  Dark values are chosen for the dark surface, not inverted from light.
- **One colour = one strategy, everywhere.** A strategy keeps its colour in the sidebar, tables,
  and every chart, assigned in config order and never by rank.
- **Every chart is interactive:** crosshair and tooltip on hover, toggleable legend, 1Y/3Y/5Y/All
  range on long histories (rebased to 1.00 at the start of the range).
- **Never colour alone.** Legends and end-of-line value labels on multi-series charts; the
  strategy table doubles as the text view of the overview chart.
- **One y-axis per chart.** Different units (equity, drawdown, Sharpe) get separate charts.

## Tokens (`site/assets/style.css`)

| Role | Dark | Light |
|---|---|---|
| Page | `#0b0b0c` | `#f6f6f7` |
| Card surface | `#141416` | `#ffffff` |
| Primary ink | `#efefef` | `#191919` |
| Secondary ink | `#9c9c9c` | `#666666` |
| Up / down | `#53c556` / `#eb6263` | `#006c10` / `#c93536` |
| Series 1-8 | blue, orange, aqua, yellow, magenta, green, violet, red | same hues, stepped for light |

The categorical palette was checked with a colour-vision-deficiency validator against both card
surfaces (adjacent-pair ΔE ≥ 10 for all CVD types). Heatmaps (monthly returns, correlation) use a
diverging blue (positive) / red (negative) scale around a neutral grey.

Type: system UI sans; tabular figures in tables and axes.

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

**Strategy** · lifecycle status tag, KPI tiles, equity vs benchmark, drawdown, rolling 6-month Sharpe, a family panel,
monthly-returns heatmap, current positions, raw parameters, and an Evolution card (Sharpe per
daily run and every config version the strategy went through).

| Family | Panel |
|---|---|
| Pairs | pair table (z, β, cointegration p, half-life, position, trades, P&L); click a row for its z-score chart with entry/exit bands and its P&L |
| Momentum | ranking bars with scores, last 12 rebalances |
| ETF tracking | fit R², tracking error, z, basket weight sum; z-score with bands; ETF vs basket; basket weights; rolling tracking error |

**Changelog** · Sharpe of each strategy over successive daily runs, and the git commit timeline
with tags.

## Tech

Plain HTML + ES modules, no framework, no build step. `charts.js` is a ~250-line SVG line/area
chart with crosshair tooltip and a sparkline helper. Data is fetched from `site/data/*.json`.
Hash routing (`#/` market, `#/strategies`, `#/s/<id>`, `#/changelog`) works on GitHub Pages without server rewrites.

If the dashboard outgrows this (e.g. interactive parameter sweeps in the browser), the upgrade path
is Vite + a small framework, with the same JSON contract.
