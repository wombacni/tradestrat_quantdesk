# Redesign: the Bento desk

Owner's decision of 22 Dec 2026: of four mock-ups (`design/alt-1-briefing.html` to `design/alt-4-atlas.html`)
the Bento variant (`design/alt-3-bento.html`) is the direction for the site. This file is the plan: what goes
where, the rules of the design, and the order of work. It is the record of these decisions and the reference for
anyone who continues the work. The new design is live at the root since 22 Dec 2026 and described in
`docs/DASHBOARD.md`; the previous one is in git (see "Safety net"). State of the work: see "Stages".

## Goals

1. Everything the site holds is reachable from four boards, and each board can be read at a glance.
2. Less text: a tile is a small instrument (a title, a figure or chart), never a paragraph. Explanations,
   caveats and method texts open on a tap, as today.
3. Phone first (iPhone 15 Pro, 393 x 852), laptop second, both finished.
4. No change to data, figures, verdicts or caveats. The research honesty rules of `docs/DASHBOARD.md` apply
   unchanged: weak results are shown; "paper money", "synthetic", "in sample", "superseded", "not tradable"
   stay visible as small tags.

## Nothing is dropped (owner's request: every metric that is calculated stays)

The redesign changes where things are shown, not what is shown. Every figure, column, chart and marker of the
current site has a place in the new one: on a tile, or in the full view the tile opens. Fewer things are open
at once; none is removed.

- Before a stage is built, an inventory of the current pages of that area is written to
  `docs/redesign/inventory-<area>.md`: one row per figure, column, chart, marker and explanation, with the
  data field it comes from and where it lives in the new design (tile, full view, tab, or behind which tap).
- A stage is done only when every row of its inventory is found in the new site. The reviewer checks the
  list row by row, not by impression.
- Two things come back that the first redesign took off the overview: the market signals (`notes` in
  `market.json`: sector flows, unusual spread moves, VIX curve, correlation, volume) and the backdrop readings
  (`regime`: typical S&P 500 day, VIX and its 1-year percentile, how closely sectors move together, share above
  the 50-day average). They become small tiles on the Markets board ("Signals", "Backdrop"), with the list and
  the gauges in their full views.

## Safety net (owner's decisions of 22 Dec 2026)

- The previous design is kept in git only: tag `site-design-2026-12-22`. The owner decided against a switch in
  the site and against a `site/classic/` copy ("das sollte einfach nur im git gespeichert sein"). Going back
  means restoring `site/` from that tag.
- While it was being built, the new site lived beside the previous one in `site/next/`, with its own
  `index.html` and `assets/`, reading the same `site/data/`, and could be opened on the live address under
  `/next/` as each stage landed. Since the switch `/next/` only forwards to the root.
- `site/next/` was self-contained: it imported nothing from `site/assets/`. A module it needed was copied and
  then changed there, so work on the new site could not break the previous one, and the reverse.
- The new design went live at the root once stages 1 to 4 were complete, without a further go-ahead
  (owner: "Bitte übernehme es auch dann direkt für Live"). His feedback comes afterwards and is worked in then.

## What goes where

Four boards. Phone: a switch at the bottom, in thumb reach. Laptop: the same switch at the top.

| Board | Question it answers | Address |
|---|---|---|
| Desk | What matters today, across everything? | `#/` |
| Markets | What are markets doing, and what is unusual? | `#/markets` |
| Research | Which strategies were tested, and how did they do? | `#/research` |
| Paper | How are the six paper books doing against their benchmarks? | `#/paper` |

A tile opens in place into its **full view** (full screen on the phone, a large centred panel on the laptop).
The full view is where today's detail pages live. Every full view has its own address, so links, Back and
reload work.

### Desk

| Tile | Size | Opens |
|---|---|---|
| Headline of the day (sentence from `lead.js`) | text above the grid | the market it names |
| S&P 500, Nasdaq 100, Dow, Russell 2000, VIX, US 10Y: last, 1-day change, sparkline, dot against a normal day | 6 small (one snapping row on the phone) | that market |
| Nasdaq 100, expected range (close, 20-day average, ±1σ, ±2σ, cone for the next month) | large | Nasdaq 100 |
| Biggest move against a normal day | medium | that market |
| Rotation (four quadrants, eleven dots) | medium | Rotation |
| Exchanges (dotted globe, open and closed) | medium | trading hours |
| Paper book (six lines, or "first close pending") | large | Paper board |
| Closest to passing (strategies by credibility with their Sharpe ranges; "none proven") | medium | Research board |
| Test results (one segmented bar: passed, not proven, no edge, trails benchmark, loses) | wide | Research board, filtered |

### Markets

| Tile | Opens (full view) | Replaces today's |
|---|---|---|
| Against a normal day: every market ranked | market list with the tabs Top moves, Equities, Commodities, Rates, FX | Overview table |
| Nasdaq 100, expected range | **Market**: price with ranges, each day against a normal day, normal daily move over time (linked crosshair), figures, volatility by horizon | Volatility detail |
| Market tiles (commodities, FX, other indices) | Market | Overview tiles and "Selected" |
| Sectors today (eleven bars against the S&P 500) | **Sectors**: sector list with stocks, then a sector, then a stock | Sectors & stocks, sector and stock pages |
| Rotation | **Rotation**: map, flows, today against the S&P 500, risk appetite | Rotation page |
| Unusual stocks | Sectors, outliers first | Outliers |
| Volatility (each asset in its 1-year range) | all assets, then Market | "All assets" list |
| Trading hours | exchange list | header exchange button |
| Signals (how many statistics crossed a threshold today) | the list of signals with their detail | "What stands out" (removed 22 Dec, back as a tile) |
| Backdrop (S&P 500 volatility level, VIX in its year, sectors moving together, share above the 50-day average) | the four readings as gauges on their 1-year range | "Backdrop" (removed 22 Dec, back as a tile) |

