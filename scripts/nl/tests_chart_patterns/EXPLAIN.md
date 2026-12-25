# Explanation records of chart_patterns (never in git, never on the site: licensed bars)

`index.json`: list of {id, day, stock, why}; why = sample | <model> top | <model> bottom | signal.
`thumbs.json`: id of every neighbour named in a record -> {open, high, low, close, volume} of the 120 sessions to its own
day, whole numbers: prices in thousandths of that day's close, volume in tenths of its 60-session mean; null = no bar.
`records/<id>.json`, known at the close of day t (except the days of `neighbours`):

| field | content |
|---|---|
| id, day, stock, why | as in the index; day = t |
| daily | dates, open, high, low, close, volume of the 120 sessions to t; prices / close of t, volume / mean of the 60 sessions to t; null = no bar |
| half_hours | dates (10 sessions), high, low, close, volume, each 10 x 13; same price scale, volume / (usual day / 13); null = not covered |
| zones | list of {side: resistance or support, low, high}, prices / close of t |
| range | {in_range, length, top, bottom}, prices / close of t |
| profile | {bucket_width (log), share: 24 numbers}; bucket 12 starts at the close of t |
| patterns | list of {rule, day, anchors: {name: date}} for every signal of the last 21 sessions, t included. Rules: `patterns.py`, `library.py`, `levels.py`; groups in the config. Bearish patterns are read on the inverted chart, so their "high" anchors are highs of this one |
| forecasts | model -> {return_5, return_10, return_21}: rank among the day's stocks, 0 to 1; null = not read |
| engine | exit {up, down, none}: probabilities, sum 1. moves {move_5, move_10} and returns {return_5, 10, 21}: **standardised ranks, not percent**: forecasts of the stock's place among the day's stocks on a scale with mean 0 and variance 1 (lowest -1.73, middle 0, highest +1.73); place from 0 to 1 = value / 3.464 + 0.5. Forecasts sit close to 0, because little can be foreseen; compare them between stocks of one day. formation {pattern: {10, 21}}: probability that it signals within so many sessions; "in_range" has no meaning for a stock already in one |
| build_up | dates (t-20 .. t), formation {pattern: 21 probabilities within 10 sessions}, exit_up. Each day uses the fit in force on that day; null before the first test day |
| importance | model -> {daily: 60 numbers, 20 for the picture model of 20 sessions (`picture_small`): the last ones of the chart} or {half_hours: 10 x 13}; engine -> both. Gradient times input of the 5-session forecast (engine: of the log-odds up against down), summed over the channels of a bar, first seed; signed, largest absolute value = 1 |
| neighbours | ids `<day>_<stock>` of the 10 nearest test windows in the engine's embedding (net of the first test year for all windows); a neighbour's day may lie after t, so do not present it as a forecast |

`later/<id>.json`, show only on request: dates, close and high and low of the next 21 sessions (/ close of t),
open and volume (/ mean of the 60 sessions to t), exit {kind, day} from the band frozen at t (null = fewer than 21 sessions follow, or the
stock stopped trading inside the band), range_ends: the exit's day if the stock was in a range at t, else null; outcome {f, e1 by horizon, bought at the close of t+1}, completed {pattern: date of its next
signal within 21 sessions, or null; in_range: the first session on which it is in a range, null if it was in one at t}.

With the statistics, not here: `seen.json` (average chart of the best reader's highest and lowest 1% of windows) comes with two pictures,
`seen_<model>_top.png` and `seen_<model>_bottom.png`: the mean of the 60-session chart pictures of those windows, darker = more windows have ink there. Averages of
at least 50 windows, no single stock can be read from them.
