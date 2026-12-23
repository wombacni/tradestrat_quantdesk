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

## Reader (reader-turning-point)

1. Review DONE, no bug that changes numbers: code matches the frozen text, committed, 27 tests and both --check runs
   pass; SPY and QQQ development (all cells) recomputed in plain pandas, identical. NEXT: the reads, once each:
   `$PY scripts/nl/tests_turning_point_lev/run_locked.py --reader reader-turning-point --hash 3f3f2d88da11f2288af67e106e047a99814a1da9b5861b3d8a18e9e7ee1cf829` then run_replication.py
   (same arguments; includes the side read).
2. Locked read, four replication sets and side read: DONE (reader-turning-point, logged). DO NOT READ AGAIN. Outputs
   locked.json, replication_<set>.json, side_us_market_1969_1992.json, replication.json (loss claim: falsified).
3. NEXT: `$PY scripts/nl/tests_turning_point_lev/finish_reader.py` (to be written after the sisters'): tier check from
   saved paths, plus one whole-share run on development (published form, scale 0.5, chosen before running).
3. DONE: `finish_reader.py` (reads nothing again; can be rerun). Tier B (failed 3 and 4, 9 not shown), loss claim
   falsified, p 0.081. One whole-share row (C8_whole_shares) added. 4. `RESULT.md` DONE. 5. Site record DONE
   (statistics only). 6. `SITE_ENTRIES.md` DONE. 7. `ruff check` clean. Yearly returns of the sources were removed from
   replication_*.json and side_*.json (full copies in the store folder, `full_*.json`).
The reader's work is finished. Nothing is committed; the lead commits results, `registry.csv`, `locked_reads.csv`.
