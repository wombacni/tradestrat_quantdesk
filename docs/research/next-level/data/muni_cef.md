# muni_cef: 71 municipal closed-end funds and MUB

Data check for the pre-registration `muni_cef_january`. Retrieved 2026-12-22. No returns by month,
no year-end averages and no selection outcome were computed.

**Verdict: usable with the listed corrections** (end of page).

## Source and terms

- Prices: the main store `data/store/daily` (Yahoo), read only, 2000-01-03 to 2026-12-11.
- Cross-check: fresh Yahoo download through yfinance (`auto_adjust=False, actions=True`). Yahoo's
  terms were not read. yfinance by default imitates a browser connection (curl_cffi).
- Second sources: stockanalysis.com dividend and price pages (terms ban automated access except
  crawlers that follow robots.txt; robots.txt blocks only `/e/` and `/p/`), BlackRock release PDFs
  and one annual report, Invesco and Eaton Vance releases on prnewswire.com (robots.txt allows).
- stockanalysis.com is on hold since 22 December 2026 (its terms): no further requests, files on disk kept.
- Refused, then left alone: cefconnect.com, nuveen.com, globenewswire.com, eatonvance.com,
  businesswire.com, streetinsider.com, ici.org, nasdaq.com. sec.gov was not tried.

## Coverage (measured)

All 72 series: last date 2026-12-11, 0 missing sessions against SPY, 0 extra days, 0 duplicates,
0 non-positive prices. Each cell: ticker, first month, median daily dollar volume 2025 in thousand
USD (`close_raw` x volume), zero-volume days / longest run of unchanged closes.

| primary (national) | | | |
|---|---|---|---|
| AFB 2002-01 792 0/15 | BMN 2022-10 258 0/4 | BTT 2012-08 2346 0/3 | DMB 2013-04 600 0/4 |
| DSM 2000-01 668 0/6 | DTF 2000-01 44 29/6 | EIM 2002-08 1430 0/3 | EOT 2009-05 677 5/3 |
| ETX 2013-03 345 2/9 | EVN 2000-01 840 1/3 | FMN 2002-12 327 1/6 | IIM 2000-01 1628 1/3 |
| IQI 2000-01 1509 0/4 | LEO 2000-01 1023 0/5 | MFM 2000-01 653 0/4 | MHD 2000-01 1011 1/7 |
| MHF 2000-01 410 0/4 | MMD 2012-08 979 0/2 | MMU 2000-01 1382 0/5 | MQY 2000-01 1993 0/5 |
| MUA 2000-01 1103 0/6 | MYI 2000-01 1857 0/4 | NAD 2000-01 8421 0/3 | NBH 2002-10 919 0/7 |
| NDMO 2020-08 1596 0/4 | NEA 2003-01 10433 1/3 | NIM 2000-01 205 1/5 | NMCO 2019-09 1634 0/3 |
| NMI 2000-01 240 16/5 | NMZ 2003-11 3057 0/2 | NUV 2000-01 3947 0/5 | NUW 2009-02 516 0/5 |
| NVG 2002-09 5823 0/3 | NXP 2000-01 1558 0/4 | NZF 2001-10 5860 0/3 | OIA 2000-01 804 0/7 |
| PML 2002-06 2089 0/3 | PMM 2000-01 597 0/4 | PMO 2000-01 729 0/4 | RFM 2020-03 327 3/3 |
| RFMZ 2021-02 914 0/2 | RMI 2018-10 314 0/2 | RMM 2019-07 1020 0/2 | RMMZ 2022-02 405 0/2 |
| SBI 2000-01 338 11/5 | VGM 2000-01 1699 0/4 | VKI 2000-01 1163 8/4 | VKQ 2000-01 1459 0/5 |
| VMO 2000-01 2291 0/4 | | | |
| **replication (one state)** | | | |
| BHV 2002-04 34 719/6 | CEV 2000-01 294 7/4 | MIY 2000-01 606 0/7 | MPA 2000-01 328 0/3 |
| MUC 2000-01 2492 0/6 | MUJ 2000-01 1148 0/4 | MYN 2000-01 839 0/3 | NAC 2000-01 4946 0/4 |
| NAN 2000-01 726 7/5 | NAZ 2000-01 211 85/9 | NCA 2000-01 667 0/3 | NKX 2003-01 1427 24/4 |
| NMS 2014-10 155 30/3 | NMT 2000-01 194 95/6 | NNY 2000-01 304 3/6 | NPV 2000-01 429 13/5 |
| NRK 2003-01 2881 59/3 | PCQ 2001-06 864 0/3 | PNI 2002-06 296 0/3 | VCV 2000-01 1017 20/4 |
| VPV 2000-01 385 73/5 | VTN 2000-01 427 16/5 | | |
| **hedge** | | | |
| MUB 2007-09 480800 0/2 | | | |

