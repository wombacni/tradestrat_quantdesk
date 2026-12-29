# masters-r02

Department `masters`, second round, 29 December 2026. Stage: `result_review`. **The word of the one test: AGAINST.**

**Question.** On exchanges for perpetuals that run on a blockchain the trades of every address are public. Do addresses that won go on winning on days that were not used to pick them, and is anything left for somebody who follows them later, after costs?

## What I change after the last feedback

- **Robots.txt and terms are a step of their own**, finished and decided before any other request to a site (round 1 broke this twice). The table below says for each source what was read and what was decided.
- **No famous name.** The rule of the round is a kind of data with very many cases, as the head ordered.
- **Count before reading and before cards** (handbook section 4, lessons 42 to 48): scatter from the same kind of case, centred within each period; mean figures are never printed.
- **Access and dead addresses decide first.** A list of today's winners is not a sample. If no permitted source has the losers in it, the round ends there.
- For a follower the expected effect is worked out for what he can really buy (lesson 38): the winner's gain less what is gone before he enters, less all costs.

## Searches in the desk's memory

`research_center.py search`: copy trading, wallet, leaderboard, on-chain, hyperliquid, smart money, trader persistence, follow winners, top traders ratio, retail accounts. Nothing on addresses, copying or on-chain trades. Nearest: `coin_neutral` (Binance's ratio of large accounts was one of eight signals; the book had -0.27 in 2025 and 2026), `ma_event_favourites` (rejected, owner's decision).

## Access

All read on 29 December 2026: robots.txt first, then the terms, then a decision. "Dead" says whether addresses that lost everything are still in it.

| Source | May a program read and store | Account, key, payment | Reach, all addresses or one | Dead | Decision |
|---|---|---|---|---|---|
| **GMX, own public index** (docs.gmx.io, endpoint at Envio) | robots.txt open or missing; terms bar only abuse; use is consent | none | version 2 since August 2023, **all accounts in one table**, 1,000 rows a request | yes | **first choice**, request `ma_gmx_accounts`, step 1 approved; section 4.1 claims rights in the data, so nothing is published |
| **Hyperliquid, information interface** | no robots.txt; terms bar bots only beyond reasonable use | none | one address a request, 60 requests a minute; newest 10,000 fills, history of gain over its life | only if the addresses come from a past day | waits with SQD: alone it knows only addresses of today |
| **SQD Portal, fills of Hyperliquid** | open; "bounded evaluation", not commercial | none | all addresses since 2 October 2025; about 50 MB a month once billing starts | yes | **waits for the owner**: is research for his own trading commercial? Nothing loaded |
| Hyperliquid's files at Amazon | reader pays | account and payment | all, since 2025 | yes | out |
| Hyperliquid leaderboard, vault pages, explorer | robots.txt bars them; stats-data host refused (403) | none | | no | closed |
| dYdX, chain and index | terms of 2026: no clause against programs, use is consent | none | one address a request since October 2023; list of accounts from the chain | probably | reserve, second sample |
| Drift, now Velocity (Solana) | docs open, no terms read | none | all trades by market and day from 2022 | yes | reserve; the exchange changed name and form |
| Gains (Arbitrum and others) | robots.txt open, terms not read | none | not checked | | reserve |
| Dune, Allium, Dwellir, Nansen and the like | | account or payment | | | out |

**Conduct.** Before the head's answer the GMX endpoint was asked for robots.txt and its list of field names, no row. The first form of the request said the terms have nothing on storing; section 4.1 (rights claimed in the data) was missing and was added before loading. Condition of the head for both steps: no row, no table by account, no chart of single accounts leaves the store.

## The count

GMX version 2 on Arbitrum, a fixed 1 in 256 of all accounts, August 2023 to December 2025; nothing of 2026 was asked for. Code `scripts/research/center/masters/r02_gmx_sample.py` and `r02_gmx_count.py`; 5 MB in scratch, addresses replaced by numbers, the key was not kept.

