# The second attempt for neural networks: ready for the freeze

> **Has run (28 December 2026).** The network does not see like the owner, no model foretells more than the shape, nothing pays:
> [`CRYPTO_ENGINE2_MODELS.md`](../../../next-level/results/crypto_engine2_models/CRYPTO_ENGINE2_MODELS.md). This page is the state before the freeze.

28 December 2026. Built, tested and tried on training years only; nothing frozen, no claim tested. No model of this stage has been looked at on a bar after 31 December 2021, and this stage has not opened the owner's second round of marks. **The noise check passed in its second run; the next step is the lead's freeze.**
Plan: [`crypto_engine2_models.md`](../../../next-level/prereg/crypto_engine2_models.md). Stage 2 is a plan of its own and unchanged by this one.

## The design in plain words

**The owner's objection is right for one half.** The first network learned the labels of loose rules, and 38% of what they called was no pattern. That it saw badly says little. It says more that nothing followed after *clean* patterns either. So two questions are asked apart:

1. **Seeing.** Networks get the bare bars and learn what the strict checklist says. Then his marks decide who sees more like him, the network or the checklist.
2. **Foretelling.** Regression, trees and a network get the same detected patterns: will it be completed, which way first, does the break go on? Beside every probability stands what the same model says on charts without meaning.

**A network stays only where it beats regression and trees by more than chance.**

| | Recognition | Forecast |
|---|---|---|
| sees | the chart, drawn: the last 32, 64 and 128 bars with volume | what the recogniser made of that chart, the last 32 bars themselves with bought less sold, and the same 45 figures as regression and trees |
| learns from | the checklist's word, even coins, to the end of 2021, real and dealt bars | the years before each test year, 144 bars apart |
| measured by | **his second round** (held out), chance charts, changed charts, how early | log loss against the usual share, geometry, the bare shape, an impulse with a pause without a pattern, and the last two added up |

## What was built

| File (`scripts/nl/tests_crypto_engine2_models/`) | What it does |
|---|---|
| `tracks.py` | the bars of a window as numbers, and **drawn as three pictures**, on the graphics chip; mirror image |
| `labels.py` | the checklist's judgement at every third 4-hour bar, every daily bar and every bar that could break a pattern; thinned dealt draws; its margins as 70 figures |
| `nets.py`, `recognise.py` | the networks and their training |
| `compare.py` | probabilities, the limit at which each may say each name, simple models, earliness |
| `owner.py` | his marks: halves, gates, claims R1 to R6, the variant shown half A |
| `events.py` | the three kinds of event with 45 figures and outcomes; pauses; planted effects |
| `models.py` | the three models, each fitted four times (all figures; the shape on chance charts; the shape on real patterns; the pause), walk-forward, honest probabilities |
| `judge3.py` | nine forecast claims, three leads, three money tests, one false-discovery set |
| `noise3.py`, `run_models.py` | noise check, gates, all stages |

Tests: `tests/test_crypto_engine2_models.py` (44 tests, about two minutes). Weights, labels and cases lie in the store under `nl_results/crypto_engine2/models/`.

## Why the first form was no fair attempt, and what was changed

The first networks of this stage read bare numbers and agreed with the owner on 34% of 41 development charts, the checklist on 80%. The lead asked for a second round of building before the freeze: diagnose first, then mend. Everything below is on the held-back part of the training time (12 November to 31 December 2021, even coins); his marks chose nothing.

**What the first networks could do**

| | First form | For comparison |
|---|---|---|
| same answer as the checklist | 71% | saying "nothing" every time: 69% |
| right where the checklist sees a pattern | 41% | |
| right family, told that there is a pattern | 62% | the most frequent family every time: 30% |
| right type, told the same | 62% | |
| the same on windows it had learned from | 67% | |

**Where it failed, and where not**

| Suspect | Finding |
|---|---|
| the task too fine? | **No.** Once the family is right the type is right as well (62% and 62%). Two steps or a family label would not have helped |
| stage? | the break bars are worst (45% to 53% right family), then forming ones (52%); where only the break is missing 65% |
| size in bars? | little: 72% up to 20 bars, 59 to 66% up to 90, **54% beyond 90** |
| quality? | strongly: 28% below 70 points, 80% above 90. Near misses and near hits look alike |
| which families? | flags 89% and double tops 84% are learned; **triangles, wedges, channels and rectangles 31 to 44%, triple tops 19%.** These differ in slopes and touches, and are read as "double" |
| too few charts, too few weights? | **No.** It was as unsure on windows it had learned from (loss 1.05 to 1.07 against 1.12). A larger one was no better. It had not learned, rather than learned by heart |
| the changes in training? | a fault: after noise of a twentieth of a range the checklist itself gives another answer in 16% of its clean shapes, after stretching time in another 16%. They taught wrong labels. Mending it alone changed little |
| **the input?** | **Yes.** Prices were measured in one fixed unit. A line is touched or missed by a fifth of a range, which was a fortieth of that unit |
| **the label?** | **Yes.** One name a window, though the checklist judges ten families at every bar. Nine of its ten answers were thrown away |

