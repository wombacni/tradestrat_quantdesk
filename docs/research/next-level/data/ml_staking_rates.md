# Reward of a coin locker, by asset and month, 2021 to 2024

**Verdict: limits. Good for ADA, DOT, KSM, XTZ to mid 2024, KAVA's level and ETH's consensus part; everything else is rough. Not for a test of dead coins, single-month changes of KAVA before 2024, or rates after commission.**

**What and origin.** Request `ml_staking_rates` (models, approved 1 January 2027), loaded the same night. Code: `scripts/research/center/models/r12_rates_load.py` (resumable) and `r12_rates_build.py`. Files in the main checkout: `data/store/ext/ml_staking_rates/` (`raw/<source>/`, `requests.log`, `rates.parquet`, 9.5 MB). 625 requests in the load, no source stopped.

| Source | Assets | Terms as read 1 January 2027 |
|---|---|---|
| api.koios.rest | ADA | API use by scripts and AI agents expressly allowed (section 18) |
| api.tzkt.io | XTZ | free, no key; **wherever a figure is shown, name TzKT** ("Powered by TzKT API", link to tzkt.io) |
| rpc.polkadot.io, kusama-rpc.polkadot.io (Parity) | DOT, KSM | no key; parity.io terms hold no bar on programs |
| api.data.kava.io | KAVA | "free, public archive nodes", no terms stated |
| `cr_coinmetrics` (store) | ETH, AVAX, ATOM | CC BY-NC |
| hand table `models-r12_rates_hand.csv` | SOL, POL, APT, ALGO, TIA, SUI, INJ, NEAR and shares only | published points, each with address and date read |

**Not loaded:** ccvalidators (ATOM: its terms forbid copying without written permission) and FastNear (NEAR: its documentation asks for a key). No figure of either is in `rates.parquet`.

