---
id: crypto_engine2_stage2
title: "DRAFT, not frozen. Crypto chart engine, second version, stage 2: does the impulse, the pressure or a zone tell which way a recognised pattern goes?"
team: "design by a design agent on the owner's order of 27 Dec 2026; rulings by the lead are missing (last section); line: crypto; parent crypto_engine (amendment A13); recognition: crypto_engine2_stage1"
published_evidence:
  - "Edwards and Magee, Murphy, Bulkowski, from memory, no book opened: symmetrical triangles, rectangles and flags mostly go on in the direction of the move before them; wedges break against their slope"
  - "Own description, 27 Dec 2026 (CONTEXT.md): no such effect for the four families together (51.2% +/- 0.9 on 4-hour bars, pauses without a pattern 50.6%); the owner's example, strong, loud and downward, 56.1% +/- 2.8 against 46.9%; its mirror image 48.4% against 51.9%"
  - "Own result, crypto_engine: 0 of 52 price tests; signed volume adds 0.8 bp to the engine's picks"
  - "Own result, crypto_map: coins after a buying climax or an extreme day do 39 to 60 bp worse in one to three days"
  - "Note 12 found no study showing that a consolidation breaks in the direction of accumulated signed volume"
role: alpha
universe: "as crypto_map: spot coins above the floor, point in time, dead ones included"
dataset: "ext/crypto_archive [crypto_archive@4284c263]"
dev_start: 2020-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "for recognition the owner; for forecasts the same impulse followed by a pause without a pattern, the coin's usual share, and the same coins' bars dealt again; for zones levels placed at random; for money the other coins of the same size class after costs"
factors: []
headline: grid_average
grid: {}
costs: {bps: 10, borrow_bps: 0, financing_spread: 0.025}
cash: zero
sizing: "none in the tests; a book only for what passes tier (iii): picks at equal weight in overlapping slices, long only, no leverage"
ppy: 365
max_tier: B
falsified_if:
  - "the engine shows what the owner accepts: not shown if fewer than 86 of 114 calls of his second round are right under the engine's name, or more than 12 are no pattern"
  - "a pattern goes on in the direction of a strong, loud impulse (the owner's claim): not shown if F1 does not pass"
  - "after a strong, loud impulse coins with a clean pattern fall, whichever way they came from: not shown if F2 does not pass"
  - "the context tells the direction beyond momentum: not shown if F3 does not pass"
  - "pressure before the break tells its side: not shown if F4 does not pass"
  - "strong zones turn the price: not shown if F5 does not pass"
  - "the owner's eye tells the direction: not shown if H does not pass"
  - "it pays: not shown if no test of M passes"
---
# Stage 2: does what surrounds a pattern tell which way it goes?

> **DRAFT, not frozen, 27 December 2026.** Nothing of it was run. It takes the place of the tiers and tests of [`crypto_engine2_DRAFT.md`](crypto_engine2_DRAFT.md), which was written before the owner's marks. It lies here and not in `next-level/prereg/`, where a draft would be swept up by `freeze-all`.
> Definitions: [`CONTEXT.md`](CONTEXT.md), part 5. Recognition so far: [`MARKS1.md`](MARKS1.md).

**The one stated change against the parent (A13):** what counts as a pattern is judged by a reader's checklist, set on the owner's marks. Impulse, gauge and zones are new questions beside it.

**Not blind.** 2020 to 2024 were read by the parent, by `crypto_map`, `crypto_models` and the audit. **F1, F2 and F6 were asked on these very years already, descriptively.** On them a pass repeats what is known; it can only lose. F3, F4 and F5 are new questions on known years. **H is blind.** 2025 and 2026 stay locked.

**Prior.** Tier (i) 0.65. F1 0.05, F2 0.20, F3 0.07, F4 0.05, F5 0.10, F6 0.10, H 0.10. Any test of M 0.03.

## 1. Tier (i): is it there? The owner's second round

240 new charts, twelve of them twice; made and waiting (`mark2/viewer.html`). No p-value. The bars stand before he marks.

| | Claim | Bar | It is wrong if | What it can see |
|---|---|---|---|---|
| **R1** | the engine shows what he accepts, under its name | 86 of 114 (75%), at most 12 "not a pattern" | below | passes in 85% of cases if the truth is 79% (round one), in 12% if it is 70% |
| **R2** | the same for each pair of twins | 8 of 12 | below: **the pair is dropped** from everything that follows and from the library | a pair at 80% stays in 93% of cases, one at 50% in 19% |
| **R3** | the new sorts hold: long flags, breaks against the books | 8 of the 12 together | below: both leave | as R2 |
| **R4** | he is steady | the same mark on 9 of the 12 that come twice | below: the benchmark is too rough for R2, all pairs stay "open" | |

