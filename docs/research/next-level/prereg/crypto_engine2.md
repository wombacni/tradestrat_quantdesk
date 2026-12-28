---
id: crypto_engine2
title: "Crypto chart engine, second version, stage 2: a reading aid. Is a pattern there, does what surrounds it tell where the price goes, does it pay?"
team: "lead (rulings of 27 Dec 2026), on the owner's order of that day; plan and test code by a design agent; line: crypto; parent crypto_engine (amendment A13)"
published_evidence:
  - "Edwards and Magee, Murphy, Bulkowski, from memory, no book opened: symmetrical triangles, rectangles and flags mostly go on in the direction of the move before them"
  - "Garzarelli and others 2014 (abstract): FOR zones. Stock prices turn at past levels more often than they cross them"
  - "Osler 2002 (text, note 12): levels matter for hours and not for days"
  - "Cont, Cucuringu, Zhang 2023 (text, note 12): AGAINST the gauge at these horizons. Order flow forecasts for minutes, before costs"
  - "Note 12 found no study showing that a consolidation breaks in the direction of accumulated signed volume"
  - "Own description on the very years of this test (CONTEXT.md, 27 Dec 2026): no general effect of the impulse; strong, loud and downward 56.1% +/- 2.8 against 46.9% after pauses without a pattern; upward 48.4% against 51.9%"
  - "Own result, crypto_engine: 0 of 52 price tests; a break after net buying does no better (-10 bp, p 0.45)"
role: alpha
universe: "as crypto_map: spot coins above the floor, point in time, dead ones included, none without an estimate of its spread"
dataset: "ext/crypto_archive [crypto_archive@4284c263]"
dev_start: 2020-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "recognition: the owner. Direction: the coin's own usual share, the same detector on bars dealt again, and the same impulse followed by a pause without a pattern, all three. Zones: levels at random places. Gauge: the same gauge with buyers dealt again. Money: zero after costs and a plainer trade before costs, against the other coins of the size class"
factors: []
headline: grid_average
grid: {}
costs: {bps: 10, borrow_bps: 0, financing_spread: 0.025}
cash: zero
sizing: "none in the tests; a book only for a money test that holds: live signals at equal weight, at most a twentieth each, long only, no leverage"
ppy: 365
max_tier: C
falsified_if:
  - "the engine shows what the owner accepts: not shown if fewer than 86 of the 114 calls of his second round are right under the engine's name, or more than 12 are no pattern to him"
  - "a continuation pattern goes on in the direction of a strong, loud impulse (the owner's claim): not shown if D1 is not won"
  - "it does so after a fall (his example): not shown if D2 is not won"
  - "symmetrical triangles do so (his model case): not shown if neither D3 nor D4 is won"
  - "strong zones turn the price: not shown if Z is not won"
  - "buyers' pressure inside a pattern tells the side: not shown if P is not won"
  - "it pays: not shown if none of M1, M2 and M4 passes"
---
# crypto_engine2, stage 2: what may a reading aid say?

**Status.** Written on 27 December 2026. **Not frozen:** it becomes the plan with its row in `frozen.csv`. No outcome of any test below was computed. Definitions, tests, bars and the rules of the noise check stood before the check ran; its figures were filled in afterwards. Its first run failed and one thing in the plan was changed (section 7). **The second run fails one of the five rules as well: the plan waits for a ruling (L0, last section).**
It takes the place of `docs/research/lines/crypto/engine2/crypto_engine2_stage2_DRAFT.md`. Recognition so far: `STAGE1.md` and `MARKS1.md` there; definitions with reasons: `CONTEXT.md`, part 5.

**The one stated change against the parent (A13):** what counts as a pattern is judged by a reader's checklist set on the owner's marks. Impulse, gauge and zones are new questions beside it. Exploratory, no tier.

**Question.** (i) Does the engine show what the owner accepts? (ii) Does the impulse before a pattern, a price zone or the buyers' pressure tell where the price goes, beyond what the plainer picture tells? (iii) Does it pay?

**What is aimed at is a reading aid.** Tier (iii) is there so that nobody has to guess later.

**Prior.** Recognition 0.65. D1 0.05, D2 0.10, D3 0.03, D4 0, Z 0.10, P 0.05. Any test of money 0.03.

