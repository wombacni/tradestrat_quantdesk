# cross_asset-r03, literature on share, metal, oil and currency perpetuals (scout, 29 December 2026)

1. Weekend price against the home open: carries information, but stocks move only about 0.6 of it (academic, 4,060 stock-weeks) and Sunday direction was right in 53% of cases for stocks. Too far for single stocks on average; nearly right for oil. No tested rule after costs.
2. Funding: longs pay on average, about 7 to 11% a year in big stock names, far more in memory chips; venues differ by 23% on average (Talos, excerpt). No study of persistence or of a hedged version after costs.
3. Forced closings: documented (SK Hynix 28 July: -18% in seconds, back in about 2 minutes; EWY ex-date). Three events read, no statistics. Operators repaid once and changed the oracle.
4. First days and pre-IPO: anecdotes only (Cerebras, SpaceX good forecasts; Anthropic/OpenAI far above last funding round). No sample of new listings. Nothing on first-day funding.
5. Two venues: gaps exist (funding, pre-IPO price 2.5%, SK Hynix receipt 20 to 44% premium that cannot be arbitraged). No after-cost study.
Who loses: retail takers, mostly through fees and forced exits (Hyperliquid, top ten contracts, mostly crypto). Costs: tight spreads, thin depth; weekend depth not known from an open source.
Proof that there is no high return: none either. The sample is under one year (stocks: about 40 weekends), one strong market, and no paper reports a net return of a rule.

Words: "read in full", "part", "abstract", "excerpt" = only a web search snippet, unchecked. "Mine" = my inference, not a source's claim. No returns computed.

## Sources

