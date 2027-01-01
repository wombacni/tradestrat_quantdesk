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

**The same coin before and after does not settle it.** ATOM's reward fell by 7.3 points, its funding rose by 2.0 against the others (one coin scatters by 2.9); KAVA's fell by 8.1, funding rose by 23.1, far more than the reward and so not explained by it alone (its printing for others stopped the same day). SOL's first reward came in the heat of February 2021: funding *rose* by 71 points against the others. Together -1.9 with an error of 1.2: cannot be told. November 2023 to February 2024, where ATOM's rate is smeared, lie in closed quarters and are in neither side.

**What was understood.** Whoever locks and sells the perpetual loses about half of his reward through lower funding and keeps about half. The middle figures fit one story: the market takes the whole reward out of the price of the perpetual, and the exchange's rule (funding stands at 11% a year while the gap is small) hands about half back to the short. In the skeptic's invented market, full pricing in the gap gave just 0.53 in funding and 0.98 in the gap. But the gap's own range is too wide to say so.

**What it means in money, a rough reckoning from middle figures only** (% a year on the coin, before the costs of the round trip are checked again):

| Learning quarter | 2021 Q1 | 2021 Q3 | 2022 Q1 | 2022 Q3 | 2023 Q2 | 2023 Q3 | 2024 Q2 | 2024 Q4 |
|---|---|---|---|---|---|---|---|---|
| middle funding of the payers | 91 | 18 | 3 | -5 | 4 | 0 | 9 | 12 |
| middle reward after the fee | 10 | 9 | 10 | 8 | 7 | 6 | 6 | 7 |
| together | 101 | 27 | 13 | 3 | 11 | 6 | 16 | 18 |
| needed for 4 points above bills (section 9) | 8.5 | 8.5 | 12.4 | 12.4 | 18.5 | 18.5 | 18.3 | 18.3 |

Passed in 2021 and by a hair in early 2022, level at the end of 2024, missed by 3 to 12 points in the other four. What threatens the hedge is not the pass-through but the two dollars it binds.

**Left out or changed, by name.** The lines "BNB for itself" and "printing by the rule" were not run. `beside` broke off at its first start with an error, before any figure; I then put "the six coins with good rates" in the place of two finer cuts of the thin points, after the answer had been seen and on the head's reminder. Counted number by number, 42 of 60 looks are used (16 of them are the single quarters).

## Feedback of the head
