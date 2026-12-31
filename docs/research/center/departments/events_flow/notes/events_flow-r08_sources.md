# events_flow-r08: scout notes, shares stopped five minutes (LULD)

Marks: [full] read whole; [part] excerpt; [abs] abstract; [search] search summary only; [mem] from memory.
No returns computed here.

## A. Rules

### S1. Cboe, "Limit Up/Limit Down FAQ", updated 21 Feb 2020 [full]
https://cdn.cboe.com/resources/membership/LIMIT-UP-LIMIT-DOWN-FAQS.pdf
- Tier 1 = S&P 500, Russell 1000, listed ETPs. Tier 2 = the rest; warrants and rights excluded.
- Bands by previous close: over $3: Tier 1 5%, Tier 2 10%; $0.75 to $3: 20%; under $0.75: lesser of $0.15 or 75%.
- Reference price = mean of eligible trades of past 5 minutes; moves only if the new mean is 1% or more away. Initial reference without opening auction volume: previous close (from 18 Jul 2016).
- Limit state: NBO at lower band (or NBB at upper) 15 seconds -> 5-minute pause, reopening auction at primary listing exchange. Straddle state: primary may declare a pause at discretion.
- Doubling: before 24 Feb 2020, double bands 9:30-9:45 and 15:35-16:00. Amendment 18 (expected effective 24 Feb 2020): opening doubling removed for all; closing doubling removed only for Tier 2 over $3. Tier 1 and Tier 2 at or under $3 keep it.
- Amendment 12 (effective 20 Nov 2017), standard automated reopening: auction collar starts 5% beyond the band that was hit, on that side ($0.15 steps if trigger under $3); if no reopen after 5 min, widen by same amount and extend 5 min; after the second extension can reopen any time inside collar. Other exchanges do not trade before the primary reopens (only if primary fails, at least 10 min). Auction trades are not reviewable as clearly erroneous.
- Close: expected auction end after 15:50 -> no reopening; single closing auction at 16:00 at the primary. Pause starting 15:50-16:00 = closing auction.

## B. Evidence

