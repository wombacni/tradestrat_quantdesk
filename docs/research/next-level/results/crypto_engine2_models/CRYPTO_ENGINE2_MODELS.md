# A second, fair attempt for neural networks: the network does not see like the owner, and no model foretells more than the shape

28 December 2026. Exploratory, no tier. Fifteen tests of forecasts and money and five of recognition, all fixed before the run. Spot coins of the Binance archive, dead ones included, 4-hour bars (recognition also daily bars), 2020 to 2024. Nothing after 31 December 2024 was read.
Plan with every definition: `../../prereg/crypto_engine2_models.md`, frozen at commit `cc2f612`. The run's own files: `result.json`, `tests.csv`, `recognition.json`, `chosen.json`, `fits.csv`, `reliability.csv`, `books.csv`. The second look: `recheck/`. How the networks were built and both noise checks: `../../../lines/crypto/engine2/MODELS_READY.md`. The sister test without models: `../crypto_engine2/CRYPTO_ENGINE2.md`.
"Points" are percentage points, "bp" is 0.01%, brackets hold one standard error or, where two figures stand in them, the 95% range. The "checklist" is the rule engine of the second version.

## The answer

**The network leaves the naming of patterns to the checklist, and no percentage is shown.** None of the 15 tests of forecasts and money is in the false-discovery set.

1. **Does a network see patterns as the owner does, better than the checklist? No.** On 220 charts of his second round it agrees with him in 45%, the checklist in 83%. It would have had to be five points better and is 38 worse.
2. **Does it find what the checklist overlooks? Not shown.** It tells his "real" from his "none" in 68% of pairs. A plain regression does the same in 69%.
3. **Does it speak earlier? By the plan's measure yes, and so do the simple models, by more.** It names 62% of the breaks five bars ahead, the checklist 56%, regression 63%, trees 67%.
   **A second look takes most of the meaning out of it:** the models also name the family more often where *nothing* follows. Set to be as quiet there as the checklist, none of them is earlier (network -2.4 points, trees -2.3).
4. **Can a model say whether a pattern will be completed? Only what its shape says.** All three beat the usual share clearly, and none beats what the same kind of model says from the shape alone. Made-up markets in which nothing leads to anything give gains of the same size.
5. **Can a model say which way the price goes, before or after the break? Not shown.** None of the six even beats the usual share.
6. **Does it pay? No.** The three purchases made -43, 0 and +55 bp each after costs; none is told from chance.

**"Not shown" is not "not there".** The plan could see large effects only (table below). What is settled is that this network does not reach the checklist (R1).

## What the six claims about recognition say

| | The claim in plain words | Asked | Found | |
|---|---|---|---|---|
| **R1** | the network agrees with the owner's eye more often than the checklist does | at least 5 points more | **-37.7** (-44 to -31); alone right on 3 charts, the checklist alone on 86; p 1 | **lost** |
| **R2** | where the checklist is silent, the network gives his real patterns a higher chance than his empty charts | 60% of pairs, *and* above regression and trees | 68.3%, p 0.013; regression 68.5%, trees 57.0% | in the set, **not won** |
| **R3** | its answer changes less when the chart changes a little: noise, one bar earlier, bars twice as long | never worse, 5 points better on average | noise 87 against 84%, one bar earlier **85 against 89%**, longer bars 43 against 38%; p 0.96 | **lost** |
| **R4** | it does not see more patterns in chance than the checklist | at most as many, on both sorts | random walks 31 against 34% of bars, dealt charts 25 against 32% | holds (known before the freeze) |
| **R5** | the network names more of the coming breaks at least five bars ahead, its early calls being right as often | 5 points more, precision at most 2 lower | **+6.1** (4.4 to 7.7), precision +0.4; p 0.0005 | **won** |
| **R6** | the same for boosted trees on the checklist's own figures, no network | as R5 | **+10.7** (9.6 to 11.9), precision +0.4; p 0.0005 | **won** |

"The network recognises better" may be said only if R1 is won and R4 holds. **It may not be said.** R6 was added by the design agent, because simple models had done this on the training years; it says nothing for networks.

**R1 in detail.** The network is silent on 80 of his 153 patterns and gives 33 another name. Without any limit on how often it may speak it does no better (44%). It is good at empty charts (88%) and flags (64%), poor at bowls (1 of 16), channels (2 of 17), heads and shoulders (2 of 16) and triple tops (0 of 8). Shown the marks of half A of his first round it reaches 49%. On half B of that round it has 47%, the checklist 72%.

