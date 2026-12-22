# Inventory: Research (stage 3: Strategies, strategy pages, History)

This is the check list for "Nothing is dropped" (`docs/REDESIGN.md`) for stage 3. It covers what is shown today on
`#/strategies` (without the paper book), `#/s/<id>` (every tab and every record shape) and `#/history`. Walk it row by row.

**How to read it**

- Data paths: `lab.` = `site/data/lab.json`; `s.` = an entry of `lab.strategies[]`; `t.` = `site/data/lab/<id>.json`
  (`info`, `curves`, `tables` and so on are its keys); `P.` = `t.periods[<chosen period>]`; `d.` =
  `site/data/strategies/<id>.json`; `x.` = `d.extras`; `man.` = `site/data/manifest.json`; `PROG.` =
  `programme-2026-12.js`; `NOTES` = `strategy-notes.js`.
- "Where today": lab = `lab.js`, kit = `lab-kit.js`, tear = `tearsheet.js`, app = `app.js`, prog =
  `programme-2026-12.js`, notes = `strategy-notes.js`, charts = `charts.js`, with line numbers (all in `site/assets/`).
- New places: "Board" = `#/research`, "Leaderboard" = `#/research/list[/<dim>[/<value>]]`, "Strategy view" =
  `#/research/s/<id>[/<tab>[/<sub>]]`, "Log view" = `#/research/log[/results|entries|builds|changes]`, "Map view" =
  `#/research/map`, "Correlation view" = `#/research/correlation`, "Ideas view" = `#/research/ideas`.
- Figures, formats, sorting rules and wording stay as today. Explanations go behind an (i), word for word; they are
  quoted here by their first words. A missing figure is a dash. Markers stay visible.
- Counts of records are those of the local data of 22 Dec 2026.

**Totals**

| Group | Rows |
|---|---|
| H Headline and facts | 15 |
| L Leaderboard | 35 |
| F Filters and sorting | 18 |
| M Return and risk map | 14 |
| C Correlation | 12 |
| P Pipeline, test results, audit | 10 |
| G Research log | 14 |
| N New ideas, December 2026 | 15 |
| T Strategy view: head, banners, key figures | 45 |
| TO Tab Overview | 38 |
| TR Tab Returns | 16 |
| TK Tab Risk | 28 |
| TB Tab Robustness | 36 |
| TT Tab Trades | 19 |
| TH Tab History | 11 |
| TM Tab Method | 16 |
| V Live build (tab Live build and the page of a strategy without a record) | 113 |
| Y History page (log view) and live growth | 22 |
| E Record shapes | 15 |
| All | 492 |

## H. Headline and facts

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| H1 | Headline sentence "<n> strategies tested after costs, none has passed." | lab 66-70, 208 | count of `lab.strategies[]` without `variant_of`; `.verdict` | Board: sentence above the grid; "Test results" tile shows "n passed" |
| H2 | Headline variant "<k> of <n> strategies meet every check on past data, after costs." | lab 70 | `.verdict == pass` | Same place, same words |
| H3 | Headline empty "No strategy has been tested on the large data set yet." | lab 69 | n = 0 | Board sentence |
| H4 | Lede "No strategy is proven." | lab 74 | fixed | Board: under the headline (clamp) or in the "Closest to passing" tile view; visible without a tap |
| H5 | Lede "Closest: <name>. <k> of <n> checks fall short: <checks>." | lab 71-77 | `s.audit.verdict != retire`, `tradable`, `sharpe_basis == excess` preferred; fewest failed checks (`checksOf`) | "Closest to passing" tile (name, k of n) and its failed checks; tap opens the strategy view |
| H6 | Lede variant "Closest: <name>. <verdict_text>" when no check fails | lab 77 | `s.verdict_text` | "Closest to passing" tile |
| H7 | Check texts "its <metric> is x (needs to be above 0)", "its gain over the unchanged strategy is within ...", "the lower end of its 95% range ...", "at double cost ...", "its deflated Sharpe ...", "its return beyond the market ...", "the later years do not confirm it", "it cannot be traded as tested", "its settings were chosen on the years shown" | kit 100-114 | `point`, `against_base.diff_lo`, `lo`, `double_cost`, `deflated_sharpe`, `alpha_t`, `holdout.point`, `tradable`, `selection` | "Closest to passing" tile: failed checks listed word for word (all of them behind one tap at most) |
| H8 | Lede "<n> VIX overlay tests on existing strategies are listed separately." | lab 78 | count with `variant_of` | Board lede or the leaderboard overlay toggle line |
| H9 | Facts line "Last run <date>" (or "About these results") | lab 83-94 | latest `s.run_date`, else latest `lab.log[].date` | Board head: small line with (i) |
| H10 | (i) "About these results": "about <n> settings tried, each research programme counted once" or "<n> trials, summed over the records" | lab 88-91 | `lab.trials_counted_once` (rounded to 10), else `lab.total_trials` | Same (i) |
| H11 | (i): "last research run <date>" | lab 92 | `s.run_date` | Same (i) |
| H12 | (i): "benchmarks SPY, QQQ" | lab 87, 93 | `s.benchmark_id` + reference points | Same (i) |
| H13 | Banner "Synthetic benchmark. SPY and QQQ prices are synthetic in this build ..." | lab 210 | `lab.benchmark_synthetic` | Visible on board, leaderboard, map and strategy views, without a tap |
| H14 | Empty "The research results of this build are not available. They are written by python -m quantdesk.pipeline ..." | lab 257 | no strategies | Board and every research view |
| H15 | Paper book block (`#paper-slot`) | lab 209, 261 | `data/paper.json` | Stage 4 (Paper board); not part of this inventory |

## L. Leaderboard

### Frame and columns

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| L1 | Pane title "Leaderboard" | lab 213-214 | none | View `#/research/list`, title |
| L2 | (i) "How to read this table": the list of all column explanations | lab 155-157 | COLS texts | (i) on the leaderboard head, all entries word for word |
| L3 | (i): two-judgments note "Test result: a fixed rule applied to the numbers. Audit: ..." | lab 157, kit 43 | text | Same (i) |
| L4 | (i): legend "result", "95% range", "zero = no edge", "Sharpe above the T-bill unless marked", "IR = information ratio against the benchmark" | lab 158 | text | Same (i), with the three marks |
| L5 | Count "<n> strategies" / "<n> records" / "<k> of <n>" | lab 277 | filtered rows | Leaderboard head |
| L6 | Column "Strategy": short name (part after the last "·") | lab 13, 136 | `s.name` | Sticky first column, a real link to the strategy view |
| L7 | Sub line family label · universe label (hidden on a phone today) | lab 136, kit 72-97 | `s.family`, `s.universe` | Under the name |
| L8 | Muted name for a retired record | lab 135 | `s.audit.verdict == retire` | Row style kept |
| L9 | (i) text of column "Strategy": "The strategy, with its family ..." | lab 18 | text | In the table (i) |
| L10 | Column "Test result": pill Passed / Not proven / No edge / Trails benchmark / Loses, colour dot | lab 137, kit 33, 69 | `s.verdict` | Column, same labels |
| L11 | Audit tag under it "Audit: improve/hold/retire"; tap: meaning, reason, "Audit dated <date>.", two judgments | lab 137, kit 48-54 | `s.audit.verdict/.reason/.date` | Same tag, same sheet, a button beside the row link |
| L12 | (i) "Test result": VEXPLAIN (five rules) and AUDIT meanings | lab 19 | kit 35-42 | In the table (i) |
| L13 | Column "Result": headline figure | lab 113-124 | `s.point` (IR signed with sign, Sharpe plain) | Column, headline figure |
| L14 | Marker "IR" tag with tip "Information ratio against <benchmark>" | lab 118 | `s.metric`, `s.benchmark_id` | Beside the figure |
| L15 | Sub line "in sample" | lab 120 | `s.in_sample` | Under the figure, always visible |
| L16 | Sub lines "vs unchanged" + signed difference (overlay tests) | lab 121 | `s.against_base.diff` | Under the figure |
| L17 | Sub line "total <x>" (total-return Sharpe of excess records) | lab 122 | `s.total_sharpe` | Under the figure |
| L18 | Sub line "total" (record without a figure above the T-bill) | lab 123 | `s.sharpe_basis != excess` | Under the figure |
| L19 | Not tradable: "–" + "not tradable" with tip `not_tradable_reason`; every other figure and the dot-range blank | lab 113-116, 128-129 | `s.tradable == false` | Same |
| L20 | Range graphic: dot = result, line = 95% range, tick = zero; aria "<metric> x, 95% range a to b"; one common axis | lab 53-63, 204 | `s.point`, `s.lo`, `s.hi`, `s.metric` | Column beside the figure, also on the phone |
| L21 | (i) "Result": "The headline figure of each record, after costs ..." | lab 20 | text | In the table (i) |
| L22 | Column "CAGR" (green/red) + (i) text | lab 21, 140 | `s.oos_cagr` | Column (scroll box) |
| L23 | Column "Excess" (signed, green/red) + (i) | lab 22, 141 | `s.oos_excess_cagr` | Column |
| L24 | Column "Max DD" + (i) | lab 23, 142 | `s.oos_max_drawdown` | Column |
| L25 | Column "At 2× cost" (signed, green/red) + (i) | lab 24, 143 | `s.double_cost` | Column |
| L26 | Column "Deflated", "<0.01" below 0.005, highlighted only when DSR >= 0.95 and alpha t >= 2 + (i) | lab 25, 144, kit 58 | `s.deflated_sharpe`, `s.alpha_t` | Column, same highlight rule |
| L27 | Column "Trials" + (i) | lab 26, 145 | `s.n_trials` | Column |
| L28 | Column "Growth": neutral sparkline, own scale + (i) | lab 27, 131, 146 | `s.spark_oos_growth` | Column (phone: scroll box) |
| L29 | "no curve" with tip "No daily file is published for this record" | lab 131 | `s.daily_file == false` | In the Growth column |
| L30 | Column "Changed": date + (i); tap the date: "Latest change" note | lab 28, 129-132, 147 | later of `s.last_change.date` and `s.run_date`; `s.last_change.note` | Column, note behind a tap |
| L31 | Row is a link to the strategy; tags and tips are separate buttons | lab 126-148 | `s.id` | Real link `#/research/s/<id>` |
| L32 | Caps: 10 rows (6 on a phone), "Show all N" / "Show fewer", state kept through sort and filter | lab 40, 133-135, 271-276 | none | Same with `more()`/`capCls()` |
| L33 | Narrow screens drop columns today (on a phone only name, verdicts, range and figure; CAGR, Excess, Max DD, At 2× cost, Deflated, Trials, Growth, Changed hidden by width) | lab 21-28 | fields above | All columns reachable at every width (scroll box, sticky first column) |
| L34 | Empty "No strategy matches these filters." + "Show all" (resets filters) | lab 273, 284 | none | Same |
| L35 | Section "Live config, not yet evaluated" with count; rows: name, "Not yet evaluated on the large data set", "–" | lab 258, app 62 | `man.strategies[]` whose id is not in `lab` (today `pairs_classic`) | Leaderboard, section under the table; links to `#/research/s/<id>` |

