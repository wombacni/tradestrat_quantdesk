# Round `events_flow-r12`: one coin is hit, what happens to the coins tied to it?

Opened 1 January 2027, evening. A long round (handbook, section 4, point 8). Lead: `rc-lead`. Stage `result_review`. Sections 1 to 9 were written before any return. **Outcome: the first check missed the money, the rule has not held (section 13).** Card: [`ef_linked_coins`](../../../ideas/ef_linked_coins.yaml).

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

(Width of a spread of 11 coins a side by lot: 3.6% a week, `events_flow-r10`; eight quarters.) *Corrected on 2 January 2027 (found in `models-r12`): 3.6% is the swing of the ACCOUNT, half the money on each side; the spread of one dollar against one is twice as wide, so the last column is too small by half. The table was read before the workshop only; no figure of the workshop or the check hangs on it.* **Read it so:** at days the workshop sees things far too small to pay; at weeks it sees only what would be large. An answer about weeks will therefore come from the daily path summed up, not from weekly books.

**What an account holds.** 25,000 dollars, ten coins a side, each fully paid: 1,250 dollars a coin. In seven daily parts 180 dollars an order. Coin contracts go in steps of a few dollars (from memory: smallest order 5 dollars, more for Bitcoin and Ether), and the quietest quarter of these coins trades 17 million dollars a day. **The account is no obstacle here,** unlike in goods futures. Funding is paid or received every eight hours and will be counted in every book.

## 8. Three notes before the first figure

- **First odds** that something earns after cost on the quarters left alone: the head 1 in 12, **mine 1 in 15.** That a tie foretells anything at all there, before cost: 1 in 4.
- **Sources read in full:** 5 of 25.
- **Links looked at one by one:** seven planned, one answered.

## 9. The workshop: how the 100 looks will be spent (written before the first)

One tie along one ladder is one look; three ties in one fit are three. A map's own shuffled twins (names exchanged by lot within thirds of size) and a cut of the same figure by quarter are yardsticks and no looks.

| Link | Looks | What |
|---|---|---|
| 2 Does a tie bind on the same day? | 6 | day, three ties, each alone and all at once |
| 3 Is anything left for later? | 24 | hours, days, weeks: three ties alone and at once on the coins of the owners' map; theme and price on all coins |
| 4 Falls against rises | 8 | only ties that showed something |
| 5 Where the reason is stronger | 12 | two or three conditions named before: small neighbour of a large coin; much borrowed money; falling market |
| 6 The next simple thing | 6 | own week, theme's mean, size held equal |
| 7 Books after cost | 12 | holding times |
| Second builder and skeptic | 12 | |
| Held back | 20 | for what is understood on the way |

**Rules.** The first hour after the moment is shown and never summed: a coin's last price stands in its past and in its next return. What a map must beat is its twin and the coin's own past. If link 3 shows nothing, two or three conditions of link 5, then I stop. The great shocks lie in the other half, so nothing here can speak about forced days; no rule about crashes will be built.

## 10. What the workshop shows after 66 looks

Learning quarters only. Bench [`r12_lab.py`](../../../../../../scripts/research/center/events_flow/r12_lab.py), tried first on 32 invented worlds ([figures](../notes/events_flow-r12_invented.txt)): without an effect its t values scatter by about 1.0 to 1.2, a planted follower is found on the owners' tie and not on the others. Every look is a row in `trials.csv`.

**Link 2 holds.** On the same day a coin moves with each kind of tie, 35 to 56 bp above the shuffled twins for a score one width high. ([figures](../notes/events_flow-r12_links.txt))

*(Sentences in sections 10, 11 and 13 were mended after the outside reader, section 15.)*

**Link 3 is shown for owners.** For theme and like movement it is not shown, and that owners do better than they is not shown either. After a one-day move of the coins that share its owners a coin goes on the same way:

| Tie, its move of the last day | Next 7 days, first hour left out | t | Quarters above zero | Shuffled twins |
|---|---|---|---|---|
| owners | +21 bp | 3.6 | 8 of 8 | -1, width 4 |
| theme | +9 bp | 1.5 | 6 of 8 | +1, width 5 |
| like movement | +8 bp | 1.2 | 5 of 8 | -1, width 3 |
| owners, all three at once | +19 bp | 3.1 | 8 of 8 | |

