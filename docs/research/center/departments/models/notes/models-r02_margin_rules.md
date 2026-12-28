# models-r02, scout: the exchange's margin rules for a cross-margined coin-perpetual book

29 December 2026. Read marks: full, parts, excerpt (search-engine extract only). Nothing computed.

## Access log
- www.binance.com: robots.txt read (default agent: "Allow: /"; /bapi/, /api/, /fapi/ disallowed). The next step, the terms page /en/terms, answered HTTP 202 with "x-amzn-waf-action: challenge" (28 Dec 2026 23:01 GMT). That is a refusal: **the whole site is ended** (binance.com with its subdomains). No Binance page was opened, live or through an archive. Binance facts below are search-engine excerpts or third parties.
- arxiv.org: robots allows /abs, /pdf, /html (delay 15 s). github.com: robots disallows /raw/, /tree/, /commits/; raw.githubusercontent.com has no robots.txt (404); GitHub Acceptable Use read (sec. 4, 7: scraping defined, excessive bulk activity and spam forbidden; single reads are not). okx.com: robots allows /help; terms (en-eu version, last updated 16 Dec 2026) searched for robot/spider/scrape/crawler clauses, none found. bybit.com: robots.txt answered 403, **site ended**. docs.ccxt.com, freqtrade.io: robots allow all.

## S1. Chitra 2025/2026, "Autodeleveraging: Impossibilities and Optimization", arXiv:2512.01112v3 (16 Feb 2026 stamp), https://arxiv.org/html/2512.01112
Read: parts (small-model reading of the whole HTML in three slices). Author's firm (Gauntlet) sells risk services.
- Binance and most venues rank ADL by the BitMEX formula, profit times leverage; written for Binance's version as leverage times mark/bankruptcy price (sec. 2.4 area).
- 10-11 October 2025 named the largest ADL episode; Binance said to have used ADL much more heavily than Hyperliquid (abstract). No Binance counts, contracts or amounts: "account-level data for Binance's usage of ADL is not public". The episode figures (34,983 executions, $2.1B liquidated, $45.0M-51.7M overshoot) are **Hyperliquid's**, not Binance's.

## X1. Binance ADL FAQ 360033525471 (excerpt only, search extract; not opened)
- Profit %: unrealized profit / |notional|. Effective leverage: |notional| / (wallet balance + unrealized profit). Winners ranked by the product (losers by the quotient). Deleveraged positions close at the **bankruptcy price of the liquidated order**, no trading fee; that price may lie outside the market range. ADL only when the insurance fund cannot take the position.

## X2. 10 October 2025, Binance's own statements as reported by The Block / news sites (excerpt only; Binance announcement not opened)
- About $283 million compensation to Futures, Margin and Loan users who held USDe, BNSOL, WBETH as collateral, window 21:36-22:16 UTC on 10 Oct; reported lows USDe about $0.66, BNSOL $34.90, WBETH $430.65. This is collateral depeg, not ADL; an account holding only USDT margin is not this case.

## X3. Mark price (excerpt only, Binance FAQ 360033525071 and third parties; not opened)
- Median of Price 1 (index adjusted by last funding rate for time to next funding), Price 2 (index + moving average of book mid minus index) and the last contract price. Averaging window shortened over time: 30 min, 5 min, 2.5 min, then 1 min from 5 May 2025. Exceptions: mark may be set to Price 2 in abnormal conditions.

