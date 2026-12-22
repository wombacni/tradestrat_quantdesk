# Test bench: design and interface (team 2A)

Library `scripts/nl/bench/` (package name `bench`, import with `scripts/nl` on `sys.path`). numpy, pandas, scipy,
statsmodels, pyyaml only. Python 3.12. Line length 100, `ruff check` clean. Small functions, plain names, docstrings
that state timing and units. No silent default for anything that changes a result: make it a required keyword or
report it in the output.

## Conventions (all modules)

- Returns are decimals, simple, per day. Rates are decimals per day (`rf[t]` is earned from the close of t-1 to the close of t).
- `ppy`: periods a year, 252 for exchange days, 365 for crypto. Sharpe = mean(x) / std(x, ddof=1) * sqrt(ppy), x = **excess** returns.
- Weights are fractions of NAV. A weights frame has one row per **decision date**: the row dated t may use data through the
  close of t. `lag=1` (default): the row is filled at the close of the next trading day t+1 and earns from t+2.
  This is the same as quantdesk's `lag=1`. A missing row (date absent, or all NaN) means "no trade, let it drift". A row
  with some NaN and some numbers is an error: write 0 for "none".
- Path formulas, per day t. `w` = weights after the last trade, r = instrument returns from t-1 to t:
  `cash = max(0, 1 - long)` earns rf if `cash="tbill"`, 0 if `cash="zero"`; `debit = max(0, long - 1)` pays rf + 2.5% / ppy (at least, on real data: amendment A1);
  shorts pay borrow (`50 bp / ppy` base); short proceeds earn nothing (that is what a retail account gets).
  `long` = sum of positive weights.
  `pre = sum(w r) + cash_income - financing - borrow`; drift `w' = w (1 + r) / (1 + pre)`;
  on a fill day `turn_i = |target_i - w'_i|`, `cost = sum(turn_i * bps_i) / 1e4`;
  `net = (1 + pre)(1 - cost) - 1`, `net_2x = (1 + pre)(1 - 2 cost) - 1`, `gross = sum(w r) + cash_income`.
  Double cost doubles **trading costs** only.
- Result columns `net, net_2x, gross, excess, excess_2x, rf, exposure (sum |w| at the start of the day), long, short, turnover, cost,
  borrow, financing, cash_income, n_pos`. `excess = net - rf`.

## Modules

### `panel.py` (worker C)
```python
@dataclass(frozen=True)
class Panel:
    prices: pd.DataFrame          # total-return price levels, date x instrument (for returns only)
    rf: pd.Series                 # daily T-bill return, same index, no NaN
    dataset: str                  # name used in the registry
    kind: str                     # "synthetic" | "dev" | "locked" | "replication"
    candidate: str | None         # prereg id
    eval_start: pd.Timestamp      # first day whose result counts (before it: warm-up)
    eval_end: pd.Timestamp
    extra: Mapping[str, pd.DataFrame | pd.Series]   # further inputs, cut at the same date
    ppy: int = 252
def synthetic_panel(prices, rf=None, extra=None, eval_start=None, ppy=252) -> Panel
```
Instrument names of a synthetic panel must start with `SYN` (that is what keeps real data from being passed off as
synthetic and so escaping the registry). Real panels come only from `guard.py`. `Panel.with_prices(prices, extra)` returns a copy
for look-ahead probes, with kind `"probe"`; probe results carry NO performance (the engine returns weights only).

### `engine.py` (worker A)
```python
@dataclass(frozen=True)
class Costs:
    bps: float | Mapping[str, float]      # per side, per instrument; a mapping must cover every instrument traded
    borrow_bps: float | Mapping[str, float] = 50.0
    financing_spread: float = 0.025     # floor on real data
@dataclass(frozen=True)
class RunInfo:  # goes to the registry
    team: str; candidate: str; hypothesis_id: str; purpose: str; params: dict; note: str = ""
@dataclass
class Result:
    daily: pd.DataFrame            # columns above, from the first evaluation day
    held: pd.DataFrame             # weights at the start of each day (drifted)
    contributions: pd.Series       # per instrument: sum over days of w r, net of its own trading cost and borrow
    diagnostics: dict              # missing prices, skipped orders, delistings: counts AND lists
    info: RunInfo | None; dataset: str; ppy: int
def run_weights(panel, weights, costs, *, cash, info, lag=1, missing="error", delisting=None, register=True) -> Result
def run_grid(panel, signal, grid, costs, *, cash, info, lag=1, missing="error", delisting=None) -> GridResult
```
- `signal(panel, **params) -> weights frame`. `run_grid` runs every cell of the grid (dict of lists) and returns a `GridResult` with
  `cells: list[dict]`, `results: list[Result]`, `net`, `excess`, `excess_2x` (date x cell frames, columns = `combo_key`), and `average` (a `Result`
  whose daily columns are the mean over cells: N equal sub-accounts).
