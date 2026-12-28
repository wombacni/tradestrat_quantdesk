# events_flow-r01, scout 2: entries and exits that do not pay the spread (fills)

28 December 2026. Working notes, saved after each source. "Read": full = whole page text as returned by the fetch tool
(a summarising tool, result images not readable); excerpt = search extract only.

## Sources so far (details; tables follow at the end)

- Chan, 2012, blog "The life and death of a strategy", http://epchan.blogspot.com/2012/04/life-and-death-of-strategy.html (post and comments, full via summary).
  Buy on gap (S&P 500, buy at open the biggest falls from prior low to open beyond 1 sd, sell at close): backtest APR 19%, Sharpe 1.4 from 2007 to Oct 2008,
  then APR -6% with high-water mark 29 Oct 2008. Chan: the edge disappeared or shrank after the crisis; guesses fewer panicking sellers at the open and crowding.
  Comments: a 2021 reader's Russell 1000 test, CAGR 29% before, negative with 30-40 bp entry slippage; Chan answers that NYSE opens are not synchronous,
  suggests 5 bp (large) and 10 bp (small) one way, and that limit-on-open can be tested against the official auction price if the signal is ready by 9:28.
- l3a0, GitHub PR 307, reproduction of Chan's Example 4.1, https://github.com/l3a0/quantitative-trading/pull/307 (full via summary; code shown).
  APR 8.7%, Sharpe 1.5, 2006-05 to 2012-04, 497 members of 2012 (survivors only), no costs. Nothing after 2012.
- Alvarez, 2021-08-25, open against intraday limit against stop entry, https://alvarezquanttrading.com/blog/mean-reversion-entry-at-open-vs-intraday-pullback-vs-confirmation/ (full; figures in images).
  Russell 3000, 2007-01 to 2021-06, dip setup RSI2; says his live limit-below-close version had been slipping for some months; open entry gave the best overall.
- Alvarez, 2022-10-24, check-up, https://alvarezquanttrading.com/blog/mean-reversion-check-up-2022/ (full; figures in images). Next-open entry, 2000-2022: edge "getting smaller but still there"; costs not given.
- Alvarez, 2021-09-29, multi-day limits, https://alvarezquanttrading.com/blog/multi-day-limits-for-mean-reversion/ (full; images). Keeping the limit 2-5 days lowered average trade in one case; no improvement.
- Alvarez, exits by limit orders, https://alvarezquanttrading.com/blog/exiting-using-limit-orders/ (full; former Russell 3000 members, 2007 to 2019-09, entry 5% below close).
  Small gain from limit exits; touch counts as fill. Comment Craig Peters: added "open = high and high > limit: no fill unless close is above"; live then tracked simulation. Alvarez: for thin stocks skips fills when open = low.
- Alvarez, slippage and thin stocks, https://alvarezquanttrading.com/blog/slippage-and-low-liquidity-stocks/ (full). His own live: about 0.1% slippage at the open in low dollar-volume stocks, which he thinks too small for them.
  About 11% of trades entered at open = low. Reader "Bitfool": paper +12% in three months, live -8%, cause a lone tiny opening print far from the market (daily bars hide it).
- Alvarez, ConnorsRSI on S&P 500, https://alvarezquanttrading.com/blog/simple-connorsrsi-strategy-on-sp500-stocks/ (full). 2007-2016, limit 0.5-2% below close, orders capped so that all filling = 7 positions max (no over-subscription). No costs.
- Alvarez, simple MR ideas, https://alvarezquanttrading.com/blog/simple-ideas-for-a-mean-reversion-strategy-with-good-results/ (full). Russell 1000, limit 0.5 ATR10 below close, 2004 to 2014-06, random draw of 500 runs when signals exceed slots, $0.01 a share.
  Comments: live lags because weak trades fill first; Craig: live worse with plain limit entry and market exit on non-blue-chips.
- Goyal, Jegadeesh, Wu, 2026, JFQA 61(6), "Price impact in closing auctions, opening auctions, and continuous markets", https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/price-impact-in-closing-auctions-opening-auctions-and-continuous-markets-a-benchmark-for-cost-of-trading-on-anomalies/0F72910A79C5B42CF6E85F55164CE846 (first 100,000 characters via summary).
  2012-2021. Closing auction impact of a 1% ADV order: NYSE small 7.4, large 4.5 bp; Nasdaq small 12.5, large 10.2 bp; micro 18/45. Closing cheaper than continuous except Nasdaq micro. Opening auctions thin, higher impact. Our orders are far below 1% ADV.
- Bogousslavsky, Muravyev, 2023, J. Financial Markets, "Who trades at the close?", https://www.sciencedirect.com/science/article/abs/pii/S1386418123000502 (excerpt only, from search).
  2010-2018: mean absolute deviation of auction price from pre-close midquote 8.1 bp against half spread 7.6 bp; reverses on average. No size split seen.