**Columns.** `asset, month, supply, locked, issued_per_year_to_lockers, reward_pct_gross, locked_share_pct, lock_days, exactness (good|rough), source, basis`. `basis`: `chain` (node or explorer) 223 rows, `rule` 124, `interpolated` 11, `search_summary` 7, `page` 4, `barred_summary` 21 (rests on a search summary of a site closed to us: everstake, medium, theblock, polygon.technology, Algorand's governance site, messari). To show the answer without the thin rows keep `chain` and `rule`. Rates are **gross**: before validator commission, slashing, tips and MEV.

| Asset | Months with a rate | How the rate is made | Mean 2021 / 22 / 23 / 24, % |
|---|---|---|---|
| ADA | 48 | pool rewards / active stake of the epoch holding the 15th, x73 | 5.0 / 4.0 / 3.4 / 2.9 |
| DOT | 48 | last era's validator reward / its total stake, x365.25 | 14.1 / 14.8 / 19.0 / 16.8 |
| KSM | 48 | the same, x1461 | 15.7 / 16.3 / 18.0 / 17.3 |
| XTZ | 48 (7 rough) | new coins of the month before the 15th / (staked + delegated) | 5.9 / 6.2 / 6.3 / 8.0 |
| KAVA | 31, from June 2022 | what a validator's reward pot gains in 50 blocks; largest of three validators | - / 21.9 / 18.2 / 7.5 |
| ETH | 27, from October 2022 | staked = (30 days' issuance a year / 166.3)^2 | - / 4.6 / 3.8 / 3.0 |
| AVAX (rough) | 48 | (720M - supply) / supply x 11% | 11.0 / 9.0 / 7.3 / 6.2 |
| ATOM (rough) | 36, from 2022 | 91-day growth of implied supply, less community tax, / 66% staked | - / 17.2 / 23.5 / 16.8 |
| hand (rough) | SOL 16, APT 9, POL 8, ALGO 6, TIA 3, NEAR 2, INJ 1, SUI 1 | see the hand table | |

**The change at the end of 2023** (month on the 15th, % a year):

| | 23-06 | 07 | 08 | 09 | 10 | 11 | 12 | 24-01 | 02 | 03 | 04 | 05 | 06 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ATOM | 25.3 | 24.8 | 24.4 | 23.9 | 23.4 | 23.1 | 21.6 | 19.4 | 17.1 | 16.2 | 16.2 | 16.3 | 16.4 |
| KAVA | 14.0 | 15.5 | 17.3 | 21.0 | 21.2 | 22.5 | 19.9 | 7.9 | 7.0 | 7.4 | 7.3 | 7.2 | 7.4 |

KAVA's step is sharp: supply growth stops in January 2024 as well. ATOM's is smeared over about three months, because each figure looks back 91 days.

**Checks (protocol section 7).**
- Doubles: none. Rows after 2024-12: none. Gaps inside a loaded asset's span: none. Rates of zero or below: none. Same value two months running: none.
- Jumps over a third: KSM December 2022 (9.9 to 18.7: reward per era 458 to 816 KSM on chain; cause not looked up); KAVA November 2022 (24 to 14: noise of the method or a change, not settled) and January 2024 (20 to 8: real, see above).
- Time: UTC. DOT and KSM blocks within 12 hours of noon on the 15th, KAVA within 24.
- Supply against Coin Metrics, median of ours / theirs: ADA 1.04 (48 months), XTZ 1.04, DOT 1.02 (`SplyCur`, 17), KAVA 1.00 (implied, 31). **KSM 1.37 against implied supply** (up to 1.67): theirs is circulating and odd; ours is the chain's own total.
- Issued against Coin Metrics `IssTotNtv` (30 days): XTZ 1.04, DOT 0.78 (theirs includes the treasury's part: as expected), ADA 1.22 with a range of 0.23 to 1.91 (their daily figure is lumpy).
- Published figure rebuilt: staked share December 2024, DOT 50.6% (Polkadot forum digest: 50.8), KSM 45.3% (44.9), search summary.

| Asset | Two dates against a second source |
|---|---|
| DOT, KSM | shares of December 2024 above; rates have no second source |
| ADA | June 2022 and June 2024: Coin Metrics issuance over Koios stake 3.8 and 2.7%, ours about 4.0 and 2.9 (not fully independent) |
| XTZ | June 2021 and June 2022: Coin Metrics issuance rate over the same stake about 5.7 and 6.2%, ours 5.8 and 6.0 |
| KAVA | May 2024: the node's own `annualized_rewards` 7.13, ours 7.2 (same node); supply 1.00 of Coin Metrics. **No independent rate** |
| ETH | June 2023 staked 18.1M (about 19M active validators' coins, from memory); June 2024 31.0M (about 32M, search summary) |
| AVAX | supply March 2023 405M against VanEck's 422M (4% low); April 2022 rate 9.0 against Messari's "about 10%" for Q2 2022 (both search summaries). **No dated yearly reward for 2023 or 2024 found** |
| ATOM | March 2023: 23.1 against Everstake's 22.0 (inflation 17.0 against 16.2). 2024: no second figure; 12% supply growth stands against a legal inflation cap of 10% (more blocks a year than the rule assumes, not proven) |
| hand rows | one source each |

**Traps.**
- KAVA before 2024 moves by several points from month to month: a withdrawal inside the 50 blocks shrinks the gain; use a mean over months or quarters.
- XTZ after June 2024 is an average of stakers and delegators; stakers got more.
- ATOM rests on Coin Metrics' supply (100 days or so restated once) and on a share held at 63.6 to 66.4% from three points.
- `lock_days` is today's knowledge of each network (models-r12_rates.md, step 2); ICP 180 and XTZ's delegation are not confirmed; ETH has none (no exit before April 2023, a queue after).
- FTM, ICP, TRX, MINA: rows with a locked share and **no rate**.
- **No dead or fallen coin** (LUNA, WAVES, TOMO, NU) and no rate for most of the about 76 paying coins.
