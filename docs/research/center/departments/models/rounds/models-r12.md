# Round `models-r12`: what is a locked coin worth against its own perpetual?

Opened 1 January 2027, night. A long round (handbook, section 4, point 8; time until the evening of 3 January). Lead: `rc-lead`. Stage: scouting. Order: [charter](../CHARTER.md), "Round 12". Card: [`ca_staked_hedge`](../../../ideas/ca_staked_hedge.yaml). Sections 1 to 3 were written before any figure on rewards or funding by coin was looked at.

## What I change after the last feedback

- `models-r11`: a figure must not hang on one report, and a fee is looked up, not remembered. Here every reward rate needs a second source or a check against the coin's own supply, and every fee its page.
- `momentum-r12`: 96 looks in five and a half minutes. Here each link is opened alone, understood in two or three sentences, committed by the head, and only then comes the next. No program runs two links.
- `masters-r12`: every figure says "before cost" or "after cost".
- `cross_asset-r11`: three notes on the card before the first figure (section 3).

## 1. The question

Many networks print new coins and give them to those who lock theirs. Who does not lock is diluted. Whoever holds only the perpetual (a bet on the price, without the coin) gets nothing of it.

If everybody could lock, sell the perpetual and keep the reward without risk, the perpetual would have to pay its holder for what he misses: funding would stand lower by the whole reward. Then nothing is left for us. If funding stands lower by less, the rest belongs to whoever can lock.

**A trap seen before the first figure.** Binance sets funding as the gap between perpetual and coin plus a fixed interest part of 0.01% each eight hours (11% a year), and holds it at exactly that figure while the gap is small. So funding can stand at 11% a year although the perpetual trades a little *below* the coin. The reward may therefore sit in the gap and not in the funding. Both are to be looked at.

## 2. The chain, each link with what should be seen and what breaks it

| | Link | Should be seen | Breaks it |
|---|---|---|---|
| 1 | The reward is real, known beforehand and differs between coins | rates by coin and quarter from the networks' rules agree with a second source; from about 0 to 15% and more | rates that cannot be had for the dead coins, or known only afterwards |
| 2 | The perpetual gives its holder nothing of it, so he asks for a price | funding and gap lower where the reward is higher, and lower in the same coin after its reward begins or rises | no relation at all: then nobody does this trade, and the question is why |
| 3 | He gets less than the whole reward | funding falls by clearly less than one point for each point of reward | one for one: **the hedge is dead, only link 6 is left** |
| 4 | What is left is steady | reward plus funding above T-bills in most quarters, not only in 2021 and early 2024 | it is the old carry trade with a few points on top; that one lost in its read |
| 5 | The lock is the wall: who locks cannot leave when funding turns | more is left where the lock is longer; what is left is largest after falls, when those who must leave pay | nothing to do with the length of the lock |
| 6 | Printing weighs on the price | coins that print much fall against those that print little, by about what they print | no relation, or only through the young coins with large releases (`cr_dilution`) |
| 7 | It pays | above T-bills on a fully paid account, after fees of the validator, trades, the weeks without reward at the start and the end | bills eat it |

## 3. Three notes before the first figure

- **First odds**, written on 1 January 2027, 21:04 UTC. That the hedge earns 4 points a year above T-bills after every cost, fully paid, largest loss under 15%, on the part left alone: **1 in 20** (the head 1 in 12). That funding falls by less than half of the reward (link 3 holds): **2 in 3**. That a book between coins reaches a ratio of 0.7 after cost there: 1 in 15.
- **Why so low although link 3 may well hold.** A fully paid account holds one dollar of coin and one dollar of margin, and the margin earns nothing. With bills at 5% (2023, 2024), reward and funding together must bring 18% a year on the coin to leave 4 points above bills. Few coins will do that for long.
- **Sources read in full:** 7 of 17. **Links looked at one by one:** none yet.

## 4. The ground, for a stranger

**What is paid, and to whom.** A network of the kind we ask about is kept running by people who lock its coins. For that they get newly printed coins and a part of the users' fees. Who locks nothing owns a smaller part of all coins each year. In 66 tokens of 2018 to 2022 the reward ran from nearly nothing to 75% a year, about 8% weighted by size (S1). The program fixes how much is printed; the rate for one locker falls when more people lock. Whoever runs the computer keeps a tenth or so of it.

**Who does not lock, and why.** Who trades with the coin, has pledged it, leaves it at an exchange, or may need the money sooner than the lock allows: 21 days in the Cosmos family, 28 at Polkadot, two or three at Solana and Near, none at Cardano, no way out at all for ether before April 2023. Since 2021 there are tradable tokens that stand for a locked coin. They take the lock away and put a price in its place: in June 2022 the one for ether stood 6 to 7% below ether (S5, S10), in October 2025 two of them were for minutes worth a small part of the coin at one exchange (S13, summary only).

**Who buys perpetuals, and who sells them.** Buyers want the price with borrowed money; they come after rises. They get no reward. On the other side stand dealers and people who own the coin and sell the perpetual against it. These need money twice, can be closed out when the price rises, and lose all if the exchange fails (S4, S6).

