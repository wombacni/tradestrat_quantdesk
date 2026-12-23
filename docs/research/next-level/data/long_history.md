# long_history: longer index, gold, bond and country histories

Store: `data/store/ext/long_history/{raw,clean}/`, `provenance.jsonl` (URL, time, size, SHA-256). Build:
`python scripts/nl/data/build_long.py download clean check`. Loaders: `scripts/nl/data/loaders_long.py`.
Fetched 2026-12-23. No performance of any rule was computed. Nothing here may be committed or published.

## 1. Inventory: what the store already held (before this set)

| What | First to last | Fields and dividends |
|---|---|---|
| US market total return, French (Mkt-RF + RF), daily | 1926-07-01 to 2026-10-30 | decimal returns, value weighted, **dividends included** |
| same, monthly (annual 1927-2025) | 1926-07 to 2026-10 | same |
| French 5, 10, 12, 17, 30, 48, 49 industries, daily and monthly | 1926-07 to 2026-10 (all seven sets) | value and equal weighted returns, **dividends included**; monthly files also firm counts and size. "Gold" in the 48/49 sets is mining shares, not the metal |
| French RF (one-month bill) | 1926-07 to 2026-10 | return per day or month |
| FRED T-bills: DTB3, DTB6, DTB4WK | 1954-01-04, 1958-12-09, 2001-07-31, to 2026-12-18 | discount-basis yields; DFF from 1954-07 |
| FRED Treasury yields | DGS1, 3, 5, 10, 20 from 1962-01-02; DGS7 1969-07; DGS2 1976-06; DGS30 1977-02; DGS3MO, 6MO 1981-09; DGS1MO 2001-07 | constant maturity yields, not returns |
| FRED macro and other | AAA, BAA monthly 1919; USREC 1854; OECD 10-year yields monthly from 1953 (US) and 1955-2004 (others); 3-month and call rates from 1954-60 onward; NFCI 1971; EPU 1985; VIX 1990; FX H.10 from 1971; NIKKEI225 1949-05; NASDAQCOM 1971-02; NASDAQ100 1986-01 | levels, price only. Macro series are revised. CPI first releases are in `calendars` |
| FRED commodities | WTI 1986, Brent 1987, gas 1997, copper (monthly) 1992 | spot prices; **no gold** |
| Gold and commodity series elsewhere | GLD 2004-11-18, IAU 2005-01-28 (`etf_daily`); Yahoo GC=F 2000-08-30 (`daily/GC_eF`, not for returns); pysystemtrade GOLD futures 1975-04 to 2024-03 (`futures_proxies`, rights unclear); AQR commodities long run, monthly excess returns, 1877-02 to 2025-05 (equal-weight and long/short portfolios, gross); AQR century of factor premia 1926-07 to 2026-02 | |
| `ext/index_daily` | 54 indices, list below, to 2026-12-21 | OHLC; 5 are total return in the list (t), the rest **price only** |
| `ext/etf_daily` sector funds | XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY 1998-12-22; XLRE 2015-10-08; XLC 2018-06-19; IYW 2000-05-19; IYE 2000-06-16; VGT 2004-01-30; VDE 2004-09-29 | OHLC and `adj_close` (**distributions included**), net of fund fees |

