# Inventory: Desk and Market (today's Market overview and volatility detail)

This is the check list for "Nothing is dropped" (`docs/REDESIGN.md`). It lists what is shown today on the
Market overview (`#/`), the volatility detail (`#/m/vol/<ticker>`) and the header around them, and says where
each item goes in `site/next/`. A stage is done only when every row of that stage is found in the new site.
Walk it row by row.

**How to read it**

- `assets[t]`, `regime`, `notes`, `sectors[t]`, `world[].items[]` are paths in `site/data/market.json`.
  `file.` means `site/data/market/<ticker>.json` (`^` becomes `_` in the file name).
- "Where today": OV = overview, VD = volatility detail, ALL = every market page or every page.
- Figures keep today's formatting and wording. A missing figure is a dash.
- "Market view" = the full view `#/markets/<ticker>`. "Stage" is the stage of the plan in which the row must be present.
- "Replaced" rows name what takes over and why nothing is lost. "Must build" marks a condition the new site has to meet.
- The Desk tiles Rotation, Paper book, Closest to passing and Test results show content of other pages
  (Rotation, Strategies, Paper). Their rows belong to the inventories of those areas and are not repeated here.
- Points that need a decision are collected under "Open points" at the end.

**Totals**

| Group | Stage 1 | Stage 2 | Total |
|---|---|---|---|
| D Overview | 74 | 26 | 100 |
| V Volatility detail | 56 | 13 | 69 |
| H Header and page-wide | 21 | 10 | 31 |
| R Regime and notes | 0 | 24 | 24 |
| All | 151 | 73 | 224 |

## D. Market overview (`#/`)

### Head of the page

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design | Stage |
|---|---|---|---|---|---|
| D1 | Headline sentence | OV | computed: `leadLine(m)` in `lead.js` from `assets[]` (`ret_1d`, `sigma_move`, `rv_mean`, `last`, `group`, `name`, `src`) and yields (`chg_1d`); relevance = size x weight per market x 0.7 for an earlier day | Desk, text above the grid; a link to the market it names | 1 |
| D2 | Headline variants: event, other market, stocks, "A quiet day for stocks: ...", "closed unchanged" / "is unchanged", live "is up x%" against "closed x% higher", "today" / "on Monday" | OV | computed: `pickLead`, `moveSentence` | Desk headline, same function copied | 1 |
| D3 | Headline additions: "with technology the weakest sector (−2.9%)", "more than twice its usual daily move", "after a high of / low of X", " at <level>" | OV | computed: `driver()` (sector `ret_1d`), `sigma_move`, `turnedFrom()` (`src.range.high/low`, `last`, `sigma_day`) | Desk headline | 1 |
| D4 | Headline exclusions: a price flagged payout, stale, disputed, unconfirmed or possible roll is never named | OV | `src.flag`, `src.flags` | Same rule in the copied `lead.js` (also drives the Biggest move tile) | 1 |
| D5 | Headline fallback "Markets overview" | OV | computed: no candidate | Desk headline | 1 |
| D6 | "Updated <weekday day month year> · HH:MM CET" | OV, VD | computed: `dataMoment(m)`: `data_quality.asof_newest`, else `intraday.session` + `last_bar` (New York to Berlin), else `generated_at` / `asof` | Desk, above the grid or in the bar | 1 |
| D7 | "Synthetic data" marker | OV, VD | `synthetic` | Desk, visible without a tap; also Market view | 1 |
| D8 | "US prices: today's close." / "US prices: close on Monday." | OV | computed: `priceTime(assets[^GSPC] or SPY)`; shown only while not live | Desk, above the grid or in the bar | 1 |
| D9 | (i) on that line: "US stocks trade from HH:MM to HH:MM Berlin time. Open markets update every 30 minutes." (title "US prices") | OV | computed: 09:30 and 16:00 New York in Berlin time | Tap on the US prices note | 1 |

### Strip of tiles