**Closest entries.** `crypto_engine` (parent: 0 of 52), `crypto_engine2_stage1`, `crypto_engine2_context`, `chart_patterns` (0 of 86), `crypto_map` (levels: nothing).

## 1. Taken over unchanged

By import from the shared base of `crypto_map`: data, eligibility, size classes, half-spreads, fills, readings. In words:

- Spot coins with 30 days of USD 5 million turnover (median) and 5,000 trades, dead ones included, decided at midnight for the next day. Coins with made volume are out.
- **A coin without an estimate of its spread is never eligible.** If the estimate ends while a position is held, the last known one is charged.
- **Token swaps split a coin.** The builder cuts the listed ones, the loader refuses an unlisted jump. A coin is read in unbroken stretches of bars: no pattern, pause, impulse or zone reaches over a halt.
- **4-hour bars only.** Bars from March 2019, signals from 1 January 2020 to 31 December 2024. Daily bars are left out: they cannot answer (M2 and M4 of the draft would have needed 240 bp).
- Bitcoin is not read from 8 July 2022 to 22 March 2023, when its volume meant nothing.
- Decision at the close of a bar, **fill at the close of the next one**. 10 bp a side and the half-spread of that fill.

## 2. Tier (i): is it there? The owner's second round

240 new charts, twelve of them twice, are waiting (`mark2/viewer.html`). **His file is read after the freeze, and only for this section.** His view on the direction is not used in this plan at all.

| | Claim | Bar | If missed | What it can see |
|---|---|---|---|---|
| **R1** | the engine shows what he accepts, under its name | at least 86 of 114 right, at most 12 "not a pattern", all 114 marked | **nothing below is run** | passes in 85% of cases if the truth is 79% (round one), in 12% if it is 70% |
| **R2** | the same for each kind, mirror images together | **8 of 12. Below: the kind is dropped** from everything below and from the library | dropped | a kind at 80% stays in 93% of cases, one at 50% in 19% |
| **R3** | the two new sorts: long flags, breaks against the books | 8 of the 12 together | long flags leave; triangles and wedges broken against the books lose their name | as R2 |
| **R4** | he is steady | the same mark on 9 of the 12 that come twice | the benchmark is too rough for R2: no kind is dropped, all stay "open" | |

- **Three kinds have six charts only** (symmetrical triangle, rectangle, triple tops and bottoms). Their bar is the same share, 4 of 6. It is a weak one: a kind at 50% stays in 34% of cases.
- Round two can only **drop**. It adds no kind, moves no limit and changes no name. Events of a dropped kind leave; no other name takes their place.
- Fewer than five of the ten kinds left, or none of the four continuation families: nothing below is run.

**Kinds that go in** (from `STAGE1.md` and `MARKS1.md`)

| | Kinds |
|---|---|
| tested in tiers (ii) and (iii) | symmetrical, ascending, descending triangle; rectangle; flag and bear flag (long and narrowing ones included): the **continuation families**. Beside them, for the gauge and M2, wedges and channels |
| recognition only | head and shoulders, double and triple tops and bottoms, cup, rounding bottom. They rest on a trend to turn, are rare, and are no continuation patterns |
| out already | pennant as a name, tight base, "leaves the busiest zone" |

## 3. Definitions, frozen as coded

`detect2.py`, `context.py` and their numbers in `config/research/crypto_engine2.yaml` (rules `marks1`): **definitions `0e9379d629c498a2`**. The run refuses if this page does not name the hash of the code it finds. *u*: the coin's usual bar range, the median of the 60 bars before. Everything ends with the bar before the decision bar.

