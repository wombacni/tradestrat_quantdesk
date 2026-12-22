# Dashboard design

A calm terminal: neutral dark grey and white, one market table at a time, a sentence that says what the day
was, and numbers that explain themselves. When in doubt, show less. The approved mock-up is
`design/concept-terminal-modern.html`.

## Principles

- **A headline sentence per page**, generated from the data (the single most relevant move with its
  day, the sector leaders, the S&P 500 volatility level, how many results passed). Never hard-coded;
  a quiet day gets a quiet sentence.
- **One table at a time.** Market tabs: Top moves, Equities, Commodities, Rates, Sectors. The selected
  row is inverse video; the Selected panel next to it gives one plain sentence and a chart (the
  price history in the JSON for that asset; no chart when there is none).
- **Numbers explain themselves.** Every figure has a plain label; where the meaning is not obvious
  (times a normal day, basis points, Sharpe ratio, information ratio, deflated Sharpe, 95% range)
  it has a short explanation on the (i) button or in the Selected sentence. All explanations use one
  component (see "Explanations, clamps and caps"); a bare `title="..."` is never used, because it does
  nothing on a phone.
- **Little text by default.** Prose is cut to a few lines with "More", long lists show their first rows
  with "Show all N". Nothing is removed: every caveat, reason and method note stays one tap away from
  where it belongs, and markers ("Synthetic data", "In sample", "superseded", "not tradable") stay visible.
- **Cards in one row are equally tall** at every width at which they share the row, and their content
  fills them (charts use the fill mode).
- **Colour means one thing.** Green/red = direction only. One soft blue (`--note`) marks anything
  unusual (beyond 2 times a normal day, the top or bottom 5% of the year). No orange or amber, no
  gradients on panes, no glow. Series colours for multi-line charts are a separate categorical
  palette (never traffic-light colours), 3:1 or better on both pane colours.
- **Geist for text, Geist Mono for every figure** (tabular). Both self-hosted in
  `site/assets/fonts/` (SIL OFL). Panes are 16px-rounded, rows 46-54 px, hairline borders.
- **Phone first.** Header: brand and three round buttons (search, exchanges as a dot with the number open,
  theme); search opens a full-width field over the header. At the bottom one floating dock holds the ticker
  (Market pages) and the destinations (Market, Strategies, History); the page's bottom padding follows its
  real height (`--dock-space`). iOS safe areas everywhere;
  tables drop their least important column (the "3.3x" figure); tab rows scroll sideways without a
  scrollbar and fade at the edge that has more; touch targets are 44 px (small controls extend their hit area); charts keep the
  crosshair by touch while vertical scrolling works; tooltips are clamped to their chart; no
  horizontal page scroll at any width. Pinch and double-tap zoom are blocked; the manifest and
  `theme-color` use the background colour. Order on a phone: headline, table, Selected, the rest.
- **Keyboard.** `/` focuses find, left/right switch table, up/down move the selection, Escape clears.
- **No framework, no build step.** `charts.js` and everything else are dependency-free.

## Tokens (`site/assets/style.css`)

| Role | Dark | Light |
|---|---|---|
| Page / pane / raised / hairline | `#121212` / `#1b1b1b` / `#262626` / `#333333` | `#f4f4f2` / `#ffffff` / `#f0f0ed` / `#e4e4e0` |
| Ink / muted | `#f4f4f4` / `#a8a8a8` | `#101114` / `#686d75` |
| Selection (inverse video) | ink on `#f4f4f4`, text `#121212` | `#101114`, text `#ffffff` |
| Note (unusual) | `#9db2ff` | `#3d5bd9` |
| Up / down | `#58d39b` / `#ff7b72` | `#0a8548` / `#d4382f` |
| Globe land dots | `#444444` | `#c2c2bc` |
| Series 1-8 | `#6ea8fe #2dd4bf #b197fc #f783c5 #c5d86d #56c2e6 #cbbfa8 #a3a9b3` | `#2f6bd6 #0e8f82 #7550e0 #d0357f #728a0e #0a7ba0 #8a7b5f #6b7280` |

`--accent`, `--warn` and `--hot` remain as aliases of `--note` for the family panels in `app.js`.
Default theme: the saved choice, else dark. The dark palette can be changed in `:root` alone (plus the
`theme-color` meta in `index.html` and `app.js`, the manifest and the fallbacks in `globe.js`): dock, sheets, popovers and
skeletons take their colours from the tokens. No text below 12 px (chart ticks 11 px), no opacity on muted text.

## Explanations, clamps and caps

One component in `assets/util.js`, bound once on `document` (`initInfo`), so anything rendered later works too.
With a touch screen or up to 760 px it is a **bottom sheet** (grab handle, at most 70% of the screen, closes by swipe,
scrim, close button or Escape; the page behind does not move), otherwise a **popover** beside its trigger that flips and
shifts to stay in the window. One is open at a time, focus goes in and comes back.

| Trigger | Content |
|---|---|
| `<button class="info-btn" data-info="ID">` | the hidden `<div class="info" id="ID">`; title from `data-info-title` or the nearest heading |
| `(i)` of a figure strip (`figStrip`) or table row (`table`, `info`) in `lab-kit.js` | the explanation of that tile or row |
| `tip(text, inner)` (`data-tip`) | plain text; also opens on hover with a mouse |
| `auditTag(audit)`, the chip "Audit: improve" | verdict, meaning, reason, date and the note on the two judgments |

Triggers inside a clickable row never navigate: the row is a `.rowlink` whose link `.rl` is stretched over it, with the
buttons beside the link, not inside it. `clamp(html, { lines })` cuts prose and shows "More" only when something is cut.
`capCls(k, n, phone)` and `more(id, total, n, { phone })` cap lists, optionally shorter on a phone; `disclose(label, html)`
is a quiet disclosure. `onMount(selector, fn)` runs code for elements that appear later.

