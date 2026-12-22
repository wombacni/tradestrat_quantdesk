# Inventory: Markets (stage 2: Sectors and stocks, Rotation, exchange list, find, and the rows handed on)

This is the check list for "Nothing is dropped" (`docs/REDESIGN.md`) for stage 2. It covers what is shown today on the
"Sectors & stocks" tab (`#/m/sectors`), the sector view (`#/m/sector/<id>`), the stock view (`#/m/stock/<ticker>`), the
Rotation page (`#/m/rotation`), the header exchange list and the find box, and it lists the 73 stage 2 rows of
`inventory-desk-market.md` with their place. Walk it row by row.

**How to read it**

- Data paths: `index.` = `site/data/radar/index.json`, `file.` = `site/data/radar/<id>.json` (`market.json` for the whole
  market), `row.` = an entry of `file.rows[]`, `m.` = `site/data/market.json`. `h` = the chosen span (1D, 1W, 1M, 3M, 1Y).
- "Where today": ST = sectors tab, SV = sector view, MK = whole market (`#/m/sector/market`), KV = stock view,
  RO = Rotation, HD = header. Code lines are of `site/assets/`.
- "Sectors view" = `#/markets/sectors`, "Sector view" = `#/markets/sector/<id>`, "Stock view" = `#/markets/stock/<ticker>`,
  "Rotation view" = `#/markets/rotation`, "Hours view" = `#/markets/hours`, "Market view" = `#/markets/<ticker or yield key>`.
- Figures, formats, sorting rules and wording stay as today. Explanations go behind an (i), word for word. A missing
  figure is a dash.
- "Must build" marks a condition the new site has to meet. Points that need a decision are under "Open points".

**Totals**

| Group | Rows |
|---|---|
| S Sectors and stocks tab | 51 |
| T Sector view | 74 |
| K Stock view | 61 |
| O Rotation | 48 |
| X Exchange list | 11 |
| F Find box | 7 |
| E Stage 2 rows of the Desk and Market inventory | 73 |
| All | 325 |

## S. Sectors and stocks tab (`#/m/sectors`)

### Head, close note, controls

| # | Item (as labelled on the site) | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| S1 | Close note head: "Today’s / Yesterday’s / Last closing prices · <weekday day month>" (by the age of `asof` in Berlin) | ST, SV, MK, KV (`radar.js` 109-115) | `index.asof` | Sectors, Sector and Stock view, visible without a tap; "closing prices only" marker |
| S2 | Close note text: "Not live. All moves are measured up to this close and update once a day, about 45 minutes after the US close." | ST, SV, KV | `index.stale` false | Same views, behind an (i) (title "<which> closing prices") |
| S3 | Stale note: "A newer close is missing: the last update failed." (accent, never folded) | ST, SV, KV | `index.stale` | Same views, visible without a tap |
| S4 | "Synthetic data" marker | ST (pane head), SV, KV (meta line) | `index.synthetic` | Head tag of all three views and of the board tiles fed by the radar |
| S5 | Headline "<Sector> beat the S&P 500 by x points <over the span>." | ST (`radar.js` 122-126) | max of `index.sectors[].rel[h]` | Sectors view, sentence at the top; follows the span |
| S6 | Headline "No sector beat the S&P 500 <over the span>." | ST | top `rel[h]` <= 0 | Sectors view |
| S7 | Headline fallback "US sectors against the S&P 500" | ST | no `rel[h]` | Sectors view |
| S8 | Span words: "in the last session", "over the past week / month / 3 months / year"; stale: "on / in the week to / in the month to / in the 3 months to / in the year to <date>"; "is" becomes "was" | ST, SV, KV (`radar.js` 70-71) | `index.stale`, `index.asof` | Every sentence, empty state and aria label of the three views |
| S9 | Time span control 1D, 1W, 1M, 3M, 1Y (starts at 1M; choice kept across views) | ST | `index.horizons`, `sessions` | Sectors view, `seg` buttons; also sets sector and stock views |
| S10 | Figures switch "against S&P 500" / "absolute" | ST | `rel[h]` or `ret[h]` | Sectors view |
| S11 | (i) "Explain the sector rows": "One row per sector, sorted by the figure shown. The bar is the sector fund ..." | ST (`radar.js` 140) | text | (i) on the sector list, word for word; also on the "Sectors today" tile if it has an (i) |
| S12 | Keys on every switch and tab row: arrows, Home, End | ST, SV, KV (`radar.js` 74-102) | none | Keyboard on the new `seg` rows; see open point P1 |

### Sector rows

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| S13 | Column head "Sector" | ST (not on a phone) | none | Sectors view list head |
| S14 | Shared scale: "−x%" / "0" / "+x%" (absolute) or "−x" / "S&P +y%" / "+x" (relative) | ST | computed `axisScale` (95% of stocks and all bars fit; steps in `SCALES`); `index.market.ret[h]` | Sectors view list head; same scale rule |
| S15 | Column head "vs S&P" or "return" | ST | switch S10 | Sectors view list head |
| S16 | Column head "vs sector" (strongest, weakest) | ST | none | Sectors view list head |
| S17 | Rows sorted by the shown figure, best first; rows and marks move to the new place (none under reduced motion) | ST | `rel[h]` / `ret[h]` | Sectors view |
| S18 | Name (short name) | ST | `index.sectors[].short` / `.name` | Sectors view row |
| S19 | Bar of the sector fund from zero, up or down colour | ST | `rel[h]` / `ret[h]` | Sectors view row; "Sectors today" tile shows eleven bars |
| S20 | Centre line of the axis | ST | none | Sectors view row |
| S21 | One tick per stock of the sector on the same scale (hidden without a figure) | ST | `index.stocks.r[i][h]` minus `market.ret[h]` (relative) | Sectors view row |
| S22 | Blue tick: own move beyond twice its usual size | ST | `index.stocks.u[i]` bit 5+h | Sectors view row |
| S23 | Marker at the edge for stocks beyond the scale, left and right | ST | computed | Sectors view row |
| S24 | Number on an edge marker when several | ST | computed `off` | Sectors view row |
| S25 | Figure of the sector, signed, coloured (points, or % when absolute) | ST | `rel[h]` / `ret[h]` | Sectors view row |
| S26 | Share under the figure "n% ahead" (relative) or "n% up" (absolute) | ST | `sectors[].ahead[h]` / `.up[h]` | Sectors view row |
| S27 | On a phone the same share beside the name | ST | same | Sectors view row at 393 px (Must build: share visible on the phone) |
| S28 | Strongest stock against the sector fund: ticker and points, coloured, or "–" | ST | `sectors[].best[h]`; `stocks.r[i][h] − sector.ret[h]` | Sectors view row, also on a phone |
| S29 | Weakest stock, the same | ST | `sectors[].worst[h]` | Sectors view row |
| S30 | Row opens the sector with the span carried; spoken label "<name>: figure ... Strongest against the sector ..., weakest ... Open the sector." | ST | above | Row is a real link to `#/markets/sector/<id>/unusual/<h>`; same aria label |
| S31 | Legend "sector", "its stocks", "unusual" | ST | none | Sectors view legend |