| | In the sample | All accounts, estimated |
|---|---|---|
| Accounts that ever traded | 658 | 168,000; the middle one traded 77 dollars, so most are dust (an airdrop in September 2023) |
| Busy accounts a month (5 closed trades, 10,000 dollars traded) | 3 to 9; in the larger sample of step 1b 32, 41 and 51 | **1,000 in 2023, 1,300 in 2024, 1,600 in 2025** (step 1b; step 1 alone gave 1,200, 1,250, 1,450) |
| Different busy accounts | 61 | 15,600, rough |
| Busy again in the next month | 74 of 150 | about half |
| Days with trades | 865 of 868 | every day |
| Position changes | 17,859 | 4.6 million, about 5,000 requests for step 2 |

- **The gain is very uneven.** 127 of the 658 accounts were ahead, 531 behind. If the tail goes on as in the sample, the ten largest winners hold about half of all gains (31 to 81 in 100), so a sum in dollars says something about ten accounts and not about skill. Any test must weigh accounts equally or by trade.
- **Scatter of a busy account's month:** 98 basis points of the money it traded, centred within the month; the middle half lies within 60.

### A follower's book, measured on accounts drawn at random (step 1b)

1 in 32 of all accounts (5,450), 123,167 position changes, before 2026. Prices of Binance to the end of 2024, so the book runs October 2023 to December 2024. Code `r02_gmx_book.py`. Every return was centred within its month before it was measured; no mean was printed and nobody was chosen by past gain. Accounts are drawn each month among those busy the month before; equal stakes, one net position a coin, fully paid, 25,000 dollars, no order under 50 dollars.

| Followed accounts | Orders a day | Traded a day, share of the account | Money at work | Swing a year | without bitcoin's part | Costs a year at 6 bp a dollar traded |
|---|---|---|---|---|---|---|
| 10 | 6 | 41% | 24% | 14% (13 to 16) | 12% | 8.9% |
| 30 | 15 | 39% | 21% | 11% (11 to 12) | 8% | 8.5% |
| 100 | about 40, projected | not measured | about 20% | 10%, projected | | about 8.5% |

The sample has only 21 to 62 busy accounts a month, so in a few months the book of 30 held fewer, and 100 is projected from the other two. A delay of 1, 2 or 24 hours does not change the swing; what it does to the gain was not looked at. Six basis points are 5 of fee and 1 of half-spread, my assumption. A program can send 15 orders a day; **the number of orders does not end the idea, the cost comes close:** the book must earn 0.8 of its own swing before the first dollar is left.

- **Delay against holding.** The index stood one second behind the clock in five readings (29 December 2026, 03:12 UTC); a block takes a third of a second. The middle position lives 2.2 hours; 16 in 100 end within five minutes, 41 within an hour, 49 within two hours, 79 within a day. A program that looks every minute can follow most positions; one that acts an hour later misses two in five.
- **Liquidations:** 6,519, that is 16 for every 100 closed positions, the same among those of 1,000 dollars and more. A follower who pays in full is not closed with them.
- Two thirds of the money traded is in bitcoin and ether, 1% in coins without a price at Binance.

### The chance to see something

One-sided 5%, in 100. "1.5" = if chosen winners swing 1.5 times as much as random accounts (lesson 43).

| Book, true return after costs | 2024 and 2025 | 2026 alone | all three years |
|---|---|---|---|
| 10 accounts, 20% a year | 64 (1.5: 38) | 41 | 79 |
| 30 accounts, 20% | **81 (52)** | 56 | 93 |
| 100 accounts, 20% | 89 (60) | 64 | 97 |
| 10 accounts, 10% | 26 (16) | 17 | 34 |
| 30 accounts, 10% | **35 (21)** | 23 | 46 |
| 100 accounts, 10% | 41 (24) | 26 | 54 |