Median across funds of yearly median dollar volume (thousand USD), primary / state: 2000
333 / 122, 2007 487 / 189, 2013 1223 / 514, 2019 849 / 409, 2026 1070 / 610. All years:
`ext/muni_cef/clean/dollar_volume.parquet`.

Eligible funds by December 2000 to 2025 (prereg rule, counts only):

- primary, last session: 8 7 7 11 17 16 12 21 19 21 29 24 30 33 33 29 35 31 34 29 28 31 38 41 37 37
- primary, fifth last: 0 7 7 11 17 15 12 20 19 21 29 24 29 33 33 29 35 29 34 28 29 31 38 40 37 37
- state, last session: 2 2 1 2 2 2 2 3 5 2 7 2 10 13 10 11 13 12 14 7 9 7 13 14 12 12
- state, fifth last: 0 2 1 2 2 2 2 3 4 2 7 2 10 13 10 11 13 12 14 7 8 7 13 13 12 12

## Checks

- Store against fresh Yahoo, all common days, 72 symbols: `close_raw` never differs by more than
  half a cent; the stored adjusted close implies every listed dividend except 5 ex-days (below).
- Raw close against stockanalysis.com: 12 funds, 44 days each (528 instrument-days), 0 differences,
  largest 0.0000005. It may share a data vendor with Yahoo.
- Splits: none listed for any symbol, and no level break seen that looks like one.
- Jumps: 174 fund-days differ from the cross-fund median return by over 7 points; 145 are in
  2008-09 to 2009-03 and 2020-03 to 04-15, most of the rest in thinly traded BHV.
- Stale runs of 5 or more sit mostly just after a fund's listing or in early 2000.
- Distributions, second source: 1,595 fund-dates (328 in December or January). BlackRock 129 of
  132 match, Invesco 170 of 170, Eaton Vance 17 of 17, stockanalysis.com 1,355 of 1,382 (11
  missing in Yahoo, 16 amounts differ, all NMCO). This is what the sources offered, not a random
  sample: stockanalysis.com reaches back only to about May 2025, the sponsor releases cover 27
  funds from 2011. **Amounts before 2011 and most Nuveen history are unchecked.**
- Month gaps and doubles from 2000: `clean/month_gaps.parquet` (170 empty fund-months, 98 with two
  or more). January doubles: none. December doubles are mostly specials, and MUB every year.
  January without an ex-date (MUB aside): launch or first months, MPA 2000-01, and BMN and
  NDMO 2026-01 (corrected). December without one: launch months, BMN and NDMO 2025-12 (corrected), PML 2008-12
  (double amount on 15 January 2009 instead), PNI 2022-12, VPV 2005-12, and eight funds with no
  December 2026 ex-date yet on 21 December.
- 29 fund-events have an ex-date from 24 December on (can fall inside a fifth-last holding
  window), mostly NBH and DTF. 31 funds have no September 2001 ex-date and 8 none in September
  2005, both outside every window.

## Corrections (`load_muni_cef`, adjusted prices only)

| Fund | Ex-dates | USD per share | Evidence |
|---|---|---|---|
| BMN | 2025-09-15, 10-15, 11-14, 12-22, 2026-01-20 | 0.09375 | BlackRock releases for 4 (15 October: amount confirmed as unchanged by the release of 3 November 2025, ex-date from stockanalysis.com only); 2025 annual report total 1.13 agrees |
| NDMO | 2025-09-15, 10-15, 11-14, 12-15, 2026-01-15 | 0.062 | **single source:** stockanalysis.com; nuveen.com refuses automated access |
| LEO, MFM, OIA | 2001-09-17, 2005-09-08, 2006-08-02 | 0.051, 0.045, 0.045 | listed by Yahoo, not in the stored factor |
| MHF | 2005-05-20, 2005-07-22 | 0.039, 0.034 | same |
| MUB | 2026-12-18 | 0.3049 | stockanalysis.com only; applies once the store reaches it |

The table is also written to `ext/muni_cef/clean/overlay.csv` (`build_muni_cef.py overlay`). Lead's check for NDMO,
from search extracts only (pages not opened): cefconnect.com lists 0.0620 monthly (as of 2026-05-01), dividend.com the
same amount around January 2026, Yahoo's quote page the ex-date 2026-01-15. December 2025 has no second source.

