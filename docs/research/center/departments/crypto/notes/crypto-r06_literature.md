# crypto-r06: resting orders on perpetuals, what is measured (scout, 30 Dec 2026)

## Answer in five lines
1. Not found: any measurement of the all-in cost of resting 15 min to 4 h, then taking, against taking at once, on crypto perpetuals.
2. Perpetual evidence is live BTC orders over seconds: fills are common, and the filled ones are those that lose (about -0.8 bp at 5 s).
3. Elsewhere the saving from resting without a forecast ranges from nothing (CME ES, replay) to 1-2 bp (two Tokyo shares, 300 s); all replayed, not live.
4. Queue position moves markout and fill share a lot; "filled when touched" overstates fills; a slow order sits near the back.
5. Nothing found says a right forecast helps a resting order over hours; mechanics and evidence say it lowers fills. The fee gap (Binance 5 vs 2 bp) is all that is certain to be gained.

## Sources (all read as excerpts unless said otherwise)
| # | Source, market, years | How measured | Figures | URL |
|---|---|---|---|---|
| 1 | Albers, Cucuringu, Howison, Shestopaloff (2025), "The Market Maker's Dilemma", Binance BTCUSDT perpetual, 12-19 Feb 2024 (sections 1, 2, 4-7) | live minimum-size orders at the best price, cancelled when the price left it; markout = mid after fill against the limit price, before rebate | filled 127,051 of 232,897; all about -0.8 bp at 5 s (-0.3 net of 0.5 rebate); 1 s markout by place in queue, large near and small opposite queue: front tenth -0.058, 10-40% -0.586, 40-75% -0.743, back quarter -0.775 bp (front tenth, both queues large: -0.296); fill chance above 90% or as low as 30% by the two queue sizes | https://arxiv.org/abs/2502.18625 |
| 1b | same | same, subset with expected fill above 80%, then a model picking "reversals" (about 15% of orders) | base fill 0.88, -0.74 bp at 5 s; selection improves 0.1-0.2 bp, still negative (-0.32 at threshold 0.30) | same |
| 2 | Beason & Wahal (Sep 2020), "The Anatomy of Trading Algorithms", US shares, 2012-16, 961 institutions, USD 675 bn (mirror copy of the SSRN paper) | all child orders of broker algorithms; impact in mid moves signed with the order | passive limit orders filled 31% of 106.8 m (median time to fill 27.8 s, to cancel 45 s), passive pegged 19% of 28.5 m, aggressive 79/81%; 10 s after a passive fill -2.01 bp (limit), -1.45 (peg); unfilled passive limit orders: price +0.84 bp in their direction at 10 s; weighted parent cost 7.33 bp | https://smallake.kr/wp-content/uploads/2020/12/SSRN-id3497001.pdf |
| 3 | "Same Book, Different Fills" (2026), Tokyo shares 7911 and 1301, 2025, 18 test days, 1,080 windows each | replayed virtual orders, 300 s, parent 100-200 shares, both sides, rest at touch then cross the rest; cost against arrival mid | at once vs resting (queue front/random/back): 7911 2.40 vs 0.77/0.93/1.15 bp, filled passively 97.2/95.5/89.8%; 1301 10.01 vs 8.01/8.42/9.02 bp, filled 18.2/15.3/10.1% | https://arxiv.org/abs/2609.13597 |
| 4 | "Model-Free Passive Execution via Order-Level Shadowing" (2026), CME ES, calendar 2025, 9,592 windows | replay simulator, 100 contracts, no forecast, orders copy others' placements and are pulled with them (not a plain resting order) | against arrival mid: resting +0.0955, taking at matched pace +0.0952 ticks; resting at 5 ms delay +0.150; both beat one immediate crossing by about 0.42 ticks. Authors: the half-spread earned is given back to adverse selection | https://arxiv.org/abs/2609.18019 |
| 5 | DeLise (2024), "The Negative Drift of a Limit Order Fill", 10-year Treasury future | live at-the-touch test | P(fill given adverse move) 0.99; fill per 1 s otherwise 0.018; 521 fills, drift about -0.45 ticks; about a third never filled. Backtest: fill when any market order arrives 85%, live 60% | https://arxiv.org/abs/2407.16527 |
| 6 | Lalor & Swishchuk (v3), "Market Simulation under Adverse Selection", ES, NQ, CL, one day each, Apr 2024 | simulated resting orders; adverse = next quote move against | adverse fills: ES 767 of 941, NQ 1,269 of 1,929, CL 518 of 625 | https://arxiv.org/abs/2409.12721 |
| 7 | Lehalle & Mounjid (2016), AstraZeneca, Nasdaq OMX, 2013 | labelled trades by member type; theory | institutional brokers' resting orders fill while the price is falling (buys); fast traders cancel and re-insert; latency erodes the gain. No bp read | https://arxiv.org/abs/1610.00261 |
| 8 | Linnainmaa (2010), J. Finance, all Finnish individual investors (abstract) | trade records and simulation | private investors' poor post-trade and earnings-day returns come largely from their limit orders being picked off | https://econpapers.repec.org/RePEc:bla:jfinan:v:65:y:2010:i:4:p:1473-1506 |
| 9 | Harris & Hasbrouck (1996), JFQA, NYSE SuperDOT (search excerpt only) | order records, unfilled penalised | limit orders at or better than the quote did better than market orders; unconditional liquidity supply did not look profitable | https://www.cambridge.org/core/product/5DB9EB63B964E4F619ED90BF6B08B690 |
| 10 | Kaniel & Liu (2006), J. Business (abstract) | theory and NYSE test | informed traders may prefer limit orders, more the longer their information lasts | https://econpapers.repec.org/RePEc:ucp:jnlbus:v:79:y:2006:i:4:p:1867-1914 |
| 11 | Talos (vendor, 2023), its TWAP, crypto spot, futures, perps, Jan-Mar 2023, orders of 10-60 min | its own clients' orders | median maker share 88% (5-10% of volume), 69% (10-15%); claimed saving 2.6-9.7 bp from assumed fee gap 2-10 bp plus 1 bp spread a maker fill. Price drift of unfilled parts not in it: not a shortfall figure | https://talos.com/insights/evaluating-the-talos-twap-algorithm |
| 12 | hftbacktest documentation | queue models | default: place in queue advances only on trades at the price; probability models also on cancellations; calibrate on own live fills | https://hftbacktest.readthedocs.io/en/latest/order_fill.html |