Do winners go on winning: about 600 accounts a month are busy in two months running, over 23 pairs of months. A rank correlation of 0.10 is seen in about 100 of 100, 0.05 in 72, 0.03 in 38. This assumes that accounts share a monthly scatter of 0.10 in the correlation (all long in a rise); that was not measured, because measuring it would have linked past and later gain.

### Who pays, and what the pool means for a follower

- On GMX there is no order book. A trader opens and closes at a price from outside (an oracle), and the pool of liquidity providers takes the other side. Winners are paid by the pool, the pool by the losers and the fees. It goes on because the losers feed it.
- So an account can win in ways nobody can copy at Binance: a price that comes late, refunds for balancing the pool, funding of GMX, one leg of a hedge. Only a forecast of the coin that is still right when the follower arrives is worth anything to him, and at Binance other traders pay for it, not the pool.
- Therefore the score must be **what a follower would have gained one hour later at Binance**, never the account's own gain. That removes these traps in one step. There are no market makers with orders in a book on GMX, which removes another.

## Sources read

| Source | Read | What it says for us |
|---|---|---|
| Zhai, "Public Trader Identity", arXiv 2608.04373, 2026 | sections 1 to 3 | On Hyperliquid the ranking lasts (0.52 from ten days to the next ten), in the top twentieth only; worth 2 to 3 bp in ten seconds. Real, but too small and too fast for us |
| Barber, Lee, Liu, Odean, "The cross-section of speculator skill", 2014 | search excerpt | The 500 best day traders of Taiwan earned on after fees; under 1 in 100 of all do |
| "To follow or not to follow", Quarterly Review of Economics and Finance, 2018 | search excerpt | Following the highest past returns on a social platform lost heavily; no plan beat its costs |
| Karakanchev, blog on 277 lead traders of a coin exchange, October to December 2026 | search excerpt, the site was not opened | 17 of the 20 best lost in the next eleven weeks; one market, one author |
| Kawai and others on copy trading of coins, CHI 2024 | not readable with our tools | nothing used |

No scout was started: the evidence above settles which question to ask, and more papers would not change the count.

## Ideas and decisions

| Order | Card | Chance to see 20% / 10% | My expected return after costs, fully paid | Advice |
|---|---|---|---|---|
| 1 | `ma_gmx_follow`: follow earlier winners an hour later at Binance | 81 / 35 | 5% a year, largest loss 15% to 20% | load step 2, then **step A only**: do ranks last at all? A book only if they do |
| 2 | `ma_gmx_against`: against earlier losers | 89 / 41 | about zero | no load of its own; read off step A |
| 3 | `ma_hl_follow`: the same on Hyperliquid | not counted | | waits for the owner's word on SQD, and for card 1 |

**How the 5% comes about** (assumptions, no result): 100 of 1,300 accounts chosen, rank correlation 0.10, scatter 98 bp give a lead of about 18 bp on each dollar traded over the average busy account; half is gone after an hour; 6 bp cost; 3 bp left on 142 times the account traded in a year. With a correlation of 0.20 it is 12 bp and 17% a year.

**My odds:** winners go on winning in some measurable way, 3 in 4; a follower keeps 10% a year or more after costs in 2024 and 2025, 1 in 8; it also holds in 2026, 1 in 15.

**Years.** Choose on the past only, rolling, from August 2023; judged months January 2024 to December 2025 are development; 2026 stays closed and is loaded only for the one read. Nothing of 2026 has been seen here except the present list of market names and the state of the index. Binance prices of 2025 are locked for coins and need the head's word.