**What each change was worth** (130,000 windows, 4 passes unless said; loss of the name, lower is better)

| | Loss | Right family | Tells a pattern from none |
|---|---|---|---|
| as it was | 1.31 | 50% | 75% |
| without noise and stretching | 1.31 | 49% | 75% |
| the checklist's grade for every family as a further target | 1.24 | 54% | 78% |
| the swing points of the rule engine as input, instead of bars | 1.23 | 55% | 78% |
| bars, swing points and grades | 1.19 | 57% | 80% |
| **the chart drawn as a picture, with grades** (3 passes) | **1.09** | **62%** | **83%** |
| the same, wider network (4 passes, twice the time) | 1.07 | 63% | 83% |
| the same, 48, 96 and 192 bars in finer pictures (3 passes, 40% slower) | 1.08 | 63% | 84% |
| the same, with the rule engine's swing points drawn in (3 passes) | 1.08 | 62% | 83% |

- **The picture won, from bare bars alone.** So nothing of the rule engine is given to it as input: its swing points helped the first form, drawn into the picture they added nothing.
- The picture without the grades was not tried apart.
- **Then the limit moved.** With 444,000 windows the picture network began to learn by heart after four passes (loss on its own windows still falling, held-back loss flat at 1.00). So more *different* charts were made: nine further dealt draws, with only every fifth of the bars of each, since neighbouring bars teach nearly the same.

**Two changes in how it answers**

- **A limit for each family.** With one limit for all, the common names (flags, double bottoms) used up the calls that are allowed on random charts, and wedges, channels and triangles were silenced though they were the first guess. Now each name may be said nine tenths as often on dealt charts as the checklist says it. This was seen on half A of his charts; the limits themselves are set on dealt charts alone.
- **The chart and its mirror image are both read** and the answers averaged (one point more).

## The recogniser

| | |
|---|---|
| Build | small residual picture network, the same weights for all three pictures; 1,195,441 weights |
| Sees | the last 32, 64 and 128 bars, each drawn into 64 by 64 cells (high to low, open to close, volume), and two numbers a picture: height in usual ranges, place of the last close. **Nothing from the rule engine** |
| Learns | the checklist's name, stage, and what is complete within 20 bars; beside them its grade and quality for the best candidate of each of the ten families |
| From | 617,227 windows of even coins to the end of 2021 (real bars, four dealt draws, nine thinned ones); held back 37,025, from 12 November 2021 |
| Training | 5 passes, 35 and 31 minutes for two seeds; memory 3.2 GB; labels 12 ms a bar, about 3 hours of one processor core in all |
| Held-back loss | **2.078 and 2.088** (first form 2.275 to 2.339) |

It was still improving a little in the last pass. More different charts would go on helping; more weights were not tried on the full set.

## What it learned, on held-back training data

**The measure here is the checklist, not his eye.** Held-back windows, real and dealt, even coins.

| | First form (three small transformers) | **Now (two picture networks)** |
|---|---|---|
| right family, told that there is a pattern | 62% | **71%** |
| right type, told the same | 62% | **70%** |
| same answer as the checklist, all windows ("nothing" every time: 69%) | 71% | **76%** |
| tells "a pattern" from "none" (50% is guessing) | 83% | **86%** |
| tells clean shapes from rejected ones | 93% | **96%** |
| log loss of the name (usual share 1.26) | 0.79 | **0.68** |
| breaks named five bars ahead, right as often as the checklist's early calls (checklist 51%) | 46% | **61%** |

| Right family by | |
|---|---|
| family | flags 93, double 86, head and shoulders 68, bowls 64, symmetrical triangle 59, wedges 56, rectangle 55, ascending and descending triangle 50, channels 45, triple 44% |
| stage | forming 64, only the break missing 75, broken upward 55, broken downward 62% |
| quality | below 70 points 36, 80 to 85 71, above 90 86% |
| length | up to 20 bars 80, 20 to 90 bars 69 to 73, beyond 90 bars 58% |