| # | Item | Where today | Data field | Where in the new design | Stage |
|---|---|---|---|---|---|
| D10 | S&P 500: last value | OV | `assets[^GSPC].last` | Desk index tile | 1 |
| D11 | S&P 500: 1-day change | OV | `assets[^GSPC].ret_1d` | Desk index tile | 1 |
| D12 | Nasdaq-100: last value | OV | `assets[^NDX].last` | Desk index tile | 1 |
| D13 | Nasdaq-100: 1-day change | OV | `assets[^NDX].ret_1d` | Desk index tile | 1 |
| D14 | Dow (DIA): last value, label names the fund | OV | `assets[DIA].last` | Desk index tile with fund ticker DIA | 1 |
| D15 | Dow (DIA): 1-day change | OV | `assets[DIA].ret_1d` | Desk index tile | 1 |
| D16 | Russell 2000 (IWM): last value, label names the fund | OV | `assets[IWM].last` | Desk index tile with fund ticker IWM | 1 |
| D17 | Russell 2000 (IWM): 1-day change | OV | `assets[IWM].ret_1d` | Desk index tile | 1 |
| D18 | VIX: level (1 decimal) | OV | `regime.vix` | Desk index tile | 1 |
| D19 | VIX: 1-day change in points ("+4.2 pt") | OV | `regime.vix_change_1d` | Desk index tile, in points as today | 1 |
| D20 | US 10Y yield: level (%) | OV | `world[].items[key=US10Y].last` | Desk index tile "US 10Y" | 1 |
| D21 | US 10Y yield: 1-day change in bp | OV | `world[].items[key=US10Y].chg_1d` | Desk index tile | 1 |
| D22 | Time under each tile: clock time with green dot, "today's close" or "Mon close" | OV | computed: `priceTime(item)` from `src.asof`, `src.final`, `date` | Time label on each index tile, green dot kept | 1 |
| D23 | Sparkline of the last 60 days on each tile | OV | `assets[t].spark`, `world[..US10Y].spark` | Desk index tile sparkline. The meter against a normal day (`sigma_move`) is added | 1 |
| D24 | Tile "Sectors": "n/11 up" | OV | computed: count of `assets[group=Sectors].ret_1d > 0` | Markets board, sector breadth tile | 2 |
| D25 | Tile "Sectors": best sector and its 1-day change | OV | computed: max `ret_1d`; `short_names` | Markets board, sector breadth tile | 2 |
| D26 | Tile "Sectors": worst sector and its 1-day change | OV | computed: min `ret_1d` | Markets board, sector breadth tile | 2 |
| D27 | Tile "Sectors": time label | OV | computed: `priceTime` of the best sector | Sector breadth tile | 2 |
| D28 | Tap a tile: selects that market in the table and the Selected panel | OV | none | Replaced: the tile opens the Market view, which holds all of the Selected panel | 1 |
| D29 | A tile whose figure is missing is left out; no strip when none is left | OV | `ret_1d`, `regime.vix`, `items[].missing` | Desk tile with a dash or left out; no "NaN" | 1 |

### Markets table (tabs)

| # | Item | Where today | Data field | Where in the new design | Stage |
|---|---|---|---|---|---|
| D30 | Tabs: Top moves, Equities, Commodities, Rates, FX, Sectors (a tab without rows is hidden) | OV | `world[].name`, `world[].items[]`, `sectors[]` | Markets board tabs, market list view | 2 |
| D31 | Count badge on Top moves: moves of 2x or more | OV | computed: count of `abs(sigma_move) >= 2` among lead candidates | Markets board badge | 2 |
| D32 | Top moves rows: headline market first, then by size; 5 rows, more if 2x or beyond, at most 10 | OV | computed: `pickLead`, `leadCandidates` | Market list, Top moves. Desk "Biggest move" tile shows the largest by size (stage 1) | 2 |
| D33 | Small line under a name: "headline" for the headline's market, else "index", "futures", "sector", "fund", "volatility" (Top moves) | OV | computed from `assets[].group` | Market list rows | 2 |
| D34 | Small line under a name (other tabs): "US", "Eurozone", "Germany", "$/oz · future", "Treasury yield", "DXY", ... | OV | `world[].items[].sub` | Market list rows | 2 |
| D35 | Column "Market" / "Yield" / "Sector": name | OV | `name`; sectors: `short_names[t]` | Market list | 2 |
| D36 | Column "Last" (prices: level; yields: 2 decimals %) | OV | `assets[].last`, `items[].last` | Market list | 2 |
| D37 | Time label under "Last" (green when live) | OV | computed: `priceTime` | Market list rows | 2 |
| D38 | Column "1 day" (Top moves) | OV | `ret_1d` / `chg_1d` | Market list | 2 |
| D39 | Column with period toggle 1 day, 1 week, 1 month, This year (Equities, Commodities, FX) | OV | `ret_1d`, `ret_5d`, `ret_20d`, `ret_ytd` | Markets board period toggle | 2 |
| D40 | Same toggle for yields, in bp | OV | `chg_1d`, `chg_5d`, `chg_20d`, `chg_ytd` | Markets board period toggle, Rates | 2 |
| D41 | Column "vs a normal day" (phone "vs normal"): dot on an axis, middle = no change, grey band = ordinary day, blue beyond 2x, clamped at 4x | OV | `sigma_move` | Market list and the "Against a normal day" tile | 2 |
| D42 | Multiple of a normal day "1.7×" (blue from 2x; left out on a phone) | OV | computed: `abs(sigma_move)` | Market list | 2 |
| D43 | "No move is beyond twice a normal day." | OV | computed: badge count is 0 | Under Top moves in the market list | 2 |
| D44 | Sectors tab: bar "behind · ahead" of the S&P 500 (scale = largest in view x 1.05) | OV | `sectors[].rel_1d/rel_5d/rel_20d` | Market list, Sectors tab | 2 |
| D45 | Sectors tab: figure against the S&P 500 | OV | same | Market list, Sectors tab | 2 |
| D46 | Sectors tab: period toggle 1 day, 5 days, 20 days | OV | same | Markets board period toggle | 2 |
| D47 | Sectors tab: sorted by the chosen period, best first | OV | computed | Market list, Sectors tab | 2 |
| D48 | "!" marker beside a name whose price has a flag | OV | `src.flag`, `src.flags` | Market list rows; also wherever a Desk tile names a flagged market | 2 |
| D49 | (i) "These figures": the full text on Last, time, 1 day, basis points, the dot, about 1 day in 20, period toggle, official yields lagging, Top moves and the badge | OV | text in `market.js` (`info-mk`) | (i) on the market list; word for word (the sentences on the dot also serve the Desk meters) | 2 |
| D50 | Rows are selected by tap, focus or arrow keys; the first is selected at start | OV | none | Replaced: a row opens the Market view. No figure depends on the selection | 2 |