**What ties the two prices together.** Every eight hours one side pays the other. At Binance the payment is the mean gap between perpetual and coin, pulled towards a fixed 0.01% (11% a year). **While the perpetual lies between 0.04% below and 0.06% above the coin, the payment is exactly 0.01%.** In four years that was so in 42 to 50% of all payments of five large coins (S2, table B.1, seen by me). The plain gap would have paid bitcoin's short -3.9% a year, the rule paid him 15.3%.

**What should happen to the reward.** By theory the buyer of a perpetual should pay less by what he misses (S9). But only the payment flows, period after period; a gap that stands still brings nobody anything. So whoever hedges locked coins must first press the perpetual more than 0.04% below the coin before he gives up a cent of the 11%. *Correction of section 1: a reward that shows in the gap alone is not lost to the short; it shows that the market wants to price it and that the rule of the exchange holds it up.*

**What happened to the plain trade** (coin against perpetual, no reward): bitcoin 38.9% a year in the hot winter of 2020 to 2021, 1.0% from May 2022 to June 2023 (S6, before cost); below zero in 2025 (S8). Here: 3.2 as ratio in development, a loss against bills in the read (`coin_premia`).

**What nobody has done,** as far as we could find: set funding against reward rates over many coins, or follow it when a coin's reward begins or changes. The loose evidence points both ways: ether, which pays 3 to 5%, had *higher* funding than bitcoin (S2, S6, S7); one paper we could not open claims the opposite for other exchanges (S16, summary only).

Sources: [`models-r12_sources.md`](../notes/models-r12_sources.md), 17 in all, **seven read in full by the scout** (S1 to S7), four in part, six by summary. I looked up the tables our plan leans on in the texts of S1 and S2. *A doubt of mine on S1:* its regression of next week's return on the reward has an R-squared of 0.23 over 5,745 token weeks. No reward of 8% a year explains a quarter of the weekly swings of coins; a few tokens with rewards of thousands of per cent must carry that. So the "nearly one for one" says little about the coins we can trade.

## 5. What of the funding I know already, before the door opens

By year, from our own records and the sources: bitcoin 31, 4, 8 and 12% a year from 2021 to 2024, ether 38, 1, 8 and 13; BNB 22, -13, -8 and -3 (`models-r11_bnb_funding.txt`; BNB is the one coin whose fixed part is zero). Coin means of August 2020 to June 2023 from S6: LINK 22, LTC 21, EOS 21, ADA 18, ETH 17, DOT 15, BTC 14, TRX 5, BNB 0. From `coin_premia`: 2021 hot, 2022 and 2023 thin, early 2024 warm. So the height of funding by year is no news to me; **how it lies between coins with high and low reward I have seen only in those nine means.** In them the payers (ADA, ETH, DOT: 17) do not stand below the others (LINK, LTC, EOS, BTC: 20) by their reward of 4 to 14; three coins against four, no more than a hint.

## 6. The halves and the lock

Changed against the order, with the head's word: **the lot comes before the breaking question,** because funding is most of what the hedge earns. Eight of sixteen quarters, one of each neighbouring pair, all coins; [`r12_halves.py`](../../../../../../scripts/research/center/models/r12_halves.py), seed = hash of the head's commit that holds the program. The door [`r12_door.py`](../../../../../../scripts/research/center/models/r12_door.py) gives funding, gap and prices of learning quarters only; without a lot it opens nothing. Trade and age come as finished numbers.

**Which coins pay** was written down by hand beforehand ([`r12_classes.py`](../../../../../../scripts/research/center/models/r12_classes.py)): 77 that pay lockers, 74 that pay nobody, the rest unclear and left out.

## 7. Plan of the breaking question (before any figure)

**One look.** For each coin and learning quarter with at least 45 days on the list (usual trade 5 million dollars a day): funding paid to a short in per cent a year; the mean gap in per cent; the share of payments at exactly the fixed part. Each set against the reward rate **of the quarter before** (so it was known), the mean of each quarter taken off, coins with reward zero in it, size of trade held equal. Errors counted by coin, not by quarter.

| Line | Form |
|---|---|
| **The answer** | funding on reward, exact and rough rates together, with coins that pay nobody |
| Beside it | exact rates only; payers among themselves only; without BNB; 2021 left out; each quarter for itself |
| Second half of the same answer | the gap on the reward; share of payments at the fixed part |

**What can be told apart,** tried on invented funding with the scatter between coins that S6 shows (5.5 points) ([table](../notes/models-r12_told_apart.txt)): with nine payers and 30 others the error is 0.20 points of funding for each point of reward. None and all are told apart always, half from either in 72 of 100 cases; with 22 payers in 84. **Among nine payers alone the error is 0.45: none is told from all in 62 of 100 cases, and half from nothing.** Everything hangs on the coins that pay nobody being a fair comparison.

**The words, fixed now** (b = points of funding lost for each point of reward, range = two errors):
- **All taken out:** the range holds 1 and lies above 0.5. The hedge is dead, only link 6 is left.
- **Nothing taken out:** the range holds 0 and lies below 0.5. Link 3 holds; the trade is the old one plus the reward.
- **A part:** the range lies between 0 and 1 and touches neither.
- **Cannot be told:** anything wider. Then the coins whose reward began or changed (ether in September 2022, Cosmos, Celestia's start and others) are looked at one by one, as a second look.

## Feedback of the head
