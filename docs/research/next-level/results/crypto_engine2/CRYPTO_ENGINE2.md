# The second chart engine: it sees what the owner sees, and it cannot say where the price goes

28 December 2026. Exploratory, no tier. Nine tests, all fixed before the run. Spot coins of the Binance archive, dead ones included, 4-hour bars, 2020 to 2024. Nothing after 31 December 2024 was read.
Plan with every definition: `../../prereg/crypto_engine2.md`, frozen at commit `3381c40`. The run's own files: `result.json`, `tests.csv`, `described.csv`, `counts.json`, `recognition.json`, `books.csv`. The second look: `recheck/`.
"Points" are percentage points, "bp" is 0.01%, figures in brackets are one standard error. *u* is the usual range of one bar of the coin.

## The answer

**Outcome by the plan: a reading aid without a direction.** The engine recognises patterns as the owner does. None of six claims about where the price goes is shown, and none of three trades pays.

1. **Does it show what the owner accepts? Yes.** 106 of 114 calls carry the right name in his eyes (93%, interval 87% to 96%); 86 were needed. One of 114 is no pattern to him. All ten kinds stay.
2. **Does a pattern go on after a strong, loud impulse (his claim)? Not shown.** 2.8 points (1.8) more often than after the same impulse and a pause without a pattern, p 0.15 over the three comparisons.
3. **Does it after a fall (his example)? Not shown, and the nearest thing to a find.** 10.7 points over the pauses, but only 4.9 (2.7) over the same detector on shuffled bars. That comparison counts: p 0.037, where 0.011 was needed.
   **It holds no new information:** the same 1,039 cases had been looked at before the plan was written.
4. **His model case, the symmetrical triangle after a fall, could not be tested.** 95 cases, 100 are the floor.
5. **Do strong zones turn the price? No, the figure points the other way.** They hold 2.3 points (0.6) *less* often than levels at random places. This test had the power to see a gain of 3.
6. **Does the buyers' pressure tell the side? Not shown.** -0.7 points (1.2) between the top and the bottom third.
7. **Does it pay? No.** Buying the break after a loud rise: +16 bp after costs (39), p 0.34. The two other trades lose more than 40 bp each.

**"Not shown" is not "not there".** Before the run only the test of the zones was judged able to see an effect of plausible size. For the direction the plan can rule out large effects, no small ones.

## Recognition

The owner marked 114 calls of the engine on charts he had not seen, among 240 with other charts. The bars were set before his file was opened by the run.

| | Asked | Found | |
|---|---|---|---|
| **R1** right name, of 114 | at least 86 | **106** | passes |
| R1 "not a pattern" | at most 12 | 1 | passes |
| **R3** new sorts (long flags, breaks against the books), of 12 | 8 | 10 | stay |
| **R4** the same mark on charts shown twice, of 12 | 9 | 11 | he is steady |

| R2, by kind | Right | Needed | | Right | Needed |
|---|---|---|---|---|---|
| head and shoulders | 12 of 12 | 8 | wedges | 12 of 12 | 8 |
| double tops and bottoms | 11 of 12 | 8 | channels | 12 of 12 | 8 |
| triple tops and bottoms | 6 of 6 | 4 | rectangle | **4 of 6** | 4 |
| ascending, descending triangle | 10 of 12 | 8 | flags | 11 of 12 | 8 |
| symmetrical triangle | 6 of 6 | 4 | cup, rounding bottom | 12 of 12 | 8 |

- **The rectangle stays by the narrowest margin** and on six charts only. A kind that is right half of the time would pass that bar in a third of cases.
- In round one he agreed with the name in 79%. The rules were changed after it, and this is the first count on fresh charts since.
- One reader, and the rules were set on his own first marks. It says the engine sees like him, not that a second reader would agree.

## The nine tests