### Outliers, chance line, states

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| S32 | Pane "Outliers" | ST | `index.lists` | Sectors view; address `#/markets/sectors/outliers` shows it first ("Unusual stocks" tile) |
| S33 | "data of <date>" beside the head when stale | ST | `index.stale`, `asof` | Sectors view outliers head, visible |
| S34 | Link "Whole market" | ST | none | Link to `#/markets/sector/market` |
| S35 | List switch: Unusual, Leaders, Laggards | ST | `index.lists.unusual`, `.leaders[h]`, `.laggards[h]` | Sectors view outliers |
| S36 | Note "vs S&P 500" | ST | none | Sectors view outliers |
| S37 | Unusual list, at most 8 rows (6 on a phone) | ST | `index.lists.unusual` | Sectors view outliers, same caps; "Unusual stocks" tile takes its names from here |
| S38 | Leaders list of the span | ST | `index.lists.leaders[h]` | Sectors view outliers |
| S39 | Laggards list of the span | ST | `index.lists.laggards[h]` | Sectors view outliers |
| S40 | Outlier row: company name and ticker, link to the stock | ST | `stocks.n`, `stocks.t` | Outlier row, real link |
| S41 | Outlier figure: points against the S&P 500 over h; blue when unusual, else up/down colour (spoken "unusual") | ST | `stocks.r[i][h] − market.ret[h]`, `stocks.u` | Outlier row |
| S42 | Reason line, part 1: the sector (short) | ST | `sectors[stocks.s[i]].short` | Outlier row second line |
| S43 | Reason, Unusual list: the note's why ("volume 2.4× normal", "weakest vs S&P 500, 1 week", ...) | ST | `index.notes[t].why` | Outlier row second line |
| S44 | Reason, Leaders and Laggards: "x.x× its usual size" for that list and span | ST | `index.listz.leaders[h]`, `.laggards[h]` (signed, shown without sign) | Outlier row second line |
| S45 | Reason, last part: first tag, if it differs from the why | ST | `index.notes[t].tags[0]` | Outlier row second line |
| S46 | Empty "Nothing stands out on this day." | ST | unusual list empty | Sectors view outliers |
| S47 | Empty "No stock is more than its usual swing ahead of / behind the index <over the span>." | ST | list empty | Sectors view outliers |
| S48 | Chance line "n of N stocks unusual" (hidden when not in the data) | ST | `index.chance.found[h]`, `universe.used` | Sectors view, under the outliers; also the figure of the "Unusual stocks" tile if it shows one |
| S49 | (i) "Unusual stocks": "n of N stocks moved more than twice their usual size against their sector ...; m on a typical day, about k if moves followed a bell curve. Some always look unusual by chance." (the typical part is left out when missing) | ST (`radar.js` 252-253) | `chance.found[h]`, `.typical[h]`, `.theory` | (i) on that line, word for word |
| S50 | No data: headline "Sector data is not in this build." and "Sector data appears after the next evening update." | ST | index missing or schema wrong | Sectors view quiet state; board tiles fed by the radar quiet or left out |
| S51 | No ticker tape and no live price on these three pages (closing prices only) | ST, SV, KV | none | Sectors, Sector and Stock view show no live price beside closing figures |

## T. Sector view (`#/m/sector/<id>`, including `market`)

### Head and navigation

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| T1 | Path "Market / Sectors & stocks / <name>" | SV, MK | `name` | View head title and Back button |
| T2 | Headline "<Sector> is n points ahead of / behind the S&P 500 <span>. x% of its stocks kept up with the sector." | SV (`radar.js` 365-368) | `sectors[].rel[h]`, `.ahead[h]`, `n` | Sector view, top sentence |
| T3 | Headline variant "... is level with the S&P 500 ..." | SV | rounds to 0.0 | Sector view |
| T4 | Headline "<Sector>: no figure for this span yet." | SV | `rel[h]` null | Sector view |
| T5 | Headline "The S&P 500 is up / down x% <span>. y% of N stocks did better than the index." | MK | `index.market.ret[h]`, `.beat[h]`, `.n` | Sector view `market` |
| T6 | Headline "The whole market: no figure for this span yet." | MK | `ret[h]` null | Sector view `market` |
| T7 | Time span control 1D to 1Y (also read from the address) | SV, MK | state, address | Sector view; `ctx.replace` keeps the address |
| T8 | Previous / next arrows, cycling through "Whole market" and the eleven sectors (spoken "Previous: X") | SV, MK | `index.sectors[]` | Sector view, 44 px buttons; tab and span kept |
| T9 | Select of sector (Whole market first) | SV, MK | same | Sector view, real select, 16 px or more |

