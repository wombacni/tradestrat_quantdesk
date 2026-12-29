# Dashboard design

Bento desk: four boards of tiles, each tile one question, each opening into a full view with everything behind
it. Neutral dark grey and white, figures before words. The decisions and the plan are in
[REDESIGN.md](REDESIGN.md); the approved mock-up is `design/alt-3-bento.html`. The previous design is kept in git
only (tag `site-design-2026-12-22`). The page is `site/index.html`; `site/next/` only forwards to it, with query
and hash.

## Principles

- **Weak results are shown.** Passed, not proven, no edge, trails benchmark and loses are all listed; retired
  strategies stay (muted name); what has not passed is not left out.
- **Marks stay visible** beside the figure they qualify: "Paper money" (no real money), "Synthetic data" and
  "Synthetic benchmark" (the figures are not real), "In sample" (settings chosen on the very years shown),
  "superseded" (measured the old way, since corrected), "not tradable" (a dash and the reason instead of the
  figure), "total" (no figure above the T-bill). The test result and the audit verdict are two separate
  judgments.
- **Nothing is dropped, less is open.** A tile is a small instrument; caveats, reasons and method texts are one
  tap away (see "Explanations"). No bare `title="..."` to explain something: it does nothing on a phone.
- **A headline per board**, generated from the data, never hard-coded; a quiet day gets a quiet sentence.
- **Every price says when it is from**: a clock time (Berlin) while its market trades, otherwise the day of the
  close. A flagged price carries "!" and its reasons on a tap. All times are Berlin time.
- **Colour.** Green/red mean direction, and also open exchanges and the results "passed" and "loses". The soft
  blue `--note` marks what deserves a second look: a move of twice a normal day or more, a reading at the edge of
  its year, "In sample", a correction or warning, a book awaiting approval. No orange or amber, no glow.
- **Geist for text, Geist Mono for every figure** (tabular), self-hosted in `site/assets/fonts/` (SIL OFL).
  Depth comes from surface tone, not borders or shadows.
- **Phone first.** iOS safe areas, pinch and double-tap zoom blocked, no horizontal page scroll (wide tables and
  pill rows scroll in their own box, pill rows fading at the edge that has more).
- **Keyboard.** `/` opens the menu at the search field, `1` to `4` switch boards, Esc closes (explanation first,
  then menu or panel), arrow keys move along switches and pill rows, the tabs of the market list and the points
  of the charts.
- **Charts and fingers.** A crosshair with its values shows only while a finger (or pen) is on the chart and goes
  when it lifts; with a mouse it follows the pointer and goes when the pointer leaves. A page scroll may start on
  a chart. Dots selected by a tap (scatter, map) stay selected.
- **No framework, no build step, no dependencies.**

## Tokens (`site/assets/style.css`)

| Role | Token | Dark | Light |
|---|---|---|---|
| Page / tile / deep tile | `--bg` `--surface` `--deep` | `#121212` `#1b1b1b` `#161616` | `#efefed` `#fbfbfa` `#e6e6e3` |
| Raised / pressed / hairline | `--raised` `--press` `--line` | `#262626` `#303030` `#333333` | `#ececea` `#e0e0dd` `#d6d6d2` |
| Text / secondary / faint | `--text` `--sec` `--faint` | `#f4f4f4` `#a8a8a8` `#6a6a6a` | `#161616` `#5c5c5c` `#8f8f8c` |
| Globe land dots | `--land` | `#5a5a5a` | `#a3a3a0` |
| Up / down | `--up` `--down` | `#58d39b` `#ff7b72` | `#0f7a48` `#c2362c` |
| Unusual / text on it | `--note` `--on-note` | `#9db2ff` `#101321` | `#4257c9` `#ffffff` |
| Band fills (inner, outer) | `--band1` `--band2` | `.13` `.07` | `.12` `.06` |

Radii `--r` 20px (tiles) and `--r-in` 14px; `--gap` 12px; `--pad` 16 / 24 / 32px, `--row` 60 / 72 / 78px and tile
padding `--tp` 14 / 18 / 18px (below 760 px / from 760 / from 1080). The series colours of the research charts
(strategy blue, equal-weight universe teal, benchmark grey) are in `charts-lab.css`, the eight of the log's "Live
builds" charts in `research-views.css`.

Theme: `?theme=light|dark`, else the saved choice, else the system's (followed while nothing is saved). The
`theme-color` values are repeated in `index.html` and `shell.js`, the dark one also in `manifest.webmanifest`.

## Tiles

