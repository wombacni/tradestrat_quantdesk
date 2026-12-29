---
id: ma_gmx_follow
title: "Do accounts on GMX that won go on winning, and does a follower at Binance keep any of it? Monthly choice from the past, October 2023 to November 2026"
team: "research center, department masters, round masters-r02 (approved by the head as a test on 29 Dec 2026)"
published_evidence:
  - "Zhai 2026, arXiv 2608.04373, sections 1 to 3 read: ranking of Hyperliquid wallets by price move ten seconds after an order lasts from ten days to the next ten (0.52), worth 2 to 3 bp"
  - "Barber, Lee, Liu, Odean 2014, search excerpt: the best 500 day traders of Taiwan went on earning after fees, under 1 in 100 of all"
  - "Against: 'To follow or not to follow', QREF 2018, search excerpt: following the highest past returns on a social platform lost heavily"
role: alpha
universe: "accounts of GMX version 2 on Arbitrum that were busy the month before and usually hold for at least 12 hours; addresses 0x30 to 0x37 left out (seen)"
dataset: "ext/ma_gmx_accounts (position changes) with ext/crypto_archive (Binance USD-margined perpetuals, 5-minute bars, funding)"
dev_start: 2023-10-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-11-30
replication: []
benchmark: "the book's own usual weights: the same coins, mean net weight of the 28 days before, no costs"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "50 followed accounts, 1,250 dollars each, fixed, fully paid; account of 25,000 dollars"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "AGAINST if the book's mean net lead over its usual weights in 2025 and 2026 is zero or below"
  - "not SHOWN unless its one-sided p, by weeks, is at most 0.05 and the book made money after all costs"
---
# ma_gmx_follow: follow the accounts that won before

**Status.** Written 29 December 2026 before anything that links past and later gain was computed for any account or book. Whether and at which commit it is frozen stands in `frozen.csv`. No row of 2025 or 2026 is loaded.

**Plainly.** Every trade on this exchange is public. Each month we take the 50 accounts whose copies would have earned most reliably in the months before, copy their new positions at Binance a few minutes later with a small fixed stake, and ask whether that earns more than holding the same coins in the usual proportions.

## 1. What was counted beforehand

Notes: [count](../../center/departments/masters/notes/masters-r02_count.txt), [chances](../../center/departments/masters/notes/masters-r02_words.txt), [data sheet](../data/ma_gmx_accounts.md). Books there were drawn at random, returns centred within each month, no mean printed.

- 1,961,707 position changes, 150,558 accounts, 672,496 closed positions; the middle one lives 2.1 hours.
- **Least middle holding time decides the cost.** With 50 followed accounts of 1,250 dollars:

| Usual holding time | Eligible accounts a month | Orders a day | Money at work | Cost a year of the account | Swing a year, book | Swing of the lead |
|---|---|---|---|---|---|---|
| any | 467 to 2,290 | 29 | 35% | 31% | 19% | 11% |
| **12 hours or more** | **169 to 746, middle 422** | **19** | **43%** | **16%** | **21%** | **12%** |
| 24 hours or more | 90 to 502 | 16 | 45% | 12% | 20% | 12% |

- Copying every change of size costs about twice as much as one fixed stake a position, so sizes are not copied.
- **Main form: 12 hours, 50 accounts.** 24 hours is cheaper but leaves only 90 to 300 accounts in most months. This was settled on the count alone.
- Volume in coins without a contract at Binance: 0.02%.

## 2. The follower's trade

