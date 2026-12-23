# band_stocks: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_band_stocks/`: `features.py` (per name), `book.py` (slots, trade log), `probe.py`,
`data.py`, `report.py`, `checks.py`, three runners, 15 tests on made-up bars; constants in
`config/research/band_stocks.yaml`. Development ran once: 17 registry rows, `result.json`, `data_check.json`,
`probes.json`; daily series and trades in `data/store/nl_results/band_stocks/`.

**Data check (23 May 2018 to 30 Dec 2022, 1,161 sessions).** 148 names, 119,033 member-days, 119,026 with bars,
114,744 with band and size at every check, 2 without a closing cross, 10 early closes. Probes ok (5 slots; 20
slots long and short) and they react to the last bar before a check.

**Readings of unclear points.**
1. "First day with a full band": at least half of the day's members have band and size at every check (Nasdaq-only
   bars leave many names short of some minute in 2018). Set before any performance was seen.
2. A sale frees its slot at the check even if it fills later (no bar in that minute), and an unfilled order keeps
   its slot. Sizes use the day's open. So gross value can briefly exceed 1.5: peak 2.0 with 5 slots.
3. Distribution days: the close before is divided by the factor. FOX/FOXA: lookbacks restart.
4. The twins use closing cross to closing cross (and open to cross), price returns without dividends.
5. Whole shares: each order is charged max(2 bp, 1 USD). The account shrinks, so the minimum bites harder
   (25% of capital left; 0.3% at double cost).
6. Parent with this file's fill: every bar's open but the first is set to its close. QQQ has no bars from
   30 Nov to 5 Dec 2022.
7. Grid headline: daily mean of the four cells. Twin exposure: mean of the cells (0.65).

**For the reader** (`--check` reads nothing). Rows: locked 19, replication 4, total 40. After 21 Dec 2026 the QQQ,
IWM and DIA closes are continued by minute price returns.

    export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
    PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
    H=781894780189e2aa063632d4de05239e33b4424226cf000227e89c3c9dd49e57
    $PY scripts/nl/tests_band_stocks/run_locked.py --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_band_stocks/run_locked.py --reader "<name>" --hash $H
    $PY scripts/nl/tests_band_stocks/run_replication.py --set iwm_dia_2018_2026 --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_band_stocks/run_replication.py --set iwm_dia_2018_2026 --reader "<name>" --hash $H

Not done here: the knowledge-base entry. The locked run takes about 10 minutes.
