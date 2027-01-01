# cross_asset-r10, the gate: the skeptic

1 January 2027, before the run. No price or return of 2021 to 2024 was read. I used the saved windows of people (33 groups), dollars traded, the saved deposits of the 48 old days (coin, who, kind, usd, day, med, trade, sd) and invented prices. *Computed*, *read* and *suspected* are marked.

## Findings, worst first

**1. The gate can close, but it can hardly open.** *Computed on invented prices:* the highest fifth of the owners' loss stands 2.5 points above the lowest. The invented coins swing about 12% a week; at the 16% of the page that is about 3.3 points. 80% more deposits from 3.3 points means: 10 points lost elsewhere bring **six times** the deposits. The trial itself gives a coin's OWN loss 1% a point (`r10_gate.py:198`), some 18 times less.
- *Read, not on the page:* the only known figure points the other way. On the 48 old days coins that ROSE over the past week got more deposits (rank correlation +0.14, t 5.5; `events_flow-r05_all_days.txt`, line 61). Those days are about a quarter of the gate's days.
- *Changes:* "open" is close to impossible (my guess: under 1 in 50). What the run can really tell is "no link" or "a link too weak to trade", and both end the round.
- *Settle before:* put the +0.14 and the odds of opening on the page. The head then decides whether that knowledge is worth reading the prices; closing without the run is defensible.

**2. The 80% contradicts the plan's own timing.** It needs the extra deposits to go on for the whole week (the arithmetic is right: 1.01% push, ratio 1.81). But the rule buys a day after d and lives on the way back. If people go on selling for a week after d, the rule buys into the selling. If only day d counts, the page's own figure holds: 4.7 times.
- *Computed:* the page takes the middle coin. A book earns the mean: mean push 1.44% a week, 0.55% a day, so 51% more (week) or 3.0 times (one day).
- *Changes:* reaching 80% would be needed, never enough.
- *Settle before:* write that an open gate does not say the push is large enough, and that a later plan must show how long the extra deposits last.

**3. The program measures the size too low, so line 3 is harder than the page says.** *Computed:*

| True size | Measured, middle | Passes line 3 |
|---|---|---|
| 80%, world of the trial | 71% (the trial's own log: 73%) | 7% (5%) |
| 80%, levels and swings shared along the map (finding 4) | 66% | 5% |
| 100%, world of the trial | 89% (90%) | 85% (88%) |
| 100%, shared along the map | 82% | 62% |

Likely reasons (*suspected*): the floor, and the mean of past readings, which already holds part of the owners' effect. *Changes:* the line really asks for about 95%. *Settle before:* say so, or state the line in measured units. Choose now, not after the figure.

**4. The invented world is easier than the real one; the error of t is too small.** The trial draws each coin's level of deposits by lot and gives all coins the same own swing (`r10_gate.py:192, 196`). *Computed on the old days:* linked coins share their level (correlation with the neighbours on the map 0.41; by lot 95 of 100 lie below 0.25) and their swing (0.51 against 0.24). With both built in and no effect at all, 150 worlds:

| | Trial's world (60 worlds) | Shared along the map |
|---|---|---|
| spread of t (should be 1) | 1.06 | **1.37** |
| t of 2 or more by chance | 2% | 6% |
| above the lot line (30 worlds each) | 7% | 3% |
| lines 1 and 2 together (same 30) | 0 | 0 |
| largest size found | 8% | 15% |

- *Changes:* a t of 2 is worth about 1.5. No false opening, because line 3 stops it. What suffers is the sentence "the first link is real".
- *Settle before:* add the coin's own mean of EARLIER owners' readings as a control (backward only; spread falls to 1.16), or ask for t 2.7.

**5. A slope among "everybody else" speaks for themes more than for owners.** *Computed, old blocks:* of the one-way dollars 17% come from addresses on the list (not 11%: the list grows with each window), 68% from addresses that show ONE coin in the block, 5% from visible owners of several that the list missed, 10% from addresses the map leaves out. So two thirds of the deciding dollars come from addresses that show no other coin to lose on. The split does what the page says; the conclusion "the crowd holds the same coins" does not follow from it.
- Also: in the middle coin-day **one sender brings 54%** of the dollars of this group. It is often one address, not a crowd.
- The trial's log agrees: a pure theme effect of 80% passes line 1 in 32 to 90% and line 2 in 60 to 95% of the worlds.
- *Settle before:* fix the wording of a pass in lines 1 and 2: "linked coins", not "shared owners". Print the number of senders beside it, deciding nothing.

**6. "No return after a deposit is read" is not true to the letter.** `usd` = amount x price at the END of day d (`r05_flows.py:136`, `r10_look.py:66`; `market()` labels a row by the day itself). The move of day d after the deposit sits in the thing explained. *Changes:* next to nothing (1% of price is 0.01 against the line's 0.59). *Settle before:* multiply by exp(-move of d), which gives the price at the end of d-1.
- Same kind: `listed` at d knows the trade of d (`r10_gate.py:86`). *Computed:* 59 of 9,668 coin-days differ from the list of d-1. Harmless here, not allowed in a later rule.

**7. Whether the price links are a strong rival is not shown.** In the trial the owners keep 91 to 96% of their movement beside them, and 74 of 148 coins sit in one theme. So "beside the price links" costs the owners almost nothing there. The run prints the true share. *Settle before:* write that above about 90% the words "beside the price links" carry no weight.

## Attacks that failed

- **Look-ahead in the other inputs:** usual trade, trade of the week, swing, past week, price links, size class, earlier readings, wallet list of the people and the map windows all end at d-1 or earlier, the map at d-8. `back`, which looks ahead, is not read. No day stands twice. The newest map window is 31 days old in the middle, 95 at most.
- **Weights that do not add to zero:** true after coins are cut (`r10_gate.py:91`), but small: 0.019 against 0.134 for a whole row.
- **Floor and zeros:** 1.2% of the coin-days have no deposit, 6% lie under the floor.
- **False opening through level, swing or calm coins:** none in 420 worlds without effect; the largest size was 15%. With levels shared more strongly than measured (0.62) lines 1 and 2 passed together in 2 of 30.
- **Exchange of names:** not too kind in my worlds (3 to 7% above the line, 5% expected, few worlds). It is no proof against themes, as the page says.

**stands with these limits** (1, 2, 3 and 5 on the page before the run; 4 and 6 in the program or named as limits)
