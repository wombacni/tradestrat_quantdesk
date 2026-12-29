# Research results: file contract and research protocol

Every research run writes its results into the repo so the dashboard can show them, and so the
development of each strategy stays visible over time. Results only: never prices, price-derived
series of a single instrument, or anything else from which market data could be rebuilt
(the repo is public). Raw data stays in `data/store/` (git-ignored).

## How a result gets onto the site

The site builds itself from committed files with every push to `main` (`.github/workflows/pages.yml`). Nothing is copied
by hand. Three sources, each with its place under Research:

| What you commit | What the site shows | Built by |
|---|---|---|
| An entry in `docs/research/knowledge_base.yaml` | **Every** test, measurement and research line: the tile "Latest results", the list "All tests" (`#/research/tests`) with search and filters, and a page of its own (`#/research/t/<id>`): what was tested, data and period, the verdict in plain words, the figures against the comparison, how far to trust it, links to the full result, the plan and the code | `quantdesk/findings.py` -> `site/data/findings.json`, `findings/<id>.json` |
| A record folder `history/snapshots/<run>/<strategy_id>/` (below) | In addition a strategy page with curves, risk and robustness, and a row in the leaderboard | `quantdesk/lab.py` -> `lab.json`, `lab/<id>.json` |
| A row in the table of the strategy search (`research/lines/high_return/search/CATALOGUE.md`) or a page under `docs/` | "All tests", parts "Strategy search" and "Documents" | `quantdesk/findings.py` -> `findings-search.json`, `findings-documents.json` |

Every widget under Research fills itself from these files; none is kept by hand:

| Widget | From |
|---|---|
| Headline, "Latest results", "All tests" | the knowledge base |
| "Log" (tile and view) | the knowledge base, and `history/lab_log.csv` for tests with a record |
| "Full backtests", "Strategies", "Closest to passing", "Pipeline", "Advice", "Return and risk", "Correlation", "New ideas" | the strategy records |

So for a new result:

1. Write the result page (`docs/research/next-level/results/<id>/`).
2. Add the entry in the knowledge base with a `plain` sentence: what came out, for an investor who is not a statistician.
   It is the first thing the site shows. No tier, test statistic or name of a criterion in it.
3. Write the strategy record, so that the result also stands in the leaderboard, return and risk, the correlation, the
   pipeline, "New ideas" and the log with its figures: add the test's saved daily series to `config/research_records.yaml`,
   a line of advice to `config/audit_verdicts.yaml` and a plain description to `site/assets/strategy-notes.js` (tab "Method"), then `python scripts/research_record.py <id>` (it refuses a series
   that does not give the published figures) and `python -m quantdesk.lab record`. Commit and push the private clone
   first ([HOSTING.md](HOSTING.md)). A test without daily returns of its own says why in the field `no_record` instead.
4. `python scripts/knowledge_base.py check` (it fails when step 3 was left out), then `render`, and `pytest -q tests/test_findings.py tests/test_knowledge_base.py`.
5. Merge to `main`. The next build shows it at the top of "Latest results". A folder without an entry fails the tests; it
   cannot stay invisible unnoticed.

The site's word for the outcome follows from `status` and `failure_class` (`outcome()` in `quantdesk/findings.py`):
*Interesting, not proven* where the entry has the field `interesting` (three conditions,
`research/KNOWLEDGE_BASE.md`, section 2), *Not decidable* for `low_power` and `not_testable`, *Faded or too costly* for
`decay` and `costs`, *Measurement* for `none`, *Not tested* for ideas, *Running* for
`in_progress`, *Passed* only for the strategies of `config/passed.yaml`, and *No gain shown* for every other reason. The data files hold
statistics and sentences from committed pages only, never a series.

**"Passed"** means worth a live paper trade: conditions P1 to P6 of the protocol's amendment A17. It does not mean proven;
live results have to confirm it. The word is given in `config/passed.yaml` and nowhere else, with the weak points and a
source for each answer. A new record that meets P2 to P4 (`python -m quantdesk.passed` shows it) must be named there, as
Passed or with the reason why not, else `tests/test_passed.py` fails. In `lab.json` such a row has `verdict: "pass"`; what
the numbers alone say (rule 9 below) stays beside it as `measured`, and the record itself is not changed.

