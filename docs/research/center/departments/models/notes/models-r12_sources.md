# models-r12: locked coins against their own perpetual (scout, 1 January 2027)

No return was computed by me; no price file was opened. "S1" to "S17" are the sources in part (c). **Read in full: S1-S7** (running text, tables looked at as extracted text; figures were not seen as pictures). In part: S8-S11. Search summary only: S12-S17. "(mine)" marks my own reasoning, "memory" what no source here says.

## (a) The ground, in plain words

**Staking.** A proof-of-stake network lets the holder of its coin lock it, either to run a validator or by handing it to one. In return he gets newly printed coins and part of the users' fees. Who locks nothing gets none of the new coins, so his share of all coins shrinks. Most programs fix the total reward in advance; the rate for one locker falls when more coins are locked (S1). Mean rates across 66 tokens, 2018-2022, ran from 0.02% to 75% a year, weighted mean about 8% (S1). The validator keeps a fee; some networks can take part of the locked coin as a punishment (slashing).

**Who locks, and who does not.** The share of supply locked ran from 6% to 98% (S1). In the one model read, a holder keeps coins free as long as using them is worth more to him than the reward; richer holders lock a larger share (S1). Others cannot: the coin is margin, collateral or stock for trading; it lies at an exchange; he may need to sell within the unlocking time (the table: nothing on Cardano, days on most, 21 days and more on Cosmos, Injective, Kava). Tax on rewards and distrust of the place of custody also stop people (memory). **Tradable staked coins** (stETH, mSOL and the like) remove much of this: one earns the reward and can still sell, at the token's market price (S5).

**Who buys perpetuals.** A perpetual is a future with no end date. Its buyers want the price with borrowed money: small accounts, trend followers; their demand rises after rises (S4, S2, S6). The holder of a perpetual gets no reward.

**Who stands on the other side.** Traders who buy the coin and sell the perpetual, and dealers and market makers (S4). Their capital is limited: both legs need money, a rise can close the short leg, and the venue can fail (S4, S6). A large product lives on exactly this trade (Ethena, S7).

**What ties the two prices together.** Every few hours one side pays the other. On Binance, as papers and search summaries describe it (S2, S12; the page itself is closed to us): funding per 8 hours = P + clamp(I - P, -0.05%, +0.05%). P is the mean gap of perpetual over spot index in the period. I is a fixed "interest" part, 0.01% (about 11% a year) for most contracts, 0 for BNBUSDT and ETHBTC. **While P lies between -0.04% and +0.06%, funding is exactly 0.01%.** In 2020 to March 2024 that was so in 42-50% of settlements on five large coins (S2). For BTC 2020-2023 the median gap was -0.032% while the median funding was +0.010% (S6): the perpetual usually stood below spot and still paid the short.

**What that means for the reward (mine).** In theory a coin that earns a yield y should have a perpetual that pays its buyer for missing it: funding near the dollar rate minus y (S2, S9). Funding is the only thing that flows period after period. A constant gap costs the short nothing per period, so the reward cannot "sit in the gap" and be collected from there; a gap matters only when the position is opened and closed. To push funding below 11% a year, hedgers must first press the perpetual more than 0.04% below spot. Until then their selling is swallowed by the band and the short keeps the 11%. **This is a point the round's page should check: a small discount is not by itself the reward being priced.**

**What keeps the gap open.** Money tied on two legs, margin calls on the short leg, no netting between legs on many venues, the risk of the venue (S4, S6). Binance's netting of spot against futures margin (April 2022) narrowed the gap (S2). For this trade also: the lock itself.

**What happened after publication.** Gaps shrank by about 22 points a year, 2020-2024 (S2). The plain carry on BTC fell from 38.9% a year (Aug 2020-Apr 2021) to 1.0% (May 2022-Jun 2023), before costs (S6). For 2020-2025 one survey gives a ratio of 6.45, 4.06 from 2024, and negative in 2025 (S8). S1's ranking of coins by reward has no later test that I could open.