| Word | Definition |
|---|---|
| **event** | the first bar at which a clean shape stands and only the break is missing. It is looked for from both sides, so nothing is known of the side. Every third bar is looked at; then the coin is silent for 20 bars |
| **impulse** | the leg into the first corner of the pattern: the longest of up to 60 bars that never gave back more than half of itself. For a flag: the pole |
| **strong and loud** | size at least **13.36 u**, volume at least **1.42 times** that of the 50 bars before. These were the upper thirds of the 17,179 events described in `CONTEXT.md`; now they are numbers, so that they can be read on a live chart |
| **goes on, "first"** | from the close of the event the price goes 2 u in the impulse's direction before 2 u against it, within 20 bars; neither counts a half. Both are equally far, so the shape by itself gives 50%. **The share of breaks on that side is no fair measure** (it depends on where the price stands) and is shown beside only |
| **usual** | the same share over all bars of that coin and year |
| **dealt again** | the same detector on the coins' own bars, drawn with replacement inside stretches of 20 days, the drift of the stretch taken out. Two draws |
| **pause** | the same impulse and an equally long quiet stretch in which the detector sees no shape, not even a borderline one. Beside each event stand the ten nearest pauses by size and volume of the impulse, length, range, place, and how far the price has moved over the last 10, 30 and 60 bars; same direction and year. What still differs is taken out by a line fitted on the pauses alone |
| **gauge** | buyers against sellers, -100 to 100: mean of pressure, divergence, absorption and last push, each as its place among the coin's own 60 earlier stretches |
| **strong zone** | a price band 1 u wide, stronger than 80% of all levels of the last 250 bars by turns, how far the price was thrown back, volume, freshness and service on both sides. Zones are taken every 20 bars and watched for 20 |
| **zone holds** | after the price has come within a quarter u of it, it goes 1.5 u back before it goes 1.5 u beyond, within 20 bars |

## 4. Tier (ii): does it foretell? Six tests, no money

| | Claim | It has to beat | Cases, 2020 to 2024 |
|---|---|---|---|
| **D1** | **the owner's:** after a strong, loud impulse a continuation pattern goes on in its direction, upward and downward together | **all three:** the coin's usual share; the same on bars dealt again; the same impulse with a pause that holds no pattern | 2,695 in 243 weeks |
| **D2** | his example: the same after a fall alone | the same three | 1,042 in 136 weeks |
| **D3** | the same for symmetrical triangles, after a rise or a fall | the same three | 253 in 117 weeks |
| **D4** | his model case: symmetrical triangles after a fall | the same three | **95** in 40 weeks |
| **Z** | strong zones hold | levels at the distances of other strong zones of the coin, at least 1 u from any strong one | 21,047 zones reached, 63,307 random levels |
| **P** | the gauge tells the side: share that rises first, top less bottom third | zero, less the coin's usual share; and the same gauge with the buyers dealt again among bars of like movement, so that the price alone is no pressure | 16,890 with a gauge, all ten kinds |

- One-sided. The larger p counts over everything a test has to beat.
- **D4 has fewer cases than the base's floor of 100. It stands at p = 1** ("too few cases"), is counted, and is shown with its error. The floor is not lowered for it.
- **D1 is the claim. D2 to D4 are parts of it.** If D2 is won and D1 is not, the page says: seen after falls only, on years in which it had been seen before.
- *Described beside, without a verdict:* the mirror image (after a rise), the rival reading (strong, loud coins with a pattern fall whichever way they came), each family, the share of breaks.
- *Left out of the draft:* a model on the context, wedges against their slope, and the owner's own eye. The last because his marks are used for no forecast (ruling).

## 5. Tier (iii): does it pay? Three tests, fixed here

Held 10 bars, long only, against the other coins of the size class.

| | Trade | It also has to beat, before costs |
|---|---|---|
| **M1** | bought at the upward break of a continuation pattern after a strong, loud *rise* | a plain close above the highest price of 20 bars, no such signal within three bars |
| **M2** | bought at the upward break of a pattern the books expect upward, gauge above zero | the same |
| **M4** | bought when the price comes down to a strong zone | the same at the random levels |

*M3, leaving coins out after a loud fall, was dropped after the noise check (section 7).*

- **Both readings:** against the class (e1) and net of the market (eb). For each: above zero after costs, *and* above the comparison before costs. So trading less, or in cheaper coins, is no gain (lesson 24). The largest of the four p counts.
- A test that holds goes to its **book** and passes only if that book pays: section 6.

## 6. Statistics and verdicts

