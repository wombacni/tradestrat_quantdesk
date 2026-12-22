# Inventory: Paper (stage 4: paper book block and book pages)

This is the check list for "Nothing is dropped" (`docs/REDESIGN.md`) for stage 4. It covers what is shown today in the
paper book block on `#/strategies` and on the book page `#/paper/<id>`. It also answers row H15 of
`inventory-research.md` (the paper book block, `#paper-slot`), which stage 3 left to this stage. Walk it row by row.

**How to read it**

- Data paths: `d.` = `site/data/paper.json` (schema in `docs/DASHBOARD.md`, "Paper book"); `b.` = one entry of
  `d.books[]`; `al.` = `b.alpaca`; `a.` = `d.account`; `sf.` = `b.implementation_shortfall`; `sg.` = `b.signals`.
- "Where today": line numbers in `site/assets/paper.js`.
- New places: "Board" = `#/paper` (tiles: Six rule sets, one tile per book, Model against account, Positions, Account,
  Money at work, Fills; above them the lead with the tag "Paper money", the headline and an (i) with today's explanation
  text). "Performance view", "Shortfall view", "Positions view", "Fills view" = `#/paper/performance`,
  `#/paper/shortfall`, `#/paper/positions`, `#/paper/fills` (one view with four tabs). "Book view" = `#/paper/<id>`.
  "Desk tile" = the tile "Paper book" on `#/`. "Search" = the search in the brand menu.
- Figures, formats, sorting rules and wording stay as today. Explanations go behind an (i), word for word; they are
  quoted here by their first words. A missing figure is a dash. Markers stay visible.
- The shared words and formulas are in `site/next/assets/paper-data.js`.

**Totals**

| Group | Rows |
|---|---|
| P Paper book block on `#/strategies` | 16 |
| N Net account | 10 |
| B Book page: head and frame | 13 |
| K Key figures | 9 |
| C NAV chart | 8 |
| H Holdings | 7 |
| S Today's signals | 17 |
| F Fills | 13 |
| L Momentum leaders | 8 |
| O Notes | 3 |
| X In `paper.json`, not shown today | 27 |
| **Total** | **131** |

## P. Paper book block on `#/strategies`

| # | Item as labelled | Where today | paper.json field | New place |
|---|---|---|---|---|
| P1 | Heading "Paper book" | paper.js 70 | none | Board title "Paper"; Desk tile "Paper book" |
| P2 | Chip "Paper · no real money" | paper.js 70 | none | Tag "Paper money" (new wording; the old words stay on the Book view) on the Board lead, every paper view, the Book view and the Desk tile |
| P3 | (i) head: "Paper trading: simulated and paper-account results only, no real money." | paper.js 7, 71 | none | Board lead (i) |
| P4 | (i) line "Starts <date>" or "Started <date>", with ", first close pending" while no book has a close | paper.js 14, 71 | `d.start`, `b.model.nav` | Board lead (i) |
| P5 | (i) text "Six frozen research results are run forward from..." with the start date and "(generation N)" | paper.js 71 | `d.start`, `d.generation` | Board lead (i) |
| P6 | Status "First close pending" (no book has a row) | paper.js 68, 70 | `b.model.nav` | Board headline, said once; Desk tile |
| P7 | Status "as of <date>" | paper.js 70 | `d.asof` | Board lead; Book view head |
| P8 | Block is absent when there is no `paper.json` or no books | paper.js 67 | `d.books` | Board: "The paper book is not in this build."; Desk tile says the same or is quiet |
| P9 | One row per book, in file order | paper.js 72 | `d.books[]` | Board: one tile per book; Performance view |
| P10 | Book name, shortened | paper.js 8, 40 | `b.name` | Book tile (full or short name), Performance view; charts use a short label |
| P11 | "vs <benchmark>" | paper.js 40 | `b.benchmark` | Book tile, Performance view |
| P12 | Figure "Model" (signed, 2 decimals, up or down colour, dash; only once the book has a row) | paper.js 39, 41 | `b.return_since_start.model` | Book tile; Six rule sets tile; Performance view |
| P13 | Figure "Alpaca" (same format) | paper.js 39, 41 | `b.return_since_start.alpaca` | Model against account tile; Performance view; Book view |
| P14 | Figure "<benchmark>" (same format) | paper.js 39, 41 | `b.return_since_start.benchmark` | Book tile; Performance view |
| P15 | Status pill "v<version> · active" or "v<version> · awaiting approval" | paper.js 11, 42 | `b.version`, `b.approval` | Book tile, Performance view, Book view head |
| P16 | Tap on a row opens the book page | paper.js 40 | `b.id` | Book tile, rows of the views and Search open `#/paper/<id>` |