| Id | Author, date, title, URL | Read | Sample | Sells |
|---|---|---|---|---|
| WL | Wang, Liu, 30 Nov 2026, Price Discovery around Stock Market Reopenings, https://arxiv.org/abs/2611.41257 | part: text, main tables, appendix coverage (not every table) | 2 Feb to 23 Nov 2026, 421 US stocks, 22 venues, Hyperliquid NOT in it | nothing (university, draft) |
| FX | author at Nat. Chung Hsing Univ. (egpivo@gmail.com), 2026, Engineered Price Integration..., https://arxiv.org/abs/2612.34649 | part | 22 Dec 2025 to 30 Jul 2026; yen, euro, gold on trade.xyz | nothing |
| GP | Gupta, Polson, Sep 2026, Perpetual Futures for Stocks: The SpaceX Pre-IPO Market, https://arxiv.org/abs/2609.05433 | part | May to June 2026, one name | nothing (theory; prices from news sites) |
| DV | anonymous, 2026, Basis-Only Funding Is Not Dividend Fair, https://arxiv.org/abs/2610.22839 | part | five to seven ex-dates, May to June 2026 | nothing |
| NS | 2026, NEST: Stale-Robust Tokenized-Stock Measurement, https://arxiv.org/abs/2610.21491 | abstract and lines | Jul 2025 to Jun 2026, MSTR token on Gate | nothing |
| OR | 2026, When Cross-Venue Agreement Is Not Price Discovery, https://arxiv.org/abs/2608.09188 | abstract | Apr to Jun 2026, four stocks | nothing |
| JM | Jia, Moallemi, Wang, Zeng, AFT 2026, Who Loses and Why? https://drops.dagstuhl.de/storage/00lipics/lipics-vol395-aft2026/LIPIcs.AFT.2026.36/LIPIcs.AFT.2026.36.pdf | in full (3-page abstract; full paper is on SSRN, closed) | 27 Mar 2025 to 30 Jun 2026, Hyperliquid top ten contracts | university; funded by Input Output Global |
| HPC | Hyperliquid Policy Center, Aug 2026, Perpetual futures as complements to dated futures, https://hyperliquidpolicy.org/whitepaperfuturesascomplements/hpc_research_-_perpetual_futures_as_complements_to_dated_futures__final_.pdf | part (text extract, weekend sections) | 19 oil weekends from Jan 2026 | lobby group for Hyperliquid |
| AK | GitHub user AK20061, 2026, weekend hedging, https://github.com/AK20061/Hyperliquid-weekend-hedging/blob/main/README.md | README, part | about 24 weekends, five commodities | nothing; student-type project, code shown |
| GA | Albiez (FHNW), 2026, When Wall Street Sleeps, https://github.com/grzresearch/Price-Discovery-in-24-7-Equity-Perpetuals/blob/main/README.md | README only; paper (PDF) not opened | 15 Dec 2025 to 23 Oct 2026 | nothing |
| OX1 | 0xArchive, late Nov 2026, Sunday prices on stock perps..., https://0xarchive.io/resources/research/weekend-stock-perps-monday-open | in full | 12 weekends 28 Aug to 20 Nov 2026, Hyperliquid and Lighter | market data |
| OX2 | 0xArchive, funding Hyperliquid vs Lighter; who takes HIP-3 volume; market makers; December ETF dividends (same site, /resources/research/...) | parts | dates below | market data |
| TA1 | Duschang (Talos), 1 Dec 2026, While Wall Street Sleeps, https://www.talos.com/insights/while-wall-street-sleeps-overnight-returns-in-equity-perps | in full | 20 Feb to 10 Nov 2026, 34 Hyperliquid stock perps | trading software and data |
| TA2 | Talos, 2026, The perpification of pre-IPOs; Pre-IPO price discovery (SOTN 367); https://www.talos.com/insights/the-perpification-of-pre-ipos and /state-of-the-network-367 | part | May and Sep 2026 | same |
| NX | Nexus Mutual, 3 Aug 2026, xyz:SKHYNIX flash crash, https://nexusmutual.io/blog/xyz-skhynix-flash-crash-on-hyperliquid-incident-report | in full | one event | insurance cover (shows its cover would have paid) |
| PY | Pyth, 2026: where-hyperliquid-and-pyth-line-up; october-rwa-perp-report-the-market-after-the-bell; a silver case study; https://www.pyth.network/blog/ | parts | Oct 2026; 30 Jan 2026 | oracle prices to these markets |
| DMU | Dao, McGroarty, Urquhart, 2016, Weekend overreaction in spot FX, https://ideas.repec.org/a/eee/mulfin/v37-38y2016ip158-167.html | abstract | 17 currencies | nothing (peer reviewed) |
| BS | Rahman (Block Scholes), 29 Jun 2026, How on-chain markets have priced recent IPOs, https://www.blockscholes.com/institutional-research/how-on-chain-markets-have-priced-recent-ipos | excerpt (rest behind sign-in) | 2026 | data, research |

## 1. Weekend or night price against the home open

For information:
- WL: 1 percentage point of weekend perpetual return (Fri 20:00 to Sun 19:55 New York) goes with 0.59 points of stock return to the Monday 09:30 open (stock and date fixed effects, controls; 4,060 stock-weeks, 319 stocks). Correlation 0.39 with the open, 0.67 with the price 5 minutes into the Blue Ocean night session. SD of weekend perp return 1.27%, of the opening return 3.07%.
- WL: the effect lasts. Coefficient at the open 0.48, at that day's close 0.62, next day's close 0.72 (3,949 stock-weeks); after the open itself nothing predictable. Fades at days 3 to 5 (0.34, 0.21).
- HPC (advocate): oil, 19 clean weekends, slope 1.07, correlation 0.94, nearer than the stale Friday price in 74%.
- AK: WTI slope on the Monday open 0.77, R2 0.94; Brent 0.65, 0.83; gold 0.77, 0.62. Hedging removed 80 to 88% of the oil gap variance out of sample.
- FX: gold, euro weekend moves "mostly" share the sign of the reopening gap over 13 to 17 weekends; euro nearer than Friday in 13 of 14. Median reopening gap: yen 6.5, euro 23.6, gold 31.8 bp.
- Messari/Blockworks (Devens, 2026; its site is closed; excerpt only): 614 market-weekends to July 2026, fitted 0.83, direction 95% when the weekend move exceeded 100 bp; an earlier six-weekend oil-crisis study 0.82, R2 0.79. Another excerpt from the same house gives slope 1.39, R2 0.77.
- Binance Research via news.bitcoin.com (excerpt; sells the contract): gold weekend move correlates 0.80 with Monday's futures gap, direction 89%.