- **Unit:** the week. It counts with its cases, at most ten.
- **p:** the larger of two. Weeks drawn anew in blocks of four, 10,000 times, cases and comparisons together. And a placebo: the word "pattern" dealt among an event and its pauses; else the cases dealt among themselves; for money a random coin of the same class at the same moment.
- Below 100 cases or 30 weeks, in the cases or in a comparison: p = 1, still counted.
- **One false-discovery set at 10% over all nine tests.** A money test must be in the set of the three as well, so that a find about shapes cannot let it in.
- **Won, tier (ii):** in the set; at least three points above *each* comparison; the sign of the quoted one (D: pauses; Z: random levels; P: the usual share) in four of five years, in two of three size classes, and without the three weeks that hold most cases.
- **Passes, tier (iii):** in both sets; the same signs, also without the best year and against coins of like volatility; ahead of the comparison after costs too. Then the book, long only, live signals at equal weight, a twentieth each at most:
  daily gain over the same size classes with a 95% interval above zero, and alpha with t of at least 2 on four simple books, before and after costs. Beside it: return a year in money, at double costs, largest loss, share of the best month.
- Other words: *in the set, not steady*; *pattern without a tradable gain*; *too few cases*; *open*. "Open" is reported as "not shown", with the smallest effect that would have been seen.

## 7. Noise check, before the freeze

Made-up markets of the real width (150 coins, March 2019 to December 2024): volatility in clusters, one common factor, volume that swells with movement, buying that goes with the price inside a bar. **In every market:** two token swaps in the middle of a coin's life, five coins that never had or lose their estimate of the spread.
Made-up impulses are smaller than real ones; "strong and loud" is set there at 6.0 u and 1.10, so that D1 has as many cases as on real coins (about 2,600 against 2,695). Seven tenths of the coins are dealt again once; the run deals all of them twice.

| Markets | What is in them |
|---|---|
| 40 without an effect | nothing leads to anything |
| the same 40, dear spreads | half of the coins cost 60 bp a side, all four times as much after a wide bar, when plain breaks come |
| 12 with momentum | prices go on by themselves in the direction of the last 30 bars (six markets) or 60 (six). After an impulse everything goes on, **pattern or not** |
| 5 for each planted effect | D1: 8 points; Z: about 5 points above the levels beside the zone; P: 12 points between the thirds; M1 and M2 together and M4 alone: 100 bp after every signal. Planted into the prices while the market is read |
| curves of power | effects of many sizes put into the outcomes of the 40, five times each |

**Rules, fixed before it ran. It fails, and nothing is frozen or run, if**
1. a market, a p-value, a planted effect or the curves are missing, or any test but D4 never has enough cases;
2. more than 8% of p lie below 0.05, or more than 15% of markets have a find, without an effect or with dear spreads;
3. anything is found in more than one of the 12 markets with momentum; or more than a third of D1's gap to the usual share is left against the pauses there; or that gap itself is under 2 points, so that the check would be empty;
4. D1 or Z is found in fewer than 4 of 5 markets in which it is planted;
5. a case stands on a coin without a spread or reaches over a halt.

P and the money tests do not stop it: a test that cannot see a plausible effect stays and is marked **no power**. *Plausible* is what the description showed or a round trip costs: 6 points for D and P, 3 for Z, 50 bp for money.

### What it showed

**First run: failed.** In markets with momentum D1 was found in 2 of 6 and M3 in 4 of 6. Of 6.1 points of momentum, 3.6 were still there against the pauses: the pauses agreed with the pattern in its impulse, but not in how far the price had just moved.
**The one change, from made-up data only:** pauses are now chosen by the last 10, 30 and 60 bars as well, a line takes out what still differs, and M3 is compared with its own nearest pauses instead of all.
With it the markets with momentum were made anew: twelve instead of six, memory of 30 and 60 bars, and a weaker drift for 30 bars (0.08 instead of 0.12). The gap to the usual share is still 4.7 points there, four times the 1.2 seen on real coins. **To be fair:** on eight trial markets with the old drift, tried after the change, one of the four with a memory of 30 bars still had finds (D1, D2 and M3). The rule was widened from forecasts to all ten tests, and the limit on what may be left was added. (An attempt before it had stopped at a fault of the check itself: a made-up crash was taken for a token swap. The planted zones were made larger then, because the first ones gave a gap of 1.5 points instead of 6.)

**Second run** (28 December, 77 of 77 markets, code state `6f0f9ff85504`):

| Rule | Found | |
|---|---|---|
| 1 nothing missing | all read; D4 never has enough cases, as said | holds |
| 2 no effect, 40 markets | **0 of 350** p below 0.05, no market with a find; dear spreads the same | holds |
| 3 momentum, 12 markets | **a find in 2 (M1 once, M3 once); one is allowed.** D1 to D4, Z and P: none. Against the pauses 1.0 of 4.7 points is left (21%, allowed 33%) | **fails** |
| 4 planted effects | D1 in 4 of 5, Z in 5 of 5. Beside it: P 5, M1 5, M2 5, M3 4, M4 5 of 5 | holds |
| 5 spreads and halts | no case | holds |