### Panel "Selected"

All of it moves to the Market view, which every market and yield opens.

| # | Item | Where today | Data field | Where in the new design | Stage |
|---|---|---|---|---|---|
| D51 | Name | OV | `name` | Market view head | 1 |
| D52 | Last value (not for sectors) | OV | `last` | Market view head | 1 |
| D53 | 1-day change (% or bp) | OV | `ret_1d` / `chg_1d` | Market view head | 1 |
| D54 | Sentence, price: "Fell/Rose x% today [so far]." | OV | `ret_1d`, computed `priceTime().on/live` | Market view, "Selected" sentence | 1 |
| D55 | Sentence: "It usually moves about ±x% a day, so this is/was N times a normal day[: unusual]." | OV | `sigma_day`, `abs(sigma_move)` | Market view sentence | 1 |
| D56 | Sentence: "High of the day X at HH:MM, low Y at HH:MM." (only if confirmed and today) | OV | `src.range.high`, `.high_at`, `.low`, `.low_at` | Market view sentence | 1 |
| D57 | Sentence, yield: "The yield fell/rose x basis points today, which is y of a percentage point. It usually moves about ±z basis points a day, so ..." | OV | yields `chg_1d`, `sigma_day` (bp), `sigma_move` | Market view sentence | 1 |
| D58 | "No change available." | OV | `ret_1d` / `chg_1d` is null | Market view | 1 |
| D59 | Sector: figure against the S&P 500 for the chosen period | OV | `sectors[t].rel_1d/5d/20d` | Market view for a sector fund, all three periods | 1 |
| D60 | Sector sentence: "Ahead of / Behind the S&P 500 by x percentage points ..." | OV | same | Market view | 1 |
| D61 | Sector sentence: "Its share of traded dollar volume is up/down x percentage points against its 20-day average, so trading is moving into/out of it." | OV | `sectors[t].shift` | Market view | 1 |
| D62 | Sector sentence: "Phase on the rotation map: <quadrant>." | OV | `sectors[t].quadrant` | Market view | 1 |
| D63 | Flag line "! probably ex-distribution, est. $x" (and sources disagree, older than expected, not confirmed, fallback, possible futures roll) | OV | `src.flag`, `src.flags` (incl. `est_distribution:x`) | Market view, visible without a tap | 1 |
| D64 | (i) "Source": "Source: <name> [(final)]" | OV | `src.id`, `src.final` | Market view source lines | 1 |
| D65 | Source: "As of <time UTC>" | OV | `src.asof` | Market view source lines | 1 |
| D66 | Source: "Checked against <names>, x bp apart" | OV | `src.vs`, `src.dev_bp` | Market view source lines | 1 |
| D67 | Source: one line per flag | OV | `src.flags` | Market view source lines | 1 |
| D68 | Mini chart, price: close over 90 trading days with caption "<name> · 90 trading days" (sector: "<ticker> fund price") | OV | `file.series.close/dates` (last 90) | Replaced by the price chart with ranges: same series, 6M/1Y/2Y, so all 90 days are in view. Sector funds keep the words "fund price" | 1 |
| D69 | Mini chart caption "low X · high Y" of the 90 days | OV | computed: min and max of the values shown | Must build: a low and high line with the price chart (for the range shown). The plan does not name it, see O1 | 1 |
| D70 | Mini chart scrub: date and value while held | OV | `file.series.dates/close` | Replaced: price chart crosshair gives date and close | 1 |
| D71 | Yield chart: "last 60 trading days" | OV | yields `spark` | Market view 60-day chart | 1 |
| D72 | Yield chart: "low x% · high y%" | OV | computed from `spark` | Market view 60-day chart | 1 |
| D73 | Yield chart scrub: value (no date in the data) | OV | yields `spark` | Market view 60-day chart crosshair | 1 |
| D74 | Fallback to the 60-day line when the price file is missing or fails | OV | `assets[].spark` | Market view shows the 60-day line, not an empty view | 1 |
| D75 | Link "Volatility detail" | OV | none | Replaced: the Market view is the volatility detail | 1 |