### Five time spans

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| T10 | Block "Five time spans", columns 1D 1W 1M 3M 1Y, chosen one marked | SV, MK | span | Sector view table |
| T11 | Head note "<ETF> against SPY" (sector) or "N stocks" (market) | SV, MK | `sec.etf`, `market.n` | Block head |
| T12 | Row "Sector": return, coloured | SV | `sectors[].ret[]` | Table |
| T13 | Row "S&P 500": return | SV | `file.mret[]` | Table |
| T14 | Row "Difference": points | SV | `sectors[].rel[]` | Table |
| T15 | Row "Own move": points (only when the data has it) | SV | `sectors[].own[]` or `file.own[]` | Table |
| T16 | Row "× usual": signed multiple, blue from 2x | SV | `sectors[].z[]` | Table |
| T17 | Row "S&P 500" (market) | MK | `market.ret[]` | Table |
| T18 | Row "Rose": share of stocks with a gain | MK | `market.up[]` | Table |
| T19 | Row "Beat index" | MK | `market.beat[]` | Table |
| T20 | (i) sector: "1D, 1W, 1M, 3M and 1Y are 1, 5, 21, 63 and 252 trading days. Returns include dividends. Differences and own moves ..." plus the `howSized` text | SV (`radar.js` 331, 294) | text | (i) on the table, word for word |
| T21 | (i) market: "1D, 1W, 1M, 3M and 1Y are ... “Rose” is the share of stocks with a gain ..." | MK (`radar.js` 330) | text | (i) on the table of `market` |

### Relative line

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| T22 | Chart "Against the S&P 500" (not on the market): sector fund / SPY set to 100, filled | SV | `file.line.d` / `.w`, `file.days` / `weeks` | Sector view chart |
| T23 | Base line at 100 | SV | fixed | Chart |
| T24 | End value at the line's end; axis with one decimal only when the range is under 4 | SV | computed | Chart |
| T25 | Words "the past month / 3 months / year", "..., 1 day / 1 week marked"; stale "the ... to <date>" | SV | span, `stale` | Chart head |
| T26 | Short spans show a month with the last 1 or 5 days shaded and labelled "1 day" / "1 week" | SV | `days` | Chart |
| T27 | Date axis, crosshair with date and value | SV | `days`, `line` | Chart, touch and mouse |
| T28 | (i): "The sector fund divided by the S&P 500 fund, set to 100 ..." | SV (`radar.js` 336) | text | (i) on the chart |
| T29 | Empty "No line in this build."; spoken "<name> against the S&P 500 over ...: from 100 to x." | SV | `file.line` missing | Chart state and aria label |

### Scatter "Short against long"

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| T30 | Title "Short against long"; one dot per stock | SV, MK | `file.rows[]` (market: `index.stocks`) | Sector view scatter |
| T31 | Switch "sector" (market: "own sector") / "market"; market starts on "market" | SV, MK | `r.s`, `file.mret`, `sector.ret` | Scatter control |
| T32 | X axis "3 months vs sector / market, points →", signed, no decimals | SV, MK | `ret[3]` minus base | Scatter |
| T33 | Y axis "1 week vs sector / market, points ↑" | SV, MK | `ret[1]` minus base | Scatter |
| T34 | Zero lines and grid | SV, MK | fixed | Scatter |
| T35 | Corner words "weak week, weak quarter", "weak week, strong quarter", "strong week, weak quarter", "strong week, strong quarter" | SV, MK | fixed | Scatter |
| T36 | Unusual dots blue and larger | SV, MK | sector: `row.z` / `zm` [1] or [3]; market: `stocks.u` bits 1 and 3 | Scatter |
| T37 | Ticker labels: all unusual (sector), the 12 furthest out (market); leader line when far; smaller dots when over 150 stocks | SV, MK | computed | Scatter |
| T38 | Tooltip: name · ticker, "3 months", "1 week" (points) | SV, MK | rows | Scatter tooltip |
| T39 | Mouse click opens the stock; on touch first tap selects (ring), "Open", second tap opens | SV, MK | ticker | Scatter (hover never the only way) |
| T40 | Spoken and hidden text: "n stocks, 3-month and 1-week difference ... Unusual, furthest out first: ..." / "None is unusual." | SV, MK | computed | aria label and `sr` paragraph |
| T41 | (i): "Each dot is a stock: to the right, ahead over 3 months ... then tap again to open the stock." | SV, MK (`radar.js` 339) | text | (i) on the scatter |
| T42 | Empty "No figures in this build." | SV, MK | no rows | Scatter state |