(For a score one width high; 688 days, eight quarters, 56 coins a day.) Two thirds of it come in the first two days; nothing after a week. After a move of one hour it starts at once and goes on through the day. Over weeks nothing can be told for owners. One figure I had passed over: coins whose **theme** rose over a week went on for four weeks, +49 bp on all coins, t 2.0, eight of eight quarters. One of many looks, with a list of themes written today; not followed.

**Link 4: it goes on, and it is the rises.** The ties' rises carry it (first day +8.4 bp, t 3.4), their falls do not (-0.7). So this is not story 2, forced sellers. It looks like story 1 with a crowd in it: buyers come into a circle of coins and reach one after the other. **The sign is the opposite of the one `cross_asset-r10` had chosen.**

**Link 5: no wall found.** Large and small coins, falling and rising markets, high and low funding cannot be told apart (after falling markets 9 bp, after rising ones 23). That is not what slow news would look like, and it is the weak point of the story: nothing here says what keeps others away ([figures](../notes/events_flow-r12_where.txt)).

**Link 6:** the coin's own last 3, 7 and 28 days, its size, the width of its moves and its funding, all held equal, change nothing (+23 bp, t 3.4 to 3.7).

**Link 7: it pays in the workshop, once the coin's own move is taken into account.** A coin's own last day turns back. So the coin to buy is one whose circle rose while it has not risen itself, the coin to sell one that ran ahead of its circle ([figures](../notes/events_flow-r12_books.txt)).

| Book, learning quarters, part held 3 days | Before cost | **After all cost** | Ratio | At twice the cost | Largest loss |
|---|---|---|---|---|---|
| Owners' ties alone | 23.8% | 10.6% | 0.88 | -2.4% | 10% |
| Own last day turned round, alone | 22.0% | 8.4% | 0.56 | -4.6% | 18% |
| **Circle less own** | 30.3% | **16.3%** | 1.69 | 3.2% | 10% |
| **Circle's rises less own** | 34.4% | **20.9%** | 2.00 | 8.0% | 6% |
| the same with a map half a year older | 29.0% | 16.2% | 1.58 | 3.3% | 6% |
| the same by theme | 23.3% | 9.9% | 0.85 | -3.0% | 11% |
| the same by like movement | 20.8% | 7.5% | 0.77 | -5.4% | 13% |
| eight shuffled twins less own | 1 to 17% | -12% to +3.5% | -0.9 to 0.3 | all below zero | |

Per cent of the account a year, half of it long and half short, fully paid, no leverage, stake never raised. Cost: 5 bp fee and the coin's half-spread for every dollar traded, funding as paid, filled an hour after the ranking.

**Against it, before anybody asks.** (1) These are the best of 66 looks on eight quarters. (2) 2023 gave nothing (Q2 -2.5, Q3 +0.9). (3) Costs take 13 of 34 points. (4) The own move turning back is old and was tried here before; the new part is what the circle adds to it, about 12 points. (5) No reason found why nobody takes it. (6) The great shocks are not in these quarters.

At 66 looks I stop looking. A second builder and the skeptic come next.

## 11. After the second builder and the skeptic

**The book was built a second time from words alone:** the same scores in all 2,752 rankings, 21.9% a year against 20.9 ([note](../notes/events_flow-r12_second.md)). Three faults of mine, none flattering: the twins in section 10 belong to "circle less own", not to the form with rises (the right ones: about 0 on average, best of 30 +6%); stakes were put back to size without a charge; some changes were booked at a last price. From here on his book is used.

**The skeptic reproduced it and found no look-ahead** ([note](../notes/events_flow-r12_skeptic.md)). What he changed:
- **The story stood on its head.** What the coin did in the next three days against the market, sorted by its own last day and by its circle:

| | circle quiet | circle rose |
|---|---|---|
| coin fell | 0 bp | +28 bp (t 2.8) |
| middle | -3 | +23 (4.7) |
| **coin rose** | **-53 (t -7.2)** | -8 (-0.7) |

  So: **a rise without company is given back, a rise with company stays.** That is a better sentence than "the laggard catches up", and it needs no buying by the owners we can see.