## S2. freqtrade's copy of Binance's tier table (open-source repository, GPL; a third party's snapshot, not the exchange's page)
https://raw.githubusercontent.com/freqtrade/freqtrade/<tag>/freqtrade/exchange/binance_leverage_tiers.json ; tags 2022.8, 2023.1, 2024.1, 2024.7, 2025.1, 2025.10, develop (read 29 Dec 2026). Read with the page reader in slices of 100k characters; nothing stored. Read marks: 2022.8, 2023.1, 2024.1 all slices (small-model summaries); others a few slices. The date is the release's, the snapshot can be weeks older, and changes between releases are not seen. Lead may rule whether this counts as data.
Tier 1 as (rate, up to USDT of notional, max leverage):
| coin | 2022.8 | 2023.1 | 2024.1 | 2025.1 | develop (end 2026) |
|---|---|---|---|---|---|
| BTC | 0.4%, 50k, 125x | 0.4%, 50k | 0.4%, 50k | not read | 0.4%, 300k, 150x |
| ETH | 0.5%, 100k, 100x | 0.5% | not seen | 0.4%, 50k | not read |
| SOL | 1.0%, 50k, 50x | 2.0% (size not read) | 0.65%, 10k (then 1.0% to 50k) | 0.5%, 20k (0.65% to 100k) | 0.5%, 50k, 100x (0.65% to 400k) |
| XRP | 0.65%, 10k (1.0% to 50k) | 0.65%, 10k (1.0% to 50k) | 0.5%, 5k (0.6% to 10k) | not read | 0.5%, 40k (0.6% to 80k, 1.0% to 150k) |
Maintenance amount (cum) is 0 in tier 1; BTC tier 2 cum 50 (2022), 300 (2026); SOL tier 2 cum 750 (2022).

Highest tier-1 rate among USDT perpetuals seen:
- 2022.8 (all slices): 1.2% (1INCH, ANKR); most alts 1.0%. BUSD contracts 2.5%.
- 2023.1 (all): 3.0% (RLC); 2.5% on BNX, CVC, CVX, FTT, KLAY, LIT, MASK, SRM; many alts 2.0%.
- 2024.1 (all): 3.0% (ARK, BICO, GLMR, STRAX); most alts 1.5-2.0%.
- 2024.7, 2025.1 (slices only): 3.0% (GLMR; STRAX).
- 2025.10 (one slice): 5.0% (BAKE).
- develop (18 of 33 slices): **16.7% (哈基米), highest seen**; 10% (1000WHY, COMMON, RVV, UXLINK, VFY, YALA, SLERF; tier 1 up to 10k-60k, max 5x), 8% (ALPACA), many new and small ones 5% (up to about 10k, 10x). Higher rates in unread slices cannot be excluded.

## S3. freqtrade documentation, https://www.freqtrade.io/en/stable/exchanges/ and /leverage/ (read: parts, 29 Dec 2026)
- Binance futures bots need Position Mode "One-way" and Asset Mode "Single-Asset". Cross margin: one balance shared by all pairs; losses on one move the liquidation level of the others. Binance's "Quantitative Rules" can restrict accounts sending many very small orders.

## X4. Liquidation (excerpts of Binance FAQ 360033525271 and third parties; not opened)
- Trigger: margin balance (wallet plus unrealized PnL at **mark price**) below maintenance margin (margin ratio 100%). "Smart Liquidation": all open cross orders cancelled; one large immediate-or-cancel order reduces positions; if the account then meets maintenance after the fee, liquidation ends; otherwise the insurance fund takes over or the position goes to counterparty liquidation, at bankruptcy price.
- Fee: "Insurance Clearance Fee = notional x rate" on the liquidated amount. Excerpt of a Binance help article: USDⓈ-M 1.50% (ETHUSDT and 75x contracts), 2.00% (50x and 20x contracts); BTCUSDT quoted as 1.00% or 1.25% by different sources; third parties give a range 1.25%-2.5%. Current per-contract table ("Trading Parameters Table") not opened.
- **Not found:** which position is reduced first in cross margin.

## X5. Limits and short-notice changes (excerpts only)
- Minimum order notional: 5 USDT general; from 2 Nov 2023 BTCUSDT 100 and ETHUSDT 20 (Binance announcement of that date); BTCUSDT 50 from 14 Apr 2026.
- Open orders: MAX_NUM_ORDERS 200 per symbol. No limit on the number of positions found.
- Tier changes apply to existing positions in recent notices (e.g. 7 Mar 2026, 26 contracts; 30 Oct 2026, 14 contracts; 4 Dec 2026), often hours to days of notice; LUNA May 2022 changes said NOT to affect existing positions; Sept 2022 notice said they do affect liquidation price.
- Binance says it may change leverage, tiers and maintenance margin without further notice in volatile conditions. Delisting: settlement at the one-hour average of the price index, settlement fee equal to taker fee, no new positions shortly before, no insurance fund in the last hour.

