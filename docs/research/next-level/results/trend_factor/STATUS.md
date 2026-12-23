# trend_factor: status (Phase B)

- [x] Code and pytest on made-up data (scripts/nl/tests_trend_factor, config/research/trend_factor.yaml); 8 passed, ruff clean
- [x] Data check ok and look-ahead probe ok (9 dates, no reading); eligible 219 (30 Dec 2003) to 476
- [x] First development run; defect found (no decision day in Oct 2012), 8 rows marked invalid, rerunning
- [x] Fixed, rerun: 168 months, 7 valid registry rows; result.json, DEV_NOTES.md written; run_locked and run_replication --check done; locked and replication data NOT read. Phase B complete
