# dip_overlay: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_dip_overlay/`: `rule.py` (state, book, both forms, constants, random placements),
`data.py` (fetch functions, close calendar, data check), `report.py` (probes, runs, statistics), three runners,
24 tests on made-up data. Constants: `config/research/dip_overlay.yaml`. Development ran once: 16 registry rows
(2 dev, 14 robustness), `result.json`, daily paths in `data/store/nl_results/dip_overlay/`.

**Data check (2016 to 2021, 1,511 sessions).** No missing session, bar or price; no bar after the scheduled close;
12 early closes; no hole at the cutoff. Daily-bar IBS against minute-bar IBS: correlation 0.994 (QQQ) and 0.990
(SPY). Last minute bar to official close: median 1.1 and 1.0 bp. All 10 look-ahead probes ok.

**Check against the parent.** The parent row on the bench gives 0.803 [0.25, 1.37], 4.6% a year, largest loss -5.2%,
mean exposure 0.074; the record says 0.805, 4.6%, -5.2%, 0.074. The signal is the parent's.

**Readings of unclear points.**
1. Mean exposure: start-of-day, over the days a position is held, fixed at six decimals (1.074553 and 1.094815;
   betas 1.108240 and 1.130218). The twin of the average is the average of the two cells' twins.
2. Next-day form on the same days: first row dated 31 Dec 2015, so both forms hold from the close of 4 Jan 2016. In
   the replication sets the first bar decides and the book is filled a session later.
3. Index set: one account; the row decided on 30 Sep 1985 changes the core to ^NDX; states start off in each
   segment; the constant's level is per segment.
4. An order day sets the whole book to target, the core included.
5. Random placements: each fund's runs separately, one day off between runs at least; one registry row per
   cell, without a Sharpe.
6. Condition: criteria 2 and 7 on the development difference, criterion 5 by the reader. Already false.
7. Deflated Sharpe on the line: beside the bench's own figure (72 parent trials plus 16 rows).
8. `tier.from_results` would count both replication sets: pass the index set only.

**For the reader** (after the code is committed; `--check` first, it reads nothing):

    export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
    PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
    H=738adff3eec0f066af5783243a622fc57f255321f042a23da797a3ded9f73156
    $PY scripts/nl/tests_dip_overlay/run_locked.py --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_dip_overlay/run_locked.py --reader "<name>" --hash $H
    $PY scripts/nl/tests_dip_overlay/run_replication.py --set funds_next_day_1999_2015 --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_dip_overlay/run_replication.py --set funds_next_day_1999_2015 --reader "<name>" --hash $H
    $PY scripts/nl/tests_dip_overlay/run_replication.py --set indices_before_the_funds --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_dip_overlay/run_replication.py --set indices_before_the_funds --reader "<name>" --hash $H

`run_locked.py` needs `result.json` and `dev_headline.parquet` of the development run. Readers' runs carry a
missing price and list it. Not done here: the knowledge-base entry and the whole-share run.
