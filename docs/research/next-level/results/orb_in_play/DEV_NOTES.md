# orb_in_play: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_orb_in_play/`: `rule.py` (one row per name and session, fill simulator, selection),
`probe.py`, `data.py`, `report.py`, `preflight.py`, three runners, 15 tests on made-up bars; constants in
`config/research/orb_in_play.yaml`. Development ran once: 15 registry rows. Daily paths and trades are in
`data/store/nl_results/orb_in_play/`, not in git.

**Data check.** 1,163 sessions from 21 May 2018, 119,232 member-days with bars, 99.9% ready, 2 closing crosses
missing. RV on 17 split days 0.26 to 2.07: the volume is split-adjusted. Look-ahead probe ok (6 names, 10 sessions, 2
early closes).

**Result.** Excess return -2.5% a year, Sharpe -1.02; before cost 0.0%. All four cells are negative. Falsifiers 1 and 2
would have fired; falsifier 3 not, but by nothing (+0.005 initial risks a trade, -0.13 to 0.15).

**The fill decides.** Resting stop orders make +0.20 initial risks a trade before cost, the next-minute fill -0.01. The
resting row is an upper bound: it assumes a fill at the level without slippage, and its stop is not checked inside the
entry bar. It is negative at 4 bp.

**Readings of unclear points.**
1. Exposure (twin) is over session minutes, as in `intraday_band`: 0.050. Over 24 hours it is 0.013.
2. Members: raw index intervals, because `universes.membership` drops names without a daily file; VTRS is MYL.
3. Member returns: daily store, or the closing cross (no dividends) where the store has none (10% of member-days).
   Spin-offs are added back, also in the true range.
4. Look-backs restart at a new company or a missing session. The first session's true range is high minus low.
5. Least in play has no RV floor, so it has two different books; averaged over the same four cells.
6. Whole shares: sized at the range high, each cell its own 100,000 USD account.
7. Intervals per trade resample whole days.

**For the reader** (`--check` reads nothing and runs the engine's check on every registry row):

    export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
    PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
    H=49b90a28bcadcae4ec601a872a8f124638f11f5e60b4e08106161ff2af2573a9
    $PY scripts/nl/tests_orb_in_play/run_locked.py --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_orb_in_play/run_locked.py --reader "<name>" --hash $H
    $PY scripts/nl/tests_orb_in_play/run_replication.py --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_orb_in_play/run_replication.py --reader "<name>" --hash $H

Expected rows: 15 locked, 8 replication; 38 of 45 in all. Not done here: the knowledge-base entry.