Index list, symbol, first year, `t` = total return, then the year from which high and low are real (thresholds in
[index_daily.md](index_daily.md)):
^GSPC 1928/1972; ^SP500TR 1988t/2012; ^NDX 1985/1985; ^IXIC 1971/1986; ^RUT 1987/1989; ^RUTTR 1995t/2011;
^DJI 1992/1992; ^MID 1981/1992; ^SP600 1989/1995; ^OEX 1982/1984; ^NYA 1965/2003; ^SOX 1994/1994; ^DJT 1992/1992;
^DJU 1992/1992; ^GDAXI 1987t/1994; ^MDAXI 1996t/1997; ^SDAXI 2013t/2013; ^TECDAX 1998t/2000; ^STOXX50E 2007/2007;
^STOXX 2004/2004; ^FTSE 1984/1986; ^FTMC 1985/2005; ^FCHI 1990/1990; ^IBEX 1993/1993; FTSEMIB.MI 1997/2004;
^AEX 1992/1992; ^BFX 1991/1993; ^ATX 1992/1993; ^SSMI 1990/1990; ^OMX 2008/2008; ^OMXC25 2016/2016; ^OMXH25
2013/2013; OBX.OL 2004t/2004; ^N225 1965/1989; ^HSI 1986/1990; ^HSCE 1993/1995; 000001.SS 1997/1997; 399001.SZ
1997/2021; ^AXJO 1992/2001; ^AORD 1984/1986; ^NZ50 2003t/2022; ^GSPTSE 1979/2007; ^BVSP 1993t/1993; ^MXX
1991/1994; ^KS11 1996/1996; ^TWII 1997/1997; ^BSESN 1997/1997; ^NSEI 2007/2007; ^STI 1987/1996; ^JKSE 1990/2005;
^KLSE 1993/1995; ^TA125.TA 1992/2014; XU100.IS 1997/1997; ^J203.JO 2012/2016.

## 2. What was added

| Clean file | Source and URL | First to last | Rows | What it is |
|---|---|---|---|---|
| `shiller_monthly` | Robert Shiller, `ie_data.xls` linked on https://shillerdata.com/ (file dated 2026-12-04) | 1871-01 to 2026-12 | 1,872 | S&P composite: price (monthly **average** of daily closes), dividend and earnings (annual rates), CPI, long rate, real series, CAPE; computed `ret_total`, `tr_index` |
| `gold_monthly_worldbank` | World Bank "Pink Sheet", `CMO-Historical-Data-Monthly.xlsx` (updated 2026-12-02), https://www.worldbank.org/en/research/commodity-markets | 1960-01 to 2026-11 | 803 | USD per troy ounce, monthly average |
| `gold_daily_frankfurt` | Deutsche Bundesbank REST API, BBEX3.D.XAU.DEM.EA.AC.C01 (Frankfurt fixing, DM per kg) and BBEX3.D.USD.DEM.AA.AC.000, https://api.statistiken.bundesbank.de/rest/data/BBEX3/ | 1968-06-18 to 1998-12-30 | 7,622 | **computed** USD per ounce = DM per kg x 31.1034768 / 1000 / DM per USD |
| `germany_share_price_monthly` | OECD via FRED, SPASTT01DEM661N | 1960-01 to 2026-11 | 803 | share price index, 2015 = 100, **price only**, monthly average |
| `ndx_total_return` | Nasdaq via FRED, NASDAQXNDX | 1999-03-04 to 2026-12-22 | 6,995 | Nasdaq-100 **total return**, daily close (the store had none) |
| `sp500_realestate_index` | Yahoo ^SP500-60 through yfinance | 2001-10-09 to 2026-12-22 | 6,342 | price index, OHLC |
| `ust10_return_from_yield` | computed from FRED DGS10 already in `fx_rates` | 1962-01-03 to 2026-12-18 | 16,225 | **computed, not observed** daily total return of a 10-year par bond |
| `jst_annual` | Jorda, Schularick, Taylor Macrohistory R6, https://www.macrohistory.net/database/ | 1870 to 2020 | 2,718 (18 countries) | annual `eq_tr`, `bond_tr`, `bill_rate`, CPI and 50 more columns |

## 3. Terms, as stated on the sites

- Shiller: the front page shows no licence; its disclaimer makes no representation as to accuracy. Treat as personal
  research use, cite the author.
- World Bank: the workbook names its own sources (London fixing until May 2025, spot averages since June 2025). No
  licence text was read; do not redistribute.
- Bundesbank: page footer says published content is freely available under its terms of use unless stated otherwise
  (the terms themselves were not read). Source named in the file: Frankfurt Stock Exchange.
- FRED series: OECD and Nasdaq data; Nasdaq index values are licensed material, local use only.
- JST: free licence for **non-commercial** use with attribution and sharing only under identical terms (licence page
  saved in `raw/`). Cite Jorda, Schularick and Taylor (2017) and, for returns, Jorda, Knoll, Kuvshinov, Schularick and
  Taylor (2019), "The Rate of Return on Everything".
- Yahoo: no licence attached, local research use only.

## 4. Adjustments, formulas, known errors

