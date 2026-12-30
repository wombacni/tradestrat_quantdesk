# events_flow-r05 scout: what size after exchange flows? (30 Dec 2026)

Status: DONE. Nothing computed from prices. Marks: [full] / [part] / [abstract] / [excerpt] (search snippet or WebFetch summary) / [memory].
**Short answer: no source read gives a later-day or later-week size for token exchange inflows in the cross section.** The one large token study is SAME-DAY.

## Sources

| # | Source, URL, read | Sample | Measured | Horizon, lag flow to return | Size | Costs |
|---|---|---|---|---|---|---|
| S1 | Benedetti, Rodriguez-Garnica 2025, JIMF 158:103408; author manuscript https://repositorio.comillas.edu/bitstreams/12a5a291-91fa-475c-9ce1-16486c8eb81b/download [full; online appendix not read] | 498-512 Ethereum tokens on CoinMarketCap, to 10 Jun 2021; CEX and DEX addresses together (2,320) | deposit share of exchange volume (TSPR) and of exchange transfers (AIR); panel, token fixed effects | 1 day, **SAME day** (return = close/open of the UTC day of the flows) | Table 3: TSPR -0.021; Table 4: AIR -0.019/-0.020; Table 5 both: TSPR -0.015/-0.016, AIR -0.007; p<0.001 (AIR in T5 p 0.04); "standardized" coefficients; R2 0.014-0.017 | none |
| S2 | Chi, Chu, Hao, June 2025, https://arxiv.org/pdf/2411.06327 [full text; table pages read] | BTC, ETH, USDT only; 16 Dec 2017 to 20 Jan 2023; data vendor not named | hourly net inflow (USD m) to later return and volatility | next 1-6 h, flow before return | ETH netflow, t: 1h -5.8/-6.0, 2h -2.0/-2.1, 3h -1.8/-2.1, 4h -2.5/-2.6, 6h -3.8 (Table 2B); R2 0.001-0.002. BTC: nothing except 4h, POSITIVE (t 2.0). USDT inflow raises BTC/ETH 1-2 h: +0.11% ETH per USD 100m (t 5.9) | only in an ETH option case study |
| S3 | Ante, Fiedler 2020, BRL working paper 9, https://www.blockchainresearchlab.org/wp-content/uploads/2020/03/Market-Reaction-to-Large-Transfers-on-the-Bitcoin-Blockchain-Do-Size-and-Motive-Matter-BRL-Working-Paper-9.pdf [full] | 2,132 BTC transfers >=500 BTC, Sep 2018 to Nov 2019 | event study, hot-wallet deposits n=612 | minutes around confirmation | CAAR -15..0 min -0.029% (t -1.9); 0..15 min +0.009% (t 2.45); no size effect (Table 2) | none; authors: likely below fees |
| S4 | Presto Labs (trading firm research), Chung, Ha, 10 Jan 2025, https://prestolabs.io/research/whale-alerts-are-they-tradable [part: figures are images] | BTC, ETH, SOL; deposits to Binance >= USD 8-20m; 2021 to 27 Dec 2024; Arkham labels, VC and market-maker subset | max drawdown after deposit | 1 h, 6 h after | R2 0.0017 to 0.054 in 12 cases; VC/MM barely better; "not tradable". No coefficients | none |
| S5 | zty05070242, GitHub whale-signals, https://github.com/zty05070242/whale-signals [excerpt] code, no data snapshot | ETH, 646k transfers > USD 1m, 2023 to Jul 2026; address labels of TODAY | hit rate of a fall minus matched base rate | 1 h to 6 months after | deposits: +0.1 pp 1h, -0.05 6h, +1.3 24h, +1.4 3d, +1.6 1w; by year 24h -0.2, +0.9, +1.8, +3.9 (2023-26) | none; no dependence-robust test |
| S6 | Hoang, Baur 2022, J. Banking & Finance 144:106622; summary https://quantpedia.com/bitcoin-returns-and-volatility-predicted-by-bitcoin-exchange-reserves/ [excerpt; paper not read] | BTC, 20 exchanges (CryptoQuant), Jan 2016 to Jun 2021 | daily change of exchange reserves | same day and later days | negative at "all horizons"; no number seen. Extreme negative returns are followed by HIGHER reserves next day | none |
| S7 | Khandelwal, Nadler and others 2020, NeurIPS workshop, https://arxiv.org/pdf/2110.14346 [part] | BNB, OMG, TRX on exchanges; years not seen | time-varying VAR, inflow and return both ways | not stated | no figure: inflow to return "erratic and weak", return to inflow structural | none |
| S8 | Hazen, Jagtiani, Mester, Philadelphia Fed WP 26-42, Sep 2026, https://www.philadelphiafed.org/-/media/FRBP/Assets/working-papers/2026/wp26-42.pdf [excerpt] | BTC, ETH, WBTC, Whale Alert signals | behaviour of small wallets; volatility | 15 min, 24 h | small BTC wallets follow within 15 min; no profit test | - |
| S9 | Saggu 2022, Finance Res. Letters 49 (abstract line on https://whale-alert.io/academic-research.html, a vendor page) [excerpt] | Tether MINTING, not deposits | BTC after Whale Alert tweet | minutes | reaction comes with the tweet; no figure seen | - |
| S10 | Magner, Sanhueza 2025, Finance Res. Letters 85 (same vendor page; paper not read) [excerpt] | Whale Alert BTC transfers, 15 largest coins | TVP-VAR | 1, 6, 24 h | "contagion" at 6 and 24 h; no sign or size seen | - |

## For
- S1: the sign is as the idea says, for volume and for count of deposits, in 498 tokens, three market benchmarks. It is the only token cross-section found. But it is a panel within tokens (fixed effects), not a ranking of coins.
- S2: for ETH the netflow comes first and the fall follows within 1-6 hours, five horizons, with the last return controlled.
- S5: the sign of the 24h to 1w edge for ETH deposits grows from 2023 to 2026 (no decay seen there). Hit rates, not money; overlapping windows.
- Supply side [memory]: team, fund and unlock wallets must send to an exchange or a market maker to sell; a price-insensitive seller is plausible. No study of such deposits found.

## Against
- **Same day is not later.** S1's return runs over the same hours as the flows: a fall that causes deposits looks the same as deposits that cause a fall. Its lagged versions are only in online appendix A.5-A.8 ("stable", not read; no figure).
- **DEX mixed in (S1).** A transfer into a DEX pool IS the sale, so price and "deposit" move together by construction. My reading, not the authors'.
- **S1's numbers are not a size.** Daily return: mean 1.5%, sd 60%, max 19,350% (Table 1B), no trimming reported. Turning -0.021 into "1.3% a day per sd" would be my own arithmetic on outliers: do not use it.
- **Reverse causality:** S6 (falls, then reserves rise next day), S7 (returns drive inflows, not the reverse). Also in S1: activity and volume are positively tied to the same day's return.
- **Tiny:** S3 hundredths of a per cent; S4 explains 0.2-5% of 1-6 h drawdowns even for USD 8-20m deposits and for VC/market-maker wallets; S2 R2 0.1-0.2%.
- **Deposits as margin or collateral** (S3 offers it to explain the POSITIVE move after hot-wallet deposits; S2 finds BTC netflow positive at 4 h).
- **Look-ahead in labels:** S5 says so for itself; S1 and S3 use address lists without dates. Vendors add labels later and restate history [memory].
- **S2's printed ETH coefficient cannot be right in its stated units** (-0.017 per USD 1m, return as decimal = -170% per USD 100m): my check. Use its signs and t-values only.
- Decay after 2021: S1 ends June 2021 and says so; nothing for tokens after it.

## How fast
- Minutes (BTC): the move, if any, is around the confirmation block, partly BEFORE it (S3, -15..0 min); it flips within 15 minutes. Mempool watchers come first (S3's guess).
- Retail follows public whale alerts within 15 minutes (S8, BTC; not ETH).
- Hours: ETH netflow 1-6 h (S2); 1-6 h drawdown barely related (S4).
- Days to a week: only S5 (ETH, +1.3 to +1.6 points of hit rate). For tokens: nothing.
- Who takes it first: Whale Alert, Arkham, Nansen, CryptoQuant sell exactly this in real time [memory]; no study measured how much they or market makers take. No tweet-return study for DEPOSITS with a size was found.

## Not found or refused
- Not found: later-day or later-week effect for tokens; any long-short or long-flat portfolio sorted on inflows; t-values for a lagged token effect; events around single deposits of founders, funds, unlock recipients or market makers (only a single-case Arkham report on ICP, search snippet, no test); altcoin results from Glassnode, CryptoQuant, Kaiko or Nansen with a method (only counts of deposits in news).
- Not looked at or not read: Aloosh, Ouzan, Shahzad; Griffin and Shams (about Tether issuance, not token deposits [memory]); Makarov and Schoar [memory: exchange flows and price gaps, not token returns]; Cong and others (no exchange-flow factor seen in snippets); Hoang-Baur and Magner full texts; S1 appendix.
- Refused: investigadores.uandes.cl 403 (site ended). Not available: arxiv.org/html of 2411.06327 (404), one ideas.repec.org page (404, wrong address). Not requested: ssrn.com and the other closed sites; sciencedirect.com.
- No instructions to the reader seen on any page. PDFs saved by the fetch tool were turned into text in the scratch folder. robots.txt looked at for comillas only (no ban on the path).

## My own sentence (a GUESS, not a source)
An honest rule on the cross section of tokens (short large fresh CEX deposits, long matched coins without, one week) should expect **0 to 50 basis points a week before costs, central guess about 20**, with low confidence: perhaps even odds that the true figure is under the pair's own cost (2 x 0.13% = 0.26% a week at full turnover, before funding). Nothing read can tell 0 from 1% a week. A first test should therefore measure lag 1 (flows of day t-1, position from the close of day t) and the return BEFORE the deposit beside it, with CEX addresses only and labels dated where possible.