## N. Net account (closed section under the book rows)

| # | Item as labelled | Where today | paper.json field | New place |
|---|---|---|---|---|
| N1 | Section "Net account"; hidden when there are no net positions, nothing crossed and nothing unallocated | paper.js 47 to 55, 61 | `a.net`, `a.crossing_last_run`, `a.unallocated` | Positions tile and Positions view, with an empty state |
| N2 | Marker "· N unallocated" (down colour) on the closed section | paper.js 61 | `a.unallocated[]` | Positions tile, visible without opening; Positions view |
| N3 | "Share of the whole account; N names after netting." | paper.js 56 | `a.net[]` | Positions view (count also on the Positions tile) |
| N4 | Overlap chips: symbol and total share (1 decimal), first 12 by total | paper.js 50, 51, 57 | `a.overlap[].symbol`, `.total` | Positions view, all names in one table, overlap names tagged |
| N5 | Chip explanation "<symbol>, split by book" with book id and share per line | paper.js 50 | `a.overlap[].books` | Positions view, behind a tap on the row's split, with the short book names |
| N6 | "Overlap: N names are held by several books (tap or hover for...); one net order per name is sent." N is the number of chips shown | paper.js 57 | `a.overlap` | Positions view |
| N7 | "No name is wanted by more than one book." (positions but no overlap) | paper.js 57 | `a.overlap`, `a.net` | Positions view |
| N8 | "<symbol> N sh ... crossed between books at the last close without a market order." | paper.js 52, 58 | `a.crossing_last_run[].symbol`, `.crossed` > 0 | Positions view |
| N9 | "Unallocated (broker minus books): <symbol> +/-qty." in bold, down colour | paper.js 59 | `a.unallocated[].symbol`, `.qty` | Positions view |
| N10 | "Ledger as of <date>." | paper.js 60 | `a.ledger_asof` | Positions view |

## B. Book page: head and frame

| # | Item as labelled | Where today | paper.json field | New place |
|---|---|---|---|---|
| B1 | Crumb "Strategies / Paper book" | paper.js 112 | none | Book view head with the way back to the Board |
| B2 | Heading: full book name | paper.js 113 | `b.name` | Book view head |
| B3 | Pill "Paper · no real money" with explanation "Paper trading" (the NOTE sentence) | paper.js 114 | none | Book view, same words, explanation behind a tap; besides the tag "Paper money" in the head |
| B4 | Pill "vs <benchmark>" | paper.js 114 | `b.benchmark` | Book view head |
| B5 | Status pill "v1 · active" or "v1 · awaiting approval" | paper.js 11, 114 | `b.version`, `b.approval` | Book view head |
| B6 | Explanation "Awaiting approval: this version is recorded as a model shadow..." on the pill | paper.js 10, 114 | `b.approval` | Book view, behind a tap on the status |
| B7 | Pill "running" or "first close pending" | paper.js 114 | `b.status` | Book view head; Board headline covers the all-waiting case |
| B8 | "Starts <date>" or "Started <date>" | paper.js 14, 115 | `b.start`, else `d.start` | Book view head |
| B9 | "N close(s)" (only with rows) | paper.js 90, 115 | `b.model.nav` length | Book view head |
| B10 | "as of <date>" (only with rows) | paper.js 115 | `d.asof` | Book view head |
| B11 | Link "Research record" | paper.js 115 | `b.record` | Book view link to `#/research/s/<record>` |
| B12 | Unknown book: "No book called this in the paper book. It is written by `python -m quantdesk.paper build`." | paper.js 79, 80 | `d.books[].id` | Book view, missing state, same words |
| B13 | No data: "The paper book is not in this build. It is written by..." | paper.js 79, 80 | no file | Book view and Board, missing state |

## K. Key figures ("Return since start")