**Untouched, free, seen on the way, terms not finished:** dYdX (each account's history of gain since October 2023); Velocity, formerly Drift (all trades by market and day since 2022); the public sample of Hyperliquid's order record of December 2025 by Albers and others.

**Head, 29 December 2026:** `ma_gmx_follow` approved as a pre-registered test in two steps, development to 31 December 2024, judge January 2025 to November 2026 in one read; `ma_gmx_against` rejected as a test; `ma_hl_follow` waits.

## The plan

[`prereg/ma_gmx_follow.md`](../../../../next-level/prereg/ma_gmx_follow.md), counted first: [count](../notes/masters-r02_count.txt), [chances](../notes/masters-r02_words.txt), [data sheet](../../../../next-level/data/ma_gmx_accounts.md).
Row for the data index (for the head): `| [ma_gmx_accounts](ma_gmx_accounts.md) | what traders on GMX v2 held, change by change, by private account number | 1.96 million changes, 150,558 accounts, 2023-08 to 2024-12; 1 in 32 accounts left out | limits: sort by block; no gain, leverage or liquidation flag; rows have no second source; nothing by account leaves the store | none; scripts/research/center/masters/gmx_checks.py |`

## Results, the skeptic, the recomputation

**The skeptic on the plan** ([note](../notes/masters-r02_skeptic_plan.md)): freeze after repairs. The worst fault was mine: step A summed positions opened in the month, while my count had measured everything held; the two agree only at 0.76, and the plan's form partly ranked accounts by long or short. Repaired: y, period edges, open positions at the turn of the month, funding, and chances that were too good (a true 20% a year is now SHOWN in 62 of 100, not 79). Dropped: the one-person rule (7 accounts in 15 months) and the second condition of gate A.
**The checker before the freeze** ([note](../notes/masters-r02_readings.md)): 50 places with two readings, all settled in section 10 of the plan.

**The program** ([folder](../../../../../../scripts/research/center/masters/follow/)): 29 tests, a second slow program by the quant gives the same trades and leads, the whole path ran on made-up rows, also the ends at A and at B. At the size of the read 3.0 GB and 26 seconds. No real step has run.
**Gate A was changed a second time, before any figure.** The quant's made-up worlds showed that a rank correlation over all accounts misses skill held by few: a true 20% was stopped in 15 of 40. It now asks for the fifty best against the rest: 8 of 80.
**The skeptic's second look:** freeze. Without skill the gates let the read be spent in 4 to 14 of 100, more than my table said; SHOWN stays near 0. No fault in the program that changes a figure.

### Development, October 2023 to December 2024 (frozen at 7e7e360473, each step run once)

**Following the fifty best earned 23% a year on 25,000 dollars; holding the same coins in the usual proportions 24% (without costs), bitcoin with the same money at work 38%.** The gain is the rise of the coins, not the choice of accounts. Both gates passed narrowly, so by the plan the read is due. A pass here is no evidence.

| Step | Asked | Found |
|---|---|---|
| A: the fifty best against the other eligible accounts | at least +0.50 points a month of the stake | **+0.55**, error 0.44; above zero in 7 of 15 months; the fifty themselves lose 0.51 a month, the rest 1.06 |
| | no gate | rank correlation of score and later lead +0.001, error 0.019; before costs the fifty make +0.01 a month; no fifth leads before costs |
| B: the book's lead over its usual weights from 29 October 2023 | above zero | **+2.3% a year**, 95 in 100: -17% to +23%; with October 2023 counted -1.0% |

| Book, 1 October 2023 to 31 December 2024 | Money a year | Largest loss | Lead a year (whole weeks from 30 October 2023) |
|---|---|---|---|
| main form, fully paid | +23.3% | -22.9% | +2.8% (error 10) |
| costs twice | +9.0% | -30.9% | -11.1% |
| one hour later | +21.7% | -24.3% | -1.4% |
| without the best account | +16.8% | -22.8% | -2.6% |
| with a loan, the same book twice | +46.7% | -45.9% | +5.6% (error 20) |

Longs made +44% a year, shorts lost 21%. Costs 14% a year, 17 orders a day. All tables: [`step_a.md`](../../../../next-level/results/ma_gmx_follow/step_a.md), [`step_b.md`](../../../../next-level/results/ma_gmx_follow/step_b.md).

- **Checker** ([A](../notes/masters-r02_check_a.md), [B](../notes/masters-r02_check_b.md)), own code from the plan. A: his first figures gave a gap of +0.67, after one reading of his was mended +0.548 as ours; both pass. B: his first figures are ours, every day of the book equal.
- **Skeptic** ([A](../notes/masters-r02_skeptic_a.md), [B](../notes/masters-r02_skeptic_b.md)): no error. "The whole gap is the rest being bad." Fifty accounts dealt at random lead by -21% a year; made-up accounts without skill pass both gates in 4 to 14 of 100. So the choice was probably better than dealing, but that means losing nothing, not earning.
- **A slip of mine:** I first told the head "+2.8% over the whole span"; it is the mean of the whole weeks from 30 October 2023. Over the whole span it is -1.0%.
- For `ma_gmx_against` (rejected): the lowest fifth does not go on losing more than others, -0.24 points a month before costs, third best of five.

### The read, January 2025 to November 2026: AGAINST

Ordered by the head at 06:08 UTC, entered in `locked_reads.csv` at 06:09, run once by the checker at 07:01. Page: [`RESULT.md`](../../../../next-level/results/ma_gmx_follow/RESULT.md).

- Following the fifty best lost **33.0% of 25,000 dollars a year** after costs, largest loss 74.7%, fully paid. With a loan the account was closed by force on 5 June 2026.
- Lead over the usual positions **-28.6% a year** (error 8.6, t -3.32); before costs -13.0% (-30 to +4). Usual positions alone -6.1%, bitcoin with the same money at work -7.2%.
- The fifty best less the other accounts: -0.98 points a month (-1.64 to -0.32), against +0.55 in development; over all 38 months -0.38 (-0.95 to +0.20). Described only, after the word.
- **Checker** ([note](../notes/masters-r02_check_read.md)): every day of the book equal, same word. **Skeptic** ([note](../notes/masters-r02_skeptic_read.md)): no error that makes the loss; it is spread over weeks, coins and accounts.
- **A sentence that did not hold.** After development it looked as if the choice at least avoids bad traders. In the read the chosen did worse than 93 of 100 books dealt at random. It is not on the page.
- Not shown: that earlier winners lose afterwards. No trade against them is proposed: it would be a rule made from the read, and that side pays the costs too.

## What the next round should do

1. Choosing accounts by past gain on GMX is closed, in every setting; the rows to November 2026 are used up for it.
2. `ma_hl_follow` should be closed too unless a reason comes up why skill should last there. The study on Hyperliquid finds rankings that last, but worth 2 to 3 basis points in ten seconds, far below the cost of following.
3. The rows are not used up for questions that do not choose by gain, for instance what the whole crowd holds. I propose none.
4. For the lessons: a gate that compares the chosen with the rest passes when the rest is bad; ask for a gain of the chosen themselves as well. And a statistic over all cases misses skill held by few: test the gate on made-up worlds with concentrated skill before the freeze.

## Feedback of the head

29 December 2026. **Outcome: `useful_negative`.** A question that many people pay money for, answered with all accounts and the losers included: following earlier winners lost 33% of the account a year. I recomputed return, largest loss and years from the daily series.

- **Good.** Access came first and was corrected twice against the team's own wish. The count turned the idea into one that costs could decide. The gate was tried on made-up worlds and changed before any figure. The team refused a sentence I had asked for, that the choice at least avoids bad traders, because the read did not bear it out.
- **Weak.** Gate A compared the chosen with the rest and passed while the chosen lost; gate B asked for more than zero without an error. Together they let about one world in ten without skill through, and this was one.
- **My own part.** I ordered a read that nobody expected to succeed. The plan bound me, and two other ideas fell with it for nothing more.
- **Kept as lessons 52, 53 and 54.**
- **Where next.** The department has asked its two questions about people who win. It rests until there is a third kind of source.
- **Where not.** Any rule that chooses accounts by past gain, on GMX or elsewhere, and any trade against the followed.