### Stock lists

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| T43 | Tab "Unusual" (default) | SV, MK | `file.lists.unusual` | Sector view tabs; address `.../unusual/<h>` |
| T44 | Tab "Leaders" (of the span) | SV, MK | `file.lists.leaders[h]` | `.../leaders/<h>` |
| T45 | Tab "Laggards" | SV, MK | `file.lists.laggards[h]` | `.../laggards/<h>` |
| T46 | Tab "Largest" | SV, MK | `file.lists.largest` | `.../largest/<h>` |
| T47 | Switch "against sector" / "against market" (choice kept apart for sectors and market; market starts on market) | SV, MK | `row.z` / `zm`, bases | Sector view list control |
| T48 | List note "Behaving unlike themselves: a large move, heavy volume or a jump in volatility." | SV, MK (`radar.js` 476) | text | Inside the list's (i) |
| T49 | List note "Furthest ahead of the sector / S&P 500 <span>, by at least their usual swing." | SV, MK | span | Inside the list's (i) |
| T50 | List note "Furthest behind ..." | SV, MK | span | Inside the list's (i) |
| T51 | List note "The largest companies by index weight." | SV, MK | text | Inside the list's (i) |
| T52 | Sentence after the note "Figures are differences to the sector / market in points." | SV, MK | switch | Inside the list's (i) |
| T53 | (i) "How to read this list": definitions Stock, vs line, 1D to 1Y, Volume, Volatility, Why listed, Blue | SV, MK (`radar.js` 345-353) | text | (i) on the list, word for word |
| T54 | Column "Stock": company name (link) and ticker | SV, MK | `row.n`, `row.t` | List; sticky first column; row opens the stock |
| T55 | Up to two tags under the name (not the one equal to why) | SV, MK | `row.tags` | List |
| T56 | Column "vs sector" / "vs market": small relative line with dashed rule at the start | SV, MK | `row.line`, `file.line` (stock/sector x sector/market) | List line column (on the market: "vs market") |
| T57 | Column 1D: difference in points, blue from 2x usual (spoken "unusual") | SV, MK | `row.ret[0]` minus base, `z[0]` | List |
| T58 | Column 1W | SV, MK | `[1]` | List |
| T59 | Column 1M | SV, MK | `[2]` | List |
| T60 | Column 3M | SV, MK | `[3]` | List |
| T61 | Column 1Y | SV, MK | `[4]` | List (today hidden at 641-1179 px unless chosen; Must build: all five reachable at every width) |
| T62 | Chosen span's column marked (phone: large figure at the top right of the row) | SV, MK | span | List |
| T63 | Column "Volume": "x.x×", blue from 2x | SV, MK | `row.rv` | List (today on a phone only when sorted by volume) |
| T64 | Column "Volatility": gauge on the past year, "nth percentile of the past year" | SV, MK | `row.volp` | List (today on a phone only when sorted by volatility, then also "percentile n") |
| T65 | Column "Why listed", Unusual and Largest: the why | SV, MK | `row.why` | List |
| T66 | "Why listed", Leaders and Laggards: "x.x× its usual size [against the sector / market]" (the suffix when the switch differs from home) | SV, MK | `row.z[h]`, market view `row.zm[h]` | List |
| T67 | Sort by a column head: stock, five spans, volume, volatility; click again reverses; arrow ↑ ↓, `aria-sort`; names A to Z first, figures high first; missing last | SV, MK | the column | List head buttons |
| T68 | Sort select "As listed, By 1D, By 1W, By 1M, By 3M, By 1Y, By volume, By volatility, By name" (today phone only) | SV, MK | same | Sector view, real select on the phone |
| T69 | "As listed" order of the file; sort reset when the tab or sector changes | SV, MK | `file.lists` | Same rule |
| T70 | Cap 20 rows (10 on a phone), "Show all N" / "Show fewer"; stays open while re-sorting | SV, MK | list length | List |
| T71 | Empty "No stock in this sector / in the index meets this <span>." | SV, MK | list empty | List state |

### Missing states

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| T72 | "The sector radar is not in this build." with "Back to sectors and stocks" | SV, KV | index missing | `ctx.missing`, link to Sectors view |
| T73 | "No sector called “x” in the radar." / "This address names no sector." | SV | address | Sector view missing state |
| T74 | "The details for <sector> are not in this build." | SV | `radar/<id>.json` fails | Sector view missing state |

## K. Stock view (`#/m/stock/<ticker>`)

### Head

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| K1 | Path "Market / Sectors & stocks / <sector> (link) / <name>" | KV | sector, name | View head, link to the sector, Back |
| K2 | Headline "<Name> is n points ahead of / behind / level with its sector <span>." | KV (`radar.js` 649-657) | `row.ret[h] − file.ret[h]` | Stock view top sentence |
| K3 | Added "Its own move is x.x× its usual size." (same sign as the difference) | KV | `row.z[h]` beyond 2 | Stock view |
| K4 | Added "Allowing for how it usually moves with the sector, that is better / worse than expected, by x.x× its usual size." (opposite sign) | KV | `row.z[h]` | Stock view |
| K5 | Headline "<Name>: no figure for this span." | KV | difference null | Stock view |
| K6 | Name | KV | `stocks.n` | Stock view head |
| K7 | Ticker | KV | `stocks.t` | Stock view head |
| K8 | "last close $x" (left out without a price) | KV | `row.last` | Stock view id line |
| K9 | "x% of the index" (two decimals below 1) | KV | `row.w` | Stock view id line |
| K10 | Description sentence, clamped to 3 lines with "More" | KV | `row.say` | Stock view; open text to be folded (clamp or (i)), word for word |
| K11 | Tags | KV | `row.tags[]` | Stock view tags |
| K12 | "On the lists: unusual, leader over 1 week and 1 month, laggard over ..., among the largest" | KV (`radar.js` 583-597) | `row.in[]` | Stock view |
| K13 | "... in the whole market: ..." / "In the whole market: ..." | KV | `row.in[]` with `market:` | Stock view |
| K14 | Time span control 1D to 1Y (also from the address) | KV | state | Stock view |
| K15 | Close note and "Synthetic data" (as S1-S4) | KV | `index.asof`, `stale`, `synthetic` | Stock view head |
| K16 | Merged share class in the address opens the kept one (GOOG) | KV | `index.alias` | Route `#/markets/stock/<t>` resolves aliases |

### Relative line

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| K17 | Chart "Relative line": solid line against the sector, set to 100 | KV | `row.line` | Stock view chart |
| K18 | Dashed line against the S&P 500 | KV | `row.line` x `file.line` | Stock view chart |
| K19 | Legend "against sector", "against S&P 500"; tap hides a line | KV | none | Legend with buttons |
| K20 | End values, base line at 100, shaded "1 day" / "1 week", span words | KV | computed | Stock view chart |
| K21 | Crosshair: date and both values | KV | `file.days` / `weeks` | Stock view chart |
| K22 | (i): "The share price divided by the sector fund (solid) and by the S&P 500 fund (dashed) ..." | KV (`radar.js` 622) | text | (i) on the chart |
| K23 | "No price line today: lines are published only for stocks on one of the sector’s lists." | KV | `row.line` null | Stock view, in place of the chart (keep it short and visible) |
| K24 | Spoken "<name> relative line over ...: against the sector from 100 to x, against the S&P 500 from 100 to y." | KV | computed | aria label |