| # | Item as labelled | Where today | paper.json field | New place |
|---|---|---|---|---|
| K1 | "Model", signed 2 decimals, line "rules applied at each close" | paper.js 85 | `b.return_since_start.model` | Book view figures; Performance view |
| K2 | Explanation "The strategy's rules applied exactly at each daily close..." | paper.js 85 | none | Book view (i); Performance view (i) |
| K3 | "Alpaca paper", line "market-on-close orders" or "no fills yet" | paper.js 86 | `b.return_since_start.alpaca`, `b.alpaca` | Book view figures; Performance view; Account tile context |
| K4 | Explanation "The same signals sent as market-on-close orders to an Alpaca paper account..." | paper.js 86 | none | Book view (i); Shortfall view (i) |
| K5 | "<benchmark>", line "the yardstick" | paper.js 87 | `b.return_since_start.benchmark` | Book view figures; Performance view |
| K6 | Explanation "Simply holding <benchmark> over the same days." | paper.js 87 | `b.benchmark` | Book view (i) |
| K7 | "Shortfall", signed 2 decimals, dash without a value | paper.js 88 | `sf.cumulative` | Book view figures; Model against account tile; Shortfall view |
| K8 | Line "avg fill N.N bp", else "Alpaca minus model" | paper.js 88 | `sf.avg_slippage_bp` | Book view figures; Shortfall view |
| K9 | Explanation "Implementation shortfall: the Alpaca book minus the model book..." with "Measured since <date>." | paper.js 88 | `sf.since` | Book view (i); Model against account and Shortfall view (i) |

## C. NAV chart ("NAV since start")

| # | Item as labelled | Where today | paper.json field | New place |
|---|---|---|---|---|
| C1 | Card "NAV since start", meta "model, Alpaca paper, <benchmark>"; not shown before the first row | paper.js 97, 98, 118 | `b.model.nav` | Book view chart |
| C2 | Line "Model" (percent since start, series colour 1) | paper.js 130 to 137 | `b.model.nav[].date`, `.nav` | Book view chart; Six rule sets tile and Performance view (all books) |
| C3 | Line "Alpaca paper" (only with an account, colour 2) | paper.js 131, 138 | `al.nav[]` | Book view chart |
| C4 | Line "<benchmark>" (only with data, colour 8) | paper.js 131, 139 | `b.benchmark_nav[]` | Book view chart; book tile line |
| C5 | Days are the union of all three; a missing day is a gap | paper.js 132 | the three series | Book view chart, Performance view |
| C6 | Zero line, percent axis with 1 decimal, crosshair readout | paper.js 136 | none | Book view chart and Performance view |
| C7 | "The chart appears after the second close." | paper.js 134 | `b.model.nav` length | Book view; Board and Performance view with one close |
| C8 | (i) "The Alpaca line starts with its first fill." (only without an account) | paper.js 100, 118 | `b.alpaca` | Book view chart (i) |

## H. Holdings

| # | Item as labelled | Where today | paper.json field | New place |
|---|---|---|---|---|
| H1 | Card "Holdings", meta "share of this book"; shown with rows or any holding | paper.js 98, 120 | `b.model.holdings`, `al.holdings` | Book view |
| H2 | Column "Symbol" | paper.js 144 | `.symbol` | Book view table |
| H3 | Column "Model" (1 decimal, dash) | paper.js 94, 144 | `b.model.holdings[].weight` | Book view table |
| H4 | Column "Alpaca" (1 decimal, dash) | paper.js 95, 144 | `al.holdings[].weight` | Book view table |
| H5 | Column "Shares" (thousands, dash) | paper.js 95, 144 | `al.holdings[].qty` | Book view table |
| H6 | Union of model and account symbols, sorted by model weight, largest first | paper.js 93 to 95, 144 | both | Book view table, same order |
| H7 | "No positions: the book is in cash." | paper.js 145 | both empty | Book view |

## S. Today's signals

