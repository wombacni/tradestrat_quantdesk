# crypto-r01 scout: forces in coins and forms of the coin trend (28 Dec 2026)

Status: DONE. Nothing computed. Reading marks: [full] / [abstract] / [excerpt] (WebFetch summary or search snippet) / [memory].

## Sources so far
S1. Zarattini, Pagani, Barbon, 2025, "Catching Crypto Trends", SFI RP 25-80. https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf
  [full, text extracted from the fetched PDF; figures not seen]. Version 9 April 2025. Authors sell research/consulting.
  - Rule: daily close = max close of n days -> long; exit on close <= trailing stop (ratchet of channel midpoint); n = 5,10,20,30,60,90,150,250,360,
    equal weight; per coin weight min(25%/vol90d, 2.0); top B coins by 30-day median dollar volume, monthly, listed >= 365 d, volume >= $2m, 1/B capital each;
    rebalance band 20% on vol-driven changes only. Data: CoinMarketCap daily (cross-exchange aggregate, not a fill price), Jan 2015 - 19 Mar 2025.
  - Long only, top 20, net 10 bp: CAGR 18%, vol 9%, Sharpe 1.57, MDD 11%, alpha to BTC 10.8%. Top 5/10/20/30/40/50 Sharpe 1.44/1.50/1.57/1.56/1.53/1.54.
  - Long-short (appendix), top 5/10/20/30/40/50: Sharpe 1.09/1.18/1.24/1.23/1.20/1.19, MDD 18/16/13/12/12/12. So shorts LOWERED Sharpe (about 0.3).
  - Liquidity deciles 1-100 (2020-25): no size effect (figure, numbers not read).
  - BTC alone, long only, gross: combo Sharpe 1.58; 5-30 day speeds 1.55-1.66, 150-250 day 0.99-1.13.
  - Weak points: entry at the same close that gives the signal (lag 0); NO funding charged, long or short; cash yield not stated; turnover not reported;
    no per-year table; no out-of-sample; 2015-17 and 2020-21 carry a large share (their own wording: advances in 2017, 2020-21, late 2023).
  - Authors say other sizing (less cut by volatility after entry) improves "notably" but show nothing: a claim without evidence.

S2. Rzym, Abou Zeid (Man Group), 19 Dec 2024, "In Crypto We Trend". https://www.man.com/maninstitute/in-crypto-we-trend [excerpt]. Seller of trend funds.
  Sharpe peaks at about 10-15 coins (MA crossover), about 10 (breakouts); coins correlate about 0.6; liquidity ample for top 15 only; costs and shorting modelled;
  no drawdowns, no live record shown.
S3. Unnamed authors as fetched, 2026, AdaptiveTrend, arXiv 2602.11708. https://arxiv.org/html/2602.11708v1 [excerpt]. 6h bars, 150+ Binance perps,
  monthly-optimised momentum, ATR trailing stop, 70/30 long/short, OOS stated 2022-24: Sharpe 2.41 net 4 bp, 2.01 at 8 bp, 1.62 at 12 bp; MDD 12.7%;
  bear states Sharpe -0.31. Do not trust: monthly tuned thresholds and trailing-Sharpe coin picking, authors name look-ahead risk, figure runs past the stated end.
S4. Wang, Pang, Nov 2026, arXiv 2611.01951. https://arxiv.org/abs/2611.01951 [abstract]. Audit of the published CTREND cross-section trend factor:
  weekly gross Sharpe 2.08 -> 0.01 after fixing timing, coverage and accounting; alpha gone; net negative. A failure to remember, not a test of time-series trend.
S5. Coinsight (vendor), "exchange announcement study", Aug 2022 - Dec 2026. https://getcoinsight.com/en/research/exchange-announcement-study [excerpt].
  Median move from 3 minutes after the notice, no fees/slippage/funding, spot first: Binance delisting -16% 24h, -35% 7d (n=99); perp listings -2.6%, -9.3% (n=1157);
  Binance spot listing -0.4%, -6.5% (n=89); Upbit -9%, -18% (n=180); control (pair removal) +0.1%, -1.5% (n=649). Not market-adjusted (only a rough vs-BTC).
S6. Tokenomist (vendor, sells the calendar), glossary "unlock price impact". https://tokenomist.ai/learn/glossary-term/unlock-price-impact [excerpt].
  236 unlocks: median -16.3% the month after; against similar tokens without unlock only -2.6% for established (not significant), -16.0% for recently listed.
  Second study, 846 unlocks >= 1% of market cap, 2022 - Oct 2026: for >= 10% of cap negative funding on 41-44% of days vs 24% normal (the short is crowded);
  no effect seen at 3-10% of cap. Correlational.