## F. Filters and sorting

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| F1 | Chips "All n" + one per test result present, with counts | lab 198-201, 217, 287 | `s.verdict` over the current pool | Leaderboard filter `result` (`#/research/list/result/<key>`) |
| F2 | Filter "All audit verdicts / Audit: improve, hold, retire" | lab 219, 295 | `s.audit.verdict` | Filter `audit` (`/list/audit/<key>`) |
| F3 | Choosing an audit verdict that only overlay tests carry turns the overlay tests on | lab 295 | `variant_of` | Same behaviour (also for a linked address) |
| F4 | Filter "All families" | lab 219, 293 | `famLabel(s.family)` | Filter family; choosing a family with only overlays turns them on |
| F5 | Filter "All universes" | lab 219, 294 | `uniLabel(s.universe)` | Filter universe |
| F6 | Phone: the pickers behind one "Filter" button, "Filter · n" when active | lab 218, 280-291 | none | Same or an equivalent sheet |
| F7 | Filter by stage (new in the plan; today only counts exist) | lab 405-408 | `s.stage` | Filter `stage` (`/list/stage/<key>`), reached from the Pipeline tile |
| F8 | Overlay tests hidden by default; button "Show n VIX overlay tests" / "Hide the n VIX overlay tests" | lab 99, 223, 268-269, 292 | `s.variant_of` | Leaderboard toggle; hiding them resets a family that only they have |
| F9 | Sort "Credibility" (default: order of the file) | lab 38, 104 | array order of `lab.strategies` | Sort picker |
| F10 | Sort "Result" | lab 34, 38 | `point` (blank last) | Sort picker and column head |
| F11 | Sort "CAGR" | lab 35 | `oos_cagr` | Same |
| F12 | Sort "Excess return" | lab 35 | `oos_excess_cagr` | Same |
| F13 | Sort "Max drawdown" | lab 35 | `oos_max_drawdown` (high to low = shallowest first) | Same |
| F14 | Sort "Deflated Sharpe" | lab 36 | `deflated_sharpe` | Same |
| F15 | Sort "Name" (A to Z) | lab 34, 39 | `name` | Same |
| F16 | Sort "Latest change" (newest first) | lab 32, 36 | `last_change.date`, `run_date` | Same |
| F17 | Column-head sorting: every column except Growth; also "At 2× cost", "Trials", "Test result" (verdict order) that are not in the picker; second tap reverses; arrow ↑/↓ | lab 30-39, 150-153, 278-303 | fields above, `double_cost`, `n_trials`, VORDER | Sticky head buttons; same first direction (name and verdict ascending, the rest descending); missing values always last |
| F18 | Filters and sorting are remembered while the page stays open | lab 15 | none | Module state; the address carries the filter from the board tiles |

## M. Return and risk map

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| M1 | Pane "Risk and return", meta "headline period" | lab 229-230 | none | View `#/research/map`; board tile "Return and risk" |
| M2 | (i) "Every strategy as a point over its headline period, after costs ..." | lab 231 | text | (i) on the map view, word for word |
| M3 | (i) notes: "SPY and QQQ over <from> to <to>." | lab 334-335 | `lab.risk_return.reference_period` | Same (i) |
| M4 | (i) note "n older records have no figure above the T-bill and are not plotted here." | lab 333-335 | `oos_sharpe_excess` null | Same (i), Sharpe mode |
| M5 | Tabs "Return vs volatility" / "Sharpe vs drawdown" | lab 232, 337-343 | none | Map view tabs |
| M6 | Points, mode 1: x annual volatility, y CAGR; axis labels "annual volatility →", "CAGR ↑" | lab 324, 330-331 | `lab.risk_return.points[].oos_vol_ann`, `.oos_cagr` | `pointsChart` |
| M7 | Points, mode 2: x max drawdown ("shallower →"), y Sharpe; label names the basis ("Sharpe above T-bill" or "Sharpe, total return") | lab 313-317, 331 | `.oos_max_drawdown`, `.oos_sharpe_excess` or `.oos_sharpe` (one basis for all) | Same, one basis rule |
| M8 | Reference points SPY and QQQ: hollow, unusual colour, larger, always named | lab 309, 323-325 | `points[].kind == reference` | Same |
| M9 | Strategy points: filled; hidden overlay tests and not tradable records not plotted | lab 309-310 | `variant_of`, `tradable` | Same pool as the leaderboard |
| M10 | Points dimmed when the leaderboard filters hide them | lab 308, 325 | filter state | Map view reads the leaderboard filters (or offers its own result/audit filter that dims) |
| M11 | Point names; on a phone only references and audit "improve" | lab 319-323 | `name`, `audit.verdict` | `pointsChart` labels, same rule |
| M12 | Tooltip: name, CAGR, Volatility, Sharpe, Max drawdown, Period (years) | lab 318 | `name`, `oos_cagr`, `oos_vol_ann`, sharpe, `oos_max_drawdown`, `start`, `end` | Tap a point: readout with all six |
| M13 | Tap again (or click) opens the strategy; references do not open | lab 326 | `id` | `onOpen` to `#/research/s/<id>` |
| M14 | Empty "No statistics to plot." | lab 328 | none | Map view and tile |

## C. Correlation

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| C1 | Pane "Correlation", meta "daily returns, headline period" | lab 235-236 | none | View `#/research/correlation`; board tile "Correlation" |
| C2 | (i) "How closely two strategies daily returns move together ..." incl. the minimum shared days | lab 237 | `lab.correlation.min_overlap_days` | (i) on the view, word for word |
| C3 | Sentence "Combining strategies that move differently smooths the ride: ... most alike pair ... least alike ..." | lab 364-374, 389 | `lab.correlation.matrix`, `.names` | Behind the same (i) as today (or clamped on the view) |
| C4 | Empty sentence "No pair of strategies has enough shared days to compare." | lab 374 | all null | Same |
| C5 | Note "n strategies publish no daily file ... so they have no row here." | lab 362, 383 | `s.daily_file == false` among non-overlay strategies | Same (i) |
| C6 | Matrix: rows numbered and named (cut at 26 chars), columns numbered; grouped by family, then credibility; overlay tests left out | lab 358-380 | `correlation.ids/.names/.matrix` | `heatTable` in a scroll box with sticky first column |
| C7 | Cell value ".37" (two decimals, no leading 0), "·" on the diagonal, blank below minimum days | lab 379 | `matrix` | Same |
| C8 | Cell colour: ink up to 38% for positive, accent up to 60% for negative | lab 375 | value | Same meaning |
| C9 | Row and column number opens the strategy name (tip) | lab 376-379 | names | Same |
| C10 | Readout "<a> and <b>: correlation x over n shared days." ; start text "Tap or hover a cell." | lab 381-399 | `correlation.overlap_days` | Readout above the matrix, tap, hover and keyboard |
| C11 | Phone: matrix behind "Show the matrix" / "Hide the matrix" (open 761-940 px) | lab 391-397 | none | Not needed in a full view that is opened by a tap; the tile is the tap |
| C12 | Empty "No correlation data in this build." / "Correlation needs at least two strategies." | lab 357, 360 | `correlation.ids` | View and tile |

## P. Pipeline, test results, audit

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| P1 | Pane "Research pipeline", "<n> strategies" | lab 242-243 | non-overlay count | Board tile "Pipeline" |
| P2 | (i) "A strategy moves right only after passing the checks of its stage. No stage before Live trades real money." | lab 244 | text | (i) on the tile or on the stage-filtered leaderboard, word for word |
| P3 | Stage rows Idea, Research, Candidate, Paper, Live, Retired with bar and count, zero stages shown | lab 405-408 | `s.stage` of strategies without `variant_of` (today 9 research, 22 retired; not `lab.stage_counts`, which counts overlays too) | "Pipeline" tile; each stage opens `#/research/list/stage/<key>` |
| P4 | Note "No stage information in this build." | lab 408 | all zero | Tile |
| P5 | Pane "Test results", "tap to filter" | lab 247-248 | none | Board tile "Test results" |
| P6 | Segmented bar, aria "Verdict distribution" | lab 410 | `s.verdict` counts (non-overlay) | "Test results" tile |
| P7 | Five rows: result pill, count, share in %; zero rows disabled | lab 411 | counts | Tile (bar with labels and counts); shares on the tile or the filtered view; zero results stay named |
| P8 | Tap a result: filters the leaderboard and scrolls there; second tap clears | lab 412-418 | verdict | Tile opens `#/research/list/result/<key>`; the filter can be cleared there |
| P9 | Audit counts improve / hold / retire (today only as filter and tags) | lab 219 | `s.audit.verdict` | Board tile "Audit" opening `#/research/list/audit/<key>`; meanings (kit 42) behind (i) |
| P10 | Board tile "Strategies" by credibility: name, range graphic, figure | lab 113-148 | `lab.strategies[]` in file order | Tile opens the leaderboard; markers (IR, in sample) kept on the tile |

