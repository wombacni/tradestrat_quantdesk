# vol_etps: volatility ETFs and ETNs, daily (Yahoo Finance)

Retrieved 2026-12-22 with yfinance 1.8.0, `period=max, auto_adjust=False, actions=True`. Store:
`data/store/ext/vol_etps/` (`raw/yahoo/*.csv`, `clean/etps.parquet`). Build: `build_vol.py etps etp_tables`.
Terms: yfinance is unofficial and states that the Yahoo finance API is for personal use only; Yahoo's own
terms were not read. Private research, never republish.

## Coverage (all end 2026-12-21)

| Ticker | From | Exposure to VIX futures index | Splits |
|---|---|---|---|
| VIXY | 2011-01-04 | +1x short-term | 6 reverse |
| VIXM | 2011-01-04 | +1x mid-term | 2014-11-06, 2026-11-19 |
| VXX | 2018-01-25 | +1x short-term ETN (series B) | 2021-04-23, 2023-03-07, 2024-07-24 |
| VXZ | 2018-01-25 | +1x mid-term ETN | 2024-07-24 |
| SVXY | 2011-10-04 | -1x, then **-0.5x** | 4 forward, 1 reverse |
| UVXY | 2011-10-04 | 2x, then **1.5x** | 13 reverse |
| SVIX / UVIX | 2022-03-30 | -1x / 2x (data fit, prospectus not read) | none / 4 reverse |
| SVOL | 2021-05-13 | actively managed income fund | none |
| SPY | 1993-01-29 | calendar reference only | none |

The leverage change of SVXY and UVXY took effect at the close of business on **2018-02-27** (ProShares 8-K,
exhibit 99.1), so returns from 2018-02-28 carry the new factor. Never pool the two regimes.

## Survivorship: severe

Only products that Yahoo still serves are here. XIV (fell 84% on 2018-02-05 and was terminated, BIS
Quarterly Review March 2018) is missing; so are ZIV and other closed notes. VXXB returns nothing (it was
renamed VXX on 2019-05-02). The first VXX and VXZ notes matured on 2019-01-30 and are gone: VXX here is the
Series B note, first sold 2018-01-17 (Barclays 424B2). A backtest over "the volatility ETPs that exist
today" is biased; the worst outcomes are the missing ones.

## Adjustments

`close` is split-adjusted, not dividend-adjusted; `adj_close` adjusts both. `ret` = (close + dividend) /
previous close - 1. Only SVOL pays distributions here (and SPY). Reverse splits make old price levels huge
and not tradable (UVXY), and volume rounds to 0 (UVXY 576 days, 2011 to 2014; VXZ 169 days, 2018; VXX 3).
Position sizing in whole shares must use the price of the day, not the adjusted one.

## Checks (section 7)

- Duplicates, non-positive prices, days missing against SPY: none.
- Returns above 25%: none unexplained by stress days; the largest is SVXY -83% on 2018-02-06 (real).
- `ret` against returns of `adj_close`: identical except SVOL (at most 8.5 bp) and SPY (2.5 bp).
- Stale: VXZ unchanged close for up to 28 days (2018-05-10 to 2018-06-20, hardly any trading). VXX series B
  was thin in early 2018; VIXY is the better early series.
- Second source: the project's existing store has the same VXX and VIXY numbers, but from the same vendor, so
  it is not independent. The independent check is against Cboe VX settles (see `cboe_vix_futures.md`): daily
  correlation from 2020-10-27 with the 30-day index times the factor: VIXY 0.998, SVIX 0.994, UVIX 0.996;
  from 2018-03-01: SVXY (-0.5) 0.983, UVXY (1.5) 0.986, slopes 0.98 and 0.97. Before 2020-10-26 correlations
  are lower (VIXY 0.925) because the futures settled 15 minutes after the ETF close. VIXY and VXX correlate
  0.989 before and 0.981 after 2020-10-26.
- **Published number:** Barclays announcement of 2021-04-09 (opened as a Business Wire copy): 1-for-4 reverse
  split of VXX effective 2021-04-23. Here: split 0.25 on 2021-04-23, and no price jump that day (-3.9%, VIXY
  -4.5%).

## Loader

`load_etp(ticker)` in `scripts/nl/data/loaders_vol.py`. Prices are the 16:00 ET close: a signal from them is
not known at 15:50 ET, so trade them with lag 1 or an intraday price seen before 15:40.

## Do not use for

Borrow cost or short availability (not in the data); NAV or indicative value; a long history of VXX before
2018; comparing products across the 2018 leverage change; dollar volume in the early UVXY years.
