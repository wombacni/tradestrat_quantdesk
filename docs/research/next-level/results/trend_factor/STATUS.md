# trend_factor: status (Phase B)

- [x] Code and pytest on made-up data (scripts/nl/tests_trend_factor, config/research/trend_factor.yaml); 8 passed, ruff clean
- [x] Data check ok and look-ahead probe ok (9 dates, no reading); eligible 219 (30 Dec 2003) to 476
- [x] First development run; defect found (no decision day in Oct 2012), 8 rows marked invalid, rerunning
- [x] Fixed, rerun: 168 months, 7 valid registry rows; result.json, DEV_NOTES.md written; run_locked and run_replication --check done; locked and replication data NOT read. Phase B complete

## Reader (reader-sonnet-trend_factor, 23 Dec 2026): first locked read (history; resolved below)

- Check before reading: clean. Own code reproduces development to 6 decimals (headline Sharpe 0.438424, momentum
  0.314874, rank correlations 0.013392 / 0.004981); decision days equal the calendar, October 2012 included.
- Locked read started 17:00:56 UTC (logged in locked_reads.csv) and stopped at the momentum book: the bench refuses
  `params={"book": ...}` on a locked panel (no grid cell). `locked.json` was not written; rank correlations and the US
  coefficients were held in memory only and are lost. Saved: the daily and held paths of the two cells.
- Not rerun: the guard allows a second read only by a dated amendment of the main session.
- OSAP read once: falsifier 5 not fired (`replication_osap.json`). Foreign set NOT read; do not run it before the fix
  (its comparison books would be refused the same way).
- Fix needed (not applied): in `report.run_books` the comparison rows' params need `"grid": dict(pre.grid)`.

## Finished (23 Dec 2026)

- Amendment A14: one technical re-read. Locked and foreign read once after the fix (commit 8b7143b); do NOT read again.
- **Tier C**, falsified in the locked period (falsifiers 1, 2, 3; 4 and 5 not fired). RESULT.md, SITE_ENTRIES.md,
  result_locked/replication/tier.json, `finish_reader.py` (saved paths only), record in
  `history/snapshots/local-2026-12-23/trend_factor/`, audit verdict, method note, knowledge-base entry.
- Open: `python scripts/knowledge_base.py render` fails on another test's `failure_class`.