| | Claim | Cases | Estimate | p that counts | Verdict |
|---|---|---|---|---|---|
| **D1** | a continuation pattern goes on after a strong, loud impulse | 2,687 | +2.8 points (1.8) over the pauses | 0.15 | not shown |
| **D2** | the same after a fall | 1,039 | +10.7 (3.1) over the pauses | 0.037 | not shown |
| **D3** | the same for symmetrical triangles | 253 | +2.8 (3.3) over the pauses | 1 (note) | not shown |
| **D4** | symmetrical triangles after a fall | 95 | +11.8 (5.4, own) over the pauses | 1 | too few cases |
| **Z** | strong zones hold | 20,973 | **-2.3** (0.6) against random levels | 1.00 | not shown |
| **P** | the gauge tells the side | 16,765 | -0.7 (1.2) top less bottom third | 0.74 | not shown |
| **M1** | bought at the upward break after a strong, loud rise | 972 | +16 bp (39) after costs | 0.34 | not shown |
| **M2** | bought at an upward break the books expect, gauge above zero | 1,730 | -42 bp (19) after costs | 0.98 | not shown |
| **M4** | bought when the price comes down to a strong zone | 9,772 | -44 bp (10) after costs | 1.00 | not shown |

None is in the false-discovery set at 10%: with nine tests the smallest p has to be 0.011 or less. No book was built. `tests.csv` writes "open" where the plan says "not shown".
*Note on D3:* on the shuffled bars there are fewer than 100 such triangles, so one of its three comparisons could not be read. By the plan that is p = 1. D3 could not have passed, whatever the other two said.

**The three comparisons of the direction tests**, in points (error)

| | Over the coin's usual share | Over shuffled bars | Over pauses without a pattern | Years, of 5 | Size classes, of 3 |
|---|---|---|---|---|---|
| D1 | +1.3 (1.3) | +2.6 (1.6) | +2.8 (1.8) | 3 | 3 |
| **D2** | **+5.8** (2.2) | **+4.9** (2.7) | **+10.7** (3.1) | 5 | 3 |
| after a *rise* (described) | -0.6 (1.6) | +2.2 (2.0) | -0.6 (1.9) | | |
| D3 | -1.0 (2.7) | -1.4 | +2.8 (3.3) | 3 | 3 |
| D4 | +5.3 | +4.9 | +11.8 | 4 | 3 |

**The trades**, bp a trade over ten bars, against the other coins of the size class

| | Before costs | Costs | After costs | Over the comparison, before costs |
|---|---|---|---|---|
| M1 | +43 | 27 | **+16** | +39 (40) over plain breaks |
| M2 | -16 | 26 | **-42** | -19 (21) over plain breaks |
| M4 | -18 | 26 | **-44** | -15 (13) over random levels |

M1 is above zero in three of five years and rests on one: without its best year 5 bp are left. It had been seen before the plan as well (+18 after costs).

**By kind of pattern** (after a strong, loud impulse, up and down together; described, no verdict)

| | Cases | Over usual | Over shuffled bars | Over pauses |
|---|---|---|---|---|
| wedge | 353 | +5.4 (2.8) | +10.2 (4.4) | not made |
| rectangle | 200 | +6.0 (3.5) | +5.2 (4.8) | +6.0 (3.5) |
| channel | 364 | +1.8 (2.9) | +6.5 (3.6) | not made |
| flag | 1,866 | +1.6 (1.5) | +3.6 (2.0) | +3.8 (2.2) |
| other triangles | 368 | +0.3 (2.5) | +0.8 (3.8) | +1.1 (2.9) |
| symmetrical triangle | 253 | -1.0 (2.7) | -1.4 | +2.8 (3.3) |

One of these figures lies beyond twice its error (wedges over shuffled bars). Among so many that is what luck gives.

## Computed again with own code

Own code (`scripts/nl/tests_crypto_engine2/check/`) for the usual range, what the price did first, the coin's usual share, whether a level held, the choice of cases, the nearest pauses and the line, weights, estimates and p.
**Reused:** the bars with eligibility, weeks and classes; the list of cases, pauses and zones the detector found; the shuffling of the bars.

