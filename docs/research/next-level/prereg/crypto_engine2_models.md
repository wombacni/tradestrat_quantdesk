---
id: crypto_engine2_models
title: "Crypto chart engine, second version, model stage: does a neural network see patterns better than the checklist, does any model foretell what a pattern does, does it pay?"
team: "lead, on the owner's order of 28 Dec 2026; plan and code by a design agent; line: crypto; parent crypto_engine2 (amendment A13)"
published_evidence:
  - "Jiang, Kelly, Xiu 2023 (text, note 12): FOR networks on chart pictures of shares, before costs, equal weights, very small companies"
  - "Kaczmarek, Pukthuanthong 2026 (excerpt, note 12): AGAINST. The same model fades to 2023 and loses after costs in large companies"
  - "Rahimikia and others 2025 (text, note 12): AGAINST. Boosted trees beat ready-made time-series networks on daily returns"
  - "Lo, Mamaysky, Wang 2000 (abstract): patterns carry some information; no claim of a gain"
  - "Own results: crypto_engine (network sees forming shapes, no money, 0 of 52); crypto_models (trees ahead of the network on raw bars); x_rs_short_models (no model beats ridge); AUDIT.md (clean patterns 50.6%, plain breaks 51.4%)"
role: alpha
universe: "as crypto_engine2: spot coins above the floor, point in time, dead ones included, none without an estimate of its spread"
dataset: "ext/crypto_archive [crypto_archive@4284c263]"
dev_start: 2020-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "recognition: the owner's eye, against the checklist on the same charts. Forecast: the usual share, the same kind of model taught on charts without meaning, the same given the bare shape, the same impulse with a pause that holds no pattern, and the last two added up, all five. Network: regression and trees. Money: zero after costs and the patterns the model leaves, before costs, against the other coins of the size class"
factors: []
headline: grid_average
grid: {}
costs: {bps: 10, borrow_bps: 0, financing_spread: 0.025}
cash: zero
sizing: "none in the tests; a book only for a money test that holds: live signals at equal weight, at most a twentieth each, long only, no leverage"
ppy: 365
max_tier: C
falsified_if:
  - "a network recognises patterns as the owner does, better than the checklist: not shown if R1 is not won or R4 fails"
  - "it finds what the checklist overlooks: not shown if R2 is not won"
  - "it sees them earlier: not shown if R5 is not won; a simple model does: not shown if R6 is not won"
  - "what is known of a detected pattern foretells its completion or its direction: not shown if none of the nine forecast claims is won"
  - "a network foretells more than regression and trees: not shown if none of the three leads is won; then the simpler model is the engine's model"
  - "it pays: not shown if none of P1 to P3 passes"
---
# crypto_engine2_models: a second, fair attempt for neural networks