**What the trade lost in bad weeks.**
- May-June 2022: stETH fell to about 0.93-0.94 of ether (S10; S5 has -6.85% at worst); hourly, -19% against ether's -10% on FTX (S5). A hedger short ether against stETH carried that gap.
- September 2022 (fork of the proof-of-work chain): ETH funding deeply negative; the one negative quarter in three years (S7).
- November 2022: SOL funding as low as about -2.5% per 8 hours on Binance, with a large unlock due (S14); positions held at FTX became claims on a bankrupt (S6).
- April and August 2024: one restaked token (ezETH) fell about 20% in a thin pool (S13); the yield of Ethena's staked dollar fell to about 4% in August (S15). No month series of real holders was found.
- October 2025 (later than our test years): on Binance, WBETH printed 88% and BNSOL about 90% below the coin; Binance paid about 283 million dollars (S13). A staked token held as margin is not the coin.

## (b) Table of locks

Lock = time from asking to spendable coin, as the networks' own pages say on 1 January 2027 unless noted. "Later" = the page shows today's value; for 2021-2024 a change is noted where a source gives one. Validator fee: share of the reward kept by the validator; set by each validator on most networks.

| Network | Lock 2021-2024 | Validator fee | Loss by staking | Source |
|---|---|---|---|---|
| Ethereum | none possible before 12 April 2023 (S5); after it a queue, then a sweep every few days (up to about a week) | none if run oneself (32 ETH); Lido about a tenth of the reward (S5) | slashing: up to 1 ETH at once, then more if many fail together; forced exit 36 days | ethereum.org/staking/withdrawals/ ; ethereum.org/developers/docs/consensus-mechanisms/pos/rewards-and-penalties/ |
| Solana | "several epochs" cooldown possible, an epoch about 2 days (**days: from memory**; solana.com answered 429) | set by validator | designed, no automatic slashing (search summary of docs.solanalabs.com) | docs.anza.xyz/consensus/stake-delegation-and-rewards |
| Cosmos Hub | 21 days | set by validator | slashing exists (figure not read for the Hub) | docs.cosmos.network/hub/latest/delegators/delegator-guide-cli.md |
| Polkadot | 28 days; cut to 1-2 days later (2026) | pool commission 0 to a cap | nominators slashed with their validator until 2026 | developers.polkadot.com/wiki/general/chain-state-values/ ; .../wiki/learn/how-to/unstake-tokens/ ; .../learn-nomination-pools/ |
| Kusama | 7 days | pools at most 10% | as Polkadot | same pages |
| Avalanche | no early exit: fixed term chosen at the start, delegators 2 weeks to 1 year | at least 2% of the reward | none | build.avax.network/docs/primary-network/validate/staking-for-finance-professionals ; search summary of the how-to page |
| NEAR | 4 epochs; docs call it about 1 to 2 days (pages disagree) | set by pool | not read | docs.near.org/protocol/network/staking |
| Cardano | none; coin stays spendable | pool fee | none (**"no slashing" from memory**) | cardano.org/stake-pool-delegation/ |
| Tezos | up to 4 days (current rule, since 2024; before it delegation had no lock, **from memory**) | set by baker | not read | docs.tezos.com/using/staking |
| TRON | 14 days now (**3 days before 2023: from memory**) | set by representative | none known (memory) | developers.tron.network/docs/unstaking |
| Polygon | 80 checkpoints, about 40 hours | set by validator | not read | docs.polygon.technology/pos/how-to/delegate |
| BNB Smart Chain | 7 days | set by validator | slashing of validators | docs.bnbchain.org/bnb-smart-chain/staking/user-guide/ |
| Injective | 21 days | set by validator | not read | docs.injective.network/defi/staking |
| Celestia (from late 2023) | 21 days; 14 days later (2025) | set by validator | double sign 2% (search summary) | docs.celestia.org/operate/consensus-validators/slashing/ ; forum.celestia.org (summaries) |
| Osmosis | 14 days (search summary) | set by validator | double sign 5% | docs.osmosis.zone/learn/staking-and-governance.md |
| Kava | 21 days | set by validator | not read | docs.kava.io/docs/faq/support/ |
| Axelar | page: about 1 day for a validator leaving (unclear); 7 days by inference only | set by validator | not read | docs.axelar.dev/validator/status/leave/ |
| Sei | 21 days at start, later 7 | set by validator | none in force | docs.sei.io/learn/general-staking |
| Aptos | lockup cycle of 14 days now (30 days at launch, **memory**) | set by pool | none | aptos.dev/network/blockchain/staking.md |
| Sui | next epoch, about 24 h (search summary of the Sui blog) | set by validator | rewards withheld, not principal (memory) | docs.sui.io/concepts/tokenomics |
| Fantom | 7 days; voluntary lock up to 365 days for more reward, half base rate if left early | 15% | not read | docs.fantom.foundation/staking/stake-ftm |
| Algorand | not read: developer.algorand.org bars our programs | | | |