**Shell** (`assets/shell.js`, `assets/icons.js`): one icon set on a 24 px grid with a 1.6 px stroke; the selection pill of the
dock, the header navigation and every `.tabs` strip slides to the new item; a view fades in over 160 ms and shows quiet
skeleton panes when loading takes longer than 120 ms. `prefers-reduced-motion` turns all of it off.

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
  tap or swipe the handle). On a phone the button shows the dot and the number only. There is no exchanges panel and no map in the page.
  `?now=2026-12-11T14:30:00Z` on the URL previews the sessions at another moment.

## Pages

**Market** · tabs Overview / Sectors & stocks / Rotation / Volatility (plain text tabs, no box).
*Headline* (`assets/lead.js`, `pickLead`): the event of the day in one sentence, asked in this order. (1) Did a main market
move at least twice its normal day, or a smaller one (a sector, a single currency, the VIX) three times? (2) Otherwise the
stock market leads: the index with the most relevant move, and the sector that moved most in the same direction; (3) unless
stocks moved less than an average day while another market moved at least 1.5 normal days. (4) Stocks below half an average
day and nothing else: "A quiet day for stocks". Relevance = size x a weight per market (S&P 500 1.5, Nasdaq 1.2, DAX, gold,
Brent 1.1, sectors 0.8, ...) x 0.7 for a move of an earlier day. Stock indices are also measured against an average day of
the past year, because in a restless month "a normal day" grows and hides large moves. Prices marked as payout, stale,
disputed or unconfirmed never make it. The table **Top moves** starts with the market of the headline, which is also the
selected one, followed by the largest moves against a normal day; funds that only repeat an index, oil, gold or silver are
left out. When price has left the high (or low) of the day by a quarter of a usual day, the sentence can name it. *Time of a price*: every figure on the
Overview and on the tape says when it is from: a clock time with a green dot while its market trades, otherwise the
day of the close. Closing prices and live prices are never on the same tab: *Sectors & stocks* has no tape.
*Overview*: headline, the tabbed market table (tap the period at the top of a column to cycle 1 day,
1 week, 1 month, This year; Sectors cycle 1 day, 5 days, 20 days) beside the Selected panel (one height, which does not
change with the tab; the (i) there names source and cross-check of the price), then the pane **Nasdaq 100 · price with
expected ranges**: the chart of the volatility page (`rangeChart`) from `market/_NDX.json`, dated "daily closes to ..."
because it is not an intraday chart; left out when the asset or its file is missing. Above the table a strip of seven tiles with
sparklines (scrolls sideways below 1100 px). The signal sentences (`notes`) of `market.json` are no longer shown.
*Rotation*: rotation map (fills its card down to the last row of Flows; trails are faint until a sector is
hovered, tapped or focused), flows, today vs S&P 500, risk-appetite spreads. *Volatility*: per-asset drill-down
(`#/m/vol/<ticker>`) with expected ranges, daily moves against a normal day, normal-move history, volatility by horizon,
and the list of all assets. Its three charts share one crosshair, linked by date (`chartGroup()`, option `sync`): a day marked in one is
marked in the others with their own values. In one column they also share the date range and the plot margins (`align`),
so a day sits at the same place in all three; in the month ahead only the price chart has values. Methods: [MARKET.md](MARKET.md). The date under the headline is the instant of the
newest value on the page (`asof_newest`), in Berlin time; without it the last intraday bar, or, when a market
is already newer than that session, the moment of the fetch. The Rotation page's intraday chart keeps its own
session time and names the date when that session is not today.

**Sector radar** (`assets/radar.js`, end of day, monitoring only; design [SECTOR_RADAR.md](SECTOR_RADAR.md)).
*Tab* `#/m/sectors`, with a note above it that says which close the figures are from: **Sectors** (one row per sector on one shared axis:
a bar for the sector fund and a tick for each of its stocks, blue when unusual; stocks beyond the scale share a
marker at the edge, with their number; horizon 1D to 1Y; "against S&P 500" or "absolute"; strongest and weakest)
and **Outliers** (unusual, leaders, laggards of the whole market). Leaders and laggards say how large the move is
for that list and span; only the unusual list shows the reason from the data. A short line counts the unusual
stocks; its (i) compares that with a typical day and with the bell curve. The "Sectors" tile of the Overview shows the latest
fund prices and opens the Sectors table there, not this tab. Without radar files the tab says so.
*Sector view* `#/m/sector/<ETF|market>/<unusual|leaders|laggards|largest>/<1d|1w|1m|3m|1y>`: headline, the
five horizons (difference, own move, × usual with its sign), the sector against the S&P 500, 3-month against
1-week scatter (every stock, for the whole market all of the index), and the sortable stock list.
*Stock view* `#/m/stock/<ticker>/<horizon>`: the lists it is on in words, relative line against sector and
market, the five horizons with difference, own move and × usual against both, risk figures.
"Own move" is what remains after the usual move with the sector or market; "× usual" sizes that, not the plain
difference. Rows for it appear only when the data carries `own`. Stale data names its date instead of "the
last session", also in the Outliers header.
Changing tab or horizon replaces the address, opening a sector or stock adds one; the heading takes focus and
the document title names the view. Back from a sector or stock returns the Overview to where it was scrolled.
An address with a broken %-escape gets the overview or a "not found" message. The find box opens a stock by
exact ticker (or merged share class such as GOOG) before anything else, unless the word is the first of a
market's name ("dow"), and by name after everything else; spaces, dots, dashes and apostrophes are ignored, and
"google" and "facebook" find Alphabet and Meta. On the radar's own tabs the arrow keys switch those tabs and
leave the markets table alone.

