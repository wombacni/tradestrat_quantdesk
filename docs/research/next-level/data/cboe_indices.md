# cboe_indices: Cboe volatility and option-strategy index histories, daily

Retrieved 2026-12-22. Store: `data/store/ext/cboe_indices/` (`raw/*_History.csv`, `raw/docs/`, `raw/fred/`,
`raw/yahoo/`, `clean/indices.parquet`, `clean/bad_prints.parquet`). 39 series, 242,413 rows. Build:
`scripts/nl/data/build_vol.py` (`download`, `etps`, `indices`).

## Sources and terms

- `cdn.cboe.com/api/global/us_indices/daily_prices/<SYM>_History.csv`. VXO and EVZ are not there (HTTP 403
  "AccessDenied", the CDN's answer for a missing object). VXO comes from FRED (`VXOCLS`, discontinued).
- Second sources: FRED (`VIXCLS`, `VXNCLS`, `RVXCLS`, `GVZCLS`, `OVXCLS`, `VXEEMCLS`) and Yahoo.
- Cboe terms (updated 2022-11-16) and index disclaimers: no copying, storing in a retrieval system,
  distribution, derived products or use to check other data without written consent; one copy for personal,
  non-commercial use is allowed by the website terms. Private research only, never republish. FRED marks the
  series as copyrighted, citation required. Yahoo data: personal use (yfinance notice).

## Coverage, launch dates and what is back-calculated

Values before the launch date are back-calculated by Cboe with the rules in force at launch, not observed.

| Symbol | Daily data here from | Launch (document) | Kind |
|---|---|---|---|
| VIX | 1990-01-02 (O=H=L=C until 1992) | 2003-09-22 | level, OHLC |
| VIX9D / VIX3M / VIX6M / VIX1Y | 2011 / 2009-09 / 2008 / 2007 | Oct 2013 / Oct 2013 / Nov 2013 / 2018 | level, OHLC |
| VIX1D | 2022-05-13 | 2023-04-24 | level, OHLC |
| VXO (FRED) | 1986-01-02 to 2021-09-23 | not checked | level, close |
| VVIX, SKEW | 2006-08-16, 1990 | not found | level, close |
| VXN, RVX, GVZ, OVX, VXD | 2009-09 (FRED has longer VXN, RVX, GVZ, OVX) | not found | level |
| VXEEM, VXSLV; VXTLT; COR1M, COR3M; DSPX | 2011; 2004; 2006; 2014 | not found | level |
| BXM | 2002-03-22 (first value 1986, not in file) | 2002-04-11 | total return |
| BXY / PUT | 1988-06 / 2007-01-03 | 2006-03-20 / 2007-06-20 | total return |
| BXMD / BXMW | 1986-06 / 2012-06 | 2015-08-03 (announced 07-29) | total return |
| CNDR, BFLY, PPUT, CLLZ, CMBO, WPUT | 1986-06 (WPUT 2006) | announced 2015-07-29 | not verified |
| PUTR / BXRD | 2001-01 | 2026-03-03 / 2025-11-23 | total return |
| CLL, VPD, VPN, PPUT3M, VXTH, SPX | 2008, 2007, 2008, 2004, 2006, 1975 | not checked | not verified |

Launch dates: VIX, term-structure and VIX1D methodology documents; Cboe factsheets (PUT, BXM, BXY, BXMD,
BXMW, PUTR, BXRD); Cboe press release of 2015-07-29. Strategy indices are close only. SPX is the price
index. Volatility indices are not investable. Strategy indices have no trading costs and are not tradable.

## Timing

VIX, VIX9D to VIX1Y and VIX1D are disseminated 9:31 a.m. to **4:15 p.m. ET** (methodology documents). The
close is therefore not known at 15:40 or 15:50 ET, nor at the 16:00 stock close: use `lag=1`. Closing times
of the strategy indices were not found in any document opened; treat them the same way. Dates carry no time
stamp. VIX has rows on some US stock holidays (35 since 1993).

## Cleaning

Raw files unchanged. In `clean`: weekend rows dropped (SPX 2026-12-06, VXD 2021-07-25); scattered early
samples dropped (PUT before 2007-01-03, 7 rows; VVIX before 2006-08-16, 57 rows). Impossible values NaN,
flag `error`: VXD 2021-07-13/14, DSPX 2018-02-08 (0.00), BXY 2013-03-11, PPUT3M 2004-05-04. Doubtful but
kept, flag `suspect`: VXEEM 2021-04-22 (53.51), VVIX 2006-09-15 and 2006-11-13, VIX1Y 2017-07-03, CLL
2009-10-16 and 2020-03-02, two high-below-low rows. The list is judgement and not exhaustive.

## Checks (section 7)

- Duplicates and non-positive values: none after cleaning.
- Gaps against SPY (from 1993): VIX 3 days (1997-01-31, 1997-11-26, 1999-12-31), PUT none since 2007, BXMD
  4, SKEW 16, VVIX 4, CLL 44. **VXSLV has no data from 2022-02-12 to 2025-05-14**: do not difference across it.
- Stale runs: VXSLV 10, BFLY, CNDR, BXMD, CLLZ 6 (early back-calculated values).
- **CLL is unreliable** (level break of -20% on 2009-10-16, gaps). Do not use it without repair.
- FRED agrees exactly on every shared day (VIX 9,341; VXN 4,346; RVX 4,337; GVZ, OVX 4,338; VXEEM 3,961).
  FRED copies Cboe, so this tests parsing, not truth.
- Yahoo (days compared, days differing by more than 0.05): VIX 9,309, 12 (largest 2.61 on 2026-02-06); VXN
  4,345, 13; VIX3M 4,341, 7; VIX9D 4,015, 44; VVIX 5,014, 9; **SKEW 9,232, 323** (up to 16.6 points,
  unresolved: do not rely on a SKEW level threshold without looking into it).
- **Published number:** Cboe insights post "Inside Volatility Trading: Here and Now": highest VIX close 82.69
  on March 16 (2020). Here: 82.69 on 2020-03-16, difference 0. (Another Cboe post says March 18; the file
  has 76.45 that day.) The PUT factsheet's first daily date, 2007-01-03, matches the file.

## Loaders

`load_index(symbol, lag=0)` and `load_index_closes(symbols, lag=0)` in `loaders_vol.py`. `lag=1` puts on row
t the previous row's values.

## Do not use for

Returns you could have earned (levels and gross theoretical indices); evidence from the back-calculated part
as if it were live; same-day close signals.