| | Run | Own | Cases, run / own | p, run | Own p: single weeks / runs of four weeks / weeks flipped |
|---|---|---|---|---|---|
| D1 over usual | +1.290 | +1.290 | 2,687 / 2,687 | 0.153 | 0.165 / 0.151 / 0.164 |
| D1 over shuffled | +2.623 | +2.623 | | 0.048 | 0.061 / 0.047 / 0.062 |
| D1 over pauses | +2.825 | +2.825 | | 0.058 | 0.064 / 0.058 / 0.069 |
| D2 over usual | +5.839 | +5.839 | 1,039 / 1,039 | 0.003 | 0.009 / 0.003 / 0.012 |
| **D2 over shuffled** | +4.873 | +4.873 | | **0.037** | **0.052 / 0.036 / 0.054** |
| D2 over pauses | +10.679 | +10.679 | | 0.0005 | 0.0005 / 0.0001 / 0.0009 |
| D4 over pauses | +11.841 | +11.841 | 95 / 95 | 1 (floor) | 0.016 / 0.021 / 0.015 |
| Z against random levels | -2.330 | -2.330 | 20,973 / 20,973 | 1.000 | 1.000 / 1.000 / 1.000 |

- **All estimates agree to the last digit** (differences below 0.0000001 points), so do all case counts, every outcome of the 72,829 patterns, pauses and shuffled cases, and all 84,354 touches of a level.
- **What this proves:** the arithmetic is right. I had read the run's code and repeated its choices where the plan leaves them open (scaling, clipping, the fitted line). A fault in the detector or in the bars would be in both.
- One wording differs: the plan says "of that coin and year", the code takes each unbroken stretch of a coin apart. By coin and year D2 over usual is 5.90 instead of 5.84. It changes nothing.
- D4's p looks small on one comparison. Over shuffled bars, where there are only 36 cases, it is 0.30.
- **Not recomputed:** D3, P, the trades, the detector's own work, the second marks.

## D2, the nearest thing to a find

**Why it is not in the set.** The largest of three p counts, and that is the one against shuffled bars: 0.037. The first place in a set of nine needs 0.011. Its other conditions are met (three points over each comparison, five of five years, three classes, without the busiest weeks).
More shuffling would not have saved it: with no error at all on the shuffled side p would still be about 0.013 to 0.025 (my estimate).

**How much of it is new? Nothing.** All 1,039 cases are in the table of 27 December (`CONTEXT.md`), with the same outcomes: 56.0% went on, then and now. The gap rose from 9.2 to 10.7 points only because the pauses beside them were chosen anew. The plan says it in advance: "A win repeats this and proves nothing."

**What the 10.7 points are made of:**

| Share that goes on in the direction of the fall (weeks capped at ten cases) | |
|---|---|
| after the pattern | 59.0% |
| all bars of the same coins and years | 53.1% |
| after the pauses without a pattern | 48.5% |

So 5.8 points are patterns doing better than usual, and nearly as much, 4.6, is the *pauses* doing worse than usual. The headline figure is the flattering one of the three.

**Is it carried by a few cases?**

| Cut (own figures, points) | Cases | Over usual | Over shuffled | Over pauses |
|---|---|---|---|---|
| all | 1,039 | +5.8 (2.5) | +4.9 (3.0) | +10.7 (3.3) |
| without the three busiest weeks | 730 | +6.2 | +5.2 | +10.6 |
| **flags alone** | 750 | +6.5 (3.1) | +6.1 (3.5) | +12.7 (4.1) |
| **without flags** | 289 | **+0.9** (3.7) | **-0.8** (4.8) | +6.3 (4.1) |
| ascending, descending triangle | 134 | -2.4 (5.1) | -2.7 (6.9) | +4.5 (5.5) |
| rectangle | 60 | +9.0 (7.0) | +5.4 (8.4) | +10.5 (8.0) |
| symmetrical triangle | 95 | +5.3 (4.5) | +4.9 (9.5) | +11.8 (5.4) |
| large / middle / small coins | 212 / 326 / 501 | +6.2 / +3.0 / +5.1 | +6.6 / +1.7 / +4.3 | +15.2 / +10.8 / +9.3 |
| 2020 / 2021 / 2022 | 54 / 187 / 374 | +6.4 / +7.2 / +7.6 | +3.7 / +6.3 / +3.5 | +27.3 / +3.3 / +18.9 |
| 2023 / 2024 | 113 / 311 | +3.0 / +4.2 | +2.0 / +5.4 | +1.9 / +6.5 |

