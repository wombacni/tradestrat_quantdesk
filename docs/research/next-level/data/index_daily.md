# index_daily: long index histories and tradable ETFs

Store: `data/store/ext/index_daily/{raw,clean}/`. Build: `python scripts/nl/data/build_xasset.py
index-download index-clean index-check`. Loaders: `loaders_xasset.load_index_daily`,
`load_index_meta`, `load_index_etfs`. Retrieved 2026-12-22, data through 2026-12-21.

Source: Yahoo Finance chart data through yfinance 1.8.0 (the library's default session imitates a
Chrome browser; not changed by us). No licence is attached to the data and Yahoo's terms were not
re-read: personal research only, do not redistribute.

Tables: `daily` (date, symbol, open, high, low, close, adj_close, volume), `paired_etfs` (same
columns as `etf_daily` plus `ticker`), `meta`, `ohlc_quality_by_year` (also as CSV).

## Is high and low real?
Old index bars are often synthetic. Per year the build measures the share of flat bars (high = low),
of bars whose high and low are exactly max/min of open and close (or of previous close and close),
of impossible bars and of closes exactly at an extreme. A year passes with flat at most 2%,
synthetic at most 15%, impossible at most 2%, close at an extreme at most 30%; "open real" needs
open = previous close on at most 20% of days. **The thresholds are our choice.** "From" is the first
year from which every later year passes. Second test: the correlation of the internal bar strength
(IBS) of the index and of its ETF on the same date (all common days, not only real years).

Columns: currency; p price or t total return; regular close in New York time (January, current
rules); first year of data; high and low real from; open real from; ETF and IBS correlation.