**The benchmark leaned towards the checklist.** This does not save R1, but it belongs beside the 38 points:

| Charts came from | Judged | Checklist right | Network right | "Nothing" every time |
|---|---|---|---|---|
| the checklist's own calls | 112 | 106 | 31 | 1 |
| patterns it saw forming | 17 | 14 | 10 | 2 |
| signals of the first engine that the audit rejected | 33 | 6 | 7 | 8 |
| windows in which nothing is called | 58 | 56 | 51 | 56 |
| *all but the first line* | 108 | 76 | 68 | 66 |

- **Half of the charts are there because the checklist called them.** None was chosen because the network did. And he saw the engine's name and lines before he answered; he wrote a name himself on 9 of the 220. So 83% is partly "he let the suggestion stand".
- On the other 108 charts the gap is 7 points, still for the checklist (alone right on 11, the network on 3). There the network is hardly better than saying "nothing" every time.
- So: it is clear that the network does not find the patterns he accepts. *By how much* it is worse on charts nobody has labelled first, this round cannot say.

## What R5 and R6 mean, and what they do not

**What was measured.** 4,642 breaks on coins and years nobody learned from (odd coins, 2022 to 2024). "Named early": the family was called at some bar 60 to 5 bars before. "Right": a first call is followed by such a break within 40 bars.

| | Named early | First calls that come true | Named where no such break is near | Named early, if as quiet there as the checklist |
|---|---|---|---|---|
| checklist | 55.8% | 20.3% | 19.7% | 55.8% |
| **network (R5)** | **61.9%** | 20.7% | 26.4% | 53.4% (-2.4, error 0.9) |
| regression | 63.2% | 19.8% | 30.1% | 49.1% (-6.7, 0.8) |
| **trees (R6)** | **66.5%** | 20.7% | 29.8% | 53.5% (-2.3, 0.7) |

The first two columns are the plan's. The last two were made after the result, for this page: five random bars for every break, in the same stretch of the same coin, with no break of that family within 60 bars.

- **They win by the letter of the plan,** and the recomputation gives the same figures. The gain holds in each of the three years (network 9, 5, 4 points; trees 11, 10, 11).
- **It is hardly a sharper eye.** The models know which families break often and name those more readily, everywhere. Their lead before a break (6.1, 7.4, 10.7 points) is about as large as their lead where nothing comes (6.6, 10.4, 10.0). The rule "right as often" was to stop that; it counts first calls and does not catch it.
- **It is agreement with the checklist's own later calls.** Every break counted is one the checklist confirms, and the models were taught exactly that: what will it call complete within 20 bars. The checklist was never asked for the future; its present word was used. In 99% to 100% of the breaks only the models named, the checklist already had such a shape on its table, nearly always at least borderline.
- **Four of five early calls come to nothing,** for all of them.
- **It speaks for simple models, not for networks.** The network is 4.6 points (0.7) behind the trees and behind regression as well.
- A break says nothing about money. That is the next part.

## The nine forecasts

Each model against five simpler answers. The figure is log loss saved per event; 0.0018 is what a hit share of 53 instead of 50 is worth, and the smallest that could win. The largest of the five p counts.

| | Events | Over the usual share | Over the shape (chance charts) | Over the shape (real patterns) | Over the impulse alone | Over shape and impulse | p that counts |
|---|---|---|---|---|---|---|---|
| **complete**, regression | 6,128 | **+0.0211** | -0.0047 | -0.0024 | +0.0163 | -0.0006 | 0.99 |
| complete, trees | | **+0.0215** | -0.0038 | -0.0013 | +0.0252 | +0.0005 | 0.94 |
| complete, network | | **+0.0304** | -0.0043 | -0.0010 | +0.0381 | +0.0004 | 0.96 |
| **way**, regression | 9,791 | -0.0016 | -0.0025 | -0.0017 | +0.0004 | -0.0018 | 0.93 |
| way, trees | | -0.0052 | -0.0064 | -0.0041 | -0.0044 | -0.0044 | 1.00 |
| way, network | | -0.0033 | -0.0040 | -0.0027 | -0.0039 | -0.0026 | 0.98 |
| **goes_on**, regression | 6,251 | -0.0014 | -0.0007 | +0.0016 | +0.0042 | +0.0032 | 0.74 |
| goes_on, trees | | -0.0019 | -0.0008 | +0.0020 | +0.0037 | +0.0034 | 0.86 |
| goes_on, network | | -0.0015 | -0.0004 | +0.0008 | +0.0012 | +0.0012 | 0.71 |