**Strategies** · the research desk (`#/strategies`, `assets/lab.js`), fed by `data/lab.json`. Top to bottom:
a headline sentence from the data (how many strategies were tested, how many passed; the closest one and
which of the three checks it misses by how much; two lines on a phone, then "More") and one facts line, "Last run <date>", whose (i) holds trials run, last research run and benchmarks;
the **Paper book** (`assets/paper.js`, from `data/paper.json`; a head with the (i), the chip "Paper · no real money"
and one status, "First close pending" or "as of <date>"; then one compact row per book with its version and
status (active or awaiting approval) and, once there are closes, the return since start of the model, the Alpaca
paper account and the benchmark; the net account view (net exposure per symbol, the shares that crossed between
books at the last close, the unallocated line) is a closed "Net account" disclosure and appears only when one of
the three has content; holdings, signals and the implementation shortfall are on the book's own page; without
`paper.json` the section is not shown; a tap opens `#/paper/<book>`: NAV since start of model, Alpaca paper and
benchmark, holdings, signals, the fills table with slippage in bp, and for the momentum book the top-20 leaders
with 6-1 return, 52-week-high proximity and which are held; everything is labelled paper trading, not real
money); the **leaderboard** (one row per strategy, most credible first, ten shown, six on a phone, then "Show all"; tap a column title to sort; the (i) "How to
read this table" explains every column, the two judgments and the marks; filters: test-result chips, audit verdict, family and universe; columns: name with family and
universe, test result (pill) with the audit verdict under it (square tag), the headline figure with its sub
line (total-return Sharpe, "total" for records without a figure above the T-bill, "in sample", "vs
unchanged" for overlays, "not tradable") and as a dot on its 95% range against a zero mark, CAGR, excess CAGR
versus the benchmark, max drawdown, figure at double cost, deflated Sharpe, trials, a neutral growth
sparkline ("no curve" for withheld records), last change; on a phone name, verdicts, dot-range and figure
only, with the family and universe line dropped and the four pickers (audit, family, universe, sort) behind one "Filter" button. Retired strategies stay listed with a muted name); the
**risk and return map** (volatility against CAGR, or max drawdown against Sharpe; SPY and QQQ as hollow
reference points; hover or tap for numbers, a second tap opens the strategy; points hidden by the filters
are greyed; one Sharpe basis for all points); the **correlation matrix** of headline-period daily returns
(blank below `min_overlap_days`, tap or hover for the pair and its shared days; the sentence naming the
most and least alike pair and the note on withheld records are in the (i); withheld records have no row); the **research pipeline** (strategies per stage)
and **test results** (distribution, tap to filter); the **research log** (newest first, before and after
figure, entries measured before a correction marked superseded, the note of an entry behind its "More", eight shown, five on a phone, then "Show all"). Captions and intro sentences of these cards are in each card's (i).
**New ideas, December 2026** is a table on a laptop and short rows on a phone, each opening its check and the reason it did not pass. A strategy in the live
config without a research record is listed under "Live config, not yet evaluated" and keeps its old page;
the daily-backtest growth chart sits in a collapsed block at the bottom.

**Strategy** · `#/s/<id>/<tab>` (`assets/tearsheet.js`). Strategies with a research record get the
tearsheet, fetched from `data/lab/<id>.json` when the page opens; each tab renders when opened. Header: name,
test result, the audit chip (tap for its reason), stage, the verdict sentence (two lines on a phone), universe,
benchmark, "Out of sample" or "In sample" span, run date (on a phone one line, "vs SPY · 2016 to 2021 · run ...",
with the fields behind "Details"); a **key figures** strip (Sharpe above the T-bill with range and total-return
Sharpe under it, CAGR against the benchmark, excess return, max drawdown against the benchmark, information
ratio with range, alpha with t, the figure at double cost, deflated Sharpe with trials; each has an (i)
explanation; a phone shows four and "All figures", and keeps one sub-line per tile: the second one is in its (i)), then the comparison with the unchanged strategy where it exists, the line
"Corrected on <date>" (old and new figure) and "Notes" (period, same-close upper bound), both one tap away; a period selector (labels from the record) that switches the figures, the side-by-side
table and the Risk tiles. Chart captions and footnotes are in the card's (i). Tabs: **Overview** ("Test conditions" with
"What was unseen" and "When it trades", both closed; growth of $1 on a log scale with strategy, benchmark,
equal-weight universe and double-cost path and the out-of-sample and holdout spans labelled; underwater
drawdown; calendar-year bars; side-by-side statistics), **Returns** (monthly heat map, calendar-year table,
rolling 12-month return, Sharpe and excess, histogram of monthly returns), **Risk** (five deepest drawdowns,
regimes: market up or down, calm or stormy, named stress windows; VaR, CVaR, capture, beta, alpha),
**Robustness** (walk-forward folds with changed parameters highlighted and training against test bars,
parameter sensitivity heat map with selectable axes and the chosen cell outlined, in-sample against
out-of-sample scatter with the diagonal, cost curve with break-even, deflated Sharpe explained), **Trades**
(only with a trade log: statistics, R-multiple histogram, exit reasons, recent trades), **History** (the
runs with their ranges, timing and basis, older ones marked superseded, and the strategy's log entries), **Method** (data source, universe, costs,
benchmark, caveats and known biases, data notes, the command to reproduce; each section is a disclosure with a
count, closed on a phone and open on a laptop). A strategy that is also in the
live config has a **Live build** tab with the daily backtest, signals, setup, research and returns of this
build (`#/s/<id>/live/<perf|signals|setup|research|returns>`; old links such as `#/s/<id>/signals` redirect
there). Strategies without a research record keep the previous page (evidence block, backtest, tabs).
Where a field is null the element is hidden or says why (no benchmark prices, no trade log, regimes need 60
headline days); a synthetic benchmark shows a banner. `components.json` of portfolio records is not shown.

| Family | Panel (Live build) |
|---|---|
| Pairs | pair table (z, β, cointegration p, half-life, position, trades, P&L); click a row for its z-score chart with entry/exit bands and its P&L |
| Momentum pullback | holding / setup counts, win rate, holding days of winners and losers, watchlist of the leaders with stage pills and the pullback (in ATR) against the buy zone, latest trades with exit reason |
| Opening | hit rate, profit factor, t-stat, how often the opening bias held, sample-size note, latest 20 sessions |

The live-build tabs: Performance · Signals · **Setup** (the rules as a numbered stepper, the research
papers, the Evolution card, raw parameters collapsed) · **Research** (best in-sample vs out-of-sample
Sharpe, deflated Sharpe, IS-vs-OOS scatter of every parameter set) · Returns.

