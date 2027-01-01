# momentum-r12: what a private account pays to trade the ground, today

Data engineer, 1 January 2027. Public fee and spread pages only; no data loaded. All figures in bp of the traded sum (1 bp = 0.01 %) for one round trip, unless said otherwise. Machine form: `config/research/mo_minutes_costs.csv`.

## In short

- Major currency pairs, gold and the large indices cost about 0.4 to 1.5 bp in main hours. NZDUSD 2.1.
- Over 5 bp (middle value): USDNOK, EURNOK, USDSEK, EURSEK, USDZAR, EURHUF, EURPLN, EURCZK, USDHUF, USDPLN, USDCZK. Silver is 4.2, but 6.6 at the dearer house.
- 2 to 5 bp: silver, WTI, Brent, Hang Seng, Euro Stoxx 50, USDSGD, USDMXN, USDTRY, NZDUSD.
- Thin hours multiply the spread by about 1.5 to 6.
- Holding overnight (CFD or spot): about 0.8 % a year over the interest difference for currencies (0.2 bp a night), 2.5 % (up to 3.5 %) over money-market rates for indices, metals and oil (0.7 bp a night). Over a month that is about 7 and 21 bp, more than the trade itself.

## Currencies

| name | price | IC raw + commission | Pepperstone Razor + commission | Pepperstone Standard | XTB Q4 2021 | IG Jan 2021, 00-21 GMT | **middle** | **upper** | thin factor |
|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 1.0707 | 0.66 | 0.75 | 1.03 | 0.91 | 0.71 | 0.78 | 1.03 | 3.0 |
| GBPUSD | 1.2786 | 0.58 | 0.78 | 1.02 | 1.13 | 1.05 | 0.74 | 1.02 | 3.8 |
| AUDUSD | 0.6482 | 1.11 | 1.23 | 1.7 | 2.07 | 1.11 | 1.29 | 1.7 | 3.3 |
| NZDUSD | 0.5366 | 2.01 | 1.86 | 2.42 | 2.75 | 2.95 | 2.08 | 2.42 | 1.8 |
| USDCAD | 1.4412 | 0.73 | 0.84 | 0.83 | 1.62 | 1.36 | 0.78 | 0.84 | 2.5 |
| USDCHF | 0.8664 | 0.8 | 0.93 | 1.38 | 1.97 | 2.21 | 0.98 | 1.38 | 2.0 |
| USDJPY | 161.6232 | 0.72 | 0.89 | 0.8 | 1.42 | 0.9 | 0.78 | 0.89 | 3.3 |
| EURGBP | 0.8374 | 0.98 | 1.01 | 1.55 | 1.99 | 1.55 | 1.13 | 1.55 | 4.2 |
| EURCHF | 0.9277 | 1.31 | 1.08 | 1.51 | 2.09 | 2.45 | 1.3 | 1.51 | 2.4 |
| EURJPY | 173.05 | 0.83 | 1.17 | 1.1 | 1.34 | 1.58 | 0.98 | 1.17 | 3.1 |
| EURAUD | 1.6517 | 1.14 | 1.14 | 1.09 | 2.01 | 1.91 | 1.13 | 1.14 | 3.2 |
| USDNOK | 9.95 | 4.4 | 6.49 | 5.89 | 6.7 | 5.15 | 5.29 | 6.49 | 4.9 |
| EURNOK | 10.6535 | 5.62 | 6.02 | 5.46 | 5.75 | 4.56 | 5.68 | 6.02 | 6.0 |
| USDSEK | 10.5039 | 3.59 | 6.75 | 6.15 | 6.45 | 5.28 | 5.02 | 6.75 | 2.1 |
| EURSEK | 11.2465 | 4.57 | 6.61 | 6.05 | 5.84 | 4.76 | 5.45 | 6.61 | 3.1 |
| USDSGD | 1.3014 | 1.35 | 4.23 | 4.3 |  |  | 2.81 | 4.3 |  |
| USDMXN | 19.9775 | 2.13 | 4.52 | 3.87 | 4.16 | 7.14 | 3.16 | 4.52 | 1.5 |
| USDTRY | 51.4381 | 1.68 | 3.83 | 3.15 | 63.21 | 13.58 | 2.59 | 3.83 | 2.1 |
| USDZAR | 17.7283 | 5.2 | 5.49 | 4.85 | 9.96 |  | 5.19 | 5.49 |  |
| EURHUF | 365.4 |  | 11.24 | 10.86 | 10.86 | 11.61 | 11.05 | 11.24 | 3.0 |
| EURPLN | 4.4253 | 5.44 | 7.16 | 6.73 | 6.14 | 9.69 | 6.2 | 7.16 | 2.4 |
| EURCZK | 24.491 |  |  |  | 11.75 | 14.96 | 13.35 | 14.96 | 2.1 |
| USDHUF | 341.2721 | 3.48 | 11.98 | 11.57 | 14.48 | 12.53 | 7.63 | 11.98 | 2.4 |
| USDPLN | 4.1331 | 4.52 | 9.82 | 9.36 | 6.99 | 10.61 | 7.06 | 9.82 | 1.7 |
| USDCZK | 22.8738 |  |  |  | 17.23 | 14.94 | 16.09 | 17.23 | 1.8 |