### Five time spans

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| K25 | Block "Five time spans", note "differences in points", chosen column marked | KV | span | Stock view table |
| K26 | Row "Stock": return | KV | `row.ret[]` | Table |
| K27 | Row "Sector": return | KV | `file.ret[]` | Table |
| K28 | Row "vs sector": points | KV | difference | Table |
| K29 | Row "Own move" (against the sector), blue when far | KV | `row.own[]`, `row.z[]` | Table |
| K30 | Row "× usual" (sector): signed, blue from 2x | KV | `row.z[]` | Table |
| K31 | Row "S&P 500": return, ruled off | KV | `file.mret[]` | Table |
| K32 | Row "vs market": points | KV | difference | Table |
| K33 | Row "Own move" (against the market) | KV | `row.ownm[]`, `row.zm[]` | Table |
| K34 | Row "× usual" (market) | KV | `row.zm[]` | Table |
| K35 | Small bar under each "× usual", from the middle to 4×, marks at ±2×, blue when far | KV | `row.z`, `row.zm` | Table cells |
| K36 | (i): "1D, 1W, 1M, 3M and 1Y are ... howSized("its sector (or the market)") ... The small bar runs to 4×, with marks at 2×." | KV (`radar.js` 625, 294) | text | (i) on the table |

### Risk

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| K37 | "A normal day now" ±x.x%, blue when 2x the usual or more | KV | `row.vol21`, `vol252` | Stock view Risk cells |
| K38 | Sub: "close to close, past month · usually ±x.x%" | KV | `row.vol252` | Same cell |
| K39 | "Volatility, past year" n% | KV | `row.volp` | Risk cells |
| K40 | Sub: "percentile of its own past year" | KV | none | Same cell |
| K41 | Gauge of that percentile | KV | `row.volp` | Same cell |
| K42 | "Beta to the market" | KV | `row.betam` | Risk cells |
| K43 | Sub: "to the sector x" | KV | `row.beta` | Same cell |
| K44 | "Drawdown now" | KV | `row.dd` | Risk cells |
| K45 | Sub: "worst of the year x%" | KV | `row.mdd` | Same cell |
| K46 | "Average daily range" x.x% | KV | `row.atr` | Risk cells |
| K47 | Sub: "from the day’s low to its high, average of 14 days" | KV | none | Same cell or (i) |
| K48 | "95% one-day loss" | KV | `row.var95` | Risk cells |
| K49 | Sub: "on 1 day in 20 it lost more than x%" | KV | `row.var95` | Same cell |
| K50 | "Relative volume" x.x×, blue from 2x | KV | `row.rv` | Risk cells |
| K51 | Sub: "past week against usual" | KV | none | Same cell |
| K52 | "50-day average" distance % | KV | `row.d50` | Risk cells |
| K53 | Sub: "±x daily ranges" | KV | `row.a50` | Same cell |
| K54 | "200-day average" distance % | KV | `row.d200` | Risk cells |
| K55 | Sub: "±x daily ranges" | KV | `row.a200` | Same cell |
| K56 | "52-week range" n% | KV | `row.p52` | Risk cells |
| K57 | Sub: small bar with mark, ends "low" and "high" | KV | `row.p52` | Same cell |
| K58 | On a phone the first 6 figures, then "All figures (10)" / "Fewer figures" | KV | none | Stock view, same cap |
| K59 | (i) "Short definitions": "A normal day: ... 52-week range: 0% is the low, 100% the high." | KV (`radar.js` 628) | text | (i) on Risk, word for word |

### Missing states

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| K60 | "No stock called “x” in the radar." / "This address names no stock." | KV | address | Stock view missing state |
| K61 | "The details for <name> are not in this build." | KV | no row in the sector file | Stock view missing state |

## O. Rotation page (`#/m/rotation`)

### Head and map

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| O1 | Headline "A and B lead; C and D lag." | RO (`market.js` 165-170) | `m.sectors[]` by `score`, `m.short_names` | Rotation view top sentence |
| O2 | Headline fallback "Sector rotation" | RO | fewer than 4 sectors | Rotation view title |
| O3 | "Updated <date · time>" and "Synthetic data" | RO | `m.data_quality.asof_newest`, `m.synthetic` | Rotation view head |
| O4 | "Rotation map", note "vs S&P 500 · 8 weeks" | RO | `m.rotation[]` | Rotation view block; "Rotation" tile (Desk and Markets) |
| O5 | Four quadrants with names and tints: Improving, Leading, Lagging, Weakening | RO (`charts.js` 457-528) | fixed, centre (100, 100) | Rotation view map |
| O6 | Centre lines, no tick figures; extent at least ±0.6, set per axis from the heads | RO | `rotation[].x`, `.y` | Map, same layout rule |
| O7 | Axis "Relative strength vs S&P 500 →" | RO | none | Map |
| O8 | Axis "Gaining momentum →" | RO | none | Map |
| O9 | One head dot per sector, coloured by quadrant | RO | `rotation[].x`, `.y`, `.quadrant` | Map (tile: eleven dots) |
| O10 | Labels with short names, with a leader line when pushed away | RO | `m.short_names` | Map |
| O11 | Trail: smooth line and dots through the last 4 tail points and the head, last step stronger, clipped | RO | `rotation[].tail` | Map |
| O12 | Tooltip: "<full name> · <ticker>" | RO | `assets[].name`, `rotation[].ticker` | Map tooltip |
| O13 | Tooltip "Phase" | RO | `.quadrant` | Map tooltip |
| O14 | Tooltip "Rel. strength" (x − 100, two decimals) | RO | `.x` | Map tooltip |
| O15 | Tooltip "Momentum" (y − 100) | RO | `.y` | Map tooltip |
| O16 | Selection: hover or focus brings a trail forward and dims the rest; tap holds it, tap again or elsewhere or Esc releases; Enter/Space from keyboard | RO | none | Map (tap works without hover) |
| O17 | Spoken label per sector "<name>: <quadrant>, relative strength x, momentum y" | RO | same | Map targets |
| O18 | (i): "Right = the sector is beating the S&P 500 on trend. Up = that lead is growing ... Tap a sector to hold its tooltip." | RO (`market.js` 500) | text | (i) on the map |