| index | cur | type | close NY | data from | H/L from | open from | ETF, IBS correlation |
|---|---|---|---|---|---|---|---|
| ^GSPC | USD | p | 16:00 | 1928 | 1972 | 2014 | SPY 0.93 |
| ^SP500TR | USD | t | 16:00 | 1988 | 2012 | 2014 | SPY 0.98 |
| ^NDX | USD | p | 16:00 | 1985 | 1985 | 2000 | QQQ 0.97 |
| ^IXIC | USD | p | 16:00 | 1971 | 1986 | 1971 | ONEQ 0.92 |
| ^RUT | USD | p | 16:00 | 1987 | 1989 | 2007 | IWM 0.95 |
| ^RUTTR | USD | t | 16:00 | 1995 | 2011 | 1995 | IWM 0.97 |
| ^DJI | USD | p | 16:00 | 1992 | 1992 | 2014 | DIA 0.95 |
| ^MID | USD | p | 16:00 | 1981 | 1992 | - | MDY 0.90 |
| ^SP600 | USD | p | 16:00 | 1989 | 1995 | 2014 | IJR 0.95 |
| ^OEX | USD | p | 16:00 | 1982 | 1984 | 2014 | OEF 0.93 |
| ^NYA | USD | p | 16:00 | 1965 | 2003 | - | VTI 0.90 |
| ^SOX | USD | p | 16:00 | 1994 | 1994 | 2007 | SOXX 0.96 |
| ^DJT | USD | p | 16:00 | 1992 | 1992 | 2014 | IYT 0.93 |
| ^DJU | USD | p | 16:00 | 1992 | 1992 | 2015 | XLU 0.86 |
| ^GDAXI | EUR | t | 11:30 | 1987 | 1994 | 1987 | EXS1.DE 0.98, EWG 0.31 |
| ^MDAXI | EUR | t | 11:30 | 1996 | 1997 | 1996 | EXS3.DE 0.94 |
| ^SDAXI | EUR | t | 11:30 | 2013 | 2013 | 2013 | EXSE.DE 0.64 |
| ^TECDAX | EUR | t | 11:30 | 1998 | 2000 | 1998 | EXS2.DE 0.92 |
| ^STOXX50E | EUR | p | 11:30 | 2007 | 2007 | 2007 | EXW1.DE 0.96, FEZ 0.32 |
| ^STOXX | EUR | p | 11:30 | 2004 | 2004 | 2004 | EXSA.DE 0.94, VGK 0.33 |
| ^FTSE | GBP | p | 11:30 | 1984 | 1986 | 2026 | ISF.L 0.93, EWU 0.26 |
| ^FTMC | GBP | p | 11:30 | 1985 | 2005 | 2026 | MIDD.L 0.84 |
| ^FCHI | EUR | p | 11:30 | 1990 | 1990 | 1990 | CAC.PA 0.98, EWQ 0.28 |
| ^IBEX | EUR | p | 11:30 | 1993 | 1993 | 2002 | BBVAI.MC 0.87, EWP 0.28 |
| FTSEMIB.MI | EUR | p | 11:30 | 1997 | 2004 | 2010 | ETFMIB.MI 0.93, EWI 0.33 |
| ^AEX | EUR | p | 11:30 | 1992 | 1992 | 1992 | IAEX.AS 0.97, EWN 0.25 |
| ^BFX | EUR | p | 11:30 | 1991 | 1993 | 1991 | EWK 0.22 |
| ^ATX | EUR | p | 11:30 | 1992 | 1993 | 2012 | EWO 0.24 |
| ^SSMI | CHF | p | 11:30 | 1990 | 1990 | 1990 | CSSMI.SW 0.93, EWL 0.26 |
| ^OMX | SEK | p | 11:30 | 2008 | 2008 | 2018 | XACT-OMXS30.ST 0.92, EWD 0.28 |
| ^OMXC25 | DKK | p | 11:00 | 2016 | 2016 | 2018 | EDEN 0.20 |
| ^OMXH25 | EUR | p | 11:30 | 2013 | 2013 | 2018 | EFNL 0.18 |
| OBX.OL | NOK | t | 10:20 | 2004 | 2004 | 2013 | NORW 0.14 |
| ^N225 | JPY | p | 01:30 | 1965 | 1989 | 1965 | 1321.T 0.92, EWJ 0.05 |
| ^HSI | HKD | p | 03:00 | 1986 | 1990 | 1992 | 2800.HK 0.90, EWH 0.04 |
| ^HSCE | HKD | p | 03:00 | 1993 | 1995 | 1997 | 2828.HK 0.95, FXI 0.08 |
| 000001.SS | CNY | p | 02:00 | 1997 | 1997 | 1997 | 510210.SS 0.61 |
| 399001.SZ | CNY | p | 02:00 | 1997 | 2021 | 1997 | 159903.SZ 0.89 |
| ^AXJO | AUD | p | 00:10 | 1992 | 2001 | - | STW.AX 0.80, EWA 0.02 |
| ^AORD | AUD | p | 00:10 | 1984 | 1986 | - | VAS.AX 0.79 |
| ^NZ50 | NZD | t | 22:45 | 2003 | 2022 | - | ENZL 0.07 |
| ^GSPTSE | CAD | p | 16:00 | 1979 | 2007 | 2015 | XIU.TO 0.91, EWC 0.66 |
| ^BVSP | BRL | t | 15:00 | 1993 | 1993 | - | BOVA11.SA 0.89, EWZ 0.72 |
| ^MXX | MXN | p | 16:00 | 1991 | 1994 | 2012 | NAFTRACISHRS.MX 0.90, EWW 0.68 |
| ^KS11 | KRW | p | 01:30 | 1996 | 1996 | 1996 | 069500.KS 0.92, EWY 0.05 |
| ^TWII | TWD | p | 00:30 | 1997 | 1997 | 1997 | 0050.TW 0.79, EWT 0.02 |
| ^BSESN | INR | p | 05:00 | 1997 | 1997 | 1997 | INDA 0.11 |
| ^NSEI | INR | p | 05:00 | 2007 | 2007 | 2007 | NIFTYBEES.NS 0.76, INDY 0.08 |
| ^STI | SGD | p | 04:00 | 1987 | 1996 | 2013 | ES3.SI 0.61, EWS 0.06 |
| ^JKSE | IDR | p | 04:00 | 1990 | 2005 | 2024 | EIDO 0.03 |
| ^KLSE | MYR | p | 04:00 | 1993 | 1995 | 2010 | 0820EA.KL 0.13, EWM 0.05 |
| ^TA125.TA | ILS | p | 10:25 | 1992 | 2014 | 2012 | EIS 0.11 |
| XU100.IS | TRY | p | 10:00 | 1997 | 1997 | 2008 | TUR 0.31 |
| ^J203.JO | ZAR | p | 10:00 | 2012 | 2016 | - | EZA 0.14 |

