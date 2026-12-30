# events_flow-r05: the seller announces himself

Stage: `closed`, opened 30 December 2026, 16:50 UTC, handed in the same evening for `ideas_review`. Lead: `rc-lead`. **No return after a deposit has been computed on this page.**

## What I change after the last feedback

- **Searched before anything else** (round 4 was a repeat): exchange inflow, deposit, on-chain, wallet, whale, token transfer, unlock, netflow, seller. Only `ca_float_growth` (supply leaving old addresses, rejected for its size) and `cr_dilution` (supply figures of a vendor) come near. Neither asked who sends to an exchange. Nothing on record for flows.
- **The comparison that hurts goes into the rule** (round 3: calm shares without a jump earned as much): coins with the same past return and volume and no deposit are the other leg, not a table beside it.
- **Size and count before any load:** the round stops at the first of the four questions that kills.

## Sources read

One scout ([note](../notes/events_flow-r05_sizes.md)), one data engineer ([wallets](../notes/events_flow-r05_wallets.md), [contracts](../notes/events_flow-r05_contracts.csv)). **Nobody was found who gives a size for tokens on a later day.** The one study of many tokens (Benedetti and Rodriguez-Garnica 2025, 498 to 512 tokens to June 2021, manuscript read) sets deposits against the return of the **same** day and counts transfers into trading pools as deposits, where the transfer is the sale. Ether: net inflow comes before lower returns for one to six hours (Chi, Chu, Hao), explaining 0.1 to 0.2% of the movement. Against: falls come first and deposits follow (Hoang and Baur, summary only); large deposits of Bitcoin, Ether and Solana at Binance explain 0.2 to 5% of the falls of the next hours (Presto Labs).

## Question 1: enough coins, yes

[Count](../notes/events_flow-r05_count.txt), program `r05_count.py`. Of 396 perpetuals of 2021 to 2024, 124 live on Ethereum and 74 on several chains; 16 of these, mainly at home elsewhere, are left out. Above 10 million dollars a day, mean of the Mondays [least week]: **53 [16], 68 [45], 74 [43], 93 [63] in 2021 to 2024.** 169 coins ever, 31 of them ended.

## What the count of step 2 must show (written 30 December 2026, before any file of the bucket was read)

Width, from coin-weeks drawn by lot: one coin short against five of the list with the nearest past week and trade swings 12.5% a week (mean of 2022 to 2024; 2021: 21.5%), the week's mean 5% wider than independent cases. A book of one fifth against another swings 15% a year, fully paid, half on each side.
Costs: four trades a case, 26 bp at 6.6 bp each (18 at 4.5). The ranked book turned over once a week: 6.9% a year.

| Needed, before costs, a case held a week | 3 cases a week | 10 | 20 | Ranked book, spread a week |
|---|---|---|---|---|
| to be seen in 50 of 100 cases over four years | 1.13% | 0.74% | 0.60% | 0.74% |
| for a true Sharpe ratio of 1.0 after costs | 1.31% | 0.84% | 0.67% | 0.84% |

**Large deposit:** on one day, one sender (behind the deposit address, all his transfers of the day added) brings at least a tenth of the coin's trade in the Binance perpetual that day, or more than stands on the bid side within 1% (from 2023, where the book is known). Known at 00:00 UTC, sold at 01:00.

The idea dies without a return if one of these holds:

1. **Event form:** fewer than 3 large deposits a week over all coins, after taking out exchanges and two-way wallets. **Ranked form:** fewer than 40 coins a week with deposits by at least three separate senders.
2. **Noise:** more than two thirds of the money that reaches exchanges is no sale in sight (from exchanges, from wallets that also receive from exchanges within the four days read, gone again to the same sender within two days).
3. **Known already:** same-day return and trade explain more than half of the ranks of the reading (rank regression across coins, mean over days).
4. **Too small to be possible:** ceiling of the price move = 1.0 x the coin's daily swing (30 days to the day before) x root of (deposit / trade of the day). The constant 1.0 is the upper end of published values as I remember them (0.5 to 1), and the trade of one exchange stands for the whole market, which also flatters. (a) The ceiling of the middle large deposit, less the share of 2, must exceed the first line of the table at the counted number of cases. (b) The same with half of the block sold before we come: by the root rule 29% of the move is then left. If (a) holds and (b) does not, the card says so and the advice is no.