## G. Research log

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| G1 | Pane "Research log", "<n> entries" | lab 254, 428 | `lab.log[]` | Board tile "Log"; view `#/research/log/entries` (tab "Research log") |
| G2 | (i) "One entry each time a strategy result is new or changed, newest first ..." | lab 255 | text | (i) on the tab |
| G3 | Entry date: day-month and year | lab 436 | `log.date` | Row |
| G4 | Entry name, link to the strategy (id when unknown) | lab 433, 437 | `log.id`, `s.name` | Row link |
| G5 | "More": the entry note in the explanation sheet | lab 434-437 | `log.note` | "More" on the row |
| G6 | Figure "before → after" (or single), IR signed | lab 431, 438 | `log.point`, previous entry of the same id, `log.metric` | Row |
| G7 | No arrow across a correction | lab 424-427 | `s.correction`, `s.run_date` | Same rule |
| G8 | Small line "info. ratio" / "Sharpe above T-bill" / "Sharpe, total return" (superseded entries never "above T-bill") | lab 432 | `log.metric`, `s.sharpe_basis` | Row |
| G9 | Small "· first" | lab 438 | first entry of the id | Row |
| G10 | Test result pill of the entry | lab 439 | `log.verdict` | Row |
| G11 | Tag "superseded" instead of the pill, muted row | lab 425, 436-439 | `log.date < s.run_date` with `s.correction` | Same, tag always visible |
| G12 | Cap 8 (5 on a phone), "Show all N" | lab 436, 442 | none | Same |
| G13 | Empty "Nothing recorded yet." | lab 429 | none | Tab and tile |
| G14 | "Log" tile: entries as bars over time (new in the plan) | design | `lab.log[].date` | Board tile; chart over time also on the log view |

## N. New ideas, December 2026

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| N1 | Pane title "New ideas, December 2026", "13 tested, none passed" | lab 178-179 | `PROGRAMME.length` | Board tile "New ideas"; view `#/research/ideas` |
| N2 | (i) "Rules and requirements were fixed before the first test ... Worth watching: ..." | lab 180 | text | (i) on the view, word for word |
| N3 | (i) paragraph "Four follow-up tests, 22 December. Technical rules, a chart pattern, stock pairs and ..." incl. "For the risk rules the figures show the change of the Sharpe ratio." | lab 181 | text | Same (i) |
| N4 | Column "Idea": name (13 rows) | lab 166-167 | `PROG.PROGRAMME[].name` | Table / row list, all 13, same order |
| N5 | Sub line: the idea in words | lab 166 | `.idea` | Under the name |
| N6 | Column "Sharpe before" | lab 163-167 | `.dev` | Column |
| N7 | Column "Sharpe later" | lab 167 | `.later` | Column |
| N8 | Value "not opened" when later is null; "change" marker and "+" sign for change figures | lab 164 | `.later == null`, `.change` | Same |
| N9 | Column "Check elsewhere" (true minus) | lab 165-167 | `.check` | Column or row sheet |
| N10 | Column "Why it did not pass" | lab 166-167 | `.why` | Column or row sheet |
| N11 | Phone: short row per idea, tap for the sheet with idea, both Sharpe figures, check, reason | lab 169-176 | same | Same |
| N12 | Cap 5 on a phone, "Show all 13" | lab 171, 184 | none | Same |
| N13 | Table "Four follow-up tests, 22 December · none passed" with four rows (Technical momentum, Restart after a correction, Stock pairs, Common risk rules), same five fields | lab 177-185, prog 22-27 | `PROG.FOLLOWUPS[]` | View, second section (closed on a phone as today) |
| N14 | Link "Read the report (PDF)" in the (i) | lab 180 | `PROG.REPORT` | Same (i), opens in a new tab; path relative to `site/next/` must still resolve |
| N15 | Link "Report (PDF)" with external icon under the table | lab 184 | `PROG.REPORT` | View foot |

## T. Strategy view: head, banners, key figures

### Head

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| T1 | Crumb "Strategies / <family>" | tear 68 | `t.info.family` | Strategy view head; back goes to the board or list |
| T2 | Name as title | tear 69 | `t.info.name` (else id) | Head |
| T3 | Chip "Test result: <label>" (prefix hidden on a phone) | tear 22, 70 | `info.verdict` | Head tag |
| T4 | Audit chip with sheet (meaning, reason, date, two judgments) | tear 70 | `info.audit` | Head tag (tap) |
| T5 | Stage chip (not shown for retired) | tear 70 | `info.stage` | Head tag, same rule |
| T6 | Verdict sentence, clamped with "More" | tear 71 | `info.verdict_text` | Head, clamp |
| T7 | Note "The paper account does not trade this rule but its 15:40 form: see that record." (only `meanrev_etf_opt`) | tear 46, 72 | presence of `meanrev_etf_opt_1540` | Head, link `#/research/s/meanrev_etf_opt_1540` |
| T8 | Fact "Universe" (cut, tap for full text) | tear 48, 59, 73 | `info.universe`, else `meta.universe` / "not stated" | Head facts |
| T9 | Fact "Benchmark" with "(assumed)" and "(no prices)" | tear 56, 60 | `t.benchmark.label/.id/.is_default/.available` | Head facts, markers visible |
| T10 | Fact "In sample" (accent) or "Out of sample": "<date> to <date>" | tear 61 | `info.in_sample`, `windows.headline_period` or `info.period` | Head facts |
| T11 | Fact "Run" date | tear 57, 62 | `info.run_date`, `meta.run_date`, last of `runs` | Head facts |
| T12 | Phone fact line "vs SPY · In sample 2016 to 2021 · run ..." with "Details" | tear 64, 74 | same | Head on the phone |

### Banners

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| T13 | "Not tradable as tested. <reason> No headline figure is shown." | tear 76 | `info.tradable == false`, `not_tradable_reason` | Banner, visible |
| T14 | "Synthetic benchmark. <bm> prices are synthetic in this build ..." | tear 77 | `t.benchmark.synthetic` | Banner, visible |
| T15 | "No benchmark. <reason> Figures relative to it are left out." | tear 78 | `t.benchmark.available == false`, `.reason` | Banner, visible |

### Key figures (block of the chosen period)

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| T16 | Title "Key figures" and period switch: Out of sample or "In sample", Holdout, 2010 onward, Full period (labels from the record; only available blocks) | tear 13, 36-38, 80, 105-112 | `periods.<k>.available/.label`, `headline_block` | Head of the strategy view; also drives Overview, Returns, Risk |
| T17 | The chosen period is remembered per strategy | tear 14, 38, 108 | none | Same |
| T18 | Single period: its label only | tear 80 | `periods` | Same |
| T19 | "Sharpe above T-bill" / "Sharpe, total return" figure | tear 160 | `P.strategy.sharpe_excess` or `.sharpe` | Key figures |
| T20 | Its sub line "95% range a to b" / "range not computed" | tear 158-160 | `sharpe_excess_lo95/hi95` or `sharpe_lo95/hi95` | Tile sub line |
| T21 | Its second line "total return x" (phone: inside the (i)) | tear 160, 179 | `P.strategy.sharpe` | Same |
| T22 | Its (i) "Return per unit of risk, after costs ... bootstrap interval ..." (two variants) | tear 161 | text | (i) |
| T23 | "CAGR" figure, green/red, + (i) | tear 162-163 | `P.strategy.cagr` | Key figures |
| T24 | CAGR sub line "<bm> x%" / "no benchmark prices in this build" | tear 162 | `P.benchmark.cagr` | Sub line |
| T25 | "Excess return" figure, sub "a year versus <bm>", + (i) | tear 164-165 | `P.relative.excess_cagr` | Key figures |
| T26 | "Max drawdown" figure with benchmark sub line, + (i) | tear 166-167 | `P.strategy.max_drawdown`, `P.benchmark.max_drawdown` | Key figures |
| T27 | "Information ratio" with "95% range ..." / "range not computed" | tear 168 | `P.relative.information_ratio/_lo95/_hi95` | Key figures |
| T28 | Second line "the headline figure" on the IR tile | tear 168 | `info.metric == information_ratio` and headline period | Same |
| T29 | (i) of Information ratio | tear 169 | text | (i) |
| T30 | "Alpha beyond the market", coloured only when \|t\| >= 2, + (i) | tear 142-148, 170-171 | headline: `info.alpha_ann/alpha_t`; holdout: `info.holdout.*`; else `P.relative.alpha_*` if `alpha_basis == excess` | Key figures, same rule |
| T31 | Alpha sub line "t = x, against <bm>" / "only for the headline and holdout periods" | tear 147, 170 | as above | Sub line |
| T32 | "At double cost" with metric name / "only for the headline and holdout periods", + (i) | tear 157, 172-173 | `info.double_cost`, `info.holdout.double_cost` | Key figures |
| T33 | "Deflated Sharpe" ("<0.01"), highlight rule, sub "n variants tried" / "variants tried: not recorded", + (i) with DSR text | tear 155, 174-175 | `info.deflated_sharpe`, `.n_trials`, `.alpha_t` | Key figures; does not change with the period |
| T34 | Not tradable: all eight tiles "–", "not tradable" | tear 177 | `info.tradable` | Same |
| T35 | Phone: four tiles and "All figures (8)" / "Fewer figures" | tear 91, kit 129-136 | none | Same |

