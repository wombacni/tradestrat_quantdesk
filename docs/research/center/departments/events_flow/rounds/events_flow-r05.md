# events_flow-r05: the seller announces himself

Stage: `scouting`, opened 30 December 2026, 16:50 UTC. Lead: `rc-lead`. **No return after a deposit has been computed on this page.**

## What I change after the last feedback

- **Searched before anything else** (round 4 was a repeat): exchange inflow, deposit, on-chain, wallet, whale, token transfer, unlock, netflow, seller. Only `ca_float_growth` (supply leaving old addresses, rejected for its size) and `cr_dilution` (supply figures of a vendor) come near. Neither asked who sends to an exchange. Nothing on record for flows.
- **The comparison that hurts goes into the rule** (round 3: calm shares without a jump earned as much): coins with the same past return and volume and no deposit are the other leg, not a table beside it.
- **Size and count before any load:** the round stops at the first of the four questions that kills.

## Sources read

One scout ([note](../notes/events_flow-r05_sizes.md)), one data engineer ([wallets](../notes/events_flow-r05_wallets.md), [contracts](../notes/events_flow-r05_contracts.csv)). **Nobody was found who gives a size for tokens on a later day.** The one study of many tokens (Benedetti and Rodriguez-Garnica 2025, 498 to 512 tokens to June 2021, manuscript read) sets deposits against the return of the **same** day and counts transfers into trading pools as deposits, where the transfer is the sale. Ether: net inflow comes before lower returns for one to six hours (Chi, Chu, Hao), explaining 0.1 to 0.2% of the movement. Against: falls come first and deposits follow (Hoang and Baur, summary only); large deposits of Bitcoin, Ether and Solana at Binance explain 0.2 to 5% of the falls of the next hours (Presto Labs).

## Question 1: enough coins, yes

[Count](../notes/events_flow-r05_count.txt), program `r05_count.py`. Of 396 perpetuals of 2021 to 2024, 124 live on Ethereum and 74 on several chains; 12 or so of these mainly elsewhere are left out. Above 10 million dollars a day, mean of the Mondays [least week]: **53 [16], 68 [45], 74 [43], 93 [63] in 2021 to 2024.** 169 coins ever, 31 of them ended.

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