*complete*: a forming pattern breaks, still clean, within half its length (22% do). *way*: which way first, two usual ranges, once only the break is missing. *goes_on*: the same after the break.

**"Better than the usual share, not better than the shape" is what the noise check foretold.** In its 20 made-up markets nothing leads to anything:

| *complete* | Over the usual share: made-up / real | Over the shape: made-up / real |
|---|---|---|
| regression | +0.0217 / +0.0211 | -0.0018 / -0.0047 |
| trees | +0.0241 / +0.0215 | -0.0006 / -0.0038 |
| network | +0.0321 / +0.0304 | -0.0018 / -0.0043 |
| network over regression, over trees | +0.0104, +0.0080 / +0.0093, +0.0089 | beyond its own shape: -0.0003, -0.0007 / +0.0014, +0.0004 |

- **Real coins give what charts without meaning give.** A shape close to its line crosses it; that is all the models know. The surest tenth is right in 62% to 68%, the shape alone expects 61% to 68%.
- **The network reads that geometry better than 45 figures tell it** (p 0.0005 and 0.0016), exactly as on made-up markets. This is why the plan asks for a gain beyond its own shape as well: 0.0004, p 0.40. The three leads are not shown (p 0.40, 0.91, 0.88).
- **Some *goes_on* gaps look good one by one** (over shape and impulse p 0.01 to 0.14). They are gaps to answers that are worse than the usual share. Against the usual share nothing is left.
- By the rule "a network is kept only where it beats regression and trees by more than chance", none is kept. Nor is a simple model: none of their claims is won.

## The three purchases

Long only, held ten bars, after 10 bp a side and the spread.

| | Bought | Cases | After costs | Over the patterns the model leaves, before costs | Over what shape and impulse alone would buy | p that counts |
|---|---|---|---|---|---|---|
| **P1** | last stage before the break, surest of a rise | 518 | **-43 bp** | -39 | -64 | 0.97 |
| **P2** | upward break, surest that it goes on | 257 | **0 bp** | -1 | -51 | 0.92 |
| **P3** | while forming, surest of an upward completion | 269 | **+55 bp** | +65 | +34 | 0.23 |

P3 is the friendliest figure of the run: positive in two of three years and all three size classes. After costs alone its p is 0.08 to 0.10, and against what the shape alone would buy 0.20 to 0.23. With 15 tests the first place needs 0.007. That is no hint to build on. No book was built.

## What the tests could see

| | Effect found in 80% of cases, before the run | From the run's own errors (my arithmetic) | Plausible |
|---|---|---|---|
| direction, six claims | a hit share of 55 to 57 of 100 | 55 to 57 | 51 to 53 |
| *complete*, beyond the shape | 7 to 10 points either way | about 5 | 3 to 5 |
| P1 / P2 / P3 | 90 to 130 / 150 to 240 / 150 to 240 bp | about 135 / 205 / 155 | 50 |
| R1 | 8 to 9 points | | |

**What a reader may conclude**
- The checklist sees patterns more like the owner than this network does. By much on the charts it called, by some on the rest.
- What these models say about completion is geometry. The best of them is at most 0.001 better than the shape (upper end of the 95% range).
- No *large* foreknowledge of the direction was found. The noise check had shown that this network finds an effect in the order of the last bars if it is 20 points strong.

**What a reader may not conclude**
- That patterns carry no information. A hit share of 52 would have gone unnoticed.
- That neural networks cannot read charts. This one, taught by this checklist, on this data, did not reach its teacher.
- That R5 or R6 is worth money, or that a named pattern will probably come.

## Was it fair to the network?

**Yes for a laptop, with two reservations.** The plan's promises were kept: the first forms were diagnosed and dropped, eleven variants tried, and the final network learned from 617,227 windows (13 dealt draws beside the real bars) in five passes with two seeds. In the forecasts it had five seeds and the same 45 figures as its rivals plus the bars. All 108 fits of the run were made; none fell back to a constant.

- **Its teacher is the checklist.** A pupil who hears only the checklist can hardly come nearer to the owner than the checklist. It never saw a mark, while the checklist's rules had been changed on half A of the owner's first round. The test asks "does the pupil surpass the teacher", which is a hard way to show that a network can see.
- **The charts of R1 were the checklist's** (above). A round for a fair race would deal the calls of both and show him no name first.
- It was still improving a little in its last pass (held-back loss 2.084 to 2.078). More of the same would not close 38 points.
- The forecast network reads the finished recogniser and does not teach it further. An effect that shows only in long stretches of bars could be missed.

## Computed again with own code