### Research

| Tile | Opens (full view) | Replaces today's |
|---|---|---|
| Test results | leaderboard filtered by result | "Test results" |
| Pipeline (Idea, Research, Candidate, Paper, Live; retired) | leaderboard filtered by stage | "Research pipeline" |
| Strategies by credibility (name, Sharpe range, figure) | **Leaderboard**: the full table with filters and sorting | Leaderboard |
| Closest to passing (which checks the best record misses) | that **Strategy** | headline paragraph |
| Return and risk | the map, full size | Risk and return |
| Audit (improve, hold, retire) | leaderboard filtered by audit | audit filter |
| Log (59 entries, as bars over time) | **Log**: results over time, then site changes | Research log, History page |
| New ideas, December 2026 | the thirteen ideas | New ideas |
| Correlation | the matrix | Correlation |

**Strategy** full view: head with test result, audit chip, stage; key figures; tabs Overview, Returns, Risk,
Robustness, History, Method, with today's content.

### Paper

| Tile | Opens (full view) | Replaces today's |
|---|---|---|
| Six rule sets (one chart, six lines against zero) | the chart, full size | paper book block |
| One tile per book (line against its benchmark, return) | **Book**: NAV, holdings, signals, fills, notes | `#/paper/<id>` |
| Model against account (shortfall per book) | the same, with the explanation | shortfall |
| Positions (net account) | net account, crossed orders, unallocated | net account |
| Account, money at work, fills | the fills table | |

Before the first close the board says "First close pending" once and shows the books without figures.

### Everywhere

- Brand menu (top left): search ("Find"), theme, data sources and data quality, site changes.
- Search finds markets, sectors, stocks, strategies and books and opens the full view.
- The explanation sheet and popover, "More", "Show all" and the closed sections work as today.

### Old addresses

Every address of the current site keeps working in the new one and opens the matching board and full view:
`#/m/vol/<ticker>`, `#/m/sectors`, `#/m/sector/<id>`, `#/m/stock/<t>`, `#/m/rotation`, `#/strategies`,
`#/s/<id>/<tab>`, `#/paper/<id>`, `#/history`.

## Rules of the tile system

- One question per tile. Title of at most three words, at most one emphasised figure, no sentences.
- Sizes on the laptop's 12-column grid (row unit 168 px, gap 12 px): small 2x1, wide 6x1, medium 3x2, large
  6x2. Tiles of one row have equal height; a board has no holes. Phone: 2 columns; wide and large tiles span
  both; the six index tiles are one snapping row.
- Depth by surface tone, not borders or shadows. Radius 20 px for tiles, 14 px inside. Neutral dark first,
  light theme kept. The accent (`--note`) marks what is unusual (2× a normal day or more), and every board has exactly one filled tile: its criterion tile when the criterion fires, otherwise its most important tile (owner, 22 Dec 2026).
  Desk: biggest move at 2× or more, else Nasdaq 100 (index row). Markets: signals when there is one, else against a
  normal day. Research: test results when a strategy has passed, else closest to passing. Paper: account.
- A board is at most about two screens on the laptop and five on the phone.
- A tile grows from its own place into its full view and shrinks back to it. Esc, the close button, Back and
  a pull on the header close it. The page behind does not scroll. No animation under reduced motion.
- Touch targets at least 44 px, safe areas respected, no horizontal page scroll from 320 px.

## Stages

Each stage is merged on its own and can be opened under `/next/` on the live site. The current site is not
touched before stage 5, which follows stage 4 directly. Each of stages 1 to 4 starts with its inventory (see "Nothing is dropped") and ends
with the row-by-row check against it.

| Stage | Content | Done when |
|---|---|---|
| 0 | Tag the current design; commit the mock-ups and this plan | tag pushed, files in the repository |
| 1 | `site/next/`: tokens, shell (board switch, brand menu, search, theme), tile grid and tile kit, full view with its transition and addresses, explanation sheet; **Desk** with live data; **Market** full view | Desk and Market work on phone and laptop with real data; the Pages workflow stamps `site/next/` |
| 2 | **Markets** board and its full views (market list, Sectors with sector and stock, Rotation, volatility, trading hours) | every Markets content of the current site is reachable in the new one |
| 3 | **Research** board, Leaderboard, Strategy (all tabs and record shapes), Log, new ideas, correlation | the same for Strategies and History |
| 4 | **Paper** board and Book | the same for the paper book, before and after the first close |
| 5 | The switch: the new site moves from `site/next/` to the root (`site/index.html`, `site/assets/`), the old front end is removed from the tree (it stays in the tag), `/next/` forwards to the root, old addresses are checked once more; the Pages workflow and `scripts/stamp_assets.py` call go back to one folder; the site tests run against the new modules; `docs/DASHBOARD.md` is rewritten for the new design | every address of the old site opens the matching view at the root; tests and the Pages build are green; the live site is checked on phone and laptop sizes |

**Stages 1 to 5 are done** (22 Dec 2026). Still open:

- the owner's feedback, to be worked in;
- a check of the Paper board and the books on live data after the second close, when the lines appear (the state
  after the first close, 22 Dec 2026, has its own drawing: see `docs/DASHBOARD.md`, "Paper book");
- a pass on a real iPhone.

## Not part of this

Python, data files and their contracts, strategy logic, new figures, new dependencies, a build step.
