# french: Kenneth R. French data library

- Source: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html (CSV zips in
  `ftp/`). Retrieved 2026-12-22. All files carry the CRSP vintage 202610.
- Terms (data library page): the authors provide the data for academic colleagues and allow others
  to use it "as academics would", for summary statistics, charts and figures. Redistribution in any
  form, including in distributed software, is not allowed, and the permission may be withdrawn.
  **Never commit the files or publish the series.** Copyright Fama and French.
- On disk: `ext/french/raw` (123 zips, construction pages), `clean` (443 long tables `date, series,
  value`, about 28 million rows, plus `_tables` manifest). `ext/french/daily.parquet` was already
  there before this build and is not produced or used by it.

| Group | Daily | Monthly |
|---|---|---|
| US factors (FF3, FF5, Mom, ST and LT reversal) | 1926 (FF5 1963-07) to 2026-10-30 | same |
| Univariate ME, B/M, OP, INV; 6/25 size sorts; 10 momentum and reversal deciles | 1926 (OP, INV 1963) to 2026-10-30 | same |
| E/P, CF/P, D/P, accruals, share issues, beta, variance, residual variance | none | 1927 to 1963 start, to 2026-10 |
| 5, 10, 12, 17, 30, 48, 49 industries | 1926-07 to 2026-10-30 | same |
| Developed, developed ex US, Europe, Japan, Asia Pacific ex Japan, North America: factors, size x momentum | 1990-07/11 to 2026-10-30 | same |
| Emerging factors, momentum, size x momentum | none | 1989-07 to 2026-10 |

Every file's tables are parsed: value and equal weighted returns (decimal), annual returns, number
of firms, average firm size (USD millions) and ratio tables (source units). -99.99 and -999 are NaN.

## Timing, survivorship, adjustments

- Publication lag: not stated. On 2026-12-22 the files ended 2026-10. The loaders assume 2 months
  (`as_of`, `add_available`). The whole history is restated with each CRSP vintage (CIZ format since
  the January 2025 release); old vintages are not available, so no true point-in-time history.
- **Daily momentum and reversal portfolios are lag 0 in our terms.** The construction pages state
  that the portfolios for day t are formed at the end of day t-1, and they earn the return from that
  close. For our lag 1 the sort must use data through t-2 for the return of day t. Shifting the
  published series by a day does not do this, and the sort cannot be rebuilt from portfolio
  returns: stock data is needed. Momentum skips the last month (prior return about t-250 to t-21),
  so the effect should be small; the short-term reversal signal (about the last 20 days) includes
  day t-1, so it matters there (judgement, not measured). Month-end sorts in the monthly files are
  also formed and entered at the same close.
- Survivorship: built by the provider from CRSP. The library page says that daily files produced
  since May 2015 drop a stock right after its CRSP delist date, and exclude one with no price for
  more than 200 trading days. How delisting returns enter is not stated on the pages read.
- Other changes noted by the provider: CRSP CIZ format from January 2025; the T-bill source changed
  from Ibbotson to an ICE BofA index from June 2024.
- Returns are in USD, include dividends, and are gross of trading costs, fees, borrow and tax.

## Checks (protocol section 7)

- Duplicates: 0 dates duplicated, all tables sorted.
- Gaps: US daily factors against SPY trading dates 2000-01-03 to 2026-10-30 (6,748 days): 0 missing,
  0 extra. Monthly tables: 0 missing months. Daily files were not checked against a calendar before
  2000 or for international markets.
- Zero or negative prices: not applicable (returns). No return below -100%.
- Jumps: 1,110 daily portfolio cells above 25% in absolute value, 910 of them in the 1930s. US daily
  factors 2000-2026: none. Not checked one by one.
- Stale runs: 35 daily non-RF portfolio series have 5 or more zero days in a row, longest 34
  (B/M `<= 0` portfolio), then 22 (Paper industry), 13 (small growth): thin portfolios. RF is zero
  for long spells by construction (rounded rate).
- Time zone: exchange dates; international regions do not close at the same time as the US.
- Internal agreement: HML, Mom, ST_Rev and LT_Rev rebuilt from their six portfolios, daily and
  monthly (25,000+ days each): largest difference 1.0 bp (rounding). Daily market compounded to
  months against the monthly file: median 3.8 bp, largest 40 bp.
- Second source: market return (Mkt-RF + RF) against SPY total return from the price store, 6,747
  days 2000-2026: correlation 0.983, median absolute difference 8.5 bp, 95th percentile 42 bp,
  largest 316 bp (2008-10-13), 47 days above 1%. SPY is the S&P 500, not all US stocks. The two
  CRSP-based market series in `aqr` and `jkp` agree more closely (see those sheets).
- Delisting coverage: only the provider's statement above; not testable without stock-level data.

## Reproduced published number

Fama and French (2015), "A five-factor asset pricing model", JFE 116, Table 4 panel A, 2x3 factors,
July 1963 to December 2013, 606 months. Opened copy:
https://tevgeniou.github.io/EquityRiskFactors/bibliography/FiveFactor.pdf

| percent per month | Mkt-RF | SMB | HML | RMW | CMA |
|---|---|---|---|---|---|
| published mean (t) | 0.50 (2.74) | 0.29 (2.31) | 0.37 (3.20) | 0.25 (2.92) | 0.33 (4.07) |
| this data | 0.501 (2.75) | 0.280 (2.26) | 0.381 (3.36) | 0.268 (2.93) | 0.324 (3.99) |

Largest difference 0.018 percent a month, consistent with later data vintages.

## Use

```python
import loaders_factors as L          # scripts/nl/data
L.french_us_factors("daily", "all")  # mkt_rf, smb, hml, rmw, cma, rf, mom, st_rev, lt_rev
L.french_intl_factors("europe", "daily", "mom")
L.load_french("25_portfolios_me_prior_12_2", "vw_returns_monthly", as_of="2026-12-31")
L.french_tables()                    # all table names
```

Build: `python -I scripts/nl/data/build_factors.py french [--refresh]`.

## Not to be used for

Live signals; any claim that a retail account could earn these returns (long-short, many small and
micro caps, no costs, no borrow); lag-1 tests of daily reversal or momentum rules; point-in-time
tests that need the values as first published.