### Pane "Nasdaq 100 · price with expected ranges"

| # | Item | Where today | Data field | Where in the new design | Stage |
|---|---|---|---|---|---|
| D76 | Title and "daily closes to <date>" | OV | `file.series.dates[-1]` of `_NDX.json` | Desk expected range tile (date in the header or with the chart) and Market view | 1 |
| D77 | Last value and 1-day change | OV | `assets[^NDX].last`, `.ret_1d` | Market view head (also on the Nasdaq index tile) | 1 |
| D78 | "A normal day" ±x.xx% | OV | `assets[^NDX].sigma_day` | Market view figures | 1 |
| D79 | "Next month, 68% likely" lo to hi | OV | `assets[^NDX].range_month_1s` | Market view figures | 1 |
| D80 | "Volatility level" Low/Normal/High/Extreme | OV | computed: `level(rv_pct_1y)` (<0.2, <0.8, <0.95) | Market view figures | 1 |
| D81 | Range switch 6M / 1Y / 2Y (starts at 6M on a phone, 1Y on a laptop) | OV | 126 / 252 / 504 rows of `file.series` | Market view range switch; see O3 | 1 |
| D82 | Close line | OV | `file.series.close` | Desk tile chart and Market view | 1 |
| D83 | 20-day average (dashed) | OV | `file.series.mid` | Desk tile and Market view | 1 |
| D84 | ±1σ band | OV | `file.series.up1`, `lo1` | Desk tile and Market view | 1 |
| D85 | ±2σ band | OV | `file.series.up2`, `lo2` | Desk tile and Market view | 1 |
| D86 | Cone of the next month, 68% | OV | `file.cone.dates`, `up1`, `lo1`, from the last close | Desk tile and Market view | 1 |
| D87 | Cone, 95% | OV | `file.cone.up2`, `lo2` | Desk tile and Market view | 1 |
| D88 | Price axis and date axis | OV | computed | Market view; the Desk tile may carry fewer ticks | 1 |
| D89 | Legend: Close, 20-day average, ±1σ, ±2σ, Next-month cone | OV | none | Market view legend | 1 |
| D90 | (i): "Grey bands: 20-day average ±1σ and ±2σ (Bollinger). Shaded cone to the right: where price should stay over the next month with 68% (inner) and 95% (outer) probability, based on today's volatility." | OV, VD | text `RANGE_INFO` | (i) in the Market view and reachable from the Desk tile | 1 |
| D91 | Crosshair tooltip: date, close, 20-day avg, ±2σ band lo to hi, ±1σ band lo to hi, 95% next month, 68% next month | OV | same series | Market view crosshair or readout row with all six values | 1 |
| D92 | Link "Volatility detail" | OV | none | Replaced: the tile opens the Nasdaq Market view | 1 |
| D93 | Pane removed when the asset or its file is missing | OV | none | Desk tile left out or quiet error state | 1 |

### Foot, states

| # | Item | Where today | Data field | Where in the new design | Stage |
|---|---|---|---|---|---|
| D94 | Keyboard hints "/ find, ← → switch table, ↑ ↓ move, esc clear" and the keys themselves | OV | none | `/` and Esc with search and views (stage 1); arrows on the market list tabs (stage 2), see O2 | 2 |
| D95 | "Data sources" (i): providers ("Twelve Data (US ETFs, FX)", "Yahoo (indices, futures, VIX)", "Yahoo live", "US Treasury, Bundesbank, FRED", "Twelve Data inactive (reason)") | OV | `data_quality.live`, `data_quality.inactive.twelvedata` | Brand menu, data sources and data quality | 1 |
| D96 | Same text: "as of <time>" | OV | `data_quality.asof_newest` | Brand menu | 1 |
| D97 | Same text: "N checked, n disputed, n stale, n unconfirmed, n fallback" | OV | `data_quality.checked`, `.flagged.*` | Brand menu | 1 |
| D98 | "Data: synthetic, for layout checks only" | OV | `synthetic` | Brand menu, data sources; the "Synthetic data" marker stays on the board (D7) | 1 |
| D99 | Empty state "No market data in this build yet." | OV, VD | `data/market.json` fails to load | Desk and Market view quiet state | 1 |
| D100 | "Could not load this view." and the loading skeleton (after 120 ms) | ALL | none | Tile and view loading and error states | 1 |

