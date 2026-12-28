# The desk account: our own paper account

Owner's request of 28 December 2026: a paper account of our own beside Alpaca, with a book for each strategy and one for trades
he makes himself, valued again about every 30 minutes. Simulated money only; no broker, no key that can trade, no order leaves this code.

| Part | Where |
|---|---|
| Settings: books, money, costs, start | `config/desk_account.yaml` |
| Code | `quantdesk/desk_account/` |
| Trades and daily values, append only | `history/desk/` |
| File for the site | `site/data/desk_account.json` (not committed) |
| Page | Paper board, `#/paper/desk`, `#/paper/desk/<book>` |

## `desk_account.json` (schema 1)

Shares are decimals (0.0123 = 1.23%), money is US dollars, times are ISO in UTC, dates are `YYYY-MM-DD`. A missing figure is `null`, never 0.

```
{ schema: 1, generated, start, every_minutes: 30,
  equity, initial, ret, before, today, today_usd, cash,          // before: value at the last daily close; today = equity / before - 1
  daily:  [[date, value], ...],                                   // one row a day, first row = the money at the start
  course: [[time, value], ...],                                   // today's points, may be empty
  books: [{ id, name, short, kind: "stocks" | "coins" | "own", rule, benchmark,      // benchmark: "SPY" | "BTC" | null
            market: "open" | "closed", asof,                      // time of the prices used
            initial, equity, ret, before, today, today_usd, cash, long, short_, // long, short_: money in long and short positions (short_ is negative)
            bench_ret, daily: [[date, value]], bench: [[date, value]], course: [[time, value]],
            next: { date, what } | null,                          // the next decision of the rule
            costs, funding, n_trades,                             // since the start; funding: received (+) or paid (-)
            positions: [{ symbol, name, side: "long" | "short", qty, entry, entry_date, price, before, value, weight,   // value is negative for a short; weight = value / equity of the book
                          today, today_usd, pnl, pnl_usd, group, course: [[time, price]] }],                            // today, pnl: from the owner's side (a falling short is +)
            trades: [{ time, symbol, name, side: "buy" | "sell", qty, price, value, cost, why }],                       // newest first
            waiting: [{ time, symbol, side, usd, why }] }],       // own trades that wait for the market to open
  notes: [text, ...] }
```

The first six days (22 to 28 December 2026) were computed afterwards with the rules fixed before; the pages say so.
