# The chart engine, version 2: design

27 December 2026. A design, nothing frozen, nothing run. Basis: [`AUDIT.md`](AUDIT.md). Draft of the plan: [`crypto_engine2_DRAFT.md`](crypto_engine2_DRAFT.md).
*Range* = the coin's usual bar range, as in the audit. "Random charts" = the same bars drawn at random, stretch by stretch.

## In ten lines

1. **Rules propose, a reader's checklist judges, a small model ranks.** The first engine did it the other way round: loose rules made labels, a large network learned them.
2. Patterns are built from swings of several sizes, up to 120 bars long, with lines that forgive a shadow.
3. One break gets one name, the best one. The others are listed as second readings.
4. Every pattern shows its **quality** (0 to 100, from the checklist) and its **stage** ("4 of 6"). "Complete" is said only after a close beyond the line.
5. **No percentage without the one of random charts beside it:** "62%, geometry alone 55%".
6. **Who pushes:** a gauge from -100 to +100 out of true bought and sold volume, read before the break.
7. **Reversal zones** with a strength from 0 to 100, judged against zones put at random places.
8. Three separate questions: is the pattern there; does it foretell anything beyond geometry; does it pay.
9. The second question is put so that geometry scores exactly 50%.
10. The owner's clicks in the viewer become the benchmark of recognition, and are never used for anything about money.

## A. Detection

**Finding.** Swings of 1.5, 2.5, 4 and 6 ranges. Tops and bottoms: the last three or five swings. Lines: least squares through the last two to four swing highs and lows, closes may pass them by a tenth of the width. Flags: the steepest run and what followed.
Lengths from 12 to 120 bars. The search was tried in the audit (`finder.py`); it found 1,025 clean shapes in 600 windows, 29% of which version 1 names the same.

**Judging.** The checklist of the audit's appendix, with a quality score: the mean of how far each necessary condition is met, usual ones (volume) at a third of the weight. Three grades: *clean*, *borderline*, *dropped*. On the half of the audit not used for correction the best quarter by
score was 63% clean and 89% passable, the worst quarter 8% and 33%. Known weak spots, to be mended first: wedges and bases are judged too kindly, head and shoulders too strictly.

**Weights learn from readers only.** Equal weights until the owner has marked at least 300 charts. Then a logistic fit of "clean" on the conditions, tested on marks it has not seen. Never on returns.

**Stages.** Each pattern is a list of steps that must happen in order. The viewer says which is reached and what is missing.

| Pattern | Steps | Forming from |
|---|---|---|
| head and shoulders | move into it, left shoulder, first trough, head, second trough, right shoulder turned, **break of the neckline** | step 5 |
| double, triple | move into it, first low, rally, second low (and once more), **break** | the last low |
| channel, rectangle | two highs and two lows, third touch, four changes of side, **break** | the third touch |
| triangles, wedges | two highs and two lows that converge, third touch, half the way to the tip, **break** | the third touch |
| flag, pennant | straight pole, pause of 5 bars, orderly pause, **break** | 5 bars |
| cup, bowl | rim, fall, floor, back near the rim, handle, **break** | back near the rim |

**Size against noise.** At least 3 ranges high (channels and rectangles 2.5 wide), and the height a random path of that length would give is shown.

**What leaves the library:** "leaves the busiest zone" (nothing a reader marks) and the four neutral bars as patterns of their own. Triple tops, triple bottoms and the tight base stay only if they reach the recognition target.

**What the network is for.** Not for finding. Two questions about a shape the rules have found:

| Question | Asked at | Answer it is trained on |
|---|---|---|
| *Will it complete?* | the forming stages | a close beyond the line within half the pattern's length, the shape still clean |
| *Which way first?* | the last forming stage, and the break | two ranges up or two ranges down from the present close, whichever comes first, within 20 bars |

- **Simple first.** A regression and trees on about 30 figures (stage, conditions, place, width, age, gauge, zones). A network is trained only if it can be shown to beat them on random splits of the *training* years; version 1 did not beat plain numbers on the direction of the break. This also cuts the run from hours to minutes.
- **The figure of geometry.** The same model on random charts, given only the shape (stage, place, width, age). Its answer is the number beside every percentage.
- **No leakage.** Yearly windows that grow, years 2022 to 2024 forecast from what lay before. A gap of 120 bars plus the horizon between training and test. Random charts for a test year are drawn from bars of the years before. Percentages are calibrated on the last 15% of the training window, behind a gap of
  their own. Charts the owner has marked are kept out of the recognition sample.

## B. What is behind the pattern

**What the store holds:** for every 5-minute bar of every spot coin the volume bought and sold by those in a hurry (takers), since 2017; trades above USD 10,000 and 100,000 with their side for a yearly draw of up to 100 coins. No resting orders beyond the depth bands of 2023 and 2024.

### Buyers and sellers: the gauge

Four readings, all up to the bar *before* the break, each against the coin's own past 60 windows of that length. The gauge is their plain mean, scaled to -100 to +100; each is shown on its own too.