| # | Item as labelled | Where today | paper.json field | New place |
|---|---|---|---|---|
| S1 | Card "Today's signals", meta "after the last close"; shown with rows, signals, signal source or sub-sleeves | paper.js 98, 121 | `sg`, `b.signal_source`, `b.sub_sleeves` | Book view |
| S2 | Line, core book: "Month end: weights reset." or "Weights drift." and "Inverse-volatility mix: <component share>, ..." or "building history" | paper.js 20 to 22 | `sg.weights[]`, `sg.rebalance_today` | Book view |
| S3 | Line, momentum books on a rebalance day: "Rebalance today. Target: <symbols or cash>." | paper.js 24 to 26 | `sg.target[]`, `sg.rebalance_today` | Book view |
| S4 | Line, momentum books otherwise: "No trade today. Next rebalance about <date or at month end>." | paper.js 26 | `sg.next_rebalance` | Book view |
| S5 | Line, reversal without snapshot: "No 15:38 ET snapshot for the last close: no decision, holdings unchanged." | paper.js 29 | `sg.source` = `none` | Book view |
| S6 | Line, reversal: "Long <symbols>." or "Flat." plus "New entry signal: ..." or "No new entry signal." | paper.js 30, 31 | `sg.signals[].weight`, `.entry` | Book view |
| S7 | Line "No signal information yet." | paper.js 33 | `sg` null | Book view |
| S8 | Column "ETF" | paper.js 150 | `sg.signals[].symbol` | Book view table |
| S9 | Column "IBS" (2 decimals, dash) | paper.js 150 | `sg.signals[].ibs` | Book view table |
| S10 | Column "Rule says": "buy (IBS below the entry level)" (marked), "hold" or "flat" | paper.js 150 | `sg.signals[].entry`, `.hold` | Book view table |
| S11 | Target table: "Target symbol", "Weight" (0 decimals) | paper.js 151 | `sg.target[].symbol`, `.weight` | Book view |
| S12 | Table "Sub-sleeve" | paper.js 152 | `b.sub_sleeves[].component` | Book view (core book) |
| S13 | Column "Share of the book" (1 decimal) | paper.js 152 | `b.sub_sleeves[].weight` | Book view (core book) |
| S14 | (i) "IBS = where the 15:38 ET price sits in the day's range so far..." (reversal) | paper.js 102 | `sg.signals` | Book view (i) |
| S15 | (i) "The core book holds each component as its own sub-sleeve..." | paper.js 103 | `b.sub_sleeves` | Book view (i) |
| S16 | (i) "Reversal signals come from the <time> snapshot (<FEED>), not the official close.", plus "N day(s) had no snapshot; the reversal holding was left unchanged." | paper.js 15, 104 | `b.signal_source.time`, `.feed`, `.days_without` | Book view (i) |
| S17 | (i) "Awaiting approval: ..." inside the signals explanation | paper.js 105 | `b.approval` | Book view (i) |

## F. Fills

| # | Item as labelled | Where today | paper.json field | New place |
|---|---|---|---|---|
| F1 | Card "Fills", meta "booked to this book"; shown with rows or any fill | paper.js 98, 123 | `al.fills` | Book view; Fills tile and Fills view (all books) |
| F2 | Column "Date" (short) | paper.js 156 | `al.fills[].date` | Book view, Fills view |
| F3 | Column "Symbol" | paper.js 156 | `.symbol` | Book view, Fills view |
| F4 | Column "Side" | paper.js 156 | `.side` | Book view, Fills view |
| F5 | Column "Qty" (thousands) | paper.js 156 | `.qty` | Book view, Fills view |
| F6 | Column "How": "crossed at the close" or "market order" | paper.js 156 | `.kind` | Book view, Fills view |
| F7 | Column "Slippage": "N.N bp", dash | paper.js 156 | `.slippage_bp` | Book view, Fills view |
| F8 | Newest first | paper.js 92 | order of `al.fills` | Book view, Fills view (by day across books) |
| F9 | First 10 rows, then "Show all N" / "Show fewer" | paper.js 156 | count | Book view, Fills view |
| F10 | "No fills yet." | paper.js 157 | `al` null or `al.fills` empty | Book view; Fills tile and view |
| F11 | (i) "Slippage is positive when the fill was worse than the official close..." (only with fills) | paper.js 107 | none | Book view (i); Fills view (i) |
| F12 | (i) second half "Shares that this book swapped with another book on the same day cross inside the ledger..." | paper.js 107 | `.kind` = `cross` | Book view (i); Fills view (i) |
| F13 | Horizontal scroll of the table on a phone, page does not scroll sideways | paper.js 156 | none | Book view, Fills view |

## L. Momentum leaders

| # | Item as labelled | Where today | paper.json field | New place |
|---|---|---|---|---|
| L1 | Card "Momentum leaders", meta "top N by the book's momentum score"; only when there are leaders | paper.js 124 | `b.leaders[]` | Book view |
| L2 | Column "#" | paper.js 160 | `.rank` | Book view |
| L3 | Column "Symbol" | paper.js 160 | `.symbol` | Book view |
| L4 | Column "Momentum score" (signed, 0 decimals, colour) | paper.js 160 | `.score`, else `.score_6_1` | Book view |
| L5 | Column "Near 52-week high": bar and percent (0 decimals, dash) | paper.js 160 | `.high_52w` | Book view |
| L6 | Column "In the book": pill "held" | paper.js 160 | `.in_book` | Book view |
| L7 | Held rows are tinted | paper.js 160 | `.in_book` | Book view |
| L8 | (i) "At each month-end rebalance the strategy buys the best-ranked names by its score..." | paper.js 108 | none | Book view (i) |

