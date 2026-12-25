# Paper book: change pipeline, approval and netting

The forward paper book (`quantdesk/paper.py`, parameters `config/paper.yaml`, files
`history/paper/`) runs six frozen research results from 2026-12-22 ("generation 2"). This page is
the rulebook: how a change reaches Alpaca, how six books share one account, and how to start over.
The dashboard side is in `docs/DASHBOARD.md` ("Paper book").

## The books

| Book | Rule (frozen research record) | Sleeve |
|---|---|---|
| `mom_rot_ndx100` | Nasdaq-100 members, 6-1 month return, top 5, equal weight, monthly | 1/6 |
| `mom_rot_sp500` | S&P 500 members, 6-1 month return, top 5, **inverse volatility** (63 days), monthly | 1/6 |
| `mom_rot_sectors` | 11 SPDR sector + 15 industry ETFs, 6 month return, top 3, a holding stays while in the top 6 | 1/6 |
| `dual_momentum_etf` | SPY or EFA (higher vol-adjusted 12 month return); if its 126-day return does not beat the T-bill (FRED DTB3) the slot goes to AGG | 1/6 |
| `meanrev_etf_opt` | SPY, QQQ, IWM, DIA: buy at the close when IBS < 0.15, sell above 0.5 | 1/6 |
| `portfolio_core` | month-end inverse-volatility mix (252 days, at least 126 observations, sum 1, no leverage) of `mom_rot_ndx100`, `mom_rot_sp500`, `meanrev_etf_opt` (scheme P3 of `config/research/portfolio.yaml`), run as three sub-sleeves | 1/6 |

The core book trades **on top of** its components: its three sub-sleeves hold the same kind of
positions as the stand-alone books, so the account is heavily overlapped (this is what the netting
removes). The dashboard shows the overlap and the net positions. Sleeves are equal at the start
only; each book then runs on its own virtual equity (no re-equalising between books), as in its
research record.

**Rules identical to the research.** The rotation books call
`strategies.momentum_rotation.decision_weights`, the function `rotation_weights` runs at every
decision day (the research function was refactored to share it, results unchanged), with the
scores of `quantdesk.signals`. The core book uses `portfolio.trailing_vol` and the rule of
`portfolio.target_weights`. Parameters are the record's COMPLETE composed set (research
`base_params` + strategy `base` + `design_answers`, overridden by `frozen_params`, exactly as
`scripts/research_momentum_rotation.py` composes it); `scripts/check_paper_change.py` and
`tests/test_paper_books.py` check `config/paper.yaml` against the records. Parity tests (every month
end on synthetic prices) and look-ahead tests exist for each new book; a local-only test replays the
2022+ holdout on the data store and matches each record's `returns.csv` to 1e-8 per day.

## Signal inputs of the reversal

Before any other check, an executing trade run inside the window on or after the start date writes
`gen2/signals/<day>.json` (15:38 ET last price, day high and low so far, IBS, feed). It does so
whether or not the books are approved, the account is usable or there are orders; a failure is
logged and trading goes on. The model books of `meanrev_etf_opt` and the core leg replay from these
files and fill at the official close; a day without a file keeps the holding (no decision). The
close job logs the same IBS against the official daily bar in `gen2/ibs_check.csv`: if entry or
exit flags disagree on more than a few percent of days after some weeks, the free IEX feed is not
good enough for this book.

## Trading days

The trade job runs 22 minutes before the NYSE close, early closes included. The close run follows 45 minutes after the
close; on a weekday without a session it runs at 21:45 UTC. The market clock starts both; GitHub's own schedule is only a
backup ([HOSTING.md](HOSTING.md), "The market clock" and "When the paper tab is stale").

Holidays and early closes come from `config/exchange_holidays.yaml` (generated once a year, [DASHBOARD.md](DASHBOARD.md),
"Exchange holidays"). The close run takes a day's bar 20 minutes after the real close. The reconciliation with the
broker stays valid until the next session opens, so a close run on a holiday still reconciles.