Against:
- OX1: US stocks and ETFs, Sunday 18:00: direction right in 52.6% (six of 12 weekends); nearer the open than Friday's close in 49.0%. By Monday 09:30 86% right. Without the 23 November weekend 47.9%. CME metals and energy 65.7%, FX 82.0%. Median miss 1.42% Hyperliquid, 1.22% Lighter.
- AK: silver (slope -0.2, R2 0.12) and platinum (R2 0.01) carry nothing; oil informative mostly on big weekends (R2 0.12 Brent, 0.35 WTI on quiet ones). Its author: the direction is right but the futures already open there, so nothing to trade.
- WL: once the stock trades at night the perpetual adds almost nothing (incremental R2 from 7.12 to 0.07 points). The information is in the stock within minutes.
- FX: yen nearer than Friday in only 4 of 13 weekends.
- NS: token fits of weekend gaps are partly mechanical (shared price history). MSTR: R2 0.92 alone, the token's own share after Bitcoin and pre-market 15.7%.
- OR: agreement between venues is not evidence when their mark rules refer to each other.
- Excerpts, unchecked: CryptoSlate citing Bitquery, 121 tokenised stocks, 17 weekends, 54% direction against 55% for "always up"; MarsBit (via HTX, closed): pre-open not clearly better than Friday; Blockworks, equity-only 191 weekend observations, nearer 50.7%.

