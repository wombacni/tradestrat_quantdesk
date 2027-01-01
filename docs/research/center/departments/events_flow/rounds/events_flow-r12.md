# Round `events_flow-r12`: one coin is hit, what happens to the coins tied to it?

Opened 1 January 2027, evening. A long round (handbook, section 4, point 8). Lead: `rc-lead`. Stage: foundation done, halves drawn, **no return read so far**. Card: [`ef_linked_coins`](../../../ideas/ef_linked_coins.yaml).

## What I change after the last feedback

- `cross_asset-r10`: known figures on the same data belong into the first report. They stand in section 2, against us first.
- `masters-r12`: 386 looks were too many, ties broke a ranking by luck, a line did not say before or after cost. Here: at most **100 looks**, equal scores share the stake, every figure says which cost is in it.
- `cross_asset-r10` closed on a bill about the money of the owners we can see. That bill answers one reason only (owners push the price). Here three reasons are asked, and the price answers.

## 1. The ground, for a stranger

**What is traded.** A perpetual is a bet on a coin's price without an end date, at Binance, in dollars. Some 100 to 190 coins trade more than ten million dollars a day there. Most move with Bitcoin. We look only at what is left: how a coin does against the others on the same day.

**How coins are tied.** People who hold one often hold another (**owners**). They do the same thing: lending, games, dog jokes (**theme**). Their prices have moved together (**price**).

**What could happen when one is hit.** Four stories, and they do not agree:

1. *Slow news.* The neighbour should move too, but people notice late. It **goes on** for hours or days. Old and large among shares (customers, industries, shared analysts); on coins found for one or two days in 2016 to 2018.
2. *Owners who must sell.* Whoever lost borrowed money on A sells B. B falls for two days for no reason of its own and **comes back** later. Seen among indebted accounts in China in 2015, not among accounts without debt.
3. *Money moves over.* Buyers leave B for A. B goes **the other way at once**. Two papers on coins see this within the day.
4. *Nothing.* Market makers see all prices at the same second and move B before we can.

**Who would pay us?** In story 1 those who are slow, in story 2 those who are forced. **What keeps others from doing it first?** Little in the large coins. In small ones a professional can place only little money; that is the only wall we can name, and it is a thin one.

## 2. What is known

Twenty-five sources, **five read in full** by the scout (Mungo and others; Shams; Pinchuk; Coval and Stafford; Bian and others). Sizes, tables and objections: [`events_flow-r12_sources.md`](../notes/events_flow-r12_sources.md).

**Against it first:**
- *Our own record.* On 48 days coins that had **risen** got more deposits (0.14, t 5.5): holders do not run from what fell. The owners we can see bring 0.04% of a coin's daily trade. Leader and follower rules on shares fell here (`SW06` to `SW08`), customers and suppliers were not even tried (`idea_w4_12`). Links between coins from week to week faded from 2023 (`cr_whose_hours`).
- *After publication.* Customers and suppliers: from about 1.4% a month to 0.6%, no longer sure (Pinchuk, read in full).
- *Explained away.* The neighbour's gain may only be its own trend, shared by both (Burt and Hrdlicka, summary only). The usual measure of forced sales contained the price itself; cleaned, hardly anything is left (Wardlaw, abstract).
- *The other sign.* Large coins foretell others the other way round within the day (Jia and others, abstract).

**For it:** coins with the same crowd of buyers go on for two days, 0.71% and about 0.33% (Shams, 2017 to mid 2018, t 3.7, read in full); groups of coins go on for one day, 1.08% (Guo, Härdle, Tao, 2016 to 2018), nothing after. Before any cost, in thin coins, with exchanges that were cut off from each other.

**What nobody has done,** as far as we could find: the three ties side by side on the same coins; falls against rises; 2021 and later with costs; shared owners as a forecast at all.

## 3. The chain, and what should be seen at each link

| | Link | Should be seen | Breaks it |
|---|---|---|---|
| 1 | The ties are different things | the three maps differ | they are one map: then owners add nothing. **Answered below: they differ** |
| 2 | A tie binds on the same day | tied coins move together in the same hour and day, beyond the market, and owners add to price likeness | no common movement: the tie is paper |
| 3 | Something is left for the next hour, day, week | the neighbour's later gain goes with what its ties did, its own past held equal | nothing beyond the own past: story 4 |
| 4 | The sign tells the story | on for days: slow news; on, then back, in falls only: forced; opposite: money moves over | a sign that changes from quarter to quarter: luck |
| 5 | More where the reason is stronger | slow news: small, quiet neighbours of large coins; forced: falls, falling markets, high funding before (much borrowed money) | the same everywhere or only in one quarter |
| 6 | It is more than the next simple thing | beyond the coin's own week, its beta, its theme's mean | explained by one of them: then that is the finding |
| 7 | It pays | gain above cost at a holding time that can be held | cost is larger at every holding time |

## 4. The map, mended and drawn anew

**The fault.** Six pairs of tickers share one contract (MATIC and POL, GAL and G, DODO and DODOX, TLM and its settled line, KEEP and T, NU and T). The old reader gave every transfer to the later ticker, so the coin that traded had none. Now the contract goes to the ticker whose perpetual traded that day ([`r12_ground.py`](../../../../../../scripts/research/center/events_flow/r12_ground.py), with a test). The old programs stay as they ran.

**Results on file that carry the fault:** `events_flow-r05` (counts), `ef_deposit_rank` (`models-r10` and `events_flow-r10`; its checker had met it), the map of `cross_asset-r10`. One to three of some fifty coins were missing; no verdict hangs on it as far as I can see, and nothing is run again for it.

