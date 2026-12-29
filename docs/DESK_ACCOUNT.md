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

## The extra depot: Coin demand from America

Owner's decision of 28 December 2026: a fourth paper book for the frozen book `America` of plan [`coin_premia`](research/next-level/prereg/coin_premia.md), with 10,000 dollars of its own, **apart from the account above and in none of
its sums**. Rule unchanged, Binance's prices. It is a candidate to watch, not a proof: 1.07 in 2025 and 2026 did not show it, and its signal has faded ([result](research/next-level/results/coin_premia/RESULT.md)).

| Part | Where |
|---|---|
| Settings, and the day it begins (`start`) | `config/coin_demand.yaml` |
| Code: `fetch.py`, `tables.py`, `rule.py`, `book.py`, `run.py`, `publish.py` | `quantdesk/coin_demand/` |
| Tables of prices, state, figures | `coin_demand/` in the private repository, nowhere else |
| Daily run | `deploy/private/coin-demand.yml`, installed in the private repository ([HOSTING.md](HOSTING.md), "The extra depot") |
| First tables, and the proof against the research code | `scripts/coin_demand_seed.py` |
| Tests | `tests/test_coin_demand.py` |
| File for the site, page | `site/data/desk_extra.json` (not committed), `#/paper/extra` |

**A day.** Binance's archive publishes a day in pieces between about 08:00 and 11:40 UTC of the next day. The run takes the hourly bars of every coin, 5-minute bars and the premium index of the larger ones, and Coinbase's daily candles, and writes one file
`days/<date>.csv`, once and for good. A day waits until every coin that traded to the end of the day before has its file (60 hours at most, then the coin counts as gone). Decision at 00:00 UTC, fill at 01:00 UTC, value at 24:00 UTC. So closed days are 12 to 37 hours old on the page.

**The course is worked out anew from the files each time.** A missed day is made up later with the same figures. The run stops, and writes nothing, if a position of an earlier day comes out differently or `start` is changed.

**Which coins.** Every perpetual against tether is kept, because the rule ranks the 60 largest by the median volume of 30 days and a coin must have its history when it gets there. Coins with 8 million dollars a day (or as a 30-day median within the last days) also get fill price, half-spread and
funding. A hole of more than five days, or a jump beyond threefold after a pause, starts a new coin (`X#2`); a dead coin is closed at its last price. Metals, shares, stable and wrapped coins are left out as in the tested set; a perpetual seen for the first time counts only if the coin also has a spot pair at Binance.

**Funding.** The archive has it only by the month, early in the next one. Until then the depot is charged what the exchange's formula gives on the premium index; on 537 payments of November 2026 the mean error was 0.2 to 0.6 bp and the correlation 0.98 or more (`funding/<month>.csv` then replaces it). The size
of each month's correction is kept in `corrections` and named on the page.

**What differs from the test.** (1) The test held every position at its share of the money and charged nothing for bringing it back there after prices had moved; here these small daily trades are paid for, 5 bp and the half-spread. (2) Provisional funding within the month. (3) The half-spread of a coin that has just grown rests on
fewer days. (4) New coins need a spot pair. (5) The first position is bought in one go on the day it begins.

**Proof (28 December 2026).** On the decisions of 1 to 24 December the depot's code, from its own files, holds the same coins as the research code: correlation 0.99998, largest difference 0.0026 of the money. Both differences come from two pairs of coins whose gap to Coinbase is equal to the eighth
digit: the research panel kept prices as float32. With the same rounding the largest difference is 1e-14.

**What the site shows.** Owner's decision of 28 December 2026: he follows this depot like the other books, with price, entry and profit of every position. Entry and profit mean the same as there, because the same ledger keeps them: the average price paid since the position was
opened or turned, and the price against it, before costs and funding. As positions are added to on many days, the entry moves. Result = closed parts + open positions + funding - costs.

**Only on the private site.** `book.json` holds prices of Binance, which may not be passed on. `publish.py` takes this one file, key by key, refuses it if anything else is in it, and refuses everything unless `PUBLIC_SITE` is `off`. The log names counts only.

**Trades.** Some 45 a day, because every position is brought to its share each day. Listed are the newest 300 that the rule decided itself (its share changed) and that are worth a dollar or more, about 27 a day; the others only follow prices and stand added up beside their day (`small`). All are paid for and counted.

**The value of now.** Between two days of the archive every build of the site values each position at the spot price of `data-api.binance.vision`, Binance's public address for market data. The page then shows value, profit and "today" (since the end of the last closed day) as estimated, with the time.
A coin without a spot price keeps its last one and says so; below half of the money nothing is estimated and the last day stands. Funding and costs since then are not in it, nor the trades of 01:00 UTC of the running day. Nothing is decided or booked from it, and the next closed day replaces it.

**The day of the start.** What the rule buys is known at 00:00 UTC, the price of 01:00 only a day later. Until then the page shows the positions with the price of 00:00 as a provisional entry and says so (`through` lies before `start`). Nothing of it is kept: with the first closed day the purchase is worked out anew.

`desk_extra.json` is `{ schema: 3, depots: [...] }`, one entry for each extra depot, `coin_demand` first, then `coin_rank` ("Coins ranked a week ahead"). `publish.py` takes each from `<id>/book.json` of the private repository, sets `id` to the folder's name and leaves out a depot whose file is missing or refused. Each entry has the form of a book of `desk_account.json` below, at the end of the last closed day. Fields of its own:

```
{ schema: 2, id, name, generated, start, status: "waiting" | "running", initial,        // waiting: nothing more
  coins_ranked, stakes_lost, below_minimum, models, awaits_models,                       // coin_rank only, each may be missing:
                                                                                        // numbers, a share 0..1, a day, true/false
  through, asof, filled,                        // last day, its end, time of the last fill
  today, today_usd, before,                     // the last day; before: the day before it
  realised, open_result, funding_provisional, corrections: [[month, dollars]],
  positions: [{ ..., share }],                  // share: set by the rule at the last fill; weight: value / equity
                                                // prices and quantities are of one coin, also for contracts of a thousand
  small: [[date, number, dollars, cost]],
  estimate: { time, live, equity, ret, today, today_usd, long, short_,                  // may be missing; live: share of the money with a price of now
              positions: [{ price, value, today, today_usd, pnl, pnl_usd } | null] } }  // in the order of positions; null: no price of now
```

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