`tiles.js` builds them: a header (title, optional small value on the right) and a body, usually one drawing made
at real pixels (`viz.js`). A tile's title link covers the whole tile; rows inside it (`rowlink`) and (i) buttons
are targets of their own.

**The filled tile.** Every board has exactly one tile filled with the accent (class `signal`), so that it is not all
grey (owner, 22 Dec 2026): its criterion tile when the criterion fires, otherwise its most important tile.

| Board | When the criterion fires | Otherwise |
|---|---|---|
| Desk | biggest move, at 2x a normal day or more | Nasdaq 100 in the row of index tiles |
| Markets | signals, when there is one | against a normal day |
| Research | test results, when a strategy has passed | strongest not passed |
| Paper | no criterion | account |

A filled tile gives the colour variables new values for itself (`style.css`), so its drawings follow; there
direction is read from the sign, not from colour.

**Grid.** Below 1080 px: 2 columns in reading order, rows of `--row`. From 1080 px: 12 columns, and each tile is
placed by column and row (`at`). Heights are counted in rows:

| Size | From 1080 px (columns x rows) | Below (columns x rows) |
|---|---|---|
| small | 2 x 2 | 1 x 2 |
| half | 3 x 2 | 1 x 2 |
| wide | 6 x 2 | 2 x 2 |
| medium | 3 x 4 | 2 x 4 |
| large | 6 x 4 | 2 x 4 |

A board may override the size below 1080 px, and the Paper board and the strategies tile set their own spans.
The row of small market tiles (Desk, Markets) is one sideways snapping row below 1080 px and ordinary grid cells
above. Below 1080 px the board switch floats at the bottom; from 1080 px it sits in the sticky top bar.

## Boards and full views

