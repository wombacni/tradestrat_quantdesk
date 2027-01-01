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

Changed against the order, with the head's word: **the lot comes before the breaking question,** because funding is most of what the hedge earns. Eight of sixteen quarters, one of each neighbouring pair, all coins; [`r12_halves.py`](../../../../../../scripts/research/center/models/r12_halves.py), seed fb65209f, drawn once on 1 January 2027.

- **Learning:** 2021 Q1, 2021 Q3, 2022 Q1, 2022 Q3, 2023 Q2, 2023 Q3, 2024 Q2, 2024 Q4.
- **Left alone:** 2021 Q2, 2021 Q4, 2022 Q2, 2022 Q4, 2023 Q1, 2023 Q4, 2024 Q1, 2024 Q3. May 2021, Luna, FTX and the hot start of 2024 lie there. The workshop sees no great break and must not pretend to know what one costs.
- **The door** ([`r12_door.py`](../../../../../../scripts/research/center/models/r12_door.py)), after the skeptic broke it once: prices of a quarter are divided by the coin's own first price in it and an empty row stands between quarters, so that no return of a closed quarter can be formed; a lot changed by hand opens nothing; a month without a file of funding is empty and not zero; no other program of the round may name the price tables. Eleven tests.
- **What is really unseen** (the skeptic): the height of funding in all sixteen quarters is known to this desk. New is only how it lies between coins with high and low reward. A good result of the hedge as a whole on the other half would be weak evidence; only what comes from the reward is new.
- **Looks:** at most 60 numbers, each a row in `trials.csv`.

**Which coins pay** was written down by hand ([`r12_classes.py`](../../../../../../scripts/research/center/models/r12_classes.py)) and mended after the skeptic before anything was seen: 66 payers (16 with a rate to be had), 18 old coins with a chain of their own that pay nobody, 17 jokes, 27 applications; the rest unclear and left out.

## 7. Plan of the breaking question, second draft (before any figure)

**The comparison that counts.** Four fifths of the answer is payers against coins that pay nobody, so these must be alike in all else. Counted on the learning quarters, without funding ([table](../notes/models-r12_groups.txt)):

| | Coins | Usual trade a day, middle half | Age, middle | Kind |
|---|---|---|---|---|
| payers with a rate | 16 | 51 to 397 million, middle 153 | 724 days | programs (69%), own chain |
| **own chain, pays nobody** | 18 | 25 to 388 million, middle 85 | 731 days | payment, mined (83%) |
| applications | 27 | 17 to 91 million, middle 41 | 531 days | |
| jokes | 17 | 91 to 354 million, middle 163 | 131 days | |

Same age, trade not far apart; jokes and applications are no match. **The form that counts from now on: payers with a rate against own-chain coins that pay nobody, log of the trade of the quarter before held equal, each quarter its own level.** What can still differ by itself: a mined coin has miners who sell ahead (funding down), old payment coins have quieter buyers (down), lockers of ATOM, SOL, TIA, INJ also got gifts of other coins (true reward higher than the table, so b too high). New coins sold short by those who got them free push funding down; both groups are old, so this matters little.

**What is measured,** coin by quarter, at least 45 days on the list, funding files complete:
1. *What the hedger loses:* funding paid to the short, % a year, on the reward of the quarter before, after the usual fee of a tenth. Slope b = points of funding lost for each point of reward.
2. *Whether anybody prices the reward:* the mean gap per payment period x 1,095, so in % a year as well, on the same reward. Slope g. Needed because of the band: in the skeptic's invented market a reward priced **fully** in the gap takes only 0.53 out of funding. Beside both stands the share of payments off the fixed part.

**The words, for b and for g, each by itself.** Range = two errors by coin or the middle 95% of 2,000 re-dealings of the rewards among coins, whichever is wider.