### Flows

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| O19 | "Flows", note: time of the sector prices, else "ranked" | RO | `priceTime(first sector asset)` | Rotation view block head |
| O20 | Order by score, highest first | RO | `m.sectors[].score` | Flows list |
| O21 | Column "Sector": quadrant dot and short name | RO | `quadrant`, `short_names` | Flows list |
| O22 | Small line "<ticker> · <quadrant>" | RO | `ticker`, `quadrant` | Flows list |
| O23 | Column "vs S&P": 1 day, coloured | RO | `sectors[].rel_1d` | Flows list |
| O24 | Small line "5D x%" | RO | `rel_5d` | Flows list |
| O25 | Column "Share": change of dollar volume share in "pp" | RO | `shift` | Flows list |
| O26 | Column "Activity" x.x×, blue from 1.5 (hidden today below 640 px) | RO | `tod_rvol`, else `rvol` | Flows list (Must build: reachable on the phone) |
| O27 | Row opens that sector's volatility detail | RO | `ticker` | Real link to the Market view |
| O28 | (i): "Ranked by the return of the last session vs the S&P 500 plus the change in share of sector dollar volume ... Activity = volume vs normal for this time of day." | RO (`market.js` 502) | text | (i) on Flows |

### Intraday

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| O29 | Title "Today vs S&P 500", or "Last session vs S&P 500" when the bars are not from today (Berlin) | RO | `m.intraday.session`, `last_bar` | Rotation view block |
| O30 | Note: "<date> · " when old, then last bar time and zone | RO | same | Block head |
| O31 | Six lines: three leaders and three laggards, short names | RO | `intraday.leaders`, `.laggards`, `.rel[t]` | Intraday chart |
| O32 | Legend with a button per line (hide / show) | RO | same | Chart legend |
| O33 | Zero line, axis in %, end value of each line | RO | computed | Chart |
| O34 | Time axis in Berlin time | RO | `intraday.times` converted | Chart |
| O35 | Crosshair: time with zone and all six values | RO | `intraday.rel` | Chart, touch and mouse |
| O36 | (i): "Each sector's return since yesterday's close minus the S&P 500's ... Refreshed every 30 minutes during US trading hours." | RO (`market.js` 511) | text | (i) on the chart |
| O37 | Empty "No intraday bars in this build." | RO | `intraday` missing | Chart state |

### Risk appetite and states

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| O38 | "Risk appetite", note "5 days" | RO | `m.spreads[]` | Rotation view block |
| O39 | Spread name | RO | `spreads[].name` | Spread rows |
| O40 | Legs "<long> vs <short>": names joined with " + ", or "Cyclicals" / "Defensives" for more than three | RO | `.long`, `.short` | Spread rows |
| O41 | 5-day change, coloured | RO | `.d5` | Spread rows |
| O42 | Small line "1D x%" | RO | `.d1` | Spread rows |
| O43 | Bar of how unusual the 5-day move is, from the middle, ends at 3σ | RO | `.z5` | Spread rows |
| O44 | Word "typical" (below 1) | RO | `abs(z5)` | Spread rows |
| O45 | Word "notable" (1 to below 2) | RO | `abs(z5)` | Spread rows |
| O46 | Word "rare" (2 and more, accent) | RO | `abs(z5)` | Spread rows |
| O47 | (i): "Long/short spreads. The bar shows how unusual the 5-day move is ... Beyond 2σ is rare." | RO (`market.js` 512) | text | (i) on the block |
| O48 | "No market data in this build yet." | RO | `market.json` fails | Rotation view and tile quiet state |

## X. Header exchange list

The list is already built as the Hours view (stage 1, `site/next/assets/hours.js`); rows below prove the whole popover is covered.

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| X1 | Button: green dot and "n open" (phone: count only) | HD (`exchange-list.js`) | computed `exchangeStatus` | "Exchanges" tile (Desk) and "Trading hours" tile (Markets board) |
| X2 | All closed: grey dot, "0" / "all closed" | HD | computed | Same tiles |
| X3 | Spoken "Exchanges: n of 10 open / all closed. Show the list" | HD | computed | Tile label |
| X4 | List head "Exchanges" and "HH:MM Berlin" | HD | computed | Hours view head ("Trading hours", tag "n of 10 open") and time line |
| X5 | Group "Open", soonest close first | HD | computed | Hours view |
| X6 | Group "Closed", soonest opening first | HD | computed | Hours view |
| X7 | Row: exchange id and city, green or grey dot (ten exchanges) | HD | `EXCHANGES` | Hours view |
| X8 | Row: "closes HH:MM" / "opens Mon HH:MM" | HD | computed | Hours view |
| X9 | "All times are Berlin time. Public holidays are not modelled." | HD | text | Hours view |
| X10 | Refresh every 30 seconds | HD | computed | Tiles and Hours view |
| X11 | Popover or bottom sheet: open by click or hover, close by Esc, outside tap, swipe down | HD | none | Replaced by the full view with its close, Esc, Back and pull |

## F. Find box: sectors and stocks

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| F1 | Exact ticker opens the stock, unless the word is the first word of a market's name ("dow") | HD (`app.js` 575-585) | `index.stocks.t`; market names | Brand menu search, same order, to `#/markets/stock/<t>` |
| F2 | Ticker compared without case, spaces, dots, hyphens, apostrophes (BRK.B = brk-b) | HD (`radar.js` 38) | `stocks.t` | Same `norm` rule |
| F3 | Alias: merged share class (GOOG) opens the kept one | HD | `index.alias` | Search |
| F4 | Nickname "google" finds Alphabet, "facebook" finds Meta | HD (`radar.js` 39) | fixed | Search |
| F5 | Name: first a name that starts with the text | HD | `stocks.n` | Search (after markets and strategies, as today) |
| F6 | Name: then a name that contains it (3 letters or more) | HD | `stocks.n` | Search |
| F7 | Sector names: typing a sector finds its fund among the markets (`short_names`, asset name); there is no direct hit for a radar sector | HD (`market.js` 351-361, 471-481) | `m.short_names`, `assets[].name` | Search opens the Market view of the fund; a sector view entry may be added (see open point P2) |

## E. Stage 2 rows of `inventory-desk-market.md`

Data fields and wording are in that file under the same number. All 73 rows are listed.

