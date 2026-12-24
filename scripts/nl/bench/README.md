# The test bench: how a test team uses it

One library for every strategy test of the next-level programme, so that results are comparable. The rules are in
`docs/research/next-level/PROTOCOL.md`; formulas, timing and the reading of unclear points in
`docs/research/next-level/bench/DESIGN.md`; the proof that it works, and how often the bar is right and wrong, in
`docs/research/next-level/bench/VALIDATION.md`.

`example.py` is a complete run on made-up data (3 seconds). Start by copying it.

```bash
PY=.venv/bin/python
$PY scripts/nl/bench/example.py                                       # the whole path from signal to verdict
PYTHONPATH=scripts/nl:. $PY -m bench.prereg check                     # do all pre-registrations parse?
PYTHONPATH=scripts/nl:. $PY -m bench.prereg freeze-all <code commit>  # main session only
$PY -m pytest -q scripts/nl/bench/tests                               # about two minutes
```

## The path of a candidate

1. **Pre-registration.** `docs/research/next-level/prereg/<id>.md` with the front matter described in `prereg.py`. What the
   text of the 13 frozen files says and their front matter cannot hold is in `terms.yaml` (it can add, never replace).
   Without a frozen file there is no development data.
2. **Signal.** A function `signal(panel, **params)` that returns a weights frame: one row per decision date, dated t,
   from data through the close of t, as fractions of NAV. No row means no trade. Take prices only from `panel`; never write
   into it; take month ends from the calendar, not from the rows left after dropping gaps.
3. **Look-ahead probe**, before any performance: `probes.lookahead(signal, panel, params)`. It must be `ok`; read its
   `warnings` too. It cannot see data that the signal loads by itself.
4. **Development.** All cells run together, each writes its registry row by itself:

```python
import sys; sys.path[:0] = ["scripts/nl", "."]
from bench import engine, guard, prereg, probes, tier, validate

pre = prereg.load("my_id")
panel = guard.dev_panel("my_id", fetch)      # fetch(start, end) -> {"prices", "rf", "extra", "static"}
info = engine.RunInfo(team="3B", candidate="my_id", hypothesis_id="H1", purpose="dev", params={})
grid = engine.run_grid(panel, signal, pre.grid, engine.Costs(**pre.costs), cash=pre.cash, info=info)
head = validate.headline(pre, grid)          # the path the pre-registration fixed
```

5. **Dress rehearsal**, before the read: `rehearse.rehearse("my_id", run)` runs the real reader code on made-up prices under
   the real locked rules (purpose, frozen grid, dates) and writes nothing. `reader.Read` and `reader.main` are the whole
   command line of a read, `--check` included: use them instead of copying a `run_locked.py` (module text of `reader.py`).
   **Locked period and replication**, once, by someone from another team: `guard.locked_panel("my_id", frozen_hash, fetch, reader)` and
   `guard.replication_panel("my_id", frozen_hash, "set name", fetch, reader)`. The read is logged before the data is loaded, so a crash
   counts too: try the loader on the development period first. Only the frozen grid runs there. Gates and placebos: `guard.side_panel`.
6. **Verdict.** `tier.from_results(...)`, then `tier.check(...)`: nine criteria with numbers, and what is missing.
7. **Confirmatory p-value** (amendment A9): `confirm.confirmatory_p(pre, head, benchmark=...)` for role alpha, `spy=...` for a
   diversifier; `confirm.stopped_early(pre, reason)` counts with p = 1; `confirm.programme(results, prereg.every_id())` gives the Benjamini-Hochberg table and refuses a
   missing candidate.
8. **Record** for the site: `record.write(...)`. `ret` is the total return, `rf` the T-bill, the Sharpe is on the excess (amendment A10). Without a daily file, statistics
   only: when one instrument dominates, when the holdings are unknown (`Headline.held` is None) or when the source is licensed (French, JKP, OSAP, AQR, futures, Cboe, foreign indices). It needs
   the shared record layer of `research/corrections` in `quantdesk/`; until that is merged it refuses to write.

## Which module

| Module | For | Note |
|---|---|---|
| `engine.run_weights`, `run_grid` | target weights: ETFs, stocks, crypto, cash | lag 1, drift, costs, borrow, financing at T-bill + 2.5% or more |
| `shares.run_shares` | the same weights in whole shares, 100,000 USD | prices as traded, dividends, splits; criterion 8 |
| `events.run_events` | dated orders with holding periods, entries at the open or close | one row per order |
| `futures.run_futures` | contracts with explicit rolls | profit from price differences of one contract, never a percentage of a back-adjusted level |
| `series.run_series`, `run_series_grid` | returns that exist already: published portfolios, pooled or window series | no simulation, you state the cost; `levels()` puts them into a panel |
| `sleeves` | a book of frozen rules: shares, caps, netting, overlays | read the timing table in the module text |
| `intraday` | signals from minute bars up to 20 minutes before the close | `lag=0, execution="intraday_1540"`, only where the pre-registration allows it, and only with a passed `intraday.probe` |
| `engine.collect` | a grid whose cells were run one by one with any of the above | the same `GridResult` as `run_grid` |
| `stats.window_table`, `window_against_rest` | one bet per window (a January, a month end) | the window is the unit, not the day |
| `validate.onto_sessions` | crypto on calendar days, before it is mixed with stocks | 365 to 252 days a year |

## Easy to get wrong

- `rf` is a **decimal return per period**, known in advance; the guard refuses annual or percent figures.
- `extra` tables need a date index or a `date` / `available` column as datetimes. Give `available` (when the value was published)
  wherever it differs from the date the value refers to. A table without any date goes into `static`.
- A missing price raises. `missing="hold"` carries the position and lists it. Delisted names need `delisting={symbol: return}`;
  a series that stops in the last 5 days of the data counts as delisted only if it is named there.
- `cash` has no default. The Sharpe is always on net minus T-bill, so `cash="zero"` costs the full T-bill rate.
- Start the evaluation when the strategy can trade: a long flat stretch at the start lowers the Sharpe (0.99 to 0.63 in one
  test), stretches the bootstrap blocks and distorts the overfitting probability.
- `exposure` and `n_pos` are start-of-day: a strategy that opens and closes within the day shows zero.
- A run at lag 0 without the label above is an upper bound. The tier check does not accept it as evidence.
- A bug found late: `registry.mark_invalid({...}, reason)`, then run again. Rows are never edited.
- Commit `registry.csv`, `locked_reads.csv` and `prereg/frozen.csv` right after use: git is their only backup.
- Stocks with dead names: `quantdesk.us_panel.load(...)`; its `delisting("by_reason_v1")` is the `delisting=` argument here.
- Tests of your own: set `QUANTDESK_NL_ROOT` to a temporary folder, so that nothing reaches the real registry.