- **What it confuses now** are neighbours: wedges with channels (11%), triangles with double tops (19%) and with each other, triple with double (20%).
- **Its probabilities are honest:** where it says 45, 55, 65, 75, 85, 96%, it was right in 46, 57, 67, 77, 88, 97%.
- **On coins nobody learned from** (last quarter of 2021): it names 56% of the breaks five bars ahead, the checklist 54%, trees and regression on the checklist's figures 61%. After noise of a tenth of a range it keeps its answer in 95% of the windows both name alike, the checklist in 80%; one bar earlier 89 against 88%; in bars twice as long 49 against 47%.

**Against his eye, half A, charts from before 2022 (41 with a verdict; 2.4 points a chart)**

| | Agrees with him |
|---|---|
| first form | 34% |
| **picture network** | **44%** |
| checklist | 80% |
| trees, regression on the checklist's figures | 78%, 80% |

- **The aim of this round was missed.** The network is a clearly better pupil of the checklist and still far from its neighbourhood on his charts. It was right in no chart where the checklist was wrong; in 15 it was the other way round.
- **Why, as far as 41 charts tell:** of the 18 patterns the checklist names as he does, the network names 4, gives 3 another name and is silent on 11, though its first guess is right in 6 of those. The limits that keep it quiet on random charts silence the harder kinds. Whether a line is touched to within a fifth of a range decides many of them: the checklist measures that, the network estimates it.
- **Where the checklist is silent** it tells his "real" from his "not" in 80% of pairs (6 against 15 charts, p 0.02), regression and trees in 54% and 56%. That is R2, and the best reason to go on.

## The owner's marks

| | Charts | Use |
|---|---|---|
| round one, half A | 120 | development; only the variant "shown half A" learns from it |
| round one, half B | 120 | judged after the freeze, never learned from |
| round two | 240 and twelve repeats | **the benchmark.** One function opens it, and it refuses while either plan is not frozen; a test holds that no other place in this stage's code knows the folder. Stage 2 has read it already, for the checklist alone (open point 1) |

- The halves are those dealt on 27 December (seed 20261229), before any rule was touched. The checklist was set on half A, so half B is the fair half for it as well.
- The networks of the main form have seen no mark. Windows within 200 bars of a round-one chart are not learned from. Round two's places are unknown here; its charts on even coins before 2022 are left out when it is read.
- His marks enter no forecast and no money test.

## The forecast path on training years

Learned on 2020 to June 2021, looked at on July to December 2021 (`--stage develop`), two seeds. Logged as development; nothing is decided by it. **Only coins the recogniser never learned from** (an earlier version of this table held all coins; on the others the recogniser had been told in training what was complete 20 bars later). Log loss, lower is better:

| | Events | Came true | Usual share | Regression: own, geometry | Trees: own, geometry | Network: own, geometry |
|---|---|---|---|---|---|---|
| complete | 796 | 26% | 0.573 | 0.568, 0.562 | 0.564, 0.563 | 0.563, 0.551 |
| way | 1,139 | 52% | 0.693 | 0.698, 0.692 | 0.698, 0.691 | 0.699, 0.694 |
| goes_on | 833 | 50% | 0.700 | 0.698, 0.695 | 0.698, 0.693 | 0.699, 0.692 |

- On *complete* all three save a little against the usual share, and **their figure of geometry saves more**: what they know is shape. On direction nobody knows anything on these six months.
- "Neither within 20 bars" is 15% on *way* and 13% on *goes_on* (7% to 9% on made-up markets).
- No event on a coin without a spread, none over a halt.

## The noise check

**First full run: failed on three of five rules. The causes were in the check and in two comparisons, not in the networks.** Figures and reasons stand in the plan (section 6). In short:

| | Diagnosis | Mended by |
|---|---|---|
| "network over the simple ones" found on *complete* without any effect | the network reads geometry better than 45 figures tell it; a network shown prices alone was even further ahead | asking for more gained beyond its own shape as well |
| P1 and P2 won with momentum alone | never compared with what momentum alone would pick | a second comparison: the picks of the model that knows shape and impulse alone |
| "completes" not found | planted on the size of the impulse, which shape and pause models know | planted on the buyers' gauge |
| *looked for, not found:* a leak through the recogniser | no made-up bar and no test year lies in what it learned from. Half of 2022's held-back events did | those events are taken out |

**Second full run: passed on all five rules** (code state `e50142d952ea`, 28 December, 2 hours 29 minutes with six processes; the main process took up to 12.4 GB). Without an effect 1 of 300 p-values lies below 0.05 and no market has a find; with momentum nothing is won; "figures" and "completes" are found by regression and trees in 3 of 3 markets; the network alone finds "bars", 3 of 3. R4 holds. The table and what each test can see stand in the plan.

