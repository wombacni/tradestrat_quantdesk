# mom_fill: development notes (developer, 23 Dec 2026)

**Built.** `scripts/nl/tests_mom_fill/`, `config/research/mom_fill.yaml`. Pre-registration `12fbc3973fa9`, code
`4a836af`. Data and ranking are the parent's; the simulator adds a fill price inside the day. With the store close as
the fill it equals the parent's engine at lag 0 and 1 (below 1e-15 at zero cost).

**Development, 31 May 2018 to 30 Dec 2022, 5 bp.** Difference in compound return a year, 95% interval:

| | points | interval | outcome |
|---|---|---|---|
| b - a | +8.6 | -2.6 to +22.7 | not decided |
| c - a | +7.8 | -3.0 to +21.3 | not decided |
| c - b | -0.7 | -3.8 to +1.9 | not decided |
| d - b | +0.3 | -0.2 to +0.9 | no difference |

Levels a year: a 27.2%, b 35.8%, c 35.0%, d 36.1%, QQQ 11.0%. b - a by year: 2018 -2.5, 2019 -9.3, 2020 +60.9,
2021 +7.7, 2022 +7.6: one year carries it. Names differ on 53% of 55 rebalances (0.56 names on average). Paper-job
computation with the 15:40 price gives b's names on all 55. No replaced fills. Store close equals closing cross
(median and p95 0 bp); store open against opening cross: median 0, p95 23 bp (traded names 21).

**Data.** 107,053 member-days: closing cross missing on 3, opening cross on 42. Look-ahead probe ok.

**How the text was read, and deviations.**
- The daily store ends 11 Dec 2026, so the whole-span read ends there, not on 22 Dec.
- A panel's last day is no rebalance day: 55 in development, 103 in all.
- VTRS takes minute data from MYL. A missing 15:41 bar: the next bar, else the close.
- Development takes a to d at 5 bp only (4 rows; with the read's 16 the cap of 20 holds). No shift or 10 bp
  return has been computed.

**For the integration.** `docs/RESULTS.md` "Execution lag" names the 6-1 score as one that includes day t. It skips
21 sessions, so lag 0 of this book is tradable. Not edited here.

**For the reader** (once; needs committed code; writes `result_locked.json`, `data_check_locked.json`):

    export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
    PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
    $PY -m pytest -q scripts/nl/tests_mom_fill
    $PY scripts/nl/tests_mom_fill/run.py --probe-only
    $PY scripts/nl/tests_mom_fill/run.py --read --reader "<reader name>"

The deciding outcomes are those of this read (`cost_5bp.b_minus_a`, `c_minus_a`, `c_minus_b` for the order rule).