### Comparison, correction, notes, tabs

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| T36 | "Against the unchanged strategy" table: rows This test, Unchanged, Difference; columns Headline period, Holdout | tear 204-216 | `info.point`, `info.holdout.point`, `info.against_base.base_sharpe/.holdout_base_sharpe/.diff/.holdout_diff` | Strategy view under the key figures (overlay tests) |
| T37 | Its (i) "Luck alone could put the headline difference anywhere from a to b (95% range)." | tear 214-216 | `against_base.diff_lo/.diff_hi` | (i) |
| T38 | Metric name under it and link "Unchanged strategy" | tear 216 | `against_base.id` | Link `#/research/s/<base>` |
| T39 | Disclosure "Corrected on <date>" (accent): old figure became new, old basis, "Test result then: ...", reason | tear 49-51, 190-201 | `info.correction`, `info.supersedes.point/.metric/.sharpe_basis/.verdict` | Disclosure under the figures, text word for word |
| T40 | Variant "New record, <date>." when nothing is superseded | tear 51, 194 | `info.correction` without `supersedes.point` | Same |
| T41 | Notes: "If it could trade at the price that gives the signal (impossible): x, holdout y. <metric>." | tear 183-188 | `info.upper_bound.point/.holdout/.metric/.basis` | Notes disclosure; only ever this secondary line |
| T42 | Notes: period line "<label>: <from> to <to>, n trading days." + period note (incl. the survivorship warning of 2010 onward) | tear 100-102 | `P.label/.start/.end/.n_days/.note`, `info.out_of_sample` | Notes disclosure, follows the period |
| T43 | Tabs Overview, Returns, Risk, Robustness, Trades (only with trades), History, Method, Live build (only if in the live config) | tear 39-43, 85, 121-128 | `trades.n_trades`, `man.strategies` | Tab pills; addresses `#/research/s/<id>/<tab>`; unknown tab gives overview |
| T44 | Change of tab replaces the address; change of period redraws figures, Overview, Returns, Risk only | tear 111, 126 | none | Same |
| T45 | Old links `#/s/<id>/perf, signals, setup, research` go to the Live build sub tab | app 499-500 | none | Redirect with `ctx.replace` to `live/<sub>` |

## TO. Tab Overview

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| TO1 | Chart "Growth of $1", log scale, "×" axis | tear 253, 263-270 | `curves.dates`, `curves.growth.strategy` | Overview, `linesChart` with `log` |
| TO2 | Series "Strategy" (blue) | tear 266 | `growth.strategy` | Same colour |
| TO3 | Series benchmark (grey) | tear 267 | `growth.benchmark` | Same |
| TO4 | Series "Equal-weight universe" (teal) | tear 268 | `growth.bench_ew` (10 records) | Same |
| TO5 | Series "Double cost" (blue dashed) | tear 269 | `growth.strategy_2x_cost` | Same |
| TO6 | Shaded span "Out of sample" or "In sample" | tear 238-242 | `windows.oos`, `info.in_sample` | `spans`, labelled |
| TO7 | Shaded span "Holdout" (accent) | tear 241 | `windows.holdout` | `spans`, labelled |
| TO8 | Legend with tap to hide a series; crosshair with date and all values | charts 216-231, tear 263 | series | Legend buttons and readout in `linesChart` |
| TO9 | (i) "What $1 invested at the start of the file ..." incl. the teal sentence when present | tear 253 | text | (i) |
| TO10 | (i) note "Shaded: ... No benchmark line: its prices are not in this build." or "No days are flagged as out of sample ..." | tear 272-275 | `windows` | Same (i) |
| TO11 | Empty: NO_CURVE text "No daily curve: the daily returns of this book would give away prices ..." / "No growth curve in this record." | tear 260, kit 63 | `daily_withheld`, `curves` | In place of the chart, visible |
| TO12 | Card "Test conditions": "What was unseen" (closed) | tear 249, 254 | `info.out_of_sample` | Overview disclosure |
| TO13 | "When it trades" with "Lag 0: ..." / "Lag 1: the fill comes after ..." | tear 26, 250 | `info.execution`, `info.lag` | Overview disclosure |
| TO14 | Chart "Drawdown", meta "underwater": strategy area + benchmark line, + (i) | tear 256, 277-282 | `curves.drawdown.strategy/.benchmark` | Overview |
| TO15 | Empty "No drawdown curve: no daily file is published for this record." / "No drawdown curve in this record." | tear 278 | `daily_withheld` | Same |
| TO16 | Chart "Calendar years": strategy and benchmark bars + (i) | tear 257, 287-293 | `tables.calendar_years[].strategy/.benchmark` | `barsChart` |
| TO17 | Partial years drawn lighter; tooltip "(partial year)" | tear 289-290 | `.partial` | `dim` and readout |
| TO18 | Tooltip "Excess" | tear 291 | `.excess_vs_benchmark` | Readout |
| TO19 | Meta "k of n years ahead of <bm>" (else "strategy vs benchmark") | tear 294-295 | `.excess_vs_benchmark` | Card meta |
| TO20 | Empty "No calendar-year table in this record." | tear 284 | none | Same |
| TO21 | Table "Side by side" (meta: period label): columns Strategy, benchmark, Equal-weight universe + (i) | tear 259, 298-303 | `P.strategy/.benchmark/.bench_ew` | Overview table, follows the period; each row (i) below |
| TO22 | Row "Total return" + (i) | tear 221 | `total_return` | Table row |
| TO23 | Row "CAGR" + (i) | tear 222 | `cagr` | Table row |
| TO24 | Row "Volatility" + (i) | tear 223 | `vol_ann` | Table row |
| TO25 | Row "Sharpe above T-bill" + (i) | tear 224 | `sharpe_excess` | Table row |
| TO26 | Row "Sharpe, total return" + (i) | tear 225 | `sharpe` | Table row |
| TO27 | Row "Sortino, total return" + (i) | tear 226 | `sortino` | Table row |
| TO28 | Row "Max drawdown" + (i) | tear 227 | `max_drawdown` | Table row |
| TO29 | Row "Calmar ratio" + (i) | tear 228 | `calmar` | Table row |
| TO30 | Row "Best month" | tear 229 | `best_month` | Table row |
| TO31 | Row "Worst month" | tear 230 | `worst_month` | Table row |
| TO32 | Row "Positive months" + (i) | tear 231 | `positive_months_share` | Table row |
| TO33 | Row "Time in market" + (i) | tear 232 | `time_in_market` | Table row |
| TO34 | Row "Average exposure" + (i) | tear 233 | `avg_exposure` | Table row |
| TO35 | Row "Skew (daily)" + (i) | tear 234 | `skew_daily` | Table row |
| TO36 | Row "Excess kurtosis (daily)" + (i) | tear 235 | `excess_kurtosis_daily` | Table row |
| TO37 | Rows with no value in any column are left out | tear 300 | none | Same |
| TO38 | Empty "This period has fewer than 20 days." | tear 299 | `P.strategy` null | Same |

## TR. Tab Returns

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| TR1 | "Monthly returns", "% per month": heat map years (newest first) by month, + (i) | tear 313, 319-329 | `tables.monthly_grid.years/.months/.returns` | Returns, `heatTable` in a scroll box |
| TR2 | Last column "Year" with its own colour scale | tear 326 | `monthly_grid.year_total` | `totals` |
| TR3 | Readout "Tap a month for its return." / "<Mon year>: +x.xx%" | tear 313, 328 | `returns` | Readout |
| TR4 | Empty NO_CURVE / "No monthly table in this record." | tear 313 | `daily_withheld` | Same |
| TR5 | "Calendar years" table (meta "n years"): Year (newest first), Strategy | tear 315, 330-335 | `tables.calendar_years[]` | Returns table |
| TR6 | Columns benchmark, "Equal-weight", "Excess" (each only when data exists) | tear 333-334 | `.benchmark`, `.bench_ew`, `.excess_vs_benchmark` | Columns |
| TR7 | "*" on a partial year and "* partial year" note | tear 334, 336 | `.partial` | Same, visible |
| TR8 | Cap 10 rows, "Show all n" | tear 334-336 | none | Same |
| TR9 | (i) "Returns compound the daily figures." | tear 315 | text | (i) |
| TR10 | "Rolling 12 months" tabs "Return", "Sharpe, total return", "Excess" (only those with data) | tear 311, 316, 346-352 | `curves.rolling_return_12m/.rolling_sharpe_12m/.rolling_excess_return_12m` | Returns, sub switch (`/returns/<sub>` or in place) |
| TR11 | Its chart: strategy and benchmark lines, zero line, legend, crosshair | tear 339-345 | `.strategy`, `.benchmark` | `linesChart` with `zero` |
| TR12 | Meta "trailing 252 days" + (i) | tear 316 | text | Card meta and (i) |
| TR13 | Empty "No rolling figures: no daily file is published ..." / "The record is too short for a 12-month window." | tear 316 | `daily_withheld` | Same |
| TR14 | "Distribution of monthly returns", "number of months": bars strategy and benchmark per band, + (i) | tear 318, 354-362 | `tables.monthly_histogram.bins[].strategy_count/.benchmark_count`, `bin_width` | `barsChart` |
| TR15 | Tooltip "<lo> to <hi>" | tear 359 | `.bin_lo/.bin_hi` | Readout |
| TR16 | Empty "No histogram: no daily file is published ..." / "No histogram in this record." | tear 318 | `daily_withheld` | Same |