**The lead's ruling (L0), 28 December: M3 is dropped.** It removes a claim and loosens no rule. **Third run** (28 December, the same 77 markets made again, 77 of 77 read, 4 hours 25 minutes, code state `0bcbd8b35a7e`): **passed, all five rules hold.**

| Rule | Found | |
|---|---|---|
| 1 nothing missing | all read; D4 never has enough cases, as said | holds |
| 2 no effect, 40 markets | **0 of 310** p below 0.05, no market with a find; dear spreads 0 of 120 | holds |
| 3 momentum, 12 markets | **a find in 1 (M1, one market); one is allowed.** D1 to D4, Z, P, M2 and M4: none. Against the pauses 1.0 of 4.7 points is left (21%, allowed 33%) | holds |
| 4 planted effects | D1 in 4 of 5, Z in 5 of 5. Beside it: P, M1, M2, M4 5 of 5 | holds |
| 5 spreads and halts | no case | holds |

What each test can see is unchanged but for the missing M3 (M1, M2, M4: 90, 71, 65 bp before costs). Nothing was changed after this run. The notes below were written after the second run and stand.

- **What the failure means.** M1 is chance: over the twelve markets it trails the plain breaks. **M3 is not:** in 11 of 12 markets with momentum it leads its pauses, by 37 bp on average. A part of what leaving out would "gain" is momentum and no pattern. No forecast test is concerned.
- **The tests are strict, stricter than their name says.** Every p is the largest of two to eight. A single comparison errs in up to 9% of cases at the 5% level (the pauses, whose error is about a quarter too small), all together in none of 350. The price is power.
- Z and P lean against themselves without an effect (-0.5 and -1.2 points): zones break a little more often than random levels, and buying is given back a little. Both make a false find rarer.

### What each test can see

Found in the set in 80% of made-up markets. "On real coins": the same scaled by the errors of `CONTEXT.md`, an estimate; for Z and P no real error is known.

| | Cases (made up) | Made-up markets | On real coins, about | A plausible effect | |
|---|---|---|---|---|---|
| D1 | 2,511 | 5.4 points | **7 to 8 points** on 2,695 cases | 6 | **no power** on real coins |
| D2 | 1,374 | 7.3 to 7.8 | **11 points** on 1,042 | 6 | **no power** |
| D3 | 170 | more than 20 | **12 or more** on 253 | 6 | **no power** |
| D4 | 93 | never | never, 95 cases | 6 | **no power** |
| Z | 15,993 | 2.6; to be won 4.3 | not known; not less | 3 | seen, but "won" only from about 4.5 |
| P | 14,551 | 6.9 between the thirds | not known; not less | 6 | **no power** |
| M1, M2, M3, M4 | 661 to 7,198 | 91, 71, 135, 65 bp before costs | M1 about 150 | 50 | **no power** |

**So the plan can refute large claims and find large ones. It cannot settle a small effect, and "not shown" will not mean "not there".**

## 8. What follows, fixed now

| Outcome | Name, and what is done |
|---|---|
| R1 fails, or too few kinds hold | the engine stays closed. No price is read. The line rests |
| recognition holds, nothing in tier (ii) is won | **reading aid without a direction.** Shape, stage, class, impulse, gauge and zones are shown as description. No arrow, no percentage of a rise |
| something in tier (ii) is won | **reading aid with a hint.** The winning reading is shown with its size and the comparison beside it, marked "on known years" until other data confirm it |
| something in tier (iii) passes | the owner decides on one read of 2025 and 2026, the token-swap scan first. No book before |

**When is it useful although money fails?** If R1 holds and at least five kinds stay, it finds, names and measures patterns on some 400 coins every four hours as the owner would, says what is still missing before one is confirmed, and shows with each claim what chance gives. That is the measure of success of this plan.
**What it may never say:** that a pattern raises the chance of a gain; a percentage without its comparison; anything about 2025 and 2026.

No limit is tuned on a result. A second attempt on these years is not planned, whatever comes out.

## 9. What is not blind