- **Shiller total return** (ours): `ret[t] = (P[t] + D[t]/12) / P[t-1] - 1`, dividend reinvested monthly. No dividend
  from 2026-10, so `ret_total` and `tr_index` end 2026-09. The last months of CPI are the author's estimates, December
  2026 is partial. The real columns are the author's, not rebuilt.
- Because P is a monthly average, monthly changes are smoothed and positively autocorrelated, and volatility is
  understated. Month-end points are not available before the daily indices.
- **Gold**: the price was fixed officially until March 1968 (World Bank shows 35 for long runs: 95 equal months, not an
  error). The Frankfurt fixing is at a different time of day than London, bars are 999.9 fine against 995 for London
  good delivery, and the exchange was shut 2 to 16 March 1973. Daily gold has **no observations 1999-01 to 2000-08**
  in any free series here (pysystemtrade GOLD futures cover it, rights unclear); no splice was made.
- **10-year Treasury return** (ours): buy at t-1 a 10-year bond with semiannual coupon equal to y(t-1) at par, price
  it at y(t) with the full 10 years, add y(t-1) x calendar days / 365.25:
  `price = c/y * (1 - (1+y/2)^-20) + (1+y/2)^-20`, `ret = price - 1 + c * days / 365.25`.
  Approximation errors: the bond does not age (no roll-down, maturity fixed at 10), the constant maturity yield is an
  interpolated par yield and not a traded bond, no financing or specialness effect. The size against true holding
  period returns is not measured; against IEF (7 to 10 years, shorter duration) see the check below. Do not take the
  level of this series as IEF's.
- **JST**: Germany 1922, 1923 (hyperinflation, `eq_tr` of 20.7 and 2.6e9) and 1948 (-0.88) are extreme; Italy 1944 and
  1946, Finland 1999 above 150%. Canada and Ireland have no returns. Start of `eq_tr` differs: most countries 1870-1873,
  Japan 1886, Finland 1896, Switzerland, Spain, Netherlands 1900. War closures and interpolation flags: see the
  `*_interp` columns and the documentation PDF in `raw/`. Coverage per country is in `clean/checks.json`.
- ^SP500-60: one missing close; it starts in 2001, the sector was split out of financials in 2016, so earlier values
  are the provider's back-calculation (judgement, not read on a source).

## 5. Checks (protocol section 7), full numbers in `clean/checks.json`

All series: no duplicate dates, sorted, no zero or negative prices. Monthly series have no missing month.

| Series | Gaps | Jumps (threshold) | Stale |
|---|---|---|---|
| gold daily | 3 gaps over 7 days (longest 18, March 1973) | 14 days above 8%, 1979-80 era among them, not checked one by one | none |
| gold monthly | none | 3 above 20% | 95 equal months (official price) |
| Shiller price | none | 5 above 20% | none |
| German share prices | none | 3 above 20% | none |
| XNDX | longest 7 days | 12 days above 10% | none |
| real estate index | longest 5 days | 25 days above 10% | none |
| 10-year return | longest 5 days | 8 days above 3% | none |

Calendars: daily series were not matched against an exchange calendar, only scanned for gaps.

Second source, monthly changes (correlation, share with the same sign, median and largest absolute difference):

| Pair | Period | Corr | Same sign | Median | Largest |
|---|---|---|---|---|---|
| Frankfurt gold (month mean) / World Bank | 1968-06 to 1998-12 | 0.983 | 89% | 0.20 pts | 9.8 pts (1981-01) |
| World Bank gold / GLD month mean | 2004-11 to 2026-11 | 0.997 | 96% | 0.13 pts | 2.3 pts (2004-12) |
| Shiller price / ^GSPC month **mean** | 1928-01 to 2026-12 | 0.999 | 99% | 0.01 pts | 4.1 pts (1974-08) |
| Shiller price / ^GSPC month **end** | same | 0.670 | 76% | 2.0 pts | 31 pts (1932-07) |
| German OECD index / ^GDAXI month mean | 1987-12 to 2026-11 | 0.987 | 94% | 0.45 pts | 3.1 pts (2022-05) |
| XNDX / QQQ adjusted, month end | 1999-03 to 2026-12 | 0.999 | 100% | 0.08 pts | 1.9 pts (2000-01) |
| XNDX / ^NDX, month end | same | 1.000 | 100% | 0.05 pts | 0.3 pts (2012-11) |
| ^SP500-60 / XLRE adjusted, month end | 2015-10 to 2026-12 | 0.998 | 97% | 0.20 pts | 1.8 pts (2016-02) |
| 10-year computed / IEF adjusted, month end | 2002-07 to 2026-12 | 0.990 | 96% | 0.22 pts | 2.2 pts (2003-07) |
| JST USA `eq_tr` / French market, annual | 94 years from 1927 | 0.967 | - | 2.1 pts | 22 pts |