## O. Notes

| # | Item as labelled | Where today | paper.json field | New place |
|---|---|---|---|---|
| O1 | Card "Notes", one closed section per note, full text inside | paper.js 125 | `d.notes[]` | Book view |
| O2 | Section label: words before ":" or "=" in the note, else "One shared account", else "Note N" | paper.js 109 | `d.notes[]` | Book view |
| O3 | No notes, no card | paper.js 125 | `d.notes` empty | Book view |

## X. In `paper.json`, not shown today

A new place is named only where the new board uses the field. Everything else is "not shown today, unchanged".

| # | Item | Where today | paper.json field | New place |
|---|---|---|---|---|
| X1 | Account value | not shown | `a.equity` | Board: Account tile |
| X2 | Account value at the start | not shown | `a.initial_equity` (absent without a ledger) | Board: Account tile |
| X3 | Account return (not a file field, computed as equity over initial minus 1) | not shown | from X1 and X2 | Board: Account tile |
| X4 | Share of the account per book | not shown | `b.sleeve` | Board before the first close (Account tile, book tiles); Book view facts before the first close |
| X5 | Price of a booking | not shown | `al.fills[].fill_price` | Fills view, column "Fill price" |
| X6 | Fill time and reference close (always null in the file) | not shown | `al.fills[].fill_time`, `.ref_close` | not shown today, unchanged |
| X7 | Shares per symbol in the ledger, split by book | not shown | `a.positions[].symbol`, `.qty`, `.books` | Positions view, column "Shares" (total per symbol; the split by book is that of X10) |
| X8 | Value of the unallocated shares | not shown | `a.unallocated_value` | Positions view, unallocated block |
| X9 | Buy, sell and net shares of a crossed name, and its day | not shown | `a.crossing_last_run[].buy`, `.sell`, `.net`, `.date` | Positions view, table "Crossed orders" (the day is not shown) |
| X10 | Net names with total and split (only their count and the overlap names are shown) | not shown | `a.net[].total`, `.books` | Positions tile; Positions view, columns "Share of account" and "Books" |
| X11 | Approval counts | not shown | `d.approval.approved_books`, `.books` | Board before the first close, Account tile |
| X12 | Who approved and when | not shown | `b.approved_at`, `.approved_by` | not shown today, unchanged |
| X13 | Config hash | not shown | `b.hash` | not shown today, unchanged |
| X14 | Book type | not shown | `b.type` | Board before the first close, book tiles (kind in words) |
| X15 | Model trades | not shown | `b.model.trades[]` | not shown today, unchanged |
| X16 | Research cost assumption (the notes say it in words) | not shown | `b.model.cost_bps` | Board before the first close on a laptop; Book view facts before the first close |
| X17 | Daily returns in the NAV series | not shown | `b.model.nav[].ret`, `al.nav[].ret` | not shown today, unchanged |
| X18 | Book and account value in USD | not shown | `al.sleeve_equity`, `al.account_equity` | not shown today, unchanged |
| X19 | First account day | not shown | `b.alpaca_start` | not shown today, unchanged |
| X20 | Shortfall day by day | not shown | `sf.series[]` | Shortfall view and tile use its last entry (model and account over common days) |
| X21 | Slippage per trade | not shown | `sf.per_trade[]` | not shown today, unchanged |
| X22 | Number of fills behind the average slippage | not shown | `sf.n_fills_with_reference` | Shortfall view, column "Fills with a reference"; Fills view |
| X23 | Size of the ranked universe | not shown | `sg.universe_size` | not shown today, unchanged |
| X24 | Build time and file version | not shown | `d.generated`, `d.version` | not shown today, unchanged |
| X25 | Source of the member list | not shown | `d.members_source` | not shown today, unchanged |
| X26 | Data feeds (the signal explanation names the intraday one per book) | not shown | `d.alpaca_feed` | not shown today, unchanged |
| X27 | Generation 1 results | not shown | `d.archive.generation`, `.note`, `.books[]` | not shown today, unchanged |
