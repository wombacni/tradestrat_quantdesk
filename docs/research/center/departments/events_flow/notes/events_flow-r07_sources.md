# events_flow-r07: does a large push of the closing auction come back? (scout, 31 December 2026)

No return computed. "Mine" = my own arithmetic.

## In short
- On average the auction's step away from the quote comes back (85% by 9:45, about half within 20-40 minutes; 2010-18, before costs). But the step is tiny: mean 8 bp, mostly half the spread.
- Tail, the only figure found: top 1% of auctions by impact beyond the half spread (> 20 bp): about 66% back overnight (BM21). Nothing for pushes of 50/100/200 bp. Nothing by push size after 2018.
- Large pushes are rare: in large caps 99.9% of stock-days are within 31 bp. A limit 0.5-2% under 15:45 is mostly reached by the 15:45-16:00 slide, which BM find mostly informative (19% back).
- Judgement: no source supports a profit for this order; none tests it. The desk's own nearest test (P07 B, 2017-21) found about nothing.

## Sources and claims
**BM** = Bogousslavsky, Muravyev, 2020 draft "Who trades at the close?" (JFM 2023), https://www.aeaweb.org/conference/2021/preliminary/paper/H9T4hef7 . Read: text of sec. 3.1-3.4, Tables 2, 4, 6, 7, IA.1, IA.10. US common stocks (price > $5, cap > $100m), 2010-2018. All before costs.
- Deviation = auction price against 16:00 mid. Absolute, bp (T.4): mean 8.1 (smallest size fifth 20.6, largest 2.7). p95 26.8, p99 63, p99.9 195. Smallest fifth p95 61, p99 141, p99.9 357; largest p95 7.7, p99 13, p99.9 31.
- Text: 5% / 1% / 0.1% of stock-days beyond 0.26% / 0.63% / 1.95%. So beyond 50 bp is between 1% and 5% of stock-days; beyond 100 bp between 0.1% and 1% (mine, read off the percentiles). Both signs together.
- Mostly the spread: mean half spread 7.56 bp, price impact beyond it 0.55 bp; impact p99 20 bp, p99.9 74 (T.IA.1).
- Reversal slope on next 9:45 mid (T.6): all -0.845 (se 0.028), large -1.096 (0.094), small -0.849 (0.020); with auction price adjusted by half spread -0.91 / -0.97 / -0.98. Linear, pooled; NOT split by size of the push, both signs together.
- After hours, largest fifth only (T.7): -0.51 by 16:20, -0.47 by 16:30, -0.43 by 16:40. So about half is gone before anyone can trade next morning.
- By contrast the 15:55-16:00 mid move comes back only 19% (T.6): the pre-close slide itself is mostly information.
- Forced days (volume, not reversal): aggregate (cap-weighted signed) deviation 0.93 bp on average, +27% first of month and option expiry, +60% month end, +159% Russell rebalance (sec. 3.2). No reversal by day type.
- NYSE deviations exceed Nasdaq's; for large stocks the NYSE excess is over a third of the average deviation, with no extra price discovery (sec. 3.4; authors point at D-orders).
- Not in the paper: reversal by size of deviation, by sign, by published imbalance, by year, on index days.
**BM21** = same authors, draft of 2 June 2021, author-type page https://static1.squarespace.com/static/6310c0b9bb63a25599f4418c/t/634ffc92f81e226b2c30654f/1666186387645/who-trades-at-the-close_June2021.pdf . Read: reversal section, S&P 500 change section. Same data.
- THE TAIL (only figure found): top 1% of auctions by price impact beyond the half spread (> 19.70 bp): about 66% of the price impact reverses overnight (their T.7, last column). Both signs, 2010-18, before costs.
- S&P 500 adds and deletes (207 events): absolute deviation about 21 bp against about 3 bp before; not unusual once auction volume is controlled for (T.9). No reversal reported for those days.
- Small stocks, NYSE: reversal lower than Nasdaq but over 60% (bounce-adjusted).
**HM** = Hu, Murphy, "Vestigial Tails? Floor brokers at the close", 7 Apr 2021 draft (Management Science later), https://portal.northernfinanceassociation.org/viewp.php?n=2240034748 . Read: excerpts (intro, T.6 text). S&P 500, May 2011 - Oct 2018. Before costs.
- Next opening auction takes back 0.27 bp per 1 bp of closing dislocation on Nasdaq, 0.66 on NYSE (T.6). Lower than BM's (other stocks, other benchmark).
- Triple-witching and month-end auctions: NYSE indicative prices lose accuracy (about 41% less accurate from the witching-driven volume); a quality measure, not a reversal size.
**Bender, Clapham, Schwemmlein** (EFMA 2023), https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2023-UK/papers/EFMA%202023_stage-4455_question-Full%20Paper_id-228.pdf . Read: excerpts. Three European markets: 23% of the closing auction return reversed overnight. Their citation of Jegadeesh-Wu 2022 (JFE, not opened): 21% NYSE / 43% Nasdaq overnight, 61% / 85% over the following days.
**Dimensional**, "Index reconstitution costs continue to add up" (fund firm; sells its own method), https://www.dimensional.com/us-en/insights/index-reconstitution-costs-continue-to-add-up-for-index-strategies . Read: page via summarising tool. 10 S&P, Russell, CRSP indices, 2019-2023, against non-rebalanced stocks, before costs, no counts.
**Pegoraro, Sammon, Shim**, draft 1 Aug 2026, https://www.financetheory.org/storage/pdf/papers/events/35th-meeting-at-carnegie-mellon-university-fall-2026/F26.S.Pegoraro.pdf . Read: excerpts of text.
**Vidovich, Zerjal**, "End-of-day reversal after 2019", 6 Nov 2026, https://arxiv.org/pdf/2611.09286 . Read: abstract, sec. 4.5. Independent authors, design drafted by an AI model, not reviewed. S&P 500 less about 80 heavy names.
**GitHub jaimecrz3**, https://github.com/jaimecrz3/closing-auction-price-pressure (README only): 15 stocks, 2016-25, 47% of the last TEN minutes back overnight, no costs. Too small to use.