## By question
- (a) Share filled by distance from the best price: not found for perpetuals. By time: only until the price leaves (1) or seconds (2). The desk's spot figure (88-93% in 30 min-2 h, trade-through) stands as the longer-horizon one.
- (b) Markout: perpetual -0.8 bp at 5 s (1); US shares -2.0 bp at 10 s (2). Minutes and an hour: no figure found.
- (c) Cost: rows 3, 4 (no forecast, replay); 9. Row 11 leaves out the missed orders. None on crypto perpetuals.
- (d) Queue: rows 1, 3, 12. Front to back costs about 0.7 bp of markout on BTC and 0.4-1.0 bp of shortfall on the Tokyo shares. "Traded through" drops the queue fills, which on 1 are the few that pay; "touched" counts too many (5: 85% against 60% live, with a market-order-arrival rule).
- (e) Forecast: no direct test found. (1): a price moving the order's way before the fill means no fill, so fill share and later return run opposite. (10) is the case for, when information lasts long; our fill window of hours is short against a day-ahead forecast, but whether that suffices is not measured anywhere read.
- (f) Following the price against leaving it: no controlled comparison found. (1) re-posted at the new best price. (2) pegged orders lost less after fills (-1.45 vs -2.01 bp) and filled less (19 vs 31%); different orders, not a fair test.

## The case against
- Professionals cancel; we would not. Historical fill odds of others' orders are under 2% where (1) finds 50% without cancelling (1, citing Lokin & Yu 2024): more than 95% of maker orders are cancelled. Who is left resting is who gets hit.
- Back of the queue (our place when joining a standing queue) has the worst markout (1).
- Even with maker rebate, plain and imbalance-based maker strategies on BTC lost: -0.43 to -0.49 bp a trade, net (1).
- The private-investor evidence (8) is the same mechanism costing money.
- Crashes: resting bids fill one after another (Bieganowski and coauthor, arXiv 2602.00776, flash crash of 10 Oct 2025; excerpt, simulated).
- Why a slow person would still be paid: not as a market maker. Only as someone who must trade anyway and pays 2 instead of 5 bp, if the adverse move plus missed orders costs less than 3 bp plus the half-spread. No source shows that for a trader with a forecast. At equal fees the desk's spot bars put resting 4.7-5.5 bp worse, more than the 3 bp fee gap (spot, not perpetuals; my inference, not tested).

## Fees (read 30 Dec 2026)
- Binance USDT-M, regular account: maker 0.02%, taker 0.05%; BNB payment 10% off (so 0.018/0.045), BNB must sit in the futures account. Official FAQ, last updated 1 May 2026; rates appear there in its examples. https://www.binance.com/en/support/faq/detail/360033544231 . The live fee table (https://www.binance.com/en/fee/futureFee) returned no rows.
- Bitget USDT-M, non-VIP: maker 0.02%, taker 0.06% (official FAQ dated 20 Aug 2026, "standard futures"). https://www.bitget.com/support/articles/12560603892734 . BGB discount: that FAQ gives it for spot only; a Bitget academy page (search summary) claims 20% on futures under the unified account. Unsettled; reckon without it.

## Not found or not opened
- Fill share by distance; markouts at minutes or an hour on perpetuals; shortfall of patient orders on perpetuals; a test with a true forecast; chase against rest.
- Moallemi & Yuan on queue value and Handa & Schwartz (1996): not opened, not read. Cont & Kukanov (arXiv 1210.1625): theory only, no figures used. Its point: the best split sends more at once as non-filling gets dearer.
- "Adverse Selection and Fill Timing" (arXiv 2612.12087, 2026, Nasdaq, simulated): seen, its toxic-fill shares use a half-spread yardstick and are not comparable.
- No page carried instructions aimed at the reader. No site refused.

## What would decide it (suggestion)
Own measurement on perpetual trade and best-quote data: queue ahead eaten by volume (bounds: trade-through and touch), markout of fills and drift of misses, split by the sign of our forecast, both sides. A few weeks of live smallest orders would beat any replay (1, 12).
