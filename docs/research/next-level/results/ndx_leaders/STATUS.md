# ndx_leaders: status of Phase B (development)

Pre-registration frozen: hash 1963a58a7115..., commit d1909e3. Test folder `scripts/nl/tests_ndx_leaders/`,
constants `config/research/ndx_leaders.yaml`. Environment for every command:
`export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`,
`PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`, run from the worktree root.

## Done (times of 23 Dec, CET)

- 10:52 `rule.py` (score, eligibility, lists, books).
- 15:10 `stock_join.py`: the joined panel, run on real data (dates and counts only); the source of an interval
  does not depend on the end date.
- 15:15 `data.py`, `report.py`, `run_dev.py`, `test_ndx_leaders.py` (27 tests pass, ruff clean).
- 15:19 development run: data check ok, look-ahead probe ok for 11 signals, 17 configurations in the registry.
  Run a second time at 15:22 (`--overwrite`) only because the first labelled the stock books' cost setting as a
  mapping, which the bench's tier check refuses; the numbers are identical. 34 registry rows, 17 configurations.
  `result.json`, `data_check.json`, `probes.json` are written.

- 15:40 `foreign.py`, `published.py`, `run_locked.py`, `run_replication.py`; 34 tests pass, ruff clean. The
  preflights (`--check`) of the locked run and of three replication sets pass on real development data; no read
  was logged. Loaders of all four sets tried for shapes and dates only.
- 15:45 final development run with the final code (identical numbers; 51 registry rows, 17 configurations).
  `DEV_NOTES.md` written. **Phase B is complete; nothing is left to do for the developer.**

## Next (for the lead and the reader)

Commit the code, then the reader runs the commands in `DEV_NOTES.md` (locked period once, each of the four
replication sets once). The knowledge-base entry is not written yet.

## For other developers

**The joined panel is ready to import** (23 Dec, 15:10):

```python
import sys; sys.path[:0] = ["scripts/nl/data", "scripts/nl", "."]
from tests_ndx_leaders import stock_join
j = stock_join.joined_panel("ndx100", end)          # or "sp500"; with_bars=True adds open, high, low, volume
j.close      # total-return levels, date x column (store ticker, or "<symbol>.dl" from the delisted set)
j.close_raw  # closes as traded
j.member     # bool: index member on the day
j.sources, j.jumps, j.missing; stock_join.coverage(j)
```

Pass the `end` the guard gives your fetch function: nothing after it is in the result. Read the module text for the
faults of the delisted set. Known and not repaired by the frozen rule (tolerance 1%): the 2-for-1 days of CERN
(27 Jun 2011, 1 Jul 2013), COG (26 Jan 2012) and the share dividend of DISCA and DISCK (7 Aug 2014) stay in the
delisted-set series as false moves of about -50%; they are listed in `j.jumps` with `set_to_zero` False. The
delisted set has nulled closes on 11 dates, so some of its names miss a "505 closes in 510 sessions" rule between
October 2014 and July 2016 (four Nasdaq-100 names). `ndx_leaders` drops second share classes through `drop_labels`; the default keeps
them.