The Shiller month-end row is the point: it is an average series. The German pair is a price index against a
performance index. JST's US bill rate differs from French RF by a median 0.59 points a year, so they are not the same
bill. XNDX fell more than 5 bp short of ^NDX on 4 days. No published number was reproduced from these files.

## 6. Not obtained, and why

- **London gold fixing (daily USD, 1968 on):** LBMA's page says a licence from IBA is needed to obtain or use the
  benchmark history; not downloaded. The World Gold Council download needs an account (not tried). The Bundesbank API
  has precious metal prices only as the Frankfurt DM fixing to 1998.
- **Bundesbank DAX and CDAX:** the old series codes (BBK01.WU3141 and others) answer 404 on the REST API and the API
  lists no share index under the flows searched. The web pages load by script and were not read. It may still be
  possible as a manual download by the owner from the time series database. Consequence: German daily data still
  start 1987-12-30, and German total return before 1988 exists only annually (JST).
- **Nasdaq-100, S&P 500 and other indices with longer Yahoo history:** none. ^NDX, ^IXIC, ^GSPC, ^SP500TR, ^DJI, ^RUT,
  ^N225, ^FTSE, ^GDAXI, ^HSI start on the same dates as the store (^GSPC one day later).
- **S&P 500 sector indices:** Yahoo now serves only the latest bar for ^GSPE and ^SP500-15 to -55 (also with a start
  date), nothing for ^SP500-10, one bar for ^CDAXX and ^XNDX (XNDX taken from FRED instead).

## 7. What stays out of reach (Bloomberg route, all **unverified** without a terminal)

| Missing | Bloomberg route |
|---|---|
| Prices of delisted US stocks before 2011 | EQS with inactive securities included; BDH PX_LAST, TOT_RETURN_INDEX_GROSS_DVDS, PX_VOLUME per FIGI |
| Nasdaq-100 members before 2007 | BDS "NDX Index" INDX_MWEIGHT_HIST with override END_DATE_OVERRIDE, month by month |
| Sector index total returns before the funds | BDH S5INFT, S5ENRS and the other S5 tickers (from 1989-09): TOT_RETURN_INDEX_GROSS_DVDS, PX_LAST |
| Daily gold before 1968 (and the London fixing 1968-2000) | BDH "GOLDLNPM Index" or "XAU Curncy" PX_LAST; before March 1968 the price was fixed, so little is gained |
| DAX, CDAX long daily | BDH "DAX Index", "CDAX Index" PX_LAST and TOT_RETURN_INDEX_GROSS_DVDS |
| Intraday history | BDIB / Intraday Bar request (about 140 to 240 days only); longer needs BQNT or a vendor tick history |

## 8. Loader use and "do not use for"

```python
import loaders                       # scripts/nl/data
loaders.load_shiller_monthly()       # load_gold_daily, load_gold_monthly, load_jst_annual("DEU"),
loaders.load_ndx_total_return()      # load_germany_share_price_monthly, load_sp500_realestate_index,
                                     # load_ust10_computed
```

Monthly rows are dated by the month they describe; publication comes later (CPI, dividends, earnings by weeks to
months). **Do not use:** averaged monthly series (Shiller, World Bank, OECD) for timing, momentum or volatility
rules, or mixed with month-end series; Frankfurt gold as the London fix or spliced to later data without saying so;
JST for anything finer than annual or commercial; the computed bond series as an observed or tradable return;
index levels as tradable; CAPE or dividends of month t as known in month t.