## TK. Tab Risk

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| TK1 | "Deepest drawdowns", "n deepest": columns Depth, Peak, Trough | tear 381-383 | `tables.drawdowns[].depth/.start/.trough` | Risk table |
| TK2 | Columns Recovered ("not yet" in accent), Length | tear 383 | `.recovered/.recovery/.length_days` | Columns |
| TK3 | Columns To trough, To recover (d / mo / y) | tear 383, kit 28 | `.days_to_trough/.days_to_recover` | Columns |
| TK4 | (i) "The five worst episodes ..." | tear 384 | text | (i) |
| TK5 | Empty "No drawdown table in this record." | tear 384 | none | Same |
| TK6 | "Regimes" (meta "headline period", whatever period is chosen) with tabs "Market up or down", "Calm or stormy", "Stress periods" | tear 385, 416-422 | `regimes.direction/.volatility/.stress` | Risk, three sub tabs |
| TK7 | Up/down and calm/stormy table: regime, Months | tear 409-411 | `.regime`, `.n_months` | Table |
| TK8 | "Strategy, a year" and "<bm>, a year" (green/red) | tear 411 | `.strategy_ann_return`, `.benchmark_ann_return` | Columns |
| TK9 | "Hit rate" strategy / benchmark | tear 411 | `.strategy_hit_rate`, `.benchmark_hit_rate` | Column |
| TK10 | Paired bars on one scale (blue strategy, grey benchmark) | tear 408-411, kit 166 | the two returns | Column of bars |
| TK11 | Note "Annual returns compound the monthly ones. Hit rate ..." + volatility median sentence on calm/stormy | tear 414 | `regimes.volatility_median_ann` | (i) of Regimes, follows the sub tab |
| TK12 | (i) "How the strategy behaved when the market was in a particular state ..." | tear 385 | text | (i) |
| TK13 | Stress table: Window with dates, Strategy, benchmark return | tear 394-403 | `regimes.stress[].window/.start/.end/.strategy_return/.benchmark_return` | Stress tab |
| TK14 | "Strategy worst dip", "<bm> worst dip", paired bars | tear 398-400 | `.strategy_max_drawdown`, `.benchmark_max_drawdown` | Columns |
| TK15 | Dimmed row "not covered by this record's period" | tear 401 | `.covered == false` | Same |
| TK16 | Note "None of the named stress windows lies inside the headline period of this record." | tear 404 | `covered` | Same |
| TK17 | Empty "No stress windows: no daily file is published for this record." | tear 393 | `daily_withheld` | Same |
| TK18 | Empty "Regimes need benchmark prices and at least 60 days in the headline period. <reason>" | tear 385 | `regimes` null | Same |
| TK19 | "Tail risk and market sensitivity" (meta: period label) + (i) | tear 386-387 | `P` | Risk figure strip, follows the period |
| TK20 | "VaR 95% (daily)" with benchmark sub line, + (i) | tear 371 | `var95_daily` | Figure |
| TK21 | "CVaR 95% (daily)" with benchmark sub line, + (i) | tear 372 | `cvar95_daily` | Figure |
| TK22 | "Up capture" "of the benchmark's up days", + (i) | tear 373 | `relative.up_capture` | Figure |
| TK23 | "Down capture" "of the benchmark's down days", + (i) | tear 374 | `relative.down_capture` | Figure |
| TK24 | "Beta" with sub "correlation x", + (i) | tear 375 | `relative.beta`, `.correlation` | Figure |
| TK25 | "Tracking error" "yearly, versus the benchmark", + (i) | tear 376 | `relative.tracking_error_ann` | Figure |
| TK26 | "Alpha beyond the market" with "t-stat x" / "only for the headline and holdout periods", + (i) | tear 369, 377 | `alphaOf` (row T) | Figure |
| TK27 | "Months beating it" "n months", + (i) | tear 378 | `relative.months_beating_share`, `.n_months` | Figure |
| TK28 | Sub line "no benchmark prices" on the relative figures | tear 369-378 | `relative` null | Same |

## TB. Tab Robustness

### Walk-forward folds

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| TB1 | "Walk-forward folds", "n folds" (card absent without folds) | tear 430 | `folds.n_folds` | Robustness, same rule |
| TB2 | (i) "Walk-forward testing: for each test year ..." | tear 430 | text | (i) |
| TB3 | (i) summary "<metric>: the test years average x against y in training; z% positive; settings changed n times." | tear 450 | `folds.mean_test_metric/.mean_train_metric/.share_positive_test/.n_param_changes` | Same (i) |
| TB4 | Row: test year(s), tag "holdout", "train yyyy–yyyy" | tear 455 | `folds.folds[].test/.holdout/.train` | Fold rows |
| TB5 | Chosen settings chips, changed ones highlighted; "no parameters"; "none" for null | tear 453, 456 | `.params` | Chips |
| TB6 | Training and test bars on one zero-based scale with values; key "training" / "test" | tear 445-457, 459 | `.train_metric`, `.test_metric` | Bars |
| TB7 | Cap 10 (5 on a phone), "Show all n" | tear 454, 459 | none | Same |

### Parameter sensitivity

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| TB8 | "Parameter sensitivity", meta "in-sample <metric>" (card absent without data) | tear 431 | `sensitivity.metric` | Robustness |
| TB9 | (i) "Each cell is the average in-sample result ..." | tear 431 | text | (i) |
| TB10 | (i) summary "The chosen setting scored x in-sample, at the p% point of n parameter sets ..." with "picked peak" or "plateau" sentence | tear 466-468 | `sensitivity.is_summary.*`, `.n_rows` | Same (i), word for word |
| TB11 | (i) `sensitivity.note` | tear 431 | `sensitivity.note` | Same (i) |
| TB12 | Pickers "Across" and "Down" | tear 481, 496-497 | `sensitivity.axes` with 2+ values | Selects |
| TB13 | Heat map with the chosen cell outlined; corner "<y> ↓ / <x> →" | tear 483-491 | `grids[].x_values/.y_values/.is_mean/.chosen_x_index/.chosen_y_index` | `heatTable` |
| TB14 | Readout "Outlined cell: the chosen setting (not on these axes) ..." and per-cell values | tear 492-493 | same | Readout |
| TB15 | Empty "Choose two different parameters." / "This pair of parameters was not varied together." | tear 485 | none | Same |
| TB16 | One varying parameter: bar chart and "Only <axis> varies; mean in-sample result for each value." | tear 470-476 | `sensitivity.rows[].params/.is` | `barsChart` |
| TB17 | Empty "Only one parameter setting was evaluated, so there is nothing to compare." | tear 469 | `axes` | Same |

### Choice years vs later years

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| TB18 | Scatter "Choice years vs later years", "every trial": x in-sample, y later years | tear 432, 500-522 | `sensitivity.is_vs_oos_points[].is/.oos`; else `folds.points[]` | `pointsChart`, square |
| TB19 | Dashed diagonal "later = in-sample" | tear 522 | none | `diag`, `diagLabel` |
| TB20 | Chosen setting marked (accent, larger, labelled "chosen") | tear 514-515 | `sensitivity.chosen` | Same |
| TB21 | Point tooltip: "Chosen setting" / "Parameter set" / "Fold yyyy", parameters, In-sample, Later years | tear 516 | point | Tap readout |
| TB22 | Foot "n parameter sets" / "n walk-forward folds" | tear 520 | count | Under the chart |
| TB23 | (i) "Each point is one variant ..." + "On average the <metric> on later years is x below/above ... chosen setting scored ..." | tear 432, 521 | means of points | (i) |
| TB24 | Empty "Later-year results per trial were not recorded; the in-sample results range from ..." | tear 509 | `is_summary` | Same |

### Costs and deflated Sharpe

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| TB25 | "Trading costs" (meta `x_label`), line with points | tear 433, 525-544 | `costs.x_key/.x_label/.levels[]` | Robustness |
| TB26 | Tabs "Sharpe above T-bill" (or "total return") / "CAGR" | tear 428, 531, 545 | `levels[].sharpe/.cagr`, `info.sharpe_basis` | Sub switch |
| TB27 | Point tooltip: cost ("(base cost)"), both figures, note | tear 535 | `levels[]` | Tap readout |
| TB28 | Vertical line "break-even x×" / "(extrapolated)", dashed extension to zero | tear 536-538 | `costs.breakeven_sharpe/.breakeven_cagr` | `vlines` and dashed line |
| TB29 | Sentence "The <metric> reaches zero at about ..." / "No break-even: <note>." | tear 540-542 | same | Card (i) as today |
| TB30 | (i) "The result measured at several levels of trading cost ..." | tear 433 | text | (i) |
| TB31 | Empty "No cost scenarios were recorded for this strategy." | tear 527 | `costs` | Same |
| TB32 | "Deflated Sharpe and the number of trials": big figure (highlight rule), "<0.01", "–" | tear 549-556 | `info.deflated_sharpe` | Robustness card |
| TB33 | Bar 0 to 1 with the 0.95 mark, aria text | tear 557 | same | Same |
| TB34 | Meta "n variants tried" / "variants not recorded" | tear 558 | `info.n_trials` | Card meta |
| TB35 | (i) "Every variant that is tried is another chance for luck ..." with parameter-search count and the "not significant (t = x)" sentence | tear 553 | `n_trials`, `sensitivity.n_trials_total`, `alpha_t` | (i), word for word |
| TB36 | (i) "Two readings are computed: ... The lower one is shown." or "Spread assumed between trials: ..." | tear 553 | `info.deflated_sharpe_trial_spread/_null_variance/_basis` | Same (i) |