**History** · research results over time (every row of `history/lab_log.csv`), Sharpe of each
strategy's backtest per daily run, and the git commit timeline with tags.

All times are shown in Berlin time (CET/CEST).

## Sector radar data: `radar/`

`data/radar/index.json` (universe, the eleven sectors, every stock's five returns and unusual bits, the
whole-market lists, their reasons, the chance counts), `<ETF>.json` per sector and `market.json` (rows with
figures, risk and, for listed stocks only, rebased relative lines). Fields, order of horizons and rounding:
the data contract in [SECTOR_RADAR.md](SECTOR_RADAR.md). The page fetches the index after the markets page is
drawn and a sector file when that view opens; missing figures show as "–".

## Research results: `summary.json`, `lab_log.csv`, `lab.json`

The overview and the Evidence blocks are fed by committed files under `history/`, so the Pages build
needs no local data store. Weak results are kept on purpose.

1. **`history/snapshots/<run>/<strategy_id>/summary.json`**: written by the research script when a
   run finishes (folders without one are ignored). Fields, all required:

   | Field | Meaning |
   |---|---|
   | `id`, `name`, `family` | strategy id (as in `config/strategies.yaml`), display name, family label |
   | `verdict` | the test result `pass`, `inconclusive`, `no_edge`, `lags_benchmark` or `loses`; the rule is in [RESULTS.md](RESULTS.md) |
   | `verdict_text` | one plain sentence for the Evidence block |
   | `metric` | `sharpe` or `information_ratio` |
   | `benchmark` | `"SPY"` or `null` |
   | `point`, `lo`, `hi` | the headline figure and its 95% bootstrap interval |
   | `double_cost` | the same figure at double trading cost, or `null` |
   | `deflated_sharpe` | or `null` |
   | `n_trials` | variants counted in the deflated Sharpe |
   | `period` | `[start, end]` of the headline span |
   | `source` | e.g. "Local store, Yahoo daily bars" |
   | `run_date` | `YYYY-MM-DD` |
   | `caveats` | short list of strings (survivorship, costs not modelled, ...) |

   A strategy that appears in several snapshot folders uses the newest `run_date`.
   Optional fields (`universe`, `benchmark`, `stage`, `holdout`, ...) and the other files of a run
   folder (`returns.csv`, `trades.csv`, `sensitivity.json`, `folds.json`, `costs.json`) are defined in
   [RESULTS.md](RESULTS.md); `quantdesk/report.py` writes and reads them.
2. **`python -m quantdesk.lab record`** scans the snapshot folders and appends a row to
   **`history/lab_log.csv`** (`date,id,metric,point,lo,hi,double_cost,verdict,source,note`) when a
   summary is new or its numbers or verdict changed since the strategy's last row; it does nothing
   when nothing changed. Commit the log with the snapshots: it is how the development is shown.
3. **`python -m quantdesk.pipeline`** (every source, also the GitHub build) writes
   **`site/data/lab.json`** (the index) and **`site/data/lab/<id>.json`** (one tearsheet per
   strategy that has a `returns.csv`); `python -m quantdesk.lab build` writes the same files without
   benchmark prices (relative statistics are then null). The files are generated, not committed.
   `history/metrics.csv` and `history/research/` keep their own roles. The file contract of a result
   folder (what a research run must write) is [RESULTS.md](RESULTS.md); the schema of the two
   generated files is below.

## `lab.json` and `lab/<id>.json` (schema version 2)

Written by `quantdesk/lab.py` and `quantdesk/tearsheet.py`. Conventions that hold everywhere:

- **Units.** Returns, drawdowns, alphas, volatility, tracking error, VaR and capture ratios are
  **decimals** (0.05 = 5%); never percent. Sharpe, Sortino, information ratio, Calmar and beta are
  plain ratios. Annualisation uses 252 trading days. `sharpe` is on the total return; `sharpe_excess`
  is above the T-bill (only for records with an `rf` column). The headline of a record with
  `sharpe_basis: "excess"` is above the T-bill. CAGR is `prod(1 + r)^(252 / n_days) - 1`.
- **Dates** are ISO strings `YYYY-MM-DD`. A "month" or "year" is a calendar month or year of the
  daily series, partial first and last periods included.
- **Null.** No value is ever NaN or infinite; anything not available is `null`. Every field marked
  "may be null" below must be handled; arrays of numbers may contain `null` (for example the first
  12 months of a rolling series).
- **Headline period.** `oos_*` fields and the block `periods.oos` describe it: the days with `oos` = 1
  and `holdout` = 0, or, where parameters were frozen on those years (`in_sample` true, block label
  "In sample"), every day with `holdout` = 0. `holdout` is the final period; its note says how often
  it was read.
- Files are compact JSON. Sizes with ten strategies: `lab.json` about 35 KB, a tearsheet 75 to 140 KB.