Not corrected: PNI December 2022 and VPV December 2005 (amounts unknown), DTF 2020-12-30 (0.00016),
NMCO amounts from 2020-04 about 3 percent low (Yahoo rescaled them after the 2026 rights offering).

## Splits, names, corporate events

- All 71 current names are municipal funds, primary national and replication single-state. No
  change from state to national found. This is a judgement from names and lists, not from
  prospectuses. MFM was an MFS fund, PMM and PMO Putnam funds. RiverNorth funds partly hold other
  muni closed-end funds.
- No symbol takeover found. Mergers in which our funds survived kept their own symbol and history.
- Rights offerings (search result text, filings not opened): NMCO record date 2026-09-08, NMZ
  2026-11-02. Both lower the 2026 raw price change that `ytd_losers` ranks on. None confirmed for
  PMM, OIA, RMI or RMM.
- SBI's merger into MMU is approved and expected early January 2027 (search text). SBI may stop
  trading inside the live window.
- Term dates: BMN about 30 September 2037 (annual report); BTT 2030, DTF and ETX 2028 (by name or
  search text). For MMD, EOT, DMB, MHF and NBH no term date was established.

## Survivorship

- The store holds only funds alive today. `dead_muni_funds()` lists 58 gone funds (38 national, 20
  state; 39 from pages opened, 19 from search text), all gone 2012 or later. **It is not complete.**
- At the start of 2011 the store has 37 primary and 21 state funds listed, the list 38 and 20 dead
  ones. If those were listed by then (launch dates not checked), the store holds at most about half.
- Carrion and Zhang (2021 working paper) count 512 muni closed-end funds in CRSP 1990 to 2019; the
  store has 66 that existed by 2019 (about 13 percent; the 512 include funds gone before 2000).
  A count for each year was not obtained.
- Yahoo serves no usable history for any of the 58 (45 nothing, 9 one-row stubs, 4 reused symbols).
- Direction of bias (reasoning, not measured): unclear. Gone funds mostly merged at net asset value
  or liquidated, so there are no total losses to miss; holders of a discounted target gained, which
  argues that survivors understate; announced targets trade near net asset value, which dilutes a
  year-end discount effect. Do not treat the sign as known.

## MUB

First row 2007-09-10. Median daily dollar volume: September 2007 4.35m USD (lowest day 1.49m),
October and November 3.34m, December 6.87m; no zero-volume days. Two December ex-dates every year
and none in January, all reflected in the adjusted close. The second one of 2026 was not yet in
Yahoo.

## Timing, use, limits

- A close is known at the close of that day. Adjusted prices are restated after every new
  distribution: use ratios, and `close_raw` for any price level.
- Live: after the close of Wednesday 2026-12-30 run
  `python scripts/fetch_data.py daily --tickers <71 funds>,MUB --refresh` (not during trading hours),
  check that no session is missing and that December distributions arrived, then order before 15:50
  ET on 31 December. Exclude SBI if the merger timing holds. Check that MUB can be shorted.
- Loader: `load_muni_cef("close")` gives `(panel, flags)`; `muni_cef_issues()` (action `exclude` is
  not applied by the loader); `dead_muni_funds()`. Rebuild:
  `build_muni_cef.py download second prices sponsor dead check`.
- Not for: a survivorship-free universe, net asset values or discounts (none here), tax-adjusted
  returns, or amounts before 2011 where cents matter.
- Published-number reproduction: **not done.** The published figures for these funds are turn-of-year
  returns, which may not be computed before the test.

## Verdict

**Usable with the listed corrections.** Effect on the pre-registered data:

1. BMN and NDMO change adjusted returns, with one ex-date each inside the locked January 2026
   window. NDMO is eligible at December 2025, BMN is not (below 500,000 USD). `close_raw`, volume,
   eligibility and the `ytd_losers` ranking do not change.
2. The LEO, MFM, MHF and OIA ex-days are outside every December-January window. MUB 2026-12-18 is
   before the live entry. No effect on window returns.
3. Needs a decision, not a data fix: fifth-last December 2000 has no eligible fund and January 2001
   `ytd_losers` has no 1999 base price (store starts 2000); state replication has only 2 to 7
   eligible funds from 2007 to 2011; SBI in January 2027; the NMCO and NMZ rights offerings in the
   2026 ranking.