## TT. Tab Trades

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| TT1 | Scope note above the tab (clamped) | tear 577 | `trades.scope_note` (none today) | Trades tab |
| TT2 | "Trade statistics", "n trades", (i) basis note or "Results in units of initial risk (R)." / "net return" | tear 578 | `trades.basis_note/.basis` | Figure strip |
| TT3 | "Trades" with "x a year"; (i) "Round trips in the log, <first> to <last>." | tear 566 | `n_trades`, `trades_per_year`, `first_entry`, `last_exit` | Figure |
| TT4 | "Win rate" with "median trade x" + (i) | tear 567 | `win_rate`, `median_trade` | Figure |
| TT5 | "Average win" with "best x" + (i) | tear 568 | `avg_win`, `best_trade` | Figure |
| TT6 | "Average loss" with "worst x" + (i) | tear 569 | `avg_loss`, `worst_trade` | Figure |
| TT7 | "Payoff ratio" + (i) | tear 570 | `payoff_ratio` | Figure |
| TT8 | "Expectancy" + (i) | tear 571 | `expectancy` | Figure |
| TT9 | "Hold, winners" + (i) | tear 572 | `avg_holding_days_winners` | Figure |
| TT10 | "Hold, losers" + (i) | tear 573 | `avg_holding_days_losers` | Figure |
| TT11 | "Result in R" histogram (red losses, green gains) + (i); title "Result per trade" without R | tear 580, 589-596 | `r_multiple.bins[]` (no record has it today) | `barsChart` with `colorFn` |
| TT12 | (i) line "x% of trades made at least +1R ... Median, middle 80% ..., bins note" | tear 595 | `r_multiple.share_at_least_1r/_3r/.median/.p10/.p90/.bins_note` | (i) |
| TT13 | Empty "The strategy has no stops, so results are not measured in units of risk (R)." / "No R-multiples recorded." | tear 580 | `basis` | Same |
| TT14 | "How trades ended": reason, count, share, bar, "average x · y% won" | tear 581 | `exit_reasons[]` | Trades tab |
| TT15 | Empty "No exit reasons recorded." | tear 581 | none | Same |
| TT16 | "Recent trades" (meta "latest n"): Exit (date, year), Symbol, Side (short in red) | tear 583-586 | `recent[].exit_date/.symbol/.side` | Table |
| TT17 | Columns Days, Result (R or %), Exit reason | tear 584-586 | `.days`, `.ret`/`.r_multiple`, `.exit_reason` | Columns |
| TT18 | Cap 10 (8 on a phone), "Show all n" | tear 586-587 | none | Same |
| TT19 | Empty "No trades in the log." | tear 587 | `recent` | Same |

## TH. Tab History

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| TH1 | "Runs", "n run(s)", newest first; run date and run folder name | tear 600-615, 624 | `t.runs[].run_date/.run` | History tab |
| TH2 | Range graphic per run (common axis) | tear 613-615 | `runs[].point/.lo/.hi` | Same |
| TH3 | Figure and "lo to hi" per run | tear 615 | `.point/.lo/.hi/.metric` | Same |
| TH4 | "latest" tag with result pill; "superseded" tag with "was: <result>" | tear 615 | `.is_latest`, `.verdict` | Tags visible |
| TH5 | Line per run: metric name, "timing not recorded" / "same-day fill" / "lag n", correction text | tear 604-605, 615 | `.sharpe_basis/.lag/.correction` | Clamped under the run |
| TH6 | (i) "Each run of the research on this strategy ..." | tear 624 | text | (i) |
| TH7 | (i) sentence "The <metric> moved from x to y ..." / "The latest run replaces the earlier ones ..." / "Recorded once so far, on <date> ..." | tear 606-612 | `runs` | Same (i) |
| TH8 | Empty "No runs recorded." | tear 624 | none | Same |
| TH9 | "Research log" of this strategy, "n entries": date, note (clamped 2 lines) | tear 618-625 | `t.history[].date/.note` | History tab |
| TH10 | Figure "before → after", no arrow across a correction; "superseded" (muted) or the result label | tear 617-621 | `history[].point/.verdict/.metric`, `info.correction`, `info.run_date` | Same |
| TH11 | Cap 10 (5 on a phone), "Show all n"; empty "No log entries." | tear 621, 625 | none | Same |

## TM. Tab Method

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| TM1 | Section "How it works · n": summary | tear 637, notes 9-390 | `NOTES[id].summary` (copy of strategy-notes.js, incl. the generated overlay notes) | Method tab |
| TM2 | Numbered steps (each clamped) | tear 637 | `NOTES[id].steps[]` | Same |
| TM3 | "Why it may work" | tear 637 | `.why` | Same |
| TM4 | "Main risk" | tear 637 | `.risks` | Same |
| TM5 | No note: section left out | tear 637 | none | Same |
| TM6 | Section "How this was measured": Data source, Universe | tear 638-649 | `meta.data_source`/`info.source`, `info.universe`/`meta.universe` | Method tab |
| TM7 | Rows Result series, Costs, Idle cash, Trade log | tear 639-640 | `meta.returns_source/.cost_note/.cash/.trades_scope`, `trades.scope_note` | Same |
| TM8 | Row Benchmark "... prices. The author named none, so SPY is assumed." | tear 641 | `benchmark.label/.source/.is_default` | Same |
| TM9 | Row "Out of sample" / "In sample" with the sentence ("The rule was chosen on these very years." ...) | tear 642 | `windows.headline_period`, `info.in_sample` | Same |
| TM10 | Row Holdout with note | tear 643 | `windows.holdout`, `periods.holdout.note` | Same |
| TM11 | Row Run: date, "commit xxxxxxxx" | tear 644 | `meta.run_date/.run_at/.git_sha/.git_commit` | Same |
| TM12 | Section "Caveats and known biases · n" (merged, no doubles); "None recorded." | tear 646, 650 | `info.caveats`, `meta.known_biases` | Method tab, count visible |
| TM13 | Section "Data notes · n" | tear 651 | `t.data_notes[]` | Method tab |
| TM14 | Section "Reproduce": command block | tear 652 | `meta.command` | Method tab |
| TM15 | Button "Copy command" / "Copied" / "Select the command above to copy" | tear 652-654 | none | Same |
| TM16 | Sections closed on a phone, open on a laptop | tear 635-636 | none | Closed sections; same default |

## V. Live build (tab Live build and the page of a strategy without a record)

### Strategy without a record (`#/s/<id>/<sub>`, today `pairs_classic`)

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V1 | Crumb "Strategies / <family>", name with its series colour dot | app 92 | `d.family`, `d.name` | `#/research/s/<id>` head |
| V2 | Status tag Research / Testing / Paper / Live / Retired | app 18, 34, 92 | `d.status` | Head tag |
| V3 | "Evidence · research record": "Not yet evaluated on the large data set." | app 127-129 | fixed | Top of the view, visible |
| V4 | (i) "No research record is on file for it yet ..." | app 128 | text | (i) |
| V5 | Missing file "The data for this strategy is not in this build." | app 21, 88, 104 | `data/strategies/<id>.json` | View and Live tab |
| V6 | "No strategy called <id> in this build." | app 503 | none | View |

### Common head and backtest (all families)

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V7 | "How it works" summary (clamped) | app 111 | `d.summary` | Live tab / view top |
| V8 | Tag "Intraday · flat overnight" | app 111 | `d.intraday` | Same |
| V9 | "Backtest in this build", meta "<start> – <end>" | app 112 | `d.metrics.start/.end` | Live section head |
| V10 | (i) "This strategy replayed over this build's data, after n bps costs ... not an out-of-sample test ..." | app 112 | `d.cost_bps` | (i), word for word |
| V11 | "CAGR" with benchmark sub | app 114 | `d.metrics.cagr`, `d.benchmark_metrics.cagr` | Figure |
| V12 | "Sharpe, total return" with "Sortino x" | app 115 | `metrics.sharpe/.sortino` | Figure |
| V13 | "Max drawdown" with "Calmar x" | app 116 | `metrics.max_drawdown/.calmar` | Figure |
| V14 | "Volatility" with "in the market x% of the time" | app 117 | `metrics.vol/.time_in_market` | Figure |
| V15 | Sub tabs Performance, Signals, Setup, Research, Returns; address changes | app 84, 120-123 | none | `live/<sub>` (record) or `/<sub>` (no record); unknown sub gives perf |

### Performance (perf)

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V16 | "Growth of $1" strategy line with end label | app 137, 144 | `d.series.dates/.equity` | Live perf, `linesChart` |
| V17 | Dashed benchmark line with end label | app 145 | `series.benchmark` | Same |
| V18 | Range 1Y, 3Y, 5Y, All (rebased to 1 at the start) | app 19, 36-48, 137, 148 | series | Range buttons |
| V19 | (i) "Net of n bps costs per unit of turnover. Dashed: <bm>." | app 137 | `d.cost_bps`, `d.benchmark` | (i) |
| V20 | Chart "Drawdown" | app 139, 149 | `series.drawdown` | Live perf |
| V21 | Chart "Rolling Sharpe", "6 months", zero line | app 140, 150 | `series.rolling_sharpe` | Live perf |

### Signals: pairs (`pairs_classic`)

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V22 | "Pairs" table, meta "coint. p < x", (i) "z = how stretched the spread is ..." with entry and exit bands | app 232 | `d.params.coint_pvalue`, `x.bands.entry/.exit` | Live signals |
| V23 | Pair names and code | app 235 | `x.pairs[].pair`, `man.names` | Rows |
| V24 | Position Long / Short / Flat, β, n trades | app 229, 235 | `.position`, `.beta`, `.trades` | Row sub line |
| V25 | Columns z (accent beyond entry), p-value (green below threshold), P&L | app 233, 236-238 | `.z`, `.coint_pvalue`, `.pnl` | Columns |
| V26 | Select a pair (click, Enter, Space) for its chart | app 244-250 | none | Row buttons |
| V27 | Chart "Spread z · <pair>" with dashed entry bands ±entry (labelled) and exit bands ±exit | app 220-225, 240-247 | `pairs[].series.dates/.z`, `x.bands` | `linesChart` with `bands` |
| V28 | Range 1Y, 3Y, All of the z chart | app 240, 252 | series | Range buttons |

### Signals: pairs with discovery (pairs_auto)

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V29 | "Round trips" with "n open now" | app 265 | `x.stats.trades/.open` | Figure |
| V30 | "Win rate" with "avg x per slot, before costs" | app 266 | `stats.win_rate/.avg_ret` | Figure |
| V31 | "Held" with "exits: mean x · time y · window z" | app 267 | `stats.avg_days/.exit_share.mean_cross/.time_stop/.window_end` | Figure |
| V32 | "Last formation" n pairs with "n tested · n passed" | app 259, 268 | last `x.formations[]` `.n_selected/.n_tests/.n_survivors` | Figure |
| V33 | "Pairs in the live portfolios", meta "cointegration" / "distance", (i) "A new portfolio is formed every month ..." | app 270 | `x.method`, `x.bands.entry` | Table |
| V34 | Rows: names, code, β, half-life, formed date | app 272-273 | `x.active[].pair/.beta/.half_life/.formation` | Rows (40 for distance, none for coint today) |
| V35 | Columns z (accent beyond entry), Position "Long A / Short A / Flat" | app 260, 274-275 | `.z`, `.position` | Columns |
| V36 | Empty "No pair passed the selection in the live portfolios." | app 275 | `active` | Same |
| V37 | "Round trips" list "latest 20": names, entry → exit or "open", exit reason, days, return | app 257, 276-280 | `x.trades[].pair/.entry/.exit/.reason/.days/.ret` | List |
| V38 | Cap 8 on a phone "Show all"; "No trades yet." | app 20-26, 277-280 | none | Same |

