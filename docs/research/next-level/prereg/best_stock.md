---
id: best_stock
title: "Buying the best S&P 500 stocks of the past months and holding them for months: the picture of the owner and its variations"
team: "lead session of 28 Dec 2026, on the owner's request"
published_evidence:
  - "Picture of @dealerdefi, 28 Dec 2026: the best stock of the year before, bought every January since 2015, 10,000 became 5.14 million"
  - "Jegadeesh, Titman 1993; Asness, Moskowitz, Pedersen 2013, momentum over 12 months (memory)"
role: alpha
universe: "members of the S&P 500 on the day of the signal, companies that later left included where priced"
dataset: "S&P 500 members (stock_join and us_panel), daily"
dev_start: 2001-01-01
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication:
  - {name: five_foreign_indices, dataset: "ext/intl_stocks", start: 2009-01-01, end: 2026-12-11, reason: "indices the picture does not show; description only, survivors only"}
benchmark: "SPY with dividends"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: tbill
sizing: "equal weight at the start of each holding time, always invested, no loan"
lag: 1
ppy: 252
max_tier: C
falsified_if:
  - "AGAINST if the claim book earns less a year than SPY from 2015 to December 2026"
  - "NOT SHOWN unless its monthly lead over SPY has a one-sided p of at most 0.05 in 2015 to 2026 and is above zero in 2001 to 2014"
---
# best_stock: does the picture hold, and do its variations?

**Status.** Written 28 December 2026, after a run to the end of 2021. **Nothing here is blind.** The owner's picture shows the rule's result to December 2026, its author chose rule, start year and index with that result in view, and earlier desk tests of momentum
on this index read 2022 on. Tier C is the most it can reach. The owner asked for the test.

**Plainly.** One stock a year is twelve bets. Was the picture a rule or a lucky ticket?

## 1. Rule

Signal at the last close of a month: rank the members of that day by total return over the past 1, 3, 6, **12** or 24 months; a stock must have a price at both ends. Buy the best **1, 2, 3**, 5 or 10 at equal weight at the next close, hold 1, 3, 6 or **12** months without touching them, then choose anew. 5 bp a side.
**Every calendar month is a starting month:** a book is the mean of all starts, and the spread between the starts is shown, because January is only one of twelve possible choices.

The picture itself is rebuilt with its own habits: January only, bought at the close the signal is taken from, no costs, stocks listed during the year ranked from their first price (Sandisk 2025).

A stock whose series ends is paid its last price less the loss of the table `by_reason_v1`. Settings: `config/research/best_stock.yaml`; code: `scripts/research/best_stock/run.py`.

## 2. Data

`stock_join` (store and delisted set) and, for members it cannot price, `us_panel`. Members with a price: 251 of 500 in 2001, 330 in 2009, 413 in 2014, 480 in 2016, all but a few from 2018. **Before 2016 most companies that later left are missing, which flatters the rule by an unknown amount.**

## 3. Seen to the end of 2021

| 12 months watched, 12 held | 2001-14 (flattered) | 2015-21 |
|---|---|---|
| Best one, mean of all starts: a year; Sharpe | 6.1%; 0.31 | 29.3%; 0.86 |
| Best three | 9.7%; 0.41 | 24.1%; 0.83 |
| SPY | 6.6%; 0.35 | 16.5%; 0.89 |
| Best one, 10,000 became, by starting month: least, median, most | 993; 9,508; 93,810 | 2,432; 36,748; 210,351 (January) |

100 cells: in 2015-21 27 beat SPY in return and one in Sharpe ratio; no lead with t above 2.

## 4. Claim and verdict

Claim: the mean of the books with 1, 2 and 3 names, 12 months watched and 12 held, all starting months, beats SPY from 2015 to 11 December 2026. **CONFIRMED** if the one-sided Newey-West p of its monthly log lead (12 lags) is at most 0.05 and the lead is above zero in 2001 to 2014 too; **AGAINST** if it earned less a year
than SPY; else **NOT SHOWN**. The other cells, starting months, random picks and foreign indices are description.

**Power** is poor: the book moves 33% a year. A true lead of 10 points a year is found in about 31 of 100 cases.
