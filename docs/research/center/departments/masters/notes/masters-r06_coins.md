# masters-r06, scout outside arXiv: coins, prediction markets, round-the-clock contracts

`scout_a`, 30 December 2026. Only things first published or first measured from 1 July 2026 on. No returns computed here; every figure is the source's own.

**Result: nothing with a proven gain after costs.** No central bank, BIS, university or RePEc paper of July to December 2026 with a trading rule in these markets turned up (searched, not exhaustive). What is new comes from data sellers and private code, and most of it says a trade does not pay.

"full" = the article or README text read; "summary" = SEARCH SUMMARY only (page not opened; figures not checked).

## Finds

| No | date | title, author, link | read | rule in one line | who pays | size before -> after costs | years | cases a year | data needed | objection, or why it falls |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 13 Nov 2026 | Tokenized stock LPs ..., G. Agarwal, Bitquery (sells the data) [link](https://bitquery.io/investigations/tokenized-stocks-liquidity-pools-lp-returns) | full | be the liquidity in on-chain pools of stock tokens, high-fee pools only | buyers of tokens outside exchange hours, fee per swap | all 656 pools: fees 7.30M, price-move loss 9.65M, -6% a year on 163M with rewards, -20% without. Orca +24% and Raydium +11% a year, against holding the tokens; before gas, hedging, tax | 4 weeks, 14 Oct to 10 Nov 2026 | every day | swaps and pool sizes from public chains (free by node, the article uses Bitquery's) | two venues picked after the fact out of 13; 4 weeks; holding the token carries the share's full swing |
| 2 | same | same, hours split | full | be in the pool nights and weekends only, out 4:00-20:00 New York | as above | per $10,000 traded: overnight +2.9, weekend +2.0, regular -4.2, after hours -7.4, pre-market -10.7 $ | 4 weeks | 250 nights, 52 weekends | as above | moving in and out costs fees; valued at the day's end; a replay that moved the range to follow price lost in 17 of 20 cases |
| 3 | 11 Dec 2026 | Inside the first week of 23/5 overnight trading, Massive (sells the data) [link](https://massive.com/blog/inside-the-first-week-of-23-5-overnight-trading) | full | none offered; resting limit orders in the new night session | night buyers who must use limit orders | median quoted spread 12.4 bp (9 pm) to 8.6 bp (1 am) in the names studied; top 100 names 28 bp; single stocks 4 to 8 times the day spread; no gain measured | 5 nights, 7-11 Dec 2026 | 250 nights | night quotes (not known free for the past) | one week; 68% trades off-exchange; a resting order is filled mostly when wrong; leveraged funds 23% of night dollars |
| 4 | 9 Dec 2026 | Tokenized stock prices when US exchanges are closed, Blocksize (sells the feed) [link](https://blocksize.info/blog/tokenized-stock-prices-when-exchanges-close/) | full (web page; the PDF study needs an e-mail, not opened) | buy the cheaper token or perpetual of the same share, sell the dearer | holders on the dearer venue | perpetuals on one stock 0.15 to 0.75% apart, more at night; NVIDIA tokens of 4 issuers about 0.1% on the median day (26 Jul-24 Aug), half closed in 10 minutes; before costs | Jul-Aug 2026 | many | quotes per venue | gap smaller than the costs; only 3 of 424 pools took $10,000 within 1% (Bitquery, quoted there); short leg needs margin |
| 5 | Oct 2026 data | Equity perps across exchanges, user gentarotoki-oss (GitHub, MIT code, fee-aware backtest) [link](https://github.com/gentarotoki-oss/crypto-cross-venue) | full (README) | sell the rich venue, buy the cheap one when the TSLA/MSTR/QQQ gap leaves its 30-minute median | slower venue's traders | **does not work**: gross 4-11 bp a trade instant, 2-4 bp at 1 s delay; four taker fills 20 bp | 13-26 Oct 2026 | - | free trade files | two weeks; we are far slower than 1 s |
| 6 | to 30 Sep 2026 | Tokenized stocks on Solana vs Nasdaq, user Amirhouschang (GitHub) [link](https://github.com/Amirhouschang/tokenized-vs-nasdaq-stocks-after-hours) | part (README, summary of results) | buy the token at the close, sell after the next open | - | **does not work**: 0.06-0.18% a closed period before costs; a 0.3% round trip makes all five lose. Token predicts the gap (correlation 0.88-0.96) | 8 Jul 2025-30 Sep 2026 | about 250 | Dune (closed to us) | starts before July 2026; five names; same as the December weekend verdict |
| 7 | Nov 2026 | Issue #165, "Zocalo" forum owner, in evan-kolberg/prediction-market-backtesting [link](https://github.com/evan-kolberg/prediction-market-backtesting/issues/165) | full (forum: experience, not evidence) | take the leading side in the last seconds of 5/15-minute coin markets | resting orders | **lost money**: backtest +0.05 to +0.08 $ a share, live -47.97 $ on 66 fills (-3.1 points after fees); 82 filled, 83 rejected. Also: taker fee coefficient cut from 0.07 to 0.05 (bitcoin) and 0.01 (ether, sol, xrp) from 21 Nov 2026; maker rebate now 0% under $200,000 a month | Jun-Nov 2026 | - | - | Polymarket is closed to us; own statements, no account statement; fee cut not checked at the source |
| 8 | 7 and 15 Dec 2026 | US single-stock perpetuals go live (NinjaTrader/Bitnomial 10 names; Coinbase 57) [news](https://cryptobriefing.com/coinbase-single-stock-perpetual-futures-us-2/) | summary | hold the share, short the perpetual, take funding | leveraged retail longs | Coinbase funding capped at +-10 bp, settled twice a day; no spreads or funding measured | weeks | daily | exchange pages (closed to us) | funding carry is on the "not again" list; US venue for US persons; legal challenge filed |
| 9 | 24 Nov 2026 | KPI binary options launch, Cboe [notice](https://www.cboe.com/notices/content/?id=60801) | summary | price the yes/no on a company figure against other information | buyers of the story | no study; fees waived to end 2026 | - | 23 companies x 4 | listed option quotes | new and thin; no history; no measured edge |
| 10 | Nov 2026 | CME bitcoin short positions of leveraged funds at lowest since Jan 2023 [news](https://cryptobriefing.com/hedge-funds-unwind-bitcoin-basis-trade/) | summary | cash-and-carry: ETF long, future short | futures longs | **does not pay**: basis about 4.8% a year, near the bill rate; before costs | 2026 | - | free settlement data | carry, on the list; news figure |
| 11 | 3 Dec 2026 | CME 24/7 crypto weekend volume 7.8bn $ over 27 weekends [news](https://cryptobriefing.com/cme-crypto-futures-weekend-volume-78-billion/) | summary | none | - | no study of spreads, basis or gaps after 29 May found anywhere | May-Dec 2026 | 52 weekends | CME (closed to us) | nothing measured |
| 12 | Sep 2026 | Pre-listing perpetuals against the first trade: SpaceX (June), Anthropic (Nov) [news](https://www.tokenpost.com/news/insights/77328) | summary | trade the first trade against the perpetual | IPO buyers | final-minute gap 0.2 to 5% by source; a day before 12-14% | 2 to 3 cases | a few | - | far too few cases; lead: arXiv 2609.05433 (SpaceX) |
| 13 | Aug-Oct 2026 | Hyperliquid outcome markets (HIP-4), permissionless since August [news](https://memeburn.com/hyperliquid-hip-4-goes-permissionless/) | summary | quote both sides of daily bitcoin yes/no | retail takers | fee about 0.14% on a trade; fees of all traders about $480,000 a year: a tiny market | 2026 | daily | public chain | too small; close to options on coins (other team) |
| 14 | Sep 2026 | BIS Quarterly Review, box on leveraged funds [link](https://www.bis.org/publications/qr-202609/yields-climb-yet-risk-appetite-holds-firm) | summary | trade before the funds' rebalancing | the funds | single-stock leveraged funds in the US above $190bn; no trading figure | 2026 | daily | free | on the list (leveraged funds before the close) |
| 15 | Dec 2026 data | One weekend of metal perpetuals, edgarcoates [link](https://github.com/edgarcoates/weekend-metals-discovery) | summary | forecast Monday from the weekend contract | - | one weekend | 2026 | 52 | - | weekend contracts, on the list |
| 16 | 2026 | Crypto index products' quarterly rebalancing (Virtune, Hashdex) [notice](https://www.globenewswire.com/news-release/2026/12/04/3415432/0/en/virtune-ab-publ-virtune-has-completed-the-quarterly-rebalancing-for-december-2026-of-its-virtune-crypto-altcoin-index-etp.html) | summary | trade ahead of published weights | the fund | no measured price effect found | - | 4 | fund notices | funds tiny against the coins |
| 17 | 26 Oct 2026 | Liquidity of tokenized stocks, cryptonomist [link](https://en.cryptonomist.ch/2026/10/26/tokenized-stock-trading-hours/) | summary | - | - | warning: issuance and redemption not open around the clock, so no one can force the price back | 2026 | - | - | example figures only |

**Seen and dropped as older than July 2026:** Pastorek and Albrecht, MENDELU WP 109/2026 on coin-ETF settlement clocks (February); Gryps on equity-perp depth (April); Talos note 369 (June); Hyperliquid oil oracle roll, funding -400% a year (April, one episode); Buergi, Deng, Whelan on Kalshi fees (February); Fed FEDS paper "Kalshi and the rise of macro markets"; Cong, Rabetti et al. on tokenized stocks (2025). BIS WP 1377 (Sep 2026) only measures stablecoin activity: no trade.

**Listing pages gone through** by title: FEDS 2026, FEDS Notes 2026, BIS working papers (latest about 25), BIS/FSI publications feed, BIS Quarterly Review September and December 2026, OFR working papers, Liberty Street (Oct-Dec). None has a trading rule for these markets. The New York Fed staff report page served an old list; ECB, Bank of England and SNB were searched only by web search.

**For the lead (arXiv, not opened):** 2611.25762 "Trading Before a Committed Rebalance"; 2608.03703 Zhao, "Preying on Leveraged ETFs" (Korea 2026); 2609.05433 SpaceX pre-IPO perpetual; 2612.02319 options flow of spot coin ETFs and the weekend (a null); 2610.23517 combinatorial arbitrage in prediction markets.

## Best three

**1. Liquidity in stock-token pools at night (finds 1 and 2).**
- Rule, as far as the article gives one (mine, assembled from its tables, not tested by the author): put a share token and a stable coin into a high-fee pool (Orca or Raydium on Solana), wide range (about +-10%), leave it alone; take it out from 4:00 to 20:00 New York, or at least around results days.
- Known when: pool fee rates and past swaps at once from the chain; the hours in advance. The day's loss to price moves is valued at the day's end.
- Costs: the 24% and 11% a year are after the pool's cut of fees, against simply holding the two tokens; not counted are gas, moving in and out, hedging, tax, and the gap between token and share.
- Against: four weeks, one of them with big news; the two winning venues were chosen knowing the result; night and weekend figures (+2.9, +2.0 $ per $10,000 traded) are tiny per trade; the holder loses with the share; a hedge needs a margined short, which the owner's "fully paid" rule makes dear; wallet, token and tax questions for a German private investor. Verdict: cannot be judged; worth one look only if the pool history can be read free from the chain.

**2. Resting orders in the new US night session (find 3).**
- Rule: none published. The mechanism is new: only limit orders, spreads several times the day's, since 6 December 2026.
- Known when: quotes live; history of night quotes only from 6 December.
- Costs: the spread is what one would earn, 8.6 to 12.4 bp median in busy names, against being filled by whoever knows more.
- Against: one week of data, professional market makers are there, no gain measured, and no free history that I know of. Wait six months.

**3. The same share at two prices (finds 4 and 5), as a warning.**
- Rule: buy the cheap venue, sell the dear one.
- Costs: measured gaps 1 to 8 bp on large exchanges (find 5) against 20 bp of fees; 0.15 to 0.75% across many venues (find 4), where depth is thin.
- Against: fully paid on both sides ties up twice the money; the short leg is a margined contract. Falls.

## Sites opened, robots.txt and terms (30 December 2026)

| Site | robots.txt | Terms | Used |
|---|---|---|---|
| www.bis.org | paper pages open, /search/ and /sites/default/files/ barred | non-commercial use allowed (read by cross_asset-r03, 29 Dec; not reread) | listing pages, feeds |
| www.federalreserve.gov | none (404 page) | public domain (read by cross_asset-r03) | listings |
| www.newyorkfed.org, libertystreeteconomics.newyorkfed.org | open | not read | listing, feed |
| www.financialresearch.gov | open | not read | listing |
| bitquery.io | open, Claude bots allowed, /forms/ barred | subscriber agreement for its services; no bar on reading pages seen | one article |
| massive.com | open | terms page is script-built, not readable | one article |
| blocksize.info | open, Claude bots allowed | /terms/ 404 | one article |
| www.talos.com | open | not read | one article (too old) |
| blog.gryps.finance | open, ClaudeBot allowed | not read | one article (too old) |
| zengineer.blog | open | - | robots only |
| github.com | repo front pages and issues open; raw, tree barred | acceptable use: scraped information may be used for research (read) | three README pages, one issue |
| ideas.repec.org | /cgi-bin/ barred | none found | one page, 404 |
| www.ecb.europa.eu, www.bankofengland.co.uk, www.snb.ch, www.philadelphiafed.org, www.frbsf.org, www.richmondfed.org, www.chicagofed.org, gwu.edu | robots only | - | no page |
| www.bankofcanada.ca | **403 on robots.txt: closed** | - | nothing |
| www.bundesbank.de | robots answered 303, not followed | - | nothing |
| www.kansascityfed.org, ftp.mendelu.cz | no answer | - | nothing |

**Order slip:** terms were looked at after the article, not before, for bitquery, massive, blocksize, talos, gryps and github (robots.txt came first everywhere).

Web search summaries named pages of closed sites (cmegroup, theblock, coindesk, kucoin, substack, SSRN, researchsquare, x.com posts); none was opened. Where a summary's figure rests on one, it is not used above.
