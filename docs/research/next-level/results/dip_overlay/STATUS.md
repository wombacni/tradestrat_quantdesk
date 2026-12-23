# dip_overlay: status of Phase B (development), for whoever resumes

Frozen pre-registration: `docs/research/next-level/prereg/dip_overlay.md`, sha256 `738adff3eec0...` (frozen.csv).
Brief: `docs/research/lines/high_return/notes/03_test_brief.md`, Phase B. Environment for every command:

    cd /Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/determined-lovelace-e779e9
    export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
    PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python

## Done

1. Code written: `scripts/nl/tests_dip_overlay/` (`rule.py`, `data.py`, `report.py`, `run_dev.py`, `run_locked.py`,
   `run_replication.py`, `test_dip_overlay.py`), constants in `config/research/dip_overlay.yaml`.
2. Data check and look-ahead probes on the development panel: ok (`probes.json`; 10 books; no registry row, no
   performance). Command: `$PY scripts/nl/tests_dip_overlay/run_dev.py --probe-only`.

3. Tests and lint pass: `$PY -m pytest -q scripts/nl/tests_dip_overlay` (24 passed) and
   `ruff check scripts/nl/tests_dip_overlay`.

4. Development run DONE once (23 Dec 2026): `result.json`, 16 registry rows, daily paths in
   `data/store/nl_results/dip_overlay/` (`dev_*.parquet`, `dev_headline.parquet` is needed by `run_locked.py`).
   Do NOT run `run_dev.py` again (it refuses without `--overwrite`; a rerun only repeats registry rows).

5. `DEV_NOTES.md` written. The readers' scripts pass `--check` for the locked period and both replication
   sets (nothing read; `locked_reads.csv` has no `dip_overlay` row).
6. Hand-back to the lead sent.

## Next (lead, then a reader who did not develop the rule)

7. Commit `scripts/nl/tests_dip_overlay/`, `config/research/dip_overlay.yaml`,
   `docs/research/next-level/results/dip_overlay/` and `registry.csv`. The readers' scripts refuse uncommitted code.
8. Knowledge-base entry for `dip_overlay` (`tests/test_knowledge_base.py` fails until it exists).
9. The one read of the locked period and of each replication set: commands in `DEV_NOTES.md`.

Never run by the developer: `run_locked.py` and `run_replication.py` without `--check`.