### S2. LULD Operating Committee, "Annual Report for 2021", 12 May 2022 [part: pp. 1-16 and meme section]
https://cdn.luldplan.com/reports/LULD-2021-Annual-Report.pdf
- Pauses, all NMS securities incl. ETPs: 13,647 (24 Feb-31 Dec 2020), 4,338 (2021). Of limit states 15% (2020) / 5% (2021) became a pause.
- Time of day: 9:30-9:45 2,832 (2020) and 924 (2021); last 25 minutes 568 and 163.
- Tier 1 non-ETP (about 1,000 symbols, over $3): average pauses per day early/midday/late 1.4/4.9/0.1 (2020 window, includes March 2020) and 0.1/0.2/0.0 (2021). Rough: order of 1,400 in the 2020 window, order of 75 in 2021 (my multiplication of rounded daily means). Median day: zero.
- Tier 2 non-ETP over $3 (about 4,600-5,900 symbols): 8.8/32.7/2.3 and 3.3/10.7/0.6 per day.
- No split falls/rises, no news split, no returns after pauses (in the parts read).
- 28 Jan 2021: GameStop 19 pauses, Koss 21; extended Koss auctions moved 20.0% from last trade, others 3.4%; price discovery "mixed".
- NYSE halt auctions (DMM) have no price collars in the same way as Nasdaq (report's parenthesis on GME).
- Reopening on a quote instead of an auction uses the BBO mid as reference (Amendment 10).

### S3. Hautsch, Horvath, "How effective are trading pauses?", CFS WP 571, April 2017 (JFE 131, 2019) [part: abstract, data, price convergence, regression]
https://gfk-cfs.de/media/CFS_WP_571.pdf
- Nasdaq-listed, Jun 2010-Jun 2014: 1,513 pauses (old single-stock circuit breaker and LULD mixed); only 195 (166 stocks) pass liquidity filter; 158 reach a "stable" price within an hour. Mostly before LULD's standard auction rules.
- Mid-quotes, not trades; no costs; no trade rule.
- Falls: intra-pause (hypothetical) mid stabilises and recovers, then at expiry drops back toward the level at pause start, then converges gradually to a stable level around the pre-pause(start) level. So: NO clear rise from reopening reported as a figure; path noisy, wide bands.
- Control (equal falls before the rule existed): price discovery near perfect minutes after the fall (beta about 1), i.e. no further predictable drift. Pauses differ mainly for rises.
- Causal (diff-in-diff): volatility about twice as high after the pause and wider spreads; no cooling off; also worse liquidity before the pause (magnet).
- Intra-pause volatility of the implied mid low.

### S4. Vortex Capital Group, "The halt ladder", 2 Oct 2026 [full, via fetch summary] practitioner, firm sells trader accounts
https://www.vortexcapitalgroup.com/insights/the-halt-ladder-the-reopen-is-the-exit-not-the-entry
- 2 Jan 2024-30 Sep 2026, 21,971 LULD pauses (10,320 up, 10,475 down), 2,239 symbols, ex ETFs/warrants; median price $5.18, median dollar volume $0.91m/day: SMALL CAPS. 1-minute SIP bars, NBBO. Direction inferred from price. No code; says rules hashed in advance.
- Down pauses: reopen 2.86% below last print (t -33.8); then a further -0.68% over 15 min (t -3.76), entry = first minute bar after resumption (median 89 s after reopen). Before costs.
- Up pauses: 15 min -1.63%, 30 min -2.21% (before costs); placebo same-size moves without pause +0.25%.
- Costs: round trip median 1.93%, mean 3.93%.
- So in this universe: falls go on; no bounce; short side does not pay after spread. No large-share result.

### S5. Moise, "Circuit breakers, illiquidity, and the COVID-19 crisis", slides, Jacobs Levy Center (Wharton) [part: design, counts, price behaviour, conclusions]
https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2023/09/Moise-Presentation-.pdf
- TAQ, 1 Jan-30 Apr 2020. Securities with limit-down sec-days: Tier 1 836, Tier 2 3,451 (limit states, not pauses).
- After halts (both directions together): "price reversal" in 76% of Tier 1 sec-days (N 311), 79% Tier 2 (N 2,539), 85% for S&P 500 members (N 55); rest continuation. Definition of the windows not in slides; no size, no costs, no split fall/rise, no unpaused control.
- Halts raise effective spreads afterwards; price discovery worse in smaller shares; S&P 500 halts go with SPY jumps.

### S6. Moise, Flaherty, "LULD pilot plan and associated events", SEC DERA, 2017 [search summary only; sec.gov closed, not opened]
- Tier 1: 83% (phase I) / 87% (phase II) of pauses followed by return to the pre-Limit-State price within 1 minute of reopening; Tier 2 phase II 46%. (Definition: quotes back inside the old bands.) About 2013-2016.

### S7. stocktitan.net, market-wide circuit breaker history [part] / Alpaca forum thread 17962 [part] / Alpaca orders doc [part]
https://www.stocktitan.net/articles/market-wide-circuit-breakers-levels-history
- Market-wide level-1 halts, 15 min: 9 Mar 2020 9:34, 12 Mar 9:35, 16 Mar 9:30, 18 Mar 12:56 ET. A detector must drop these (all shares stop at once).
https://forum.alpaca.markets/t/order-status-during-halt/17962
- Alpaca staff (D. Whitnable, 13 Oct 2025): orders sent during a halt are accepted and held pending until it lifts. No statement on whether they enter the reopening auction, nor on resting orders.
https://docs.alpaca.markets/us/docs/orders-at-alpaca.md : nothing on halts; on-open/on-close orders only for those auctions.
- IBKR: not readable (interactivebrokers.com closed). Search summary only: Nasdaq halt cross takes ordinary market and limit orders, any time-in-force (MWCB/halt FAQs, not opened; nasdaqtrader closed).

## Rules not confirmed by a source read (from memory, check before use)
- LULD phase-in from 8 April 2013; Tier 2 and the open/close periods completed in 2013-2014; old single-stock circuit breaker (2010-2013): 10% move in 5 minutes on TRADES, 9:45-15:35, 5-minute pause (S5 confirms 10%/5 min/5-minute halt).
- News halt (code T1): discretionary, no fixed length, resumes after the news is out; LULD pause code LUDP (Nasdaq), automatic on quotes.
- Amendment 13: not found. Before Nov 2017 (Amendment 12) Nasdaq and NYSE reopened without the common collars.

## Cases for testing a detector (dates/times as The Fly's alert headlines give them, via search summaries [search]; pages render no text to the fetch tool)
Index membership from memory, to be checked against point-in-time lists. URL form: thefly.com/landingPageNews.php?id=<id>
| Symbol | Date | Time ET | Id / note |
|---|---|---|---|
| HSY | 2016-06-30 | mid-morning | 2395338; rise (bid news, mem) |
| CY | 2019-05-29 | 09:59:57 | 2915040 |
| S (Sprint) | 2019-05-20 | - | 2911652 |
| FUN | 2019-10-02 | - | 2970828 |
| EQT | 2020-03-09 | 09:33:18 | 3047276; also a 3050288 alert (about 12 Mar) |
| BPOP | 2020-03-09 | - | 3047329 |
| CCL | 2020-03-10 | ~11:48 | 3048480 |
| OXY | 2020-03-12 | ~09:57 | 3050286 |
| TDOC | 2020-03-13 | - | 3051611 |
| RCL | 2020-03-13 | 09:34:55 | 3051312; fall |
| UAL | 2020-03-17 | 09:35 | 3053641; fall |
| AAL | 2020-03-17 | 12:01 | 3053874; while up on day |
| CCL | 2020-03-18 | 13:31 | 3054963; fall |
| VICI | 2020-03-18 | - | 3055085 |
| W | 2020-03-20 | - | 3056822 |
| FNF | 2020-03-20 | - | 3056843 |
| HOG | 2020-03-26 | - | 3060938 |
| CCL | 2020-03-31 | 09:35 | 3063749 |
| GME | 2021-01-22, -26, -29, 02-24 | several | 3232168 ff; SmallCap 600 (mem); 26th up, 29th after -43% |
| VIAC | 2021-01-27 | 09:41 | 3234825 |
| VIAC | 2021-03-26 | - | price 52.02, -22% |
| DISCA/K | 2021-03-26 | morning | nasdaq.com article "Why Discovery ... plunged"; no time |
| KOSS, GME | 2021-01-28 | 19 and 21 pauses | S2 (LULD annual report, sure) |
S2 has a table of pause times for GME and KOSS on 28 Jan 2021 (best single test of a detector).
Better than news: NYSE publishes an all-market halt history (S4 used it); not opened, terms not read. Ask the lead.

## Refusals
- WebSearch: marketwatch.com and investopedia.com are not accessible to Anthropic's user agent (31 Dec 2026). Not opened.

### S2 addition: exact pause times, 28 Jan 2021 (LULD annual report, Table 11) [full table]
- GME (19): 9:31:29, 9:39:34, 10:03:23, 10:17:08, 10:40:01, 10:45:45, 10:54:39, 11:02:19, 11:08:22, 11:13:59, 11:19:34, 11:24:59, 11:30:45, 11:36:57, 11:46:19, 12:01:47, 12:11:26, 12:38:48, 15:59:42.
- KOSS (21): 9:31:24, 9:38:25, 9:45:34, 9:52:58, 10:01:24, 10:07:04, 10:17:54, 10:28:49, 10:34:18, 11:07:03, 11:32:19, 11:38:41, 11:44:00, 11:54:21, 12:00:15, 12:05:36, 12:11:45, 12:35:38, 12:51:11, 14:03:28, 14:54:31.
- The table also gives last price before, reopening price and auction size: GME reopening auctions median 111,380 shares, KOSS 27,815.

## Idea as it stands (for the head)
- Rule to test: index member paused on the way down, not before a market-wide halt, pause ends before 15:50; buy after the reopening (first price a retail order can get, or a limit order into the reopening auction, unproven at our broker), sell at the close or +30 min. Control: equal 5-minute falls with no pause (near-misses, limit states that resolved).
- Who would pay: forced or panicked sellers in a thin book; liquidity providers who step in at the auction. No source shows this pays after publication.
- Data: minute bars plus quotes, pause times (NYSE halt history or gap detection), point-in-time index list. Pause time known at once; reopening price only when printed.
- Frequency: Tier 1 common shares, order of tens a year in calm years, around a thousand in 2020 (S2, rough); falls share unknown for large shares (small caps in S4 about half).
- Effect after publication: none shown. Strongest objection: see C.

## C. Case against
- S4: in small caps falls continue after the reopening (-2.86% into the auction, -0.68% more in 15 min); reopen is not the exit/entry.
- S3: after falls no clear recovery past the pause-start level; the drop happens at the reopening itself; wide dispersion; volatility about doubles and spreads widen after the pause; 37 of 195 never settle within an hour. Without a pause (old control events) equal falls were already stable within minutes.
- S6/S5 "reversal" shares (76-87%) measure return inside bands or an undefined window, both directions, not money from the reopening price; do not read them as an edge.
- Magnet effect (S3): selling and thinner book before the pause.
- S2: several fall pauses in a row (cascades), extensions with large price jumps (KOSS -34.7%, -39.8% into auction).
- Retail: whether an order joins the reopening auction is not documented (S7); first continuous price may already hold the bounce.
- Not found: any return study of large shares after fall pauses, 2016-2021, with a no-pause control, before or after costs; split by news; Hughes/Ritter/Zhang; current Nasdaq/NYSE reopening order rules; Arca collar dates.