- **"Owners only" is not proven** as a difference between books: owners less theme 10.5 points (t 1.4), owners less own move alone 12.0 (t 1.6).
- He reckons with 6 to 8% a year outside, not 21.

**Six last looks, chosen and with a rule for the choice [written before](../notes/events_flow-r12_last_looks.md).** Averaging owners with theme and like movement made the book worse (ratio 1.3 against 2.0), all coins worse still (0.9). That fits the owners' map being the better one; as a difference to theme it is not proven (0.9 errors). Averaging one, two and three days made it earn more (26.4%, ratio 1.77). By the rule this form (C) goes forward.

**Form E, which I left without a word.** One of the six was E: sell only the fifth that rose alone, and hold all coins of the map against it. It had 14.7% a year, ratio 2.09, largest loss 4%, eight of eight quarters above zero, at half the cost. My written rule said that E goes forward only if its ratio is higher than D's, and it was. I took C alone, because one rule was asked for and C earned more, and I **named E neither here nor in the plan nor in my letter to the head.** That was a fault: he should have chosen between the two before the check. Whether E would have held nobody knows, and these quarters can no longer tell.

**The head's five questions** ([figures](../notes/events_flow-r12_questions.txt)):

| Could it be made by... | Answer |
|---|---|
| wallet lists written later? | Map without any list: 24.3% instead of 26.4. **The rule now uses this one.** No map window ends less than eight days before use |
| coins that come to the map because they get popular? | Only coins on the map twice: 25.2%, ratio 2.05 |
| bounce, or the price of midnight? | Circle alone 18, 12 and 0% filled 1, 6 and 24 hours later; own move alone 14, 12 and 3; together 26, 21 and 7 |
| our own books in another coat? | No: links of the daily gains with the book on American demand, the neutral book and the week ranking between -0.15 and +0.08 |
| coins that ended? | 19 of 136; they bring 3 of 26 points |

**The rule in the workshop, as it goes forward:** 24.3% a year after cost (38.0 before), ratio 1.68, largest loss 10%, 11.8% at twice the cost, seven of eight quarters above zero; own move alone 9.6%; 200 twins 0.2% on average, the best 17.7%. By year 25, 39, 2 and 32%. **Weakest point:** the lead over the own move was 26 points a year in the four early quarters and 3 in the four late ones.

90 of 100 looks are used; the last ten are not taken.

## 12. The first check: what it can answer

Plan: [`events_flow-r12_plan.md`](../notes/events_flow-r12_plan.md), draft 2, after the skeptic's seven musts. Five lines, all of them after all cost. If everything is as in the workshop they hold together in 65 of 100 cases, at half the size in 9, if the circle tells nothing in none. My odds: 1 in 9. The words for every outcome stand in section 8 of the plan. Largest loss to reckon with: 20 to 30% of the stake, because the great shocks of these years lie in the quarters left alone.

## The head's word before the check (2027-01-01T20:59Z, no price of the eight quarters read)

1. **Opened,** once, by draft 2 of the plan. I have read plan, skeptic, settings and program. The five lines are mine, all after all cost; the words for every outcome stand.
2. **First odds stay on the page:** head 1 in 12, lead 1 in 15 (now 1 in 9), skeptic 1 in 10 that it beats the own move by two errors. Low bids, payment days, goods and the timetable of hours all looked fine where they were learned, and fell.
3. **What I expect to see missed first** is line 4, what the circle adds. In the four late learning quarters it was 3 points.
4. The daily series may be given to the recount from the store, **after** his own figures are written down; they stay out of the repository.
5. The great shocks stay in. 2025 and 2026 stay closed whatever comes out.

## 13. Result of the first check: the money is missed, the rule has not held

One run, 1 January 2027, commit 0c82d46d, whole output in [`events_flow-r12_check.txt`](../notes/events_flow-r12_check.txt).

**CIRCLE HINTED, MONEY MISSED.** On the eight quarters left alone the rule earned **3.0% a year after cost** where the workshop had shown 24.3. That is zero within its error of 12 points. First odds: 1 in 12 and 1 in 15 before the first figure, 1 in 9 before the run.

