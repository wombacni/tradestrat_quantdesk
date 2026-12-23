# path_shape: development notes (Phase B, 23 Dec 2026)

**Built.** `scripts/nl/tests_path_shape/`, constants in `config/research/path_shape.yaml`. Panel, R1, R2, solver and book rule imported from `tests_learned_weights(_v2)`. 10 tests on made-up data.

**Paper.** Its details are second-hand (text and package files not opened). This is the desk's model, not a replication.

**Data check.** No problems; 380 to 485 eligible from 2012 (median 278 before, the 2001 row). Look-ahead probe ok at 9 dates.

**Development (47 months, counts neither way).** Forecast against 12-1 momentum +0.68, no stop. Rank correlation: learned +0.012 (t 0.5), momentum +0.009, linear +0.005, 2001-trained -0.009; learned minus momentum +0.003 (t 0.2).

**Readings of ambiguities.**
1. "Trained from July 2001 on the store": the same joined panel, training months from July 2001.
2. `linear` and `store` books: one run each on the mean of the three books' weights (trades net, slightly cheaper than the headline's average of returns).
3. "253 closes": each of the last 253 sessions (after R1) and the 13 month ends.
4. Industries: momentum is months t-11 to t-1; correlations only, one registry row without a number.
5. Foreign months before the first fit do not exist; the panel counts from 2015.

**Registry.** 8 rows a run. A first run crashed after its three cell rows (register=False is refused on real data); those three appear twice, with identical numbers. 11 rows.

**Delisting.** No held series ended, so no 0% / -100% rows.

**For the lead.** A knowledge-base entry is still needed (shared file). Code must be committed before a read.

**Reader** (not the developer), from the worktree root, after the commit:

    export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
    PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
    H=3c601a3f04b2f93f50eee27537cef704553e9617dabc71b5e9d6eea18bd136fc
    $PY scripts/nl/tests_path_shape/run_locked.py --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_path_shape/run_locked.py --reader "<name>" --hash $H
    $PY scripts/nl/tests_path_shape/run_replication.py --set foreign --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_path_shape/run_replication.py --set foreign --reader "<name>" --hash $H
    $PY scripts/nl/tests_path_shape/run_replication.py --set industries --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_path_shape/run_replication.py --set industries --reader "<name>" --hash $H