Size before costs, mine, not reported by anyone: if stocks open at 0.59 of the weekend move, a position against the perpetual at Sunday evening, held to the open, faces about 0.4 of the move in expectation, about 0.5% for a one-SD weekend. Cautions: the slope has date fixed effects (it is relative between stocks, not the market's move); it averages prices over venues nobody can trade at once; noise in thin books lowers the slope, and is earned only if those prices were fillable; the exit needs the perpetual to sit on the stock at 09:30; funding and the right tail (23 November, Nvidia +31%) come on top. The mean opening return (0.48%) exceeded the mean weekend perp return (0.32%) in this rising sample, against a blind short. WL also: the first night print reflects 0.49 per point, the end of that minute 0.61 (buying stock at night earns at most that small remainder).

Older cousins: DMU (peer reviewed, pre-2016 spot FX) large Friday-to-Monday gaps tend to reverse during the week, "robust to transaction costs" per abstract; not replicated by anything read here. Overnight US share venues (excerpts): mostly retail, spreads about 3 times daytime, price moves mostly do not reverse (Eaton et al.). Bitcoin CME gap: blogs only, one finds 70% filled within 5 days and -0.60% a trade after 0.1% cost; the gap itself ended when CME went 24/7 (May/June 2026). IG weekend markets, PAXG weekends: nothing found.

Day against night (not a price-rightness test): TA1, equal-weight basket of 34 stock perps, 20 Feb to 10 Nov 2026, before funding and slippage: held only outside US hours +9%, only in hours +5%, always +14%. Funding about 5% for the night leg against 1.5% for the day leg: the difference is gone. Semiconductors at night +20% with about 5.2% funding. One period, one bull sector, choice of sector after the fact.

## 2. Funding

- Longs pay on average: DV, 13 names on Hyperliquid, mean funding positive, but every name has stretches below the share. TA1: Feb to Nov, sector baskets paid 4.4 to 5.3% in night hours plus about 1.5% in day hours, about 9% a year (mine, from 0.72 years).
- Level: excerpt (Longbridge/Buildix, citing Talos): top ten stock perps about 11% a year in 2026 against 3% for crypto; without SK Hynix about 8%; SK Hynix, Micron, SanDisk drove much of it. Excerpt (analyst): SK Hynix about 39% a year since February. Excerpt (CryptoSlate, 18 Nov): NVDA longs paid over 30 days 0.58% Binance, 0.69% trade.xyz (7 to 8% a year). Excerpt: NVDA on Hyperliquid +3% a year over the week to 26 Dec (thus falling or noisy).
- Venue rule (excerpt): Binance stock contracts have zero interest part, cap 2% per 8 hours; Hyperliquid pays hourly and trade.xyz applies a multiplier (value not confirmed, its docs are closed).
- Between venues: Talos 17 Nov (excerpt; original not found): same stock across venues differs by 23% a year on average in the ten largest, 12% in crypto. OX2 (mostly crypto, 96 shared, 27 Aug to 24 Nov): Hyperliquid 6.8%, Lighter 6.7% a year, correlation 0.96, but 24% of asset-days differ by more than 10%.
- Negative: excerpt, SK Hynix -580% annualised on 17 June then +62% after a squeeze (one post, arx.trade). OX2: EWY before its 11.5% dividend, shorts paid up to 0.31% an HOUR (5.7% Friday to Tuesday); the hedged short still made 5.4% before fees and tax. A crowded short can cost more than the event.
- Dividends: trade.xyz pays none; the price just drops, shorts gain it (OX2). Binance books a funding credit to longs (DV). Long on one and short on the other carries the dividend: 6 to 22 bp per event in DV, few events.
- Against a carry rule: no source measures how long a high rate lasts after it is seen, or nets fees. Both funding and price gap can move against the short (GP: the peg is held only by capped funding and a basis trade that is not free). Crypto carry has shrunk in the desk's own tests.

## 3. Forced closings

- NX, SK Hynix, 28 July 2026, 08:00 Korean pre-market: one share printed 30% down entered the oracle; 960 long accounts, $57.4m closed, about $17.3m lost, about 100 profitable shorts force-closed ($10.8m); low $927 from $1,131; back within about two minutes. A resting bid far below would have been filled. The deployer repaid liquidated longs ("one-time"), removed the pre-market feed, added tighter gap rule. On 6 Aug a similar print was not followed. So the event type was fixed for this market; repeats elsewhere unknown.
- OX2, EWY, 14 Dec: -8.3% in ten minutes on Monday evening when the night feed returned ex-dividend; not a mispricing.
- PY silver case (30 Jan 2026, a Friday with COMEX open): silver about -30% (another excerpt 12%, sources disagree), depth within 5 bp about $230k on Hyperliquid against $13m on COMEX, about 1% of Hyperliquid trades more than 50 bp from mid.
- Price limits: on closed days trade.xyz holds the mark within about 1/max leverage of the last outside price (5% at 20x, 2% S&P at 50x), with re-anchoring steps (PY, OX2). A limit blocks trading at the fair price and can bind for hours.
- JM: liquidations trade at about 20 times the normal half-spread, with adverse later moves; the paper does not say a liquidity provider earns it net. Front-end users are 96% of forced volume.
- Against: an auto-deleveraging can close your winning side at the worst moment; the operator decides about refunds and oracle. No count of such events for shares was found.

## 4. First days, companies not yet listed

- TA2 (SOTN 367): Cerebras, perpetual from about 1 May, IPO priced $185, Nasdaq opened $350; perpetual in the hour before $354.5 (+1.3%). Spread median 1.04% on day one, 0.26% before the IPO, 0.07% after. One case.
- GP: SpaceX perpetual high above $220 in May, near $180 before; IPO $135, first close $160.95, about $185 on 18 June. The level near $180 was close; a buyer at the May high lost. One case, secondary prices.
- Premium: Anthropic perps about 100% above the last funding round (CoinGecko, 1 Sep, excerpt), OpenAI 42%; CXMT listed 526% above its IPO price (crypto.news, excerpt). No settlement to fix the level before a listing; TA2 shows 2.5% between venues and funding differing from none to hourly.
- Ordinary new contracts (first days of TSLAUSDT and the like): nothing found.

## 5. Same thing twice

- Funding spread 23% (above) and OX2: Sunday prices on Hyperliquid and Lighter close (NVDA 134.38 vs 134.58; nearer 213 vs 216 times). Price gaps between big venues small; the spread is in funding.
- SK Hynix share against receipt: premium averaged 30.7% July, 35.7% Aug, 40% Sep, 43.6% Oct, 43.8% Nov (Korea Times, 27 Dec, citing KCMI; excerpt); conversion into the receipt needs approval, so it can stay or widen. A pair on the two contracts pays two fundings and has no force to close it.
- Arbitrage after fees: nothing found with figures.

## Who trades, who loses, costs

- JM (mostly crypto): front-end (mostly retail) lose $1.11bn, market makers gain $208m, algorithm takers about flat; fees $725m of the loss, forced exits $226m net. Taker execution cost 2.43 bp retail, 0.70 makers.
- OX2: trade.xyz 97.5% of $255.5bn HIP-3 volume (28 Aug to 25 Nov). NVDA perp on 12 Nov: one wallet held 29 to 47% of resting size near the price; 12 wallets made half the volume. Few makers, who can leave.
- FX: gold 19,000 trades a day and 1,264 addresses; yen and euro about 150 addresses, 30% of five-minute bins empty. Weekend gold median deviation from Friday's quote 33 bp (10th to 90th weekend percentile -21 to +65 bp); 27 Feb weekend +163 bp.
- TA1: $10k in chip perps at night costs 5 to 15 bp slippage on Hyperliquid; MU on Binance $250k under 10 bp. PY (Oct): 50% of US stock perp volume outside NYSE hours, weekends down; decentralised venues 14% in hours, 22% weekends. Excerpt: weekends only 5.3% of HIP-3 stock volume (Apr to mid Oct).
- Weekend book: a line on spread and depth stood here; struck by the lead, it came from a study whose home site is closed (see access slip).
- Fees: HIP-3 fees differ by deployer and "growth mode" cuts them by at least 90% for some markets (FX, citing Hyperliquid docs; gold on full schedule). Take the current schedule from the data step, not from here.

## Nothing found (searches made)

- Pan, Sul, Wang (2026): only cited second-hand (90% of earnings releases outside hours). Searched title and authors.
- Li (Gao), Yuan, Price Discovery When the Benchmark Is Closed (30 Sep 2026): SSRN only, closed. Ludhwani (2026): same.
- A published rule with net-of-cost returns for any of the five mechanisms: none, in about 25 searches (weekend fade, gap trade, stock perp funding arbitrage, listing day, two venues).
- Persistence of funding after it is seen; first days of new contracts; statistics of night or weekend flash moves; BIS or Federal Reserve notes on these contracts; IG weekend markets; PAXG weekends; gold weekend effect; the Talos 17 November original; Binance Research originals (closed).

## Access slips and new sites (for the lead)

- SLIP: 0xarchive.io/resources/research/price-discovery-in-hyperliquids-weekend-markets and its blog twin republish the Blockworks/Messari study, whose home sites are closed. I fetched both and read the study's weekend section before recognising it. Copies deleted. The figures marked "excerpt" above match what web search showed; only the weekend spread and depth line rests on that reading. The lead should decide whether to strike it.
- New sites, robots then terms: hyperliquidpolicy.org (robots open; /terms 404): read one PDF. 0xarchive.io (robots open, welcomes AI readers; terms bar no automated reading of pages): read. nexusmutual.io (robots open; no site terms found, only app terms, not opened): one article. drops.dagstuhl.de (robots bars /api and /metadata; article CC BY 4.0; no terms page sought): one PDF. defillama.com: terms bar robots "for any purpose": CLOSED, only robots and terms fetched. www.suomenpankki.fi: robots only.
- Text on pages: 0xarchive offers "copy agent prompt" buttons; nothing followed. No other page asked anything.
