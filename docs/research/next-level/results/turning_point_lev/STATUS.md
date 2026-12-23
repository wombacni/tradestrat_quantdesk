# turning_point_lev: status of Phase B (development), for whoever resumes

Pre-registration frozen (hash 3f3f2d88da11). Python: `/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`,
`export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`.

1. DONE: `config/research/turning_point_lev.yaml`, `scripts/nl/tests_turning_point_lev/` with `rule.py`,
   `readings.py`, `data.py`, `report.py`, `run_dev.py`, `run_locked.py`, `run_replication.py`, the pytest file.
2. DONE: 27 tests pass, ruff clean; data check and look-ahead probe pass on the development window.
3. DONE (23 Dec 2026): the development run. `result.json` and `probes.json` are here, daily paths in
   `data/store/nl_results/turning_point_lev/`, 38 rows in `registry.csv`. Do NOT run `run_dev.py` again.
4. DONE: `DEV_NOTES.md`; `run_locked.py --check` and `run_replication.py --check` pass (nothing read).
5. NEXT (the lead): commit the code and the results, write the knowledge-base entry. Then a READER who is not
   the developer runs the four commands at the end of `DEV_NOTES.md`.