## After 2018
- Index rebalance days 2019-23 (Dimensional): additions +9 bp from 16:00 to the close, -13 bp by next open; deletions -30 bp into the close, +63 bp by next open. The deletion leg is our case (forced sellers, a buyer at the close). Averages; spread of outcomes, size of push and counts not given. These events number a few hundred names on a few dates a year (from memory).
- Vidovich-Zerjal: the leg from last trade to the auction print still reverses against the day's move and grew: 0.52 bp (t 15.8) 2016-19, 0.40 (2020-22), 0.76 (t 15.8) 2023-26, per unit of their cross-sectional rank. Basis points, not a tail.
- Pegoraro et al.: reversals after S&P 500 direct additions "fallen sharply" over 2010-2024 (implementation-day return averaged -9 bp). Index-event payment is shrinking; no overnight deletion figure read.

## Forced days
- BM: volume and aggregate deviation up (figures above); no reversal by day type. S&P changes 2010-18: 21 bp deviation, about what the volume implies.
- HM: witching and month-end degrade NYSE price signals; no reversal size.
- Published imbalance: NO figure found for reversal of the auction price by size of the published imbalance. NYSE data-insights "Closing auction: immediate market impact ... part 2" gives order-timing costs only, no bp, no next day (https://nyse.com/data-insights/closing-auction-immediate-market-impact-price-drift-and-transaction-cost-of-trading-part-2 , summarising tool).
- Russell, MSCI, expiries, quarter ends for the RETURN after a push: not found beyond the Dimensional pooled figure.

## The case against
1. Size: mean deviation equals about the half spread; large caps 2.7 bp. Reversal of a few bp does not pay a next-morning sale (opening-auction cost 5-10 bp assumed in r01).
2. Selection (mine): the fill condition is "close at least x under 15:45", which is the sum of the slide to 16:00 and the auction step. Only the step reverses (BM T.6: -0.85 against -0.19 for the slide). At x = 0.5-2% the slide must be nearly all of it, since steps that large barely exist outside small stocks.
3. Half the reversal happens after hours (BM T.7, large caps): a seller at next open gets the whole of the average but others have the first part; who buys at the close and sells at 16:20 competes for it.
4. NYSE floor brokers' D-orders may enter until 15:59:50 and see more than outsiders; larger NYSE deviations and reversals (HM, BM). An LOC sent by 15:50 is fixed before the late imbalance builds: filled when nobody with better sight wanted the other side (mine).
5. Who already takes it: after-hours traders, D-orders. No source measures dealers' or fast traders' profit. Jegadeesh-Wu (via citation only) reportedly find a slower, partial overnight reversal (21% NYSE, 43% Nasdaq), much below BM.
6. Vanished after a date: not shown; the auction leg grew 2016-26 (V-Z). Index-event reversals fell (Pegoraro).
7. Results after 16:00 on the same night: no source splits it; BM's slope pools all days, EAD raises volume during the day, not auction turnover (T.2). The buyer at the close carries that night in full (mine).
8. The desk's own record, lines/high_return/search/areas/pressure.md: P07 B (auction share doubled, auction price far under 15:59, to next open; S&P 1500, 2017-21) 2,884 events, 6 bp gross, 0.8 over like stocks (t 1.0); P08 on official crosses, Nasdaq-100: nothing. The check against an own fill condition of 0.5-2% was not run.

## How often (both signs, 2010-18, against the 16:00 mid; BM T.4; "beyond" read off percentiles, mine)
| Size fifth | p95 | p99 | p99.9 | beyond 50 bp | beyond 100 bp |
|---|---|---|---|---|---|
| all | 27 | 63 | 195 | 1-5% | 0.1-1% |
| smallest | 61 | 141 | 357 | over 5% | 1-5% |
| second | 24 | 46 | 125 | under 1% | 0.1-1% |
| largest | 8 | 13 | 31 | under 0.1% | under 0.1% |
Downward only would be roughly half. Against the price of 15:45 instead of 16:00 the shares are far higher; no source counts that. The desk's own auctions and minute bars (2016 on) can count it.

## Order rules (Q5)
Nothing found that changes limit-on-close entry or cancel times since r01 Q4 (one search, summaries only). NYSE changed the closing price range for some ETPs (SR-NYSE-2026-11, search summary only), not for shares.

## Ideas
No new one that the sources carry. The only variant with support after 2018: buy index DELETIONS in the closing auction on rebalance day, sell at next open (Dimensional: +63 bp pooled, before costs). Who pays: index funds that must sell at the close. Data: the change list with announcement time, official close and open. Frequency: a few dates a year. Objection: one firm's pooled average, no counts or spread, shrinking index effect, small names with wide opening spread, clustered on few nights.

## Not found / refused
- Reversal by push size 0.5/1/2%; anything by push size after 2018; by published imbalance; 9:45 or next close by size of the tail.
- Refused: bmlltech.com (403 on its article about the close and Russell 2024): nothing read from it; add to CLOSED_SITES. (A search summary had mentioned it, not used.)
- Jegadeesh-Wu (JFE 2022) not opened (publisher closed); Besson-Fernandez, Comerton-Forde-Rindi not opened (the latter cited by Bender: limited distortion in Europe).
- HM file on the conference portal carries an SSRN watermark; lead may judge whether that counts as a copy. arXiv 2611.09286/html gave 404, the PDF was read. No page held instructions.