- Linnainmaa, 2010, J. Finance 65(4), limit orders and individual performance (excerpt only). Finnish individuals' limit orders are filled against better informed traders; explains losses around announcements.
- QuantRocket (blog, sells the platform), "Buy or sell down gaps?", https://www.quantrocket.com/blog/buy-or-sell-down-gaps/ (full via summary; code). Liquid top 10%, gap over 1 sd under prior low, bought 1 min after open, sold at close: the plain buy lost; shorting it (entry 5-10 min later) Sharpe 1.3, about 10% a year, 2014-2020, stronger in large caps; no costs, survivorship not stated.
- IvanB211, GitHub "night-vs-day" (personal repository, notebook present, content not read), https://github.com/IvanB211/night-vs-day (README in full). CRSP 2015-2025, dead names in, ranks 2001-3000 and S&P 500, costs from closing bid-ask.
  Small-cap sell-off (fall of 2 sd open-to-close) bought at close, sold next open: edge +45.0 bp (2015-20) and +38.4 bp (2021-25), after costs +19.9% and +11.7% a year; bought at midquote instead the same trade loses (edge +25/+27, -21% a year). S&P 500 version no edge (-3.3/+5.0). Overnight-winner small caps: edge 16/12 bp, spread cost 76 bp. About +12% a year at $100k with 1% of volume cap. Opening spread is estimated; fills not confirmed. Signal uses the day's close (look-ahead unless taken before 15:50).
- quanterlab (blog), overnight gain and why the NightShares funds closed, https://quanterlab.com/research/the-overnight-gain-is-real-no-trade-keeps-it-the-rule-that-chases-it-buys-wrecks (full via summary). S&P 500 point-in-time 2000-2026: nights 8.4% and days 1.8% a year since 2020; every member overnight at 0.05% per trade lost in 25 of 26 years; big cumulative figures of a chasing rule lean on 2008.
- Berkman, Koch, Tuttle, Zhang, 2012, JFQA 47(4), "Paying attention" (excerpt): attention stocks open high and fall in the day; a cost to buyers at the open. Lou, Polk, Skouras, 2019, JFE, "A tug of war" (excerpt): night and day components of anomalies differ in sign; no net-of-cost figure seen. Lachance 2023, Rev. Fin. Econ. (excerpt; page refused): night trading survives cost only in stocks with large past overnight bias.
- kanso, GitHub PR 119, https://github.com/leonardopost/kanso/pull/119 (full via summary). 21 name-days in 2026, large caps: a bar vendor's 09:30 open is the first print on any venue; it differed from the official open on 16, by -16 to +34 bp. Small, anecdotal, direct.
- QuantConnect forum, MOO/MOC in backtest, https://www.quantconnect.com/forum/discussion/9536/moo-moc-and-opening-closing-auction-in-backtest/p1 (full): platform filled MOO at the 9:31 bar bid, not the auction; staff confirmed.
- Elite Trader, "Mean reversion strategy journal", 2021, https://www.elitetrader.com/et/threads/mean-reversion-strategy-journal.363044/ (page 1 of 10): $46,000 real account, resting limit below a band; author sells the indicator; no results readable. Not evidence either way.
- AmiBroker forum and knowledge base (excerpt from search; forum page refused): placing limits on all signals makes the backtest take trades that the capital could not; cap orders at open slots.
- Official pages, read 28 Dec 2026: NYSE opening and closing auctions fact sheet (2024, full PDF) https://www.nyse.com/publicdocs/nyse/markets/nyse/NYSE_Opening_and_Closing_Auctions_Fact_Sheet.pdf ; Nasdaq crosses FAQ (2025, pages 1-4 read) https://www.nasdaqtrader.com/content/productsservices/trading/crosses/openclose_faqs.pdf ; Alpaca orders https://docs.alpaca.markets/us/docs/orders-at-alpaca , user protection https://docs.alpaca.markets/us/docs/user-protection , regulatory fees (Feb 2026, no rates on page) https://alpaca.markets/support/regulatory-fees ; FINRA Notice 26-10 (20 April 2026) https://www.finra.org/rules-guidance/notices/26-10 (all via summarising tool except the two PDFs).

## Q1. What practitioners report for A (limit-on-open, sell at close) and B (resting limit under the market)