The days: 24 blocks of four days in a row, one every two months of 2021 to 2024, first day by lot. The same 96 files as approved, but in blocks: the second question needs two days after the deposit. Fixed before step 1.

**The clock (30 December, 17:27 UTC, by the head's word).** The laptop's line fell from 9 to about 0.5 MB/s. So the load takes every second block first (the 1st, 3rd, 5th and so on of the draw, one every four months), then the others. What lies there complete at **19:30 UTC** is judged: all 24 blocks, or else the first half, 12 blocks; if the half is not complete by then, as soon as it is. Decided by the clock. Seen by then: a trial of the program on the five blocks of February to October 2021, which showed about four large deposits a week, 58% no sale in sight and ceilings above the bar; it changes nothing in the conditions.

**Access.** `api.github.com` answered the data engineer 403, the hourly limit for a shared address, no ban on programs; left alone for this round. Single public files were read at `raw.githubusercontent.com`, another service (head, 30 December 2026: fine, no loops over it).

## What the count shows

At 19:30 UTC 81 of the 96 days lay there: the first half, 12 blocks, 24 judged days, is what counts. [Deposits](../notes/events_flow-r05_flows.txt), [ceilings](../notes/events_flow-r05_ceiling.txt), [chances](../notes/events_flow-r05_chances.txt), [collectors](../notes/events_flow-r05_collectors.txt). Transfers agree with Coin Metrics' own count (27 coins, middle ratio 1.00).

| Condition | Found | Verdict |
|---|---|---|
| 1. Event form: at least 3 large deposits a week | 6, 11, 41, 53 a week in 2021 to 2024 (the book is known from 2023); by the tenth of the trade alone 6, 11, 8, 6 | holds |
| 1. Ranked form: 40 coins with three separate senders | 44, 52, 51, 69 a day, least 30 | holds |
| 2. At most two thirds no sale in sight | 61%. Half of all money comes from other exchanges. With pools and unseen origins 77% cannot be told apart | holds, narrowly |
| 3. At most half explained by the same day and the past | 18% of the ranks | holds |
| 4a. Ceiling of the middle large deposit above what 50 in 100 needs | 0.52% against 0.55%, without taking anything off | **fails, narrowly** (holds narrowly on all 24 blocks, see below) |
| 4b. The same with half sold before we come | 0.15% against 0.55% | **fails** |

- **The large blocks are too small for the coin's trade.** Middle block 1.8 million dollars: 1.6 times the bids within 1%, but only 1.3% of what the perpetual trades that day. The book refills many times a day.
- **The narrow miss of 4a is not what decides.** The mean ceiling is 0.96%, and by the tenth of the trade alone the middle one is 2.2% against 0.81% needed. 4b decides: there half sold leaves 0.63%, in 2023 and 2024 0.31% against 0.83%. Of the twelve cuts I looked at, one reaches the line of 4b by its middle case (a twentieth of the trade, all years: 0.59% against 0.59%, or 0.51% at 4.5 bp a trade), carried by 2021 and 2022; in 2023 and 2024 it has 0.30% against 0.74%.
- **Ranked:** the highest fifth less the lowest has a ceiling of 1.06% a week if every deposit is sold and nothing before us, 0.31% with half sold; 0.74% is needed.
- **What the rule of impact leaves out:** a deposit may also tell bad news, and then the price falls by more than the sale moves it. No source shows that for tokens. The constant 1.0 is from memory.
- **Wallets:** of the money that runs into collectors found from the transfers alone the list names 74% in 2021 and 85 to 90% after; part of the rest are pools and staking contracts. So the labels written later do not hide much. They do not tell custody from trading: the two largest blocks of 20 June 2023 went to Coinbase Prime, a custodian.
- **Several chains:** such coins show a fifth to a third of the deposits of coins at home on Ethereum (2021 to 2023), half in 2024.

**Side check on all 24 blocks** (complete at 20:13 UTC, [figures](../notes/events_flow-r05_all_days.txt); the judgement stays with the clock). Conditions 1 to 3 the same (59% no sale in sight, 16% explained). **4a now holds narrowly: 0.64% against 0.56%.** 4b fails again in every cut: 0.19% against 0.56%; by the tenth of the trade alone 0.60% against 0.87%, in 2023 and 2024 0.42% against 0.87%. Ranked 1.00%, half sold 0.29%, needed 0.74%.
**So the no hangs on 4b, and "half sold before we come" is my assumption, not a measurement.** By the root rule the large deposits would need that next to nothing (2%) is sold by 01:00 UTC of the next day, those of a tenth of the trade that at most a third is. Same-day returns do not tell: large deposits -0.23% in the middle, all coins with deposits -0.26%.

## The head's second question: how many use a coin, how many are new

[Sources](../notes/events_flow-r05_holders_sources.md), [counts](../notes/events_flow-r05_people.txt). **Here a source does give a size.** Price over new addresses: 1.9% a week, 1.5% in the 30 largest coins (2018 to mid-2021). Active addresses over market value among tokens on Ethereum: 3.0%, but 0.9% (t 1.3) in the largest fifth, where our coins are. Against: Cong and others find nothing for that ratio, and nobody has measured 2022 to 2024.
- (All 24 blocks say the same: 42 to 63 coins, 0.89 and 0.76, -0.30.) 40 to 61 coins a day have a market value and 20 or more active senders. Half of the senders are exchanges, deposit addresses and pools. The middle coin has 35 to 127 real ones a day, so a few hundred made-up addresses change a rank.
- The reading is slow: rank correlation 0.89 from day to day, 0.74 over four months. **One day a week is enough.**
- With the past year's return -0.34: partly price turned round. It must be taken out inside the rule; coins without a year of prices need the spot price or stay out.
- **Whole span or less:** all 1,461 days are 92 GB in five columns, 4 hours at 9 seconds a day, 42 hours at this evening's mean of 104 seconds: before 1 January noon it fits only on a good line. A table of the first day of each address by coin would hold at most about 70 million pairs, 0.9 GB, and be blind for its first months. One day a week: 209 files, 13 GB, half an hour to six hours, 0.5 GB kept; "new" then means not seen on any earlier read day.

## Ideas and decisions

| Card | Chance in 100 at the assumed size; at half | Money a year, Sharpe ratio, largest loss (1 case in 10) | Lead's advice |
|---|---|---|---|
| 1. [`ef_new_holders`](../../../ideas/ef_new_holders.yaml) | 0.54% a week (0.9% less 40%): 36; 12. As published 77; 27 | 11%, 0.65, 21% (33%) | a screen on one day a week, or nothing; odds 1 in 15 for Passed |
| 2. [`ef_deposit_event`](../../../ideas/ef_deposit_event.yaml) | half sold, 0.28%: 6; 2 | 0.4%, 0.05, 18% (34%) | reject |
| 3. [`ef_deposit_rank`](../../../ideas/ef_deposit_rank.yaml) | half sold, 0.31%: 7; 4 | 1.2%, 0.07, 29% (46%) | reject |

Fully paid, fixed stakes, four years, 6.6 bp a trade. Losses by the normal law; a short that doubles comes on top (6 of 1,000 coin-weeks).

## What the next round should do

1. **Not read the 165 GB for deposits.** Reopen when a source shows a fall of 1% or more in the week after large deposits of tokens.
2. If the head wants the first card: write the plan, 209 days, past year taken out inside the rule, 2021 shown apart, dropped by the conditions on the card.

## Feedback of the head (30 December 2026)

**Verdict: all three cards rejected, step 3 (165 GB) refused, round closed as not decidable.** I recomputed the deposits from the stored days with my own code: 94 cases, 27 a week, ceiling 0.52% in the middle and 0.15% with half sold before, 0.55% needed; on all 24 blocks 0.64%, 0.19% and 0.56%. The same as on this page.

- **Good:** four conditions written before the first file, judged by the clock and not by the figure; the side check on all blocks is shown although it turns 4a round. The no is said to hang on an assumption. 11 GB instead of 165 were enough to decide.
- **Weak:** the assumption that decides (half sold before we come) could have been given a range on the page before the count. The constant of the impact rule is from memory.
- **`ef_new_holders`:** a real idea with a published size, but 36 chances in 100 at a generous size and 12 at half of it. My own search with other words (on-chain value factor, replication 2022 to 2024, whale deposits, unlocks) found one more figure, 1.35% a week (t 2.2) from before 2022, and nothing after. The question stays open; it is not answered with no.
- **Where next:** nowhere on the chain until a source shows one of the two sizes on the cards. What stays of use: deposits by sender for 169 coins on 96 days, the programs, and the finding that 61% of the money that reaches exchanges is no sale in sight.
- **Where not:** deposits, addresses, holders, supply that moves.