| Line, all after all cost | Asked | Came out | Blind recount | |
|---|---|---|---|---|
| 1 Ratio | 0.7 | 0.19 | 0.46 | **missed** |
| 2 A year at twice the cost | above 0 | -10.4% | -5.9% | **missed** |
| 3 Shuffled twins beaten | 95 of 100 | 97 | 100 | met |
| 4 Ahead of the own move alone | 1 error | 1.1 | 1.35 | met |
| 5 Quarters above zero | 5 of 8 | 5 | 5 | met |

| Per cent a year of the account, fully paid | Before cost | After all cost | Ratio | At twice the cost | Largest loss | Workshop, after cost |
|---|---|---|---|---|---|---|
| **The rule** | 17.4 | **3.0** | **0.19** | -10.4 | 15% | 24.3 |
| Own move alone | 6.2 | -8.4 | -0.43 | -22.0 | 28% | 9.6 |
| 200 shuffled twins, mean | | -10.5 | | | | 0.2 |
| *Without a say:* circle alone | 24.8 | 11.9 | 0.67 | -1.0 | 19% | 10.6 |
| circle's whole move less own | 15.8 | 1.2 | 0.07 | -12.6 | 20% | 20.5 |
| one day only | 17.0 | 2.6 | 0.21 | -10.8 | 15% | 20.9 |
| by theme | 21.3 | 7.6 | 0.41 | -5.8 | 21% | 13.7 |
| by like movement | 13.6 | -0.5 | -0.03 | -13.9 | 24% | 6.7 |
| filled six hours later | 12.4 | -1.4 | -0.09 | -14.7 | 15% | 18.7 |

By quarter: +4.2, +0.9, +6.4, -7.2, +4.0, +5.3, -1.8, -5.7. By year: 10.0, -1.4, 18.7 and **-15.0% in 2024**. Worst day -2.9%: no single day of shock hurt the book as I had feared, but the quarter of FTX is the worst of the eight. Five coins of 152 bring 29 points of two years and five others take 31; it was so in the workshop too.

**What shrank, and what did not.** Before cost, funding counted:

| Points a year (error) | Workshop | Left alone |
|---|---|---|
| Own move turned round | 22 (12) | 5 (13) |
| What the circle adds to it | 15 (9) | 11 (10) |

Own move 5 and circle 11 make 16; cost takes 13; 3 are left. Shrunk is likely, not shown: the whole fall from 24 to 3 is about one and a half errors.

**And the circle's 11 points hang on one quarter.** Rule less own move by quarter: -4.1, +6.1, +0.9, +0.1, +6.3, -1.0, **+16.6**, -1.9. In the first quarter of 2024 the own move lost 18 and the rule only 2. Without it some 4 points a year are left. The fading I had feared (26 points early, 3 late in the workshop) turned round here (3 early, 20 late): the quarters jump, no trend is to be seen.

**A hint, no more.** The word that came up is to be expected in 32 of 100 cases if half of the workshop is true, in 11 if nothing is, in 5 if all of it is.

**The row "circle alone" is the trap of this table.** 11.9% after cost looks like a way out. It is the best of six rows without a say, t 1.0, and **it misses the same two lines**: ratio 0.67 where 0.7 was asked, -1.0% at twice the cost. By section 8 of the plan no other form is tried on these quarters, and none is.

**Owners are not better than theme here:** theme 7.6, owners 3.0. In the workshop it was the other way round, both within the error. Which tie makes the circle stays open.

## 14. The blind recount

By `rc-checker`, from the plan and its annex alone: [`events_flow-r12_recheck.md`](../notes/events_flow-r12_recheck.md). **Same word, same five lines met and missed.** His own figure is 7.5% a year and a ratio of 0.46, because my annex was silent in several places. Two of them move most of the stakes: which people count in the regression on size (all holders, or those with two coins), and whether usual trade is the window's mean or its last day. With the program's readings switched on he gets its daily gains and all 200 twins to the digit. One trade was followed by hand from the transfers to the gain.