| Range | For b (the hedger's money) | For g (the market) | Said when true, 7 payers / 16 payers |
|---|---|---|---|
| holds 0, below 0.5 | nothing taken out | nobody prices it | 60 / 84 in 100 |
| between 0 and 1, touches neither | a part taken out | priced in part | 25 / 60 |
| holds 1, above 0.5 | all taken out: dead as a steady holding of all payers | fully priced | 52 / 76 |
| wholly below 0, or wholly above 1 | another difference between the groups is at work; nothing said on link 3 | the same | 5 or fewer in a clean world |
| anything wider | cannot be told | cannot be told | the rest |

The chances come from the program itself ([`r12_reward.py`](../../../../../../scripts/research/center/models/r12_reward.py), `invented`) on invented funding: own level of a coin 5.5 points, 8 points of noise a quarter; the range holds the truth in 90 to 96 of 100 cases. If payers share a level of their own, all of this is too kind: hence the next paragraph. In 2021 Q1 there is no quarter before in the rates; the rate of the quarter itself is used, and SOL is left out there.

**Placebo, fixed now:** own chain, applications and jokes against each other, no reward in it. If own chain and applications differ by 5 points of funding a year or more, the word is "cannot be told" whatever b says, and the look inside coins carries the question.

**Beside it, no words:** exact rates only; a yes or no for "pays" beside the reward; payers alone; eight-hour contracts only; without the trade; 2021 left out; printing by the rule in place of the rate; BNB for itself (its fixed part is zero; never in the answer). Coins without a good word remain visible: the rated payers are living coins but for FTM and POL, which only changed their names.

## 8. The second look, in any case: the same coin before and after

Dates written down before any funding was seen. "Reward" is gross, as the source says.

| Coin | What changed | When | Reward | In learning quarters | Source |
|---|---|---|---|---|---|
| SOL | first reward ever paid | 10 February 2021 (epoch 150; none before) | none, then about 9% (8% by rule, years of the chain longer than ours, seven tenths locked) | 1 January to 9 February against 11 February to 31 March 2021 | [helius.dev](https://www.helius.dev/blog/solana-issuance-inflation-schedule), **page read by me** |
| ATOM | printing capped at 10% | 25 November 2023 | by the proposal 19% to 13.4%; by the growth of supply in our store (19.2% a year in 2023 Q2 and Q3, 12.9% in 2024 Q2 and Q4) and two thirds locked about 26% to 17.5% | 2023 Q2, Q3 against 2024 Q2, Q4 | **seen in our own store** (`cr_coinmetrics`, supply only); proposal 848 by search summary |
| KAVA | printing ended, fixed pot instead | 1 January 2024 | 24.5% to 7.75% | the same | Kava 15; Everstake (search summary); our own rates must show it, else struck |

Each against the own-chain coins in the same days; the change of funding and of the gap divided by the change of the reward, the three weighted by the size of the change squared. **What it can see:** if a coin's funding against the others wanders by 8 points from one stretch to the next, the error of the three together is about 0.4. So it tells none from all in seven of ten cases and nothing finer. Thin, but free of the question whether the groups are alike. Not used: ether (September 2022 changed the rate and ended mining in the week of the fork, lockers were paid since December 2020), Algorand (its largest change lies in a closed quarter), Hedera and Zilliqa (no rate or date read), coins listed with their reward (no before).

## 9. The bills, before any funding

What coin and short together must bring in a year (reward after the validator's fee, plus funding, plus what the gap does), for one dollar of coin. One round trip a year: coin 10 bp fee and 2 bp spread, perpetual 5 and 2, each twice, 0.38 points. Account = coin plus margin.

| | Bills | To equal bills, fully paid | **For 4 points above, fully paid** | For 4 above, margin a third |
|---|---|---|---|---|
| 2021 | 0.0% | 0.5 | **8.5** | 5.8 |
| 2022 | 2.0% | 4.4 | **12.4** | 8.4 |
| 2023 | 5.1% | 10.5 | **18.5** | 12.5 |
| 2024 | 5.0% | 10.3 | **18.3** | 12.3 |

With funding at its fixed 11% a year and a reward of 7% a coin brings 18: in 2024 just the line, and only if the perpetual never pays less than the fixed part. What is left out: a rise of more than the margin closes the short unless coins are sold, and the locked ones cannot be (21 and 28 days); tax; the exchange. **So the hedge needs funding that is high and steady, and the reward alone never carries it: 4 to 15 points of reward are spread over two dollars.**

## 10. The breaking question: answered on the learning quarters (1 January 2027, before cost)

Sixteen payers with a rate, 18 own-chain coins that pay nobody, 178 coin-quarters. [All figures](../notes/models-r12_look1.txt). Tezos: powered by TzKT API (tzkt.io).

| For each point of reward | Lost | Range | Word of the plan |
|---|---|---|---|
| **b: funding paid to the short** | **0.48 points** | 0.16 to 0.80 | **a part is taken out** |
| g: the gap, in % a year | 1.04 | 0.44 to 1.64 | **cannot be told** (holds 1, but reaches below 0.5) |
| placebo: applications against own chain, points of funding | 1.4 lower | -2.8 to 5.6 | under the 5 that would have spoiled the answer |
| placebo: jokes against own chain | 6.4 higher | 1.2 to 11.6 | no fair comparison, as feared; not used |

**The word for funding holds** without thin points (0.37, range 0.11 to 0.63), on the six coins with good rates alone (0.36, 0.04 to 0.67), without 2021 (0.55) and on eight-hour contracts (0.41). It rests on neither Avalanche nor Cosmos. Among payers alone 0.72 (0.20 to 1.24): too wide for a word, same direction. By quarter seven of eight show something taken out, none for itself beyond its range but 2024 Q4.

**The same coin before and after does not settle it.** ATOM's reward fell by 7.3 points, its funding rose by 2.0 against the others (one coin scatters by 2.9); KAVA's fell by 8.1, funding rose by 23.1, far more than the reward and so not explained by it alone (its printing for others stopped the same day). SOL's first reward came in the heat of February 2021: funding *rose* by 71 points against the others. Together -1.9 with an error of 1.2: cannot be told. **For the gap the same look gave -11.2 with an error of 1.75,** the opposite of what pricing would do; it rests mostly on SOL's start, but it speaks against the story below and was missing here until the checker named it. November 2023 to February 2024, where ATOM's rate is smeared, lie in closed quarters and are in neither side.

**What was understood** (wording mended after the recount). Between coins a part of the reward is taken out of funding; the middle figure is about half, the range runs from a sixth to four fifths, and no dated change of a reward settles it. A story that would fit: the market prices the reward into the gap, and the exchange's rule (funding stands at 11% a year while the gap is small) hands a part back to the short. **It is a story and not shown:** the gap's range holds a half as well as the whole, and the look inside coins contradicts it.

**What it means in money, a rough reckoning from middle figures only** (% a year on the coin, before the costs of the round trip are checked again):

| Learning quarter | 2021 Q1 | 2021 Q3 | 2022 Q1 | 2022 Q3 | 2023 Q2 | 2023 Q3 | 2024 Q2 | 2024 Q4 |
|---|---|---|---|---|---|---|---|---|
| middle funding of the payers | 91 | 18 | 3 | -5 | 4 | 0 | 9 | 12 |
| middle reward after the fee | 10 | 9 | 10 | 8 | 7 | 6 | 6 | 7 |
| together | 101 | 27 | 13 | 3 | 11 | 6 | 16 | 18 |
| needed for 4 points above bills (section 9) | 8.5 | 8.5 | 12.4 | 12.4 | 18.5 | 18.5 | 18.3 | 18.3 |

Passed in 2021 and by a hair in early 2022, level at the end of 2024, missed by 3 to 12 points in the other four. (With means instead of middle figures, section 11, early 2022 missed as well.) What threatens the hedge is not the pass-through but the two dollars it binds.

**Left out or changed, by name.** Two planned lines are struck. "BNB for itself": its rate was never found, so nothing could stand beside its funding, which was known before (`models-r11_bnb_funding.txt`). "Printing by the rule in place of the rate": the rule's printing is in the rates file for eight coins only, too few for a word; it returns in link 6. `beside` broke off at its first start with an error, before any figure; I then put "the six coins with good rates" in the place of two finer cuts of the thin points, after the answer had been seen and on the head's reminder. Counted number by number, 42 of 60 looks are used (16 of them are the single quarters).

## 11. Link 4: is what is left steady? Plan, written before the look (2 looks, the head's line)

**Line:** reward after the validator's tenth plus funding, in % a year on the coin, clears the bill of section 9 (fully paid, 4 points above bills) in **at least five of the eight learning quarters.** The worst quarter stands beside it. If (a) and (b) both miss, the hedge is closed for good as a steady holding and the quarters left alone are not opened for it.

- **(a) All payers with a rate, held equally.** One round trip a year, as in section 9. The mean of the coins, not the middle one.
- **(b) The best fourth, chosen anew.** The head's form was "by reward plus funding of the quarter before". **The lot forbids it:** the quarter before is closed for seven of the eight (only 2023 Q3 follows a learning quarter), and choosing by it would open it. So the choice is made inside the quarter: reward plus funding of its first 30 days, the best fourth (rounded up) held from day 32 to its end, one day for the trade. A full round trip each quarter, so 1.5 points a year of cost instead of 0.4, which raises the bill by 1.1. Chosen on a fresher figure than the head's form, so if anything kinder.
- **Two points of the head, fixed before the look at (b)** (he accepted the changed form on 1 January 2027): the bill is a yearly rate and the two months held are set against it as a yearly rate; beside it stands the account over the whole quarter, in which the first 32 days earn bills and the full round trip is paid. With 6 to 13 payers a quarter the best fourth is two to four coins; the number and the names stand in every row, so that nobody takes two coins for a book.
- **Why (b) is the kindest form allowed:** whoever goes in only while it pays must leave when it no longer does. Locked coins come free after up to 28 days, and funding that was high falls back. `coin_premia` did just that without a lock (3.2 as ratio in development) and lost 1.8 points a year against bills in its read. A looser form would only be that trade again.
- **Not in the figures:** changes of the gap between opening and closing, and forced closing after a rise. Both are left out on both sides of the line.

### What came out (two looks, after cost, [figures](../notes/models-r12_link4.txt))

| % a year | 2021 Q1 | 2021 Q3 | 2022 Q1 | 2022 Q3 | 2023 Q2 | 2023 Q3 | 2024 Q2 | 2024 Q4 | Cleared |
|---|---|---|---|---|---|---|---|---|---|
| (a) all, reward plus funding | 83 | 27 | 10.3 | 6.8 | 8.3 | 8.1 | 16.8 | 16.5 | |
| over the bill | +74 | +18 | -2.1 | -5.6 | -10.2 | -10.4 | -1.5 | -1.8 | **2 of 8: missed** |
| account above T-bills | 41 | 13 | 3.0 | 1.2 | -1.1 | -1.2 | 3.2 | 3.1 | |
| (b) best fourth | 120 | 32 | 12.6 | 12.9 | 4.6 | 12.1 | 20.2 | 23.5 | |
| over the bill | +110 | +23 | -0.9 | -0.6 | -15.0 | -7.6 | +0.8 | +4.1 | **4 of 8: missed** |
| account above T-bills, whole quarter | 38 | 9.6 | 2.0 | 2.1 | -2.5 | -0.1 | 2.6 | 3.7 | |
| coins held | 2 | 2 | 2 | 3 | 4 | 4 | 4 | 3 | |

**Both miss, so by the line the hedge is closed as a steady, fully paid holding of two dollars for one of coin,** and the quarters left alone are not opened for it. (b) missed by one quarter and twice by less than a point, but only as a yearly rate: as money it stands 4 points above T-bills in two of eight quarters, both in 2021. *What the outside reader put right:* section 2 had asked for "above T-bills in most quarters", and that holds on the account in six of eight for both forms. So link 4 as first written held, weakly; what failed is the pay (link 7).

**Understood.** What is left to the locker is real but small: outside 2021 the fully paid account stood on average 1.4 points a year above T-bills (between -1.2 and +3.2), before changes of the gap and any forced closing. The best fourth earned more on the coin in seven of eight quarters (its reward was 3 to 8 points higher), but waiting 32 days and a round trip each quarter took it back: as an account 1.3 points a year above T-bills outside 2021, no better than all. That is a building block at most, and the plain trade without a lock has already lost in its read.

**Arithmetic beside it, no claim:** with a margin of a third of the coin instead of the whole (bills of 5.8, 8.4, 12.5 and 12.3) form (a) would clear five of eight. That is what a loan does to it, and it buys the risk left out here: after a rise of about a third the short is closed while the coins are still locked.

## 12. The recount

`rc-checker`, own code from [the plan alone](../notes/models-r12_recount_plan.md), his figures saved before he opened ours ([note](../notes/models-r12_checker.md)): funding 0.48 (0.15 to 0.80), gap 1.04 (0.45 to 1.65), placebos 1.4 and -6.4, link 4 two and four of eight; coins, rows and every quarter equal, and the same words.

- **The word for funding is firm:** with any one coin left out (0.38 to 0.56), with older coins only (0.50), and with a level of its own for each coin, which needs no comparison of groups at all (0.72, range 0.46 to 0.99).
- **The gap's word hangs on a hair:** two errors alone would say "all", the wider range "cannot be told". The plan takes the wider.
- **Four faults of mine, mended above:** the gap of the look inside coins was missing; "the whole reward into the gap" said too much; "about half" is a middle figure only; "the best fourth was no better off" held for the account and not for the rate.
- **One fault in the program:** empty hours counted as payments, which spoiled the gap of ICP, a coin that is not in the answer. Mended; every figure stays.

Looks used: 48 of 60 (42, two for link 4, four by the checker). The limits of the word: it says that payers and other old coins differ in funding along the reward. Jokes and old coins differ by more (6.4 points) without any reward.

## 13. Link 6, printing and price: counted, not opened

**Against it, first.** [`cr_dilution`](../../../ideas/cr_dilution.yaml): large steps in the supply figure are mostly no releases (5 of 36 drawn), plain dilution brings about 6% a year and would be seen in 20 of 100 cases. [`ca_float_growth`](../../../ideas/ca_float_growth.yaml) was rejected with it. **And the one source that looked finds the other sign:** in Cong, He and Tang (66 tokens, 2018 to 2022, before cost) coins with high rewards rose *more*.

**What would be new:** printing by rule, known beforehand (what lockers and miners are paid, no releases), on alike coins with a chain of their own, held for a month or a quarter. Counted without any return ([table](../notes/models-r12_print_counts.txt), [`r12_print_counts.py`](../../../../../../scripts/research/center/models/r12_print_counts.py)):

| Question | Answer |
|---|---|
| Coins with a known rate of printing | 13 to 20 a quarter, so four to six a side |
| Spread between the third that prints most and the third that prints least | 7.7 points a year (about 9 against 1) |
| Which coins print most | nearly always the same: Polkadot, Kusama, Cosmos, Zcash. One bet on four coins, no ranking |
| What plain dilution brings on one dollar long and one short | 7.7 points a year, **if** the price falls one for one |
| Taken back | 4.4 by funding, since the seller of a paying coin loses about half of its reward (section 10); 0.3 to 1.0 by trading |
| Left on the account | **1.2 to 1.5 points a year, ratio under 0.1** |
| Could 2021 to 2024 see it? | Error 39 points on all four years, 55 on a half. Seen in 7 of 100 cases before cost, where luck gives 5. Visible from 96 points |

The width is borrowed: 3.6% a week is the swing of an *account* with 11 coins a side in `events_flow-r10`, so 7.2% for one dollar long and one short. My first draft took 3.6 for the spread and had errors half as large; the outside reader found it.

**Advice: stop here, none of the 40 looks used.** The handbook says the count ranks and does not kill. It decides here because the gain that is hoped for is 1.6 times its own cost and funding where the workshop rule asks for three times, and because one bet on the same four coins for four years could not be told from luck at thirteen times its size. (The funding taken back is not the reason: at either end of its range the chance stays as low.)

**The sign of the source,** long the coins with high rewards: at its full size (52% a year before cost) four years would see it in 39 of 100 cases, at half in 17. And we have rates only for coins that are still alive, which flatters just the long side. It needs a rate table with the dead in it.

## 14. The outside reader: was it given a fair chance?

His [note](../notes/models-r12_outside.md), 1 January 2027: **"A fair chance for the form that was tested (two dollars for one of coin, held steadily), not for the idea."** His three corrections stand above. What he adds:

- **The yardstick decides.** With the whole dollar as margin form (a) clears two of eight, with 0.65 or a third five, and with the coin itself as the margin of a short that is settled in the coin six of eight, 6.7 points above T-bills outside 2021 as an upper bound. That last is no loan: what the short loses in a rise the coin gains. It needs a tradable token of the locked coin that an exchange takes as margin. We never weighed it.
- **Link 5 was not looked at,** and this page did not say so. Cardano (no lock) against Cosmos and Polkadot (21 and 28 days) lies in the store.
- **No bad month was computed.** The lot put Luna and FTX among the quarters left alone. The line of 15% largest loss was therefore never tested, only never reached.
- **Not slow enough.** From the first page to the count of link 6 it took an hour and a half; links 4 and 6 were not committed between. He is right about the second half: foundation, lot, skeptic and recount were careful, links 4 to 6 were run through.

| What a believer would still try | What it needs | His odds |
|---|---|---|
| **One dollar:** staked ether or Solana as margin for its own coin-settled short | funding of coin-settled contracts, daily prices of the tokens, which exchange took them as margin and since when | 1 in 12 for 4 points above T-bills |
| **Link 5:** is more left where the lock is longer? | in the store, 2 to 4 of the 12 looks left | 1 in 5 that it shows, 1 in 30 for money |
| Locked payers long, non-payers short | rates of the dead coins, days of hand work | 1 in 25 |

**The lead's view.** The first is the better idea, and it fits how the owner wants to hold a position: fully paid, no loan, one dollar. Against it: of our coins only ether and Solana have such tokens of size, ether's reward is 3%, so nearly all of the income is funding again, and that trade (`coin_premia`) lost in 2025 and 2026 even with a margin of a third. I would count first, without a figure of income: since when, where and at what discount such tokens were taken as margin. Link 5 is cheap and closes the chain honestly; I expect nothing from it in money.


## The head's word after link 4 (1 January 2027, 23:55)

1. **The steady holding, fully paid with two dollars for one of coin, is closed:** two and four of eight quarters where five were asked. The part left alone is not opened for it.
2. **The round stays open for the two questions the outside reader found unasked,** one after the other, each with a commit before the next:
   - **The one-dollar form** (the locked coin's tradable token is itself the margin of a coin-settled short). First a count and the terms, without a figure of income: which exchange took which token, since when, at what discount, what happens in a fast fall of the token against its coin. Then the bill. It is neutral, hedges itself and binds the money once: that is what the owner asked for, and an upper bound of 6.7 points above T-bills outside 2021 deserves an honest answer. Against it from the start: two coins at most, nearly all income is funding, and the plain trade lost in 2025 and 2026 (`coin_premia`).
   - **Link 5, the lock:** at most four looks, its line fixed first.
3. **Link 6 is stopped** at the count, with the unit mended. The reason is the handbook's "three times the cost", as the reader says, and not that the count kills.
4. The line for link 4 was mine and stricter than section 2: held as written there (above bills in most quarters), missed as a find. Both belong in the result.

## 15. Way A, step 1: the one-dollar form (2 January 2027; no figure of income, nothing loaded)

Page: [`models-r12_one_dollar.md`](../notes/models-r12_one_dollar.md), sources [`models-r12_margin_sources.md`](../notes/models-r12_margin_sources.md).

- **Was there a place?** For ether yes, from about May 2023 (OKX with its own token; with stETH from November 2023 at half its value and up to 50,000 dollars; Deribit from July 2024). For 2021 and 2022 and for Solana nothing dated, FTX aside.
- **Mechanics:** it hedges itself, but not freely. After a doubling of the coin the account owes as much ether as it is worth, with interest or constant turning of tokens into ether. Everything lies at one exchange.
- **Bill:** one dollar halves the bar, from 18 to about 9% a year. Of that 6 to 7 points must be funding, for ether the reward is only about 3.
- **Judgement:** closed for testing. Twenty months of one coin in two warm years, whose funding stood in section 5 before the round began: a test would repeat two known numbers. That it earned 4 points above T-bills in 2025 and 2026: 1 in 20.

## The head's word on the one-dollar form and link 5 (2 January 2027)

1. **Accepted: closed for testing on 2021 to 2024.** A test that repeats two known numbers of one coin would look like a find and be none. The rule for later stays on the page (a staked token counted at 0.9 or more, ether's funding two points above T-bills for some months): something to show the owner when it happens, and his alone to decide, since everything would lie at one exchange.
2. **Link 5 opens with a line that can change something:** the payers whose lock is 21 days and longer, held equally, clear the bill of section 9 in at least five of the eight learning quarters, AND keep more of their reward than those that come free within three days, by more than one error. Both, or the lock is no wall that pays. At most four looks; then the entry, the card and the end of the round, whatever comes out.

## 16. Link 5, the lock. Plan, written before the look (four looks, the head's line)

**Line, both halves or nothing:** payers whose lock is 21 days and longer, held equally, clear the bill of section 9 in at least five of the eight learning quarters, **and** keep more of their reward than those that come free within three days, by more than one error.

| Coins with a rate | 2021 Q1 | Q3 | 2022 Q1 | Q3 | 2023 Q2 | Q3 | 2024 Q2 | Q4 | Middle reward |
|---|---|---|---|---|---|---|---|---|---|
| **21 days and longer:** Polkadot 28, Cosmos, Kava, Injective, Celestia 21 | 1 | 1 | 2 | 3 | 4 | 4 | 4 | 4 | 12 to 18 |
| **free within three days:** Cardano and Tezos 0, Sui 1, Polygon and Near 2, Solana 2.5 | 2 | 3 | 3 | 4 | 4 | 5 | 5 | 3 | 5 to 6 |

- **In neither group:** Kusama 7 days, Avalanche 14, Aptos 14 (30 at the start, from memory), ether (no way out before April 2023, a queue after), Algorand (bound for a quarter by promise, not by a lock). In 2021 the long group is Polkadot alone.
- **Days from memory or not confirmed:** Solana, Tezos. The answer is shown without them.
- **Kept** = one plus the slope of funding on the reward, each group its own slope, in one regression with the own-chain coins that pay nobody, the level of each quarter and the trade; errors by coin.
- **Looks:** (1) the long group against the bill; (2) what each group keeps and the difference; (3) the same without Solana and Tezos; (4) beside it the free group against the bill.
- **What it can tell apart,** tried on the real rewards with invented funding: the difference scatters by 0.58. If both keep the same, "more by one error" comes up in 21 of 100 cases; if the long lock keeps 0.75 and the free 0.25, in 52; if all against nothing, in 80. **Thin:** a yes would be half luck, a no says little about the second half. The first half decides.
- **Known beforehand:** all payers together cleared two of eight; the long locks are the coins with the highest rewards, which the best fourth of link 4 held often. So the first half is half foreseen. Odds that both halves hold: 1 in 12. The long group also has the higher reward in every quarter, so lock and reward cannot be told apart here.

### What came out (four looks, [figures](../notes/models-r12_link5.txt); recounted blind, every figure equal)

| | Long lock | Free within three days | Asked |
|---|---|---|---|
| Quarters above the bill | **3 of 8** (worst -20.4) | 2 of 8 (worst -12.1) | 5 of 8 |
| Share of the reward kept | **0.38** | **1.06** | long more than free, by one error |
| Difference | **-0.68, error 0.25** | without Solana and Tezos -0.44, error 0.26 | |

**Both halves missed, the second the other way round.** Who can leave at any time keeps his whole reward; who is bound for three weeks or more loses three fifths of it. The sign stays with any one of the five long coins left out (-0.53 to -0.84, checker).

**Understood.** The lock is no wall that pays. If anything the sellers of the perpetual press hardest just on the coins that pay much and bind long. Whether that is the lock, the high reward or the family cannot be told: four of the five are of the Cosmos kind, and all five pay more than nearly all the free ones. This direction was not in the line, so it is a hint and no finding.

**It also changes how the answer of section 10 is to be read.** "About half is taken out" is no rule for every coin. It is the middle of two groups: in the coins that come free nothing is missing, in the five that bind long about 9 points a year of funding are. "A part is taken out between coins" stands; it is carried by a few high payers.

## 17. What the round found

| Link | Answer |
|---|---|
| 1 Rewards real, known, different | Yes: 3 to 20% a year, 16 coins, none of them dead |
| 2 and 3 Does the perpetual charge for them? | A part is taken out of funding between coins: 0.48 points for each point (0.16 to 0.80), recounted blind. Carried by the coins with high rewards and long locks. Not shown where a coin's reward changed |
| 4 Is the rest steady? | Above T-bills in six of eight quarters, by 1.4 points a year outside 2021. Four points above in two (all) and four (best fourth) of eight, five asked |
| 5 Is the lock the wall? | No: three of eight, and the bound keep less |
| 6 Does printing weigh on prices? | Stopped at the count: 7 chances in 100 |
| 7 Does it pay? | No. Two dollars bind too much; the form with one dollar had a place for ether only, from 2023, in years whose answer is known |

**In one sentence:** the reward for locking is real, but where it is large the perpetual takes most of it back, and what is left does not pay for the money it binds.

**Not tested, by name:** largest loss and bad months (Luna and FTX lie in the quarters left alone), changes of the gap in the account, dead coins, the sign of Cong, He and Tang, ether's fees to lockers.

**The three notes, after the fact.** First odds of the lead 1 in 20 for the pay (it did not), 2 in 3 that less than half of the reward is taken out (0.48: undecided). Sources read in full: 7 of 17. Links looked at one by one: 2 to 5; link 6 counted. Looks: 54 of 60, and 0 of 40.

**The quarters left alone stay unread** for a better question on funding and rewards.

## 18. Lessons, drafted for the head

1. **Ask first how many dollars an idea binds.** One sum with T-bills (18% a year needed on two dollars, 9% on one) told more about the end than all later looks, and could have stood on the card.
2. **Funding is a return.** Whoever reads it "without a price" has opened most of what a carry trade earns: lot and lock come before it.
3. **An average between coins can be two groups.** "Half is taken out" was nothing in six coins and three fifths in five.
4. **Write the unit beside a borrowed figure** (account or spread). The width taken from another page was wrong by a factor of two, there and here.
5. **Read the terms of a data source before the first sample, and again before the load.** Two of five approved sources barred it.
6. **A missing value stored as zero is a claim.** The funding of three coins stood at zero for 11 quarters in tables that many rounds have used.

**What the next round should do:** nothing more on this ground with these years. Worth a card of its own only with a rate table that holds the dead coins. For the owner, when it happens: a staked token counted at 0.9 or more, and ether's funding two points above T-bills for some months.

## Feedback of the head

**Closed on 2 January 2027: too little for the money it binds, and the best-led round so far.**

- **Very good:** nothing closed was opened, and three times that was so only because the lead set my order right: the lot before the breaking question, the form of link 4, the two sources I had wrongly approved. Each answer was recounted blind. Faults were named before anybody asked. And an idea was closed by its own advocate with the sentence "a test would repeat two known numbers and look like a find".
- **What we know now:** of the reward for locking a part is missing in funding, between coins, and nearly all of that sits in a few high payers; who sells the perpetual against a coin with a small reward and no long lock loses nothing of it. Steady and above T-bills in six of eight quarters, by 1.4 points a year outside 2021: real and too small, since two dollars are bound for one of coin.
- **Weak:** links 4 to 6 in minutes, again; the gap inside coins left out at first. Both mended.
- **Lessons taken into the handbook:** how many dollars an idea binds comes first; funding is a return; terms are read before the first sample and again before the load.
- **For the owner, when it happens:** staked ether counted as margin at 0.9 or more, and its funding two points above T-bills for some months.
- **Left unread for a better question:** eight quarters of funding and price between coins with and without reward.