## Netting and the virtual ledger

1. Each book decides its own target at the close (month end for the momentum books, daily for the
   reversal book) and plans whole-share changes inside its own sleeve (`plan_sleeve_orders`:
   `trade_tolerance` per book and symbol, no shorts, sells first). The core book plans per
   sub-sleeve; at a month end it first moves capital between sub-sleeves to the new
   inverse-volatility weights (cash transfers inside the ledger, positions resized).
2. The trade job (`paper.yml`, 15:38 ET, window 12 to 25 minutes before the close; started by the
   market clock, `market-clock.yml`, because GitHub runs crons hours late) adds the books'
   signed share intents per symbol into **one net market order per symbol**
   (`client_order_id` `qd-<day>-n-<symbol>`, idempotent: a symbol with an order today is never
   planned again; a failed order is retried as `-r1`). It writes the books' own intents to
   `history/paper/gen2/intents/<day>.json` and commits that file.
3. The close job (`pages.yml`, `record`) books the day into `gen2/ledger.json` (shares and cash
   per book and per core sub-sleeve):
   - **crossing**: shares one book buys and another sells on the same day move between the two
     books at the day's official close, with no market order and no slippage;
   - the **net** quantity that went to the market is split over the books on the net side in
     proportion to what each still needed, at the order's average fill price (largest-remainder
     rounding, whole shares);
   - shares that were not filled (partial fill, expired or rejected order) stay in the ledger as
     `open`, per book and symbol. The next trade job sends exactly them again, day after day, until
     the book is complete; a new decision of the book's rule (month end, or daily for the
     reversal) replaces them. Buys are trimmed to the book's cash if the price rose. The rules
     decide on what a book holds **plus** what is open, so a missed fill never changes a decision.
4. **Reconciliation** every run: broker shares minus the sum over all books, per symbol. The
   difference (partial fills, manual trades, positions that existed before the start) is written
   to `gen2/reconcile.csv` and is the ledger's explicit `unallocated` line, shown on the dashboard.
   Nothing absorbs it silently.

**What the site shows.** Holdings, cash and "money at work" on the Paper board are the broker record above
(`account.held`); the books' targets are model figures and are labelled as such. Unfilled shares are shown as
ordered and not filled, never as held.

Files: `ledger.json`, `intents/<day>.json`, `allocations.csv` (every book-level execution and
cross), `alpaca_<book>.csv` (equity per book from the ledger), `alpaca_fills.csv` (the net orders'
fills, sleeve `net`), `orders.csv` (final status of every order), `reconcile.csv`, `model_<book>.csv`, `state.json`. Rows carry `generation`
and `version`.

**Order type.** `alpaca.order_time_in_force: day`: a normal market order at about 15:38 ET. The first
session (22 Dec 2026) used market-on-close orders (`cls`), and the paper account filled 5 of 449
shares. Users report the same of Alpaca's paper simulator while live orders fill; `gen2/orders.csv`
records how each order ended, so this can be checked. The price is that fills are about 20 minutes
before the close the model book uses; the difference is measured per fill (`slippage_bp`, against
the official close) and is part of the implementation shortfall. This is a setting of the account,
not of a book: no book's rule, version or hash changes.

**Buying missing shares at once (`now`).** When orders were not filled and waiting for 15:38 ET is not wanted,
start `paper.yml` by hand with `now=true` (`trade --missing-only`), first with `dry_run=true` to read the orders.
It works only while the US market is open and only against the paper address. It sends day market orders for the
shares ordered and not filled, runs no rule and records no signal; the 15:38 run decides as usual and skips
symbols already ordered that day. The fill is an intraday price, not the close the books are valued at, so the
difference shows up as implementation shortfall. Do not cancel these orders by hand: a canceled order counts as
failed and is sent again in full, including any part already filled, because the ledger is booked only after the
close. Do not buy the shares by hand in Alpaca either: the books would buy them again.