S7. Keyrock, 5 Dec 2024, "From locked to liquidity". https://keyrock.com/from-locked-to-liquidity-what-16000-token-unlocks-teach-us/ [excerpt].
  16,000 events but only 40 tokens (so heavy overlap), ETH-adjusted: fall over the 30 days before, faster in last week, stable within 14 days after; team worst
  (about -25%, window unclear), ecosystem +1.2%. No costs, no date range stated.
S8. Daru Finance (firm research), "market maturity". https://daru.finance/alpha/market-maturity [excerpt]. 832 Binance perps with dead ones, Bybit holdout.
  Young (3-30 d) vs mature: no detectable difference in what trading rules earn (all intervals span zero). Funding 8-30 d 0.75 bp/8h vs 0.18 past a year;
  many 2025 listings settle every 4h. Median half-spread 2.6 bp day one, about 1.2 bp at 8-30 d; a $10k sweep 4.0-6.2 bp (Binance), about 29 bp on Bybit.
  (A search snippet read this as "young underperform shorts"; the page does not show that.)
S9. K33 via The Block, 24 Sep 2025. https://www.theblock.co/news/markets/2025-09-24-whats-next-after-cryptos-fourth-largest-long-liquidation-event-of-2025-372115
  [excerpt]. BTC 30 days after the top 5% liquidation events: mean +0.8%, median -1.1%, against +5.9% usual; a quarter marked bottoms (+7.4%). Sample period not given.
  K33's own note of 13 Oct 2025 (https://k33.com/research/articles/leverage-cleared-whats-next) [excerpt] gave only an opinion (buy); no forward figures.
S10. Chitra (Gauntlet), 2025, "Autodeleveraging: impossibilities and optimization", arXiv 2512.01112. https://arxiv.org/html/2512.01112v1 [excerpt, first third].
  10 Oct 2025, Hyperliquid: about $2.1bn closed by auto-deleveraging in 12 minutes; 34,983 executions, 19,337 wallets, 162 tickers. Winners' positions are what
  gets closed; the paper gives no split long/short. Events rare ("dozens" since 2018).
S11. Binance fee FAQ. https://www.binance.com/support/faq/360033544231 [excerpt]. Regular USDT-M: maker 2 bp, taker 5 bp (the page calls them example rates),
  10% off paid in BNB.
S12. DefiLlama terms (24 Jun 2025) and API index. https://defillama.com/terms , https://api-docs.defillama.com/llms.txt [excerpt]. Unlock endpoints are Pro (paid);
  no scraping of the site.

Refused / not opened: SSRN 6632838 (Kim, 52 unlocks, 403), EPFL thesis with 872 unlocks (403 at the file host); snippet only, not counted: Kim says 46 of 52
negative in 72h; thesis about -2.5% around unlocks, stronger at the first one. No instructions to the reader were seen on any page.

## Ideas, ranked by what I believe survives at 10 bp a side in 2027 (judgement, not a result)

### 1. The coin trend itself, as breakout ensemble with trailing exit, top 10-20 coins (form change, modest gain at best)
- Rule: S1 above. Long-short variant: mirrored channels.
- Payer: late buyers, slow adjusters, forced sellers; he stays because the coins draw new retail money in waves [from memory, not tested].
- Data: daily closes of perps incl. dead coins (in store); value known at the bar close, so fill next day (S1 fills at the same close: flatters).
- Trades: daily checks; turnover not published.
- Size: paper Sharpe 1.57 long-only, 1.24 long-short at 10 bp, MDD 11-13% at 9-10% volatility, CAGR 16-18%, 2015 - Mar 2025, all in-sample, no funding.
  After publication: nothing found (no live index, fund or replication of this rule). The desk's own similar rule: 0.92 (2021-24), 0.81 (2025-26).
- On the questions: long against long-short: the paper's shorts cost about 0.3 of Sharpe over 2015-25; the desk's shorts paid only in 2025-26. Many coins:
  three sources agree it is flat beyond 10-20 (S1, S2, desk 0.70/0.76/0.67/0.64 for 10/20/30/100). Liquidity filter: S1 finds no size effect in top 100.
  Volume weighting, dispersion or breadth as a state: nothing found. Letting winners run (size fixed at entry): only an unsupported remark in S1: UNTESTED.
- High return: the 16-18% is at a tenth of volatility; 3x leverage is arithmetic, not evidence, and funding on longs is then a large uncharged cost.
- Strongest objection: no honest out-of-sample record; a large part of the history is 2017 and 2020-21; same information as the rule the desk already has, so
  this is a variant and picking it on 2015-25 is selection.

