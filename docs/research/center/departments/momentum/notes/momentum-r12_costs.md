# momentum-r12: what a private account pays to trade the ground, today

Data engineer, 1 January 2027; shortened by the lead the same day. All figures in hundredths of a per cent (bp) of the traded sum for one round trip, spread and commission, main hours. Machine form: `config/research/mo_minutes_costs.csv`.

**Why no table by house stands here.** The figures are own estimates, made from the public fee pages of two to five retail houses and from the tick size and fees of small futures. The terms of some of them bar reproducing their pages (Pepperstone, XTB, Eurex), one bars any use without permission (Saxo: its figures are taken out of everything), two could not be read (IG, IC). So the single figures are not in this public repository; they lie beside the data in the store (`ext/mo_minutes_ground/`, private).

| name | middle | dearer house | times as much in thin hours |
|---|---|---|---|
| EURUSD | 0.8 | 1.0 | 3.0 |
| GBPUSD | 0.7 | 1.0 | 3.8 |
| AUDUSD | 1.3 | 1.7 | 3.3 |
| NZDUSD | 2.1 | 2.4 | 1.8 |
| USDCAD | 0.8 | 0.8 | 2.5 |
| USDCHF | 1.0 | 1.4 | 2.0 |
| USDJPY | 0.8 | 0.9 | 3.3 |
| EURGBP | 1.1 | 1.6 | 4.2 |
| EURCHF | 1.3 | 1.5 | 2.4 |
| EURJPY | 1.0 | 1.2 | 3.1 |
| EURAUD | 1.1 | 1.1 | 3.2 |
| USDNOK | 5.3 | 6.5 | 4.9 |
| EURNOK | 5.7 | 6.0 | 6.0 |
| USDSEK | 5.0 | 6.8 | 2.1 |
| EURSEK | 5.4 | 6.6 | 3.1 |
| USDSGD | 2.8 | 4.3 |  |
| USDMXN | 3.2 | 4.5 | 1.5 |
| USDTRY | 2.6 | 3.8 | 2.1 |
| USDZAR | 5.2 | 5.5 |  |
| EURHUF | 11.0 | 11.2 | 3.0 |
| EURPLN | 6.2 | 7.2 | 2.4 |
| EURCZK | 13.4 | 15.0 | 2.1 |
| USDHUF | 7.6 | 12.0 | 2.4 |
| USDPLN | 7.1 | 9.8 | 1.7 |
| USDCZK | 16.1 | 17.2 | 1.8 |
| XAUUSD | 0.8 | 0.8 | 1.6 |
| XAGUSD | 4.2 | 6.6 |  |
| WTIUSD | 3.4 | 3.9 |  |
| BCOUSD | 3.2 | 3.6 |  |
| SPXUSD | 0.7 | 0.8 | 2.6 |
| NSXUSD | 0.4 | 0.6 | 3.5 |
| GRXEUR | 0.5 | 0.5 | 4.2 |
| FRXEUR | 1.1 | 1.2 | 4.0 |
| ETXEUR | 2.7 | 2.9 | 2.0 |
| UKXGBP | 1.5 | 2.0 | 4.0 |
| JPXJPY | 1.3 | 1.5 | 3.2 |
| HKXHKD | 3.0 | 3.7 | 6.0 |
| AUXAUD | 1.3 | 1.4 | 3.5 |

## How it was made
- Middle: average or middle value of the houses; dearer house: the highest of them. Points were turned into bp at price levels of November and December 2026.
- Thin hours: 21:00 to 23:00 London for currencies (own arithmetic from two averages of one house, January 2021), evening hours for indices, one weak figure for gold. Nothing was found for silver, oil, USDSGD, USDZAR and for the opening on Sunday.
- Czech crown: figures of 2021. Lira, forint, silver: the houses disagree by a factor of two to four; take the dearer one.
- **Holding over night:** about 0.8% a year above the difference in interest for currencies (1.05% for peso, lira, rand), 2.5% a year above the money rate for indices, metals and oil. Nothing is charged for a position opened and closed between two bookings at 17:00 New York time. Small futures have no nightly charge, but one S&P, Nasdaq, gold, silver or DAX contract is worth more than 25,000 dollars, so a fully paid small account cannot hold them.
- No slippage, no tax, no conversion of profits (one house takes 0.5% of the converted sum).

## Then and now
For 2011 to 2020 no source with spreads by pair and year could be read. One house's own averages of late 2021 were about as today for the exotic pairs and higher for some large ones. The lira cost 14 to 60 in 2021 against under 4 today: a back test of it at today's cost is far too kind. The ticks of `ef_fx_ticks_spread` show one house's spread in USDJPY falling from 2 to 3.6 before 2014 to 0.2 to 0.5 after.

## Pages used, all read on 1 January 2027
ic.com (spreads, indices, commodities); pepperstone.com (pairs and spreads, index fees; terms: no reproduction); ig.com (charges, forex, indices and commodities product details; website terms not read); de.xtb.com (average executed spread, fourth quarter 2021; terms: no reproduction, private use only); ninjatrader.com (pricing; silent); eurex.com (micro products; terms: no copying). Search summaries only: fxstreet.com, mql5.com, cmegroup.com. None bars automated reading in words.
