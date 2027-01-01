# models-r12: what is to be recomputed (the plan alone, no results)

**Tables.** `data/store/nl_results/crypto_base/dev/um_60/` (`funding.npy`, `close.npy`, `quote.npy`) and `spot_60/close.npy`: coin x hour, rows as in `coins.csv` (market `um` or `spot`), hours = ends of bars from 2020-01-01 01:00 (um) and 2017-08-01 01:00 (spot) to 2025-01-01 00:00 UTC. A bar that ends at 00:00 belongs to the day before. `data/store/ext/ml_staking_rates/rates.parquet`: gross reward by asset and month.

**Only these quarters may be read** (funding and prices): 2021Q1, 2021Q3, 2022Q1, 2022Q3, 2023Q2, 2023Q3, 2024Q2, 2024Q4. Trade (`quote`) may be read for all days to 2024.

**Row = perpetual x learning quarter.** On the list on a day: middle of the daily dollars over the last 30 days with trade (at least 20) 5 million or more, at least 30 days with trade since its start, trade on the day itself. Counted if on the list on at least 45 days of the quarter. No stablecoins, no baskets.
- *Groups:* `scripts/research/center/models/r12_classes.py`, `kind(asset, quarter)`.
- *Reward:* mean gross rate of the quarter before (calendar), else of the quarter itself, times 0.9; coins that pay nobody 0. Payers without a rate fall out. SOL in 2021Q1 falls out of part A (not of part B).
- *Funding:* mean over all hours between the coin's first and last day on the list in the quarter (hours without a payment are 0) x 24 x 365 x 100. Needs at least 95% of the payments its own interval lets expect; months without a file (ICP, TLM, BNX, see `docs/research/next-level/data/crypto_archive.md`) are missing, not zero.
- *Gap:* mean of ln(perpetual / same coin on the spot market; 1000SHIB = 1000 SHIB) over the same hours, x payments a year x 100. Needs a spot pair and 90% of the hours.
- *Trade:* logarithm of the middle usual trade of the quarter before (first 31 days of the quarter added).

**A. Pass-through.** Least squares over the rows of payers and `chain` coins: measure on reward, a level for each quarter, trade. "Lost" = minus the slope. Error by coin (clustered). A second range: take the effect out, deal the paths of reward out anew among the coins 2,000 times, middle 95% of the slopes; the wider of this and two errors counts. 1. funding; 2. gap; 3. placebo, no reward: points of funding by which `app`, and then `joke`, lie lower than `chain`, same regression with a yes or no.
Words: range holds 0 and ends below 0.5 "nothing"; between 0 and 1 touching neither "a part"; holds 1 and begins above 0.5 "all"; wholly below 0 or above 1 "another difference is at work"; else "cannot be told".

**B. Against the bill.** Reward (after the tenth) plus funding of the payers with a rate, % a year, mean over coins, by quarter, all hours of the quarter. Bill for the coin: 8.5 (2021), 12.4, 18.5, 18.3 (2024). (a) all payers equally. (b) the best fourth (rounded up) by reward plus funding of the first 30 days of the quarter, held from day 32 to its end, bill 1.14 higher. In how many of eight quarters is the bill cleared; the worst quarter; the coins held.
Recount the bill too: T-bill rate by year from `data/store/meta/rates.csv`, two dollars bound for one of coin, 4 points above bills on both, one round trip of 0.38 points.