**Fractional shares.** Every book and every order is whole-share (`floor(target value / price)`); the remainder stays
as the book's cash. This is the behaviour of the first generation, unchanged.

**Minimum account size** (whole-share rounding keeps each 1/6 sleeve within 2 percentage points of
its target weights, summed over the positions). Measured on the 2022-26 month-end targets of every
book with the local data store: on average over the months a sleeve is within 2% from about
USD 11k (sectors, dual momentum) / 27k to 35k (stock books) / 40k (reversal) / 94k (core book); in
the worst month from 40k to 108k (stock books) / 81k (reversal) / 216k (core). That is an account
of about **USD 0.56 million for the typical month and USD 1.3 million for every month** (the core
book binds, because its stock positions are about 2% of its sleeve each); without the core book
about USD 0.24 million and 0.65 million. At the usual USD 100,000 paper account the stock books
are off by about 3 to 4 points on average and the core book by about 10 (worst month 25).
`paper_books.rounding_deviation` computes the figure.

## Execution log

To compare execution with the model (finding 8 of `docs/research/department-review-2026-12/teams/C_execution/REPORT.md`;
code `quantdesk/paper_log.py`; from 24 Dec 2026). It changes no order, book or older file.
These files hold the prices of the account's own instruments on its trading days, by the owner's decision of
24 Dec 2026; nothing else from the data providers is committed.

- `gen2/trade_log/<day>-<time>.json`: a trade run that changed the day's files (orders, signals or intents). A skipped
  run, a dry run and a rerun with nothing to do write nothing. It makes no request of its own.
- `gen2/exec_log/<day>.json`: the close job. Each request has 8 s, all of them together 60 s; the ledger and the other
  records are written first.

A value that is not known is `null` with a short reason code (`http_403`, `timeout`, `time_budget`, `bad_response`,
`no_fill`, `next_session_not_closed`, ...). Gaps are in basis points; positive = worse for the account, except
`next_open_vs_fill_bp` (positive = the price then moved its way) and `feed_vs_tape_*_bp` (positive = the feed above the
tape).

