# The desk account: our own paper account

Owner's request of 28 December 2026: a paper account of our own beside Alpaca, with a book for each strategy and one for trades
he makes himself, valued again about every 30 minutes. Simulated money only; no broker, no key that can trade, no order leaves this code.

| Part | Where |
|---|---|
| Settings: books, money, costs, start | `config/desk_account.yaml` |
| Code | `quantdesk/desk_account/` |
| Trades, daily values, own trades | `history/desk/` (`trades.csv`, `state.json`, `own_orders.csv`) |
| Tests | `tests/test_desk_account.py` |
| File for the site | `site/data/desk_account.json` (not committed) |
| Page | Paper board, `#/paper/desk`, `#/paper/desk/<book>` |

## The books

| Book | Rule | Money | Prices and costs |
|---|---|---|---|
| `best_three` | the three S&P 500 stocks with the best past half year, held half a year, in six parts of which one is chosen anew each month (`best_stock`, Tier C) | 10,000 | Alpaca (else Yahoo); 5 bp a side; dividends count as put back into the share |
| `coin_trend` | book `trend` of `coin_neutral`, unchanged: mean sign of 7, 14, 28, 56, 112 days, long and short, the 60 most traded, four parts decided at 00, 06, 12, 18 UTC (Tier C) | 10,000 | Bitget perpetuals; 6 bp fee and 2 bp assumed half-spread a side; funding paid and received; changes below 2 dollars wait |
| `own` | trades the owner enters | 10,000, positions together at most that much | stocks: last trade at Alpaca and 5 bp; coins: Bitget's bid or ask and 6 bp |

**Start: the close of 22 December 2026**, the same as the Alpaca books. The days to 28 December were computed on 28 December: the rules had been fixed before, but nobody watched them live. The first picks of `best_three` come from the research code and stand in the settings.

**Bitget instead of Binance.** Binance and Bybit refuse GitHub's servers (28 December 2026: 451 and 403); this is not worked around. On 18, 21 and 24 December the rule gave the same side for every shared coin on both exchanges' prices and weights with a correlation of 1.00;
51 coins qualified at Bitget (at least 2 million dollars a day) and 60 at Binance. On equal tables the code gives the research code's weights exactly (`tests/test_desk_account.py`).

## How a run works

`python -m quantdesk.desk_account.run --out site/data` in `pages.yml`, step "Run the desk account": with every build, every 30 minutes day and night (weekdays 06:07 to 21:37 UTC with the market data, at other hours and on weekends alone, `coins=true`; `scripts/market_clock.py`).

1. Load the newer of the last state (`data/desk_account`, a cache of GitHub, not public) and the record (`history/desk/`, committed by the close run).
2. Make up, in order and at the prices of their own time, all decisions, funding payments and daily values since then. **A late or missed run changes nothing** (own trades excepted: they are booked at the price of the run that takes them, and after a lost cache once more). Coins are decided on bars that ended by the hour and filled at the close of the hour after; stocks are ranked at the last close of a month and filled at the next.
3. Value everything at the latest price; while the NYSE is closed stocks stand at their last close.
4. A day's value is taken at the NYSE close (16:00 New York without a session), also on weekends.

A day is booked only once its closing prices are there, some 20 minutes after the bell. A book that fails keeps its state, the others go on, and the page says so. Nothing decided once is computed again. A holding that is no longer quoted keeps its last
price and is closed at it after five days. Bitget keeps about 60 days of hourly prices: a pause longer than that cannot be made up.

**Add or take off a book:** a block in `config/desk_account.yaml`; `active: false` stops and hides one, its record stays. A book added later needs a `start` of its own. A new rule is a method of `engine.Engine` named like its `type`, with a test.

## Own trades

The page cannot store anything, so "Send" opens a prefilled GitHub issue; the owner taps "Create". `desk-trade.yml` takes issues of the repository's owner whose title begins with "Desk trade", reads four lines strictly (`symbol`, `kind`, `side`, `usd`), adds them to `history/desk/own_orders.csv`, answers, closes the issue and starts a run.
Coins are booked at the next run, stocks at the first run with an open market. A sale without a position is a short sale. Refused: unknown symbols, more than the book's money, closing nothing. **The repository is public, so these trades are public.**

**On its way.** From the press on Send until a build has dealt with it, a trade stands among the waiting ones of the own book: first as sent from this
browser (ten minutes at most, in case "Create" was never tapped), then as taken, read from the public list of own trades on GitHub
(`site/assets/desk-account-sent.js`; without a login, at most once a minute). `orders_done` in the data says which trades a build has booked or
refused. While something is on its way an open page asks for new figures every 45 seconds.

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
            positions: [{ symbol, name, kind: "stock" | "coin", side: "long" | "short", qty, entry, entry_date, price, before, value, weight,   // value is negative for a short; weight = value / equity of the book
                          today, today_usd, pnl, pnl_usd, group, course: [[time, price]] }],                            // today, pnl: from the owner's side (a falling short is +)
            trades: [{ time, symbol, name, side: "buy" | "sell", qty, price, value, cost, why }],                       // newest first
            orders_done: [id],                                             // own book only: trades booked or refused so far
            waiting: [{ id, time, symbol, kind, side, usd, why }] }],       // own trades that wait for the market to open
  notes: [text, ...] }
```