1. **Clock.** Everything in UTC. Bar k is the 5-minute bar of Binance; its close is the only price used.
2. **Position of an account** in a market and on a side = running sum of increases less decreases in dollars, rows in order of block, never below zero; after a decrease it is zero if below 1 dollar or below 1% of its largest size. Changes of size zero are ignored. The sum is used and not the size the chain states, because one account can hold two positions with different collateral in the same market and side; to us they are one.
3. **Entry:** the account opens from zero. We trade at the close of the first bar that ends at least **60 seconds** after the block. The index was one second behind in five readings; a program that asks once a minute and sends an order gets this. Mean delay about 3.5 minutes. **Beside it, described only: one hour instead of 60 seconds. No third delay.**
4. **Exit:** the account has cut the position below half of its largest size so far, or closed it, or was liquidated (on the chain an ordinary close); same delay. At the latest 30 days after entry. If exit and entry fall on the same bar there is no trade. After any exit of ours, and after a position was left out, it is not entered again before the account has closed it.
5. **Stake.** An account has 1,250 dollars, split into as many equal places as it usually had positions open at a time when it opened one (median over the followed trades of the 183 days before the month, rounded up, at least 1). A position takes a free place; if none is free, or if the account's stakes would pass 1,250 dollars, it is left out. **Open positions keep their place and their stake over the turn of the month.** Each account has one list of followed positions, made forward in time with the places of the month of entry; score, step A and book all use this list. The stake is fixed at entry: gain = stake x side x (price / entry price - 1). It is not adjusted later.
6. **Account of 25,000 dollars:** if a new position would bring the stakes in use above 25,000, it is left out and counted. Gains and losses are kept apart and never staked.
7. **One net position a coin.** Orders are the change of the net position; one below 100 dollars waits until the difference is larger, except when the target is zero.
8. **Short that doubles:** closed at the first close at 1.9 times the entry price or above.
9. **Coins.** `markets.csv` fixes which GMX market is which Binance contract, from the public list of 29 December 2026. Shares, metals, energy and indices are out. No bar at that moment: the position stays cash.

**Costs:** fee 5 bp on every dollar traded; half-spread 1 bp in BTC, ETH, SOL, 4 bp in all others; funding at every stamp on the net position. The spreads are assumptions, hence double costs beside it. Cost depends on who is chosen: the count gives 10% a year for the accounts most short and 23% for the most active.

## 3. Who is followed

On the first of each month, 00:00, from rows whose bar has ended by then:

1. **Busy:** in the calendar month before at least 5 decreases above zero and 10,000 dollars traded.
2. **Holds long enough:** at least 5 positions closed in the six months before, middle life at least 12 hours.
3. **Daily lead of its follower:** the rule of section 2 for this account alone with a stake of 1, after its costs, less its own usual weights (mean net weight by coin over the 28 days before, empty days count as zero) times the day's change **and funding** of the coins. A holder who is always long has no lead, however much the market rises.
4. **Score** for look-backs of 2, 4 and 6 calendar months, or as far as the data go: `sum(x) / sqrt(sum(x²) + 20 s²)`, x the daily leads on days with a position or usual weights, s² the mean of x² over all eligible accounts and days of that look-back. With few days the score is near zero, with many it is a t-value. **The score used is the mean of the three.** No look-back is chosen.
5. **The 50 highest,** equal stakes. **One person, many accounts:** no rule, because the count finds next to none (7 accounts in 15 months would have been skipped); the number is printed.
6. Only positions the account opened inside the month (by the block) are followed, each to its own end, also when the account is not chosen again. An account that stops keeps its stake idle until the month ends; accounts that lost everything stay in with their loss.

**Traps, in one line each.** Hedges, oracle delay, price-impact refunds, funding of GMX: the score is the follower's gain at Binance, not the account's. Luck: shrinking, and only months after the choice count. A rising market: point 3. Known once followed: result by half-year.

## 4. Step A, once, October 2023 to December 2024: do winners go on winning?

For each month and each eligible account: **y = the sum of its daily leads of section 3, point 3, over the days of the month**, positions held since before included. An account that does nothing has minus its usual weights' result. (So y holds more than the book, which follows only new positions.)

**Goes on only if** the 50 best accounts by score (those the book would follow) lead the remaining eligible accounts by **at least 0.5 points a month**: mean y of the 50 less mean y of the rest, mean of the 15 months. 0.5 points is what following costs (16% of the account a year over fifty stakes of 5%, so 0.52 a month), measured against a pool that only loses its costs. If the rest is worse than that, the gap can pass while the fifty still lose; gate B is there for that, and the lead of the fifty stands beside the gap.
**Changed twice, both times before any figure.** The card said "rank correlation at least 0.05", the first draft 0.03. The program on made-up worlds showed that a rank correlation over all accounts is the wrong measure: if 15 of 100 accounts hold all the skill, as the studies of day traders suggest, a true 20% a year gives a correlation of only about 0.03 and would have been stopped in 15 of 40 worlds. The book lives on the fifty best, so the gate asks for them.
Printed without a gate: the 15 monthly rank correlations of score and y (made-up accounts without skill give -0.003 to -0.017 here, not zero) and their mean; the gap without the account that adds most to it; whether the best fifth is above the middle three fifths; y by fifths before and after costs, the worst fifth too (the rejected card `ma_gmx_against`); the same without the costs of both sides.