## Folder layout

```
history/snapshots/<run>/<strategy_id>/
```

- `<run>` is `local-YYYY-MM-DD` (the date the run was made, e.g. `local-2026-12-14`). Older run
  folders are never edited; a new run of the same strategy goes into a new run folder. The dashboard
  shows, per `strategy_id`, the summary with the latest `run_date`; older runs feed the history.
- `local-2026-12-22` holds the corrected reruns under the convention below. The earlier folders
  (`local-2026-12` to `local-2026-12-21-lag1`) use total-return Sharpe ratios and, except
  `-lag1`, do not record the execution lag. Their figures are not comparable.
- `strategy_id`: lower-case `snake_case`, unique across the project, stable once published.

## Files

| File | Required | Content |
|---|---|---|
| `summary.json` | yes | Headline result: the contract in docs/DASHBOARD.md plus the fields below. |
| `returns.csv` | yes, unless withheld | Daily net returns of the evaluated strategy. |
| `tearsheet.json` | instead of `returns.csv` | Finished statistics of a book whose daily returns would reveal prices. |
| `meta.json` | yes | Source, dates, universe, costs, run date, command to reproduce, known biases. |
| `trials.json` | corrected records | Every setting looked at, with its headline metric. |
| `trades.csv` | if the strategy has discrete trades | One row per round trip. |
| `sensitivity.json` | if parameters were searched | The parameter grid and its results. |
| `folds.json` | if walk-forward was used | One entry per fold. |
| `costs.json` | recommended | The headline metric at several cost levels. |

**Withheld daily files.** No `returns.csv` is written when one instrument makes up at least 90% of
the exposure on 10% of the days or more, or on 21 days in a row: the daily returns would give away
that instrument's prices. `report.write_record(publish_daily=False)` writes `tearsheet.json`
instead, with statistics per period, calendar years and drawdown episodes, but no curves, monthly
figures or stress windows. `summary.daily_file` is then false. Limits of the rule: it looks at one
instrument at a time, so a book that is mostly two near-identical securities passes; it is checked
only where the record supplies its holdings (`meta.disclosure.checked`); calendar-year and drawdown
figures are still published.

The withheld daily file is not lost: it goes to the private repository, and the private site shows the
record in full ([HOSTING.md](HOSTING.md), "Private data"). Set `QUANTDESK_PRIVATE_REPO` to the local clone
before writing the record; the public folder is the same with or without it. `write_record(private=...)`
takes what only the private clone may hold: `returns` with the cost columns, `trades` with prices
(`entry_price`, `exit_price`), `meta`. The rule above decides only what is public and stays as it is.

## One convention for all records

`quantdesk/evidence.py` computes every number of a corrected record from one path:

- **Cash.** Idle cash earns the 3-month T-bill rate (FRED DTB3, known at the previous close).
  Idle = 1 minus long weights; short-sale proceeds earn nothing.
- **Financing.** Long weights above 1 pay the T-bill rate plus 2.5% a year.
- **Path.** `ret` = positions + interest - cost; `ret_2x` = `ret` - cost; `ret_gross` = `ret` + cost.
- **Headline Sharpe** is measured on the return above the T-bill (`sharpe_basis: "excess"`); the
  total-return Sharpe is stored beside it (`total_sharpe`). An information ratio is the Sharpe
  ratio of `ret` minus the benchmark's return.
- **Alpha** and its t-statistic (Newey-West) come from the return above the T-bill regressed on the
  benchmark's return above the T-bill.
- **Days** are NYSE sessions (Xetra sessions for DAX rules).
- **Prices.** Known bad days are corrected in memory from `config/price_corrections.yaml` (stored
  files are never rewritten). Renamed tickers are mapped by `config/ticker_changes.yaml` (the same
  company only, never an acquired company to its buyer).
- **Liquidity.** Dollar volume comes from `store.dollar_volume`. Adjusted close x volume is not
  allowed: its old values depend on dividends paid later.

