# mo_minutes_ground: one-minute bars of currencies, two share indices abroad, oil and gold, HistData.com

Store: `data/store/ext/mo_minutes_ground/raw/<NAME>_M1_<year>.zip`, `provenance.jsonl`, `ENDED.txt`. Build: `scripts/research/center/momentum/r12_load.py`.
Door to the prices: `r12_bars.bars(name, year)` (UTC, end of the bar); it refuses everything that was not drawn for learning. Times alone: `r12_bars.stamps`. Request: [`mo_minutes_ground`](../../center/data_requests/mo_minutes_ground.yaml). Loaded 1 January 2027; **ended for good** at the second empty answer.

## Source and terms
As [`ef_fx_minutes`](ef_fx_minutes.md): free files, no origin of the quotes named, no warranty, no page of terms. Research inside only, not passed on. EURUSD, GBPUSD and USDJPY lie in that set.

## What it holds
332 files, 0.9 GB, bid only, no volume, years to 2021. 23 instruments in the order of a lot: JPXJPY, NSXUSD, GBPAUD, NZDCHF, EURJPY, NZDUSD, XAUGBP (to 14 December 2018), USDDKK, CADJPY, EURNZD, EURTRY, USDHKD, USDNOK, USDZAR, USDCHF, EURCHF, GBPCHF, AUXAUD, USDCZK, UDXUSD, AUDJPY, BCOUSD, ETXEUR (to 1 February 2019). The other 40 of the list were not loaded.
**Missing:** XAUGBP 2019 to 2021 and ETXEUR 2020, 2021. The first year asked after the last one held came back empty in both cases, and the last file held breaks off in the middle (December 2018, February 2019). So the series probably end there at the source. Not asked again.
The dollar pairs that were not loaded follow from two others: AUDUSD = AUDJPY / USDJPY, USDCAD = USDJPY / CADJPY, USDTRY = EURTRY / EURUSD.

## Checks (notes [`momentum-r12_holes.csv`](../../center/departments/momentum/notes/momentum-r12_holes.csv), [`momentum-r12_ground.csv`](../../center/departments/momentum/notes/momentum-r12_ground.csv))
- **Clock, from times alone, all files:** New York with daylight saving; from 2019 on changed on Europe's dates. The week opens at 17:00 of the file in winter and summer, and at 16:00 in the weeks between the changes from 2019 on. Euro Stoxx opens at 2:00 (8:00 Frankfurt) and in the weeks between at 3:00; Australia at 17:50 and 19:50 (9:50 Sydney both times).
- **Level, learning part only:** currencies 0.4 to 3 bp from the official rate at its own minute, four to ten times as much an hour earlier or later. AUDJPY and CADJPY 2 to 5 until 2014.
- **Indices:** 4 to 9 bp from the cash close in Tokyo, 14 to 29 in the Euro Stoxx, 9 to 46 in Australia, mostly below it. So the quotes follow futures: dividends and the change of contract are in the level. Good for moves within a day; a level over weeks must not be read from them.
- **ETXEUR holds another index from 17 December 2018 on:** the quotes are 1.001 times the IBEX 35 and three times the Euro Stoxx. Found by a jump of the level in the learning part; the loader cuts the series at 14 December 2018. No other learning file has an unexplained jump between two days.
- **JPXJPY, 15 March 2011, 12:35 to 13:35 UTC:** quotes flip between 7,500 and 8,400; night hours, used by no leg.
- **Oil:** 4 to 7 bp from the future's close at 14:30 New York, with 8 to 18 days a year over 100 bp (days around the change of contract).
- **Holes:** whole days are missing only in 2000 to 2003 (35 to 75 a year). From 2004 on missing hours lie around Christmas and New Year, except EURTRY 2020 (236 hours), USDNOK 2008, GBPCHF 2003. Before 2004 a quarter of the minutes has no bar.
- **Thin:** Nikkei 45 to 80% of the minutes until 2018, Euro Stoxx 60 to 88, Australia 60 to 82.
- From 2019 on 60 minutes a year stand twice (the hour that is repeated in autumn); the loader drops an hour that cannot be told.

## Do not use for
Costs or fills, anything finer than a few minutes in the indices, prices between 16:45 and 19:00 New York (the spread opens and the bid falls alone), levels of indices or oil over weeks, any year after 2021, and until the test of `momentum-r12` any price of its closed part.
