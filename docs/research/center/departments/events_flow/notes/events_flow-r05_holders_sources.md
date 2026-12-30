# events_flow-r05: on-chain holders, what the sources give (scout, 30 December 2026)

Weekly figures, gross of costs; no sort here deducts costs. "part" = data section and the named tables.

| key, source, how much read | sample | measure and sort | long-short %/week (t) |
|---|---|---|---|
| A. Cong, Karolyi, Tang, Zhao 2022, conference draft of the Management Science paper, [ABFER](https://abfer.org/media/abfer-events-2022/annual-conference/papers-investfin/AC22P3048_Value-Premium-Network-Adoption-and-Factor-Pricing-of-Crypto-Assets.pdf), part | 616 coins with IntoTheBlock data, 2014-01 to 2021-01, CoinMarketCap prices | total addresses / mcap; addresses with balance / mcap; on-chain volume / mcap; VW quintiles, weekly | -0.8 (0.8); -0.5 (0.5); +1.4 (1.0). **None works** (Table A3) |
| A | same | growth (log first difference, weekly) of addresses with balance; of total addresses; top minus bottom quintile, VW | +4.0 (2.8); +2.8 (2.0) (Table 5). Volume growth -1.2, -1.7, n.s. (A4) |
| B. Liu, Tsyvinski, Wu 2021, "Accounting for Cryptocurrency Value", [Cowles](https://cowles.yale.edu/sites/default/files/2022-10/onchain_v18.pdf), part | 127 coins, Glassnode, 2018-02 to 2021-06, no stablecoins; dead coins not stated | log(price / new addresses per coin), low minus high, VW quartiles, weekly | +1.9 (3.6), Sharpe 2.0 a year; EW +1.6 (3.6); 3-factor alpha VW 1.9 (4.1), EW 1.3 (3.0) (Tables 11, A.7) |
| C. Borri, Liu, Tsyvinski, Wu, [arXiv 2510.14435v4](https://arxiv.org/pdf/2510.14435), part | coins over 1m USD, dead coins in, 2014 to 2025-09 | price / new address, VW quintiles (sign: high minus low) | full -3.5 (3.5); **2020 on -2.3 (2.3)** (Table 2). Text says the address data are those of B (ends 2021-06): check how far this column really reaches |
| D. Gao, Schweizer, undated working paper, [ECGI](https://ecgi.global/sites/default/files/Paper%3A%20Cross-Sectional%20Return%20Predictors%20of%20Utility%20Tokens.pdf), part | 1,031 ERC-20 tokens over 1m USD, "active" ones on CoinGecko (survivors), Etherscan, 2016 to early 2022 | 7-day mean unique active addresses / mcap, z-score, quintiles, high minus low | VW +3.0 (3.7); EW +4.3 (5.9) (Table 10). Transaction value / mcap: -0.7, -0.3, nothing (Table 9) |
| E. Fieberg, Liedtke, Zaremba 2024, IRFA 94, [abstract](https://ideas.repec.org/a/eee/finana/v94y2024ics1057521924001509.html), abstract (summary by fetch tool) | crypto anomalies under costs and limits; on-chain not mentioned | | size and volume effects come from micro caps; momentum survives in large coins, costs eat into it; effects weaken over time |

Definitions, small print. A has two "value" measures; the one that makes its factor (VAL, 4% a week, t 5.6) is **minus the past 52-week return**, not addresses. A's network factor (30/40/30, VW) has alpha 3.0% (t 1.8) on market, size, momentum, value (Table 8).
A's on-chain sorts are value weighted only, no equal weight, no Sharpe, no subperiods seen. Its sample filter is "as before"; minimum size of the on-chain set not read clearly; dead coins not stated. B: Sharpe weekly 0.257 / 0.292 in the two halves, returns 1.8 / 1.9 (A.3); no size floor seen.

## What is left among tradable coins
- Large coins, ERC-20 (D, Table 11, size then NTM, VW): high minus low by size quintile small to big: 10.7, 5.3, 3.6, 3.3, **0.9 (t 1.3)**. The biggest fifth (roughly our universe) shows nothing significant.
- Large coins, all kinds (B, A.5): top 30 by cap, terciles, VW: +1.5 (2.8), 3-factor alpha 1.5. Against D, but it includes own-chain coins, ends 2021-06 and uses new, not active, addresses.
- Value among large coins with price as value (A, Table 4): 52-week reversal gives 5.7 in all coins, 1.7 (1.4) above 1m USD, 0.8 (0.9) in the biggest fifth.
- Tokens against own-chain coins (A, Table 11, address-balance growth, VW): platform +1.9 (2.0), general payment +2.0 (1.1), product -2.2 (0.8), security -2.6 (1.0). A's categories are economic, not "lives on Ethereum". No network test by size.
- Coins with a perpetual, or after shorting costs: **no source**.
- Which leg, B (3-factor alphas, Table 11): short side (high price / new address) -1.5 (3.9), long side +0.4 (1.6); EW -1.2 (4.1) against -0.1. So the SHORT of expensive coins.
- Which leg, C (2020 on, raw excess): cheap quintile 3.0, expensive 0.7, market 1.26: here more from the long side. D: high NTM 3.1, low -0.3 (VW raw): long side. No agreement; B's is the only risk-adjusted one.
- Cost of arbitrage (B, Table 14): 2.7 in hard-to-trade coins, 1.5 in the others (split at the median; still both significant).
- Persistence (B, Table 12): value effect 1.9 at 1 week, 1.2 at 12, 0.5 (n.s.) at 28; slow signal, lower turnover possible.

## Value against reversal
- No test with 52-week or other long past returns controlled was found. B (Table 15, Fama-MacBeth) keeps price/new-address at -0.3 (t 2.6) with size, beta and momentum; momentum is, by the family's convention, short-term (**from memory**; B's appendix definition not seen).
- A's A/M ratios (which also divide by price) earn nothing while 52-week reversal does: in A, addresses over price is not reversal in disguise, and is not a premium either.

## Against
- The one token-only source with large-coin split (D) finds the effect gone at the top; B and C measure NEW addresses, D and A other counts, and A's version of D's ratio fails in the same years. The sign depends on the recipe.
- D keeps only tokens still active (survivorship), which favours the long leg of a "cheap" sort.
- Washed counts: after the Fusaka upgrade, Coin Metrics puts stablecoin dust at 26% of daily active Ethereum addresses, 15-20% before ([report](https://coinmetrics.substack.com/p/state-of-the-network-issue-349?open=false), search summary only); one researcher finds two thirds of new addresses in a week of January 2026 first got under 1 USD (same search). After our 2021-2024 window, but it hits a live version.
- Airdrop farming: nine airdrops, up to 66% of tokens sold quickly; Arbitrum's activity spike did not last ([Messias, Yaish, Livshits](https://arxiv.org/abs/2312.02752), abstract).
- Exchange sweeps and deposit addresses counted as users: no study found. That every deposit address counts as holder or new address is reasoning, **from memory**.
- Decay: C's value spread fell from -3.5 (full) to -2.3 (2020 on), size from -2.3 to -0.9. Nothing clean for 2022-2024 alone.
- All address effects rest on samples ending mid-2021 or early 2022; 2021 was a bull market (E: abnormal returns mostly in bull markets).

## Not found or refused
- research.birmingham.ac.uk (Sakkas, Urquhart 2024, "Blockchain factors"): its robots.txt answered with a bot check; site not touched again, paper not read (search summary only: a network-distribution factor).
- Published Management Science version of A: not read; its figures may differ from the draft. The lead's Cowles link is paper B, not A.
- Not found: a replication on 2022-2024, any test on coins with a perpetual, any net-of-cost figure for an address sort, a Sharpe for A or D.
- No instruction aimed at the reader was seen in any page or paper.

## Guess
My guess, not a sourced figure: among about 70 liquid Ethereum tokens in 2021-2024 an honest rule should expect about **0 to 0.5% a week before costs** long-short for addresses against market value (centre near 0.2-0.3, zero quite possible), and nothing that can be told from zero for address growth; the published 2 to 4% comes from broad, small-coin, mostly pre-2022 samples.
