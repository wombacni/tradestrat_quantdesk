# etf_daily: US-listed ETFs from inception

Store: `data/store/ext/etf_daily/{raw,clean}/`. Build: `python scripts/nl/data/build_xasset.py
etf-symbols etf-download etf-screen etf-closed etf-clean etf-check etf-second`. Loaders:
`loaders_xasset.load_etf_meta`, `load_etf_daily`, `load_etf_panel`. Retrieved 2026-12-22, data
through 2026-12-21. The present store (`data/store/daily`) was not touched.

## Sources and terms
- Yahoo Finance chart data through yfinance 1.8.0 (`auto_adjust=False`, `actions=True`). The
  library's default session imitates a Chrome browser; we did not change it. No licence comes with
  the data and Yahoo's terms were not re-read: personal research only, do not redistribute.
- Symbol list: `nasdaqtrader.com/dynamic/SymDir/` (`nasdaqlisted.txt`, `otherlisted.txt`): 5,884
  ETFs listed on the retrieval day.
- Second source: State Street NAV history files (`ssga.com`, public xlsx).

## What is in the clean table
`clean/daily.parquet`: 1,454 funds, 4,324,264 rows, 1986-04-03 to 2026-12-21. Membership: a hand
list (752 usable, including all 160 of the present store) plus every other listed ETF with median
daily dollar volume of at least 5 million USD over the last year. 1,252 of the 1,454 pass that
threshold. Raw files for all 5,898 answered symbols are in `raw/`.

Columns: open, high, low, close (as Yahoo gives it, split adjusted, not dividend adjusted),
adj_close, volume, dividend, split, capital_gain, factor (= adj_close / close), adj_open,
adj_high, adj_low. `clean/meta.parquet` (also CSV): name, asset class, sub class, region,
leverage (negative = inverse), issuer (from the name), first and last bar, listed, dollar volume;
it covers all 5,898 symbols, `in_clean` marks the panel (the loader returns the panel by default).

| asset class | funds | first bar | funds |
|---|---|---|---|
| equity | 966 | by end 2000 | 76 |
| bond | 279 | by end 2008 | 409 |
| commodity | 74 | by end 2016 | 789 |
| option overlay | 36 | 2024 or later | 282 |
| crypto | 34 | | |
| alternative, real estate, currency, volatility, infrastructure | 65 | | |

280 are leveraged or inverse (76 inverse); 157 are single-stock leveraged. Classes of the 702
funds outside the hand list come from their names: rough, region mostly "unclassified".

## Survivorship (measured)
- The panel is today's funds. **Funds that closed are almost completely missing.**
- We asked for 159 closed or renamed ETFs and ETNs (a list from memory, a sample, not a census).
  127 are not listed today. Yahoo returned anything for only 4 of those: VZZ (to 2016, kept), IVO
  (broken series), JO (one bar), FUTS (not the fund). 123 returned nothing.
- 32 candidates are listed under the same symbol: still alive or reused. VXX and VXZ start on
  2018-01-25 (the earlier notes are gone); UGLD, USLV, OILU, OILD now mean other products.
- 27 symbols of the hand list were not served (among them SPLG, SLY, FM, PIN, GSP, RJI, BJK, IGN).
- Listed status and dollar volume are known only today. Using them to choose a past universe is
  look-ahead. For past selection use trailing volume from `daily` and state the survivor bias.

## Adjustments
Yahoo adjusts close for splits and adj_close for dividends too. Spin-offs appear as "splits" (XLF
2016-09-19: 1.231). Yahoo returned no capital-gain distribution for any fund: they are missing or
inside `dividend`; this was not determined.

## Time and publication lag
Dates are New York session dates. A day's bar is final only after the close; with the repository rule (lag 1) use it from the next
session. Adjusted prices are recomputed after every dividend, so use returns, not adjusted levels.

## Corrections made in the clean table (raw stays as served)
| fund | what | basis |
|---|---|---|
| GLTR | dropped 2026-12-21: 10-for-1 split not applied (-90%) | abrdn announcement (opened) |
| DFEN | dropped 2024-06-03: low 0.27, close 10.17 between bars near 28.8 | judgement |
| MUD, NVDS | a reverse split was recorded twice; earlier prices rescaled by 0.1 and 0.2 | judgement from the price jump and the two entries |
| ARKB, FUTS, IVO, JO | left out: broken or nearly empty | see above; ARKB serves 3 bars |

## Known errors left in
- LITZ 2026-12-11: -86% while the opposite fund LITX rose 8%. No recorded action. Do not use.
- `clean/suspect_bars.csv` (flags only): 387 spike-and-reverse days in calm markets (28 on thin
  volume; many are real, e.g. crypto trusts and VIX funds), 275 bars with low or high more than
  25% x leverage outside open and close (some real, such as May 2010 and August 2015).
- CPER 2014-12-04, BTAL 2015-04-29, TAGS 2015-02: bad prints in thin funds.
- The list above comes from screens; small errors below their thresholds are not found. A recent
  split that Yahoo has not yet applied will not carry a split entry (the GLTR case).

## Checks (on the 1,454)
- Duplicates 0, non-positive prices 0, high below low 0, open or close outside high-low 45 bars.
- Missing days against the SPY calendar: 110 (106 in VZZ); 1,727 bars before SPY's start.
- Stale closes (5 or more in a row): 180 funds; zero-volume days: 39,020. Filter by volume.
- Adjusted moves over 25% x leverage: 270 days in 126 funds (`clean/jumps.csv`).
- Dividends against adj_close: `adj[t]/adj[t-1] = close[t]/(close[t-1]-div[t])` holds on every day.
  Yahoo derives adj_close this way, so this shows consistency, not correctness. No fund to list.
- Splits: 813 split days; the move contradicts the ratio only for HHH (a spin-off, not an error).
  Payouts above 15% of price: 53 days.
- Calendar-year total return, difference only: SPY minus ^SP500TR, 32 years, median 14 bp,
  largest 92 bp (1994); IWM minus ^RUTTR, 25 years, median 14 bp, largest 132 bp (2009).
- Second source, 65,914 instrument-days of State Street NAV (market close against NAV):

| funds | days each | median abs daily return difference | days above 1% |
|---|---|---|---|
| SPY, DIA, XLK, XLE, XLF, XLU, XLV, XLP, XLI | 5,800 | 3.1 to 5.2 bp | 13 to 48 |
| MDY | 4,001 | 3.3 bp | 0 |
| BIL | 4,922 | 1.0 bp | 0 |
| JNK | 4,791 | 15.6 bp | 210 (bond fund premium to NAV, expected) |

## Reproduced published number
State Street SPY fact sheet (`ssga.com/.../factsheet-us-en-spy.pdf`, opened), total returns at
market value as of 2026-09-30: 1 year 15.66%, 5 years 13.66%, 10 years 15.18% a year. From
adj_close: 15.71%, 13.70%, 15.23% (differences +5, +4, +5 bp).

## Loader use
```python
from loaders_xasset import load_etf_daily, load_etf_panel, load_etf_meta
load_etf_daily(["SPY", "TLT"], start="2003-01-01")
load_etf_panel("adj_close", ["SPY", "EFA", "GLD"])       # wide: dates x tickers
load_etf_meta()
```

## Do not use for
A survivorship-free cross section of funds; selecting past universes with today's metadata;
adjusted prices as traded levels; leveraged or single-stock funds without checking the flags;
redistribution.
