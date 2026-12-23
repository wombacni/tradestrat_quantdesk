# learned_weights: development notes (23 Dec 2026)

**Result: the test stopped at the first falsifier, "learning changes nothing".** Mean rank correlation with the
composite over 155 development months: 0.985 (60-month cell, limit 0.9), 0.994 (240), 0.999 (960). No return of a
forecast or book was computed. The locked, foreign and OSAP data are unread. Registry: 3 rows without a number.

**How the stop came about.** In 13 of 14 fits `b0` was not positive, so the
registered clause "if b0 <= 0, w = 1" made the learned forecast the composite itself. Only the fit of 31 Dec 2008
learned weights (60-month cell: MOM 0.61, VOL 0.37, RES 0.02, HIGH and MA200 0); in its twelve months the cell
correlates 0.81 with the composite. So the learner was hardly ever allowed to choose.

**Built.** `scripts/nl/tests_learned_weights/` (data, rule, report, three runners, 28 tests on made-up prices);
constants in `config/research/learned_weights.yaml`. Joined panel and foreign loader are imported from
`tests_ndx_leaders` (`stock_join`, `intl_loader`).

**Data check.** 4,779 sessions, 210 month ends from 31 Jul 2001, 188 to 478 eligible names; look-ahead probe ok
at 10 cuts (books and forecast values). Eight listed jumps in delisted-set series, two set to zero.

**Ambiguities and how I read them.**
1. Stop months: the 155 whose realised return ends in development (dates only).
2. `result.json` shows `b0` and each feature's training rank correlation with the target: the fit's inputs, more
   than "the fitted weights". Flagged for the lead.
3. Full windows: the delisted set has nulled closes on 11 dates, so its names are eligible in 43 of 210 months
   only (at most 40), and would be missing in the locked period until about August 2020.
4. False moves of about -50% stay in CERN, COG, DISCA and DISCK (delisted set; the 1% tolerance misses them).
5. Both share classes kept; dollar volume as traded (`mom_div`, C11); a target without a close on t+64 uses
   the last close before.
6. Foreign set (unread): all five countries are filled on the first day after the month ends on which every
   exchange is open; T-bill = mean call money; a hole above 20 sessions starts a new series. Counts only: 39 to
   73 eligible UK names, the other countries nearly complete.

**Commands.** Environment as in `STATUS.md`.
- Tests: `$PY -m pytest -q scripts/nl/tests_learned_weights`
- Development (done, do not rerun): `$PY scripts/nl/tests_learned_weights/run_dev.py`
- Reader: none. `run_locked.py` and `run_replication.py --set foreign|osap` (each with `--reader <name> --hash
  63902e9b... --check`) refuse, because the test stopped.