### `lab.json`

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | int | 2 |
| `generated_at` | string | UTC time of the build, `YYYY-MM-DDTHH:MM:SSZ` |
| `benchmark_source` | string, may be null | `yahoo`, `local` or `synthetic`: where SPY and QQQ came from |
| `benchmark_synthetic` | bool | true when the benchmark prices are synthetic: **show a banner, relative numbers are not real** |
| `strategies` | array | one row per strategy (below), most credible first (verdict, then lower bound) |
| `correlation` | object | `{ids: [string], names: [string], matrix: [[number or null]], overlap_days: [[int]], min_overlap_days: 60, basis: string}`. Correlation of the headline-period daily returns on the dates both strategies have a return; the diagonal is 1; `null` where fewer than `min_overlap_days` days overlap. Rows and columns follow `ids` (alphabetical). |
| `risk_return` | object | `{points: [...], reference_period: [start, end]}`. Each point: `id`, `name`, `kind` (`strategy` or `reference`; the references are `SPY` and `QQQ` over `reference_period`, the union of the strategies' headline periods, and are absent when no benchmark prices were loaded), `oos_cagr`, `oos_vol_ann`, `oos_sharpe`, `oos_sharpe_excess` (may be null), `oos_max_drawdown`, `start`, `end`, `n_days`. Plot volatility on x, CAGR on y. |
| `stage_counts` | object | `{idea, research, candidate, paper, live, retired: int}` |
| `verdict_counts` | object | `{pass, inconclusive, no_edge, lags_benchmark, loses: int}` |
| `total_trials` | int | sum of `n_trials` over the strategies; shared research pools count several times |
| `trials_counted_once` | int or null | settings tried with each research programme counted once (`config/audit_verdicts.yaml`); the desk shows this one |
| `log` | array | the research log, every row of `history/lab_log.csv`, oldest first: `{date, id, metric, point, lo, hi, double_cost (number or null), verdict, source, note}` |

**`strategies[]` row.** Fields of the result summary: `id`, `name`, `family` (free text, as the
author wrote it), `universe` (string, may be empty), `stage` (`idea`, `research`, `candidate`,
`paper`, `live`, `retired`), `verdict` (`pass`, `inconclusive`, `no_edge`, `lags_benchmark`,
`loses`), `verdict_text` (one sentence), `metric` (`sharpe` or `information_ratio`: what `point`
is), `benchmark` (string, may be null: the benchmark the author declared), `point`, `lo`, `hi` (the
out-of-sample figure and its 95% bootstrap interval; `lo` and `hi` may be null), `double_cost`
(same figure at double costs, may be null), `deflated_sharpe` (may be null), `n_trials` (int, may be
null), `period` (`[start, end]` of the headline period, may be null), `source` (string),
`run_date`, `caveats` (array of strings), `holdout` (object or null, as in RESULTS.md).
Records made since 22 Dec 2026 also carry `lag`, `tradable`, `not_tradable_reason`, `sharpe_basis`,
`excess_sharpe`, `total_sharpe`, `alpha_ann`, `alpha_t`, `beta`, `in_sample`, `selection`,
`out_of_sample`, `execution`, `cash_convention`, `daily_file`, `upper_bound`, `audit`, `correction`,
`supersedes`, `against_base` and `deflated_sharpe_basis`, `_trial_spread`, `_null_variance` (meaning
in RESULTS.md; null in older records, which the site must handle).
Added by the build:

| Field | Type | Meaning |
|---|---|---|
| `run` | string | name of the run folder the shown record comes from |
| `runs` | array | every run of this id, oldest first: `{run, run_date, point, lo, hi, verdict, is_latest, metric, lag, sharpe_basis ("total" for old runs), correction}` |
| `n_runs` | int | `runs.length` |
| `history` | array | this strategy's rows of the research log: `{date, point, lo, hi, double_cost, verdict, note}` |
| `last_change` | object or null | the last log row: `{date, note, verdict, previous_verdict (may be null), verdict_changed (bool), point, previous_point (may be null)}` |
| `benchmark_id` | string | benchmark actually used (`benchmark` or `SPY` by default) |
| `benchmark_is_default` | bool | true when the summary names no benchmark and SPY was assumed |
| `has_tearsheet` | bool | `lab/<id>.json` exists |
| `tearsheet_error` | string or null | why the tearsheet could not be built |
| `spark_oos_growth` | array of 52 numbers, or null | growth of 1 over the headline period, evenly spaced, last point exact |
| `variant_of` | string or null | for overlay tests, the strategy they change; listed apart on the desk |
| `oos_cagr`, `oos_vol_ann`, `oos_sharpe`, `oos_sharpe_excess`, `oos_max_drawdown` | number or null | headline-period statistics of the daily returns (decimals; drawdown is negative; `oos_sharpe` on total return). Withheld records have them too |
| `oos_excess_cagr` | number or null | headline-period CAGR minus the benchmark's CAGR |
| `oos_information_ratio` | number or null | information ratio against the benchmark, computed from the returns. For a `metric` of `information_ratio` it equals `point`; otherwise it is an extra |
| `oos_days` | int or null | number of days in the headline period |
| `benchmark_oos_cagr` | number or null | benchmark CAGR over the same days |

The headline figure on the overview is `point` with its range `lo`..`hi` (with `tradable` false the
site shows a dash and the reason instead); `oos_*` come from the
returns and can differ slightly from `point` because the summary is rounded or was made by the
author's own code (the build checks them against each other when the files are converted).

### `lab/<id>.json` (the tearsheet)

Top-level keys: `schema_version`, `id`, `info`, `meta`, `benchmark`, `windows`, `headline_block`,
`periods`, `curves`, `tables`, `regimes`, `trades`, `sensitivity`, `folds`, `costs`, `data_notes`,
`runs`, `history`, `last_change` (the last three as in the index row).

**`info`**: the summary fields listed for the index row (`id` to `deflated_sharpe_null_variance`) as
the author wrote them. **Withheld records** (`daily_file` false) have `daily_withheld: true`, a
`withheld_note`, `curves: null`, `tables.monthly_grid` and `tables.monthly_histogram` null and
`regimes.stress: []`; the index row has no `spark_oos_growth` and no correlation row.

**`meta`** (any key may be missing): `command` (string, how to reproduce), `known_biases` (array of
strings), `data_source`, `returns_source` (which series `ret` is), `trades_scope` (string),
`cost_note`, `cash`, `git_sha` or `git_commit`, `run_date` or `run_at`, `universe`.

**`benchmark`**: `{id, label, source, synthetic (bool), is_default (bool), available (bool), reason
(string or null, why it is unavailable)}`. When `available` is false every `benchmark`, `relative`
and `regimes` field is null and `curves` benchmark series are null.

**`windows`**: `{full: [start, end], oos: [start, end] or null, holdout: [start, end] or null,
headline_period: [start, end] or null, oos_start, holdout_start}` (dates or null).

**`headline_block`**: `"oos"` (or `"full"` when there are no out-of-sample days): which entry of
`periods` is the headline.

**`periods`**: four blocks, `full` (all rows), `oos` (headline period), `holdout`, `since_2010`
(2010 onward; `note` carries the survivorship warning: stock-level results before 2010 are
survivorship-biased). Each block:

| Field | Type | Meaning |
|---|---|---|
| `name`, `label`, `note` | string, string, string or null | key, display label, explanation |
| `available` | bool | false when the block has fewer than 20 days; then `strategy`, `benchmark`, `bench_ew`, `relative`, `start`, `end` are null |
| `n_days`, `start`, `end` | int, date, date | extent |
| `strategy` | stats object | the strategy |
| `benchmark` | stats object or null | the benchmark on the same days |
| `bench_ew` | stats object or null | the equal-weight holding of the same point-in-time universe (only when `returns.csv` has `bench_ew`) |
| `relative` | relative object or null | strategy against the benchmark |

*Stats object* (all may be null when undefined): `start`, `end`, `n_days`, `years`, `total_return`,
`cagr`, `vol_ann`, `sharpe`, `sharpe_lo95`, `sharpe_hi95` (stationary block bootstrap, 95%, 2000
resamples for the strategy in `oos`, 1000 elsewhere; the benchmark has the interval in `full` and
`oos` only), `sharpe_excess`, `sharpe_excess_lo95`, `sharpe_excess_hi95` (above the T-bill; only when
the record has `rf`), `sortino` (mean over downside deviation, target 0), `max_drawdown` (negative),
`max_drawdown_start` (the peak day), `max_drawdown_trough`, `calmar` (cagr / |max drawdown|),
`best_day`, `worst_day`, `best_month`, `worst_month`, `positive_months_share`, `skew_daily`,
`excess_kurtosis_daily`, `var95_daily` and `cvar95_daily` (5th percentile of daily returns and the
mean of the days at or below it; negative numbers), `avg_exposure` (mean gross exposure; null for
benchmarks or without an `exposure` column), `time_in_market` (share of days with exposure above
zero, or with a non-zero return if there is no exposure column), `time_in_market_basis`
(`"exposure"` or `"nonzero_return"`).

*Relative object*: `n_days`, `beta` (OLS on daily returns), `alpha_ann` (intercept times 252),
`alpha_t` (t statistic of the intercept, null for a perfect fit), `tracking_error_ann`,
`active_return_ann` (mean daily active return times 252), `excess_cagr` (CAGR difference),
`information_ratio` with `information_ratio_lo95` and `information_ratio_hi95` (annualised Sharpe of
the active return and its bootstrap interval; `alpha_ann` here ignores the T-bill, so for records
with `sharpe_basis: "excess"` the site shows `info.alpha_ann` / `info.holdout.alpha_ann` instead), `up_capture` and `down_capture` (mean strategy
return over mean benchmark return on benchmark up days and down days; ratios, daily arithmetic
means), `correlation`, `n_months`, `months_beating_share`, `n_years`, `years_beating_share` (share
of calendar months and years in which the strategy beat the benchmark; partial years count).

**`curves`** (weekly: the last trading day of each week, the final day always included). All arrays
have the length of `dates`:

| Field | Type | Meaning |
|---|---|---|
| `dates` | array of date | |
| `sampling` | string | description of the sampling |
| `oos_start`, `holdout_start` | date or null | first out-of-sample and first holdout day: draw vertical markers |
| `growth.strategy`, `growth.benchmark`, `growth.bench_ew`, `growth.strategy_2x_cost` | array of number, or null | growth of 1 from the first date of the file (the strategy at base costs; at double costs; the benchmark; the equal-weight universe). Null as a whole when the input is missing. |
| `drawdown.strategy`, `drawdown.benchmark` | array of number (0 or negative) | underwater curves |
| `rolling_return_12m.strategy`, `.benchmark` | array of number or null | trailing 252-day compounded return; null for the first year |
| `rolling_sharpe_12m.strategy`, `.benchmark` | array of number or null | trailing 252-day Sharpe; null for the first year |
| `rolling_excess_return_12m` | array of number or null, or null | strategy minus benchmark rolling return |

**`tables`**:

- `calendar_years[]`: `{year, strategy, benchmark, bench_ew, excess_vs_benchmark, n_days, partial}`
  (returns are compounded daily returns; `partial` marks a first or last year with under 240 days;
  `benchmark`, `bench_ew` and `excess_vs_benchmark` may be null).
- `monthly_grid`: `{months: ["Jan", ... "Dec"], years: [int], returns: [[number or null] x 12 per
  year], year_total: [number]}`; `returns[i][m]` is the compounded return of month `m` (0 = Jan) of
  `years[i]`, null where the file has no data.
- `drawdowns[]`: up to five deepest episodes, deepest first: `{start (the peak day), trough,
  recovery (date or null), recovered (bool), depth (negative), length_days (calendar days from the
  peak to the recovery, or to the last date when not recovered), days_to_trough, days_to_recover
  (int or null)}`. Show "not recovered" when `recovered` is false.
- `monthly_histogram`: `{bin_width, bins: [{bin_lo, bin_hi, strategy_count, benchmark_count (null
  without a benchmark)}]}` over all months of the file, common bins.

**`regimes`** (null without a benchmark or with under 60 headline days; computed on the headline
period): `direction` and `volatility` are arrays of two rows, `stress` of seven.
Direction rows are the months in which the benchmark was up or down; volatility rows are the months
with benchmark realised volatility above or below the median month (`volatility_median_ann` is that
median). Row: `{regime, n_months, strategy_ann_return, benchmark_ann_return, strategy_hit_rate,
benchmark_hit_rate, strategy_avg_month, benchmark_avg_month}` (annual returns compound the monthly
returns; hit rate is the share of months above zero). `stress[]`: `{window, start, end, covered
(bool), n_days, strategy_return, benchmark_return, strategy_max_drawdown, benchmark_max_drawdown}`;
windows are 2000-03 to 2002-10, 2007-10 to 2009-03, 2011-05 to 2011-10, 2015-08 to 2016-02, 2018-10
to 2018-12, 2020-02 to 2020-03 and 2022-01 to 2022-10; when `covered` is false (the headline
period does not span the window) the numbers are null.

**`trades`** (null without a trade log): `{scope_note (string or null: what the log belongs to),
basis ("ret" or "r_multiple": the unit of avg_win, avg_loss, expectancy and the extremes),
basis_note, n_trades, trades_per_year, first_entry, last_exit, win_rate, avg_win, avg_loss
(negative), payoff_ratio (avg_win / |avg_loss|), expectancy, median_trade, best_trade, worst_trade,
avg_holding_days_winners, avg_holding_days_losers, avg_holding_days, r_multiple (object or absent),
exit_reasons, recent}`. `r_multiple`: `{n, mean, median, share_at_least_1r, share_at_least_3r, p10,
p90, bins: [{bin_lo, bin_hi, count}] (0.5 R wide from -3 to +6, the tails clipped into the end
bins), bins_note}`. `exit_reasons[]`: `{exit_reason, count, share, avg_result (in `basis` units),
win_rate}`. `recent[]`: the 20 most recent trades by exit date, newest first, with the columns of
`trades.csv` (`id, symbol, side, entry_date, exit_date, days, ret, r_multiple, exit_reason, setup`;
any may be null).

**`sensitivity`** (null without `sensitivity.json`): `{metric, period, axes: {name: [values]},
chosen: {name: value}, n_trials_total, n_rows, rows: [{params, is, oos (may be null), ...}], grids,
is_vs_oos_points, is_summary}`. `rows` is `sensitivity.json` as written (extra keys such as `cagr`,
`max_dd`, `trades` may be present). `grids[]` is one heat map per pair of axes that have two or more
values: `{x_axis, y_axis, x_values, y_values, is_mean, n_rows, oos_mean (or null), chosen_x_index,
chosen_y_index}`; `is_mean[y][x]` is the mean in-sample `metric` of the rows with those two
values (the other axes averaged), null where there is no row; `chosen_*_index` locate the chosen
parameter set (null if not on the axes). `is_vs_oos_points` is `[{params, is, oos}]` for rows that
have both, else null. `is_summary`: `{min, median, max, share_positive, chosen, chosen_percentile}`
of the in-sample values (null without values); `chosen_percentile` is the share of rows at or below
the chosen one (a chosen set near 1.0 is the best of its grid).

**`folds`** (null without `folds.json`): `{folds (as in folds.json: train, test, params,
train_metric, test_metric, metric), points: [{test_start, test_end, train_metric, test_metric,
params}], n_folds, mean_train_metric, mean_test_metric, share_positive_test, n_param_changes}`.
Plot `train_metric` against `test_metric` per fold for the in-sample vs out-of-sample view.

**`costs`** (null without `costs.json`): `{x_key ("bps_per_side" or "cost_mult"), x_label, levels:
[{<x_key>, sharpe, cagr, ...}] sorted by cost, breakeven_sharpe, breakeven_cagr}`. Each break-even
is `{breakeven (number or null), extrapolated (bool), note}`: the cost level at which the metric
crosses zero, interpolated between two measured levels, or extrapolated linearly from the last two
when all are positive; null with a `note` when it is already non-positive at the lowest level.

**`data_notes`**: array of strings the page should show as small print (assumed benchmark,
synthetic benchmark, missing columns).

## Paper book: `paper.json` (schema version 2)

A forward paper-trading book for six frozen research results, generation 2 from 2026-12-22 (the
14 Dec generation is archived), so their development is measured on data no backtest has seen.
Code `quantdesk/paper.py` (rules in `paper_books.py`, ledger in `paper_ledger.py`), parameters
`config/paper.yaml`, committed files `history/paper/gen2/`, generated file `site/data/paper.json`
(not committed). The rules, the change pipeline, the approval gate and the netting are described in
`docs/PAPER_WORKFLOW.md`. Two layers per book:

- **Model book**: the rules applied exactly at daily closes from free (Yahoo) daily bars, as the
  backtests assume, no execution risk, research-assumed costs (5 bp per side, reversal ETFs 2 bp,
  IWM 4 bp). Runs in the daily close build, needs no keys, also for a book awaiting approval.
- **Alpaca book**: the same signals as market orders at 15:38 ET in ONE Alpaca PAPER account, netted per
  symbol, valued per book from a virtual ledger (`paper.yml` 15:38 ET trade job; the close job books
  the fills). The difference to the model book is the **implementation shortfall**. A book whose
  `version` and config hash are not in `history/paper/approved.json` has the status **awaiting
  approval**: shadow only, no orders. Shares that were ordered and not filled are ordered again in
  the next session; `account.open` in `paper.json` (`{asof, shares, books}`, null when complete)
  and the first of its `notes` say how many are missing.

**Reversal signal timing.** Orders go in at about 15:38 ET, so the reversal cannot decide on the official
close. Its model book (and the core book's reversal leg) decides on the
15:38 ET inputs the trade job records and fills at the official close. A day without them is not
decided: the holding stays (`signal_src` = `none`), never replaced by the daily bar. `paper.json`
carries `signal_source: {time, feed, days_without}` for these two books (null for the others) and
their detail pages say so.

Books (`id`, `version`, `type`): `mom_rot_ndx100`, `mom_rot_sp500`, `mom_rot_sectors`,
`dual_momentum_etf`, `meanrev_etf_opt`, `portfolio_core` (sub-sleeves of the first, second and fifth);
each starts with 1/6 of the account.

**Committed files** (`history/paper/gen2/`, append-only, idempotent):

| File | Columns / content |
|---|---|
| `model_<id>.csv` | `date, ret, nav, gross_ret, cost, turnover, exposure, n_pos, holdings, sub, generation, version, signal_src`. `signal_src` is `snapshot` or `none` (reversal and core) or `daily` (rule on daily bars). `holdings` are the weights after that close's decision (`SYM:0.2000|...`, share of the sleeve); `sub` is the core book's share per component |
| `alpaca_<id>.csv` | `date, sleeve_equity, ret, nav, pnl, exposure, n_pos, account_equity, holdings (SYM:qty), generation, version`; equity from the ledger at the official close |
| `alpaca_fills.csv` | the NET orders' fills: `date, sleeve (net), symbol, side, qty, fill_price, fill_time (ET), ref_close, slippage_bp` |
| `allocations.csv` | every booking of a book: `date, unit, book, symbol, side, qty, price, kind (exec at the fill price, cross at the close), slippage_bp` |
| `intents/<day>.json` | the trade job's share intents per book and the net orders of the day (committed by `paper.yml`) |
| `signals/<day>.json` | 15:38 inputs of the reversal universe: `date, generation, timestamp, feed, symbols {last, high, low, ibs}`; written by the trade job in every executing run in the window, never overwritten |
| `ibs_check.csv` | `date, symbol, feed, ibs_snapshot, ibs_daily, snapshot_entry, snapshot_exit, daily_entry, daily_exit`: IEX 15:38 against the official daily bar |
| `ledger.json` | shares and cash per book (and core sub-sleeve), `unallocated`, last prices |
| `reconcile.csv` | broker minus ledger per symbol when not zero |
| `state.json` | `asof, start, generation, members, members_sp500, signals, leaders (per book), model, alpaca` |

In `history/paper/` itself: `approved.json` (written after the owner agreed in chat),
`versions.csv`, and the untouched files of generation 1.

**`paper.json`** (`python -m quantdesk.paper build --out site/data`, every run of the Pages build;
built from the committed files, benchmarks fetched at build time):

```json
{ "version": 2, "generation": 2, "generated": "...", "start": "2026-12-22", "asof": "2026-12-22",
  "members_source": "wikipedia", "alpaca_feed": { "intraday": "iex", "history": "sip" },
  "approval": { "approved_books": 6, "books": 6 },
  "account": {
    "net": [{ "symbol", "total", "books": { "<book>": 0.0123 } }],
    "overlap": [{ "symbol", "total", "books": { ... } }],
    "crossing_last_run": [{ "date", "symbol", "buy", "sell", "crossed", "net" }],
    "unallocated": [{ "symbol", "qty" }], "unallocated_value": 0.0,
    "ledger_asof": "...", "equity": 100000.0, "initial_equity": 100000.0,
    "positions": [{ "symbol", "qty", "books": { "<book>": 10 } }] },
  "archive": null | { "generation": 1, "note": "...", "books": [{ "id", "first", "last", "rows", "return" }] },
  "notes": ["..."],
  "books": [ {
    "id", "name", "type", "benchmark", "sleeve", "record",
    "version": 1, "hash": "12 hex", "approval": "active" | "awaiting approval",
    "approved_at", "approved_by",
    "start", "alpaca_start", "status": "running" | "waiting for the first close",
    "model": { "nav": [{ "date", "nav", "ret" }], "holdings": [{ "symbol", "weight" }],
               "trades": [{ "date", "symbol", "side", "weight_change", "sleeve" }], "cost_bps" },
    "alpaca": null | { "nav": [...], "holdings": [{ "symbol", "qty", "weight" }],
               "sleeve_equity", "account_equity",
               "fills": [{ "date", "symbol", "side", "qty", "fill_price", "kind", "slippage_bp" }] },
    "benchmark_nav": [{ "date", "nav" }],
    "return_since_start": { "model", "alpaca", "benchmark" },
    "signals": { ... }, "sub_sleeves": null | [{ "component", "weight" }],
    "implementation_shortfall": null | { "since", "cumulative", "series": [...], "avg_slippage_bp",
        "n_fills_with_reference", "per_trade": [...] },
    "leaders": null | [{ "rank", "symbol", "score", "high_52w", "in_book" }]
  } ] }
```

- NAVs are 100 at the first row; weights in `model.holdings` are shares of the SLEEVE; in
  `alpaca.holdings` market value over the book's equity. `account.net` / `overlap` are in shares of
  the ACCOUNT from the model holdings times each sleeve: where several books want the same
  name (the core book overlaps its components by design) the totals show what the netted account
  holds and `crossing_last_run` which shares swapped between books at the close.
- `signals`: momentum and rotation books `{ rebalance_today, next_rebalance, target: [{symbol,
  weight}], universe_size }`; reversal book `{ signals: [{symbol, ibs, entry, hold, weight}] }`; core
  book `{ rebalance_today, next_rebalance, weights: [{component, weight}] }`.
- `leaders`: top names by the book's own score for the stock books (Nasdaq-100 and S&P 500, 20 each)
  and the sectors book (10), `score` is the 6-1 (or 6 month) return.
- `implementation_shortfall.cumulative` is Alpaca NAV over its first common close minus the model's
  over the same span (negative: the real book trailed the model); crossed shares count with 0 bp.
- Missing pieces are `null` or empty lists; with no history yet every book has
  `status: "waiting for the first close"`. The Alpaca book's intraday signal uses the IEX feed, whose
  high and low can differ from the consolidated tape; the model book uses the consolidated daily bar.

## Tech

Plain HTML + ES modules, no framework, no build step. `charts.js` is a dependency-free SVG
line/area chart (linear or log, with labelled spans) with crosshair tooltip (mouse and touch), linkable between charts, grouped bar and
histogram chart, labelled scatter with reference lines and diagonal, heat-map table, a rotation scatter and the Selected
panel's one-line chart. With `fill: true` a chart takes its height from CSS (card class `.fillcard`), never from its SVG. Data is fetched from `site/data/*.json`. Hash routing (`#/`, `#/m/rotation`,
`#/m/vol/<ticker>`, `#/strategies`, `#/s/<id>/<tab>`, `#/paper/<book>`, `#/history`) works on GitHub Pages without
server rewrites. Modules: `app.js` (router, live-build panels, History), `lab.js` (research desk), `tearsheet.js` (tearsheet tabs), `paper.js` (paper book), `lab-kit.js` (formats, pills, figure strips, tables), `market.js`,
`exchanges.js` (sessions, shared), `exchange-list.js` (status button and list), `globe.js`, `util.js`
(formats, explanations, clamps), `shell.js` (dock, search, sliding pill, view changes), `icons.js`.

If the dashboard outgrows this (e.g. interactive parameter sweeps in the browser), the upgrade path
is Vite + a small framework, with the same JSON contract.