### `summary.json`: fields added to the existing contract

- `universe` (plain words), `benchmark` (`SPY`, `QQQ`, `RSP`, `ew:<universe>` or null),
  `benchmarks` (optional), `family`, `parent` (id of the strategy this one changes).
- `stage`: `idea`, `research`, `candidate`, `paper`, `live` or `retired`.
- `holdout`: `{period, point, lo, hi, read_count, double_cost, excess_sharpe, total_sharpe,
  alpha_ann, alpha_t}`.
- `lag`: execution lag in trading days (1 = implementable, see the protocol). Absent in old records.
- `tradable`, `not_tradable_reason`.
- `sharpe_basis` (`excess`; absent in old records = total return), `excess_sharpe`,
  `total_sharpe`, `alpha_ann`, `alpha_t`, `beta`.
- `selection`: `walk_forward`, `fixed_rule` or `frozen_in_sample`; `in_sample` (true when the
  headline years are those the settings were chosen on).
- `out_of_sample`, `execution`, `cash_convention`: one sentence each.
- `daily_file`: false when `tearsheet.json` replaces `returns.csv`.
- `upper_bound`: `{point, label, ...}`, the same-close figure nobody can trade. Never a headline.
- `audit`: `{verdict: improve|hold|retire, reason, date}` from `config/audit_verdicts.yaml`;
  `retire` sets `stage: "retired"`.
- `correction` (what was wrong and what changed) and `supersedes` (`run`, `metric`, `point`, `lo`,
  `hi`, `double_cost`, `deflated_sharpe`, `verdict`, `sharpe_basis`, `holdout` of the previous run).
- `against_base` (tests of a change to another strategy): `{id, base_sharpe, diff, diff_lo,
  diff_hi, holdout_base_sharpe, holdout_diff}`.
- `deflated_sharpe_basis`, `deflated_sharpe_trial_spread`, `deflated_sharpe_null_variance`.

### `returns.csv`

Columns, in this order; the first two are required:

| Column | Meaning |
|---|---|
| `date` | Trading day, `YYYY-MM-DD`. |
| `ret` | Daily net return after costs, decimal (0.0123 = +1.23%). The path the headline is computed on. |
| `oos` | 1 if that day is out of sample (walk-forward test window or holdout), else 0. |
| `holdout` | 1 if that day belongs to the holdout period, else 0. |
| `exposure` | Gross exposure that day (sum of absolute weights, 1.0 = fully invested). |
| `ret_2x` | Same path at double trading costs. |
| `ret_gross` | Same path before costs. |
| `n_pos` | Number of open positions. |
| `bench_ew` | Daily return of the equal-weight holding of the same point-in-time universe (a basket, so it reveals no single price). |
| `rf` | Daily T-bill return used for cash, financing and the excess Sharpe ratio. |

Single-instrument benchmarks (SPY, QQQ) are not stored here: the dashboard build fetches them.

Which rows, and the flags (the dashboard's tearsheet depends on these rules):

- **Walk-forward strategies:** the file starts at the first out-of-sample day (`oos` = 1 on every
  row); the training years before it are not part of `ret`. **Fixed rules** (no parameter
  selection): the file may start earlier with `oos` = 0 up to the start of the evaluation window.
- `holdout` = 1 from the first day of the holdout; those days are also `oos` = 1.
- **Headline rule.** The headline (`point`, `lo`, `hi`) is computed on the days with `oos` = 1 and
  `holdout` = 0; the holdout is reported separately. Where no day has `oos` = 1 outside the holdout
  (parameters frozen on those years, `selection: "frozen_in_sample"`), it is every day with
  `holdout` = 0, `in_sample` is true and the site says "In sample". The tearsheet's headline block
  uses the same window (not `period`, which is for display) and must reproduce `point`. Do not flag
  years as holdout if the headline includes them.
- `exposure`, `n_pos`, `ret_2x` and `ret_gross` must describe the same path as `ret`. Leave a
  column out rather than fill it from a different parameter set. Without `exposure`, time in market
  is estimated from the days with a non-zero return.
- Do not drop flat days: a day without a position is a row with `ret` = 0 (NaN is rejected).

Do not add the benchmark's return into `ret` unless the strategy really holds it.

### `meta.json`: keys the dashboard shows

Free-form, but these keys are displayed when present: `command` (how to reproduce), `known_biases`
(list of strings), `data_source`, `returns_source` (which series `ret` is), `trades_scope`, `cash`,
`git_sha`, `run_date`.

### `trades.csv`

`id, symbol, side, entry_date, exit_date, days, ret, r_multiple, exit_reason, setup`. `ret` is the
trade's net return on its own capital; `r_multiple` its result in units of initial risk (empty if
the strategy has no stop). No entry or exit prices: they belong in the private repository
(`write_record(private={"trades": ...})`), and the private site shows them ([HOSTING.md](HOSTING.md)).
`entry_date` and `exit_date` are required, and at least one of `ret` and `r_multiple` must be filled
(when `ret` is empty the tearsheet computes win rate and payoff in R). `side` is `long` or `short`.
If the log belongs to a different parameter set than the `ret` path (for example the full-sample
choice, while `ret` is the walk-forward path), say so in `meta.json` as `trades_scope`.

