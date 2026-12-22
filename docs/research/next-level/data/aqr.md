# aqr: AQR Capital Management data library

- Source: https://www.aqr.com/Insights/Datasets (dataset pages link the Excel files under
  `/-/media/AQR/Documents/Insights/Data-Sets/`). Retrieved 2026-12-22, no login.
- Terms (https://www.aqr.com/Terms-of-Use, dated December 2023): the content is proprietary; it may
  not be reproduced, copied, distributed or published without AQR's prior written consent. The site
  is directed at US residents; others are responsible for legality in their country. The page "About
  the AQR Data Library" offers the files for viewing and download, describes them as hypothetical
  portfolios from research papers and asks for the citation "AQR Capital Management, LLC."
- **Consequence (judgement): local private research only. Do not commit the data, and do not put AQR
  series or charts made from them on the public dashboard without consent.** The owner should know
  this tension between the download offer and the general terms.
- On disk: `ext/aqr/raw` (18 xlsx, pages, terms), `clean` (56 long tables plus two `_labels`
  tables of text states for commodities, and `_tables`).

| Files | Range in the files |
|---|---|
| Time-series momentum, monthly; original paper data | 1985-01 to 2026-05; to 2009-12 |
| Century of factor premia, monthly | 1926-07 to 2026-02 |
| Value and momentum everywhere: factors, portfolios; original | 1972 (portfolios 1967) to 2026-10; to 2011-07 |
| Betting against beta, daily and monthly; original | 1930-12 to 2026-10; 1929-04 to 2012-03 |
| Quality minus junk: factors daily and monthly, 10 and 2x3 portfolios | 1957-07 to 2026-10 (daily to 2026-09) |
| HML Devil, daily and monthly (with MKT, SMB, HML FF, UMD, RF) | 1926-07 to 2026-10 |
| Commodities for the long run, index level and original | 1877-02 to 2025-05; to 2015-12 |
| AQR momentum indices | 1980-01 to 2026-11 |

Monthly dates are moved to calendar month end. `me_t_1` and `rf` sheets are stamped with the month
of use and reach 2026-11. The momentum indices' annual side table is not parsed.

## Timing, survivorship, adjustments

- AQR states a monthly update with a lag of about two months; loaders assume 2 months. The whole
  history is restated at each update. The "original paper data" files are static.
- Built by AQR from CRSP, Compustat and other vendors; survivorship and delisting treatment were not
  found in the sheets read, so not verified.
- Gross of costs and financing; long-short, often leveraged (BAB) and built on many stocks or
  futures. Not tradable by a small retail account.

## Checks (protocol section 7)

- Duplicates: 0. Monthly gaps: 0. No unread text rows after the data.
- Gaps: USA daily columns against SPY dates from 2000: 0 missing, but 252 extra dates. These are US
  holidays on which the USA value equals minus the risk-free rate (seen 2000-01-17, 2000-05-29,
  2026-07-03). Filter to an exchange calendar before using daily data.
- Zero or negative prices: not applicable. Jumps: 697 cells above 25% in absolute value (MKT 192,
  UMD 147, BAB 84; 258 of them in the 2000s; only 11 in USA columns since July 1963; largest 0.815
  in one country BAB month); not checked one by one. Stale runs: none of 5 or more in USA daily MKT,
  SMB, HML Devil, UMD, BAB, QMJ since 2000.
- Second source (French, same CRSP base, so not fully independent): MKT daily, 15,940 days
  1963-2026: correlation 0.9988, median absolute difference 2.0 bp. Monthly correlations: SMB 0.951,
  HML FF 0.946, UMD 0.986. UMD daily only 0.877 (different construction, cause not verified).
- Original against updated TSMOM, 300 months to 2009-12: correlation 0.974 (by asset class 0.93 to
  0.999). The updated series is not the paper's series: use the original file for replication.
- Time zone: dates of the local market.

## Reproduced published number

Frazzini and Pedersen (2014), "Betting against beta", JFE 111, Table 3, US equities, BAB excess
return: 0.70 percent a month, t = 7.12, Sharpe ratio 0.78 (table sample 1926 to March 2012). Opened:
https://research-api.cbs.dk/ws/portalfiles/portal/60082899/lasse_heje_pedersen_et_al_betting_against_beta_publishersversion.pdf

Original-paper file, "U.S. Equities", 996 months 1929-04 to 2012-03: 0.700 percent, t = 7.12,
Sharpe 0.781. Difference: 0.000, 0.00, 0.001.

## Use

```python
import loaders_factors as L
L.aqr_tsmom()                      # or aqr_tsmom(original=True)
L.aqr_factor("bab", "daily", "USA")  # bab, qmj, hml_devil, hml_ff, smb, umd, mkt
L.load_aqr("century_of_factor_premia_monthly")
L.aqr_tables()
```

Build: `python -I scripts/nl/data/build_factors.py aqr [--refresh]`.

## Not to be used for

Publication or redistribution; live signals; daily event tests without a calendar filter; treating
TSMOM or commodity series as returns of instruments we can buy.
