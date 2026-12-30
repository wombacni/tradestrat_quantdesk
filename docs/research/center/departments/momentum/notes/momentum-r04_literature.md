# momentum-r04: the forced close trade of leveraged funds, push and next day (scout momentum, 30 December 2026)

No return computed. "My arithmetic" marks my own. Page numbers are PDF pages. Adds to `cross_asset-r01_forced_leverage.md` (not repeated).
Correction to it, section 3: Barbon et al. measure INDEX funds' orders split onto member stocks (2012-19), not single-share funds (none existed).

## 1. Sources
| Source (URL) | Read | Market, years |
|---|---|---|
| Tuzun 2013, FEDS 2013-48, federalreserve.gov/pubs/feds/2013/201348/201348pap.pdf | part: abstract, sec. on price reaction, Tables IV, VI | US stocks, index funds, 2006-2011 |
| Barbon, Beckmeyer, Buraschi, Moerke 2021, fmai.memberclicks.net/assets/docs/Derivatives2021/beckmeyer_etf_options.pdf | part: sec. 2-4, Tables 1, 6, 7, 8, 12, 14 | US stocks, index funds and options, 2012-2019 |
| Baltussen, Da, Lammers, Martens 2021 JFE, www3.nd.edu/~zda/intramom.pdf | part: intro, Tables 9, 11 | 60+ futures, 1974-2020 |
| Bogousslavsky, Muravyev, "Who trades at the close?", draft Dec 2020 (JFM 2023), aeaweb.org/conference/2021/preliminary/paper/H9T4hef7 | part: intro, sec. 3 | US closing auctions, 2010-2018 |
| Ivanov, Lenkey 2014, FEDS 2014-106 (JFM 2018), federalreserve.gov/econresdata/feds/2014/files/2014106pap.pdf | part: intro, data, Table IV | US equity index funds, 2006-2014 |
| Lenkey 2024, survey, Quant. Fin. Econ. 8(4), aimspress.com/aimspress-data/qfe/2024/4/PDF/QFE-08-04-031.pdf | part: sec. 1, 3 | reviews Cheng-Madhavan, Bai et al., Shum et al., Brogger |
| Zhao 2026, arXiv 2608.03703 v4 (28 Aug 2026) | part: intro, sec. 4.1-4.2, Tables 1, A4, A7, A14, app. A.1 | Korea 2026; US single-stock complexes |
| Murray, Sammon 2026, arXiv 2611.01392v2 (3 Nov 2026) | part: intro, sec. 1.1, 3, Table 5 | US leveraged funds, 2006 - Sep 2025 |
| Huang 2025, fmaconferences.org/Taipei/Papers/261.pdf | intro only | US single-share funds; volatility, nothing on the close |
| Luo, Han, Zhang 2026, SSRN (not opened) | search summary only | 453 US single-share funds, Jul 2022 - Jul 2026 |
| cxoadvisory.com on Shum et al. 2016 | excerpt (rest paywalled) | SPY funds, 2006-2011 |
| Refused (site ended): sec.gov DERA paper 2612 on single-stock ETFs; alphaarchitect.com (writes up Luo et al.) | not read | |
Cheng-Madhavan 2009, Bai-Bond-Hatch 2015, Shum et al. 2016 (journal) NOT opened: known here through Lenkey; L(L-1) rule also in Barbon sec. 2.3.

