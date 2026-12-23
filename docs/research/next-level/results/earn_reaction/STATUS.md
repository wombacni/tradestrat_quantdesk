# earn_reaction: status of Phase B (development)

Pre-registration frozen (hash cb4df6582762, commit aa0c92e). Rulings of the lead: see the go message
(volume condition as written, delisted set allowed with `acknowledge_unapproved=True`, OSAP set at lag 1).

- 23 Dec 15:10: nothing written yet. Next: `scripts/nl/tests_earn_reaction/` (data.py, rule.py, report.py,
  run_dev.py, run_locked.py, run_replication.py, test file), `config/research/earn_reaction.yaml`.
- 23 Dec 15:22: written: `config/research/earn_reaction.yaml`, `scripts/nl/tests_earn_reaction/` with
  `data.py`, `rule.py`, `report.py`, `run_dev.py`. The whole path runs on made-up data (probe, books,
  statistics). Nothing run on real prices yet except the build of the reduced panel (counts only).
  Next: `test_earn_reaction.py`, then
  `QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store /Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python scripts/nl/tests_earn_reaction/run_dev.py --probe-only`,
  then the same without `--probe-only` (writes registry rows: only once the tests pass), then
  `run_locked.py`, `run_replication.py` (written, not run), `DEV_NOTES.md`.
- 23 Dec 15:37: `test_earn_reaction.py` (22 tests pass), `run_locked.py`, `run_replication.py` written;
  ruff clean. Look-ahead probe on the reduced development panel passed for all five signal forms
  (`probes.json`). Next (writes about 33 registry rows, run once):
  `QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store /Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python scripts/nl/tests_earn_reaction/run_dev.py`
  then `DEV_NOTES.md` and the hand-back. If `result.json` exists, the run is done: do not run it again.
- 23 Dec 15:51: **development run done** (`result.json`, `probes.json`; 33 registry rows; daily paths, trades
  and event lists in `data/store/nl_results/earn_reaction/`). Do NOT run `run_dev.py` again (it refuses without
  `--overwrite`; a rerun would add registry rows). Next: `DEV_NOTES.md`, a last lint and test run, hand-back.
  `run_locked.py` and `run_replication.py` are for the reader only.
- 23 Dec 16:00: `DEV_NOTES.md` written. Running: the two reader preflights with `--check` (they read nothing);
  log in the scratchpad. Next: hand-back to the lead. Nothing else is open on the developer's side.
- 23 Dec 16:10: both reader preflights (`--check`) pass; 22 tests pass; ruff clean. **Phase B is complete on the
  developer's side and handed back to the lead.** Open for the lead: commit `scripts/nl/tests_earn_reaction/`,
  `config/research/earn_reaction.yaml`, this folder and `registry.csv`; then a reader runs `run_locked.py` and
  `run_replication.py` (commands in `DEV_NOTES.md`). The locked and replication data have not been read.

## Reader (reader-earn-reaction)

- Review before the read: timing, signal windows, slots, costs, baseline, delisting checked (own constructed
  end-to-end case passes); 22 tests pass; per-event 60-session mean recomputed outside the engine: +0.876%
  (t 2.70), equal. Found: the continuation rule looks only at tickers that appear in the calendar, not at every
  security-master ticker (15 development stops affected). It changes NO development number (universe path
  identical, no qualifying event touched); a wider search would bridge reverse splits at raw closes (+2,500%),
  so the frozen code is left as it is and the point is reported. Next: full-ticker probe, then
  `run_locked.py --reader reader-earn-reaction --hash $H --check`.
- Full-ticker probe (all 4,125 columns, 6 cuts, 5 signal forms): passed; both --check runs passed. Starting the locked read (log: /private/tmp/claude-501/s/458681496549/scratchpad/er/locked.log). If locked_reads.csv shows an earn_reaction read: do not read again.
- 23 Dec: **locked and replication read once** (`locked.json`, `replication.json`; do NOT read again). Tier C.
  `result_*.json`, `RESULT.md`, `SITE_ENTRIES.md` written; record in `history/snapshots/local-2026-12-23/earn_reaction/`
  (statistics only). Reader is done. Next, for the lead: paste the three blocks of `SITE_ENTRIES.md`, rerun
  `finish_reader.py --record`, commit (incl. `locked_reads.csv`, `registry.csv`, `finish_reader.py`).