### `sensitivity.json`

```json
{ "metric": "sharpe", "period": ["2004-01-01", "2021-12-31"],
  "axes": { "lookback": [63, 126, 252], "top_n": [10, 20, 30] },
  "rows": [ { "params": {"lookback": 126, "top_n": 10}, "is": 0.81, "oos": 0.55,
              "cagr": 0.14, "max_dd": -0.31, "trades": 412 } ],
  "chosen": { "lookback": 126, "top_n": 20 }, "n_trials_total": 48 }
```

`is` is the in-sample value of `metric`, `oos` the out-of-sample value where one exists, else null.
At most a few hundred rows.

### `folds.json`

`[ { "train": [start, end], "test": [start, end], "params": {...}, "train_metric": 0.9,
"test_metric": 0.4 } ]`.

`train` is the training window actually used (after the embargo), `test` the out-of-sample window;
both are required. `metric` (optional) names what `train_metric` and `test_metric` measure, normally
`sharpe`.

### `costs.json`

Corrected records: `[ { "cost_mult": 0, "sharpe": 0.9, "cagr": 0.15, "headline_metric": 0.9 }, ... ]`
at 0, 0.5, 1, 2, 4 and 8 times the base cost. `sharpe` is above the T-bill; `headline_metric` is the
record's own metric. Older records use `bps_per_side` instead of `cost_mult`; each entry needs one
of the two. Values are measured on the headline window. The tearsheet derives the break-even cost
by linear interpolation, or extrapolation from the last two levels.

Where a cost is charged in points or per share, `ret_2x` and `ret_gross` are left out of
`returns.csv` (the cost divided by the return would be a price); `meta.returns_source` says so. The private repository holds both columns, and the private site shows
the curves at zero and double cost.

## Research protocol (applies to every new result)

1. Point-in-time universes only. A stock may be traded on a date only if it was a member of the
   universe on that date. Today's index members are never used for the past.
2. Decide on the close of day t, trade no earlier than the close of t (weights strategies) or the
   open of t+1 (event strategies with stop orders). Look-ahead tests for every new module.
   **Execution lag.** An order for the close must be in by 15:50 ET, so a decision can use data
   only up to about 15:40 ET on day t. For any rule whose signal needs the day-t close (daily
   high/low/close, a momentum score that uses the day-t close, a trailing volatility through t) the implementable
   headline is **lag 1**: signal on data through the close of t-1, filled at the close of t, earning
   from t+1 (`run_backtest(..., lag=1)`, `params["lag"] = 1` in `momentum_rotation`, `--lag 1` in the
   research scripts). Lag 0 may be reported only beside it, labelled "same-close upper bound, not
   tradable". Exception: what counts is whether the whole signal (ranking, filter, sizing) uses
   day-t data. A score that skips the last 21 sessions does not, so such a book's selection is known
   before the close and lag 0 is tradable for it (`next-level/results/mom_fill/RESULT.md`); a trend
   filter or volatility through t still needs lag 1 or an intraday price. A rule may instead use an intraday price observed before 15:40 ET (1-minute bars, high
   and low of the day so far, last price at 15:40, fill at the official close) if the data has it;
   say so in `meta.json` (`execution`) and give the lag-1 result next to it. Records of the lag-1
   rerun carry `lag: 1` in `summary.json` and `meta.json`. The VIX closes at 16:15 ET, so VIX(t-1)
   is the latest usable value.
   **Data version.** A run on the local store names the state of the data it read: the code from
   `python scripts/data_version.py record <dataset>` (for example `alpaca_daily@1bd0f57e`) goes into the
   `dataset` text of its rows in the trial register and into `meta.json`. A repeat starts with
   `data_version.require(code)`, which stops if the data has changed. Rows from before 24 Dec 2026 have no code.