## 5. Step B, once, only if A passes, same months: the book

**Goes on only if the mean net lead of the book from 29 October 2023 on is above zero** (before that the usual weights are not filled). A pass is no evidence. Printed: table of section 7.

## 6. The read, once, on the head's written order: 1 January 2025 to 30 November 2026

The rows are loaded after the order. Before any figure of the read, the price GMX executed at is compared with the Binance contract by market (no gain is needed for that); a market more than 5% off in the middle is named on the page and stays in, because the list is frozen (ANT and LIT are names an older coin once had). The book of section 5 runs on without a break and is counted whole from 1 January 2025, 00:00, positions still open at that hour's price; the usual weights of January look back into December. What is open at the end is closed at the last bar.

**One claim: the book's mean net lead over its usual weights is above zero.** Lead of a day = net result of the book as a share of 25,000 dollars, less mean net weight by coin of the 28 days before, times the coins' changes and funding of the day. The usual weights pay no costs. t from weekly sums (Monday to Sunday, broken weeks at the ends dropped) with Newey-West errors, 4 lags, against t with weeks - 1 degrees of freedom.

- **SHOWN:** lead above zero, one-sided p at most 0.05, and the book made money after all costs.
- **AGAINST:** lead zero or below.
- **NOT SHOWN:** the rest.

**Before the owner only if** SHOWN **and** the book made at least 10% a year fully paid at single costs. Otherwise the page says: "real, but too little". SHOWN below 10% opens no further version.

If the read is due (A and B passed, no error found by skeptic or checker), the head orders it; a refusal needs a reason outside the figures. After step A has run, plan and program are not amended. If the program stops before a figure of the read is printed, only what stopped it is mended, in loading or in writing out, never a rule, and written down. If the checker's program gives another word, the weaker word stands until the difference is explained.

## 7. Shown beside the word, deciding nothing

Money a year and largest loss first, by year and half-year; swing; money at work; orders a day; cost a year. Then: one hour instead of 60 seconds; costs twice; 25 and 100 accounts; without the best account, the best month, the best coin; long and short apart; the usual weights' own result and bitcoin at the same money at work; **the lead over a simple trend book** (each coin of the book by the sign of its past 28 days, same money at work each day), because a mere trend habit can look like skill; positions left out for lack of room.
**With a loan:** stakes doubled, at most 50,000 dollars in use on 25,000 of capital, everything closed when the account falls to 5% of the positions held.

## 8. What it can show

Weeks drawn whole from centred random books, brought back to the scatter that centring takes out, a true effect added. The monthly gap between fifty accounts and the rest scatters by 2.2 points, the largest value measured with traits that are not past gain (the others 1.1 to 1.7). 99 weeks in the read. In 100:

| True net lead a year | Stopped at A | at B | **SHOWN** | of these 10% a year or more | NOT SHOWN | AGAINST | SHOWN if chosen books swing 1.5 times as much |
|---|---|---|---|---|---|---|---|
| 20% | 11 | 3 | **62** | 55 | 23 | 1 | 34 |
| 10% | 26 | 13 | **17** | 15 | 35 | 8 | 9 |
| 5% | 37 | 21 | **5** | 4 | 25 | 12 | 3 |
| 0 | 49 | 26 | **1** | 1 | 11 | 13 | 1 |
| -16%, no skill, costs only | 81 | 18 | **0** | 0 | 0 | 1 | 0 |

A and B are dealt independently here; in truth they go together, so a little less is stopped.

**The finished program on made-up markets** (30 to 80 worlds a row, no skill in the first):

