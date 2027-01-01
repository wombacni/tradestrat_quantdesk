# futures_proxies: contract-level futures, roll gaps, CFTC positions

Store: `data/store/ext/futures_proxies/{raw,clean}/`. Build: `python scripts/nl/data/build_xasset.py
yahoo-futures cot-download eia-download carver-download carver-clean cot-clean eia-clean
futures-check`. Loaders: `loaders_xasset.load_futures_contracts`, `load_futures_returns`,
`load_eia_futures`, `load_cot`. Retrieved 2026-12-22.

## Short answer
No free, clean, fully licensed and current source of long futures histories by contract was found.
Usable with limits: pysystemtrade files (252 markets, stop in March 2024), EIA energy contracts 1 to 4
(stop April 2024). Yahoo `=F` is not safe for returns.

## Sources
| source | content | terms |
|---|---|---|
| pysystemtrade, `github.com/pst-group/pysystemtrade`, commit bbf5cf823e, `data/futures/multiple_prices_csv` | 252 markets, held, carry and next contract | repository licence GPL-3.0; upstream vendors of the prices are not named for the shipped files, so the right to reuse the price data itself is unclear. Private research only |
| EIA bulk `PET.zip`, `NG.zip` (`eia.gov/opendata/bulk/`) | NYMEX crude, heating oil, RBOB, gas, contracts 1 to 4, and spot | US government publications are public domain (eia.gov reuse page); third-party material may be restricted |
| CFTC `cftc.gov/files/dea/history/` | positions, futures only: legacy, disaggregated, financial | US government data; terms not stated |
| Yahoo `=F` through yfinance | unadjusted front-month style series | none attached; personal research only |

Not downloaded: Cboe VX contract files (public, but cboe.com/terms allows "one copy" for personal
use and otherwise forbids storing in a retrieval system; owner's decision; VIX contracts to 2024 are
in pysystemtrade); `bug-or-feature/pst-csv-data` (40 newer markets, no licence); Nasdaq Data Link
CHRIS (needs an account or key, not tried); exchange settlement pages (not tried).

## Coverage
- `carver_multiple`: 1,270,344 market-days, 252 markets (57 equity index, 43 FX, 36 agriculture, 34
  bond, 34 sector, 21 metals, 20 oil and gas, others), 1969-12 to 2024-03-29; 80 start before 2000.
  The pysystemtrade documentation says the files "have not been updated since March 2024". Daily value
  = last intraday sample of the day, not the settlement.
- `eia_futures`: CL1-CL4 1983/85 to 2024-04-05, NG1-NG4 1993/94 to 2024-04-05, heating oil from
  1980, RBOB from 2005; spot WTI and Henry Hub to 2026-12-15.
- `cot_legacy` 294,552 rows 1986-01-15 to 2026-12-16 (971 contract codes); `cot_disaggregated`
  188,998 and `cot_financial` 47,993 rows from 2006-06-13.
- `yahoo_continuous_close`: mostly from 2000. DX=F returns nothing; CT=F and CC=F return only the
  latest bar.

Survivorship: pysystemtrade is a chosen list of today's liquid markets; delisted contracts and
markets that died are largely absent.

## Roll gaps of Yahoo `=F`
Exact test against EIA contracts 1 and 2 at each expiry. Yahoo CL=F and NG=F equal contract 1 (median
difference 0.000%; within 0.5% on 99.7% and 98.9% of days), and the Yahoo return across expiry
contains the jump to the next contract in 98.6% and 98.2% of rolls.

| | rolls | median jump | 90th pct | largest | sum of jumps |
|---|---|---|---|---|---|
| CL=F 1985-2024 | 471 | 0.95% | 4.1% | 23.6% | -41% |
| NG=F 1994-2024 | 363 | 1.78% | 9.3% | 34.3% | +693% (median year +19%) |

That money was never earned by anyone holding a contract.

Yahoo price change minus the same-contract return of the pysystemtrade holding, to 2024-03-28. This
mixes Yahoo's splices with real differences between the front contract and the contract
pysystemtrade holds (for example December crude), and with different sampling times.

