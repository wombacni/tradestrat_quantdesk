# models-r12: where the locking reward of a coin can be had (scouting, 1 January 2027)

## (a) Verdict

1. Of 384 assets with a Binance USDT perpetual up to end 2024, about **76 pay lockers** (group A below). Nothing was loaded; only sample answers.
2. **Good, without key: 7 coins** (ETH from September 2022, ADA, XTZ, ATOM, NEAR, KAVA, AVAX), monthly, 2021 (or listing) to 2024. A rate was worked out today for ETH, ADA, XTZ, ATOM and NEAR; KAVA only answered samples; AVAX rests on its formula, not yet computed. Large live coins only, no dead one.
3. **DOT and KSM are exact too** (DOT verified), but the node used (OnFinality) then answered 429, so it is closed for us; another archive node is needed.
4. **Rough (about 10 to 20% of the rate): SOL, ETH before the merge and a handful of others** from the rule with a locked share taken from published points. For most of the 76 coins the locked share has no free history found yet: **no series**.
5. Dead and fallen coins (LUNA, WAVES, NU, TOMO, ONE, ICP's first year) are the worst served. The smallest load covers 7 to 9 coins, under 1,600 requests, under 0.1 GB.

Marks in this file: **T** tested by a request today; **S** from a search summary; **M** from the scout's memory, to be checked before any use.
Lock days are all **M** unless marked otherwise. Rates are gross: before the validator's commission (ATOM stake-weighted mean: 17.5% in October 2021, 11% in December 2023, T), before slashing, without airdrops.

## (b) By coin

### Group A with a named source

| Coin (perp, first bar) | Rule, source | What varies | Past without key | Exactness | Lock days | Kept |
|---|---|---|---|---|---|---|
| ADA (ADAUSDT, 2020-01-31) | pool rewards / active stake per 5-day epoch, x73. Koios `epoch_info` (T) | both | `api.koios.rest/api/v1/epoch_info`, all epochs | good | 0 (no lock: a full hedge is possible, a useful control) | yes |
| XTZ (XTZUSDT, 2020-02-06) | yearly new coins / (own staked + delegated). TzKT `/v1/statistics/daily` (T); after Paris (4 June 2024, S) stakers and delegators are paid differently | both, and the rule | `api.tzkt.io`, daily | good to June 2024; rough after until the split is modelled | 0 delegated; about 4 staked | yes |
| ATOM (ATOMUSDT, 2020-02-07) | annual_provisions x (1 - community tax) / bonded. Tax 2%, then 10% by proposal 88 (vote opened 5 December 2022, S). Inflation 7 to 20% moving to a 67% bonded goal, https://docs.cosmos.network (M) | locked share, inflation | `rest.cosmoshub-main.ccvalidators.com` with header `x-cosmos-block-height` (T): validators, provisions, inflation, block time. `staking/pool` and old `distribution/params` fail; supply by denom returns 0 at old heights | good | 21 | yes |
| NEAR (NEARUSDT, 2020-10-15) | 5% of supply a year, 90% to validators: 0.045 x total_supply / total stake, https://docs.near.org (M) | locked share | `archival-rpc.mainnet.fastnear.com`: `block` (supply), `validators` by epoch_id (T) | good | 2 to 3 | yes |
| KAVA (KAVAUSDT, 2020-07-28) | chain modules (inflation, later a community pool paying stakers); formula changed in 2023 (M) | rule and share | `api.data.kava.io`, official free archive (https://docs.kava.io/docs/faq/historic-data, S/T): validators, supply, inflation, `kava/community/v1beta1/annualized_rewards` (T) | good from Kava 10 (2022); rule before needs reading | 21 | yes |
| AVAX (AVAXUSDT, 2020-09-23) | (720M - S)/S x consumption rate (10 to 12% by length of stake), https://build.avax.network/docs/primary-network/validate/rewards-formula (S). Does **not** depend on the locked share | supply only | store (`cr_coinmetrics`) or public P-chain supply; no request needed | good (the meaning of Coin Metrics' AVAX supply columns is still to be pinned) | 14 minimum | yes |
| ETH (ETHUSDT, 2020-01-01) | consensus issuance a year = 166.3 x sqrt(staked) ETH, so rate = 166.3^2 / issuance (M for the constant, checked below). https://ethereum.org/developers/docs/consensus-mechanisms/pos/rewards-and-penalties (M) | locked amount; tips and MEV on top | store: `IssTotNtv` after 15 September 2022. Before: issuance there is mining; needs staked amounts from elsewhere | good after the merge for the consensus part; tips (about +0.5 to +1.5 points) and all before the merge rough | no exit before April 2023; then days to weeks | yes |
| DOT (DOTUSDT, 2020-08-22) | era validator reward / era total stake x 365.25, chain storage (T). Inflation rule https://developers.polkadot.com (M) | both; ideal share changed (parachains, referendum 166, S) | archive RPC: `staking.ErasValidatorReward`, `ErasTotalStake`, `Balances.TotalIssuance` (T, program in scratch) | good | 28 | yes, **node to be found** |
| KSM (KSMUSDT, 2020-10-14) | same as DOT | same | same | good | 7 | yes, node to be found |

### Group A without a tested history of the locked share

SOL is the most important. Rule: 8% a year from February 2021 (epoch 150, S), falling 15% a year to 1.5%; rate = inflation / share of supply staked (S, helius.dev). Share: the chain's `StakeHistory` account holds the last 512 epochs only; today that starts at epoch 619 (about May 2024) (T, through publicnode, which then refused, see e). Before that: published points only (Helius: "stable since July 2021", S). **Rough.** Lock 2 to 3 days. Marinade's mSOL rate from August 2021 might give the realised reward (untested; terms page answered 404).

"Rule" below is what a plain locker is paid by, all **M**. "Share" = needs the locked share of the past, none found free yet.

| Coin | First bar | Rule | Expected | Lock days |
|---|---|---|---|---|
| TRX | 2020-01-15 | votes: fixed TRX per block to voters / votes, less the representative's cut; share | rough | 3, 14 from 2023 |
| POL (MATIC) | 2020-10-22 | fixed rewards per checkpoint from a set budget / total staked (contract on Ethereum); a free Ethereum archive would make it good | rough | about 3 |
| FTM | 2020-09-24 | base rate plus bonus for lock length; changed several times | rough | 0 to 365 |
| EGLD | 2020-09-14 | falling yearly inflation / share | rough | 10 |
| INJ | 2022-08-17 | Cosmos kind, bounds changed 2023-24 | rough (public LCD keeps no history, T) | 21 |
| TIA / SEI / AXL / DYM / BAND / SAGA / SCRT / LUNA2 | 2023-10 / 2023-08 / 2024-03 / 2024-02 / 2020-07 / 2024-04 / 2024-11 / 2022-09 | Cosmos kind; each needs its chain's archive, none looked for beyond the Hub and Kava | rough to none | 21 (AXL 7) |
| APT / SUI | 2022-10 / 2023-05 | 7% falling 1.5% of itself a year, over share / epoch stake subsidy, over share | rough | up to 30 / 1 |
| BNB | 2020-02-10 | no new coins: fees only, plus side programmes of the exchange | none | 7 |
| ALGO | 2020-06-16 | participation rewards to 2022; quarterly governance from late 2021, from a treasury, not new print. Foundation's governance site bars ClaudeBot | rough, by quarter | 0 (commit for a quarter) |
| ICP | 2021-05-11 | voting rewards, budget 10% falling to 5% of supply, over coins in neurons, higher for long locks | rough to none | 180 or more |
| KLAY / KAIA | 2021-10 / 2024-12 | block reward to council; little open delegation | none | 7 |
| CELO, ONE, ROSE, FLOW, MINA, CFX, CKB, ZIL, ICX, ONT, IOTX, QTUM, IOST, WAXP, NULS, POLYX, MOVR, GLMR, ASTR, CTK, FIO, ZETA, OMNI, TAO, TON, STRK, CHZ, RONIN, LSK, SXP, XEM, ARK | see coins.csv | each its own issue over locked share (XEM: harvesting fees; LSK: moved to another chain in 2024; CKB: pays back the second issuance to depositors) | rough for today's level, none for the past so far | 0 to 30 |
| GRT, LPT, CTSI, SKL, ANKR, NKN, AUDIO, REI, NU, DASH | 2020-02 to 2024-09 | token programmes paid in new coins, but the "locker" runs or delegates to a node (DASH: masternode of 1000 coins; NU: work until 2022) | none without Ethereum archive; LPT issuance in the store stops 2021 (moved chain) | various |
| HBAR, ALGO governance | 2021-03 | paid from a treasury, not printed: dilution is not the same thing; mark apart | rough | 0 |
| STEEM, HIVE | 2023-11, 2024-12 | interest and curation for powered-up coins | none | 91 |
| **Dead or fallen**: LUNA_CLASSIC (2021-01), WAVES (2020-08), TOMO (2020-10), NU (2021-10) | | LUNA before May 2022: fees and small airdrops, no fixed rule; WAVES: leasing; TOMO: masternode votes | **none** today | 21 / 0 / 2 |

### Group B: own locking programme paid in fees or old coins, only noted

AAVE, CRV, CVX, SNX (printed until 2023: a borderline case), CAKE (printed), SUSHI, 1INCH, BAL, FXS, YFI, GMX, DYDX (safety module to late 2022; own chain from late 2023 pays fees in USDC), LQTY, RDNT, PENDLE, JOE, PERP, ALPHA, BAKE, LINA, BADGER, XVS, KNC, AXS, YGG, ILV, MAGIC, IMX, RPL, ENA, EIGEN, LINK (from December 2022). SNX, CAKE and AXS print much: if the head wants them, each is its own piece of work.

### Group C: reward zero (the comparison)

Proof of work or no locking: BTC, BCH, BSV, LTC, DOGE, ETC, ZEC, XMR, XRP, XLM, KAS, RVN, ETHW, LINK to November 2022, STX (pays BTC to those who lock, not new STX: note apart), VET and NEO and ONG (second coin for holding, no lock), and the memecoins and application tokens without a programme. Check each against its own page before it counts as zero; restaking and "earn" programmes of 2024 blur the line.

## (c) What falls out, and does that flatter?

- No history: nearly every coin after the first dozen, and all four dead or fallen ones. What is left is large, old and alive: ETH, ADA, ATOM, DOT, KSM, NEAR, AVAX, XTZ, KAVA (and SOL, roughly).
- The reward of these lies mostly between 3 and 20%; the very high payers and the failures are missing. Link 1 ("rates differ from 0 to 15% and more") survives; **link 4 (steady) would be flattered**, and links 2 and 3 are tested on the coins where the trade is easiest. The sign of the bias on link 3 cannot be said.
- The sample is small for a comparison across coins (9 payers against many zeros). The stronger part is within a coin: ATOM's inflation ran from 7 to 16% and more, DOT's rate from 14 to 20%.
- ADA (no lock) against ATOM and DOT (21 and 28 days) bears on link 5.

## How good: rates worked out and compared

| Coin, date | From the chain or rule | Second figure | Apart |
|---|---|---|---|
| ATOM 2021-10-14 | inflation 7.12%, bonded 181.5M of 280.7M (64.7%): 10.8% after 2% tax | supply: Coin Metrics 280.7M | supply 0.0% |
| ATOM 2023-04-17 | 16.11%, 235.1M of 339.1M (69.3%): 20.9% after 10% tax | Everstake Q1 2023 (S, one validator): inflation 16.16%, staked 222.6M = 66.2%, APR 21.96% at end March | rate 1.0 point, stake 6% |
| ATOM 2023-12-30 | 10.00%, 242.2M of 380.9M (63.6%): 14.2% | growth of Coin Metrics supply November 2023 to 2024: 12.8% against 10% inflation | 2.8 points of growth |
| DOT 2021-07-19 | era 411: 13.97% (reward/issuance 8.8%, staked 62.9%) | chain issuance 1,092M against Coin Metrics 1,011M | supply 8%; no second rate |
| DOT 2023-06-17 | era 1109: 19.8% (8.5% and 43.1%) | Coin Metrics issuance/supply 2022: 10.16% against the rule's 10% total | rate itself **not checked against a second source** (higher than the scout's memory of about 15% to nominators) |
| ETH June 2023 | issuance 1,975/day: staked 18.8M, 3.8% before tips | validator count then about 19M active (M); Nansen 23.3M "staked" includes the queue (S) | within about 5% (M) |
| ETH June 2024 | 2,547/day: staked 31.2M, 3.0% before tips | about 1M validators = 32M (S, Flipside); Figment Q2 2024 3.48% with tips (S) | 3%; tips about 0.5 point |
| ADA Nov 2021 / May 2022 / Jun 2024 | Koios: 4.53 / 4.01 / 2.92% | Coin Metrics issuance / Koios stake: Jun 2022 3.8%, Jun 2024 2.66% (not the same months for May) | 0.2 to 0.3 points |
| XTZ Jun 2021 to Jun 2022 | TzKT new coins / stake: 5.96% | Coin Metrics issuance rate 4.64% of supply / 78% staked = 5.95% (same stake figure) | 0.0 |
| NEAR 2021-10-13 | supply 1,049M, stake 420M (40%): 11.2% | none | not checked |

Growth of supply in `cr_coinmetrics` is a poor check for single months (circulating supply, released tokens): 12-month growth to June 2022 was ATOM +26%, SOL +26%, DOT +13%.

## (d) Smallest load that answers by coin and quarter

Monthly points, January 2021 (or listing) to December 2024, drawn on the 15th.

| Source | Coins | Requests | Size | Terms, as read 1 January 2027 |
|---|---|---|---|---|
| store only | ETH (from Sept 2022), AVAX | 0 | 0 | `cr_coinmetrics`, CC BY-NC |
| api.koios.rest | ADA | 2 to 5 | 1 MB | Terms of 1 December 2026, section 18: API use expressly allowed for scripts, bots and AI agents; robots: none (404) |
| api.tzkt.io | XTZ | about 5 | 1 MB | robots allows all; API text: free, no key, **attribution required** on a site or application ("Powered by TzKT API") |
| rest.cosmoshub-main.ccvalidators.com | ATOM | about 250 (heights, 4 a month) | 10 MB | no terms found; robots: none (501); grant-funded public node (grant to November 2025, S), 5 a second |
| api.data.kava.io | KAVA | about 250 | 10 MB | Kava's docs: "free, public archive nodes"; no terms stated; robots: none |
| archival-rpc.mainnet.fastnear.com | NEAR | about 200 | 5 MB | no terms found (fastnear.com/terms 404); robots: none (404) |
| a Polkadot and a Kusama archive node, **not yet found** | DOT, KSM | about 300 each | 2 MB | terms first; rpc.ibp.network did not answer; publicnode's archive needs a key |

About 1,300 requests, at most 30 MB; `size_gb: 0.1`. `disk 0.1`: enough (76 GB free). All figures are chain state: known at the block (Coin Metrics' old rows were partly written afterwards, see its sheet).

Open if the head wants more coins: (1) one free Ethereum archive node (POL, GRT, CTSI, SKL, ANKR, ETH before the merge): the two tried refused; (2) archives of the other Cosmos chains; (3) for SOL, TRX and the rest, quarterly staked shares from validators' reports (Everstake, Chorus, Figment), each site cleared first: a hand collection, rough.

**stakingrewards.com** (the obvious source for all coins): robots.txt allows all; website terms not found (404); the API terms (`api-docs.stakingrewards.com/pdf/terms.pdf`) are a paid subscription whose "Permitted Purpose expressly excludes ... copying ..., storing, archiving" (words from the PDF). Its data were not opened. Not usable without the owner.
Published data sets behind papers: one search, none found (Cong, He and Tang use Staking Rewards' data, S). Zenodo bars `/search` and `/api`; Dataverse answered with an empty 202.

## (e) Refused or barred (for CLOSED_SITES.md)

| Site | What happened |
|---|---|
| solana.com (so also api.mainnet-beta.solana.com) | 429 on robots.txt |
| beaconcha.in (with docs.beaconcha.in) | 403 on robots.txt |
| api.github.com | 403 on robots.txt: rate limit of our shared address, passing |
| staked.us | moved to Kraken (closed) |
| nearblocks.io | 403 on robots.txt |
| trillium.so, api.trillium.so | 429; the API host's robots.txt bars ClaudeBot and anthropic-ai |
| governance.algorand.foundation | robots.txt bars ClaudeBot |
| onfinality.io (all its nodes) | 429 on eth. and solana.api, after the Polkadot node had served about 15 requests |
| publicnode.com (all its nodes) | 403 "archive requests require a personal token" (its terms allow bots; recent state was served) |
| dataverse.harvard.edu | 202, empty (bot check) |

**Slips of the scout.** (1) After the first 429 at OnFinality two more requests in the same command went to `solana.api.onfinality.io`; both 429. Nothing after. (2) The robots.txt of `eth.` and `solana.api.onfinality.io` went out in the same step as the first requests, against the rule. (3) ccvalidators had about 30 requests, more than a handful. Not used since the refusals: nothing else.

Sample answers are in the session scratch only (`.../scratchpad/ml12/data`, with the three small programs); nothing was written to the store.

## Step 2 (1 January 2027): hand table, archive nodes, marks M

**Hand table** `models-r12_rates_hand.csv`: 59 rows, 12 coins, 52 rows with a reward, every row with source, date read and `basis` (page, rule, search_summary, interpolated, barred_summary). With a reward: SOL 2021Q1 to 2024Q4 (16), APT 2022Q4 to 2024Q4 (9), POL 2022Q3 to 2024Q2 (8), ALGO 2021Q4 to 2023Q1 (6), FTM (4, longest lock only), TIA and ICP (3), SUI, INJ, ATOM (1). Shares only: TRX, MINA.
**Nothing dated found (so empty):** EGLD, SEI, ROSE, CELO, AXL, DYM, BAND, ICX, ONE; OSMO has no perpetual in the list. **Dead or fallen still missing: LUNA_CLASSIC, WAVES, TOMO** (figures seen are undated) and NU.
**Polkadot and Kusama:** Parity's `rpc.polkadot.io` and `kusama-rpc.polkadot.io` serve old blocks without key (parity.io terms read: no bar on programs).

**Marks M, checked (all by search summary of the network's pages unless noted):** NEAR 5% a year, 90% to validators (near.org; halved in 2025, after our years), unstaking 4 epochs. Cosmos Hub: goal 67%, 21 days (docs.cosmos.network); upper bound of inflation cut from 20% to 10% in late 2023 (own chain reads 16.1% in April and 10.0% in December 2023); community tax 2% to 10% by proposal 88 (December 2022). Ethereum: base reward factor 64 (ethereum.org), from which 166.3 follows by arithmetic; withdrawals from April 2023. Lock days: ADA none (cardano.org); DOT 28 and KSM 7 in our years (support and wiki pages; DOT shortened in 2026); KAVA 21 (docs.kava.io); AVAX 14 minimum for delegators (docs.avax.network); XTZ staked about 4 days since the Rio upgrade of 2025, about 10 before (octez docs), delegated tez **not confirmed**; SOL 2 to 3 days (secondary); POL about 80 checkpoints, 2 days (docs.polygon.technology, by summary; polygon's terms bar data mining); TIA and INJ 21; APT lock cycle 14 days (aptos.dev); SUI about one epoch; FTM 7, plus locks of 14 to 365; **ICP: "6 months" in the table above is not confirmed** (today's docs say 2 weeks to vote, 2 years longest; 8 years applied in 2023 by the staked-share page); TRX 14 since April 2023 **not confirmed**.

**Terms found only now, and the two archive nodes not loaded:** CryptoCrew (ccvalidators.com/terms-conditions, read today): "Without explicit written permission by Us it is strictly prohibited to copy ... reproduce or similarly handle any part of Our contents displayed or used on ... Our Services" (use "for personal, non-commercial use only"). FastNear's documentation says to send an API key on the archive host too (docs.fastnear.com/auth and /rpc), although it answers without one. Neither fits the approval ("no terms that bar it", "no key"), so **ATOM and NEAR are not loaded**; the head or the owner may rule otherwise. The samples of the scouting (30 requests to ccvalidators, 4 to FastNear) were taken before these pages were read.

**Closed, to add to CLOSED_SITES.md:** figment.io (403 on robots.txt), everstake.com with everstake.one (robots.txt bars ClaudeBot; only search summaries used), polygon.technology (terms bar data mining tools; one blog address was asked before the terms' words were seen and answered 404).

**After the lead's further orders (same night).** Loaded and built: `data/store/ext/ml_staking_rates/rates.parquet`, data sheet `docs/research/next-level/data/ml_staking_rates.md`. ATOM is made from Coin Metrics' supply growth and a published locked share (rough), not from the node; NEAR is two hand points (November 2022 and May 2024). FTM and ICP carry no rate (only a long-lock or average figure was found). In all 16 coins with a rate, 158 coin-quarters, 33 of them resting on anything but chain data or a rule.