- **Not by the three busiest weeks.** They hold 30% of the cases but, capped at ten each, 6% of the weight. Two of them (April 2024, May 2022) speak *against* the claim.
- **Not by one size class.** The middle coins show least.
- **By flags, mostly.** Three of four cases are bear flags. Without them nothing is left over the usual share or over shuffled bars. The owner's example was a triangle; triangles other than the symmetrical one show nothing. This cut was made after the result was seen.
- **Partly by the market.** Coins fall together. Against all coins of the *same week* 4.1 points are left (2.2). That comparison knows how the week ended, so it is a doubt and no test.
- **The mirror image still fails.** After a strong, loud *rise* nothing goes on (-0.6 over the pauses). A rule "patterns continue the impulse" would need both.

**In a sentence:** a hint that was there before, with the sign steady over the years, too weak against chance, found mostly in bear flags, on years that cannot confirm it.

## Zones that break more often than random levels

In plain numbers: a strong zone turned the price in 61.1% of cases, a random level in 63.4%. Both lie above 50% because the count begins when the price is a quarter of a range short of the level.

**Is it steady? Yes.** Error in brackets, own figures:

| Year | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| zones less random levels | -1.3 (2.5) | -2.9 (1.1) | -3.0 (1.1) | -2.4 (1.0) | -2.3 (0.9) |

Large coins -4.4 (1.1), middle -1.7 (0.9), small -2.8 (1.0). Levels above the price -2.0, below it -2.1. The strongest third of the zones -3.3, the weakest -2.1: no sign that a "stronger" zone holds better.

**Is it the way random levels are placed?** Not the whole of it, as far as these checks reach:

| Check | Zones less levels |
|---|---|
| as run | -2.3 (0.6) |
| random levels weighed to the same distance | -2.3 (0.6) |
| only levels inside the range of the last 250 bars | -2.5 (0.6) |
| same distance, same time to the touch, same close of the bar that touched | -1.8 (0.6) |
| the same finder on the coins' own bars, shuffled (two draws) | **+0.8** (0.4) |
| made-up markets without any effect (noise check) | -0.5 |
| made-up markets with momentum (noise check) | -1.2 |

- The random levels lie at nearly the same distance (3.0 against 2.9 u); fewer than 1% lie beyond the old range.
- On shuffled bars the same placing gives a small lean the *other* way. So the placing alone does not make -2.3.
- About half a point to a point is a lean that made-up markets show as well, more so where prices trend. **Between one and two points remain without an explanation.**
- Not checked: whether random levels gain from a strong zone lying just behind them (they must keep one range away from it).

**What may be said:** in these years strong zones, as defined here, did not hold better than other levels, and a little worse. The reverse, "zones are where prices break through", was not a claim of the plan, was noticed afterwards, and 2 points in 100 are worth nothing in trading: buying at them lost 44 bp after costs, 18 before.

## What the tests could see

| | Made-up markets, found in 80% | Expected before the run on real coins | The run's own errors: in the set as the only find, 80% (my arithmetic) | Plausible effect |
|---|---|---|---|---|
| D1 | 5.4 points | 7 to 8 | about 5.6 | 6 |
| D2 | 7.3 to 7.8 | 11 | about 9.7 | 6 |
| D3 | more than 20 | 12 or more | no test: too few shuffled cases | 6 |
| D4 | never | never | never | 6 |
| **Z** | 2.6 | not known | about **2.0** | 3 |
| P | 6.9 | not known | about 4.4 | 6 |
| M1, M2, M4 | 90, 71, 65 bp | M1 about 150 | about 125, 65, 40 bp | 50 bp |

- **Z is a real answer.** A gain of three points would have been noticed. The 95% range is -3.6 to -1.1.
- **D2 could not settle an effect of its plausible size.** Neither "it works" nor "it does not" follows.
- P came out sharper than feared: a difference of six points between the thirds would probably have been seen.
- The bar is strict on purpose. The largest of several p counts, and on made-up markets without an effect 0 of 310 fell below 0.05.

## What is not blind

**2020 to 2024 were not blind for any direction test.** The first engine, the crypto map, the learned models, the audit and the description of 27 December have read these years. D1 to D4 and M1 had been seen in nearly the same form; the plan prints those figures and expected D1 to fail. For Z, P, M2 and M4 the exact question was new, the years were not.
On these years a claim can be lost and not confirmed. 2025 and 2026 are unopened.