| Who, year | Shows | Rule / universe / period | Dead names, costs | Result, and after 2010 / 2020 |
|---|---|---|---|---|
| Chan 2012 (blog) | backtest, says traded live about 2 years | A-like (buy at open, needs the open to rank); S&P 500 | survivors (book data, per l3a0); no costs | APR 19% 2007 to Oct 2008, then -6%; he calls it dead |
| l3a0 2026 | code | Chan Ex. 4.1, 2006-05 to 2012-04 | survivors; no costs | APR 8.7%, Sharpe 1.5; nothing after 2012 |
| Reader on Chan blog, 2021 | nothing shown | Russell 1000 | slippage 30-40 bp | CAGR 29% before, negative after |
| QuantRocket (to 2020) | code | gap under prior low, liquid names | no costs | plain buy of gaps loses; large gaps continue |
| Alvarez 2018 | tables in images | S&P 500 dip, limit at prior low, 2007-2017 | no costs | pullback entry did not beat the open on average trade as he expected |
| Alvarez 2017/2015 | images | S&P 500 limit 0.5-2% (2007-16); Russell 1000 limit 0.5 ATR (2004-14) | $0.01 a share | positive in backtest; per-trade not readable |
| Alvarez 2021 (two posts) | images; own live | Russell 3000 limit 0.5-3.5% below close, 2007 to 2021-06 | dead names not stated | his live limit version "slipping"; open entry best; longer-lived orders no better |
| Alvarez 2022 | images | next-open variant, 2000 to 2022-09 | none | edge getting smaller, still positive |