Own code (`scripts/nl/tests_crypto_engine2_models/recheck/`) for log losses, means, errors and p, the drawing of months and coins, what his marks mean, who speaks at which limit, the paired test, the pairs of R2, first calls, breaks named early, the outcomes of *way* and *goes_on* and the usual share.
**Reused:** the stored forecasts and events; the finished networks, simple models and their limits (used, not trained); the checklist's word on the unseen coins; the stage's gated reader of the marks.

| | Run | Own | |
|---|---|---|---|
| R1 agreement, network / checklist | 0.4500 / 0.8273 | 0.4500 / 0.8273 | 99 and 182 of 220; discordant 3 and 86, p 1.0 both |
| R1, regression / trees | 0.8000 / 0.7909 | 0.8000 / 0.7909 | |
| R2, network / regression / trees | 0.6834 / 0.6855 / 0.5697 | the same | own p for the network 0.012 (0.0125); its 95% range 53% to 82%; less regression -0.2 points (-20 to +19) |
| R5 / R6, more named early | +6.118 / +10.707 points | the same | p 0.00005 (the run draws 2,000 times and cannot go below 0.0005) |
| R5 / R6, first calls and their precision | 14,843, 0.2070 / 19,144, 0.2070 | the same | |
| *complete* over the usual share, three models | +0.02106, +0.02150, +0.03040 | the same | p 0.00005 by months, below 0.000001 by Student's t |
| *complete* over the shape, three models | -0.00471, -0.00383, -0.00434 | the same | p 0.99, 0.95, 0.96 |
| *way*, network over the usual share | -0.00325 | -0.00325 | p 0.94 both |
| all 57 gaps of the nine claims and three leads | | equal to 1e-17 | p within 0.016 |
| outcomes of *way* and *goes_on* | | 24,682 of 24,682 the same | 105 more are decided here; the run leaves them out, because the stretch ends within 20 bars |
| usual share, nine years and questions | | equal | |

So gaps agree beyond the fifth digit, counts exactly, p within 0.02. Drawing coins instead of months changes no verdict.
**What this proves:** the arithmetic is right. A fault in the detector, in the bars or in the trained networks would be in both. **Not recomputed:** R3, R4, the three purchases, the outcome of *complete* (it needs the detector), the fits and the made-up markets.

## What is not blind

- **2022 to 2024 had been read** by the first engine, two other tests, the audit, the description of 27 December and stage 2 that same morning. On them a claim can be lost and not confirmed. For R5 and R6 the coins and years were new to the *models*; the claim R6 was written because it had shown on the training years.
- **The owner's second round was read before this plan was frozen,** against the order planned. Stage 2 read it for the checklist at 07:37; this plan was frozen at 15:27. The files show what could have been touched:
  - The final networks began to learn at 07:40, three minutes after that read, on charts whose making had begun before it. No mark enters their training. Their code reads the round in one place, which refuses without the frozen plan.
  - One setting changed later that morning (08:59): the limits also had to hold on random walks. With the limits from before, the network agrees with him on the same 99 charts.
  - R1 and R2 are the only claims that use his marks. R1 misses its bar by 43 points; no choice of threshold matters. R2 fails against regression, not at a limit. R3 to R6, the forecasts and the money use no mark.
  - **What cannot be checked:** plan, code and settings were first committed at the freeze. That no wording was touched in between rests on the makers' word.
- His second round is now used up for both the checklist and these networks. 2025 and 2026 are unopened.

## What follows, by the plan (section 8, fixed before the run)

| Outcome | What the plan says |
|---|---|
| R1 not won | the network's reading does **not** stand beside the checklist's. The checklist stays |
| **R6 won** | the viewer's "may become" comes from the trees on the checklist's figures, with their probability |
| **R5 won, R1 and R2 not** | the network may be a second look, "may become". **It names nothing by itself** |
| no forecast claim, no lead won | **no percentage at all; the line of learned models on these years rests** |
| no money test passes | no book, no read of 2025 and 2026 |
| always | no percentage without its figure of geometry; not that a pattern raises the chance of a gain. No setting is tuned on a result, **and a third attempt for networks on these years is not planned** |

**Two points need the lead's ruling:**
**Ruled by the lead on 28 December 2026:** (1) no percentage is shown: the stricter of the two lines of the plan holds; (2) "may become" is not built for now. The owner may ask for it; it would then come from the trees alone, without a number, with the words "four of five do not come".