### 2. Short the perpetual after a Binance delisting notice (largest raw effect, least checked)
- Rule to test: notice naming coin X with a live perp -> short at the first price 3+ minutes (realistically next hour or day) later, hold up to 7 days or
  until the perp is closed, small equal size, hedge with BTC.
- Payer: holders who must leave the venue (bots, funds with venue rules, inattentive retail) and market makers withdrawing. Keeps paying because shorting is
  risky and capacity tiny, so arbitrage is weak.
- Trades: the sample has 99 Binance delisting coins in 4.3 years, so about 20-25 a year; hold days; turnover trivial.
- Size: -16% 24h, -35% 7d median of SPOT coins from 3 minutes after (S5), before all costs. How many had a perp, and the drift from the next day: not reported.
- Data: announcement time stamp (Binance announcement pages; terms for automated reading not checked); perp bars and funding (in store). Not in store: notices
  (catalogue co26 "needs data").
- Strongest objection: medians hide squeezes (a search snippet cites FLM +20% on its notice, one case); funding on the short can go to its cap, contracts move
  to reduce-only or settle early; many names have no perp. The effect may be nearly all in the first day and not fillable.

### 3. Short large unlocks of young tokens, hedged, entered about 2-4 weeks before
- Rule to test: scheduled release >= 1% (better >= 10%) of circulating value, to team or insiders, token listed under 1-2 years -> short perp 30 to 14 days
  before, cover by the unlock or within 14 days after, hedge with a basket of similar young coins (not BTC alone).
- Payer: recipients selling or hedging, and holders who do not read the calendar. He keeps paying because vesting is contractual and early investors have gains.
- Trades: a few hundred events a year across tokens (S6: 846 >= 1% in under 5 years, so about 175 a year); hold 2-6 weeks.
- Size: raw month -16% (S6) but against comparable tokens -2.6% (established, noise) and -16% (new): most of the headline is young altcoins falling anyway.
  After costs and funding: nobody reports it. Since 2023: S6's swings appear only from 2024, no decay test.
- Data: NO free point-in-time source found. DefiLlama Pro is paid; today's schedules contain later amendments (value not known then). co26/LT38 stay "needs data".
- Strongest objection: crowded (negative funding nearly doubles before the biggest, S6) and the control removes the effect where coins are liquid enough.

### 4. Fade new listings (short a new perp after day 3-30)
- Evidence: S5 median -9% in 7 days from the notice over 1157 perp listings (not adjusted for market; altcoins fell over much of the sample); S8 finds no age
  effect for trading rules and notes high, fast funding early. A GitHub backtest (2020-23, short day 1, 30 days) was recorded by its author as inconclusive
  (snippet only). Payer: buyers of hype and low-float supply. Data: in store (listing date = first bar).
- Strongest objection: unbounded loss on a short in a 280%-volatility coin; a median is not a mean; funding.
- The desk tested new listings at Kraken only (spot, buy side); Binance perps short is a different question.

### 5. Buying after forced-closing cascades: I would not
- S9: forward 30 days after the biggest liquidation days are weaker than usual on average. Desk co39 b/c (48h after a fall) showed no rebound. 10 Oct 2025 is
  one event. The risk for the trend book is the reverse: auto-deleveraging closes the winning shorts exactly then (S10), leaving longs unhedged.

### 6. Index or treasury companies buying coins: no usable evidence
- Only industry comment (snippets): share prices jumped, the coins did not (Animoca, one example -14% in a month). The wave appears past its peak. Drop.

Supply-growth (emission) cross-section: no paper with a figure found in this search. Cong et al. crypto factor paper found, no dilution result seen. Not shown.

## C. Fills for a small perpetual book
- Fees: 5 bp taker, 2 bp maker (S11). Median half-spread on Binance perps about 1-3 bp, $10k sweep 4-6 bp (S8). So 10 bp a side is a fair, slightly generous
  taker assumption for small orders on Binance; on thinner venues (Bybit sweep about 29 bp, S8) it is not. Ranks 30-60 specifically: no figure found.
- Maker fill rate: no measured report found. Practitioner blogs only (5-30 bp slippage on $10k mid-liquidity alts, no data shown): not evidence.
- Funding: S8 above; young coins pay or charge about 4x more, often every 4 hours.
- Auto-deleveraging: S10. No account statement of a small trader found.
- Altcoin order books were reported still thin a year after 10 Oct 2025 (spot, secondary, snippet: https://cryptobriefing.com/bitcoin-ether-liquidity-rebounds-altcoins-lag/).

## Not found
Out-of-sample or live record of any crypto breakout ensemble; full per-year figures of S1; evidence on convexity sizing, breadth or dispersion states; net of
funding results for delisting, unlock or listing shorts; free point-in-time unlock schedules; fill reports with numbers from small accounts.