| # | Field (unit) | Where | When known |
|---|---|---|---|
| 1 | Consolidated-tape `high`, `low`, `last` (USD) from 09:30 to the decision time, completed minute bars; `ibs`; `feed_vs_tape_high_bp`, `_low_bp`, `_last_bp` (high and low for the reversal ETFs only) | `exec_log` `symbols.<s>.tape` | close job |
| 2 | `bid`, `ask` (USD), `half_spread_bp`, `quote_time`; IEX, not the national best | `trade_log` `quotes.<s>` | at the decision |
| 3 | `submitted_at`, `accepted_at`, `final_at` (times); `ordered_qty`, `filled_qty`, `expired_qty` (shares); `reject_reason` (status and Alpaca code); with `mid_to_fill_bp`, `fill_vs_tape_last_bp` | `exec_log` `orders` (submit side also `trade_log` `orders`) | close job |
| 4 | Closing auction `price` (USD), `size` (shares), `time`, `exchange`; `next_open.price` (USD); on the order `fill_vs_auction_bp`, `fill_share_of_auction` (fraction), `next_open_vs_fill_bp` | `exec_log` `symbols.<s>`, `orders` | close job; next open at the next session's close job |
| 5 | `target_weight`, `whole_weight`, `planned_weight` (fraction of the unit's capital); `target_shares`, `whole_shares`, `planned_shares`; `price` (USD, traded symbols) | `trade_log` `targets` | at the decision |
| 6 | Cash dividends going ex on shares held, `amount_usd` (the paper account pays none); `fee_bp`, `fee_usd`: the model's cost per side on each booking, not exchange or SEC fees | `exec_log` `dividends`, `fees` | close job |
| 7 | `missed`, `reason` (`no_run_in_window`; a skipped run leaves no file, so no finer reason) | `exec_log` `window` | close job |
| 8 | `gross_ret`, `net_ret` (fractions), `cost_bps_per_side`: the model book's round trips closed that day | `exec_log` `backtest_trades` | close job, on the exit day |

**Filled by a later run:** `next_open` and `next_open_vs_fill_bp`, always; anything whose request failed. Each close
job retries the files of the last 10 sessions and never overwrites a value. If no close job runs, the values stay
`null`; the next one that does writes a file for every session since the last one on file. After 10 sessions a `null`
stays for good. A `trade_log` is never written later: without it the quotes, `mid_to_fill_bp` and the client-side
accept time are missing.

## Approval gate

Every book block in `config/paper.yaml` has a `version`. Its **config hash** is the SHA-256 of the
block as JSON with sorted keys (`paper.book_hash`; the core book's hash also covers the blocks of
its components). `history/paper/approved.json` holds, per book, `{version, hash, approved_at,
approved_by, git_sha}`. It is written with `python -m quantdesk.paper approve` once the owner has
said yes in chat (`history/paper/versions.csv` gets one line per approval); nothing has to be
clicked on GitHub. `paper trade` treats a book whose current
version and hash are not in `approved.json` as **PENDING**: the model book still records it as a
shadow (same rows, same dashboard), but no order is planned for it and its virtual positions stay
as they are, while the other books trade normally. The log prints `PENDING` for it. With no
`approved.json` all six books are pending: nothing trades until the owner has agreed.

## Change pipeline (a change to a book that is forward-tested)

1. **Branch.** Edit the book's block in `config/paper.yaml`; bump `version`.
2. **Research rerun.** Rerun the research script for the new parameters; the result is a new frozen
   record under `history/snapshots/<run>/<id>/` (and `docs/RESULTS.md` protocol). Point `record` to
   it. The paper parameters must equal the record's (composed set).
3. **Review.** Read the record's `meta.json`, the diff of `config/paper.yaml`, and the parity and
   look-ahead tests for new rules.
4. **PR + CI.** `ruff`, `pytest`, the pipeline smoke test and `scripts/check_paper_change.py`: for
   every book whose hash differs from the base branch it requires a version bump, an existing
   record, parameters equal to the record's composed set, a `CHANGELOG.md` line; and an edit of
   `approved.json` must match the config's version and hash.
5. **Merge to main.** Nothing changes at Alpaca yet: the changed book is PENDING.
6. **Owner's yes.** The owner sees the results of the change and says in chat, explicitly, that it
   should go into the forward test. Then `python -m quantdesk.paper approve --books <ids> --by
   "owner (chat)" --sha <commit>` writes `approved.json` and `versions.csv`, in the same PR or a
   small one after it. CI accepts only entries that match the config's version and hash. Without
   that yes the change stays a research result.
7. **Effect.** At the next close (15:38 ET) the book trades with the new version.

History of a change: `versions.csv` (one line per approval with hash, user, git sha, record), the
`version` column of every model and Alpaca row, the PR, the CHANGELOG line and the record.

## One-time owner setup

1. Alpaca: the paper account must be flat (no positions
   or open orders) when generation 2 starts: the trade job refuses to start otherwise, because the
   ledger starts from the account's cash and nothing else.
2. Repository secrets `ALPACA_API_KEY`, `ALPACA_SECRET_KEY` (paper keys only; the code refuses
   any other base URL).
3. Optional: branch protection on `main` requiring the `CI` check, so a PR cannot merge before the
   change gate passes.

## Generation 1 to 2 (migration)

Generation 1 (14 Dec 2026, two books at 50% each: `mom_rot_ndx100` and `meanrev_etf_opt`) wrote
`history/paper/model_<book>.csv`, `alpaca_<book>.csv`, `alpaca_fills.csv`, `state.json`. Those files
stay exactly where they are and are not edited again; they appear in `paper.json` as `archive`
(return per book). Generation 2 writes only into `history/paper/gen2/`, with a `generation` column
and NAV 100 at its first row, so the two never mix. The old books' positions in the Alpaca account
must be closed (reset the account) before the start; the old `client_order_id` ids (`-m-`, `-e-`)
are not used any more.
