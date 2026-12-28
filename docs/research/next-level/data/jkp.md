# jkp: Global Factor Data (Jensen, Kelly, Pedersen)

- Source: https://jkpfactors.com/data ; files are public parquet objects under
  https://data.jkpfactors.com/public/ (no account). Retrieved 2026-12-22. Files dated 2026-11-25/26.
- Licence: data CC BY-NC 4.0 (non-commercial, with attribution); analysis code MIT. Cite Jensen,
  Kelly and Pedersen (2023), Journal of Finance. Public use must stay non-commercial.
- On disk: `ext/jkp/raw` and `clean` (29 tables, about 2 GB together, `_tables`), documentation PDF,
  `factor_details.xlsx`, NYSE cutoffs.

| Tables (all end 2025-12-31, start 1926 or later) | Content |
|---|---|
| `{usa,all_countries,all_regions}_{mkt,all_themes,all_factors}_{daily,monthly}_vw_cap` | market, 13 themes, 153 factors; countries and regions |
| `usa_all_factors_*_{vw,ew}`, `usa_mkt_*_vw` | other weightings |
| `portfolios__usa_all_factors_{monthly_vw_cap,monthly_vw,daily_vw_cap}` | tercile portfolios |
| `industry__usa_{ff49,gics}_monthly_vw_cap` | industry returns |

**The region `developed` does not contain the US** (found on 28 December 2026: its best mix of countries gives the US a weight of 0.00). For the world with the US take `world`.

Returns are decimal, in USD, excess of the US T-bill; factors are top minus bottom tercile, signed as
in the original paper (documentation). Capped VW weights by market equity capped at the NYSE 80th
percentile. Offered but not downloaded: factors by size segment (the one file name tried returned
404, not pursued), portfolios and industries of other countries. Stock-level data needs WRDS.

## Timing, survivorship, adjustments

- Publication lag: not stated; data to 2025-12 in files built 2026-11, so about 11 months here.
  `load_jkp(as_of=...)` assumes 12 months.
- CRSP and Compustat; documentation says delisting returns are compounded in ((1+RET)(1+DLRET)-1).
  Accounting data count as available 4 months after the fiscal period end (documentation). History
  is restated with each build.
- Factors are rebalanced on month-end information and earn from that close (lag 0 in our terms for
  price signals; my reading of the method, not tested).
- Gross of costs; terciles include micro caps. Not tradable by a retail account.

## Checks (protocol section 7)

- Duplicate keys: 0 in all 29 tables (the 56-million-row table checked country by country).
- Gaps: 151 of 153 US monthly factors have no internal gap; `ivol_hxz4_21d` and `iskew_hxz4_21d`
  miss 9 months. US market daily against SPY dates from 2000: 0 missing, 0 extra (6,539 days). Some
  Middle East markets have weekend dates (their trading week).
- Zero or negative prices: not applicable. Jumps: **country market returns include implausible
  values**, up to 908% in a month (Peru 1992-01, 5 stocks); others are Zimbabwe, Venezuela, and
  countries with 1 to 6 stocks. Filter on `n_stocks` and inspect before using small countries. There
  are 114 monthly country market returns above 50% and 260 daily ones above 25%.
- Stale runs: not checked factor by factor.
- Second source (French, same CRSP base): US VW market daily, 15,731 days 1963-2025: correlation
  0.9991, median absolute difference 1.7 bp. Capped VW market: 0.972. Monthly: momentum theme against
  French Mom 0.922, `ret_12_1` 0.964, `be_me` against HML 0.817 (different construction).
- Time zone: local exchange dates.

## Reproduced published number

Paper (opened:
https://research-api.cbs.dk/ws/portalfiles/portal/95651880/theis_ingerslev_jensen_et_al_is_there_a_replication_crisis_in_finance_publishersversion.pdf):
US replication rate by OLS CAPM alpha 82.4%, 98 of 119 originally significant factors.
(The publisher's own page refused the request, 403, and was not retried.)

With `factor_details.xlsx` (119 factors flagged significant), capped VW factors, capped VW market,
all months to 2020-12, t > 1.96: **98 of 119 = 82.4%, identical**. With the uncapped VW market: 99
of 119. Sample end and market choice were inferred from the paper's text, not from their code.

## Use

```python
import loaders_factors as L
x = L.load_jkp("usa_all_themes_daily_vw_cap", start="1990-01-01")
L.jkp_wide(x)                                   # date x theme
L.load_jkp("all_countries_all_factors_daily_vw_cap", location="deu", name="ret_12_1")
```

Always filter the big tables by `location` or `name`.
Build: `python -I scripts/nl/data/build_factors.py jkp [--refresh]`.

## Not to be used for

Commercial use; live signals; tradability or net-of-cost claims; small-country returns without
screening; treating the 2026 vintage as what was known at the time.