### Signals: pullback

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V39 | "Holding" with "of n slots · rest in X" and meter | app 313 | `x.assets[].status`, `d.params.slots/.idle_asset` | Figure with meter |
| V40 | "Setups" with "n pulling back · n signals · regime off" | app 314 | `assets`, `x.regime_on` | Figure |
| V41 | "Win rate" with "n trades · n open" | app 315 | `x.stats.win_rate/.trades/.open` | Figure |
| V42 | "Avg win / loss" with "loss x · held a / b days" | app 316 | `stats.avg_win/.avg_loss/.avg_days_win/.avg_days_loss` | Figure |
| V43 | "Watchlist" filter "Active" / "All n" | app 318, 326-328 | `status` in, triggered, armed | Segmented buttons |
| V44 | (i) "Leaders are the top x of the universe ... Not a leader, Near high, Pulling back, Too deep / news, Signal ..." | app 318 | `d.params.top_pct/.fail_days`, `x.zone` | (i), word for word |
| V45 | Row: name, ticker, "rank x%" | app 306-307 | `.ticker`, `.rank`, `man.names` | Rows |
| V46 | Row (holding): "since <month> · stop x% away · working" | app 307 | `.entry_date`, `.stop`, `.last`, `.working` | Sub line |
| V47 | Row (other): "vs 10-day EMA x%" | app 307 | `.ema_gap` | Sub line |
| V48 | Pullback bar with shaded buy zone, depth in ATR or %, tap "Pullback ... buy zone ..." | app 291-308 | `.depth`, `x.zone.unit/.min/.max` | Column graphic |
| V49 | Stage pill Holding, Signal, Pulling back, Near high, Too deep / news, Not a leader | app 284-287, 309 | `.status` | Column tag |
| V50 | Empty "Nothing in a setup right now." | app 310 | none | Same |
| V51 | "Trades" "latest 15": name, entry → exit · reason or "open", days, return; cap 8 on phone; "No trades yet." | app 288, 321-325 | `x.trades[].ticker/.entry/.exit/.reason/.days/.ret` | List |

### Signals: opening

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V52 | "Hit rate" with "n trades in n sessions" and meter | app 380 | `x.stats.hit_rate/.trades/.sessions` | Figure |
| V53 | "Profit factor" with "win x · loss y", green/red | app 381 | `stats.profit_factor/.avg_win/.avg_loss` | Figure |
| V54 | "t-stat" with "significant" / "not significant yet" | app 376, 382 | `stats.t_stat` | Figure |
| V55 | "Bias holds" "first candle → close" with meter | app 383 | `stats.bias_holds` | Figure |
| V56 | "Sessions" "latest 20" + (i) "Bias = direction ... Free 5-minute data ... under ~250 sessions or \|t\| < 2 as unproven." | app 385 | text | (i) |
| V57 | Line "Sample <first> – <last>" | app 386 | `stats.first_date/.last_date` | Visible |
| V58 | Columns Date, Bias (arrow), "First · rest", Result ("no trade") | app 387-392 | `x.sessions[].date/.side/.first/.rest/.ret` | Table |
| V59 | Cap 8 on a phone "Show all" | app 388, 392 | none | Same |