Lock matters less than the table says where a tradable staked token exists (Lido, Marinade, Binance's own tokens): then the exit is the token's market price (S5).

## (c) Sources

### S1. Cong, He, Tang, "Staking, Token Pricing, and Crypto Carry", draft of December 2022
https://abfer.org/media/abfer-events-2023/annual-conference/papers-investment/AC23P3055-Staking-Token-Pricing-and-Crypto-Carry.pdf . **Read in full** (text, tables 1-8 and C1, appendices; proofs only skimmed). Discussant's slides (Huang, May 2023, same folder, Discussion-Huang.pdf) read in full.
- Data: 66 stakable tokens (48 base layers, 29 DeFi, overlap), stakingrewards.com, July 2018 to November 2022. Tokens worth over 100 million dollars as of August 2020 plus earlier large ones (chosen with hindsight for 2018-2020).
- Reward rates 0.02% to 75% a year by token (means); mean weighted by value 8%, equal 15%.
- Long the half with the highest carry (reward minus bills), short the low half, weekly, long side staked, short side pays the reward: mean 65.8% a year, swing 41.1%, largest loss 30%, ratio 1.60. Without rewards: 52.5%, 1.28. Monthly: 45.1%, ratio 0.79, largest loss 69.5%. Equal-weight all: 15.6%, 0.20, largest loss 92.9%. **Before all costs; no borrow fee for the shorts.**
- Panel regression of next-period excess return on carry (table 8): 0.96 without and 0.90 with token and time effects (weekly); 0.97 and 0.77 (monthly). Reading: in the cross-section high-reward coins did **not** fall by their reward.
- Rising reward rate raises the staking ratio next week (0.024 points per point); staking ratio predicts price rise next week (0.066% per 1%; daily and monthly weaker).
- Says nothing on perpetuals or funding.
- Against: discussant: sample is the boom; carry groups may differ in market beta (DoDo vs AAVE); reward and staking ratios from one third-party site disagree with the chain (PancakeSwap: 59.6% on the site, 3.9%/15.3% on chain). My note: the "UIP" betas near -1 in table 5 are what comes out mechanically when price changes are unrelated to the reward, so they add nothing beyond table 8.

### S2. He, Manela, Ross, von Wachter, "Fundamentals of Perpetual Futures", arXiv 2212.06888v7 (revised September 2026)
https://arxiv.org/pdf/2212.06888 . **Read in full** (main text, tables 1-12 and B.1, appendix B; other appendices and proofs not).
- Binance rule as they describe it (their footnote points to Binance's FAQ, which we did not open): premium index P from impact bid and ask against the spot index, every 5 s, averaged over 8 h with weights rising linearly; funding = P + clamp(I - P, -0.05%, +0.05%); I = 0.01% per 8 h "for most" perpetuals, **0 for BNBUSDT**. Inside |P - I| <= 0.05% funding is exactly I. Outer cap: by maintenance margin for contracts with leverage 30x or more, +-3% at 25x or less.
- Table B.1, Binance, 2020 to 11 March 2024: premium inside the band in 36-45% of hours; 42-50% of settlements paid exactly I (BTC, ETH, BNB, DOGE, ADA). Mean funding a year: BTC 15.3%, ETH 18.6%, BNB -0.1%, DOGE 16.7%, ADA 18.4%; without the clamp it would have been -3.9, 5.4, -7.7, 4.8, 3.3. So in this sample the fixed part and the band lifted funding by about 8 to 19 points over the plain gap.
- Perpetual-spot gap: large (mean absolute 52-90% a year in funding units), moves together across coins, fell about 22 points a year; after 2022 mean near 0.1-0.2 in their unit (rho, annualised fraction) against 0.4-1.0 before.
- A trade that opens on large gaps: ratios 3 to 7 net of highest fees and spread, 2020 to March 2024 (intraday, not our trade). Simple hold "long coin, short perpetual" (Christin et al.'s rule, their table 7): 10.2% BTC, 13.2% ETH, -5.1% BNB, 12.4% DOGE, 13.2% ADA a year, swing 4.5-12%, largest loss 3-34%; **before trading costs**, excess of their rate.
- Staking: only mentions Cong et al.; the pricing formula has one interest rate and no coin yield. ADA and BNB (both stakeable) are in the sample, but nothing is attributed to staking.
- Against: exchange solvency assumed; BNB, the one coin with I = 0, had negative mean funding (a yield on the coin, from Binance's own offers, may be in it; **that last is my guess, not theirs**).

### S3. Bergault, Bieber, Gueant, Zhang, "Where Are the Rates? Derivative-Implied Interest Rates in Cryptocurrency Markets", arXiv 2509.03964v4 (November 2026)
https://arxiv.org/pdf/2509.03964 . **Read in full** (figures not seen as pictures).
- Deribit inverse options and dated futures, BTC and ETH, February 2023 to February 2026. Splits the futures basis into a dollar rate and a coin rate. Dollar rate about 8% a year mean; **coin rate median about zero for ETH** (60 days: mean -0.27%, median 0.01%) and for BTC, while ETH staking paid about 2-4%.
- So: on this venue the dated ETH future did not carry the staking yield as a discount of its own. Authors' reason: staked ether cannot serve as margin at once; lock and redemption; platform convention.
- Against using it for us: dated futures and options, not perpetuals; the split leans on option quotes that Deribit converts with the futures price as underlying, which **itself pushes the coin rate to zero** (authors say so). The direct comparison ETH basis minus BTC basis is not reported. Two coins only.

### S4. Schmeling, Schrimpf, Todorov, "Crypto carry", BIS Working Paper 1087, April 2023 (later in Management Science, 2026, per S3's reference list)
https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf . **Read in full** (main text and tables 1-8; internet appendix in part). BIS terms: download for non-commercial use allowed.
- BTC and ETH dated futures, March 2019 to January 2022: basis mean about 10-12% a year (up to 60%, below -20% at times); BTC and ETH alike and moving together (0.9+). Only 2% of its variation is interest rates.
- Who buys: small, trend-following, high-leverage buyers (CME non-reportables; basis rises with past returns and Reddit growth). Who sells: dealers, leveraged funds, carry traders. What keeps it open: margin on the short leg, no cross-margin, forced closings.
- CME 1-month cash and carry 2019-2022: Sharpe about 0.6 **before costs**; futures leg at 10x would have been liquidated in more than half of the months; a 10-point higher basis foretells 44% more short liquidations (of open interest) next month, and falls.
- "Staking" for them means lending pools; the opportunity rate of a holder is the coin lending rate. No staking reward anywhere. Against our use: two coins, dated futures, ends before the calm years.

### S5. Scharnowski, Jahanshahloo, "The Economics of Liquid Staking Derivatives: Basis Determinants and Price Discovery", Journal of Futures Markets 45, 91-117 (2025)
https://www.econstor.eu/bitstream/10419/313799/1/FUT_FUT22556.pdf (licence CC BY). **Read in full** (figures not as pictures; appendix not in the file).
- stETH against ETH on Curve, hourly, November 2021 to May 2023: signed gap mean -0.95%, median -0.41%, 5th percentile -3.59%, worst -6.85%. On FTX to August 2022: mean -1.33%, worst -7.66%; worst hourly return of stETH -19.04% against ETH's roughly -10%.
- Solana tokens (mSOL, stSOL, FTX, to August 2022) trade at a premium that grows with rewards (reward-bearing); no break like stETH's. Their guess why: unstaking already worked on Solana.
- Wider when: the 2022 winter (+2.7 points from 9 May 2022), weekends, thin pool, high implied volatility, forced closings, Lido's share high. Narrow again after the Merge, although withdrawals opened only in April/May 2023; FTX failure widened it again.
- The perpetual-spot gap of ETH and SOL (FTX) was far smaller (mean 0.02-0.03%) and **did not explain** the token's gap.
- Lido keeps about a tenth of the reward (4.68% against 5.20% staking directly, sample means).
- Against: one venue pair, mostly one token, contemporaneous relations only, no trading rule, no costs.

### S6. Christin, Routledge, Soska, Zetlin-Jones, "The Crypto Carry Trade", 18 August 2023
https://gerbil.life/papers/CarryTrade.v1.2.pdf (no robots.txt; authors' preprint). **Read in full** (main text and tables 1-12; exchange-failure tables in part).
- Binance, 18 coins with both contract kinds, August 2020 to June 2023, long coin on the spot market, short perpetual, 8-hour steps. **Before margin and trading costs**, excess of bills. Only funding and gap; **no staking reward added**.
- BTC 14.3% a year (dollar-margined), 10.8% (coin-margined). Dollar contract, other coins: LINK 22.2, LTC 21.2, EOS 20.6, ADA 18.1, ETH 17.0, DOT 15.1, ATOM not in list, TRX 4.7, **BNB 0.2**. Period fell hard: BTC 38.9% (Aug 2020-Apr 2021), 19.5, 14.6, 7.7, **1.0% (May 2022-June 2023, coin-margined 0.0)**.
- Table 7, BTC: **median gap -0.032% of spot** (perpetual below the index in about seven of ten 8-hour periods) while median funding is +0.010% (the fixed part). Table 6: funding decile 20 = 0.002%, deciles 50-80 = 0.010% exactly.
- Table 8: BTC mean return is all funding; the gap's change adds nothing on average.
- BNB: mean funding negative; the authors note it without settling why.
- Who pays: long-side demand for leverage; returns fell when Binance cut maximum leverage in July 2021 (125x to 50x).
- Against: a venue failure loses the margin and leaves the coin unhedged; with the numbers of their example a yearly failure chance of about 40% is needed to erase the edge (large early returns drive that).

### S7. Ethena documentation (an issuer of a dollar backed by exactly this trade; it sells what it describes)
https://docs.ethena.fi/protocol-overview/risks/funding-risk , .../backing-assets/crypto-basis-trade , .../protocol-overview/risks/liquidation-risk , .../exchange-failure-risk , .../rewards-mechanism . **Read in full** (those five pages; charts not seen).
- ETH perpetual funding, weighted by open interest: 2021 16%, 2022 0.6%, 2023 about 9%, 2024 about 13% a year (gross, before costs).
- Three years to end 2024: mean annualised funding **ETH 9.15%, BTC 7.80%** (ETH, the coin with a staking reward, was not lower). Days with funding below zero: ETH 17.5%, BTC 15.9%; ETH funding plus stETH reward below zero: 8.84%. Longest run of negative funding days 13; one negative quarter (the proof-of-work fork in 2022).
- Yield never passed on as negative; a reserve fund takes losses; since Ethena's launch its own selling may have changed funding (they say so).
- stETH discount at most 8% before withdrawals opened (April 2023), at most 0.3% since (their claim). Backing by staked ether was only 6% of the book in January 2025.
- Not found: a month-by-month series of what holders really earned (dashboard page not opened).
- Against: sales material; no account statement.

### S8. Borri, Liu, Tsyvinski, Wu, "Cryptocurrency as an Investable Asset Class: Coming of Age", arXiv 2510.14435v4 (March 2026; for the Annual Review of Financial Economics)
https://arxiv.org/pdf/2510.14435 . **Read in part** (section 3.6). Carry (long spot, short perpetual, as in S4), 2020-2025: ratio 6.45; from 2024 4.06; negative in 2025; funding mean about 8% a year with 0.8% swing. **Costs not stated in the part read.** No staking reward in it. The authors say yield products built on funding are neither safe nor lasting.

### S9. Ackerer, Hugonnier, Jermann, "Perpetual Futures Pricing", arXiv 2310.11771v2 (2024)
https://arxiv.org/pdf/2310.11771 . **Read in part** (introduction, proposition on constant rates). Theory: perpetual over spot depends on the difference of the two currencies' interest rates and on the funding rule; a higher rate on the base coin (here: the reward) pushes the perpetual below spot, more so the weaker the funding rule. No data, no staking, no band.

### S10. Xiong, Wang, Chen, Knottenbelt, Huth, "Leverage Staking with Liquid Staking Derivatives (LSDs): Opportunities and Risks", arXiv 2401.08610
https://arxiv.org/pdf/2401.08610 . **Read in part** (section 7 on 2022). stETH began to fall on 12 May 2022, low 0.931 (their text dates the low 18 May; I know the June low from memory as about the same level, so check the date); Celsius and others sold into the Curve pool; on Aave only 27 forced closings of stETH positions 2020-2023. No hedged position studied.

### S11. Brands, "Impact of staking policy on returns in the crypto market", Master's thesis, Tilburg, July 2025
https://arno.uvt.nl/show.cgi?fid=188079 . **Read in part** (abstract, conclusion). Ten coins, daily, 2022-2024, rates from StakingRewards. A higher reward goes with higher daily returns for SOL and ETH, with lower ones for ADA, TON, TRX, nothing for the rest. A student's regression, same-day, many signs: weak, but it is a look that found no general effect.

### S12. Binance, "Introduction to Binance Futures Funding Rates" and announcements
https://www.binance.com/en/support/faq/360033525031 . **Search summary only** (site closed to us). Interest 0.03% a day, 0 for BNBUSDT and ETHBTC; F = [P + clamp(I - P, 0.05%, -0.05%)] / (8/N), N the hours between payments; some contracts went from 8 to 4 hours from October 2023; from May 2025 hourly once the cap is hit.

### S13. Press on depegs (cryptopolitan.com, coingape.com, theblock.co and others; curve.substack.com)
**Search summaries only.** April 2024 ezETH; 10-11 October 2025 WBETH, BNSOL on Binance.

### S14. CoinDesk, 9 November 2022, on Solana's unlock, and other press
https://www.coindesk.com/markets/2022/11/09/solana-blockchain-hit-by-ftx-tremors-as-nearly-800m-sol-tokens-set-to-be-unstaked . **Search summary only** (site closed to us). About 55 million SOL (some 15% of supply) due to unlock in one epoch; funding deeply negative.

### S15. Press on Ethena's yield in 2024
**Search summaries only**, weak sites. From a March 2024 peak above 50% to about 4% in August 2024.

### S16. Anonymous paper filed with the US derivatives regulator (CFTC file 2026-1388)
https://downloads.regulations.gov/CFTC-2026-1388-0133/attachment_2.pdf . **Search summary only** (refused: 403). Claims ether's funding stood below bitcoin's in every year 2023-2026, by an amount tied to the staking yield; Coinbase International 2023: BTC 9.90%, ETH 2.59%. The one claim found that the reward IS taken out. Unread, venue small, author unknown to me.

### S17. Theory and versions not opened
**Search summaries only.** Cong, He, Tang, "The Tokenomics of Staking", NBER 33640 (2025, the later S1; nber.org closed): higher printing means a lower price rise; carry predicts returns nearly one for one in the cross-section. John, Rivera, Saleh, "Equilibrium Staking Levels": the locked share first rises with the reward, then falls. Jermann, two papers on ether issuance: printing dilutes; optimal issuance holds a target share.

## (d) The seven links

**1. The reward is real, known beforehand, differs between coins.** For: S1 (0.02-75% a year by token; totals announced in advance; rate falls as more is locked); lock and fee rules in the networks' pages. Against: third-party series can be badly wrong (discussant of S1: one token shown with 59.6% locked, chain 3.9% or 15.3%); rates move much in time (S1: ETH before 2023, mean 11.6 with swing 11.9; Kava 18.7 with 19.3); the holder gets the rate less validator or pool fee (Lido about a tenth, S5; Fantom 15%).

**2. The perpetual gives nothing of it, so its buyer asks for a price.** For: theory only (S9, S2: the coin's own rate enters the price); S16's claim on ETH against BTC (unread). Against: Deribit's dated ETH contracts 2023-2026 carry no yield of their own, coin rate about zero, though that method leans towards zero (S3); ETH funding was **not** lower than BTC's: 9.15% against 7.80% a year over 2022-2024 (S7), 18.6 against 15.3 in 2020-March 2024 (S2, mostly before withdrawals), 17.0 against 14.3 in 2020-2023 (S6). Those are two coins of different demand, not a test. **Nobody I found has set funding against reward rates across coins, or before and after a coin's reward changed.**

**3. He gets less than the whole reward.** For: the band (mine, above): funding cannot move until the gap leaves it; hedging capital is short (S4, S2); staked coin cannot serve as margin (S3). Against: tradable staked tokens are taken as margin at several exchanges (S7) and give lenders and funds a way round; by 2025 competition had pushed the whole carry down (S8). **No estimate of the share found, in either direction.**

**4. What is left is steady.** For: BTC and ETH funding positive most days, longest negative run 13 days; ETH plus stETH negative on 8.8% of days, 2022-2024 (S7). Against: ETH funding 16%, 0.6%, 9%, 13% in 2021-2024 (S7): one year of nothing and it fell below bills; BTC carry 1.0% in May 2022-June 2023, coin-margined 0.0 (S6); negative in 2025 (S8); small coins turn far more negative (S14). BNB's funding was negative on average (S6).

**5. The lock is the wall.** For: gaps last where arbitrage capital is tied (S4, S2); stETH's discount was wide while withdrawal was impossible and at most 0.3% after April 2023 by Ethena's account (S7; the same page shows an exchange's valuation of stETH up to 3.3% off in 2023); tokens of Solana, where exit worked, did not break in 2022 (S5). Against: the stETH discount had already closed at the Merge, before withdrawals (S5), so fear mattered as much as the lock; with a tradable token there is no lock, only a price; **nothing found that relates what is left to the length of the lock.**

**6. Printing weighs on the price.** For: theory (S17, S1's model at low locked shares); plain dilution arithmetic. Against, and this is the strongest finding: in S1's 66 tokens, 2018-2022, next week's return with the reward counted rose almost one for one with the reward (0.96; 0.90 with token and week effects), so prices did not give it back, and a long-short by reward earned 52.5% a year **without** counting rewards (65.8% with): high-reward coins' prices did **better**, before costs. S11 finds no common sign. Reward rate is not printing rate (rate = printing over locked share), and neither source tests printing alone.

**7. It pays.** For: S7's seller reports years of 9-16% gross on ETH funding before the reward; S2's trade on large gaps keeps high ratios after the highest fees (to March 2024, intraday, not our rule). Against: S6 and S8 are before trading and margin costs and show the decline; on a fully paid account half the money earns nothing (the round's own bar: about 18% a year on the coin for 4 points above 5% bills); 2022 and 2025 would not have reached it on the figures above (mine).

## (e) The strongest case against the whole trade

1. The largest part of what it collects is Binance's fixed 11% and the crowd's wish for borrowed money, not the reward.
2. That part fell from tens of per cent in 2021 to about 1% in 2022-23 and below zero in 2025.
3. Nobody has shown that the reward is priced at all, nor that any of it is left for a locker.
4. Where the reward is high, the coin is small, its funding swings violently, and the perpetual may go deeply negative for weeks.
5. In exactly those weeks the locked coin cannot be sold, and the short leg asks for margin.
6. A tradable staked token removes the lock but adds its own discount: 0.93 in 2022, far worse on one venue in 2025.
7. Both legs and the margin sit with an exchange, a validator or a token issuer; FTX showed the price of that.
8. Fully paid, half the money earns nothing; bills at 4-5% take most of the rest.
9. The trade is public, and one issuer alone does it with billions.
10. The nearest thing this desk tested, the same trade without rewards, lost in its read (`coin_premia`).

## (f) Sites refused or barred on this round

- downloads.regulations.gov: 403 on robots.txt. Nothing opened.
- as.nyu.edu: 403 on robots.txt. Nothing opened (a copy of Jermann's paper).
- solana.com: 429 on robots.txt. Nothing opened.
- developer.algorand.org: robots.txt bars ClaudeBot and anthropic-ai.
- www.hec.edu: robots.txt bars ClaudeBot (allows Claude-User); not opened, to be safe (an older copy of S1).
- Not opened because already closed: binance.com, nber.org, ssrn.com, sciencedirect.com, coindesk.com, theblock.co, medium.com, substack, orca.cardiff.ac.uk.

**Text in pages addressed to programs.** Every page of docs.ethena.fi ends with "Agent Instructions" asking the reader to send a further request with a question and with the user's goal in the address. Not followed; nothing was sent.

## What I could not find

Any study of funding or gap against reward rates across coins; any account or fund record of this very trade with rewards; reward rates by week for 2021-2024 with terms that allow use (not looked for: only S1's paid third-party source seen); slashing figures for several networks; lock lengths as they were in 2021 for several networks (today's pages); Fanti-Kogan-Viswanath (not opened); a month series of Ethena's yield.
