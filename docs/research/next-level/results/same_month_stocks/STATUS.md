# same_month_stocks: status of Phase B (development)

Pre-registration frozen (hash bdd645b2335c). Nothing committed by the developer; the lead commits.
Python: `/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`,
`export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`, worktree root as cwd.

| Step | State |
|---|---|
| 1. `config/research/same_month_stocks.yaml`, `scripts/nl/tests_same_month_stocks/__init__.py`, `rule.py` | written, not yet tested |
| 2. `data.py` (stock panel, delisted-set panel, OSAP and industry panels, data check) | next |
| 3. `test_same_month_stocks.py` on made-up prices (rule, look-ahead, month_sort) | open |
| 4. `report.py` (books, registry rows, statistics), `run_dev.py` | open |
| 5. development run: probe first, then the books | open: no performance has been computed |
| 6. `run_locked.py`, `run_replication.py` (written and smoke-tested, NOT run on real data) | open |
| 7. `result.json`, `DEV_NOTES.md`, ruff, pytest, hand-back | open |

Next command: none yet (step 2 is writing code).

## Update 23 Dec, about 15:15

Steps 1, 2 and 4 written: `rule.py`, `data.py` (one stock panel: store columns plus `DL:<label>` columns of
the delisted set, which only robustness run (b) uses), `report.py`, `run_dev.py`. A smoke run on made-up data
passes (rule, probe, books, statistics, whole shares, long-history rows). No real data has been touched and
no registry row written. Next: the data check and the look-ahead probes on the development data
(no performance):

    <python> scripts/nl/tests_same_month_stocks/run_dev.py --probe-only

then `test_same_month_stocks.py`, `run_locked.py`, `run_replication.py`, then the development run
(`run_dev.py` without the flag: this writes the registry rows, run it once).

## Update 23 Dec, about 15:25

Written: `run_locked.py`, `run_replication.py`, `test_same_month_stocks.py` (42 tests pass:
`<python> -m pytest -q scripts/nl/tests_same_month_stocks`), `ruff check` clean. The development data loads
through the guard and passes the data check (168 decisions, at least 241 eligible stocks, 84 series of the
delisted set added). Still no performance computed and no registry row written.
Next: `run_dev.py --probe-only` (look-ahead probes on development data), and if every probe is ok the one
development run: `<python> scripts/nl/tests_same_month_stocks/run_dev.py` (about 30 minutes; writes about
23 registry rows; do not run it twice, a rerun needs `registry.mark_invalid` first).

## Update 23 Dec, about 15:40

All code written and tested on made-up data (43 tests, ruff clean): `rule.py`, `data.py`, `report.py`,
`run_dev.py`, `run_locked.py`, `run_replication.py`, `test_same_month_stocks.py`. The long-history loaders
build their panels (shape checked only: no return was looked at). Still no registry row.
Now running in the background: the ONE development run (data check, probes, then the books):

    <python> scripts/nl/tests_same_month_stocks/run_dev.py > <scratch>/dev_run.log

If this file has no later update and `result.json` is missing: look at `registry.csv` for rows of
`same_month_stocks`. No rows: start the command above again. Rows but no `result.json`: the run broke after
the books; mark the rows invalid (`registry.mark_invalid({"candidate": "same_month_stocks"}, reason)`) before a rerun.

## Update 23 Dec, about 16:10

Development run in progress: data check ok, look-ahead probe ok for all 16 books (`probes.json`). The books are
running now and write registry rows. See the note above for what to do if `result.json` never appears.

## Update 23 Dec, about 16:50: development done

`result.json`, `probes.json` and `DEV_NOTES.md` are written; 23 registry rows (do NOT run `run_dev.py` again).
Development headline: rule A excess Sharpe 0.40 (-0.02 to 0.93); rank correlation -0.003 (t -0.4); all three
falsifiers met in development. `run_replication.py --check` passes. Running: `run_locked.py --check` (reads only
development and made-up data). Left: final ruff and pytest, hand-back to the lead. The locked period and the
long-history sets have NOT been read; that is the reader's job after the lead commits the code.

## Update 23 Dec, about 17:05: Phase B finished, handed back to the lead

`run_locked.py --check` and `run_replication.py --check` pass (nothing read: `locked_reads.csv` has no row of this
test). ruff clean, 43 tests pass. Open for the lead: commit `scripts/nl/tests_same_month_stocks/`,
`config/research/same_month_stocks.yaml`, the results folder and `registry.csv`; then a reader runs the commands
in `DEV_NOTES.md`. The knowledge-base entry is not written yet.

## Reader, 23 Dec (reader-same-month): finished

1. Review done: no bug that changes numbers; rank correlation recomputed in pandas (-0.00300, t -0.37, equal to the run); 43 tests pass.
2. Long history read once (`run_replication.py`, both sets and both side reads): `replication.json`. Do not run it again.
3. Cache fix in `scripts/nl/tests_same_month_stocks/rule.py` (after the read, because the runner refuses uncommitted code):
   `tests/test_cache_identity.py` 6 passed, folder tests 43 passed, ruff clean, numbers unchanged. Not committed.
4. `RESULT.md`, `SITE_ENTRIES.md`, site record written. The locked period 2019 on was NOT read; do not run `run_locked.py`.
Next: the lead pastes `SITE_ENTRIES.md` and commits. Check with:
`/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python -m pytest -q tests/test_knowledge_base.py tests/test_site_records.py`