### Signals: qullamaggie

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V60 | "Win rate" with "n trades · n open" | app 358 | `x.stats.win_rate/.trades/.open` | Figure |
| V61 | "Expectancy" in R with "win x · loss y" | app 359 | `stats.expectancy_r/.avg_win_r/.avg_loss_r` | Figure |
| V62 | "Holding" "a / b d" winners / losers | app 360 | `stats.days_win/.days_loss` | Figure (dash: not in today's data) |
| V63 | "Top 5% of trades" share of total profit | app 361 | `stats.share_pnl_top5pct` | Figure (dash today) |
| V64 | "Holdings and setups" (i) "Setups are buy-stops ..." | app 363 | text | (i) |
| V65 | Rows: name, setup, ADR, since/stop or trigger distance, pill Holding / Setup; "No holdings or setups at the last close." | app 352-355 | `x.assets[].ticker/.setup/.adr/.status/.entry_date/.stop/.trigger/.last` | List |
| V66 | "Trades" "latest 15": setup, entry → exit · reason or "open", days, R multiple; cap 8 on phone; "No trades yet." | app 332, 364-368 | `x.trades[].setup/.entry/.exit/.reason/.days/.r_mult` | List |
| V67 | "Local-store research" (meta source · date) with (i) "Walk-forward result of this run on the US stock store ... not trustworthy evidence." | app 345 | `x.local_result.source/.run_date` | Section under Signals |
| V68 | Superseded note "superseded The research record was recomputed on <date> ... current record." | app 333-340 | `lab.strategies[].correction/.run_date` vs `local_result.run_date` | Visible tag and link |
| V69 | "Walk-forward Sharpe" with interval | app 346 | `.wf_oos_sharpe/.wf_oos_sharpe_ci` | Row |
| V70 | "Information ratio vs SPY" with interval | app 346 | `.wf_oos_ir/.wf_oos_ir_ci` | Row |
| V71 | "Deflated Sharpe" "x · n trials" | app 346 | `.deflated_sharpe/.n_trials` | Row |
| V72 | "CAGR dev / holdout" | app 346 | `.dev_cagr/.holdout_cagr` | Row |
| V73 | "Win rate · expectancy" | app 346 | `.win_rate/.expectancy_r` (not in today's `local_result`: dashes) | Row |
| V74 | local_only variant: note (`x.note` or "Local data only.") and the research block only | app 347-351 | `x.local_only` (no file has it today) | Same shape handled |

### Signals: mean reversion (index ETF, residual reversal)

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V75 | Note above (clamped) | app 402 | `x.note` | Visible, clamped |
| V76 | "Trades" with "n open now" | app 404 | `x.stats.trades/.open` | Figure |
| V77 | "Win rate" with "avg x per position, before costs" | app 405 | `stats.win_rate/.avg_ret` | Figure |
| V78 | "Held" x d with "median n d" | app 406 | `stats.avg_days/.median_days` | Figure |
| V79 | "Rule" variant, "pre-registered, research only" | app 407 | `x.variant` | Figure |
| V80 | Signal table (title, row count), "Asset" with "since <date>" | app 409-412 | `x.table.title/.rows[].ticker/.since` | Table |
| V81 | Columns from the data: IBS, RSI(2), 5-day, Signal (index ETF); Signal, Sector ETF, Side (residual); Long/Short/Flat | app 398-400, 410-413 | `x.table.columns[].key/.label/.fmt` | Same generic table |
| V82 | Empty "No positions." | app 413 | `table.rows` | Same |
| V83 | "Trades" "latest 15": side, entry → exit or "open", days, return; cap 8 on phone; "No trades yet." | app 414-418 | `x.trades[].ticker/.side/.entry/.exit/.days/.ret` | List |
| V84 | Unknown kind: "No signal view for this strategy yet." | app 158 | `x.kind` | Same |

### Setup

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V85 | "Rules" numbered stepper: step, label, values | app 166-171 | `d.rules[].step/.label/.value` | Live setup |
| V86 | (i) "The full rule set, step by step ..." | app 166 | text | (i) |
| V87 | "Research basis", "n papers": year, venue, title, authors, takeaway, external link | app 172-176 | `d.references[]` | Live setup |
| V88 | "Evolution", "config <hash>", (i) "Headline metrics recorded after each daily close run ..." | app 177 | `d.config_hash` | Live setup |
| V89 | Evolution chart of Sharpe per run (from 2 runs) | app 191-200 | `history.json` `date/.sharpe` of the id | `linesChart` |
| V90 | Evolution version list: hash, "current", date, Sharpe | app 195-197 | `.config_hash/.date/.sharpe` | List |
| V91 | Empty "Builds up with each daily close run." | app 198 | fewer than 2 rows | Same |
| V92 | "Turnover / year" (not for intraday) | app 179 | `metrics.annual_turnover` | Row |
| V93 | "Hit rate (days)" | app 180 | `metrics.hit_rate` | Row |
| V94 | "Costs" n bps | app 181 | `d.cost_bps` | Row |
| V95 | "Backtest" from – to | app 182 | `metrics.start/.end` | Row |
| V96 | "Method docs" external link | app 183 | `docs/STRATEGIES.md` on GitHub | Link |
| V97 | "Raw parameters" closed block with JSON | app 185 | `d.params` | Closed section |
| V98 | Link "edit in config" | app 186 | `config/strategies.yaml` on GitHub | Link |

### Research (parameter grid)

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V99 | "Best in-sample" Sharpe | app 439 | `d.research.best.is_sharpe` | Live research figure |
| V100 | "Same, out-of-sample" | app 440 | `research.best.oos_sharpe` | Figure |
| V101 | "Deflated Sharpe" as %, "above zero, not above the market" / "could be luck", meter | app 441 | `research.deflated_sharpe` | Figure, same format |
| V102 | "Trials" with "split <date>" | app 442 | `research.n_trials/.split` | Figure |
| V103 | Scatter "In-sample vs out-of-sample": diagonal "OOS = IS", + (i) "Each dot is one parameter set ... never switched automatically." | app 444-445, 455-464 | `research.trials[].is_sharpe/.oos_sharpe` | `pointsChart` |
| V104 | Markers and legend "Best", "Live config", "Other" | app 446, 458-461 | `research.best`, `.current` | Same |
| V105 | Point tooltip: kind, parameters, IS, OOS | app 461 | `trials[].params` | Tap readout |
| V106 | "Parameter sets", "ranked by in-sample · run <date>" | app 447 | `research.run_at` | List |
| V107 | Chips "best", "live", one per parameter with tip | app 432-434, 450 | `trials[].params` | Rows |
| V108 | Columns IS, OOS (green/red), Trades | app 448, 451 | `.is_sharpe/.oos_sharpe/.trades` | Columns |
| V109 | Cap 8 on a phone "Show all"; the live row always shown | app 449-451 | none | Same |
| V110 | Empty "No parameter research yet. It runs after each daily close and is saved to history/research." | app 424-426 | `d.research` null (qm, meanrev, residual) | Same |

### Returns and positions

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| V111 | "Monthly returns" % table: J to D and Y, newest year first, coloured | app 162, 203-217 | `d.monthly[].y/.m/.r` | Live returns |
| V112 | "Positions now", "% of capital": bar per ticker | app 163 | `d.positions[].ticker/.weight` | Live returns |
| V113 | "Intraday only: no position is held overnight." / "Flat" | app 163 | `d.intraday`, `positions` | Same |

## Y. History page (log view) and live growth

### History `#/history`

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| Y1 | Headline "n research results" / "n changes" / "Nothing has been recorded yet." | app 470-474 | count of `s.history` rows, else `changelog.json` | Log view head |
| Y2 | "Research results over time", "n entries" + (i) "One entry each time ... Weak results are kept on purpose." | app 476 | `lab.strategies[].history[]` | `#/research/log/results` (tab "Results") |
| Y3 | Row: name (link when the strategy has a page) | app 472, 477 | `s.name`, `man.strategies` | Row link |
| Y4 | Row: date | app 477 | `history[].date` | Row |
| Y5 | Row: result tag "Passed / Not proven / No edge / Trails the benchmark / Loses after costs", or "superseded" | app 51, 469, 477 | `history[].verdict`, `s.correction`, `s.run_date` | Row; wording as today (open point Q1) |
| Y6 | Row: figure and "lo to hi" | app 477 | `history[].point/.lo/.hi` | Row |
| Y7 | Cap 8, "Show all n"; empty "No research results recorded yet." | app 477 | none | Same |
| Y8 | Chart over time of the results (new in the plan) | design | `history[].date` | Results tab |
| Y9 | "Backtest Sharpe per run": one line per live strategy, legend (tap to hide), crosshair | app 478, 485-489 | `history.json` `date/.strategy_id/.sharpe`, `man.strategies` | `#/research/log/builds` (tab "Live builds") |
| Y10 | (i) "Recorded after each daily close run: the total-return Sharpe ratio (no T-bill rate taken off) ..." | app 478 | text | (i) |
| Y11 | Empty "Appears after the second daily run." | app 486 | fewer than 2 dates or no manifest | Same |
| Y12 | "Changes" (i) "Every commit to the repository. Tags show what changed ..." | app 479 | text | `#/research/log/changes` (tab "Site changes"); also reachable from the brand menu |
| Y13 | Commit subject | app 481 | `changelog.json[].subject` | Row |
| Y14 | Commit date, sha link to GitHub, tags | app 482 | `.date/.sha/.full_sha/.tags` | Row |
| Y15 | Cap 10, "Show all n"; empty "No history in this build." | app 480-483 | `changelog.json` (absent in this local build) | Same |

### Live builds block at the foot of `#/strategies`

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| Y16 | Closed section "Live builds: growth of $1 in the daily backtest" | lab 259, 350-351 | `man.portfolio.series` | Log view tab "Live builds" |
| Y17 | Chart "Growth of $1 in this build's backtest": one line per live strategy, series colours, legend, crosshair | app 68-78 | `portfolio.series.dates/<id>` (weekly), `man.strategies` | `linesChart` |
| Y18 | Dashed benchmark line | app 72 | `portfolio.series.benchmark`, `man.benchmark` | Same |
| Y19 | Range 1Y, 3Y, 5Y, All | app 70, 79-80 | none | Range buttons |
| Y20 | (i) "Each strategy replayed over this build's data ... use the leaderboard to judge a strategy." | app 70 | `man.benchmark` | (i), word for word |

### Reaching a strategy

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| Y21 | Find box opens a strategy by name or id (live config first, then records) | app 575-586 | `man.strategies`, `lab.strategies` | Brand menu search |
| Y22 | Navigation "Strategies" and "History" | index.html 31-32 | none | Board switch "Research"; History inside Research (log view), old addresses redirect |

## E. Record shapes

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| E1 | Excess Sharpe record (`sharpe_basis: excess`; all 49 today) | lab 120-123, tear 154-161 | `sharpe_basis`, `total_sharpe` | Headline = above the T-bill; "total x" beside it on the leaderboard and key figures |
| E2 | Older total-return record (no figure above the T-bill; none today) | lab 123, tear 160-161, kit 61 | `sharpe_basis` null | Marked "total"; labels "Sharpe, total return"; (i) says interest is not taken off; left off the Sharpe map if references have excess |
| E3 | Information ratio record (7 today) | lab 117-118, 431-432, tear 153, 168 | `metric: information_ratio` | "IR" tag, signed figure, "info. ratio" in logs, "the headline figure" on the IR tile, checks named "information ratio" |
| E4 | Daily data withheld (13 today: vix, swing, dual momentum, episodic pivot and their overlays) | lab 131, 362, tear 247, 260, 278, 313, 316, 318, 393 | `daily_withheld`, `daily_file: false` | "no curve" on the list; no correlation row (with the note); NO_CURVE and the other empty texts on Overview, Returns, Risk; all finished figures still shown |
| E5 | Not tradable (none today) | lab 113-116, 309, tear 76, 177 | `tradable: false`, `not_tradable_reason` | No headline figure anywhere, dash + marker + reason, banner; not on the map or the common axis |
| E6 | In sample (2: `meanrev_index_etf`, `meanrev_etf_book`) | lab 120, tear 61, 240 | `in_sample`, `periods.oos.label` | "in sample" visible on tile, list, head, period switch, chart span, method |
| E7 | Overlay test with `against_base` (18) | lab 99, 121, 223, tear 204-216 | `variant_of`, `against_base` | Hidden from the list until asked; "vs unchanged" sub line; comparison table and link to the base; not in correlation, headline, pipeline and result counts |
| E8 | Retired record (40 of 49; 22 without overlays) | lab 135, tear 70 | `stage`, `audit.verdict: retire` | Listed, muted name, no stage chip on the strategy view |
| E9 | Missing tearsheet file | tear 29-33, 132-137 | `lab.strategies[].tearsheet_error` | View with name, result, audit, verdict text and "The full tearsheet is not available: <error> The leaderboard figures are shown on the Strategies page." (its wording names the old page, see Q6) |
| E10 | No benchmark prices (none today) | tear 56, 78, 152, 164, 385 | `benchmark.available: false` | Banner, "(no prices)", "no benchmark prices in this build" sub lines, no benchmark series, Regimes empty text |
| E11 | Synthetic benchmark (true in this local build) | lab 210, tear 77 | `lab.benchmark_synthetic`, `t.benchmark.synthetic` | Banner on every view that shows relative figures |
| E12 | Live config only, no record (`pairs_classic`) | lab 258, app 86-98, 502 | `man.strategies` not in `lab` | Listed under "Live config, not yet evaluated"; view with NO_RECORD block and the live content, no tearsheet tabs |
| E13 | Record that is also in the live config (10 today) | tear 40-41 | `man.strategies` | Extra tab "Live build" |
| E14 | Record without trade log (45), sensitivity (5), folds (7) | tear 39, 430-431, 509 | `trades`, `sensitivity`, `folds` | Trades tab absent; the cards absent or with their empty text, as today |
| E15 | Any missing figure | kit 2, 13-19 | null | A dash, never "undefined", "NaN" or "null" |

## Open points

| # | Point |
|---|---|
| Q1 | History results use other words for two test results ("Trails the benchmark", "Loses after costs", app 51) than every other place ("Trails benchmark", "Loses"). The honesty rule forbids rewording, so the Results tab keeps them unless the owner wants one set. |
| Q2 | History results rows give no metric name: an information ratio and a Sharpe ratio look alike (both signed with `sg2`); only the (i) says it can be either. |
| Q3 | Today's counts for "Test results" and "Pipeline" leave the overlay tests out (31 strategies: 10/10/6/5 and 22 retired), while `lab.verdict_counts` and `lab.stage_counts` count all 49. The tiles must compute like lab.js. The plan's "Log (59 entries)" counts `lab.log`; History counts the rows of `strategies[].history` (also 59 today). |
| Q4 | `docs/DASHBOARD.md` says the pairs panel shows half-life and a P&L chart; the code shows a z chart only, and half-life only for pairs_auto. It also says the headline names "which of the three checks" are missed; the code names k of n checks. This inventory follows the code. |
| Q5 | The live Research tab shows the deflated Sharpe as a percentage (app 441); everywhere else it is 0.xx. Kept as is unless the owner wants one format. |
| Q6 | The missing-tearsheet sentence points to "the Strategies page", which does not exist in the new design; changing it is a wording change for the lead to decide. |
| Q7 | Fields the live panels read but today's data lacks, so dashes show: qm `stats.open`, `.days_win`, `.days_loss`, `.share_pnl_top5pct`; qm `local_result.win_rate`, `.expectancy_r`. No record has `trades.r_multiple` or `scope_note`, none is `tradable: false`. |
| Q8 | Overlay tests are chosen by the leaderboard toggle; the map follows that toggle and the filters (dimmed points). With map and list as separate views, the shared state must be kept or the map needs its own toggle. |
| Q9 | The "Changed" column shows the later of `last_change.date` and `run_date`, but the note behind it is always `last_change.note`; no record differs that way today. |
| Q10 | `changelog.json` is not in this local build, so the Site changes tab shows its empty state locally. |
