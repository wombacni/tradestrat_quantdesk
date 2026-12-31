# masters-r10: pools that take the other side of perpetual traders

Scout note, 1 January 2027. No return was computed. No data rows were loaded.

**Marks:** **F** read in full; **E** excerpt or parts only; **S** search summary only (page not opened, figures unchecked); **M** from memory.
Returns, fee yields and pool results of 2025 and 2026 are left out on purpose, also where a summary showed them.

## Short answer

**I found no measured answer to the question.** No source gives the result of a pool share against its own coins, hedged, after costs, over the whole time to the end of 2024. What exists: GMX's own comparisons (self-reported, short windows), one JLP trader-profit figure for eight months of 2024, one theory paper, and several hedged vaults that were paused or closed. The raw series to compute it exist for GMX (section 5).

## 1. How it works and pays

| Pool | Counterparty | Share of fees to holder | What backs the share | Exit |
|---|---|---|---|---|
| GLP, GMX V1 (Arbitrum 2021, Avalanche 2022; closed July 2025) | pool takes all trader profit and loss | 70% (30% to GMX stakers) [S] | basket of BTC, ETH, other coins and stablecoins with target weights [S] | 15 minute wait after mint [S]; mint/burn fee moves with the basket weights [S] |
| GM and GLV, GMX V2 (from August 2023) | each market's pool is counterparty of that market; GLV is a vault of GM pools | 63% to pool, 37% protocol [F] | usually half long coin, half USDC; synthetic markets (e.g. DOGE) are backed by ETH or BTC and USDC; newer single-token and USDG pools [F] | no lock stated; selling blocked if reserves or trader PnL limit would be breached [F] |
| JLP, Jupiter (Solana, 2023 [M]) | pool is counterparty of SOL, ETH, BTC markets | 75% of fees (opening, closing, price impact, borrow, swap, mint/burn), 25% Jupiter [F]. Earlier 70% [M] | SOL, ETH, wBTC, USDC, JupUSD (the last is new) [F] | burn any time; fee 0.20% base, up to about 1% more; AUM cap [F] |
| HLP, Hyperliquid (May 2023 [S]) | a vault run by the exchange's own market-making and liquidation strategies, not a plain pool | share of trading fees plus strategy result; exact share not stated on the page [F] | USDC [F for USDC in Earn, M for deposits] | 4 day lock after last deposit [F] |
| Gains gToken vaults (2021 [M]) | vault of one asset is counterparty for trades in that collateral | borrowing fee goes to the vault's buffer; fee table shows 15% to the vault [E] | one asset per vault (gUSDC, gDAI, gETH, gGNS, gBTCUSD) [F] | withdrawal request, 1 to 3 epochs of 3 days [F/S] |

Notes, with sources:

- **GMX V2 token price** = (pool value + net pending PnL of traders) / supply, with a cap `MAX_PNL_FACTOR` on the PnL part (config default 90% for deposits, 70% for withdrawals [E, config/markets.ts in gmx-synthetics]). Pool value includes accumulated borrowing fees. [F] GMX Docs, "Providing liquidity", https://docs.gmx.io/docs/providing-liquidity
- **V2 fees to the pool:** trading, swap, borrowing and liquidation fees [F]. Borrowing fee 63/37 [F] (https://docs.gmx.io/docs/trading/fees). Liquidation fee 0.20% to 0.45% of position size; what is left of the collateral goes back to the trader [F] (https://docs.gmx.io/docs/trading/liquidations).
- **V2 funding** goes from one side of traders to the other, not to the pool [F] (fees page).
- **V2 price impact** is held in a separate impact pool; the default distribution rate to the market pool is 0 [E, markets.ts]. So it does not reach the holder at once.
- **Fee split history:** governance vote of 12 to 19 July 2023 set V2 at 63% pools, 27% stakers, 10% treasury (Chainlink paid out of it; another write-up says 8.2% + 1.2%) [S]. 70% was V1. The 63% still stands on the docs page today [F]. October 2024 change moved the stakers' part into buybacks, not the holders' part [S].
- **V1 funding:** V1 had a borrowing fee only, no funding between traders [M]. Fee share to GLP [S].
- **The holder's exposure is not just the coins in the pool.** The pool is short whatever traders are net long. GMX's docs say a hedger must hedge the open-interest imbalance too, and that the method depends on a chain setting [F, providing-liquidity, "Hedging open interest imbalance"]. So a short equal to half the deposit is not a full hedge.
- **Where the official text puts the risk** [F]: smart contract; counterparty (trader profits come out of the pool); bridged or pegged tokens; open-interest imbalance; in GLV also shift exploitation, illiquid GM tokens, negative market value. Known-issues page adds keeper, sequencer and timestamp risks [E] (https://docs.gmx.io/docs/api/contracts/known-issues). In synthetic markets the pool may not be able to pay if the traded coin rises much more than the backing coin [F].
- **JLP risks** named by Jupiter: coin prices, trader profits, smart contract, opportunity cost in bull markets [F] (https://docs.jup.ag/user-docs/earn/jlp/earn).
- **Gains:** vault share price = 1 + accumulated fees - max(0, accumulated trader PnL); buffer above 100%; GNS is minted to refill an undercollateralised vault [F] (https://docs.gains.trade/liquidity-farming-pools/gtoken-vaults). A USDC vault share holds no coins, so it needs no coin hedge.
- **HLP** [F] https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/protocol-vaults . Strategy closed, run by one listed operator [F in Chitra 2025]. It is a market maker, so its result is not a clean "fees plus trader losses".
- **GMX-Solana** is a further GMX deployment [F, GMX API docs]; see events.
- **Synthetix** (SNX stakers as counterparty) is older but the stake is in its own token; not followed further [M].

## 2. Result of the holder against the pool's own coins (the deciding question)

| Finding | Period | Against what | Costs, hedge | Source, mark |
|---|---|---|---|---|
| Average "performance" of all GM pools 15.64%; top SOL +37.31%, XRP +23.53%, ARB +20.78% | GMX STIP incentive period, late 2023 to early 2024 [M for dates]; summary does not say if annualised | a swap-pool (constant product) holding of the same two tokens | before the holder's costs; no hedge; incentives may distort | GMX STIP report on forum.arbitrum.foundation [S]. Written by GMX. Forum closed to us |
| GMX's official benchmark: GM price minus `GM_start x sqrt(price ratio A x price ratio B)`, annualised | method | geometric-mean basket, not a 50/50 hold | - | GMX Docs, providing-liquidity [F] |
| Pools "yielded approximately 40% in 2024" | 2024, all pools together (GMX, Jupiter, Hyperliquid, dYdX) | nothing: includes the coins' rise | unhedged | Chitra (Gauntlet, sells risk and vault services), 2025, "Perpetual Demand Lending Pools", https://arxiv.org/abs/2502.06028 [E] |
| Same paper: a delta hedge helps the Sharpe ratio if fees cover the cost of the hedged delta; says hedged positions have had success in practice | theory | - | no empirical hedged result | [E] |
| JLP: trader net profit about 3.7 million dollars against about 136.8 million fees to JLP | January to August 2024 | - | - | zengineer.blog, "JLP Deep Dive" [S] |
| JLP: traders net +6.85 million over about three months | mid 2024 | - | - | bidclub.io / X post by Thor [S] |
| JLP docs: in strong bull markets the share can lag holding the coins | statement | - | - | Jupiter docs [F] |
| GLP lagged the basket by 5 to 15% late 2021 (traders winning) | late 2021 | basket | no hedge | blog, via search summary [S], weak |
| GLP ahead of basket by 3.4% (3 million dollars) | to March 2022 | basket | no hedge | thread on rattibha.com [S], weak |
| GLP ahead by "more than 30%" in June 2022 | 2022 fall | basket | no hedge | newsletter via summary [S], weak |
| GLP about -13% with about 16% yield, drawdown to -35% | 2022 to date | dollars | unhedged | article on Rage Trade vaults [S] |
| GMX V2 trader PnL -9.54 million dollars (traders lost) | undated | - | - | OurNetwork round-up, from Dune [S] |
| GMX V1 traders: about -11 million (2022), "-20 million" later; a third piece -44.4 million on Arbitrum, September 2022 | 2021-2022 | - | sources disagree | blogs and LinkedIn [S], not usable |

**Fees and size in dollars**

| What | Value | Date | Source, mark |
|---|---|---|---|
| GMX protocol gross revenue (not GLP alone) | 2021 Q3 1.02 m; 2022: 27.7, 23.8, 30.2, 34.5 m (about 116 m); 2023: 51.6, 38.9, 13.4, 28.7 m (about 133 m) | calendar quarters | DefiLlama via search summary [S]; sums are the summary's; 2021 Q4 missing |
| GMX V2 "margin fees" | 2024: 21.07, 19.00, 13.67, 23.64 m | quarters | same [S] |
| GMX V1 cumulative fees | 302.6 m (Arbitrum 230.6, Avalanche 72.0) | all time | same [S] |
| GMX V1 + V2 cumulative fees | 390 m | 27 December 2024 | Chitra 2025 [E] |
| Jupiter / HLP / dYdX MegaVault cumulative fees | 445.5 / 58 / 4.25 m | 27 December 2024 | Chitra 2025 [E] |
| GMX peak TVL | nearly 700 m | May 2023 | articles [S] |
| GM pools / GLP size | 284 m / 219 m | about 6 January 2024 | GMX post on X [S] |
| GM pools TVL under incentives | from 80 m to over 400 m | late 2023 to 2024 | GMX STIP addendum [S] |
| GMX pool / JLP / HLP / MegaVault size | 650 m / 1.5 bn / 350 m / 65 m | December 2024 | Chitra 2025 [E] |
| All such pools together | under 750 m to over 2.5 bn | during 2024 | Chitra 2025 [E] |

The holder's part of a fee figure is 70% (V1), 63% (V2), 75% (JLP). Annual GLP fees and year-end GLP size for 2021 to 2024 were **not found** as such.

**Hedged vaults (people who tried the strategy)**

| Vault | What happened | Mark |
|---|---|---|
| Umami USDC vault (hedged GLP, 2022) | paused late August 2022 after losses; hedge with leveraged tokens did not track; later a version 2 | [S] |
| Rage Trade delta-neutral GLP vaults | hedge on Aave; a code review (yAudit, December 2022) said not delta neutral; both GLP vaults later deprecated; project winding down October 2025 | [S] |
| Jupiter "JLP Delta Neutral" | discontinued, funds returned | [E] Jupiter docs index and search summary |
| Gauntlet hedged JLP on Drift | exists since about 2024 [M]; no result read (site closed to us, see end); Drift was drained April 2026 [S] | [S/M] |
| Neutra, Vovo, GMD, Jones jGLP, Abracadabra MIM on GLP | no result found | - |

No realised hedge cost of any of these was found. A short in ETH/BTC perpetuals usually receives funding, a short borrowed on a lending market pays interest [M]; the desk's funding data can say what it was.

## 3. Risk of total loss

### 3a. Events

| Date | Pool | What | Dollars | Share of pool | Holders got back | Mark |
|---|---|---|---|---|---|---|
| 8 June 2022 | ApolloX | trading-rewards contract exploited | about 1.5 m in APX | 0 for LPs | users unaffected | [S] |
| May 2022 | Perpetual Protocol v1 (insurance fund, not an open pool) | bad debt, halt | over 2 m | - | balances paid from 1 June 2022 | [S] |
| May 2022 | Drift v1 (virtual AMM, insurance fund) | shortfall | 14.5 m short | - | traders repaid in full with outside money from 27 May 2022 | [S] (Drift post-mortem) |
| September 2022 | GLP Avalanche | AVAX price moved on other venues, traded without impact | about 0.57 m | not known | nothing found | [S] |
| October 2022 | Mango (lending and perps; not a counterparty pool) | own-token manipulation | 114 to 116 m | most of the venue [M] | 42 m reimbursement plan plus returned funds | [S] |
| May 2023 | Level Finance | referral contract drained | about 1.1 m in LVL | 0 for the pool (team) | not needed | [S] |
| 12 March 2025 | HLP | large ETH long withdrew margin, HLP inherited it | about 4 m (other: 3.23 m) | about 1% to 2% [M] | no refund; stays in vault | [S] |
| 25 March 2025 | Abracadabra lending on GM tokens | liquidation bug in the borrower, not in GMX | 13 m | 0 for GM holders | - | [S] |
| 26 March 2025 | HLP | JELLY squeeze | open loss up to 12 to 13.5 m | - | validators delisted and settled; small gain | [S] |
| April 2025 | KiloEx | price oracle | 7 to 8.4 m | not known | attacker returned it within 4 days; vault refilled | [S] |
| 9 July 2025 | GLP Arbitrum | re-entrancy in V1 | 40 to 42 m | not established; a summary speaks of burning GLP worth 29% of the supply [S] | about 44 m paid in August 2025 as GLV tokens (about half coins), incl. 2 m from the treasury; V1 closed; Avalanche not drained | [S] |
| 10-11 October 2025 | Lighter LLP | crash day, outage | about 21.5 m | 5.35% (other source: about 10%) | none found | [S] |
| 12 November 2025 | HLP | POPCAT manipulation | about 4.9 m | under 1% | none | [S] |
| 1 April 2026 | Drift (perps exchange; admin keys taken over) | vaults drained | 280 to 285 m | TVL about 550 to under 250 m, over half | insurance fund said untouched; repayment of others open in what I saw | [S] |
| May 2026 | Boost (small) | bad debt | about 38 ETH | - | - | [S] |
| 15-16 July 2026 | Ostium OLP | oracle signer key taken, false prices | 18 to 23.75 m | about 28% to 38% of 63 m | open at last report | [S] |
| 5-6 December 2026 | GMX-Solana | arbitrage of order execution against cancel | net 0.42 m (gross 0.83 m) | not known | 0.41 m repaid by GMX treasury, rest by token | [S] |

Zero direct loss to pool holders in the lending, rewards and referral cases; they are listed because they hit the name.

### 3b. Pools for a rate (at least 10 million dollars at some time)

Start and size mostly **from memory**; do not use for a rate without checking.

| Pool | Start | End | Event with loss to holders |
|---|---|---|---|
| GLP Arbitrum | 09/2021 | 07/2025 | 2025 (made whole) |
| GLP Avalanche | 01/2022 | 07/2025 | 2022 (small) |
| GMX GM/GLV Arbitrum | 08/2023 | alive | none found |
| GMX GM Avalanche | 08/2023 | alive | none found |
| Gains DAI/USDC vault | 12/2021 | alive | none found |
| HLP | 05/2023 | alive | 2025 x2 (small) |
| JLP | 10/2023 | alive | none found (not searched hard) |
| dYdX MegaVault | 11/2024 | alive | none found |
| Synthetix debt pool / perps LPs | 2021 | changed, partly ended | staking and stablecoin trouble 2025, not read |
| MUX MUXLP | 08/2022 | unknown | none found |
| Level LLP | 12/2022 | faded | none to LPs |
| HMX HLP | 06/2023 | unknown | none found |
| ApolloX / Aster ALP | 2023 | alive | none to LPs found |
| Vertex VLP | 11/2023 | wound down July-August 2025 [S] | none found |
| Ostium OLP | 2024 | hit 2026 | yes |
| Avantis USDC vault | 02/2024 | alive | none found |
| Lighter LLP | 2025 | alive | yes, 2025 |

Counts from these dates (script, whole months): **firm core of 8** (GLP x2, GM x2, Gains, HLP, JLP, MegaVault): **15.3 pool-years to end 2024**, 28.3 to end 2026. **All 17 rows:** 16 pools and 29.6 pool-years to end 2024; 59.2 to end 2026. Alive pools are counted to the cut date.

Left out because size is unsure [M]: Drift v2 vaults, Zeta (closed May 2025 [S]), Vela (closed 2026 [S]), KiloEx, Flash Trade, Adrena, Mummy, Morphex, MetaVault, BMX, Tigris, Cap, Pika, Deri, Hubble, Polynomial, Kwenta, Merkle, Paradex vault, edgeX, GMX-Solana. GMX forks on Fantom also lost when the Multichain bridge failed in July 2023 [M]. The list is **not complete**; small dead pools are the ones most likely missing, so a rate from it would be too kind.

Events that took a loss out of an open pool, in the 17 rows: GLP Avalanche 2022 (to end 2024); GLP Arbitrum 2025, HLP 2025 twice, Lighter 2025, Ostium 2026. Total loss of a pool: none found. Largest share lost by holders and not repaid: Ostium (open), Drift 2026.

## 4. Costs for 25,000 dollars

| Cost | Figure | Mark |
|---|---|---|
| Gas on Arbitrum per action | cents | [M], not found |
| Keeper (execution) fee | actual gas of the keeper; surplus refunded | [F] GMX fees and contract-fees pages; dollar size [M] cents |
| GM deposit / withdrawal fee | a percentage of the amount (`DEPOSIT_FEE_FACTOR`, `WITHDRAWAL_FEE_FACTOR`) [F, contract fees page]; value: 0.05% or 0.07% by effect on balance, like swaps [M]; one course example 0.07% [S]. Swap 0.05/0.07% [F] | |
| GM shift between pools | no deposit/withdraw fee, price impact applies | [F] |
| GM deposit price impact | positive or negative by effect on the pool's two sides; depositing both tokens in the pool's ratio avoids it; none in single-token pools | [F] |
| GLP mint/burn | moved with basket weights [S]; about 0.25% base, range about 0 to 0.75% | [M] for numbers |
| JLP mint/burn | 0.20% base, up to about 1% more | [F] |
| Gains | exit delay rather than fee | [F] |
| Hedge elsewhere | fees and funding on the short, margin money tied up, rebalancing as the delta moves with trader positions | [M] |

## 5. Data (documentation read only; no rows requested)

**GMX V2, public index without key**

- GraphQL: Envio, `https://gmx-io-628c7d7.dedicated.hyperindex.xyz/v1/graphql` (every query needs `chainId`, at most 1,000 rows); Subsquid being shut down. [F] https://docs.gmx.io/docs/api/graphql and /envio-migration
- Entities named in the official subgraph schema (github.com/gmx-io/gmx-subgraph, synthetics-stats) [E]: `CollectedMarketFeesInfo` (period, marketAddress, feeUsdForPool, cumulativeFeeUsdPerPoolValue, feeUsdPerGmToken, timestampGroup), `PoolAmountUpdate` (marketAddress, tokenAddress, delta, nextValue), `MarketInfo` (current supply only), `TokenPrice`, `PositionDecrease` (basePnlUsd, priceImpactUsd), `PositionFeesInfoWithPeriod`. Docs also name `FundingRateSnapshot`, `FundingBalanceOiSnapshot` (hourly open interest, from August 2026 addition; how far back not stated), `GlvMarketAllocationSnapshot` (hourly `marketPoolValue`, `marketTokenSupply`; added September 2026; how far back not stated).
- **No entity for the GM token price or pool value over time since 2023 was confirmed.** Price = pool value / supply at deposits and withdrawals is emitted on chain [M].
- REST (swagger: https://arbitrum.gmxapi.io/swagger.json, read; no data route called) [F]: `/v1/performance/snapshots` (performance and timestamp per GM/GLV), `/v1/performance/annualized`, `/v1/yield/gm-pools` (fee APY, tradersPnlUsd, realised and unrealised PnL long/short, time-weighted pool value), `/v1/stats/timeseries` (daily; fees.total, fees.trading, revenue.lp, volume; V1 and V2). Periods of the performance and yield routes are `1d..1y, total` **ending today**: they would show 2025 and 2026. Use only routes with a time filter, or GraphQL with a timestamp cut.
- Start date: V2 from August 2023; how far the index reaches was not tested.

**GLP V1**

- Schema files `gmx-arbitrum-stats` and `gmx-avalanche-stats` in the same repository [E]: `GlpStat` (glpSupply, aumInUsdg, distributedUsd, timestamp, period), `HourlyGlpStat` (Arbitrum only), `FeeStat` (margin, swap, liquidation, mint, burn), `TradingStat` (profit, loss, cumulative, long and short open interest), `TokenStat`. GLP price = aumInUsdg / glpSupply. This is enough for GLP against its coins.
- **Whether a free endpoint still serves these is not known.** The migration page says the Goldsky referral and synthetics-stats subgraphs move to Envio; it does not name the V1 stats subgraph. To check in a data step, after the terms.
- Terms: docs.gmx.io publishes llms.txt and no terms page was found; robots.txt returns 404. The terms of the data endpoints themselves were not found. app.gmx.io / gmx.io terms page gave no text.

**Second source:** contract calls `Reader.getMarketTokenPrice` at old blocks on an archive node [F for the function, M for feasibility without key]; Chainlink GM price feeds for some pools [F docs]; DefiLlama and Dune are closed to us.

## Strongest objections (for the case)

1. No independent figure exists for share minus coins minus hedge. All good-looking figures come from those who sell the pool or a vault, or include the coins' rise.
2. Those who built the hedge (Umami, Rage Trade, Jupiter's own product) stopped.
3. The loss that matters is a single event: GLP 2025, Ostium 2026, Drift 2026. The hedge does not protect against it, and after a theft the short stays open while the long side is gone.
4. The delta changes with trader positions, so the hedge must follow data with a delay.
5. Fees fall with competition; V1's 70% and the 2024 pool growth may not return.

## Idea cards

**A. Hedged GMX pool share.** Rule: hold GM (BTC and ETH markets) or GLV; short the pool's BTC and ETH content minus traders' net long, re-set on a fixed clock. Who pays: leveraged traders, through fees and on average losses; they keep paying for leverage without account. Data: pool amounts and open interest (known at each block), pool price, funding and prices for the short. Trades: hedge daily or less. Effect after publication: not measured. Objection: 1 and 3.
**B. GLP 2021-2024 as the longest history** of the same trade (V2 is one year and a half before 2025). Same rule on GlpStat. Objection: product is dead; only good as evidence about traders' behaviour.
**C. Stablecoin vaults (Gains USDC, HLP).** No coin hedge needed. Who pays: traders. Objection: it is not the question asked, HLP is a market maker with a closed strategy, and tail risk is the same.

## Instructions found in pages

docs.jup.ag and docs.gains.trade pages carry "agent instructions" (use their search endpoint). Read as page content; not followed.

## Refusals and closed sites (new; for CLOSED_SITES.md)

- **gov.gmx.io**: terms forbid programs other than a web browser. Only robots.txt and terms fetched.
- **forum.arbitrum.foundation, arbitrum.foundation**: terms forbid robots and other non-browser software. Only terms fetched.
- **gauntlet.xyz (with vaultbook.gauntlet.xyz)**: terms forbid scraping. **Slip:** I had read robots.txt, then fetched two resource pages, a 404 page and one vaultbook page before reading /tos; nothing from them is used.
- **gmxio.gitbook.io**: old GMX docs redirect to a login.
- **hackernoon.com**: robots.txt bars all programs not named (robots only fetched).
- **updraft.cyfrin.io**: 429 to a program.

## What I could not find

- Share against own coins, hedged, after costs, to end 2024: not found for any pool.
- Year-by-year GLP fees paid to GLP and GLP size at year ends; full quarterly GM fees and pool sizes to end 2024 from a first-hand source.
- Cumulative trader profit and loss of GMX V1 and V2 at end 2024.
- Chaos Labs report with LP performance; any peer-reviewed study of these holders' returns.
- Results of Neutra, Vovo, GMD, Jones jGLP, MIM/GLP leverage; realised hedge costs of Umami and Rage.
- GM deposit fee value in official text; GLP fee range in official text; gas in dollars.
- Whether a free V1 stats endpoint is alive; how far back the V2 index and the hourly snapshots reach.
- A complete list of dead pools; losses of the small GMX forks; Synthetix and MUX events.
- What Avalanche GLP holders got for 2022.