## 2. The push into the close
INDEX funds (price impact spread over member stocks)
- Tuzun, Table IV (p.33), 15:00-16:00 return in daily sigmas on forced flow / 20-day daily volume: large caps 4.32 (se 0.57, t 7.6, my division), mid 4.28 (0.36), small 0.86 (0.08), financials 3.09 (0.23). Author (p.17): a 1% index day = 6.9 bp large, 5.5 mid, 12.7 small. Large caps 4.76 in 2006-09, 3.78 in 2010-11. No fund flows netted.
- Barbon, Table 7 (p.27), 15:30-16:00: 44.4 bp per unit of (forced order / average last-half-hour volume), t 4.56; 47.6, t 4.94 with options. Unit "per 100%" is my reading of their scaling. One standard deviation: 1.75 bp small, 0.76 bp large stocks (sec. 4.6). Noise: last-half-hour return std 45.6 bp (summary table, p.51). Still there with rest-of-day move under 10 bp: coefficient 71, t 5.2 (Table 12), so not merely intraday momentum.
- Barbon, Table 8 (p.29), sort on forced order, 15:30 to close, long-short: 11.82% a year equal-weighted, 5.78% value-weighted, BEFORE costs, i.e. about 4.7 and 2.3 bp a day for two legs (my arithmetic). Sharpe 4.65 / 2.51.
- Baltussen, Table 9: last-30-minute momentum grows with leveraged-fund share of the market (coefficient x100 1.79, t 2.20, equity futures, 2006-2020). Small effect, marginal t.
- Bai et al. (via Lenkey p.12): 63 real-estate and financial stocks 2008-10, USD 1 mn forced = 12.9 bp late-day; Lenkey says biased (simultaneity, no flows).
SINGLE-SHARE funds
- No study found that measures the 15:30-16:00 push per share from US single-share funds' orders.
- Zhao v4 (sec. 4.1, p.22; Fig. 3): model quantity "loop gain" = price move caused by the mandated order on a 1% day, as a fraction of 1%: US single-share names 0.03-0.10 (about 3-10 bp per 1% day), MicroStrategy 0.22, Samsung 0.25, SK Hynix 0.51. Impact curve fitted on KOREAN data and carried to the US: weak for US sizes. No t-value for US.
- Zhao, Korea: the price overshoot is in place from the OPEN; no extra move in the closing window (p.24). Anticipators had moved it.

## 3. Close to next open and next day
- Tuzun, Table VI (p.35), next day to 15:00 on the flow: large -3.52 (se 1.08), mid -2.52 (0.68), financials -1.74 (0.43), small -0.35 (0.10). Against section 2: about 81%, 59%, 56%, 41% given back (my arithmetic).
- Barbon, Table 14 (p.41), close to 10:00: -46.0 (t -2.11), joint model -60.0 (t -2.69). Set against +44.4 / +47.6 that is all of it; the text says "a third" (p.39). The two do not fit; do not quote either alone. The close-to-10:00 std is 174 bp: four times the last half hour.
- Baltussen, Table 11 (p.17 of file): equity futures, next day -0.145 x last-30-minute return (t -1.70), two days -0.29 (t -3.16), three -0.28 (t -2.61). Not split by cause.
- Bogousslavsky-Muravyev (p.4, p.15-16): auction price minus 16:00 mid averages 8.1 bp (large 2.66, small 20.6); 85% gone by 9:45 next day (large 110%), one third to one half within 30 minutes after the close. Any auction flow, not leveraged funds. Average half spread 7.56 bp.
- Bai et al. (via Lenkey p.14): reversal 9:30-11:30, much smaller than the push.
- Zhao, Table 1 and A4: Korea treated pair gives back 68-80% of the first day's news reaction by next close (t about -2.7), 32-45% overnight; then reverses again for two days (oscillation); 82 observations. US single-share 2x names: next-day loading on the overnight index gap -0.07/-0.05/0.02, t under 0.4, n 5,168: NO reversal.

## 4. What separates "goes on" from "is given back"
- Size against liquidity: Zhao: reversal only above a loop gain far over US levels, and only on large-news days (above median shock). Korea only, one episode.
- News: Barbon Table 13 finds the OPTION-hedge push the same with and without news; no such split shown for the fund push. No measured news/no-news split of the next day found anywhere.
- Predictability: Brogger (via Lenkey p.18): larger and earlier-known flows move the price LESS per unit (liquidity comes).
- Crowding: no measurement found. Zhao's theory: anticipators enlarge the order, then sell into it.