**Status.** Written on 28 December 2026. **Not frozen:** it becomes the plan with its row in `frozen.csv`. No model of this plan has been looked at on a bar after 31 December 2021. The makers of this plan have not opened the owner's second round of marks.
It is a plan of its own beside [`crypto_engine2.md`](crypto_engine2.md) (stage 2: fixed statements, no model) and changes nothing there. **The order meant here was not kept.** Both plans were to be frozen before his second round is read. Stage 2 was frozen on 28 December at 07:37 and has run, and its code read that round **before this plan was frozen**. (The fault is the lead's, by his own word.)
What came of it: the lead has seen counts by kind for the *checklist*, no mark on a single chart and nothing about any network. The developer of the models saw none of it. At about 08:06, while the last networks were being trained, he was told two things: no kind was dropped, and stage 2's recognition passed. The code still opens the round only behind this plan's row in `frozen.csv`.

**The owner's question.** "Don't you think the neural network was only bad because it was the first run and the descriptions were loose too? Shouldn't we give it another try?"

**The one stated change against the parent (A13):** learned models take the place of the checklist (recognition) and of the fixed statements (forecast). Pattern, event, pause, costs and readings are the parent's, by import. Exploratory, no tier.

**Why a second attempt is fair.** The first network learned the labels of loose rules, and 38% of what they called was no pattern. So its failure says little about *seeing*. Now there are strict labels, bars at three scales, dealt charts to learn from, and an eye to be measured against.
On *foretelling* the first result does count: clean patterns did no better than plain breaks, and trees beat networks in two other tests.

**Prior,** after building on training years: R1 0.03, R2 0.4, R3 0.1, R5 0.15, R6 0.55. Completion 0.5 (partly known: a shape near its line crosses it). Direction 0.05 for any model. The network ahead of both simple models 0.07 a question. Money 0.02.

**Closest entries.** `crypto_engine` (first network), `crypto_engine2_stage1`, `crypto_engine2_context`, `crypto_models`, `x_rs_short_models`, `chart_patterns`.

## 1. Three kinds of model on the same footing

| | Recognition: which pattern, if any, stands at the last bar | Forecast of a detected pattern |
|---|---|---|
| **regression** | logistic, on the checklist's own 70 figures (seven for each of ten families) | logistic, on 45 figures |
| **trees** | boosted trees on the same | boosted trees on the same |
| **network** | the bare bars alone | the bare bars **and** the 45 figures |

**The recogniser** is one kind of network, two seeds, probabilities averaged: a small residual picture network (1.2 million weights).

- **Input: the drawn chart and nothing else.** The last 32, 64 and 128 bars, each filling its own picture of 64 by 64 cells: high to low, open to close, volume. Two numbers go beside each picture: its height in the coin's usual bar ranges, and where the last close stands. Nothing after the decision bar.
- **What comes from the rule engine:** in training its label, and its grade and quality for the best candidate of each of the ten families, as *targets*. **As inputs, nothing:** no swing points, no lines, no margins. (The forecast networks of section 3 do get the rule engine's figures, the same 45 as regression and trees.)
- **Two first forms were dropped before the freeze,** a dilated convolution and a small transformer over the bare numbers of the last 384 bars, and a larger transformer. They stayed far behind; what was found is in `MODELS_READY.md`.
- **Three answers:** the name (18 or nothing), the stage (nothing, forming, only the break missing, broken up, broken down), and the pattern that will be complete within 20 bars.

## 2. Recognition

**What is learned.** The checklist's judgement at every third 4-hour bar, every daily bar, and every bar that closes beyond the three before it (only these can break a pattern; the bar itself shows it, so this favours no label; they count double). A clean shape counts with its quality, a borderline one is half that and half "nothing", a window whose shapes the checklist rejected counts one and a half times as "nothing".
Change in training: half of the windows upside down, with the twin's name. (Noise on prices and stretched time were dropped: the checklist itself gives another answer after them in 16% of its clean shapes each, so they taught wrong labels.)

| Kept apart | How |
|---|---|
| coins | learned from: even numbers only. The rules were set on the same half; his charts are mostly odd |
| time | learned from: to the end of 2021. The last 15%, behind 144 bars, decide on stopping, temperature and limits |
| his charts | no window of a coin within 200 bars of a chart of round one. A chart of round two that lies on an even coin before 2022 is left out of the count (such charts can only be rejected signals of the first engine) |
| dealt charts | the same coins' bars drawn again, four times, are learned from too: the checklist reads them alike |

**When it speaks.** A recogniser names a pattern when "there is one" passes a limit. The limit is set on dealt charts of the held-back time, and on random walks, **for each family apart,** so that it says that name there nine tenths as often as the checklist does; the higher of the two limits counts. (At the same rate, and with limits from dealt charts alone, recognisers spoke more often than the checklist on fresh random charts by up to 2 points of 34. That there is a limit for each family came from half A: with one for all the common names silenced the rare ones.) The chart and its mirror image are both read, and the answers averaged.

**The owner's marks**

| Marks | Use |
|---|---|
| round one, half A (120 charts, dealt by seed on 27 December, the half the rules were set on) | development; the variant "shown half A" learns from it |
| round one, half B | judged, never learned from |
| **round two** | **the benchmark. For the networks it is opened after this plan is frozen;** stage 2 has read it before, for the checklist (see Status) |

*In the main form no network has seen a mark.* The variant "shown half A" is reported apart and wins nothing.

**Claims.** The picture network is judged; it is fixed with the freeze (section 7).

| | Claim | Figure | Won if |
|---|---|---|---|
| **R1** | it agrees with his eye more often than the checklist does | share of the charts of round two where the family it names (or "nothing") is his; borderline charts and patterns without a name left out; exact paired test | in the set, at least 5 points more |
| **R2** | it finds what the checklist overlooks | where the checklist is silent: how often a chart he calls real gets a higher probability than one he calls none | in the set, at least 60%, above regression and trees |
| **R3** | it is steadier | windows both name alike: the same answer after noise of a tenth of a range, seen one bar earlier, in bars twice as long. Each is reported apart; the claim is on all three together (largest p) | in the set, never worse, 5 points better on average |
| **R4** | it does not see patterns in chance | share of bars called on 60 fresh random walks and 60 dealt charts of unseen coins | no more than the checklist on both |
| **R5** | it speaks earlier | odd coins, 2022 to 2024: share of the clean breaks called at least five bars before, at the limit at which its early calls were right as often as the checklist's | in the set, 5 points more, precision at most 2 points lower |
| **R6** | **a simple model speaks earlier:** trees on the checklist's own figures, no network | as R5 | as R5 |

- One false-discovery set at 10% over R1, R2, R3, R5 and R6. "**The network recognises better**" is said only if R1 is won and R4 holds.
- R6 is the design agent's addition (kept by ruling of the lead), because the owner wants patterns seen early and the simple models did so on the training years (below, section 9). It says nothing for networks.
- R5 and R6 are measured on breaks the *checklist* confirms. That favours the checklist's idea of a pattern, not the network.
- Regression and trees on the checklist's figures are near-perfect copies of it by construction. They show what a softer reading of the same figures is worth.
- **What R1 can see:** about 215 charts; if they disagree on a quarter, 8 to 9 points with 80% probability. R2 needs about 65%.

## 3. Forecasts of a detected pattern

4-hour bars, coins and eligibility of stage 2, the four continuation families, wedges and channels. His second round dropped no kind (stage 2, R2 and R3), so all stay; the code would take out a dropped one.

| Question | Asked at | Answer |
|---|---|---|
| **complete** | the first bar at which a clean pattern stands that lacks more than the break | it breaks, still clean and under its name, within half its length (at least six bars) |
| **way** | the first bar at which only the break is missing | two usual ranges in the impulse's direction before two against it, within 20 bars |
| **goes_on** | the break | two ranges on before two back |

"Neither" within 20 bars is left out of the last two (its share is reported). After an event a coin is silent for 20 bars on that question (10 after a break).

- **45 figures:** shape (family, conditions met, quality, length, range, height, how much is given back, distance to both lines), what came before and around (size, volume, buyers and speed of the impulse, trend, place, recent moves, volume and buyers of the last bars), gauge and its four parts, nearest zones, the side the books expect.
- **Network:** what the finished recogniser holds in front of its answers when it looks at the window (256 numbers; it does not learn on), a small fresh branch for the last 32 bars, a branch for the figures; five seeds. (The fresh branch came from a trial on one made-up market: without it an effect in the order of the last bars' volume was not found.)
- **Walk-forward:** test years 2022, 2023, 2024. Each is forecast from the years before, 144 bars apart. The last 15% of each learning window, 144 bars apart as well, choose settings and stopping and make the probabilities honest (level and slope). Windows the recogniser itself was taught on (its coins, to the end of 2021) are taken out of that part: it has been told there what was complete 20 bars later.

**Every kind of model is fitted four times**

| | Learns from | Is given |
|---|---|---|
| own | patterns of the learning years | everything |
| **figure of geometry** | patterns found in dealt bars and on 40 random walks | the shape alone; the network a window of prices without volume |
| **bare** | patterns of the learning years | the shape alone; the network a window of prices without volume |
| **pause** | the same impulses followed by a pause without a pattern (breaks of such pauses for *goes_on*) | everything that can be said without a pattern; its level is then set on patterns |

**Nine claims,** three questions by three models: the model's log loss is below that of **(a)** the usual share, **(b)** its figure of geometry, the level set on patterns so that dealt bars cannot lose by their level alone, **(c)** its bare shape, **(d)** its pause, **(e)** the last two added up. Months drawn anew 10,000 times; the largest of the five p counts.
*(c) and (e) were added while building, from made-up markets:* without any effect trees nearly "beat" the figure of geometry on completion (p 0.09), because dealt bars are not quite like the market they come from; with momentum alone a regression "beat" shape and pause one by one (p 0.02), because it knew both. Against (c) and (e) both are gone. What is left to win is what a pattern *means* beside its shape and its impulse.
**Won:** in the set; the smallest of the five gains at least 0.0018 (what a hit share of 53 instead of 50 is worth); in the surest tenth at least 3 points more hits than geometry expects; the same sign in two of three years and two of three size classes.

**Three leads:** the network ahead of regression *and* trees, in two things at once: a smaller log loss, **and more gained beyond its own bare shape than they gain beyond theirs**. The largest of the four p counts. **A lead counts only if the network's own claim is won** (ruling N9), the smallest of the four gains is at least 0.0009 and it holds in two of three years.
*The second half was added after the first noise check* (section 6): a network reads the geometry of a chart better than 45 figures tell it. That is useful for drawing and is described beside, but it is no foresight.

> **The rule that decides.** A network is kept only where it beats regression and trees by more than chance. Otherwise the simpler model that holds is the engine's model, and the report says so plainly. Where none holds, no percentage is shown for that question.

Beside every probability stands its figure of geometry. Tables of what was said and what came, by tenths, for every model.

## 4. Money, three tests

4-hour bars, long only, filled at the close of the next bar, held 10 bars, 10 bp a side and the half-spread. "Surest": the highest tenth by a limit from the learning window. The model is the one with the smallest held-back loss of that year's window, so no test year chooses it.

| | Bought |
|---|---|
| **P1** | at the last stage before the break, where the model is surest of a rise |
| **P2** | at an upward break, where it is surest that it goes on |
| **P3** | while forming, patterns the books expect upward, where it is surest that they will be completed |

Each must be above zero after costs **and**, before costs, above two others: the patterns of the same kind it leaves, and **what the same kind of model would have bought that knows shape and impulse alone** (comparison (e) of section 3, its own highest tenth). A rise that goes on by itself is no gain from a pattern. All against the size class and net of the market; the largest p counts. Then the book, as in stage 2, section 6. No daily tests: no power.

## 5. Statistics

- One false-discovery set at 10% over the 15 tests (nine claims, three leads, three of money). A money test must hold among the three as well. Recognition has its own set.
- Fewer than 100 cases or 20 months: p = 1, still counted.
- The register gets one row a test, and one for each book.

## 6. Noise check, before the freeze

Made-up markets of stage 2's maker (100 coins, March 2019 to December 2024: volatility in clusters, one common factor, volume that swells with movement, token swaps in the middle of a coin's life, coins that never had or lose their spread), read by the whole path with the real networks at their real size, two seeds instead of five.

| Markets | What is in them |
|---|---|
| 20 without an effect | nothing leads to anything; money read again with dear and jumping spreads, where trading less looks better |
| 3 with momentum | prices go on by themselves, pattern or not |
| 3 "figures" | the price goes the way of the buyers' gauge: 20 points; every model is given it |
| 3 "completes" | patterns are completed 20 points more often if the buyers' gauge goes with the impulse, 20 points less often if it goes against it: the condition of "figures", put into the outcomes, because a push in the prices breaks a shape without leaving it clean |
| 3 "bars" | the price goes the way told by the **order** of volume in the last eight bars: 20 points. No figure holds it: this is what a network is for |
| random charts | R4 |

**Rules, fixed before it ran. It fails, and nothing is frozen or run, if**
1. a market, a p-value, an effect or the random charts are missing;
2. more than 8% of p lie below 0.05, or more than 15% of markets have a find, without an effect or with dear spreads;
3. anything is won in more than one of the three markets with momentum;
4. regression or trees find "figures" or "completes" in fewer than 2 of 3 markets;
5. a case stands on a coin without a spread or reaches over a halt.

- **"bars" does not stop it.** If the network finds it in fewer than 2 of 3, every "the network adds nothing" of the run is marked **no power**, and the report says that this network could not have seen it.
- A network that speaks more often than the checklist on random charts fails R4 now; that is known before the freeze and is no reason to change it.

### What it showed

**First run (28 December, code state `5632de11d866`, 32 markets, 2 hours): failed on rules 2, 3 and 4.**

| Rule | Found | What it was |
|---|---|---|
| 2, no effect, 20 markets | a find in **40%** of the markets (15% allowed). All of it one test: the network ahead of the simple models on *complete* (p below 0.05 in 75% of the markets, 0.0078 ahead) | **The comparison leaned.** A network that is shown prices alone is ahead of the full simple models by still more (0.0142 and 0.0118): it reads the geometry of a chart better. No claim of its own was won, so no lead would have counted; the check asks for more, rightly |
| 3, momentum, 3 markets | **P1 won in 2, P2 in 3,** goes_on by trees in 1; one was allowed | **A comparison was missing.** The picks were set against the patterns the model leaves, not against what momentum alone would have picked |
| 4, "completes" | regression found it in **0 of 3** (trees 2), as 0.2 to 0.8 points | **The effect was planted in the wrong place:** on the size of the impulse. The bare shape gives that away (the distance behind it divided by its share of the impulse), and the pause model is given it. So it was hidden from a claim that asks for more than shape and impulse tell |
| 1, 5 | nothing missing, no case over a halt or without a spread | held |

**The changes, from made-up markets and training years only. No rule was loosened.**
1. The lead asks for more gained beyond the own shape as well (section 3). It can only be harder.
2. P1 to P3 are compared as well with what the model knowing shape and impulse alone would buy (section 4). It can only be harder.
3. "completes" is planted on the buyers' gauge, with the condition and the size of "figures". *To be plain:* that is also a stronger effect than the first. It moves about half of the events, up or down by 20 points, instead of a third of them up. So its being found says that the path works, not that small effects are seen.
4. *Not asked for by the check:* the recogniser is taught what is complete 20 bars later. On made-up markets none of its bars occur, and no test year lies in its time, so no outcome of a test year can leak. But about half of the events held back for the test year 2022 (254 of 467 for *complete*) were windows of its own coins, and that part chooses the model and makes it honest. **They are taken out.** A trace of it could not be found in the figures (on 2021 it tells completions with 70.5% on coins it learned from, 69.0% on others, error 2.3).

Tried first on eight markets with other seeds than the check's: no find without an effect or with momentum (P1 and P2 p 0.45 to 0.99), "completes" found by all three models in both markets.

**Second run (28 December, code state `e50142d952ea`, 32 markets, 2 hours 29 minutes): passed on all five rules.**

| Rule | Found | |
|---|---|---|
| 1 nothing missing | 32 of 32 markets, all p-values, all effects, the random charts | holds |
| 2 no effect, 20 markets | **1 of 300** p below 0.05 (8% allowed), **no market with a find**; with dear, jumping spreads the same, no money test below 0.05 | holds |
| 3 momentum, 3 markets | **nothing won.** P1 p 0.76 to 0.78, P2 p 0.52 to 1.00; one p of 45 below 0.05 | holds |
| 4 planted | "figures": regression and trees 3 of 3 each (network 3). "completes": regression and trees 3 of 3 each (network 3) | holds |
| 5 spreads and halts | no case | holds |
| beside: "bars" | **the network 3 of 3, its lead over the simple models 3 of 3;** regression and trees 0 of 3. So a "the network adds nothing" of the run is not blind to such an effect | |
| R4, random charts | walks: checklist 34.2% of the bars, network 30.9%; dealt charts of unseen coins 31.5% and 25.1% | holds |

- The tests are strict: of 300 p-values without an effect one is below 0.05, where fifteen would be usual. Each p is the largest of four to six comparisons. The price is power.
- Wins of trees on *goes_on* and of P2 in the markets with "figures" and "bars" are real there: the planted push is still running when the pattern breaks.

**What each test can see on real coins** (found in 80% of cases; from the errors without an effect, scaled to the events of 2022 to 2024: about 9,700 *way*, 6,500 *complete*, 6,900 *goes_on*, the last two estimated from their share up to 2021). The range is for months that crowd as on made-up markets, or 1.6 times as much, as they did at most in late 2021.

| Test | An effect of | A plausible one | |
|---|---|---|---|
| the six direction claims (*way*, *goes_on*) | **a hit share of 55 to 57 of 100, over all events** | 51 to 53 | **no power** |
| the three claims on *complete* | chances told apart by 7 to 10 points either way of 26 | 3 to 5 points beyond shape and impulse | **no power** |
| the network ahead of the simple models, direction | as if it alone had a hit share of 54 to 55 | 51 to 52 | **no power** |
| the same, *complete* | 6 to 8 points either way | 2 to 4 | **no power** |
| P1 | about 90 to 130 bp in ten bars before costs | 50 bp | **no power** |
| P2, P3 | about 150 to 240 bp | 50 bp | **no power** |

**So this plan can find large effects and refute large claims. It cannot settle a small one, and "not shown" will not mean "not there".** ("Won" itself asks for less: a gain of 0.0018, if the error allows it.)

## 7. What is fixed with the freeze

Networks for recognition are fitted **before** the freeze, on training years alone, and are frozen with the plan: state `98ac6264bf93c6fc`. The run refuses other networks, other code, a noise check of another state, an unfrozen plan of stage 2 and a result folder that is not empty.
**The recogniser of R1 to R5** is the picture network, two seeds (held-back loss 2.078 and 2.088; the first forms 2.275 to 2.339). What it sees goes into the forecasts unchanged.

## 8. What follows, fixed now

| Outcome | What is done |
|---|---|
| R1 won, R4 holds | the network's reading stands beside the checklist's in the viewer, with its probability; where they disagree both are shown. The checklist stays, because it can say *why* |
| R6 won | the viewer's "may become" comes from the trees on the checklist's figures, with their probability |
| R2 or R5 won alone | the network is a second look: "the checklist sees nothing, the network a flag", or "may become". It names nothing by itself |
| none of R1, R2, R5 won | the network leaves recognition. The checklist stays |
| a forecast claim won, no lead | the simpler model gives the percentage, beside its figure of geometry, marked "on known years" |
| a lead won | the network gives it |
| only *complete* won | the page may say how likely a pattern is to be completed. It may not say that this is worth money |
| nothing won | no percentage at all; the line of learned models on these years rests |
| a money test passes | the owner decides on one read of 2025 and 2026 |

**What counts as useful for the owner,** even without money: a reader that names what he would name (R1), points at what the rules overlook (R2), or speaks five bars sooner without more false calls (R5); and a probability of completion that is right within five points in every tenth.

**What it may never say:** a percentage without its figure of geometry; that a pattern raises the chance of a gain; anything about 2025 and 2026.
No setting is tuned on a result. A third attempt for networks on these years is not planned.

## 9. What is not blind

The years 2022 to 2024 were read by the first engine, by two other tests, by the audit and by `CONTEXT.md`. **On them nothing can be confirmed, only lost.**

| Seen already on these years | |
|---|---|
| first engine, 2022 to 2024 | networks beat plain numbers on forming shapes (error 2% to 6% lower), not on the direction of a break; picks -0.2 bp before and -24 bp after costs |
| after clean patterns, 2020 to 2024 | 50.6% on 4 hours, plain breaks 51.4%; channels 6 points above rejected ones |
| after impulses with a pattern | 51.2% on with the impulse, pauses 50.6%; strong, loud and down 56.1% against 46.9%; wedges 53.3% to the books' side; flags break with the pole in 69%, on dealt bars too |
| his first round | the rules were changed on it; the makers of this plan know its tables (`MARKS1.md`): the checklist's name right in 86% of the calls of half B it still makes, 20 of 60 empty windows not empty for him |
| this plan's own building, bars to the end of 2021 only | R1: on 41 charts of half A the network agrees with him in **44%**, the checklist in 80% (the first form: 34%). R2: 80% on 6 against 15 charts, trees 56%. R3: after noise the same answer in 95% against 80%, one bar earlier 89% against 88%, in longer bars 49% against 47%. R4 holds. R5: 56% of the breaks against 54%. R6: 61% against 54%, right about as often. Forecasts on half a year: nobody beats the usual share |
| his second round | **read by stage 2 before this plan was frozen.** The lead knows the checklist's counts by kind, so one side of R1, the checklist's, is known to him in part. The developer knows its mix (114 calls, 18 forming, 48 rejected, 60 empty), that no kind was dropped and that stage 2's recognition passed. No mark on a single chart is known to either, and nothing about a network |

## 10. Limits, time, code

- One owner, a few seconds a chart. Where the engine is silent he tired in the first round.
- A network taught by the checklist can hardly know patterns the checklist has no name for. R2 asks whether it generalises; it is not a search for new shapes.
- The figure of geometry comes from dealt bars, which keep each stretch's volatility but not its order.
- One factor moves nearly all coins; three test years are 36 months.
- A second person recomputes whatever is won with own code before anything is called won (lesson 22).

**Time** on this laptop (28 December): the recogniser 35 and 31 minutes for its two seeds (done); noise check 2 hours 29 minutes with six processes, 12.4 GB for the main process (done, passed); recognition stage 15 to 20 minutes; the run 30 to 45 minutes, 4.7 GB for the main process. The last two are estimates.

**Trials.** 15 tests and five of recognition, register purpose `dev`. Line `crypto`, parent `crypto_engine2`.
**Code.** `scripts/nl/tests_crypto_engine2_models/run_models.py` and the modules it names; numbers: `config/research/crypto_engine2_models.yaml`; tests: `tests/test_crypto_engine2_models.py`.