## What follows, by the plan (section 8)

- **Reading aid without a direction.** Shape, stage, class, impulse, gauge and zones are shown as description. **No arrow, no percentage of a rise.**
- It may not say that a pattern raises the chance of a gain, nor give a percentage without its comparison, nor anything about 2025 and 2026.
- **By the plan's own measure it is useful:** recognition holds and all ten kinds stay. It finds, names and measures patterns on some 400 coins every four hours as the owner would, and says what is still missing before one is confirmed.
- **No book, no rule, no read of 2025 and 2026.** That read was tied to a money test that passes; none does.
- No limit is tuned on this result. That goes for flags after a fall and for zones that break: both were seen here and may not be built on with these years.
- No second attempt on these years follows from this plan.

## Remarks and limits

1. The frozen plan still says "Not frozen" and "waits for a ruling" in its status line. The third noise check, which passed, stands in section 7. Code and definitions of the run carry the state named there (`0bcbd8b35a7e`, `0e9379d629c498a2`), checked again on the day of this page.
2. The noise check passed on its third run, after two changes made on made-up data: the pauses were matched on recent movement as well, and M3 was dropped. Neither touched a real outcome.
3. The owner's second marks were read by this run. The plan of the model stage (`crypto_engine2_models`) asks to be frozen before that; its row in `frozen.csv` was missing when this page was written. That is for the lead to rule on.
4. One owner, one exchange, one factor behind nearly all coins. An event is what the written definitions say. Takers' volume shows who was in a hurry, not who was right.
5. The probes of D2 and Z were chosen after the result. They can weaken a figure and not make one. They are not trials of the register; it holds the nine tests.

## Kurzfassung für den Eigentümer

**Die Maschine erkennt Muster so, wie du sie siehst. Wohin der Kurs danach geht, kann sie nicht sagen, und Geld verdient sie nicht.**

| Frage | Ergebnis | Antwort |
|---|---|---|
| Erkennt sie, was du als Muster gelten lässt? | 106 von 114 Namen richtig, nur 1-mal "kein Muster"; alle zehn Arten bleiben | **ja** |
| Läuft ein Muster nach einem starken, lauten Impuls in dessen Richtung weiter? | 2,8 Punkte öfter als nach einer Pause ohne Muster; so viel kann Zufall sein | nicht gezeigt |
| Und nur nach einem Absturz? | 10,7 Punkte öfter als nach Pausen, aber nur 4,9 öfter als auf gemischten Kursen | nicht gezeigt, ein Hinweis |
| Dein Beispiel: symmetrisches Dreieck nach einem Absturz | nur 95 Fälle, nötig wären 100 | nicht prüfbar |
| Drehen starke Zonen den Kurs? | 61 von 100 halten, bei zufälligen Marken 63 von 100 | **nein** |
| Verrät der Druck der Käufer die Seite? | kein Unterschied (-0,7 Punkte) | nicht gezeigt |
| Lohnt sich der Kauf am Ausbruch nach starkem Anstieg? | +0,16 % je Kauf nach Kosten, vom Zufall nicht zu unterscheiden | nicht gezeigt |
| Lohnen sich die beiden anderen Käufe? | -0,42 % und -0,44 % je Kauf nach Kosten | **nein** |

- **Der Hinweis nach Abstürzen ist nicht neu.** Es sind dieselben 1.039 Fälle, die wir schon vor dem Test kannten. Er steckt fast ganz in den Bärenflaggen, nicht in den Dreiecken. Nach starken *Anstiegen* gibt es ihn nicht.
- **"Nicht gezeigt" heißt nicht "gibt es nicht".** Kleine Effekte konnte dieser Test nicht sehen. Nur bei den Zonen war er scharf genug für eine klare Antwort.
- **Was daraus folgt:** Die Maschine bleibt eine Lesehilfe. Sie zeigt Form, Stand, Impuls, Käuferdruck und Zonen als Beschreibung, ohne Pfeil und ohne Prozentzahl für einen Anstieg. Die Jahre 2025 und 2026 bleiben ungeöffnet.