EURCZK and USDCZK: the middle is the mean of IG (2021) and XTB (2021). IC lists no EURCZK, and the CZK "pip" of both 2026 tables is ambiguous, so neither is used. These two are old figures.

## Metals, oil, indices

| name | price | IC (average, spread only) | IG (dealing spread, minimum) | future (1 tick + fees) | **middle** | **upper** | thin factor |
|---|---|---|---|---|---|---|---|
| XAUUSD | 3821.0 | 0.42 | 0.79 | 0.76 | 0.76 | 0.79 | 1.65 |
| XAGUSD | 47.4 | 6.62 | 4.22 | 1.69 | 4.22 | 6.62 |  |
| WTIUSD | 86.9 | 3.91 | 3.22 | 3.45 | 3.45 | 3.91 |  |
| BCOUSD | 95.3 | 3.57 | 2.94 |  | 3.25 | 3.57 |  |
| SPXUSD | 7349 | 0.67 | 0.54 | 0.75 | 0.67 | 0.75 | 2.6 |
| NSXUSD | 27898 | 0.65 | 0.36 | 0.36 | 0.36 | 0.65 | 3.5 |
| GRXEUR | 25465 | 0.53 | 0.47 |  | 0.5 | 0.53 | 4.2 |
| FRXEUR | 8154 | 0.92 | 1.23 |  | 1.07 | 1.23 | 4.0 |
| ETXEUR | 6121 | 2.88 | 2.45 |  | 2.66 | 2.88 | 2.0 |
| UKXGBP | 10753 | 1.98 | 0.93 |  | 1.46 | 1.98 | 4.0 |
| JPXJPY | 60482 | 1.46 | 1.16 |  | 1.31 | 1.46 | 3.2 |
| HKXHKD | 22007 | 3.71 | 2.27 |  | 2.99 | 3.71 | 6.0 |
| AUXAUD | 8788 | 1.39 | 1.14 |  | 1.26 | 1.39 | 3.5 |

The index names are HistData's: SPXUSD S&P 500, NSXUSD Nasdaq-100, GRXEUR DAX, FRXEUR CAC 40, ETXEUR Euro Stoxx 50, UKXGBP FTSE 100, JPXJPY Nikkei 225, HKXHKD Hang Seng, AUXAUD ASX 200.

Futures column (1 tick of spread assumed, not measured; round-turn fees): MES 1.5 USD, MNQ 1.5, M6E/M6A/M6B 1.0, MGC 1.9, MCL 2.0, SIL 3 (SIL fee assumed). The 1 tick rests on a search summary ("often one tick", MES and MNQ only) and is an assumption elsewhere.

| future | contract value, USD | round trip bp |
|---|---|---|
| MES (S&P 500) | 36,700 | 0.75 |
| MNQ (Nasdaq-100) | 55,800 | 0.36 |
| MGC (gold, 10 oz) | 38,200 | 0.76 |
| SIL (silver, 1,000 oz) | 47,400 | 1.7 (weak) |
| MCL (WTI, 100 bbl) | 8,700 | 3.5 |
| M6E (EUR) | 13,400 | 1.7 |
| M6B (GBP) | 8,000 | 2.0 |
| M6A (AUD) | 6,500 | 3.1 |
| Micro-DAX | 27,300 | about 0.4 of spread; no fee found, not in the CSV |
| Micro Euro Stoxx 50 (tick 0.5) | 6,500 | about 0.8 of spread; no fee found, not in the CSV |

Micro currency futures cost about twice a raw-spread spot account. With 25,000 and fully paid positions, MES, MNQ, MGC, SIL and Micro-DAX are each larger than the whole account. Only a CFD or spot account can size these. Mini Nikkei and micro JPY/CHF/CAD futures: not found, left out.

