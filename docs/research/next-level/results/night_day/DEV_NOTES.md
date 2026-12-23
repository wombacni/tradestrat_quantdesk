# night_day: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_night_day/`: `rule.py` (lists, two-fill simulator), `probe.py`, `data.py`, `report.py`,
`preflight.py`, `synthetic.py`, three runners, 19 tests on made-up prices; constants in
`config/research/night_day.yaml`. Development ran once: 17 registry rows, `result.json`, `PICK.json` (**night**),
`data_check.json`, `probes.json`; daily paths in `data/store/nl_results/night_day/`.

**Data check (June 2018 to 2022).** 115,511 member-days, 0.04% lack a cross; 6 closing crosses differ from the daily
close by more than 0.5% (FOXA, GEN). 91 to 100 eligible names at 56 decisions. Probes ok, and they react.

**Readings of unclear points.**
1. The headline is the daily mean of the three cells. A purchase at a close is charged with the night it opens.
2. Dividend: the daily store's factor on the open, (O x C / (C - D)), not O + D. A factor above 5% counts only if the
   minute store lists the event. Refused: KDP 2018-07-10 and MTCH 2020-07-01 (also taken out of the ranking) and four of
   QRTEA; checked: none of them was a member or on a list on its day.
3. QQQ has no cross in this data: open of the first and close of the last regular bar, daily prices on 4 days without
   bars.
4. Held all day: cash from an ended series earns the T-bill until the next F. ALXN (2021) and XLNX (2022), both taken
   over, took the -30%; with 0% the night gains 0.4 points a year and the difference to all day does not move.
5. Whole shares: three sub-accounts of 33,333 USD, orders not netted; an order costs the larger of 0.35 USD and 2 bp.
6. The 0% variant is in `result.json`, without a registry row. Rows planned: 17 + 14 + 9 = 40, the cap.
7. Replication: the closing order is sized on the close itself (no 15:48 price), the opening order on the close before.

**For the reader** (commit PICK.json and result.json first; `--check` reads no price):

    export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
    PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
    H=6b5a0d48c032606c1876dbfa788bd90752d64a9e5daf33221f50e941ec07f288
    $PY scripts/nl/tests_night_day/run_locked.py --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_night_day/run_locked.py --reader "<name>" --hash $H
    $PY scripts/nl/tests_night_day/run_replication.py --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_night_day/run_replication.py --reader "<name>" --hash $H

Not done here: knowledge-base entry, tier, site record.
