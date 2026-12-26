# Explanation records of crypto_engine (never in git, never on the site: the archive's terms forbid passing prices on)

`index.json`: list of {id, day, size, stock, why}; id = `<size>_<yyyymmddhh>_<coin>`, size = h4 | d1, day = end of bar t in UTC;
why = sample | engine top | engine bottom | signal <rule>. `thumbs.json`: id of every neighbour -> open, high, low, close (thousandths of its own
last close) and volume (tenths of its usual volume) of the 120 bars to its own last one; null = no trade.

`records/<id>.json`, known at the close of bar t (except the days of `neighbours`):

| field | content |
|---|---|
| daily | the chart's bars (4 hours or 1 day; the name is kept from the stock test): dates, open, high, low, close / close of t, volume / mean volume of the 60 bars to t, net: bought minus sold by takers in the same unit; 120 bars |
| positioning | null, or open_interest (last value 1) and funding of the coin's perpetual on the same bars |
| half_hours | the fine bars inside the last 10 bars: minutes (30 or 60), dates of the 10 bars, high, low, close, volume, share (bought by takers, 0 to 1), each 10 x 8 or 10 x 24 |
| zones, range | as in the stock test: support and resistance; {in_range, length, top, bottom} |
| profile | {bucket_width (log), bought, sold: 24 numbers each}: share of the volume of 20 bars by price; bucket 12 starts at the close of t |
| patterns | every signal of the last 21 bars: {rule, day, anchors: {name: time}} |
| engine | exit {up, down, none}: probabilities. moves and returns: standardised ranks, not percent (place from 0 to 1 = value / 3.464 + 0.5). formation {pattern: {10, 21}}: probability that it signals within so many bars |
| without_balance | the same from the engine that never saw the side of the trades |
| build_up | dates (t-20 .. t), exit_up, formation {pattern: 21 probabilities within 10 bars}, each by the networks in force on that bar |
| importance.engine | daily, daily_balance (60 numbers), half_hours, half_hours_balance (10 x 8 or 24): gradient times input of the log-odds up against down, first seed; the balance apart, both on one scale, largest absolute value 1 |
| neighbours | ids of the 10 nearest test windows in the engine's inner numbers; they may lie after t |

`later/<id>.json`, show only on request: the next 21 bars, exit {kind, day} from the band frozen at t, range_ends, outcome {5, 10, 21: f, e1, eb}
bought at the close of t+1, completed {pattern: end of the bar of its next signal within 21 bars, or null}.