Not usable from Yahoo (no data, or only the latest bar): ^XNDX, ^TOPX, 998405.T, 000300.SS, ^MERV, ^IPSA, ^KS200, ^SET.BK, WIG20.WA and
^TOPX (no TOPIX history found). Total return versus price and close times are from our knowledge of the index rules, not
read from the data; several exchanges changed their hours over the years.

## What this means for a range-position (IBS) rule
- S&P 500: high and low are usable from 1972 (also 1962-1970; 1971 has 6% flat bars). Before 1962
  high = low = close. The open repeats the previous close in most years up to 2013.
- A US-listed country ETF does not reproduce the IBS of a non-US index (correlation 0.0 to 0.3 for
  Europe and Asia): its bar covers New York hours. Use the local ETF, or accept that the signal
  comes from the index and the fill happens hours later.
- Many Europe, Asia and Pacific closes are before New York opens or around 11:30 New York, so the
  local signal of day t is known before the US close of day t.
- Local ETF histories on Yahoo are short: 27 of 31 start in 2008 or later.

## Checks
- Duplicates 0, non-positive prices 0. Calendar: each index is on its own exchange calendar, which
  was not rebuilt; gaps over 7 days occur 66 times in each Chinese composite (probably holidays,
  not checked),
  29 in ^TWII, 23 in ^JKSE and 10 in XU100.IS; few or none elsewhere.
- Daily moves above 15%: a handful (most in XU100.IS, ^HSCE, ^BVSP, ^KLSE, ^SOX); not removed.
- Second source FRED (close only):

| pair | common days | median diff, bp | days over 10 bp | largest | years of the disagreements |
|---|---|---|---|---|---|
| ^GSPC / SP500 | 2,511 | 0.00 | 1 | 0.12% | 2021 |
| ^DJI / DJIA | 2,512 | 0.00 | 0 | 0.04% | none |
| ^NDX / NASDAQ100 | 10,320 | 0.00 | 433 | 2.4% | mostly 2003-2005 |
| ^IXIC / NASDAQCOM | 14,086 | 0.00 | 289 | 4.9% | 1981-84 and 2003-04 |
| ^N225 / NIKKEI225 | 15,192 | 0.00 | 315 | 6.3% | mostly 1967-70 and 1977 |

On the NDX disagreement days of 2003-2005 the Yahoo return is much closer to QQQ (median absolute
difference 0.16%) than the FRED return (0.63%), so there FRED is the weaker side. Nikkei: not
resolved (no third source); FRED also has 148 dates that Yahoo lacks, nearly all before 1989.

## Survivorship
Indices are what their providers published; constituent survivorship is inside the index method.
The list of indices and ETFs was chosen today.

## Reproduced published number
Federal Reserve FEDS 2007-13, Carlson, "A Brief History of the 1987 Stock Market Crash"
(`federalreserve.gov/pubs/feds/2007/200713/200713pap.pdf`, opened): on 19 October 1987 the S&P 500
fell "about 20 percent" and it was "down over nine percent for the week" before. ^GSPC: -20.47% and
-9.12%.

## Loader use
```python
from loaders_xasset import load_index_daily, load_index_meta, load_index_etfs
d = load_index_daily(["^GSPC", "^GDAXI"], real_ohlc_only=True)
load_index_meta()[["symbol", "close_ny_january", "hl_real_from"]]
load_index_etfs(["EXS1.DE"])
```

## Do not use for
Trading an index level (not tradable); IBS or open-based rules before the years above; comparing a
price index with a total-return ETF; redistribution.