**In plain numbers:** the direction tests see a hit share of 55 to 57 of 100, not 52. *Complete* sees chances told apart by 7 to 10 points either way of 26. The money tests need about 90 to 240 bp in ten bars.

## For the lead: what to run, in this order

```
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
RUN=scripts/nl/tests_crypto_engine2_models/run_models.py
```

| | Command | Time, memory (this laptop) |
|---|---|---|
| 1 | done: stage 2 is frozen (28 December, 07:37) and has run | |
| 2 | `$PY -m pytest tests/test_crypto_engine2_models.py -q` | 2 minutes |
| 3 | `$PY $RUN --stage check` | passed with the final code; every path on tiny markets, 6 to 16 minutes, 1.3 GB |
| 4 | done: `$PY $RUN --stage calibrate --processes 6` | **the noise check, passed** in the second run (state `e50142d952ea`), 2 hours 29 minutes, main process 12.4 GB. To be repeated only if a file of the code state changes |
| 5 | **the next step:** commit, then `cd scripts/nl && $PY -c "from bench import prereg; print(prereg.freeze('crypto_engine2_models', 'HEAD'))"` and commit `frozen.csv` (not `freeze-all`: it would freeze every plan again) | seconds |
| 6 | `$PY $RUN --stage recognition --processes 8` | reads his second round for the networks: estimate 15 to 20 minutes, 4 GB |
| 7 | `$PY $RUN --stage run --processes 8` | forecasts and money, once: estimate 30 to 45 minutes, 4.7 GB for the main process and up to 1 GB for each of the others |

The networks for recognition are on the shelf already (state `98ac6264bf93c6fc`; the first forms lie beside in `fits_not_used`); `--stage fit` makes them again if a file they depend on is changed.

## The viewer (planned, not built)

One page for the owner's machine, like the two before. For each example:

- **Left, the checklist:** name, stage, quality, lines drawn, what is still missing.
- **Right, the network:** its three likeliest names with probabilities, its stage, and which bars moved it (the change when a bar is blanked out).
- **One line in plain words:** "both see a rising wedge", or "**they disagree:** the checklist sees nothing (one line touched once), the network a flag, 71%".
- **Will it be completed, which way:** two bars side by side, the engine's figure and that of geometry, with "no more than the shape gives", "a little more", "clearly more". Shown only for questions whose claim is won.
- **Sorted by disagreement,** because that is where he learns something about both. His click comes first, the two readings after it.

## Open points

1. **Order with stage 2.** Stage 2 was frozen on 28 December at 07:37 and has run; it read his second round before this plan was frozen, against the order planned. The plan says so (Status, and section 9). The developer opened neither the marks nor any result of that run, and was told only that no kind was dropped and that recognition passed. Its code is part of this stage's code state (the named modules, not the whole folder: the new `check/` is not in it): **an edit of one of them voids the noise check here.**
2. **Ruled by the lead on 28 December:** R3 stays on all three changes together, each reported apart; R6 stays, marked as the design agent's addition; more dealt charts, done.
3. **A network taught by the checklist cannot know what the checklist has no name for.** It can only be softer about the same shapes. If R1 fails, the next honest step would be more charts marked by him, not a larger network.
4. **R1 looks lost before it is asked:** 44% against 80% on the development charts. The network was given a fair attempt within this laptop's budget (a diagnosis, eleven variants, 13 dealt draws, about seven hours of the graphics chip in all), and the report should say it that way: it learned what patterns look like, not the exact rules, and his eye goes with the rules.
   R2 (what the checklist overlooks), R5 (earlier) and the noise part of R3 are open questions for it.
5. **R5 favours the checklist's idea of a pattern,** because the breaks it is measured on are the checklist's own.
6. **What a network sees in the bars was tested with one planted effect** (order of volume in the last bars, 20 points). Smaller or stranger ones may escape it. The first form of the network missed even that one; the form that finds it was chosen on made-up data, before any real forecast was fitted.
7. **The forecast network reads the finished recogniser and does not teach it further.** Teaching the picture network anew for every year, seed and comparison would take days. What the bars hold beyond shapes has to come through the small fresh branch for the last 32 bars.
8. **"Neither within 20 bars" is left out** of the two direction questions. That is known only later, so the shares hold for cases that decide. The money tests include all.
9. **His first round may teach the variant "shown half A".** It is described only. If the lead wants it as a claim, that needs a line in the plan before the freeze.
10. Nothing was entered in the knowledge base: there is no result yet (rule A12 asks for the entry with the result).