## V. Volatility detail (`#/m/vol/<ticker>`)

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design | Stage |
|---|---|---|---|---|---|
| V1 | Headline for SPY and ^GSPC: "S&P 500 volatility is <level>: a typical day is ±x%." | VD | `regime.bench_rv_pct_1y`, `assets[t].sigma_day` | Market view of these two, sentence at the top | 1 |
| V2 | Headline for every other asset: "<name>: a typical day is ±x%. The last move was +x%, <today/on Monday>." | VD | `name`, `sigma_day`, `ret_1d`, `priceTime().on` | Market view sentence (with D54, D55; the wording of both facts must be present) | 1 |
| V3 | Headline fallback: the name, or "Volatility" | VD | `sigma_move` is null | Market view | 1 |
| V4 | Short ticker (without "^") | VD | `ticker` | Market view head | 1 |
| V5 | Name | VD | `assets[t].name` | Market view head | 1 |
| V6 | Price | VD | `assets[t].last` | Market view head; see O4 (format) | 1 |
| V7 | 1-day change | VD | `assets[t].ret_1d` | Market view head | 1 |
| V8 | Range switch 6M / 1Y / 2Y (starts at 1Y) | VD | 126 / 252 / 504 | Market view range switch | 1 |
| V9 | "Last move": multiple of a normal day, blue from 2x | VD | `abs(assets[t].sigma_move)` | Market view, figure 1 | 1 |
| V10 | Sub line: time label | VD | computed: `priceTime().label` | Figure 1 sub line (also the view's time label) | 1 |
| V11 | Sub line: "beyond 2× a normal day" / "an ordinary day" | VD | computed from `sigma_move` | Figure 1 sub line | 1 |
| V12 | "A normal day" ±x.xx% | VD | `sigma_day` | Market view, figure 2 | 1 |
| V13 | Sub: "week ±x.x%" | VD | `sigma_week` | Figure 2 sub line | 1 |
| V14 | Sub: "month ±x.x%" | VD | `sigma_month` | Figure 2 sub line | 1 |
| V15 | "Next month, 68% likely" lo to hi | VD | `range_month_1s` | Market view, figure 3 | 1 |
| V16 | Sub: "95% likely: lo to hi" | VD | `range_month_2s` | Figure 3 sub line | 1 |
| V17 | "Volatility level" word | VD | `level(rv_pct_1y)` | Market view, figure 4 | 1 |
| V18 | Sub: "±x% a day" (20-day realized) | VD | computed: `rv / sqrt(252)` | Figure 4 sub line | 1 |
| V19 | Sub: "above its normal range" / "below its normal range" / "+n% vs 1-year average" | VD | `rv` against `rv_low`, `rv_high`, `rv_mean` | Figure 4 sub line | 1 |
| V20 | Sub: "n% a year" | VD | `rv` | Figure 4 sub line | 1 |
| V21 | "Big days in a year" | VD | `two_sigma_days_1y` | Market view, figure 5 | 1 |
| V22 | Sub: "about n expected" | VD | `two_sigma_days_expected` | Figure 5 sub line | 1 |
| V23 | Flag "· fat tails" | VD | computed: days > 1.5 x expected | Figure 5 sub line | 1 |
| V24 | Chart "Price with expected ranges": close | VD | `file.series.close` | Market view, chart 1 | 1 |
| V25 | 20-day average (dashed) | VD | `file.series.mid` | Chart 1 | 1 |
| V26 | ±1σ band | VD | `file.series.up1`, `lo1` | Chart 1 | 1 |
| V27 | ±2σ band | VD | `file.series.up2`, `lo2` | Chart 1 | 1 |
| V28 | 68% cone, next month | VD | `file.cone.up1`, `lo1`, `dates` | Chart 1 | 1 |
| V29 | 95% cone | VD | `file.cone.up2`, `lo2` | Chart 1 | 1 |
| V30 | Legend of chart 1 | VD | none | Market view legend | 1 |
| V31 | (i) of chart 1 (`RANGE_INFO`, as D90) | VD | text | (i) on chart 1 | 1 |
| V32 | Tooltip of chart 1: date, close (named after the asset), 20-day avg, ±2σ, ±1σ, 95%, 68% (each lo to hi); month ahead: cone only | VD | series and cone | Linked crosshair or readout row with the same values | 1 |
| V33 | Chart "Each day vs a normal day": one bar a day | VD | `file.series.move` | Market view, chart 2 | 1 |
| V34 | Bars blue beyond 2x | VD | computed: `abs(move) >= 2` | Chart 2 | 1 |
| V35 | Reference lines labelled "+2×" and "−2×", axis in "×" | VD | fixed | Chart 2 | 1 |
| V36 | (i): "Each bar is that day's move divided by the normal daily move at the time. Blue bars are beyond 2× normal: about 1 day in 20 if markets behaved normally." | VD | text | (i) on chart 2 | 1 |
| V37 | Tooltip of chart 2: date, "vs normal" x.x× | VD | `file.series.move` | Linked crosshair value | 1 |
| V38 | Chart "Normal daily move over time": line "Normal day" | VD | computed: `file.series.rv / sqrt(252)` | Market view, chart 3 | 1 |
| V39 | Line "1y avg" (dashed) | VD | computed: `rv_mean / sqrt(252)` | Chart 3 | 1 |
| V40 | Band "Normal range" | VD | computed: `rv_low`, `rv_high` / sqrt(252) | Chart 3 | 1 |
| V41 | Axis in % from zero | VD | computed | Chart 3 | 1 |
| V42 | (i): "Typical daily move (20-day realized volatility, shown per day) against its 1-year average (dashed) and normal range of ±2 standard deviations (band). Above the band = unusually turbulent." | VD | text | (i) on chart 3 | 1 |
| V43 | Tooltip of chart 3: date, Normal day, 1y avg, Normal range lo to hi | VD | as V38 to V40 | Linked crosshair values | 1 |
| V44 | One crosshair across the three charts, linked by date; on one column also a shared date range and margins, month ahead empty below | VD | computed (`chartGroup`) | Market view linked crosshair | 1 |
| V45 | Disclosure "Volatility by horizon", closed at start | VD | `file.vol_cone[]` | Market view, "Volatility by horizon" | 1 |
| V46 | Row label: window "10d", "20d", ... (every entry) | VD | `file.vol_cone[].window` | Horizon rows | 1 |
| V47 | Line minimum to maximum | VD | `.min`, `.max` | Horizon rows | 1 |
| V48 | Box middle half | VD | `.p25`, `.p75` | Horizon rows | 1 |
| V49 | Tick median | VD | `.median` | Horizon rows | 1 |
| V50 | Dot now (marked differently above p75, below p25, inside) | VD | `.current` | Horizon rows | 1 |
| V51 | Figure ±x.xx% a day | VD | computed: `current / sqrt(252)` | Horizon rows | 1 |
| V52 | "nth pct" | VD | `.percentile` | Horizon rows | 1 |
| V53 | (i): "Normal daily move measured over different windows, past 5 years. Line = min–max, box = middle half, tick = median, dot = now." | VD | text | (i) on the horizon block | 1 |
| V54 | Horizon block empty when the file has none | VD | `vol_cone` empty | Block hidden | 1 |
| V55 | "All assets" list, data order | VD | `assets[]` | Markets board, "All assets" list (Volatility tile) | 2 |
| V56 | Group chips: All, Equities, Commodities, FX, US ETFs, Sectors, Cross-asset, Style, Volatility | VD | `groups[]`, `assets[].group` | "All assets" group filter | 2 |
| V57 | Row: name and ticker | VD | `name`, `ticker` | "All assets" rows | 2 |
| V58 | Row: level badge (blue for High, Extreme) | VD | `level(rv_pct_1y)` | "All assets" rows | 2 |
| V59 | Row: 1-day change | VD | `ret_1d` | "All assets" rows | 2 |
| V60 | Row: multiple of a normal day (blue from 2x) | VD | `abs(sigma_move)` | "All assets" rows | 2 |
| V61 | Range bar: band = normal range of volatility over the past year | VD | `rv_low`, `rv_high` (scale max(`rv_high`, `rv`) x 1.1) | "All assets" range bars | 2 |
| V62 | Range bar: tick = average | VD | `rv_mean` | Range bars | 2 |
| V63 | Range bar: dot = now (blue above the range, grey below) | VD | `rv` | Range bars | 2 |
| V64 | Row: "±x.xx%/day" | VD | `sigma_day` | "All assets" rows | 2 |
| V65 | (i): "Line 1: the last one-day move and how big it is compared with a normal day. Line 2: bar = normal range of volatility over the past year, tick = average, dot = now (blue above the range, grey below). Right: normal daily move." | VD | text | (i) on the "All assets" view | 2 |
| V66 | On a phone the first 12 rows, then "Show all N" | VD | computed | "All assets" view (the same cap) | 2 |
| V67 | Chosen row highlighted; tapping a row switches the detail above and the address | VD | none | Replaced: a row opens the Market view; Back returns to the list | 2 |
| V68 | An unknown ticker in the address shows the benchmark | VD | `benchmark` | Router: unknown ticker must give a quiet state or the benchmark, never a blank view | 1 |
| V69 | "Updated ..." and "Synthetic data" (as D6, D7) | VD | as D6, D7 | Market view | 1 |

## H. Header and page-wide

| # | Item | Where today | Data field | Where in the new design | Stage |
|---|---|---|---|---|---|
| H1 | Brand "QuantDesk", links home | ALL | none | Brand menu, top left; board "Desk" goes home | 1 |
| H2 | Navigation Market, Strategies, History (header; bottom dock on a phone) | ALL | none | Replaced by the board switch Desk, Markets, Research, Paper. History content goes to Research (its own inventory) | 1 |
| H3 | Search field "Find" (aria "Find a market, stock or strategy"), "/" hint, close button; icon button on a phone | ALL | none | Brand menu, search | 1 |
| H4 | Search finds a market by name or ticker and opens it | ALL | `assets[].name`, `.ticker` | Search opens the Market view | 1 |
| H5 | Typing on the overview jumps to the match in the table | OV | rows of the tabs | Replaced: search opens the Market view of the match (yields too) | 1 |
| H6 | Search order: exact stock ticker first, unless the word starts a market name ("dow"); then market, strategy, stock name | ALL | `assets[].name`, `world[].items[].name`, `short_names`; lab and radar files | Same order in the new search once sectors, stocks and strategies have views | 2 |
| H7 | Exchange button: dot and "n open" (phone: count only) | ALL | computed: `exchanges.js` sessions | Desk exchanges tile (number open) | 1 |
| H8 | All closed: grey dot, "0" / "all closed" | ALL | computed | Exchanges tile | 1 |
| H9 | List head "Exchanges" and the current Berlin time | ALL | computed | Trading hours view | 1 |
| H10 | Section "Open", soonest close first | ALL | computed | Trading hours view | 1 |
| H11 | Section "Closed", soonest opening first | ALL | computed | Trading hours view | 1 |
| H12 | Ten rows: NYSE, Xetra, LSE, Euronext, SIX, JPX, HKEX, SSE, NSE, ASX, each with city, green or grey dot | ALL | `EXCHANGES` in `exchanges.js` (two sessions for JPX, HKEX, SSE) | Trading hours view | 1 |
| H13 | "closes HH:MM" / "opens Mon HH:MM" | ALL | computed: `exchangeStatus` | Trading hours view | 1 |
| H14 | Footnote "All times are Berlin time. Public holidays are not modelled." | ALL | text | Trading hours view | 1 |
| H15 | Status refreshes every 30 seconds | ALL | computed | Tile and view | 1 |
| H16 | `?now=<ISO>` previews sessions at another moment | ALL | URL | Kept in the copied `exchanges.js` | 1 |
| H17 | Globe of land dots, slowly turning, behind the page | ALL | land mask in `globe.js` | Replaced: globe in the exchanges tile and the trading hours view | 1 |
| H18 | Globe markers: open green with halo, closed small grey, hidden on the far side | ALL | computed | Both globes | 1 |
| H19 | Six faint arcs between centres | ALL | fixed list `LINKS` | Hours view globe | 1 |
| H20 | Globe pauses when hidden; one still frame for reduced motion | ALL | none | Both globes | 1 |
| H21 | Theme button "Switch between light and dark"; choice saved (`qd-theme`), `?theme=` | ALL | none | Brand menu, theme | 1 |
| H22 | Ticker tape: group labels Equities, US ETFs, Volatility, Sectors, Rates, Dollar, Commodities | OV, VD | `world[]`, `assets[]` | Markets board, ticker tape contents. The moving tape is not carried into stage 1 | 2 |
| H23 | Tape Equities: name, last, 1-day change | OV, VD | `world[Equities].items[]` `last`, `ret_1d` | Markets board | 2 |
| H24 | Tape US ETFs: SPY, QQQ, IWM, DIA with last and change | OV, VD | `assets[]` | Markets board (must show the last value too: the "All assets" row does not) | 2 |
| H25 | Tape VIX: last and % change | OV, VD | `assets[^VIX].last`, `.ret_1d` | Markets board | 2 |
| H26 | Tape Sectors: eleven fund tickers with last and change | OV, VD | `assets[group=Sectors]` | Markets board (with last value) | 2 |
| H27 | Tape Rates: five yields with level and change in bp | OV, VD | `items[kind=yield]` `last`, `chg_1d` | Markets board | 2 |
| H28 | Tape Dollar index | OV, VD | `assets[DX-Y.NYB]` | Markets board | 2 |
| H29 | Tape Commodities: name, last, change | OV, VD | `world[Commodities].items[]` | Markets board | 2 |
| H30 | Tape time label on prices that are not live | OV, VD | computed: `priceTime` | With each entry on the Markets board | 2 |
| H31 | Page title "QuantDesk", installable web app (manifest, icons, theme colour), no pinch zoom, safe areas | ALL | none | `site/next/index.html` and shell | 1 |

## R. Readings of market.json that the plan brings back (Markets board, stage 2)

Not on today's pages. Labels, sub lines and texts are those of the version before 22 Dec 2026
(`git show 47afc46^:site/assets/market.js`, functions `overview` and `backdrop`).

| # | Item | Where before | Data field | Where in the new design | Stage |
|---|---|---|---|---|---|
| R1 | Signals: number of notes ("What stands out") | old OV | computed: `notes.length` | "Signals" tile | 2 |
| R2 | Note title | old OV | `notes[].title` | Signals list | 2 |
| R3 | Note detail | old OV | `notes[].detail` | Signals list | 2 |
| R4 | Kind rotation: "Rotation into A & B", inflows and laggards vs S&P 500 | old OV | `notes[kind=rotation]` | Signals list | 2 |
| R5 | Kind spread: "<name>: unusual 5-day move" (beyond 1.5σ) | old OV | `notes[kind=spread]` | Signals list | 2 |
| R6 | Kind vol: "VIX curve inverted", ratio | old OV | `notes[kind=vol]` (from `regime.vix_term`) | Signals list | 2 |
| R7 | Kind corr: "Sectors moving together" / "moving independently" (above 80th, below 20th percentile) | old OV | `notes[kind=corr]` | Signals list | 2 |
| R8 | Kind volume: "Heavy trading in ...", x times usual for this time of day | old OV | `notes[kind=volume]` | Signals list | 2 |
| R9 | Empty: "Quiet tape. Nothing unusual." | old OV | `notes` empty | Signals tile and list | 2 |
| R10 | (i): "Only shown when a statistic crosses a threshold: sector flows, unusual spread moves (beyond 1.5σ), VIX curve inversion, extreme correlation, heavy volume for the time of day." | old OV | text | (i) on Signals | 2 |
| R11 | "Typical S&P 500 day" ±x.xx% | old OV | `assets[^GSPC].sigma_day` | "Backdrop" tile and gauges | 2 |
| R12 | Its gauge | old OV | `regime.bench_rv_pct_1y` (computed for SPY, the benchmark) | Backdrop gauge | 2 |
| R13 | Its sub line: "<level> · a normal month is ±x%" | old OV | `level(bench_rv_pct_1y)`, `assets[^GSPC].sigma_month` | Backdrop view | 2 |
| R14 | "Expected volatility (VIX)" value | old OV | `regime.vix` | Backdrop | 2 |
| R15 | Its gauge | old OV | `regime.vix_pct_1y` | Backdrop gauge | 2 |
| R16 | Its sub line: "implies ±x% a day" | old OV | computed: `vix / 100 / sqrt(252)` | Backdrop view | 2 |
| R17 | Addition "· curve inverted" | old OV | `regime.vix_term > 1` | Backdrop view | 2 |
| R18 | "Sectors moving together": level word | old OV | `level(regime.avg_corr_pct_1y)` | Backdrop | 2 |
| R19 | Its gauge | old OV | `regime.avg_corr_pct_1y` | Backdrop gauge | 2 |
| R20 | Its sub line: "macro drives prices" / "a stock picker's market" / "usual co-movement" | old OV | thresholds 0.8 and 0.2 | Backdrop view | 2 |
| R21 | "Above 50-day average" share | old OV | `regime.breadth_50` | Backdrop (no gauge: the data has no range, see O5) | 2 |
| R22 | Its sub line: "a broad rally" / "broad weakness" / "mixed participation" | old OV | thresholds 0.7 and 0.3 | Backdrop view | 2 |
| R23 | Gauge: dot on the past year, grey middle half, blue in the top or bottom 5%, aria "nth percentile of the past year"; end labels "lowest in a year" and "highest" | old OV | computed | Backdrop view gauges | 2 |
| R24 | (i): "Each line shows today's reading as a dot on the range of the past year: far left is the lowest day, far right the highest, and the grey band is the middle half of days. A blue dot means it sits in the top or bottom 5%. Readings without a range are shown as a number only." | old OV | text | (i) on Backdrop | 2 |

## Open points

| # | Point |
|---|---|
| O1 | The 90-day "low · high" caption (D69) had no place in the plan. Decided: a line under the price chart in the Market view. |
| O2 | Keyboard control (D94: arrows for tabs and rows) is not named in the plan. |
| O3 | Today the range switch starts at 6M on a phone on the overview (D81) and at 1Y on the volatility detail (V8). Decided: 6M on a phone, 1Y from 760 px, kept while the page is open. |
| O4 | The same numbers are formatted two ways today: `27,467` on the overview (`fmtLevel`, `whole`) and `27467` on the volatility detail (`price`). Decided: `fmtLevel` from 10 upwards, `price` (three decimals) below. |
| O5 | The plan says the four Backdrop readings are gauges on their 1-year range; "Above 50-day average" has no range in the data and stays a number. |
| O6 | Fields in `regime` that neither today's pages nor the version before 22 Dec show: `bench_rv`, `bench_sigma_move`, `avg_corr`, `dispersion_20d`, `breadth_200` (only the first site version showed `breadth_200`). Not required by "Nothing is dropped", listed so that it is a decision. |
| O7 | Other fields the two pages do not show today: `assets[].ewma_vol`, `rv_z`, `rv_pct_5y`, `two_sigma_rate_1y`, `above_sma50`, `above_sma200`, `band_z`, `rvol`, `dollar_volume`; `sectors[].rvol`, `balance`, `score`; `method`; yields' `source`. `spreads`, `rotation` and `intraday` belong to the Rotation inventory. |