## 5. Flows, swaps, anticipation
Creations and redemptions
- Ivanov-Lenkey, index funds: flows cut rebalancing "efficacy" by 51% (3x), 36% (-3x), 14-15% (2x, -2x), raise it 10% (-1x) (Table IV). Lenkey p.16: late-day return impact 55% smaller; creation orders usually in by 15:30, so known before the close.
- Murray-Sammon, Table 5: long leveraged-fund flows on LAGGED returns, standardised: 1-day -4.02 (t -14.9), 2024-25 -2.16 (t -5.9): buy after falls, sell after rises.
- Single-share (Luo et al., summary only): 5% fall of the share goes with +1 pp net creation, 5% rise with -0.4 pp. My arithmetic for a 2x fund, IF same-day (not verified): order 10% of assets, offset 2% after falls (a fifth), 0.8% after rises (under a tenth).
- Zhao p.21 and Table A7: Korea, creations not related to same-day return (0.003, se 0.016); they follow retail buying two days later. So no same-day offset there.
Who trades, where
- Murray-Sammon sec. 1.1: funds use total return swaps struck at the official close; the dealer hedges "using market-on-close orders, futures, or other instruments". Zhao A.1: US single-share funds are swap-based, with listed and FLEX options as overflow. Index funds: MOC orders by 15:50.
- How much dealers put into the auction, the day, or options: NOT MEASURED in anything read.
Anticipation and fading
- Tuzun large-cap coefficient fell 4.76 to 3.78; Barbon reports all 3-year windows 2012-19 significant (no fade); Brogger's VIX front-run faded (r01 note). Nothing on fading for single-share funds.
- Shum et al.: enter 14:30 on top-decile days, out at close: 66 bp a day gross against 60 bp for plain momentum on big days; not told apart, look-ahead in the day choice (Lenkey p.15-16). CXO: 0.60% a trade, 2006-11, mostly late 2008, before costs.

## 6. The case against
- Lenkey 2024 (author of the offset finding, so not neutral): late-day impact under 1 bp in Ivanov-Lenkey (significant only through 2.6 mn rows); older large figures ignore flows; no profitable rule around the rebalance shown after costs, by anyone.
- Murray-Sammon and Zhao both: US evidence shows modest impact, falling with predictability.
- US single-share names: no next-day reversal in Zhao's test (instrumented by index gap, not by the share's own move, so it says little about company news).
- Every push figure is a regression slope on a few bp against 45 bp (index-era stocks) of half-hour noise; single-share names (Tesla, MicroStrategy, Coinbase) are far noisier (from memory).
- Momentum into the close exists without any fund (option hedging, Barbon; Baltussen): a screen needs days with equal share move but small or no fund.
- Single-share sample: US funds since 2022; 63 closed in 2026 per a Morningstar figure seen only in a search summary. Fund sizes must be point in time.
- Costs: no source deducts them for stocks. Trade (A) needs an entry spread plus the auction; trade (B) holds overnight risk, about 4 times the half-hour std.

## 7. Size to expect (linear, gross, my arithmetic; index-fund slopes moved to single shares, NOT measured there)
| Forced order, share of closing volume | 1% | 5% | 10% |
|---|---|---|---|
| Barbon: 0.444 bp per 1% of LAST-HALF-HOUR volume, reading x% of closing as x% of it (upper side) | 0.4 bp | 2.2 bp | 4.4 bp |
| Tuzun, share sigma 2%: 4.32 x 200 bp x (x% x 0.075) | 0.6 bp | 3.2 bp | 6.5 bp |
| Tuzun, same at sigma 4% | 1.3 bp | 6.5 bp | 13 bp |
Auction = 7.5% of daily volume (Bogousslavsky-Muravyev, 2018; single names and today may differ). Square-root impact would make large orders smaller than linear.
Cross-check: an order of 10% of the whole DAY's volume (possible in MSTR-like names, not verified) gives by Tuzun at sigma 4%: 0.43 sigma = 173 bp, far beyond the fitted range; Zhao's 22 bp per 1% day for MicroStrategy is of the same order.
Next day: expect between a third and all of it back overnight (index funds, to 2019); for US single-share names no reversal shown.

## 8. The two trades
- (A) with the order, 15:40 to auction. Who pays: fund holders via the swap. Data: fund assets and shares (day t-1), share price to 15:40, 20-day closing volume. Up to daily on big-move days. Effect after publication: none measured for single shares; index slopes give a few bp. Objection: push may arrive before 15:40 (Zhao; Barbon starts at 15:30, so part is gone by 15:40).
- (B) against it, auction to next open/close. Who pays: the same holders, through the overshoot. Effect: VIX full (to 2017), index-fund stocks a third to all by 10:00 (2012-19), US single shares none shown. Objection: a few bp against 170+ bp overnight noise, and after news the move may go on.

## 9. Not found
Push or reversal per single share from US single-share funds' own orders with t-values; next-day split by news or crowding; share of dealer hedge in the auction; anything after costs; intraday timing of the order for single shares; Hong Kong results; fading since 2022.