## Method

- Price levels: ECB reference rates of 21 December 2026 and index closes of 18/21 December 2026 from the store; gold 3,821, silver 47.4 USD/oz, WTI 86.9, Brent 95.3 USD/bbl (World Bank, November 2026 average).
- bp = spread in price units / price x 10,000. Pip 0.0001; 0.01 for JPY and HUF pairs. This reading of the houses' pips is mine; HUF agrees with XTB's price units.
- Commission, currencies and metals, raw accounts: 7 USD a round trip per lot (IC MetaTrader 3.5 a side; Pepperstone 3.5 a side). In bp: 0.7 / (USD value of one unit of the first currency). IC's cTrader charge would be a flat 0.6 bp. Fusion Markets charges 4.50 a lot (page), but its spread table did not load, so it is in no figure.
- Currencies, middle: mean of the two houses, where a house is the mean of its accounts. Upper: the dearest account. EURHUF has one house (Pepperstone); IG 2021 (11.6) and XTB 2021 (10.9) agree with it.
- Metals, oil, indices, middle: median of IC, IG and the future where there is one. Upper: the dearest. IG figures are minimum dealing spreads, so they lean cheap.
- No slippage, no market impact, no tax, no currency conversion of profit (IG: 0.5 % on the converted sum).

## Thin hours

- Currencies, the CSV's factor: derived from IG's two averages of the 12 weeks to 8 January 2021 (all hours Mon 00:00 to Fri 22:00, and 00:00-21:00 GMT). Factor = spread in the remaining 13 hours a week, mostly 21:00-24:00, over the 00-21 average: (all x 118 - day x 105) / 13 / day. It is my arithmetic, not a figure of the house. EURUSD 3.0, EURNOK 6.0. USDSGD and USDZAR: not in the table, empty.
- A second view, by search summary only (fxstreet.com, late 2026): EURUSD and USDJPY about four times wider at 17:00-18:00 New York (2.6-2.7 pips against 0.6-0.7).
- Indices: IG's spread by time of day (today's page). Factor = spread at 21:00-23:00 London over the main-hours spread. Asian night (00:15-07:00 London) for European indices: DAX 4 against 1.2, CAC 3 against 1, FTSE 3 against 1, Euro Stoxx 2 against 1.5.
- Gold 1.65 at the rollover: search summary only (an mql5.com blog, one-minute bars), weak. Silver, oil: nothing found.
- Sunday opening: nothing measured found for any instrument. IG's weekend products quote 6 points on EURUSD against 0.6, which is another product.
- A rule that trades at 21:00-23:00 London should take middle x factor.

## Holding overnight

| what | house figure | source, word |
|---|---|---|
| currencies | IG: admin fee 0.8 % a year on the tom-next rate ("no more than 0.0022 % a day") | IG charges page and forex product page |
| currencies | Saxo Classic: tom-next mark-up +/-0.75 %, plus 0.30 for MXN, TRY, ZAR; further +/-2.00 % on unrealised profit or loss only | Saxo page |
| indices, cash CFD | IG 2.5 % (mini contracts 3 %); Pepperstone 2.5 %; Saxo Classic 3.5 % | pages |
| spot metals, oil | IG 2.5 % a year plus or minus the futures basis | IG charges page |
| futures CFD | no nightly charge, the cost is in a wider spread (IG gold 0.6 against 0.3, S&P and DAX wider) | IG pages |

A short in an index receives the money-market rate and pays the mark-up. The mark-up is paid in both directions. Three nights are charged on Wednesday. The mark-ups inside the raw accounts' swap points (IC, Pepperstone) are not published on the pages read; for exotic pairs the tom-next itself can be much wider than the mark-up.

Futures instead: no nightly charge, four rolls a year (gold about 6, oil 12), each about one round trip: equity and currency micros 0.03 to 0.07 % a year, MCL about 0.4 %. The price of money is inside the futures price: for the E-mini S&P, CME gave the June 2026 roll as 81 bp over 3-month SOFR (38 a year before). That is a search summary (cmegroup.com is closed) of one rich quarter.

## 2011 to 2021 against today