- The core loops over days with arrays of shape (cells, instruments), so a grid costs about as much as a single run.
  Target: 12 cells, 100 instruments, 5,040 days in well under 60 s.
- `missing="error"`: a missing price while an instrument is held, or at a fill with a non-zero target, raises `MissingPrice` naming
  instrument and date. `missing="hold"`: the position is carried at the last price (return 0 that day), the full return is booked when the price
  comes back, no trade in it on a day without a price (the order is **skipped**, not queued, and listed in `diagnostics`; the other
  instruments are filled as ordered and the unfilled part stays as it was).
- Delisting: an instrument whose last price lies before the end of the panel and that is held at that moment needs an entry in `delisting`
  (`{symbol: return}` or `{"*": return}`), applied on the next trading day, the proceeds go to cash without cost; no entry -> `MissingPrice`.
- Every run on a real panel writes one registry row by itself (`registry.record_run`), before the result is returned. `register=False` is allowed only
  for synthetic panels. The `purpose` in `info` must fit the panel kind (dev panel: `dev` or `robustness`).

### `shares.py` (worker A)
`run_shares(close, weights, costs, *, capital=100_000, rf, cash, lag=1, dividends=None, splits=None, ...)`: whole shares, cash account in dollars, `close` =
prices as traded, dividends per share to cash on the ex-date, splits multiply the shares (fractions paid in cash). Shares are rounded toward zero so that
cash never goes negative at gross 1 or less. Returns a `Result` plus the tracking difference against a fractional run.

### `events.py` (worker A)
`run_events(panel, trades, costs, *, cash, info, max_gross=1.0, max_positions=None, ohlc=...)`: trades = one row per order `id, symbol, side, weight, signal_date,
entry_date, entry_at (open|close), exit_date, exit_at (open|close), entry_price, exit_price (optional, must lie inside the day's low-high), priority`.
Entry must be later than `signal_date`. Shares are fixed at entry (weight x NAV of the previous close), no rebalancing.
Orders beyond the limits are rejected in priority order and listed. Returns `Result` and the round trips in the `trades.csv` format of docs/RESULTS.md.

### `futures.py` (worker A)
`run_futures(contracts, held, targets, specs, *, rf, cash, capital, whole, lag=1, info, ...)`: `contracts[market]` = settlement prices, date x contract; `held[market]` = contract to
hold after the close of each date (known in advance from the calendar); `targets` = signed notional as a fraction of NAV; `specs` = multiplier, tick size, ticks per side, fee.
P&L = contracts x multiplier x price change of the **same contract**; a roll closes the old and opens the new contract at the same close and pays both sides. Missing price of the held contract -> error or explicit hold, as above.
Helper `contracts_from_multiple(df)` turns team 1B's `price/carry/forward` frames into that form.

### `stats.py` (worker B)
`sharpe`, `block_length` (Politis-White 2004 with the 2009 correction; the larger of the estimates on x and on demeaned x squared, as in
`quantdesk.validation`), `bootstrap_sharpe`, `bootstrap_sharpe_diff` (paired: same blocks for both series), `newey_west_alpha` (lag rule floor(4 (T/100)^(2/9))),
`mean_t` (Newey-West t of the mean), `psr`, `expected_max_sharpe`, `dsr`, `cscv_pbo`, `min_detectable_sharpe`, `benjamini_hochberg`, `spanning_test`,
`subperiod_table`, `year_table`, `year_share`, `drop_best_days`, `drawdown` (depth, dates, time under water), `turnover_year`,
`cost_break_even`, `mix_with_base`. The bootstraps use cumulative sums over blocks (exact stationary bootstrap, geometric blocks, wrap-around), so that 2,000
draws on 6,000 days take 30 ms at a mean block of 10 days (190 ms at block 1).