**No readable source gives a per-trade figure after 2020 for A or B.** No Larry Connors or Rob Hanna page was read (from memory: Connors's guidebooks use limit entries several percent under the close; no independent check of them known to me). No Stack Exchange thread found; reddit is refused to this tool.
Who lost money, and why: Chan (decay after 2008, own account of it); "Bitfool" (-8% live against +12% paper, phantom opening print); reader Craig (plain limit entry and market exit on small names worse than backtest). No statement or audited account anywhere.

## Q2. Real fills

| Point | Evidence | Read |
|---|---|---|
| Closing auction, size impact | 1% ADV order: NYSE small 7.4 bp, Nasdaq small 12.5 bp (Goyal et al., 2012-21) | part |
| Closing price against pre-close midquote | mean absolute 8.1 bp, half spread 7.6 bp, reverses (Bogousslavsky-Muravyev, 2010-18, all sizes) | excerpt |
| Opening auction | thinner, more impact than the close (Goyal et al.); Nasdaq FAQ: cross may occur within 10% (min $0.50) of the inside quote | part / full |
| Small order at open, live | about 0.1% in thin names, author thinks more (Alvarez); 5 bp large, 10 bp small one way (Chan's rule of thumb, not measured) | full |
| Bar "open" is not the auction | 16 of 21 name-days differ, up to 34 bp (kanso); platform filled MOO at 9:31 bid (QuantConnect) | full |
| Phantom opening print | lone small trade far from market; daily bars hide it (Alvarez post) | full |
| Touch is not a fill | Alvarez's tests count a touch and say it is not guaranteed; reader: open = high and high > limit means no fill unless close above | full |
| Adverse selection of resting orders | individuals' limit orders are filled by better informed traders (Linnainmaa, Finland) | excerpt |
| Late or halted opening | NYSE: DMM may open after 9:30, opening orders stay cancellable until then; outside 10% of reference price it is opened by hand | full |

**No measured retail slippage for auction orders in US mid or small caps was found.** For a $5,000 order in a stock trading $15 million a day (0.03% of volume; the $15 million is my assumption), the square-root form scales the 7-12 bp at 1% ADV to about 1-2 bp. That is my own extrapolation far under the fitted range, and it is impact only.
Cost a side I would test with (judgement, not a finding), USD 2,000-5,000, S&P 400/600: closing auction at the official close 2 bp, stress 5; opening auction at the official open 5 bp (400) and 10 bp (600), stress 20-30, more if the data's open is a first print; resting limit: no price slippage, but fill only on trade-through (at least a cent, stress 10 bp beyond the limit) and regulatory fees on sells (rates not read).

## Q3. Selection: many orders, few fills, all on the crash day

| Practice | Who | Comment |
|---|---|---|
| Send only as many orders as free slots, ranked the evening before (100-day volatility high first) | Alvarez, ConnorsRSI and exit posts | honest and exactly what a broker allows; exposure low on quiet days |
| Over-subscribe in the backtest, draw at random among fills, 500 runs | Alvarez, "simple ideas" | **not implementable** without cancelling live; readers: weak trades fill first |
| Cap orders at open slots, else backtest takes impossible trades | AmiBroker forum/KB (excerpt) | same |
| Alpaca: open buy orders reduce buying power until filled or cancelled | Alpaca docs (full) | over-subscription beyond buying power is rejected |

Overstatement from choosing among filled orders with daily bars: **no measured figure found.** The fault is structural: which order filled first is not in a daily bar, and ranking among filled names uses the day's low, which is look-ahead. On a crash day a slot rule takes the top-ranked names (highest volatility), all at once, all one bet; the number of independent bets is far below the number of trades.

## Q4. Rules of the road (read 28 December 2026)

| Order | NYSE (fact sheet 2024) | Nasdaq (FAQ 2025) | Alpaca (docs) |
|---|---|---|---|
| Market-on-open | until the stock opens | before 09:28; no cancel/change from 09:25 | `opg`, rejected 09:28-19:00 |
| Limit-on-open | until the stock opens | until 09:29:30; after 09:28 may be repriced; no cancel/change from 09:25 | `opg` + limit, rejected 09:28-19:00; unfilled cancelled |
| Market-on-close | until 15:50; later only against a published imbalance; no cancel after 15:50 | before 15:55; no cancel/change from 15:50 | `cls`, rejected 15:50-19:00 |
| Limit-on-close | same as MOC | until 15:58, late ones may be repriced | `cls` + limit, rejected 15:50-19:00 |

- Alpaca: `opg`/`cls` whole shares only (no fractions; the page also says to contact sales about whole quantities for these, check by a paper order), regular session only.
- Alpaca wash-trade protection: with a buy limit open in a symbol, a **market sell is rejected** (also a limit sell at or under the buy limit). A partly filled resting buy must be cancelled before the `cls` sell is sent. A "limit price too far away" check exists, its band is not documented.
- A resting limit filled after 15:50 cannot be sold in that day's closing auction through Alpaca.
- Day-trading rule: FINRA Notice 26-10 replaces the pattern-day-trader count and the $25,000 minimum by intraday margin from 4 June 2026, **firms may phase in until 20 October 2027**. Whether Alpaca has switched was not checked; A and same-day B are day trades.
- Auction fees: no retail pass-through found on a free page; Alpaca passes on SEC fee and TAF (sells) and CAT fee (both sides), rates not read.

## Ideas

**B, deep resting limit, out in the closing auction.** Rule to freeze: the evening before, for names passing a liquidity filter, buy limit k daily ranges under last close (k 2 to 3), good for the day, only as many orders as slots, ranked by a number known that evening; sell MOC the same day (order sent before 15:50) or a later auction. Who pays: forced or hurried sellers who exhaust the book (margin, redemptions, stops); keeps paying because urgency does not go away, but market makers compete for it. Data: daily low and close is not enough (order of fills, trade-through, bad prints); minute bars or trades, official close; range and rank known at t-1. Frequency: rare per name, clustered. Effect after publication: none reported. Strongest objection: filled only when it keeps falling, on news (adverse selection), and all on the same day.

**A, limit-on-open under the last close, out at the close.** Rule: limit = close(t-1) times (1 - x), x fixed or in multiples of volatility, order sent before 09:28, sell MOC. No look-ahead if the limit does not use the open (Chan's ranking by the open does). Who pays: sellers who must sell at the open on overnight fear. Data: official primary-exchange open and close; earnings and filing flags known before 09:28. Frequency: a few names on normal days, hundreds of signals on bad days. After publication: Chan's version dead since late 2008 by his own account; QuantRocket 2014-2020 finds large gaps continue. Objection: the gaps that fill are mostly news, and the official open already holds the bounce.

**C, bought at the close after a sharp fall, sold in the next opening auction (small names).** Rule (IvanB211): day's open-to-close fall of 2 sd; signal must be moved to a 15:40 price. Who pays: sellers into the close (funds, forced selling) and attention buyers at the next open (Berkman et al.). Data: minute price before 15:50, official close and next open. Frequency: daily, count not given. After publication: none; own repository's 2021-25 split shows +38 bp edge before the full cost. Universe is ranks 2001-3000, smaller than the S&P 600; the same trade in the S&P 500 shows nothing. Objection: unreviewed, opening spread estimated, closing-midquote check loses, so much of it is the print at the bid at the close.

## Traps in backtesting, ranked
1. The price: daily "open" that is not the primary auction (first print on any venue, phantom prints), and signals or ranks using the open or close that the order had to be sent before.
2. The fill: counting a touch; taking among all filled names with end-of-day knowledge; more orders than buying power; same-day assumption that a fill after 15:50 leaves at the close.
3. The sample: survivors only (every Chan-type replication), and crash days such as 2008 and March 2020 carrying the mean; judge by day-clustered errors and without the worst and best weeks.

## Not found / refused
Pages refused (403): ResearchGate, ScienceDirect, Wiley (Lachance), AmiBroker forum thread; reddit refused to the search tool. No page carried instructions for the reader. No SSRN full text, no Connors, Hanna or Stack Exchange source, no March 2020 fill account.