| Planted, true lead of the read | Stopped at A | at B | SHOWN | NOT SHOWN | AGAINST |
|---|---|---|---|---|---|
| none, -16% | 27 of 30 | 1 | 0 | 0 | 2 |
| spread over all accounts, +18% | 2 of 80 | 12 | 44 | 19 | 3 |
| spread over all accounts, +8% | 5 of 40 | 7 | 4 | 18 | 6 |
| held by 15 in 100, +20% | 8 of 80 | 2 | 51 | 17 | 2 |
| held by 15 in 100, +9% | 14 of 40 | 0 | 6 | 16 | 4 |

If few accounts hold the skill, A stops a true 10% in about one of three cases.
**Without any skill, on real prices to 2024** (the skeptic, made-up accounts): A passes in 16 to 28 of 100, A and B both in 4 to 14 of 100, more than the first table says, because the two go together. So the read can be spent for nothing in up to 1 of 7 such cases; SHOWN stays near 0.
SHOWN needs a measured net lead of about 14% a year.

**Honest reading:** it decides well at 20% and badly at 10%. NOT SHOWN says little. The lead must bring 16% a year before a dollar is left. My own expectation is near zero after costs, 1 chance in 15 that it ends before the owner.
**Money and lead stand side by side in every table.** The result in money is mostly the coin market: random books swing 21% a year, books of accounts all on one side 44%. A largest loss near 50% is possible.
**If the lead is gone with one hour of delay, the page says so in its first sentence.** "One second behind" rests on five readings of one night.
**Known beforehand:** the coin trend rules of the desk have read 2025 and 2026, and the falls of 10 October 2025 and of autumn 2026 are known. No account data of these years has been seen by anybody here.

## 9. Not tested

Trading on GMX itself, copying sizes, other exchanges, orders above a few thousand dollars, what happens when many follow the same accounts.

Settings: `config/research/ma_gmx_follow.yaml`. Code: `scripts/research/center/masters/follow/`. Before the freeze it runs on made-up rows only: no skill; planted skill; an always-long holder in a rising market; a short that doubles; a position over the turn of the month; and once at the size of the read (about 5 million changes, 150 coins, 23 more months) for memory and time, limit 4 GB.
**Terms of the data:** no row, no table by account and no chart of a single account leaves the store.

## 10. Rules for the programmer

The checker listed 50 places that can be read in two ways ([note](../../center/departments/masters/notes/masters-r02_readings.md)). His column "I take" holds where the text above is silent, except:

- **1.** `scripts/research/center/masters/follow/markets.csv` is the frozen list (126 markets, 91 contracts). A market not in it stays cash; no renames.
- **2.** One account alone: stake 1 split into its places, no limit of the whole account, no smallest order.
- **3, 5.** Places by month of entry, one list, open positions keep theirs (section 2, point 5).
- **10.** Running sum with the 1% rule (section 2, point 2). **9.** In one block increases before decreases.
- **12, 14.** Largest size since the account opened, checked after each block; 30 days = 8,640 bars after the entry bar.
- **18, 19.** Orders net in coins; all coins are checked at every bar at which any target changes, not at every bar; the difference is valued at that close.
- **20.** Does not arise: the whole book is counted.
- **23, 24, 25.** Usual weights: marked value held, mean of the 28 days before, always divided by 28, only whole days before the day at hand; for the book as a share of 25,000 dollars. The first days of the data stay in the scores.
- **29.** s² per choice month and look-back, pooled over the account-days that enter x, eligible accounts of that month only.
- **34.** 50 are taken whatever the sign of the score.
- **35.** The rule is gone; the count uses his reading.
- **37.** Does not arise: y is a sum of days. **39.** At the end of 2024 open positions are marked, not closed.
- **43.** Lead, p and word all on the 99 whole weeks from 6 January 2025 to 29 November 2026.
- **Funding** at midnight after the last day of a period lies in the next month's file, which is refused; that one stamp is missing in each period.
- **50.** The account with a loan starts with 25,000 dollars on the first day of each step's window.
- **48, 49.** Without the best account the next one moves up. Long and short apart: the positions the book took, each side netted alone. One hour of delay: choice and places of the main form. Bitcoin and the trend book take the money at work at 00:00 of each day.
