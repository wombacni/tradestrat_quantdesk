# intraday_band: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_intraday_band/`: `rule.py` (fill simulator), `probe.py`, `data.py`, `report.py`,
`preflight.py`, three runners, 12 tests on made-up bars; constants in `config/research/intraday_band.yaml`. Development
ran once: 14 registry rows, `result.json`, `data_check.json`, `probes.json`; daily paths and every decision in
`data/store/nl_results/intraday_band/`.

**Data check (2016 to 2021, 1,511 sessions).** 70 (SPY) and 115 (QQQ) missing minutes, 12 early closes, every session
has its opening bar and volume, no bar after the close. Last bar against official close: median 1.0 and 1.1 bp. Four
look-ahead probes ok (12 sessions each, 3 or 4 early closes), and they react to the last bar before a check.

**Readings of unclear points.**
1. Results start on the first session with a full 14-session band at every check (25 Jan 2016).
2. A session counts for s(HH:MM) only if it has the bar stamped one minute earlier. A missing fill bar: the next one;
   none left: no trade.
3. Sizing volatility: total-return daily closes (ext/etf_daily) to the day before. Previous close for the band: last
   minute bar, unadjusted.
4. The book is the daily mean of the two funds (rebalanced daily). Cost is on each fill's value.
5. Twin: each fund at its time-weighted exposure (size x share of session minutes held; 0.203 both), constant weight,
   no trading cost.
6. "Double" doubles each cost model's own rate.
7. Side read `after_the_paper`: a slice of the locked series (2 more registry rows). DAX has no cell or cost-model
   rows: 8 rows. Total at most 38 of 40.

**For the reader** (commit the code first; `--check` reads nothing):

    export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
    PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
    H=0af7c6b2a234daccfe8304e31bfc4b417172afbaa65ef69eeb55161ec46cbf30
    $PY scripts/nl/tests_intraday_band/run_locked.py --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_intraday_band/run_locked.py --reader "<name>" --hash $H
    $PY scripts/nl/tests_intraday_band/run_replication.py --set dax_cfd_2013_2026 --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_intraday_band/run_replication.py --set dax_cfd_2013_2026 --reader "<name>" --hash $H

Not done here: the knowledge-base entry and a whole-share run.
