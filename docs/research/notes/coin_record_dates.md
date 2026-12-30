# Are the records of the two coin books dated one day late? (30 December 2026)

**Answer:** America (`coin_premia`): yes. Trend (`coin_neutral`): only half of it. Moving the whole
trend record back a day would not repair it. No Passed condition moves either way.

**Measured** (the books rebuilt from their panels, set against Binance hourly futures bars, every
24-hour window from 48 h before to 48 h after a row's own time; rebuilt records equal the private
`returns.csv`, gap 0.0):

- A row labelled day D, part h, earns from D h+1:00 to D+1 h+1:00 UTC (daily link of book and bars
  0.9996 at that window, 0.95 one hour off, 0 one day off; America 0.992).
- Share of that window on UTC day D: part 0 h 23/24, 6 h 17/24, 12 h 11/24, 18 h 5/24. America uses
  part 0 alone, the trend the mean of all four.
- `close` of row D is the price at D h:00: no look ahead. The code (`crypto_panel.py`, `returns`)
  says the same. `_perpetuals` reads the label as the day before the money; it is the day of it.
- `three_books.py`: `shift(1)` gives the same dates as the record, so the same fault (read in code).

**Pairing with SPY:** SPY runs from close to close (16:00 New York, 20:00 or 21:00 UTC), so the coin
money between the same two moments belongs to the session. Built that way hour by hour:

| daily link with that series / link with SPY | trend | America |
|---|---|---|
| hour by hour (the right one) | 1 / -0.23 | 1 / -0.03 |
| record as it is | 0.69 / -0.10 | 0.40 / -0.02 |
| whole record one day earlier | 0.64 / -0.15 | **0.87 / -0.05** |
| parts 0 and 6 h one day earlier, 12 and 18 h as now | **0.92 / -0.20** | - |

**Other records:** `coin_week` dates a UTC day by its start, which is right (read in code).
`coin_straddles` dates it by its end (close panel as above): one day late too; link with SPY 0.04,
one day earlier 0.10. `cr_fall_goes_on` says in its settings that it is dated by the end (not
measured).

**Repair proposed (not made):** in `coin_trend` shift each part by `h // 12` days before the mean
(0, 0, 1, 1); let `_perpetuals` add no day; no shift in `split` for the two makers; in
`config/research_records.yaml` a new `run` and a `correction` text for both, and `check` of
`coin_neutral` 0.97 and 0.82 (now 0.92 and 0.81: the mean of parts changes; America's stays). Then
`python scripts/research_record.py coin_neutral coin_premia`.

| as on the site -> repaired (to 2024; from 2025) | trend | America |
|---|---|---|
| Sharpe ratio | 0.86 -> 0.93; 0.83 -> 0.85 | 1.60 -> 1.57; 1.13 -> 1.19 |
| at double cost | 0.73 -> 0.79; 0.68 -> 0.69 | 1.32 -> 1.29; 0.79 -> 0.84 |
| largest loss | -14% -> -13%; -14% -> -13% | -9% -> -9%; -9% -> -9% |
| link with SPY | -0.09 -> -0.17; -0.12 -> -0.26 | -0.01 -> -0.03; -0.03 -> -0.08 |

Years move by at most 1.6 points (2025 and 2026 by at most 0.5). Verdicts, P2, P3, P4 unchanged.
Links between records (headline years): trend-America 0.10 -> 0.08; with the week ranking -0.01 ->
0.06 (trend), -0.03 -> 0.06 (America); trend-`ma_gmx_follow` 0.08 -> 0.24.

**Tests:** none checks the date of a record. `test_passed`, `test_site_records` and
`test_knowledge_base` would read the new records. A test is wanted: made-up prices with one jump at
a known hour, and the record must show it on that day.

**Limits:** coins without hourly files hold under 1% of the positions; NYSE half days are treated as
full ones; a two-day boundary at each period end holds parts of neighbouring rows.

**Again:** `python scripts/research_center.py run -- python scripts/research/coin_record_dates.py`
(with `QUANTDESK_STORE`, `QUANTDESK_PRIVATE_REPO` and `QUANTDESK_PRIVATE` set, the last two to the
private clone, read only; about two minutes).