| pair | days | median daily gap, bp | days above threshold | median of those, % | largest, % | cumulative log gap, % | per year, % |
|---|---|---|---|---|---|---|---|
| ES=F / SP500 | 5906 | 2.1 | 259 | 1.61 | 13.0 | +5 | +0.2 |
| NQ=F / NASDAQ | 5901 | 1.8 | 235 | 1.56 | 14.2 | +28 | +1.2 |
| CL=F / CRUDE_W | 5897 | 45.6 | 582 | 2.72 | 41.5 | -69 | -2.9 |
| NG=F / GAS_US | 5880 | 39.3 | 820 | 2.47 | 35.9 | +553 | +23.4 |
| GC=F / GOLD | 5880 | 2.6 | 159 | 1.47 | 6.7 | +53 | +2.2 |
| SI=F / SILVER | 5890 | 36.4 | 1423 | 2.47 | 24.7 | +44 | +1.9 |
| HG=F / COPPER | 5898 | 13.0 | 664 | 1.57 | 9.7 | +1 | +0.0 |
| ZN=F / US10 | 5865 | 1.4 | 29 | 1.27 | 2.2 | -50 | -2.1 |
| ZB=F / US20 | 5874 | 2.2 | 84 | 1.25 | 9.9 | -48 | -2.0 |
| ZC=F / CORN | 5870 | 31.4 | 675 | 1.92 | 25.7 | +136 | +5.8 |
| ZS=F / SOYBEAN | 5897 | 38.2 | 468 | 2.06 | 21.0 | -40 | -1.7 |
| ZW=F / WHEAT | 5929 | 44.1 | 680 | 2.42 | 13.3 | +147 | +6.2 |
| 6E=F / EUR | 5834 | 0.0 | 16 | 1.25 | 2.4 | +16 | +0.7 |
| 6J=F / JPY | 5802 | 0.0 | 25 | 1.25 | 2.7 | +43 | +1.8 |

Threshold: the larger of 1% and four times the median daily gap. `clean/checks.json` has the same.

## CFTC publication dates (`available`, `basis`)
Positions are as of Tuesday and published Friday 15:30 New York; since 2026-12-16 also on Wednesday
(Monday data) and Friday (Wednesday data), CFTC releases 9316-26 and 9336-26. Never use a value before
15:30 on `available`.
- `notice` (from CFTC announcements): 2025 shutdown (release 9147-25, reports of 2025-09-30 to
  12-23 appeared 11-19 to 12-29), 2023 ION outage, first 2013 and 2019 catch-up reports, a few
  holiday weeks.
- `estimate`: rest of the 2013 and 2018-19 shutdown backlogs; the notices give only a pattern or a
  week, the latest consistent date is used.
- `rule`: before 1990 the 12th of the following month; 1990-91 six business days; 1992-99 three
  business days (CFTC "About the COT Reports" page); from 2000 the Friday, moved for US federal
  holidays. Rule dates were not verified one by one, and exceptions not listed above are missed.
- The files hold today's figures including later corrections and reclassifications.
- **Fault, found on 1 January 2027 (`masters-r12`): the day of printing is wrong for reports before 2000.** From 1992 the
  report was printed only every two weeks, weekly from some day in 2000 on (Federal Register of 21 June 2006, by search
  summary; not read on the regulator's page, which is closed to us). `cot_available` gives every weekly count of October 1992
  to 1999 a print three business days later. About every second of them was not public then; which ones is not known.
  In 2000 the day of the change is not known either. **Use reports from 1 January 2001 on, or leave such weeks out.** Before
  October 1992 (two a month) the rule dates were never checked. The store itself is unchanged.
  Touched: `x_futures_eight_signals` (hedging pressure, a mean of 52 weeks, one of eight signals, 1980 to 1999: small, a
  slow mean moves little in a week; its years 2000 on and its verdict are not affected); the workshop of `masters-r12`
  (learning years 1993, 1996, 1998, 1999).
  Not touched: `P12` of the strategy search (`search/pressure`), which begins after 2005.

## Time zone
Dates are exchange trading dates. The time zone of the pysystemtrade intraday stamps is not stated
in what was read; they are reduced to one value a day.

## Checks
- Duplicates: none in any table after loading. COT: every `available` after its report date (test).
- Second source for pysystemtrade, against EIA on the same contract: CL 1,899 instrument-days,
  median difference 0.000%, within 0.5% on 92%, above 3% on 0.7%; NG 7,537 days, within 0.5% on
  87%, above 3% on 1.0%. Differences are expected from sampling time; not traced day by day.
- Roll linking: returns are NaN on 22 days (GOLD 1, SILVER 21) in the 14 compared markets.
- Yahoo scale error: 6J=F on 2001-12-17 is ten times too small; removed from the clean table.
- Negative prices are real (CL, 2020-04-20) and kept.

## Reproduced published numbers
- EIA Short-Term Energy Outlook, May 2020 (opened): the WTI front-month futures price was "closing
  at -$37.63/b on April 20, 2020". EIA series RCLC1: -37.63; Yahoo CL=F: -37.63.
- CFTC `cftc.gov/dea/futures/deacmesf.htm` (opened): E-mini S&P 500, 2026-12-16, open interest
  2,648,405, non-commercial long 328,480, short 374,714. Same three numbers in `cot_legacy`.

## Loader use
```python
from loaders_xasset import load_futures_contracts, load_futures_returns, load_cot
r = load_futures_returns("GOLD")           # same-contract daily returns, NaN where unlinkable
x = load_cot("financial", "13874A")        # filter on `available`, not on the index
```

## Do not use for
Percentage returns from `=F` series; anything after March 2024 from pysystemtrade or EIA futures;
trading at these prices (samples, not settlements); redistribution of pysystemtrade or Yahoo data.
