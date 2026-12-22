# trend_restart: readings of the frozen text, fixed before the first figure

Written on 22 December 2026 before any return, D or Sharpe ratio was computed. Frozen file: hash 4cd7eae3180a, rulings S1.
"Move": could the choice move a verdict? Judged from the size of the difference in days or cost, not from a result. None is judged able to, so the work goes on with the stricter or more literal reading.

| | Text | Reading taken | Other reading | Move |
|---|---|---|---|---|
| 1 | Reset "with the current v on the first session of each month" | The trade fills at the close of the market's first session F of the month, with v through F-1 (the project's fill-day convention). F is a fill day like any other | v of F itself (would be lag 0), or fill one session later | no |
| 2 | "126 sessions held", signal at t, fill at t+1 | Filled at f, the exit signal comes at the close of f+126, sold at f+127 | sold at f+126 | no |
| 3 | Exit conditions, from when | From the close of the fill day f on. A break of the low between signal and fill is acted on at f | from the signal day, cancel the order | no |
| 4 | "Held or already ordered" at t | From the signal day through the day before the exit fills. At the close at which the exit fills the market is flat again, so a signal of that close is taken | also ignored on that day | no |
| 5 | Start of a period | Only signals dated on or after the first day of the period are traded, the benchmark's too. An h whose signal came earlier is used up. Everything is flat at the start | carry positions in from the warm-up | no |
| 6 | End of a period | Open positions are valued at the last close, no closing cost, data after it is not loaded | close them | no |
| 7 | "Other market-days on which the trend was on two closes earlier" | Own sessions d with C(d-2) > C(d-254), not held by that cell | trend on at d-1 | no |
| 8 | Days held, for D | Sessions after the fill day up to and including the exit's fill day: these are the days whose return the position earns | | no |
| 9 | r(d) in D | Log return, as defined under "Series"; not capped. Rolls that cannot be linked count as 0 | simple return | no |
| 10 | Bootstrap of D | Calendar days are drawn in blocks; on each drawn day all markets and all eight cells come along. D is recomputed from the sums | | no |
| 11 | Portfolio calendar | Weekdays on which any market of the set has a price. An order fills at the market's own next close | | no |
| 12 | Weight between orders | The number of contracts stays; the weight drifts with price and account value. Trades are sized on the account value before that day's costs (as in the bench) | constant weight | no |
| 13 | Roll cost | Two sides on the position held, at the last close before the source shows the new contract | | no |
| 14 | "Within the last 10 sessions" (X1) | Today and the nine sessions before | | no |
| 15 | X5, "drawn once per h" | One u per run, cell, market and h. l is the low as of t. Everything else (steps 1 to 4, one signal per h, holding, exit) unchanged | one u for all cells of a run | no |
| 16 | X6, "fewer than 10 closed cases exist" | **Strict:** a market (class) chooses for itself only when every one of its eight cells has at least 10 closed cases, because otherwise cells are compared on almost nothing. Shown beside it as one more registered line per market: a cell takes part as soon as it has 10 cases itself | | X6 only, never the tier |
| 17 | X6, change of cell | On the first portfolio day of the year the book takes over the positions the chosen cell has at that close, and pays for the difference | wait for the old trade to end | X6 only |
| 18 | X6, closed by then | Exit filled on or before the last portfolio day of the old year | | X6 only |
| 19 | Warm-up | The guard releases 380 portfolio days before July 1984. A market that lacks a few of them can miss a signal in the first days | full history | no |
| 20 | Deepest third (Q8) | Cases of a cell sorted by the fall from h to l in v(h) at the signal, upper third against the same other days | | description |

Numbers looked at beyond the frozen list, all registered: D before and after the low (S1), D of the deepest third (Q8), D per asset class and its equal mean (Q11), D without the markets with many unlinkable rolls (D1 note).
