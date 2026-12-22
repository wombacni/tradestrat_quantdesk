# cboe_vix_futures: Cboe VIX (VX) and Mini VIX (VXM) futures, daily by contract

Retrieved 2026-12-22 (UTC 2026-12-21 evening). Raw and clean files: `data/store/ext/cboe_vix_futures/`
(URL, time, size and SHA-256 of every file in `provenance.jsonl`). Build: `scripts/nl/data/build_vol.py`
(`download`, `futures`).

## Sources

- Contracts from 2013: `cdn.cboe.com/data/us/futures/market_statistics/historical_data/VX/VX_YYYY-MM-DD.csv`
  (and `VXM/`), listed by `www.cboe.com/us/futures/market_statistics/historical_data/product/list/VX/`.
- Expiries 2004-2013: `cdn.cboe.com/resources/futures/archive/volume-and-price/CFE_<month><yy>_VX.csv`, the
  list offered on Cboe's "Historical Data Archive" page.
- Official final settlement values: `CFE_FinalSettlement_Archive.csv` (same folder) and
  `www-api.cboe.com/us/futures/market_statistics/final_settlement_prices/csv/`.
- 638 VX, 81 VXM and 112 archive files; no download failed.

## Terms

Cboe website terms (updated 2022-11-16): materials may not be copied, altered, distributed or stored in a
retrieval system without written consent except as fair use; one downloaded copy is allowed for personal,
non-commercial use in connection with Cboe products; no derived products or indices; no use to check or
correct other data without consent. They say nothing about automated download. So: private research on one
laptop only, never commit or republish. The literal terms are narrower than a local research database.

## Coverage

| Series | First | Last | Contracts | Rows |
|---|---|---|---|---|
| VX monthly and weekly | 2004-03-26 | 2026-12-18 | 276 monthly, 462 weekly (from 2015-07-22) | 62,594 |
| VXM monthly | 2020-08-10 | 2026-12-18 | 81 | 9,073 |

Expired contracts are all present: each of the 723 official final settlement values (2004-05 to 2026-12) has
its contract file. Monthly curve: M1 complete from 2006, M1-M2 from 2007, M1-M7 from 2009, M1-M8 from 2012.
Before that, months were not listed or not settled (kept as NaN, never filled with a farther contract).

## Adjustments made

- **Multiplier change 2007-03-26** ($100 to $1,000, quoted price divided by 10; Cboe DataShop page): price
  fields dated before it are divided by 10, as are final values of earlier expiries. Volume and open
  interest are left alone (same notional per contract). Proof in the data: the April 2007 contract settled
  133.3 on 03-23 and 13.38 on 03-26 (VIX 12.95, 13.16). After scaling, median M1/VIX is 1.027 before the
  date (640 days) and 1.014 after it (2007-03 to 2009, 700 days).
- Settle 0 means not given (NaN). On zero-volume days open and close are placeholders and high and low may
  be quotes: all four are NaN. Two exact duplicate rows (weekly 2020-03-25) dropped.
- One impossible settle set to NaN: 2008-04-21, February 2009 contract, 1.000 between 23.55 and 23.48. Left
  as published: 2008-10-30, August 2009 contract, 18.14 between 32.16 and 35.00 (no open interest, M10).
- 2013 exists in both layouts: 1,427 shared rows, no differences; the archive row is used because the
  current files have no settle before 2013-05-20. Contracts expiring in 2014 have no settle before that date.

## Timing (point in time)

- Daily settlement moved from 3:15 p.m. to 3:00 p.m. Chicago (16:15 to 16:00 ET) on **2020-10-26** (Cboe
  notice C2020101500; 12:00 Chicago on early closes). Trade-at-settlement closing time moved from 15:13 to
  14:58 Chicago.
- A rule deciding before 15:40 or 15:50 ET never knows the day-t settle, in either regime. Use settles
  through t-1 (lag 1). A return from settle t to settle t+1 assumes a fill at the settle of t, which needs a
  trade-at-settlement order; whether the owner's broker offers any VX futures has not been checked.
- **On the expiry date the file's settle is the final settlement value** (a special opening quotation of VIX
  that morning), not an afternoon settle. The expiring contract stops trading at 8:00 Chicago (VIX fact sheet).
- Final value against the previous day's settle: median gap 0.51 points, 95th percentile 2.16, largest 11.53
  (723 expiries). Do not use the last settle as the exit price of a position held to expiry.

## Expiry calendar

Wednesday 30 days before the third Friday of the following month (VIX fact sheet). The build moves it to
the previous business day when that Wednesday or Friday is a holiday (our implementation, for example
2014-03-18). The rule reproduces 274 of 276 listed monthly expiries; 2004-07-14 and 2004-10-13 follow an
earlier rule (one week sooner). Listed dates are used where a contract exists.

## Checks (section 7)

- Duplicates: none after cleaning. Non-positive settles: none. High below low: none; 2 closes outside the
  day's range (2015), kept.
- Calendar against SPY: no NYSE day missing; VX also traded on 2015-04-03, 2018-12-05 and 2025-01-09, when
  stocks were closed. Three contracts have inner gaps: 2007-06 (24 days), 2009-07 (41), 2013-07 (5).
- Front-contract daily moves above 25%: 21, on market stress days (my judgement; largest 2018-02-05, +113%).
- Settles missing in the clean table: 473 rows. M1, M2, M4, M7 settle series: longest unchanged run 2 days.
- **Second source 1** (two Cboe publications): official final values against the expiry-day row of the
  contract files, 723 compared, 722 within 0.005, largest difference 0.009.
- **Second source 2** (independent, data check only): constant 30-day return from these settles against VIXY
  (Yahoo). From 2020-10-27: 1,544 days, correlation 0.9976, median absolute difference 17 bp, mean difference
  +0.8% a year. 2011 to 2020-10-23: correlation 0.925, median 58 bp, mean -5.5% a year; the difference
  reverses the next day (autocorrelation about -0.5) and 5-day correlations are 0.97 to 0.99 in each year. My
  reading: the settle was fixed 15 minutes after the ETF close. A one-day shift gives correlation -0.02.
  Months 4-7 against VIXM: 0.974 after, 0.927 before.
- VXM settles equal VX settles on all 9,073 shared rows.
- **Published number:** Cboe's final settlement page gives 24.58 for VX/Z6 (2026-12-16); the contract file
  gives 24.58. K04 (2004-05-19): 183.55 in the archive, 18.355 here after scaling.

## Loaders (`scripts/nl/data/loaders_vol.py`)

`vx_contracts()`, `vx_monthly_wide(n=8)`, `vx_final_settlement()`, `vx_roll_returns(roll_days, rank)` and
`vx_constant_maturity_returns(first=1, last=2)` (4, 7 for mid-term). Returns are decimal, of the same
contract on both days, without collateral interest, fees or costs. The constant-maturity rule rolls an equal
fraction each day between monthly settlements, in contract numbers (the ProShares prospectus describes the
S&P index that way; the S&P methodology itself was refused with HTTP 403 and was not read, so the exact day
boundaries are our implementation). `roll_days=n` leaves a contract n trading days before expiry; 0 holds
into the final value. Returns are NaN where a contract is missing (18 days in 2006).
Day counts use the calendar as it turned out, including unscheduled closures: a very small hindsight.

## Do not use for

Back-adjusted levels or percentage changes of a rank column of `vx_monthly_wide` (it jumps at rolls);
intraday or 15:50 ET signals; fills at the settle without stating the order type; prices of thin far or
weekly contracts as executable; anything published.