| # | Item | Where today | Data field | Where in the new design |
|---|---|---|---|---|
| D24 | Sector breadth: "n/11 up" | OV | as D24 there | "Sectors today" tile: n of 11 up |
| D25 | Sector breadth: best sector | OV | as D25 there | "Sectors today" tile: strongest, with 1-day change |
| D26 | Sector breadth: worst sector | OV | as D26 there | "Sectors today" tile: weakest, with 1-day change |
| D27 | Sector breadth: time label | OV | as D27 there | "Sectors today" tile time label |
| D30 | Tabs Top moves, Equities, Commodities, Rates, FX, Sectors | OV | as D30 there | Market list tabs `top equities commodities rates fx sectors`; empty tab hidden |
| D31 | Badge: count of moves 2x or more | OV | as D31 there | Market list, badge on the Top moves tab; figure on the "Against a normal day" tile |
| D32 | Top moves rows and order | OV | as D32 there | Market list `/top`: same order and caps; "Against a normal day" tile opens it |
| D33 | Small line "headline", "index", ... (Top moves) | OV | as D33 there | Market list `/top`, under the name |
| D34 | Small line "US", "Eurozone", ... (other tabs) | OV | as D34 there | Market list other tabs, under the name |
| D35 | Column name | OV | as D35 there | Market list, sticky first column |
| D36 | Column "Last" | OV | as D36 there | Market list, column Last |
| D37 | Time label under "Last" | OV | as D37 there | Market list, under Last (green when live) |
| D38 | Column "1 day" | OV | as D38 there | Market list `/top`, column 1 day |
| D39 | Period 1 day, 1 week, 1 month, This year | OV | as D39 there | Market list period buttons, address `/<tab>/<1d,5d,20d,ytd>` (Equities, Commodities, FX) |
| D40 | Same period for yields, in bp | OV | as D40 there | Market list `/rates`, period buttons |
| D41 | Column "vs a normal day" dot | OV | as D41 there | Market list column; "Against a normal day" tile |
| D42 | Multiple "1.7×" | OV | as D42 there | Market list column, also on the phone or in the row |
| D43 | "No move is beyond twice a normal day." | OV | as D43 there | Market list `/top`, under the rows |
| D44 | Sectors tab: bar behind · ahead | OV | as D44 there | Market list `/sectors`, bar column |
| D45 | Sectors tab: figure against S&P 500 | OV | as D45 there | Market list `/sectors`, figure column |
| D46 | Sectors tab: period 1, 5, 20 days | OV | as D46 there | Market list `/sectors`, period buttons `1d 5d 20d` |
| D47 | Sectors tab: sorted best first | OV | as D47 there | Market list `/sectors`, same sort |
| D48 | "!" marker for flagged prices | OV | as D48 there | Market list rows; "All assets" rows and board tiles that name a flagged market |
| D49 | (i) "These figures" | OV | as D49 there | (i) on the market list, word for word |
| D50 | Selecting rows | OV | as D50 there | Replaced: each row is a link to the Market view |
| D94 | Keys: / find, arrows, Esc | OV | as D94 there | `/` and Esc exist; left/right on market list tabs, up/down on rows |
| V55 | "All assets" list, data order | VD | as V55 there | All assets view `#/markets/volatility`; reached by the "Volatility" tile |
| V56 | Group chips All ... Volatility | VD | as V56 there | All assets view `#/markets/volatility`, group pills, address `/<group>` |
| V57 | Row: name and ticker | VD | as V57 there | All assets row |
| V58 | Row: level badge | VD | as V58 there | All assets row |
| V59 | Row: 1-day change | VD | as V59 there | All assets row |
| V60 | Row: multiple of a normal day | VD | as V60 there | All assets row |
| V61 | Range bar: normal band | VD | as V61 there | All assets row range bar; "Volatility" tile draws each asset in its 1-year range |
| V62 | Range bar: average tick | VD | as V62 there | All assets row range bar |
| V63 | Range bar: dot now | VD | as V63 there | All assets row range bar |
| V64 | Row: "±x.xx%/day" | VD | as V64 there | All assets row |
| V65 | (i) on how to read a row | VD | as V65 there | (i) on All assets view |
| V66 | First 12 rows on a phone, "Show all N" | VD | as V66 there | All assets view, same cap |
| V67 | Chosen row and switching detail | VD | as V67 there | Replaced: row links to the Market view; Back returns |
| H6 | Search order ticker, market, strategy, stock name | ALL | as H6 there | Brand menu search (rows F1-F7) |
| H22 | Tape group labels | OV, VD | as H22 there | Covered by market list tabs, All assets group pills and board market tiles |
| H23 | Tape Equities: name, last, change | OV, VD | as H23 there | Market list `/equities` (Last and 1 day) |
| H24 | Tape SPY, QQQ, IWM, DIA | OV, VD | as H24 there | All assets view, group US ETFs: row gets "last value and time label" |
| H25 | Tape VIX: last, % change | OV, VD | as H25 there | All assets view, VIX row with last value and time label |
| H26 | Tape eleven sector funds: last, change | OV, VD | as H26 there | All assets view, group Sectors: rows with last value and time label |
| H27 | Tape five yields: level, bp | OV, VD | as H27 there | Market list `/rates` (Last, 1 day in bp) |
| H28 | Tape Dollar index | OV, VD | as H28 there | All assets view (row with last value) and market list `/fx` if listed there |
| H29 | Tape Commodities | OV, VD | as H29 there | Market list `/commodities`; commodity market tiles on the board |
| H30 | Tape time label when not live | OV, VD | as H30 there | Under Last in the market list; "last value and time label" on All assets rows and on board tiles |
| R1 | Signals: number of notes | old OV | as R1 there | "Signals" board tile |
| R2 | Note title | old OV | as R2 there | Signals view `#/markets/signals` |
| R3 | Note detail | old OV | as R3 there | Signals view |
| R4 | Kind rotation | old OV | as R4 there | Signals view |
| R5 | Kind spread | old OV | as R5 there | Signals view |
| R6 | Kind vol: VIX curve inverted | old OV | as R6 there | Signals view |
| R7 | Kind corr | old OV | as R7 there | Signals view |
| R8 | Kind volume | old OV | as R8 there | Signals view |
| R9 | Empty "Quiet tape. Nothing unusual." | old OV | as R9 there | Signals tile (short) and Signals view |
| R10 | (i) on what is shown | old OV | as R10 there | (i) on Signals view |
| R11 | "Typical S&P 500 day" ±x.xx% | old OV | as R11 there | "Backdrop" tile and Backdrop view `#/markets/backdrop` |
| R12 | Its gauge | old OV | as R12 there | Backdrop tile and view gauge |
| R13 | Sub line level and normal month | old OV | as R13 there | Backdrop view |
| R14 | VIX value | old OV | as R14 there | Backdrop tile and view |
| R15 | VIX gauge | old OV | as R15 there | Backdrop tile and view gauge |
| R16 | "implies ±x% a day" | old OV | as R16 there | Backdrop view |
| R17 | "· curve inverted" | old OV | as R17 there | Backdrop view |
| R18 | "Sectors moving together" level | old OV | as R18 there | Backdrop tile and view |
| R19 | Its gauge | old OV | as R19 there | Backdrop tile and view gauge |
| R20 | Sub line: macro / stock picker / usual | old OV | as R20 there | Backdrop view |
| R21 | "Above 50-day average" share | old OV | as R21 there | Backdrop tile and view, number only |
| R22 | Sub line: broad rally / weakness / mixed | old OV | as R22 there | Backdrop view |
| R23 | Gauge drawing, aria, end labels | old OV | as R23 there | Backdrop view gauges |
| R24 | (i) on how to read gauges | old OV | as R24 there | (i) on Backdrop view |