| Reading | In words | Formula |
|---|---|---|
| pressure | who was in a hurry while the pattern formed | sum of bought minus sold over all volume since the pattern began |
| divergence | the price makes an equal or lower low, the running sum of bought minus sold a higher one | difference of the two between the last two swings on the same side |
| **absorption** | much one-sided volume that gets nowhere: heavy selling at the lower edge that does not push the price down | bar return minus what its signed volume usually does (fit on the 60 bars before), summed over the bars in the outer quarter |
| last push | who acts in the last quarter of each bar near the edge | as pressure, last quarter of the bars, last five bars |

The first is what version 1 already had, and it did not help. Divergence and absorption are the new information: volume *against* the movement.

### Reversal zones

A zone is one range wide. Sources: at least three separate turns within 250 bars; peaks of volume by price; the highest and lowest point of 250 bars. Strength from 0 to 100: number of turns, how far the price was thrown back, volume traded there, how recent, whether it has served both sides. An
*approach* is counted when the price comes within a quarter range after having been 1.5 ranges away for at least five bars.

### What is known (honest state)

| Topic | Finding | Horizon | How read |
|---|---|---|---|
| order-flow imbalance | explains the price move of the *same* moment; as a forecast it fades within minutes, costs not deducted (Cont, Kukanov, Stoikov 2014; Cont, Cucuringu, Zhang 2023) | seconds to minutes | note 12 |
| daily imbalance, stocks | predicts the next day (Chordia, Subrahmanyam 2004); over a week pressure is undone (Barardehi and others 2022) | a day; a week, opposite sign | note 12 |
| daily order flow, coins | predicted coins in 2020 to 2022 (Anastasopoulos and others 2025); Barucci and others (2023) see an effect at 5 minutes to an hour and none over the day | mixed | note 12; search summary only ([Digital Finance](https://link.springer.com/10.1007/s42521-023-00095-9)) |
| levels | on stocks prices turn at past levels more often than they cross them (Garzarelli and others 2014); stop orders behind levels speed currency trends up for hours (Osler 2002) | minutes to hours | [abstract](https://www.arxiv.org/abs/1110.5197); note 12 |
| head and shoulders | tested on exchange rates against 10,000 random series (Chang, Osler 1995); unprofitable in US shares (Osler 1998) | days | [abstract](https://ideas.repec.org/p/fip/fednsr/4.html), which gives no result; search summary |
| accumulated volume and the side of the break | **note 12 found no study that shows it** | | note 12 |
| divergence, absorption | trading lore; I know of no careful test and did not search for one | | |

**Our own figures.** A break after net buying did no better than one after net selling (-10 bp, p 0.45). The balance improves the forecast of the break by 0.000002. Its value for the engine's picks was 0.8 bp. In `crypto_map` coins that had fallen and were bought gained 12 bp in 24 hours: real, too small to pay.
None of the tests on levels passed. So the odds are against section B; it is worth one clean test because absorption was never tried and because the owner's question is about direction, not money.

## C. What version 2 claims, in three tiers

**The trap.** "Will the range break upward?" is easy if the price stands just under the edge. In version 1 79% of the top tenth broke up, 15% of the bottom tenth, and it earned nothing. So version 2 asks another question: *from here, does the price go two ranges up first, or two down?* Both goals are equally far. On random
charts the answer is 50% wherever the price stands (audit: 50.0% and 50.2%). Whoever beats that knows more than geometry.

| Tier | Claim | Compared with | It is wrong if |
|---|---|---|---|
| **(i) it is there** | R1: of the clean patterns shown, a strict reader accepts at least 70% | version 1: 28% of its types, 20% of its signals | 60 fresh charts a pattern: fewer than 42 accepted, or more than 6 "not a pattern" |
| | R2: it finds at least 60% of the patterns a reader marks on 200 random windows | version 1, against the checklist's own finds: 29% same name, 58% any | below 60% |
| | R3: the stage named is right in 80% of the forming ones | none | below 80% |
| **(ii) it foretells** | F1: after the break of a clean pattern the price goes the pattern's way first, more often than after a plain break without a pattern | plain break: 51.4% on 4 hours, 53.9% daily | no family stands out |
| | F2: at the last forming stage the model names the side better than the coin's own usual share | 50% on random charts | error not lower, or lower on random charts as well |
| | F3: the gauge names the side | the same with bought and sold dealt again among bars of like movement | high and low thirds alike |
| | F4: strong zones turn the price: 1.5 ranges back before 1.5 beyond | the same zones moved to random distances; weak zones | no difference |
| **(iii) it pays** | M1, M2: bought at the break, or at the last forming stage, best grade only, after costs, against the size class | zero, and the plain break | not above zero |

- Tier (ii) counts a claim as **won** from three points of difference on, inside the false-discovery set, with the same sign in four of five years and two of three size classes.
- What could be seen: about 3 points for all clean patterns on 4-hour bars and 6 daily; 6 to 8 for channels alone on 4 hours, 13 daily (from the audit's errors, 80% power, one test). Smaller effects would go unnoticed, and the result will say so.
- **My odds:** R1 for at least ten patterns 65%; R2 60%; any of F1 to F4 20% (F1 for channels 12%, F3 6%, F4 10%); M1 or M2 3%.

**When is the engine useful even if (iii) fails?**

- **Reading aid:** R1 holds for at least ten patterns, R2 and R3 hold, and what it says in percent is right within 5 points in every tenth. Then it finds, draws and grades patterns as a careful assistant would. If tier (ii) fails, the viewer shows *no* direction: only shape, stage, zones and the usual shares.
- **Reading aid with foresight:** one of F1 to F4 is won as well. That is the owner's "a win in itself": the page may then say which side is favoured and by how much. It is still no reason to trade: three points more on a coin toss, at two ranges each way, are worth about 0.12 ranges, on 4-hour bars roughly the 24 to 30 bp a round trip costs. Whether anything is left a bar later is the question of tier (iii).
- **Neither:** R1 fails. Then the engine stays closed.

## D. The viewer

- **The chart** with the pattern drawn whole: both lines over their full length, the neckline, every touch marked, dashed beyond the last bar where the break would be. What is still missing is drawn in grey.
- **The card:** name (and second reading), grade and quality, stage "5 of 7: right shoulder turned, neckline holds", the checklist with ticks and crosses and the figure behind each.
- **Two bars side by side for every percentage,** the engine's and that of geometry, and one plain word: "no more than the shape gives", "a little more", "clearly more".
- **Gauge and zones:** the needle with its four parts; zones with strength and past turns. A click shows what came later, never before.
- **Marks:** three buttons, *real pattern*, *borderline*, *not a pattern*, a box for the reason (the ten faults of the audit) and "I see another pattern here". **The owner marks first; grade, score and percentages appear after the click,** otherwise the page would teach him its own opinion.
- **Where the marks go.** The page is a file on the owner's machine and may not write there. It keeps the marks in the browser and saves them with one button as `marks_<date>.json`; he hands that file back. A small local server that writes by itself is possible, if he prefers it.
- **First session:** 200 charts, of which 60 are repeats or random charts, unannounced. This gives the owner's own steadiness, the agreement with the audit's eye, and whether he can tell real charts from random ones. About ten seconds a chart.
- **What the marks are for:** precision, recall, the weights of the checklist. **Never** for a threshold, a model or a choice in tier (iii).

## E. Work plan

Run times are for this laptop (M1 Max, 32 GB), measured in the audit where marked *, else estimated from it. They are machine time, without the agents' work.

| | Step | Who | Run time |
|---|---|---|---|
| 1 | Rulings on the open points (section F) | owner, lead | |
| 2 | Viewer page with marks on the audit's sample; the owner marks 200 charts | implementation agent; **owner** | seconds; about 35 minutes of his time |
| 3 | Checklist mended for wedges, bases, head and shoulders; agreement with the owner's marks | design agent | seconds* |
| 4 | Finder, stages, one name for a break; tests; look-ahead check with noise after a date | implementation agent | all coins, both bar sizes: 6 minutes* on one core |
| 5 | Gauge, zones, placebo zones | implementation agent | about 10 minutes (volume by price from 5-minute bars) |
| 6 | Simple models, geometry's figure, calibration | implementation agent | minutes |
| 7 | Independent review of the code against the plan | another agent | |
| 8 | Noise check: 40 made-up markets through everything; planted effects of 3 and 6 points | the reviewer | about 5 hours with two processes (estimate) |
| 9 | Freeze: plan, code, settings | lead | |
| 10 | Recognition first: 60 fresh charts a pattern, two readers who do not see the score | owner (20 a pattern) and an agent that wrote nothing here | |
| 11 | The run: tiers (ii) and (iii), records, page | lead | under 1 hour without a network (estimate) |
| 12 | Recomputation with own code; knowledge base | another agent | about 1 hour |

**Not blind.** The years 2020 to 2024 were read by version 1, by the two other crypto tests and by this audit, which has looked at what followed clean patterns. So F1 is a repetition on known years, F2 to F4 are new questions on known years, and tier (iii) can open nothing but the owner's decision on one read. **2025 and 2026 stay locked.**

## F. To be decided

1. **May the line go on?** The frozen plan of version 1 (section 7) says for its outcome: the line rests "until there is a new *kind* of information, not a new network". Rule A13 allows a second version when the owner asks for it, and he has. The new information would be readers' marks and volume against the movement. The lead should write that down before anything is built.
2. **One change at a time (A13).** The one change is what counts as a pattern. Gauge and zones ask new questions. *Proposed:* one plan, two families counted apart. The strict reading would be two plans.
3. **Where to stop.** *Proposed:* if R1 fails for more than half of the patterns, tiers (ii) and (iii) are not run.
4. **The owner's 200 marks before the build?** *Proposed:* yes. The whole benchmark rests on one artificial eye so far.
5. **The money tier at all?** *Proposed:* keep it small (four tests), so that nobody has to guess later.