1. **The plan contradicts itself on one number.** R6 gives "may become" the trees' probability; "nothing won" allows no percentage at all, and none may stand without its figure of geometry, which these trees do not have. Until it is ruled: no number. The line "The outcome" in `result.json` speaks only of a percentage *of a direction*; the plan is wider.
2. **Whether "may become" is worth building.** The plan permits it. This page's advice: if it is built, from the trees alone, with the words "four of five do not come". The network adds nothing there that the trees do not do better.

## Flaws of plan and run

1. R5 and R6 have no chance level. Equal precision of first calls was meant to do that job and does not.
2. R1 was judged on charts dealt by one of the two rivals, with its name on them.
3. R4 was known before the freeze, and the limits are set so that it nearly must hold.
4. Two rows of "what follows" disagree (above).
5. The status line of the frozen plan still says "Not frozen".
6. The cuts by origin, the chance level and the quieter limits were made after the result. They can weaken a claim and not make one, and are no trials of the register, which holds the 20 tests.
7. One owner, one exchange, one factor behind nearly all coins, 36 months.

## Kurzfassung für den Eigentümer

**Deine Frage:** *"Glaubst du nicht, dass das neuronale Netz nur schlecht war, weil es der erste Lauf war und die Beschreibungen ungenau waren? Sollten wir ihm nicht noch einen Versuch geben?"*

**Dein Einwand war zur Hälfte richtig, und ein zweiter Versuch war deshalb fair. Er hat das Ergebnis aber nicht gedreht.** Das erste Netz hatte wirklich aus schlechten Beispielen gelernt. Mit strengen Regeln, viel mehr Charts und einer besseren Bauart hat das neue deutlich mehr gelernt. Aber es sieht Muster immer noch viel seltener so wie du als die feste Checkliste. Und beim Vorhersagen lag es nicht am ersten Lauf: Kein Modell, ob einfach oder Netz, weiß mehr, als die Form des Charts ohnehin verrät.

| Frage | Ergebnis | Antwort |
|---|---|---|
| Sieht das Netz Muster so wie du, besser als die Checkliste? | gleiche Antwort wie du auf 45 von 100 Charts, die Checkliste auf 83 | **nein** |
| Findet es, was die Checkliste übersieht? | ein wenig, aber eine einfache Rechnung kann das genauso gut | nicht gezeigt |
| Erkennt es Muster früher? | nennt 62 von 100 Ausbrüchen fünf Kerzen vorher, die Checkliste 56, ein einfaches Modell 67 | auf dem Papier ja, siehe unten |
| Sagt ein Modell, ob ein Muster fertig wird? | ja, aber nur so gut, wie es die Form allein schon sagt; auf erfundenen Kursen kommt dasselbe heraus | nichts Neues |
| Sagt ein Modell, wohin der Kurs geht? | nicht besser als der übliche Anteil | nicht gezeigt |
| Lohnt sich der Kauf nach den sichersten Vorhersagen? | -0,43 %, 0,00 % und +0,55 % je Kauf nach Kosten, alles im Bereich des Zufalls | nicht gezeigt |

- **"Früher erkannt" klingt besser, als es ist.** Die Modelle nennen häufige Muster einfach öfter, auch dort, wo nichts kommt. Stellt man sie so zurückhaltend ein wie die Checkliste, ist der Vorsprung weg. Und von fünf frühen Meldungen kommen vier nicht. Das einfache Modell ist hier außerdem besser als das Netz.
- **War der Vergleich fair?** Für einen Laptop ja. Zwei Einschränkungen: Das Netz hat nur von der Checkliste gelernt, nie von dir. Und die Hälfte der Charts, die du beurteilt hast, stammte von der Checkliste, mit ihrem Namen schon daran. Der Abstand ist deshalb wohl kleiner als 38 Punkte, aber auch auf den übrigen Charts lag die Checkliste vorn.
- **"Nicht gezeigt" heißt nicht "gibt es nicht".** Kleine Effekte, etwa 52 statt 50 Treffer von 100, konnte dieser Test nicht sehen. Große hätte er wahrscheinlich gefunden.
- **Was daraus folgt:** Die Checkliste bleibt. Das Netz benennt nichts. Es gibt keine Prozentzahl. Erlaubt wäre nach dem Plan ein Hinweis "könnte ein ... werden", und zwar aus dem einfachen Modell. Einen dritten Versuch mit Netzen auf diesen Jahren sieht der Plan nicht vor. Wenn du es je noch einmal wissen willst, dann nicht mit einem größeren Netz, sondern mit deutlich mehr Charts, die du selbst benennst, ohne vorher einen Vorschlag zu sehen. Die Jahre 2025 und 2026 bleiben ungeöffnet.