Base rate: 79% on round one, on the calls of the older rules; 86% (74 to 93) on the half that was kept aside.
**If R1 fails, or fewer than five of the nine pairs hold, nothing below is run.**

## 2. Tier (ii): does it foretell? No money

**The event** is the first bar at which a clean shape stands and only the break is missing. It is taken from both sides, so nothing is known of the break. **"First":** two usual ranges one way before two the other, within 20 bars. Geometry gives 50%.

*Smallest effect:* what one test alone sees with 80% probability, from the errors of the description. (4 h, daily)

| | Claim | Against | Number in the known years | It is wrong if | Smallest effect |
|---|---|---|---|---|---|
| **F1** | **the owner's:** after a strong and loud impulse a pattern goes on, *upward and downward together* | the same impulse with a pause that holds no pattern; bars dealt again. The larger p counts | 2,684; 554 | not above both | 6; 9 points |
| **F2** | **the rival:** after a strong and loud impulse a coin with a clean pattern falls first, *whichever way it came from* | the same impulse with a pause that holds no pattern; all coins in the same week. The larger p counts | the same 2,684; 554 | not above both | 6; 9 points |
| **F3** | a small model on the context names the direction | the same model without the pattern (impulse, trend, volatility); the coin's usual share | 11,807; 2,233, of these 7,803 and 1,521 in the test years | squared error not lower than both | 1% of the error |
| **F4** | buyers' pressure in the pattern goes with an upward break: top less bottom third of the gauge | bought and sold volume dealt again among bars of like movement | a third each of F3's | thirds alike | about 4; 8 points |
| **F5** | strong zones (80 and more) turn the price: 1.5 ranges back before 1.5 beyond | levels at random distances of the same coin and day | not counted yet: thousands | no difference | to be counted before the freeze |
| **F6** | wedges break against their slope | bars dealt again; pauses | 2,210; 381 | not above both | 5; 10 points |
| **H** | **the owner's eye** tells the direction, on the charts of round two, before he sees the engine's view | 50% | one answer a chart, about 150 | not above 50% | 10 points |

- **13 tests:** F1 to F6 on two bar sizes, H once. One-sided, except F4. Benjamini-Hochberg at 10% over the 13.
- **F1 and F2 give opposite answers after a strong rise.** That is why both stand here. If F1 fails and F2 passes, the owner's example is right and its reason is another one. F2 was thought of after the description had been seen: on these years it is a repetition, more so than F1.
- **F3, the model:** logistic regression on twelve figures (direction, size, volume, push and retracement of the impulse, trend before, class, stretch, volume inside, gauge, next strong zone above and below), fitted each January on what is known, 120 bars and the horizon apart. Test years 2022 to 2024. No network, no trees, one setting.
- **H** is set beside the textbooks' side and the gauge on the same charts. The outcomes of these charts have not been looked up; the report prints them only on request (`--outcomes`), after the freeze.
- **Won:** in the set; at least three points (F3: 1%); same sign in four of five years (F3: all three) and two of three size classes; and without the three weeks that hold most events. H: in the set.
- **Where it can be confirmed.** Known years cannot confirm F1, F2, F6. Three ways are open, for the lead to choose (D3): daily bars of US shares, where no version has asked this; crypto 2018 and 2019, too few (it would see 11 points for F1); the locked years, on the owner's word alone.

## 3. Tier (iii): does it pay? Four tests, fixed here

10 bp a side and the half-spread, filled one bar late, ten bars, long only, against the other coins of the size class.

| | Trade | Bars |
|---|---|---|
| **M1, M2** | bought at an upward break of a clean pattern that the textbooks expect upward, gauge above zero | 4 hours; daily |
| **M3, M4** | *left out:* the size class held without the coins that are in the state of F2 (strong, loud impulse, clean pattern, the next 20 bars), against the whole class. No short sale | 4 hours; daily |

It is wrong if not above zero after costs. M1 and M2 must beat the plain break of a 20-bar extreme as well. Known so far: breaks in the direction of the impulse make -16 bp (± 9) after costs on 4-hour bars, +125 (± 85) on daily ones. A gain of 25 bp (4 hours) would be seen, about 240 on daily bars. **So daily bars can hardly answer.**
Passing needs the five-point standard of `crypto_map`, section 6. Benjamini-Hochberg at 10% over the four.

## 4. Statistics and the noise check