## Open points

| # | Point |
|---|---|
| P1 | Arrow keys: on the sector pages every control takes arrows, Home and End; on the overview arrows switch tabs and rows (D94). The plan does not say whether the new `seg` buttons keep this. |
| P2 | The find box finds no radar sector directly (F7); `REDESIGN.md` says search finds sectors. Decide whether "Technology" opens the fund's Market view (today) or the Sector view. |
| P3 | Addresses: `#/markets/list/<tab>/<period>` has `ytd`, which the Sectors tab does not offer (1, 5, 20 days only); the address needs a fallback. The list's period names (1d 5d 20d) differ from the radar spans (1d 1w 1m). |
| P4 | Two sector measures stay side by side: `m.sectors[].rel_1d/5d/20d` (today's prices: list tab, Rotation flows) and `radar` `rel[h]` (closing prices: Sectors view). The "Sectors today" tile is listed by the plan as bars against the S&P 500 and also gets D24-D27 (n of 11 up, strongest, weakest from `m.assets`). Decide which source the tile's bars use and label its time. |
| P5 | The Flows note shows a live time while the Sectors views say closing prices only; keep each block's own time label. |
| P6 | Spread with `z5` null: no bar, but the word reads "typical" (`market.js` 516). Kept as is unless the owner wants a dash. |
| P7 | Widths hide things today: Activity below 640 px (O26), column 1D (or 1Y) at 641-1179 px, Volume and Volatility on a phone unless sorted (T61, T63, T64). The new views should show all of them (scroll box with sticky first column). |
| P8 | In `radar/index.json` and shown nowhere: `schema`, `generated_at`, `source`, `status.*`, `universe.name`, `.holdings_asof`, `.members`, `.companies`, `.coverage`, `.left_out`, `.left_out_counts`, `base[]`, `sectors[].weight`, `.n`, `.vol21`, `.volp`, `market.best`, `market.worst`. |
| P9 | In the radar sector files and shown nowhere: `file.risk` (19 figures for the sector fund itself), `file.weight`, and per row `ewma`, `dn`, `rvz`, `volz`, `score`. `rotation[].tail` has 8 points, the map draws the last 4. |
| P10 | In `market.json` and shown nowhere on the Rotation page: `spreads[].d20`, `spreads[].series` (a year of dates and values), `intraday.bars`, `.bench_return`, `.rel_last`, `.balance`, `.tod_rvol.SPY`, `sectors[].balance`, `.share` (only `shift` is shown). None is required by "Nothing is dropped"; listed so that it is a decision. |
| P11 | The Rotation map note says "8 weeks" while the drawn trail has 4 steps of the tail. Wording is kept; worth a check against the engine. |

## Check of 22 Dec 2026 (stage 2 built)

All 325 rows have their place in `site/next/`; none is deferred. How they were checked: the views were opened in the
browser at 320, 393, 768, 1024 and 1440 px with local (synthetic) data; the sentences, figures, lists and sort orders
of the sector pages were compared with the output of `radar.js` in node; all explanation, label and empty-state texts
were compared with the source by script. States the local data does not hold (stale radar, live and flagged prices, no
signals, rare and notable spreads, 528 stocks) were produced by changing the loaded data in the page.
Spoken labels (aria) and the missing-file states were checked in the code only.

Present in another form than today:

| Row | Now |
|---|---|
| T1, K1 (path) | View title, Back, and links "All sectors" and to the sector |
| D50, V67 (selected row) | A row opens the Market view |
| D94 (arrow keys) | Left and right move the tabs of the market list, arrows move every switch; up and down are Tab |
| H22 to H30 (moving tape) | Rows of the market list and of "All assets", which got the last value and its time |
| S37 (6 outliers on a phone) | 8 at every width |
| O9, O21 (quadrant colours) | Neutral dots and a small four-field mark; Leading green, Lagging red |
| O26 (Activity from 1.5x in the accent) | Bold; the accent stays reserved for 2x and more |
| X11 (popover) | Full view |

Decisions on the open points: P1 arrows, Home and End work on every switch. P2 search lists both the fund and the
sector page. P3 an unknown tab or period falls back to the first. P4 the tile "Sectors today" uses today's prices with
their time, the Sectors view closing prices with their date. P7 every column is reachable at every width.