- XTB Standard, fourth quarter 2021 (its own "average executed spread", up to 1 lot), is in the table. Against Pepperstone Standard 2026: exotics about the same (EURNOK 5.8 then, 5.5 now; EURHUF 10.9, 10.9), majors dearer at XTB then (EURUSD 0.9 against 1.0, but USDCAD 1.6 against 0.8, EURGBP 2.0 against 1.6). Two different houses, so no clean trend. XTB Pro, same quarter: EURUSD 0.38 before commission.
- Indices and gold, XTB Q4 2021: S&P 0.51 points, Nasdaq 1.06, DAX 1.13, CAC 1.19, Euro Stoxx 1.71, FTSE 1.54, Nikkei 13.3, Hang Seng 16.8, ASX 4.6, gold 0.33, WTI 0.033. Most index levels were lower then (S&P about 4,600, not 7,349), so a point was more bp then; Hang Seng was about level or higher.
- Lira: Q4 2021 was a crisis quarter (63 bp at XTB). IG January 2021: 14 bp. Any back test in TRY with today's 2.6 bp is far too cheap.
- Store check (`ef_fx_minutes`, "Ticks beside it"): HistData USDJPY spread 2.0-3.6 until 2013, 0.2-0.5 from 2014, a change of that house's quoting, not of the market.
- 2011 to 2020: no paper with spreads by pair and year was readable (the promising ones sit on closed sites or were not found). For early years assume more than the upper value; I can not say how much.

## Sources, all read 1 January 2027

| source | URL | page or summary | house's word |
|---|---|---|---|
| IC | https://www.ic.com/en/trading-pricing/spreads , /en/trading-markets/indices , /en/trading-markets/commodities | page | "MIN", "AVG" ("typical"); no period stated |
| Pepperstone FX, indices | https://pepperstone.com/en/markets/forex/pairs-and-spreads , /en/markets/indices/index-fees | page | "min", "average", 1-31 August 2026, all sessions incl. rollover |
| IG charges | https://www.ig.com/ie/about-us/charges/cfd | page | "minimum"; FX "average" to 8 January 2021 |
| IG forex | https://www.ig.com/uk/help-and-support/articles/681874-forex-cfd-product-details | page, dated 8 September 2026; averages are of 2021 | "minimum", "average" |
| IG indices | https://www.ig.com/en/help-and-support/articles/691241-what-are-ig-s-indices-cfd-product-details (dated 24 November 2026); https://www.ig.com/ie/markets/indices/indices-spread-bet-product-details | page | "dealing spread" by hours |
| IG commodities | https://www.ig.com/uk/help-and-support/articles/681833-commodities-spread-bet-product-details | page | "spread" |
| Saxo | https://www.home.saxo/rates-and-conditions/forex/spreads-and-commissions , /cfds/spreads-and-commissions | page; spread tables did not load | mark-ups only used |
| XTB | https://de.xtb.com/hubfs/Informationen-zum-durchschnittlich-ausgefuehrten-Spread-bei-XTB_4Q2021.pdf | page (PDF) | "average executed spread" |
| Fusion Markets | https://fusionmarkets.com/Trading/Zero-Trading-Account | page | commission "2.25 per side" |
| NinjaTrader | https://ninjatrader.com/pricing/ | page | micro 0.39 a side plus exchange and NFA fees |
| Eurex | https://www.eurex.com/ex-en/markets/idx/micro-product-suite | page | minimum price change 0.5 (FSXE), 1 (FDXS) |
| micro fee totals, tick sizes | Topstep help, AMP contract specifications | search summary | "round turn" |
| futures roll | cmegroup.com roll reports | search summary | |
| thin hours | fxstreet.com, mql5.com | search summary | |

## What is missing or weak

- Only robots.txt was read first at each site; the houses' terms of use were not read.
- Two retail CFD houses carry the currencies; a bank account (Saxo, its table did not load) costs more. A private account in the EU gets the EU entity, whose table can differ.
- IC's averages look very tight (EURUSD 0.01 pips) and give no period.
- USDTRY, and USDHUF (IC 3.5 against Pepperstone 12) disagree strongly between houses. Take the upper value there.
- CZK pairs rest on 2021. Silver rests on three figures that lie far apart (1.7, 4.2, 6.6).
- Nothing found: Sunday opening; thin hours of silver, oil, USDSGD, USDZAR; Mini Nikkei; micro DAX and Stoxx fees.
- Sites that refused the robots.txt request (403 or bot check), nothing further asked of them, not yet in CLOSED_SITES.md: www.cmcmarkets.com, www.fxstreet.com, xtb.scdn5.secure.raxcdn.com, xas-new-cdn.xtb.com (the CDN of XTB; www.xtb.com and de.xtb.com answer).
