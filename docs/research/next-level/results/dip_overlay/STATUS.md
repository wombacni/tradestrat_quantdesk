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

## Reader (reader-dip-overlay), 23 Dec 2026
R1. Review done: timing, state, book, costs, financing, frozen exposure, forms match the pre-registration; 24 tests,
    ruff (venv) and all three --check runs pass; independent recompute of both cells matches (CAGR 28.80%/29.21%,
    Sharpe 1.132/1.125, max daily gap 0.18 bp); parent row reproduces the record. No bug. Next: the reads:
    $PY scripts/nl/tests_dip_overlay/run_locked.py --reader reader-dip-overlay --hash 738adff3eec0f066af5783243a622fc57f255321f042a23da797a3ded9f73156
R2. Locked and both replication reads done once (locked_reads.csv). Saved: locked.json, replication_*.json. Do NOT rerun. Next: verdict (finish_reader.py).
R3. Verdict, result_*.json and site record written (finish_reader.py --record). Next: RESULT.md, SITE_ENTRIES.md.
R4. RESULT.md and SITE_ENTRIES.md written; reader's work done. Left for the lead: paste the three blocks, rerun finish_reader.py --record after the audit entry (delete the record folder first), commit.