- **p:** the larger of a block bootstrap (4 weeks, 3 months) and a placebo: F1, F6 the word "pattern" dealt again among events and their pauses; F2 the word "pattern" dealt again among events and pauses; F3 forecasts dealt among events of the same week; F4 as in the table; F5 200 draws of random levels; H his answers dealt among the charts; M as in the parent.
- Below 100 events, or 30 weeks or 24 months with events: p = 1, still counted.
- **Before the freeze:** 40 markets made of the coins' own bars dealt again, through detector, context, gauge, zones, model and all 17 tests. At most 15% of markets with a find in either family, at most 8% of p below 0.05. *Planted:* continuation of 4 and 8 points after strong, loud impulses; the same downward only; zones that turn 6 points more often. The run does not
  start if 8 points in F1 are found in fewer than 4 of 5 markets.
- **The path with no find at all** has to run to its end once (lesson 23), and so has the one with a pair of kinds dropped.
- **Second person:** own code for the impulse, the first-way measure and F1, F2 before anything is called won (lesson 22).

**Run times** (measured today with six processes, else marked)

| | Time |
|---|---|
| all calls, two bar sizes, real and dealt | 4 minutes |
| events and pauses, real | 7 minutes; one market dealt again the same |
| gauge and zones for every event | 13 ms each, under 1 minute |
| noise check, 40 markets | about 5 hours (estimate), in pieces of under 30 minutes |
| the run | under 30 minutes (estimate) |
| the owner | about one hour, in two or three sittings |

## 5. What follows, fixed now

| Outcome | Name, and what is done |
|---|---|
| R1 fails | the engine stays closed; the line rests |
| R1 holds, nothing in tier (ii) | **reading aid.** Shape, stage, class, impulse, gauge and zones are shown as description. **No direction** |
| something in tier (ii) is won | **reading aid with a hint.** The winning reading is shown with its size beside the base rate, marked "on known years" until it is confirmed elsewhere |
| H is won and F3 is not | he sees more than is measured. The next step is to ask him what, not to fit a model to his answers |
| something in tier (iii) passes | the owner decides on one read of 2025 and 2026. No book before |

The owner's marks are used for recognition and H, never for a money claim. No limit is tuned on a result.

## 6. What a reading aid is worth

**What the owner would see on a live chart**

| Field | Example (made up) | What it may claim |
|---|---|---|
| pattern and stage | "possible symmetrical triangle, 14 of 15, confirmed only on a close below 0.412" | that he would see it too: 79% of the time under this name |
| quality | 84 | sorts rubbish out; from 78 on more points mean nothing |
| class | "continuation: after a strong fall (12 usual ranges, 1.8 times the volume); the books expect a break down" | what the books say. **Not** that it happens |
| **direction** | "on: 51 of 100. By the shape alone: 50. After such a move without a pattern: 51" | the engine's figure never stands without the two others. As long as nothing is won, all three are shown as "no difference" |
| gauge | -35, sellers | who was in a hurry, compared with this coin's own past. **Not** where it goes |
| zones | 0.398, strength 92, five turns | that the price turned there often. **Not** that it will |

**What it is worth even without a forecast:** it looks at 430 coins on two time frames every four hours, which nobody can; it names, draws and measures the same way every time; it says what is still missing before a pattern is one; and it tells the reader when a chart that looks convincing is one that chance draws as often.
**What the desk may not say:** that a pattern, its class, the gauge or a zone raises the chance of a gain; that a found pattern means somebody stands behind it (random charts show as many); any percentage without its base rate; anything about 2025 and 2026.

## 7. Limits

- One owner, a few seconds a chart. His second round is judged on rules set after his first.
- The textbook sides are from memory.
- F1's thirds and its "strong and loud" were fixed before the description and are kept; they were seen since.
- Takers' volume says who was in a hurry, not who was right. Coins move together: 135 weeks hold all cases of the owner's example.
- This would be the third test of chart patterns at the desk (86 and 52 tests before).

## Rulings needed before a freeze

| | Point | Proposed |
|---|---|---|
| D1 | may stage 2 go on, though the description shows no general effect? | only after the owner's second round, and only if he still wants the answer. The honest expectation is "reading aid, no direction" |
| D2 | F1 on years in which it was seen to fail | keep it: the owner's claim deserves a clean verdict, with both directions together, as he meant it |
| D3 | where F1, F2 and F6 can be confirmed | US shares on daily bars, plain volume, one frozen rule, own plan (`ext/us_panel`, years already read for other questions). Not the locked years |
| D4 | the twelve charts shown twice | yes: without them nobody knows how steady the benchmark is |
| D5 | the four tests of money | drop M2 and M4: daily bars cannot answer |
| D6 | R2 drops a pair of kinds at 7 of 12 | yes, although one good pair in fourteen would go by bad luck |