**What changed.** Polygon is on the map and is one of its largest coins (1,000 to 8,000 people with a second coin in a window). With the full load there are 40 windows instead of 33.

| Line | `cross_asset-r10` | Mended, all 162 weeks |
|---|---|---|
| steady from month to month | 0.60 | **0.59** |
| 2021-22; 2023-24 | 0.62; 0.58 | 0.61; 0.57 |
| of use (0.50 asked) | 0.73 | **0.71** |
| other half of the people against the same half | 0.52; 0.53 | 0.52; 0.52 |

## 5. Three maps beside each other

*Theme:* public tags of CoinPaprika, read on 1 January 2027, put into 20 themes before any return ([`r12_theme.py`](../../../../../../scripts/research/center/events_flow/r12_theme.py)); rare themes count more. For some 65 coins the open list names none; those I wrote by hand, marked. **The list is of today,** so it knows what a coin became, not what it cost. *Price:* daily moves freed of the day's mean, 180 days that end when the map ends.

| Rank tie over all pairs, mean of 40 windows | | One of a coin's five nearest is the same |
|---|---|---|
| owners and theme | 0.16 | 21% |
| owners and price | 0.24 | 24% |
| theme and price | 0.14 | 19% |
| by lot | 0.00 | 9% |

**They are not the same map.** All three are related, none stands in for another: theme and price together explain 7% of the order of the owners' links. Each is steady in itself (price from window to window 0.82, much of it because the windows overlap; owners 0.59). Theme and price drift apart over the years (0.24 in 2021, 0.08 in 2023). The worry of round 10, that owners are only themes, is answered as far as this list can: mostly not. *Limit:* three noisy maps look more different than they are; with the owners' and the price map taken as 0.7 steady, 0.24 would be about 0.35.

All windows: [`events_flow-r12_maps.txt`](../notes/events_flow-r12_maps.txt).

## 6. The halves, drawn by lot

[`r12_halves.py`](../../../../../../scripts/research/center/events_flow/r12_halves.py), result `config/research/ef_linked_coins_halves.yaml`, seed: the hash of the head's commit c64b9c8f. Drawn once.

- **Learning quarters,** one of each neighbouring pair: 2021 Q1, 2021 Q4, 2022 Q1, 2022 Q3, 2023 Q2, 2023 Q3, 2024 Q2, 2024 Q3.
- **Left alone for one check:** 2021 Q2, 2021 Q3, 2022 Q2, 2022 Q4, 2023 Q1, 2023 Q4, 2024 Q1, 2024 Q4. The great shocks (May 2021, Luna, FTX) lie there by the lot. That is hard on story 2: the workshop sees few forced days.
- **Why quarters and not names.** Two coins in the same week are not two pieces of evidence, two quarters are. And a half of fifty coins cannot be ranked.
- **The door** ([`r12_door.py`](../../../../../../scripts/research/center/events_flow/r12_door.py), tests in `tests/test_ef_linked_coins_ground.py`) cuts hourly and five-minute bars to the learning quarters while loading. Not even a past move may reach into a closed quarter, so the first days of each quarter have no past week. Likeness over 180 days, width of moves and size of trade come as finished numbers: they say nothing about a direction.
- **Looks: at most 100,** those of quant and skeptic included. One look = one signal, in one set of coins, under one condition, followed along one fixed ladder of times (hours 1 to 24, or days 1 to 7, or weeks 1 to 4). Every look is a row in `trials.csv`. At 70 I stop and write down what is understood.
- **Already read by others here:** these years were used for rankings by a coin's own past (`coin_neutral`, `ml_coin_week_rank`). No rule here ever used another coin's move.

## 7. The bills, before any return

*Measured here:* a hurried trade 6.6 bp on perpetuals (fee 5, half the spread about 2), a patient one about 4.5 (`crypto-r06`). Half-spread of the coins with an owners' map: 2.1 bp in 2021, 1.7 in 2024.

A book that is long one dollar and short one dollar binds two (fully paid). A full change of both sides costs 26 to 28 bp of the one-dollar spread; the account feels half.

| Held | Cost a year on the account, everything changed each time | The spread must bring, each time | The workshop can see (two errors) |
|---|---|---|---|
| a day | 49% | 27 bp | about 10 bp |
| three days | 16% | 27 bp | about 30 |
| a week | 7.0% | 27 bp | about 70 |
| two weeks | 3.5% | 27 bp | about 140 |
| four weeks | 1.8% | 27 bp | about 280 |

(Width of a spread of 11 coins a side by lot: 3.6% a week, `events_flow-r10`; eight quarters.) **Read it so:** at days the workshop sees things far too small to pay; at weeks it sees only what would be large. An answer about weeks will therefore come from the daily path summed up, not from weekly books.

**What an account holds.** 25,000 dollars, ten coins a side, each fully paid: 1,250 dollars a coin. In seven daily parts 180 dollars an order. Coin contracts go in steps of a few dollars (from memory: smallest order 5 dollars, more for Bitcoin and Ether), and the quietest quarter of these coins trades 17 million dollars a day. **The account is no obstacle here,** unlike in goods futures. Funding is paid or received every eight hours and will be counted in every book.

## 8. Three notes before the first figure

- **First odds** that something earns after cost on the quarters left alone: the head 1 in 12, **mine 1 in 15.** That a tie foretells anything at all there, before cost: 1 in 4.
- **Sources read in full:** 5 of 25.
- **Links looked at one by one:** seven planned, one answered.

## Feedback of the head