**Swipe between boards** (`swipe.js`). On a board page a finger moving sideways drags the board, with its
neighbour in the order of the navigation coming in beside it (left: next, right: previous; no wrap-around). A board
away from the middle is slightly smaller and dimmer, and the mark in the navigation runs along with the finger. It
carries the names once more in its own ink, held in place, so each letter changes colour where its edge passes; the bar
itself is solid and looks the same at rest and in motion. The
direction is fixed after 8 px: sideways is at least 1.2 times as far across as up or down, anything else stays the
browser's scroll. On release the board changes, exactly as a tap on the navigation would, when it was dragged 22%
of the screen width or flicked (0.3 px/ms from 24 px on); otherwise, or when flicked back, it springs back. At the
first and last board it resists (30% of the finger's way). A slide lasts 240 to 420 ms, by the way left and the
finger's speed (transforms and opacity only). Under reduced motion nothing follows and the switch is instant.
The gesture belongs to the page wherever it starts on a board, also on tiles and tile drawings (they have no
crosshair). Kept by the element: a slider or text field, a box that can still scroll that way (tile strips, wide
tables), a chart with a crosshair (`.chart`: full views, which never swipe), and 20 px at either screen edge
(browser back and forward). Nothing happens with text selected, inside a full view or the menu. All listeners are
passive; `touch-action: pan-y` on the page keeps vertical scrolling the browser's own. The other boards are drawn
ahead in the background (not with the browser's data saver on), so a swipe does not bring in a placeholder. The page
and the board column clip sideways overflow, so a phone does not zoom out during a swipe. Back and other links
change boards without the slide.

A tile opens into its full view: the whole screen below 760 px, a centred panel (at most 1180 x 800) above. The
tile grows into the panel and shrinks back (not under reduced motion); the page behind does not move. The close
button, Esc and a click beside the panel close it; on a phone also a pull down on its head. The back arrow (shown
when a view was opened from a view) and the browser's Back go one view back.

Addresses in brackets are optional. `parse()` and the views' `match()` in `router.js` and the view modules are
the authority.

| Address | Shows |
|---|---|
| `#/` | **Desk**: headline of the day; S&P 500, Nasdaq 100, Dow (fund DIA), Russell 2000 (fund IWM), VIX, US 10-year; Nasdaq 100 with expected range; biggest move; rotation; exchanges; paper book; test results; the Passed strategies (while there is none, the closest ones) |
| `#/markets` | **Markets**: how many moved unusually; against a normal day; WTI, Brent, gold, EUR/USD, DAX, Nikkei; sectors; rotation; unusual stocks; Nasdaq 100 range; volatility; signals; backdrop; trading hours |
| `#/markets/<ticker or yield key>` | one market |
| `#/markets/list[/<tab>[/<period>]]` | market list: tabs `top`, `equities`, `commodities`, `rates`, `fx`, `sectors` |
| `#/markets/volatility[/<group>]` | all assets |
| `#/markets/rotation` | rotation map, flows, today vs S&P 500, risk appetite |
| `#/markets/hours` | trading hours |
| `#/markets/signals`, `#/markets/backdrop` | the signals (`notes` of `market.json`) and the backdrop readings (`regime`) |
| `#/markets/sectors[/outliers]` | the eleven sectors, or the outliers of the whole market |
| `#/markets/sector/<ETF or market>[/<unusual, leaders, laggards, largest>[/<1d, 1w, 1m, 3m, 1y>]]` | one sector or the whole market |
| `#/markets/stock/<ticker>[/<span>]` | one stock |
| `#/research` | **Research**: headline (all tests of the knowledge base) and facts; full backtests; latest results; pipeline; strategies by credibility; strongest not passed; return and risk; correlation; new ideas; audit; log |
| `#/research/list[/<result, audit or stage>[/<value>]]` | leaderboard |
| `#/research/s/<id>[/<tab>[/<sub>]]` | one strategy: `overview`, `returns`, `risk`, `robustness`, `trades`, `history`, `method`, `live/<perf, signals, setup, research, returns>` |
| `#/research/log[/<entries, builds or changes>]` | log: results and research log (every test of the knowledge base; those with a record with their figure), live builds, site changes |
| `#/research/tests[/<search or documents>]` | **All tests**: every entry of the knowledge base newest first, the strategy search, the documents; search and filters |
| `#/research/t/<id>`, `#/research/c/<key>` | one test, one idea of the strategy search |
| `#/research/map`, `#/research/correlation`, `#/research/ideas` | return and risk, correlation matrix, New ideas: the strategies tested last, filled from the records, and the programme of December 2026 |
| `#/paper` | **Paper**: the books; before the first close the account split and one tile per book, afterwards all books in one tile, one tile per book, account, fills, model against account, money at work, positions |
| `#/paper/<performance, shortfall, positions or fills>` | the paper book as a whole, four tabs |
| `#/paper/compare[/<1y or ytd>[/<id,id,... or none>]]` | **Compare strategies**: up to six tested strategies, see below |
| `#/paper/<book>` | one book |

**Old addresses** redirect: `#/m/vol/<ticker>` to the market, `#/m/vol` to all assets; `#/m/sectors`,
`#/m/rotation`, `#/m/sector/...` and `#/m/stock/...` to the same under `#/markets/`; any other `#/m...` to the
Markets board; `#/strategies` and `#/s` to `#/research`; `#/s/<id>/...` to `#/research/s/<id>/...` (and the
earlier `perf`, `signals`, `setup`, `research` tabs to `live/...`); `#/history` to the log. Anything behind
`#/paper/<book>` (other than `compare`) leads to the book.

**History.** Each opened view is an entry of its own, so every view has an address that survives reload and can
be shared; a pasted view address puts its board underneath. A tab or filter change inside a view replaces the
address. `history.state` keeps the board, the open views and how deep the site's own entries go. Closing a view,
or leaving an unknown address, never goes back past the site's first entry: where the site has no entry of its
own to go back to, or the browser has dropped it from a full history, the board (or the view below) replaces the
address (`replaceState`). An unknown address says "Nothing at this address." and shows a board. Each board keeps its
scroll position.

## Explanations

One component in `util.js`, bound once on `document` (`initInfo`), so anything rendered later works too. Below
760 px or with a touch pointer it is a **bottom sheet** (at most 70% of the screen; closes by swipe or tap on the
handle, the scrim, the close button or Escape), otherwise a **popover** beside its trigger. One is open at a
time; the focus goes back to the trigger on close.

| Trigger | Content |
|---|---|
| `data-info="ID"` (the (i) button, the audit chip, ...) | the hidden `<div class="info" id="ID">` |
| `data-tip` (`tip()`) | plain text; also opens on hover with a mouse |

`clamp()` cuts prose and shows "More" only when something is cut; `capCls()` with `more()` caps lists at
"Show all N", optionally shorter on a phone; `disclose()` is a closed section (the Method tab's sections are
closed below 760 px and open above).

## What the views hold

- **Markets data.** Headline and "Top moves" share one ranking (`lead.js`): first a main market at twice its
  normal day or more (a sector, single currency or the VIX: three times); otherwise the stock market, unless it
  moved less than an average day while another market moved at least 1.5 normal days; below half an average day
  it is "A quiet day for stocks". Stock indices are also measured against an average day of the past year. Prices
  marked as payout, stale, disputed, unconfirmed or roll suspected never make it. "Top moves" starts with the
  headline's market, then the largest moves against a normal day; funds that only repeat an index, oil, gold or
  silver are left out. Method: [MARKET.md](MARKET.md).
- **One market**: price with expected ranges, each day against a normal day and the normal daily move over time
  on one time axis with a linked crosshair; a range switch; figures, changes, volatility by horizon; for a sector
  its figures against the S&P 500. A yield, or a price without its history file, shows the last 60 days instead.
- **Sector radar** (end of day, monitoring only; design [SECTOR_RADAR.md](SECTOR_RADAR.md)). Sectors: one row
  per sector, the fund as a bar and every stock as a tick, against the S&P 500 or absolute, 1D to 1Y. Sector:
  five time spans, the line against the index, a scatter of stocks and the four lists. Stock: the lists it is on,
  its line against sector and market, five spans, ten risk figures. Stale data names its date.
- **Search** (in the menu behind the brand, with theme, data sources and data quality, and "Site changes"): at
  most eight hits from markets, sectors, strategies, books, stocks and tests. An exact ticker (or merged share class
  such as GOOG) comes first unless the word begins a market's name ("dow"); "google" and "facebook" find Alphabet
  and Meta.
- **Leaderboard**: one row per strategy, most credible first, ten shown (six on a phone), then "Show all";
  sorting and filters by test result, audit, stage, family and universe; overlay variants show on request, "Live config, not yet
  evaluated" is a list of its own.
- **All tests** (`findings.json`, `quantdesk/findings.py`): one row per entry of the knowledge base, newest first, with
  the plain sentence, the outcome and the main reason; ideas nobody tested only under their own filter or in a search. A
  test's page: what was tested, the figure with its range, how far to trust it, what would reopen it, links to GitHub
  and, where there is a record, to the strategy page. The strategy search shows the first look beside the last one.
  Sources and wording: [RESULTS.md](RESULTS.md), "How a result gets onto the site".
- **Strategy**: head (test result, audit chip, stage, verdict sentence, "Out of sample" or "In sample" span),
  headline figure, key figures with a period switch, then the tabs. "Trades" only with a trade log, "Live build"
  only for a strategy in the live config; one without a research record shows an evidence note and the live
  build. Where data is missing the element is hidden or says why.

  | Family | Live build, Signals |
  |---|---|
  | Pairs | pair table with a chart per pair, or the active pairs of the portfolios; round trips |
  | Momentum pullback | figures, watchlist of leaders with stage and pullback, trades |
  | Opening | session statistics with a sample-size note |
  | Swing, reversal | holdings and setups or the signal table, trades |

- **Paper book**: all of it is labelled paper money. Before the first close it says "First close pending" and
  shows the books without figures. A line needs two closes: until a book has them, "Six rule sets" and the Desk's
  paper tile rank the books by return with a bar around zero, a book's tile shows its return and its benchmark's,
  and the views say "The chart appears after the second close." Later a book with fewer closes than that is named
  under the chart. A book's view: NAV of model, Alpaca paper account and benchmark, holdings,
  signals, fills with slippage, momentum leaders, notes.
  **Account and model are kept apart.** "Account", "In the account" and "Money at work" come from the broker record
  (`account.held`: shares, value at the close, cash), with the date of that close; returns of the rule sets are marked
  "model". While ordered shares are not filled the headline says so, and each book tile shows its own number. The
  Positions tab lists what is held, what is ordered and not filled, and, separately, what the books target (model).
  A paper file that could not be loaded is tried again when the tile or board is shown again.

## Ticker names (`tickers.js`, data `names.json`)

Every ticker the site prints as HTML is a small button (dotted underline). A tap, click, Enter or Space opens a box
beside it with the full name, the kind (stock, ETF, index, currency pair, crypto, future, other), for a fund what it
tracks, and "Open its page" where the site has one. A ticker inside a link or row explains first; the link is in the
box. The box closes on a tap outside (on a touch screen that tap does nothing else), Escape, a scroll, or a second tap;
one is open at a time. In "In the account" and the paper tables the name stands beside or under the ticker, cut with
an ellipsis. Scripts print tickers with `tickerHtml()`, `namedHtml()` or `pairHtml()`; the listener is delegated.

Tickers that are not tappable: those drawn inside SVG charts and tile drawings, in running text and aria labels, in the
`<select>` of the Full history tab (it shows the name) and in the rows of the pairs list, which are buttons themselves
(the chart title above has both legs).

`names.json` is written by `quantdesk/names.py` in every pipeline run: `{schema: 1, names: {symbol: {name?, kind,
about?, page?, listed?}}}`. Sources, in this order:

1. `config/instruments.yaml`: every non-stock symbol, by hand (`name`, `kind`, `about`).
2. Stocks: `config/names.yaml`, then the sector radar's members, then `config/member_names.yaml` (today's S&P 500 and
   Nasdaq-100, committed so that every build has them; rewritten by `python scripts/member_names.py <universe.csv>`),
   then the exchanges' symbol directory, which the radar build keeps as `directory.json` in its cache.
   `listed: true` marks a name taken from today's directory: an old trade may have been another company.

A symbol without a name (mostly delisted stocks in old trade logs) says "No name on file".
**To add one:** a fund, index, currency, coin or future goes into `config/instruments.yaml` (quote an `about` that has
a comma); a stock into `config/names.yaml`. `tests/test_names.py` fails when a non-stock symbol of the configs or the
committed trade logs has no entry.

## Compare strategies (`compare.js`, data `compare.json`)

A tile across the Paper board: the three best and three worst tested strategies of the last 12 months by return
(overlay tests of another strategy left out), each with its test result and advice. It opens a view with every
strategy of `lab.json` (search, checkboxes, up to six), a switch "Last 12 months" / "Year to date", their lines
rebased to 100 with SPY and QQQ as thin dashed references, and per strategy return, volatility, largest loss,
return minus SPY over the same days and the day the record ends. Without a selection in the address the three best
are chosen and written there. These are backtest records, not the paper account, and the page says so.

`compare.json` is written by `quantdesk/compare.py` wherever `lab.json` is: `{schema: 1, asof (latest day of any
daily path), synthetic, dates (last 400 sessions up to asof), starts: {1y, ytd}, benchmarks: {SPY, QQQ: growth of
1 on dates}, strategies: [{id, name, family, verdict, advice, tradable, variant_of, end, daily, path (growth of 1
on dates, null outside the record) or null, periods: {1y, ytd: {from, days, ret, vol, mdd, spy} or null}}]}`.
A record whose daily file is withheld ([RESULTS.md](RESULTS.md)) has no path; it gets only the year-to-date
return its tearsheet already publishes. With the private overlay (below, "Withheld records") it has a path.

## Globe and exchanges

`exchanges.js` holds ten exchanges (NYSE, Xetra, LSE, Euronext, SIX, JPX, HKEX, SSE, NSE, ASX) with their
regular sessions; holidays and early closes come from the calendar below. `globe.js` draws a dotted globe (Natural Earth land,
embedded as a 1° bitmask) on Canvas 2D: small in the Desk's Exchanges tile, large in "Trading hours", where it can
be dragged, names the cities and has six faint arcs. Open exchanges are green with a halo, closed ones small and
grey, those on the far side hidden. At most about 30 frames a second, no drawing while the tab is hidden, a
still globe under reduced motion, device pixel ratio capped at 2. The view lists open exchanges first (soonest
close first), then closed ones (soonest open first), with the time in Berlin; the Markets tile draws the day's
sessions as lanes. `?now=2026-12-11T14:30:00Z` previews another moment.

## Exchange holidays

`config/exchange_holidays.yaml` lists, per exchange, the weekday holidays with their names and the early closes
with the closing time in local exchange time. It is generated from the package `exchange_calendars` (optional
dependency `calendars`); the pipeline turns it into `site/data/holidays.json`, so neither CI nor the Pages build
needs the package. The paper job reads the NYSE entries too (early close: today's bar counts 20 minutes after
13:00 ET; month end without the broker's calendar).

- A holiday shows as "Closed: <name>", an early close as "closes early at 13:00 local". The Desk and Markets
  tiles name the exchanges with a holiday on the Berlin day, the full view also the next holiday of each.
- SSE and NSE (lunar, government announced) are known only through `published_through` (2026 at the first
  generation). Later years show the weekly hours with "holidays not yet published". The others are computed by
  the package's rules; a new one-off closure needs a newer package.
- NSE uses the BSE calendar (XBOM), the same holidays. Special sessions on holidays or weekends are not shown.
  Where the package has no name for a date, the script names it by rule, or "Market holiday".

Regenerate every year (a test fails once `valid_through` is less than next year) and when an exchange announces
a change:

    uv lock --upgrade-package exchange-calendars
    uv run --locked --extra calendars python scripts/exchange_holidays.py

## Files (`site/assets/`)

| File | What it is |
|---|---|
| `app.js` | start: wires the shell, registers boards and views, starts the router |
| `router.js` | addresses, boards, opening and closing views, history |
| `shell.js` | top bar, board switch, brand menu with search and theme, the panel and its transition |
| `tiles.js` | tile, strip, row link, skeleton and error state |
| `swipe.js` | drag or swipe between boards, and the slide after a navigation tap |
| `viz.js` | drawings at real pixels (drawn again on resize) and SVG helpers |
| `util.js` | loading, formats, Berlin time, explanations, clamps, "Show all" |
| `icons.js` | the interface icons |
| `style.css` | fonts, tokens, shell, grid, tiles, panel, explanations, motion |
| `desk.js`, `desk.css` | Desk board; `desk.css` also styles trading hours |
| `hours.js` | view: trading hours |
| `markets-board.js` | Markets board |
| `market-view.js`, `market.css` | view: one market |
| `market-list.js` | view: market list |
| `volatility-view.js` | view: all assets |
| `readings-view.js` | views: signals and backdrop |
| `markets.css` | Markets board, list, all assets, signals, backdrop |
| `rotation-view.js`, `rotation.css` | view: rotation |
| `sectors-view.js` | view: sectors and outliers |
| `sector-view.js` | view: one sector or the whole market |
| `stock-view.js` | view: one stock |
| `radar.css` | the three radar views |
| `research-board.js` | Research board |
| `leaderboard-view.js` | view: leaderboard |
| `strategy-view.js`, `strategy.css` | view: a strategy's head, key figures and tabs |
| `strategy-overview.js`, `strategy-returns.js`, `strategy-risk.js`, `strategy-trades.js` | tabs Overview, Returns, Risk, Trades |
| `strategy-robustness.js`, `strategy-history.js`, `strategy-method.js`, `strategy-live.js` | tabs Robustness, History, Method, Live build |
| `strategy-deep.css` | styles of those last four |
| `strategy-notes.js` | the plain-English note per research record on the Method tab |
| `log-view.js` | view: log |
| `map-view.js` | view: return and risk |
| `correlation-view.js` | view: correlation |
| `ideas-view.js` | view: New ideas |
| `findings-view.js` | views: all tests, one test, one idea of the strategy search |
| `findings-data.js` | loading `findings*.json` and the rules that filter, group and word them |
| `programme-2026-12.js` | the thirteen ideas of December 2026 and the report's path |
| `research-views.css` | log, map, correlation, ideas, all tests |
| `research.css` | shared research pieces, Research board, leaderboard |
| `paper-board.js`, `paper.css` | Paper board |
| `paper-view.js` | view: the paper book, four tabs |
| `book-view.js` | view: one book |
| `compare.js`, `compare.css` | the tile and view "Compare strategies" |
| `paper-views.css` | styles of the two paper views |
| `market-data.js` | loading the data files and everything said about one market |
| `lead.js` | headline, ranking and the time label of every price |
| `exchanges.js` | exchanges and sessions |
| `radar-data.js` | radar loading, formats, sentences |
| `lab-data.js` | research data and the rules that order and word it |
| `lab-kit.js` | research formats, labels and components |
| `paper-data.js` | every reading of `paper.json`, as figures and words |
| `tickers.js` | what a ticker stands for: `names.json`, the ticker button and its box |
| `charts.js` | Desk tile drawings and the linked, line and rotation charts |
| `charts-markets.js` | Markets tile drawings |
| `charts-radar.js` | table sparkline and stock scatter |
| `charts-research.js` | Research tile drawings |
| `charts-lab.js`, `charts-lab.css` | bars, scatter and heat table of the research views, legends |
| `charts-paper.js` | paper drawings |
| `globe.js` | the globe |
| `icon.svg`, `icon-192.png`, `icon-512.png`, `apple-touch-icon.png` | app icons |
| `fonts/` | `Geist-Variable.woff2`, `GeistMono-Variable.woff2`, `OFL-Geist.txt` |

## Sector radar data: `radar/`

`data/radar/index.json` (universe, the eleven sectors, every stock's five returns and unusual bits, the
whole-market lists, their reasons, the chance counts), `<ETF>.json` per sector and `market.json` (rows with
figures, risk and, for listed stocks only, rebased relative lines). Fields, order of horizons and rounding:
the data contract in [SECTOR_RADAR.md](SECTOR_RADAR.md). The page fetches the index after the Markets board is
drawn (and for the search) and a sector file when that view opens; missing figures show as "–".

## Research results: `summary.json`, `lab_log.csv`, `lab.json`

The Research board and the strategy views are fed by committed files under `history/`, so the Pages build
needs no local data store. Weak results are kept on purpose.

1. **`history/snapshots/<run>/<strategy_id>/summary.json`**: written by the research script when a
   run finishes (folders without one are ignored). Fields, all required:

   | Field | Meaning |
   |---|---|
   | `id`, `name`, `family` | strategy id (as in `config/strategies.yaml`), display name, family label |
   | `verdict` | the test result `pass`, `inconclusive`, `no_edge`, `lags_benchmark` or `loses`; the rule is in [RESULTS.md](RESULTS.md) |
   | `verdict_text` | one plain sentence for the strategy's head |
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
| `verdict_counts` | object | `{pass, inconclusive, no_edge, lags_benchmark, loses: int}`, counting the word shown (`verdict` below) |
| `passed_note` | string | what "Passed" means, shown small and once on a page (`config/passed.yaml`; also in `findings.json` and `compare.json`) |
| `total_trials` | int | sum of `n_trials` over the strategies; shared research pools count several times |
| `trials_counted_once` | int or null | settings tried with each research programme counted once (`config/audit_verdicts.yaml`); the Research board shows this one |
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
| `verdict`, `measured` | string | `verdict` is `pass` for a strategy of `config/passed.yaml`, in the row, its latest run and the tearsheet; `measured` is always the mechanical result of the record. `history` and `log` keep the mechanical one |
| `passed` | object or null | `{since, part, weak: [string], paper (string or null), note}`: which book of the test is meant, its weak points, its paper trade |
| `not_passed` | string or null | why a strategy is not Passed, one sentence |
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

The headline figure on the leaderboard is `point` with its range `lo`..`hi` (with `tradable` false the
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
When the build has the private overlay (`QUANTDESK_PRIVATE`, [HOSTING.md](HOSTING.md)), the tearsheet of
such a record is computed from the overlay's daily file and is complete: no `daily_withheld`,
`daily_file: true` and `private: true` in the tearsheet and in the index row, a correlation row, a path in
`compare.json`, and `entry_price` and `exit_price` in `trades.recent` where the log holds them. A record with a
public daily file whose cost columns or trade prices come from the overlay has `private: true` too.

**Private build, every record** (what is shown and why: [HOSTING.md](HOSTING.md), "Private data"; none of these keys exists in a
public build):

| Key | Meaning |
|---|---|
| `curves` | daily points; `growth.strategy_gross` is the path before costs |
| `cost_paths` | `{periods: {oos: {gross, net, double}, ...}, missing: [...]}`, each with `total_return`, `cagr`, `vol_ann`, `sharpe_excess`, `sharpe`, `max_drawdown`; `missing` names the paths never computed |
| `trades.all` | index of the whole log, newest first |
| `no_trade_log` | true: the record stored no log; the Trades tab says so |
| `daily_missing` | true: the daily file is not in the overlay yet |

`lab.json` has `private_build: true`. An **index** of a long table is `{columns, rows, page_rows, pages}`; `pages` are files below `data/`, each a JSON list of rows
under 1.5 MB. `site/assets/full-table.js` loads the page it needs and shows 50 rows at a time. Other files of a private build:
`strategies/<id>.json` has `full` (`trades`, `holdings`, `orders`: indexes or null; `prices`: file per instrument;
`min_change`; `trade_basis`; `price_note`), `radar/index.json` has `prices` (`{n, asof, source}`) with one file
`radar/prices/<ticker>.json` per stock and fund (`dates`, `o`, `h`, `l`, `c`, `v`, and `a`, the close adjusted for dividends), and
`paper.json` has `full` (`fills`, `orders`, `model_costs`).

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

**`curves`** (weekly; daily in a private build: the last trading day of each week, the final day always included). All arrays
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

## Paper account during the day: `paper_live.json` (schema 1)

Written by `python -m quantdesk.paper_live --out site/data` with every build of the private site, about every 30 minutes from
06:07 to 21:37 UTC (the market clock starts the runs), so a price on the page is at most about 35 to 40 minutes old. It only
reads from Alpaca: `/v2/account`, `/v2/positions`, `/v2/account/portfolio/history` (15-minute points of the session) and 30-minute
bars of the held stocks from the free IEX feed; four requests a run against a limit of 200 a minute. Nothing of it goes to
`history/`, nothing is decided by it, and the log names counts only. Without keys, on a public site or after a failure
the file is missing and the page shows the record of the last close.

`{ schema, generated, open, feed, every_minutes, session, equity, before, today, today_usd, cash, course: [[time, value]],
positions: [{ symbol, qty, price, before, value, today, today_usd, since_entry, since_entry_usd, course: [[time, price]] }], notes }`;
`before` is the close before, `today` a share, times are UTC. Shown on the Paper board ("Account") and in `#/paper/positions`
(`site/assets/paper-live.js`).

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
their book views say so.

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
| `trade_log/<day>-<time>.json` | execution log of one trade run: quotes, targets, submit times; holds prices of the traded instruments (`docs/PAPER_WORKFLOW.md`, "Execution log") |
| `exec_log/<day>.json` | execution log of the close job: tape, auction and next open (prices of the instruments traded that day), order outcomes and gaps, dividends, fees, missed window, the model's return of the trade |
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
    "positions": [{ "symbol", "qty", "books": { "<book>": 10 } }],
    "open": null | { "asof", "shares", "books": { "<book>": { "<symbol>": 10 } } },
    "held": null | { "asof", "equity", "invested", "cash", "broker_equity",
        "rows": [{ "symbol", "qty", "price", "value", "weight", "books": { "<book>": 3 } }] } },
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
  is meant to hold (targets, not holdings) and `crossing_last_run` which shares swapped between books at the close.
- `account.held` is the account as recorded from the broker: ledger shares (from the actual fills) plus the
  unallocated difference of the last reconciliation, valued at the closes of `asof`; `cash + invested = equity`,
  both from the books' ledger; `broker_equity` is Alpaca's own figure at that record run.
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

Plain HTML and ES modules, no framework, no build step, hand-written SVG and canvas drawings without
dependencies. Data is fetched from `site/data/*.json` (generated, not committed). Hash routing works on GitHub
Pages without server rewrites. The Pages build stamps asset addresses with the commit
(`scripts/stamp_assets.py`).

If the dashboard outgrows this (e.g. interactive parameter sweeps in the browser), the upgrade path
is Vite + a small framework, with the same JSON contract.

## Fingers: tabs, closing, and being taken to a change (28 Dec 2026)

`gesture.js` holds what all of them share, and what is said above about swiping between boards now rests on it. The
finger moves things one to one from the point where the direction became clear, drawn once a frame, with nothing
measured on the way. A release goes on at the finger's speed on a critically damped spring (no bounce) that runs as
a browser animation; the page does its own work (the address, drawing) two frames later. The point where it would
come to rest decides (place plus 200 ms of the speed, against 22% of the width). A new finger catches what still
moves. At an end it gives way less and less. Boards and tabs that are not shown wait laid out, so a swipe need not
wait for them (`.b-park`, `.st-park`). Under reduced motion nothing follows and the change is instant.

**Tabs** (`swipe-tabs.js`). `swipeTabs(el, { signal, deck })`: `el` holds a bar marked `data-swipe-tabs` and the
element it switches, marked `data-swipe-body` (else the one after the bar). A release presses the neighbour's
button, so address, history and state follow as on a tap. With `tabDeck(body, keys, draw, { signal })` each tab is
drawn once and kept, and the neighbour comes in under the finger; without one it is drawn after the release. Fields,
sliders and boxes that can still scroll that way keep their gesture. On a chart with a crosshair a finger that
moves off at once changes the tab; one that rests for 180 ms first reads the chart, and so does any finger where there is no tab on that side. Mark only parts of a view, never filters or period switches.

**Pull down to close.** A full view and the explanation sheet close by a downward finger that starts anywhere on
them, as long as nothing under it is scrolled down. A view goes back through the history as with the X; of two views
on top of each other only the upper one goes.

**Being taken to a change** (`reveal.js`). `reveal(el, { from, back, ask, signal })`, called after a choice that
changes `el`: if too little of it can be seen, its box scrolls there (350 to 600 ms, any touch, wheel or key stops
it), it lights up briefly, and "Back to chart" leads back. Where `el` and the chart `from` both fit, it moves only
as far as both are seen. `ask` is for picking several in a row: a small button instead of moving by itself.

**Tables on a phone.** `table({ fold })` in `lab-kit.js` puts the lesser columns in small type under the main ones, so
that nothing scrolls sideways; wider screens show every column as before.

## New figures on an open page

`site/assets/fresh.js` asks every four minutes, and when the reader comes back to the tab, for `desk_account.json` (else `market.json`). When its `generated` has changed, the board on screen is drawn again where it stands (`router.refresh`), the others when they are next
shown, and an open view of the paper accounts keeps its place and tab. It waits while a finger moves, a key is pressed, something is typed or selected, and does nothing in a hidden tab. Other open views keep their figures until they are opened again.
