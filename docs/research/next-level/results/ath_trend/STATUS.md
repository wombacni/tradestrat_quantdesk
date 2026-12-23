# ath_trend: status of Phase B (development)

Pre-registration frozen: 2939e3dfa9f1 (commit 398f341). Updated after each finished step.

| Step | State |
|---|---|
| 1. Code (`config/research/ath_trend.yaml`, `scripts/nl/tests_ath_trend/`) | done, NOT committed (the lead commits) |
| 2. Tests on made-up prices, ruff | done (11 tests pass) |
| 3. Data check (development window) | done: ok (`dev_data_check.json`) |
| 4. Look-ahead probe | done: ok for six decisions at 10 dates (`probes.json`) |
| 5. Development run with registry rows | done: `result.json`; 50 valid rows (3 dev, 47 robustness), 8 earlier rows marked invalid |
| 6. `run_locked.py --check`, `run_replication.py --check` | done: both pass, nothing read |
| 7. `result.json`, `DEV_NOTES.md` | done |

Open, for others: commit the code and `registry.csv`; then the reader's two runs (commands in `DEV_NOTES.md`);
the independent re-implementation; RESULT.md; the knowledge-base entry.
The locked period and the foreign set have NOT been read.