The parent, `crypto_map`, `crypto_models`, the audit and the description have read 2020 to 2024. **On these years nothing can be confirmed, only lost.** 2025 and 2026 stay locked; only the owner can order that read.

| Test | Seen already, on these years |
|---|---|
| D1 | 51.3% (± 1.3) of 2,684; less pauses +1.3 (± 2.1); less dealt +1.6. **It is expected to fail** |
| D2 | 56.1% (± 2.8) of 1,033; less pauses **+9.2** (± 2.8); less dealt +5.3 (± 3.3). By year 54, 61, 60, 54, 49%. A win repeats this and proves nothing |
| D3 | 49.4% (± 2.8) of 252; less pauses -0.5 (± 3.6) |
| D4 | 57.4% (± 4.4) of 94; less pauses +11.8 (± 5.6). Its own mirror image, triangles after a rise: 44.6% (± 3.8) of 158 |
| after a rise, all four families | 48.4% (± 1.6) of 1,651; less pauses -3.5 |
| Z | not looked at. `crypto_engine` and `crypto_map`: 0 of 12 tests on price levels, other definitions |
| P | not looked at. `crypto_engine`: breaks after net buying against net selling -10 bp, p 0.45 |
| M1 | breaks with a strong, loud rise: +45 bp (± 38) before, +18 (± 38) after costs, 996 trades |
| M2 | not looked at. The parent: no gain on breaks of clean patterns |
| M4 | not looked at |

Small differences to the figures above are expected: Bitcoin's months without fees are out, weeks are capped at ten cases, and the pauses are drawn more densely.

## 10. Limits, size, code

- One owner, a few seconds a chart. His second round is judged on rules set after his first.
- Third time this family of patterns is tested by the desk (86 and 52 tests before).
- "Strong and loud" were fixed before the description and are kept as numbers; the description has been seen since.
- Coins move together. The made-up markets have one common factor and eight groups; real crashes are harsher (31% of D2's cases lie in three weeks). **Real errors are larger than made-up ones:** section 7 shows both.
- Takers' volume says who was in a hurry, not who was right. Resting orders are not seen.
- A noise check sees only the faults somebody thought of (lesson 22). A second person recomputes D1, D2 and whatever is won with own code before anything is called won.

**Size and time, measured.** Counting all cases on real data: 3 minutes with eight processes, 4.9 GB in the largest one. The run reads the coins' bars three times (real, dealt twice): about 10 to 15 minutes, an estimate. The noise check took 3 hours 25 minutes with other work on the machine (8 processes, 2.9 GB in the largest).

**Trials.** Nine tests, register purpose `dev`, one row each and one for each book. Line `crypto`, parent `crypto_engine`.
**Code.** `scripts/nl/tests_crypto_engine2/run_engine2.py` and the modules it names; numbers: `config/research/crypto_engine2_stage2.yaml`. The run refuses without a frozen plan, a complete and passed noise check of the same code and settings, the data version above, the marks, and an empty result folder.

## Rulings, 27 December 2026, by the lead

Reading aid in three tiers; daily money tests dropped; at most four money tests; each claim about direction against three baselines; the owner's marks for recognition only; no test on US shares in this plan; 2025 and 2026 locked, the owner alone can order them.

**For the lead to see before the freeze** (L1 to L4 change no ruling)

| | Point | In this plan |
|---|---|---|
| **L0** | **the noise check fails rule 3** (section 7). Nothing can be frozen before this is ruled on, and any change needs the check once more (3 to 3.5 hours). The designer has used the one change he was allowed | *proposed:* drop M3. It is the test that leans, it needs 135 bp to be seen, and the rule stays as it is. From the stored p-values the check would then hold all five rules (one find in 12). Ready as `docs/research/lines/crypto/engine2/drop_m3.patch`. The other way, more finds allowed among the money tests, would loosen a rule after it was missed |
| L1 | "below 8 of 12" cannot be asked of three kinds that have six charts, the symmetrical triangle among them | 4 of 6 |
| L2 | his model case has 94 cases, below the floor of 100 | D4 stands at p = 1; D3 carries the question for triangles, with little power |
| L3 | 48.4% is the mirror image of all four families; that of the triangle is 44.6% | both are in section 9 |
| L4 | the rival reading ("falls whichever way") is not among the rulings' claims | described, not tested |