- **So the money figure is soft:** fair readings of the same plan give 3.0 and 7.5% a year. At the cost of the plan the word does not hang on it.
- **Cost.** The plan took hurried orders, 7.0 bp for a dollar traded. At the 4.5 bp measured here for patient orders of another ranking the program would have 7.9% (ratio 0.48, still missed), the recount 12.4% (0.75). Two kind choices after the fact, and one error from zero: no reason to open anything, but the reason to write "missed at hurried cost" and not "eaten by cost for certain".
- **One small fault of the program:** a contract that came back under its old name (TLM, from 30 March 2023) was never ranked; 0.2% of the stakes, no line turns on it. Not mended, so that the committed run can be repeated.

## 15. The outside reader

Somebody without a part, one question: was this given a fair chance? [`events_flow-r12_outside_reader.md`](../notes/events_flow-r12_outside_reader.md).

**His answer: a fair chance for the one rule as something to trade, a thin one for the question whether the circle tells anything. Closing is right.** He found my silence about form E (section 11) and 13 sentences that said too much or too little; they are mended above. Joining the own move to the circle was no wrong turn by what was known. What he would have done otherwise, and it could be seen before: hold seven days instead of three, because an edge that is expected to shrink needs the cheaper book; and show link 3 itself, the move of a coin after its circle, as a row of the check, because it is a sharper measure than any book.

**What a believer would still try** (his list, his guesses): write down from now on, day by day, what the frozen rule, the circle alone and form E say, and what follows (1 in 20, the only one he would do, and only as a record); the circle as a help to the week ranking, by waiting to sell a coin that rose with its circle (1 in 30); patient orders (1 in 30); theme over weeks (1 in 25); other chains (1 in 40).

## 16. What the next idea about linked coins can build on

| | What is known now | How firm |
|---|---|---|
| The map | Shared owners hold from month to month at 0.59, at 0.55 without any wallet list; theme and like movement explain 7% of it | Firm that it holds; how far it is a theme map only as good as our list of themes |
| Same day | Coins of one circle move together beyond the market, by each kind of tie | Firm |
| The day after | A coin goes on the way its circle rose, about two days; falls tell nothing | Workshop only (t 3.6), not asked again in the check |
| A rise alone | Is given back, 53 bp in three days; a rise with company is not | Workshop only (t -7.2); the own move as a book did not come back in the check |
| Which tie | Owners in the workshop, theme in the check, never by more than one error | Open |
| Money | 13% a year of cost at three days; nothing that pays was left | The rule has not held |

**For whoever comes next:** ask the sharp measure in the check, not only the book. Take the slower book when a smaller edge is expected. Write the traits of a regression into the plan to the last word. Name to the head every form that met your own rule of choice.

**Spent:** all of 2021 to 2024 for this idea in any form. 2025 and 2026 were not opened.

## 17. What the next round should do

Nothing with this rule on any year at hand. If the head wants it, a recorder of months to come, with the three forms fixed now and a date for the judgement; it needs new transfers (two days a week, about 65 MB a day read in passing) and his word. My own advice: only if it costs an evening and no more.

## Feedback of the head

**Closed on 1 January 2027: the rule has not held, and this time the idea had its chance.**

- **What I had wrong in the morning:** that shared owners are only themes, and that the bill of their money settles it. The map is its own (theme and likeness explain 7% of it) and the sign was the other one. Twelve hours of work and ninety looks found that out, one evening had not.
- **Very good:** the answer to the five ways in which the find could be false, before the plan; the skeptic who turned the story round; the map without any list; the blind recount from the annex down to one trade by hand; the reader who corrected the page in both directions, and the lead who wrote it all down.
- **The fault named by the lead himself,** form E: met his own rule of choice, was the better reading of what the skeptic had found, cost half as much, and was not laid before me. I would have had to choose between two, and might have chosen it. From now on a plan names every form that met the rule of choice, with the reason for the one.
- **What is left:** circle 11 points, most of them from one quarter; own move 5; cost 13. A hint. At the size the skeptic believed in (6 to 8% a year) this check could hardly say yes: that was known and accepted.
- **Cost was the judge again,** as in the goods and the hours of the day. Three long rounds, three times the same wall from the other side: an edge of 10 to 17 points before cost and a book that turns over its whole self every three days. **The next workshops begin with the slowest book that the effect allows,** and leave a faster one for the case that it is strong.
- **Where next:** nothing on these years. Writing down the three forms day by day from now on would be honest and slow; it needs new transfers every week and stands at 1 in 20. It waits until something else needs the transfers too.
