# ef_fx_minutes: one-minute currency bars, HistData.com

Store: `data/store/ext/ef_fx_minutes/raw/<PAIR>_M1_<year>.zip`, `provenance.jsonl`. Build: `scripts/research/center/events_flow/r11_load.py`.
Loader: `r11_bars.bars(pair, first, last)` (Tokyo time, indexed by the end of the bar). Request: [`ef_fx_minutes`](../../center/data_requests/ef_fx_minutes.yaml). Retrieved 1 January 2027.

## Source and terms
Free files of a group of traders, no origin of the quotes named, no warranty. No page of terms; nothing bars programs or private storage (words in the request). Internal research only, not passed on.

## What it holds
Open, high, low, close of the **bid** for each minute with a quote; volume always zero. USDJPY from 31 May 2000. **2022 and later are not loaded.** EURUSD and GBPUSD from 2000. 66 files, 0.18 GB.

## Checks (USDJPY to 2014; program `r11_check.py`, `r11_clock.py`, `r11_yardstick.py`)
- **The clock is New York time WITH daylight saving, not "EST without daylight saving" as the site says.** US figures jump at 8:30 of the file in every month from 2004 on but one (before, the bars are too thin to tell); gap to the Federal Reserve's noon rate in summer 0.5 to 2.8 against 4.0 to 9.7 under the site's word.
- **From 2019 on the clock changes on Europe's dates** (five hours behind London): gap in the weeks between the changes 0.4 to 0.7, against 2.0 to 17 with New York's dates. `r11_bars.bars` does both.
- EURUSD and GBPUSD: same clock in every year, checked the same way. Two nonsense bars in EURUSD 2001, left out by the loader.
- The Tokyo fixing is seen at the right minute: 1.41 hundredths of a per cent (error 0.10) where traded prices gave 1.8 (Ito and Yamada 2016).
- Thin before 2003: 22, 47, 49 of 60 minutes between 9:00 and 10:00 Tokyo time in 2000, 2001, 2002; 57 or more after.
- Level against the noon rate: middle size 0.5 to 2.9 by year; quotes 1 to 3 above it until 2009, slightly below from 2011 on.
- 15 one-minute jumps over 40 that turn back at once (2000 to 2014).

## Ticks beside it
`ext/ef_fx_ticks_spread/raw/`: twelve months of USDJPY with bid and ask, one a year from 2010 to 2021, drawn by lot ([request](../../center/data_requests/ef_fx_ticks_spread.yaml)); reader `r11_ticks.ticks`. Bids equal the minute bars. Spread 2.0 to 3.6 until 2013, 0.2 to 0.5 from 2014 on, in steps: a house that changed its quoting, not the market.

## Do not use for
Fills or costs (bid only), anything finer than a minute, a level across 2010, any year after 2021.