### `prereg.py`, `guard.py`, `registry.py`, `validate.py`, `tier.py`, `record.py`, `probes.py` (worker C)
- `prereg.load(id)`: `docs/research/next-level/prereg/<id>.md` starts with a YAML front matter (schema in the module); `prereg.freeze(id, commit)`.
- `guard.dev_panel(id, fetch)`: cuts everything after `dev_end`. `guard.locked_panel(id, frozen_hash, fetch, reader)`: one time, logged **before** the data is returned.
- `registry`: append-only CSV with `fcntl` lock. `validate`: expanding walk-forward with embargo (reuse `quantdesk.validation.walk_forward`), grid average, plateau share.
- `tier.check(...)`: nine criteria with numbers, Tier A, B or C. `record.write(...)`: file contract of docs/RESULTS.md.
- `probes.lookahead(signal, panel, params)`: scrambles the future and compares past weights.

### Added for the 13 pre-registrations
`terms.yaml` (what their text says and the front matter cannot hold; it can add, never replace), `series.py` (return paths that exist already), `sleeves.py` (a book of frozen rules),
`intraday.py` (signals up to 20 minutes before the close, with their own probe), `engine.collect`, `guard.side_panel`, `validate.onto_sessions`, `stats.window_table`, `stats.window_against_rest`.
See `scripts/nl/bench/README.md`.

### `simulate.py`, `calibrate.py` (worker D)
Realistic noise and planted Sharpe ratios; false positive and power tables.

## Interpretations of the protocol used in the code (for the main session's ruling)

| Id | Protocol | Reading used here |
|---|---|---|
| I1 | 3: "leverage above 1 pays T-bill + 1.5%" (2.5% since A1) | on the debit balance, long exposure above 1; short proceeds earn nothing |
| I2 | 3: idle cash | explicit argument; Sharpe is always computed on net minus T-bill, so `cash="zero"` is charged the full T-bill rate |
| I3 | 6.2: "walk-forward or grid average" | which of the two is the headline is fixed in the pre-registration |
| I4 | 6.3: diversifier | mix by trailing inverse volatility (252 days, lagged, monthly) with the base, unless the pre-registration fixes a weight |
| I5 | 6.4: DSR "on its own trials" | on the headline path; N = the candidate's registered development and robustness configurations, at least the number of grid cells; variance over the cells' Sharpes. The figure with all programme trials is reported, not gated |
| I6 | 6.4: PBO | CSCV with 16 blocks, share of splits where the in-sample best cell ranks in the lower half out of sample. **A4:** reported and no gate where the headline is the grid average |
| I7 | 6.6: "t of at least 1.5" | Newey-West t of the mean excess return on the replication set |
| I8 | 6.7: year share, best 10 days | on excess returns: the largest yearly sum of log excess growth over the total; the compounded total without the best 10 days (**A7:** best 3 months for monthly data; `muni_cef_january`: the January instead of the year) |
| I9 | 6.8: tradable | declared by a person, plus the whole-share run has a positive excess Sharpe |
| I10 | 6.3: "against its benchmark" | **A6:** the benchmark the file names (SPY where it says none); several named: the weakest alpha t counts; factors are a gate only for `stockbond_flow` |
| I11 | 6.6: published portfolios | **A5:** sorts that skip the latest month count at lag 0, others do not |
| I12 | 6.2: a price seen before 15:40 | `lag=0` with `execution: intraday_1540`, only where pre-registered and with a passed `intraday.probe` |
| I13 | 4: "confirmatory p-values" | **A9:** `confirm.py`, one-sided Newey-West p of the alpha on the development headline: benchmark of criterion 3 (alpha), SPY (diversifier) |
| I14 | Records for the site | **A10:** `record.py`: total returns with `rf`, excess Sharpe, disclosure check of `quantdesk/evidence.py`; stricter where the holdings are unknown |