## Table: rule | value | source and date | how sure
| rule | value | source and date | how sure |
|---|---|---|---|
| maintenance margin | notional x rate - maintenance amount, per position, by notional tier of each contract | S2 fields (rate, cum); X-search excerpts of Binance pages | high |
| BTC first tier | 0.4% up to 50k (2022-2024), up to 300k (end 2026) | S2 | medium-high |
| ETH first tier | 0.5% (2022-2023), 0.4% (2025) | S2 | medium |
| SOL, XRP first tier | 0.5%-2.0% (SOL), 0.5%-0.65% (XRP); tier 2 up to about 1% | S2 | medium |
| middle coins | 1.0%-2.0% (2022 mostly 1.0%; 2023-24 mostly 1.5%-2.0%) | S2 | medium |
| small / restricted, 2022-2025 | 2.5%-3.0%, one 5.0% (Oct 2025) | S2 snapshots | medium-low (temporary hikes invisible) |
| small / restricted, end 2026 | 5% common; 8%, 10%, 16.7% on a few | S2 develop, 18 of 33 slices | medium |
| account liquidated | margin balance at mark < sum of maintenance margin | X4 excerpt; S3 | high in outline |
| what goes first | orders cancelled, then one IOC reduction; position order unknown | X4 excerpt | low |
| liquidation fee | 1.0%-1.25% BTC, 1.5% ETH/75x, 2.0% lower-leverage; up to 2.5% said by third parties | X4 excerpts, undated | low |
| mark price | median(index with funding term, index + mean basis, last price); basis window 1 min since 5 May 2025 | X3 excerpt | medium; a one-minute spike of last price alone cannot move a median of three by itself, but it does move mark if the book mid moves with it |
| ADL ranking | profit % x effective leverage (notional / (wallet + unrealized PnL)) | X1 excerpt; S1 | medium-high |
| ADL price | bankruptcy price of the liquidated order, no fee | X1 excerpt | medium |
| ADL on 10-11 Oct 2025 at Binance | no contracts or amounts published found; S1 says account data not public | S1; X2 | - |
| position / asset mode | one-way, single-asset (what a bot uses) | S3 | high as a choice; alternatives exist |
| smallest order | 5 USDT; BTC 100 then 50; ETH 20 | X5 excerpts | medium |

## Strictest defensible maintenance rate for small positions, 2022-2026
- **Base: 5% flat on every position** (tier 1, up to about 5,000-10,000 USDT per name). Reason: at or above every first-tier rate seen on USDT perpetuals in the snapshots 2022.8 to 2025.10 (maximum 3%, one 5%), with room for temporary hikes that snapshots do not show, and equal to the usual rate of new small contracts at end 2026. It is a choice of mine, not an exchange rule.
- **Stress: 10%**; absolute highest seen 16.7% (one contract, end 2026, unread slices may hold more).
- More faithful: per coin and year from S2 (tags exist for every freqtrade release); needs the lead's ruling on using that file as data (GPL repository copy of an exchange table obtained by its maintainers).

## Unknown after this search
Which position cross margin reduces first; current and historical liquidation-fee table; temporary tier changes between snapshots (2022 LUNA and FTT weeks especially); Binance's own ADL numbers for 10-11 Oct 2025 (which contracts, how much); whether the ADL formula or price changed after Oct 2025; any limit on the number of positions; multi-assets mode collateral haircuts; minimum notional history of other coins.
No page or post read carried instructions aimed at the reader, apart from the search tool's own reminder to list sources.

## Sources (opened)
https://arxiv.org/html/2512.01112 ; https://raw.githubusercontent.com/freqtrade/freqtrade/develop/freqtrade/exchange/binance_leverage_tiers.json (and tags named in S2); https://www.freqtrade.io/en/stable/exchanges/ ; https://www.freqtrade.io/en/stable/leverage/
Excerpt only (search results, not opened): binance.com FAQ 360033525471, 360033525271, 360033525071; announcements named in X5; news reports on the $283 million compensation (tradingview.com/news/the_block..., coinedition.com).
