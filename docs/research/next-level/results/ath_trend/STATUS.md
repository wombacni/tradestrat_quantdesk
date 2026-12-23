# ath_trend: status (read and closed on 23 Dec 2026: Tier C, falsified)

Pre-registration frozen: 2939e3dfa9f1 (commit 398f341). Updated after each finished step.

| Step | State |
|---|---|
| 1. Code (`config/research/ath_trend.yaml`, `scripts/nl/tests_ath_trend/`) | done, committed (59d867b) |
| 2. Tests on made-up prices, ruff | done (11 tests pass) |
| 3. Data check (development window) | done: ok (`dev_data_check.json`) |
| 4. Look-ahead probe | done: ok for six decisions at 10 dates (`probes.json`) |
| 5. Development run with registry rows | done: `result.json`; 50 valid rows (3 dev, 47 robustness), 8 earlier rows marked invalid |
| 6. `run_locked.py --check`, `run_replication.py --check` | done: both pass, nothing read |
| 7. `result.json`, `DEV_NOTES.md` | done |
| 8. Reader's check before the read | done: development books rebuilt with own code (every closed trade and the Sharpe ratios agree); registry rows pass the engine's grid check |
| 9. Locked read | done once, `locked.json`, `result_locked.json` |
| 10. Replication read | done once, `replication.json`, `result_replication.json` |
| 11. Tier, RESULT.md, SITE_ENTRIES.md, record, audit verdict, knowledge base | done |

Verdict: Tier C. Falsifiers 1, 3 and 4 fired, 2 did not. Not done: blind re-implementation, whole-share run.