3. Development period and holdout: develop on data up to 2021-12-31; the holdout 2022-01-01 to
   the last date is read once, after the design is frozen. A holdout that has been read more often
   is no longer untouched: `holdout.read_count` says how often, and the site repeats it.
4. Parameters are chosen by walk-forward (expanding window, 1-year test folds, plateau selection
   from `quantdesk/validation.py`) on the development period. The in-sample optimum is also
   reported, so the gap between in-sample and out-of-sample is visible.
5. Every variant looked at counts as a trial; the deflated Sharpe uses the total.
6. Costs: 5 bp per side on equities and ETFs as the base, plus stop-order slippage where stops are
   used; every headline also at double cost. Measured quoted spreads against these
   assumptions: `research/notes/cost_check.md`.
7. Benchmarks: the strategy must be compared with the benchmark of its universe (SPY for S&P 500
   and broad US, QQQ for Nasdaq-100) AND with an equal-weight holding of the same universe, so that
   gains from the choice of universe are not mistaken for skill.
8. Survivorship: the daily store holds almost no delisted stocks. Report results for 2010 onward
   separately; treat earlier stock-level results as too good. For US stocks from 2016 read
   `quantdesk.us_panel`, which holds the dead companies and pays delistings by reason
   (`docs/research/next-level/data/us_panel.md`).
9. **Verdicts** (`summary.verdict`, `evidence.verdict`; the first rule that applies counts). The
   figures are those of the headline window.
   - `loses`: the headline metric is zero or less (`lags_benchmark` for an information ratio of a
     book that still earned more than T-bills).
   - A test of a change to another strategy: `lags_benchmark` if it is no better than the unchanged
     one, `no_edge` if the 95% range of the difference includes zero.
   - `lags_benchmark`: there is a benchmark and alpha is zero or less.
   - `no_edge`: the metric's 95% bootstrap interval includes zero.
   - `inconclusive`: the interval is above zero but a check fails: positive at double cost,
     deflated Sharpe 0.95 or more, alpha t 2 or more, holdout metric above zero, tradable,
     parameters not chosen on the headline years.
   - `pass`: every check is met. It is a statement about past data, not proof, and not the site's word "Passed", which
     follows from `config/passed.yaml` (above). This mechanical verdict is the evidence behind the word.
10. **Deflated Sharpe**: the lower of two readings, one with the spread of the tried settings'
    Sharpe ratios, one with the spread that estimates without any skill would have. `n_trials`
    counts every setting looked at. It tests against zero, not against the market.
11. **Reruns on better data** (`next-level/PROTOCOL.md`, amendment A16). A frozen rule run again on better data has the
    id `<parent>_d1`, is pre-registered, changes nothing about the rule, and can lower the trust in a record but never
    raise a tier. Done so far: `next-level/results/reruns_wave1` and `reruns_wave2`.
12. **Knowledge base.** Every result, passed or failed, gets an entry in `docs/research/knowledge_base.yaml` with
    its data, period, headline, verdict, failure class, the data it read and what would reopen it
    (`docs/research/KNOWLEDGE_BASE.md`). A result without its entry is not finished
    (`docs/research/next-level/PROTOCOL.md`, amendment A12); `tests/test_knowledge_base.py` checks it.
