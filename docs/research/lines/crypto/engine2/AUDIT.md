# Does the chart engine see what a chart reader sees?

27 December 2026. Audit of the first engine (`crypto_engine`) on its own signals, 2020 to 2024. Nothing from 2025 on was read. Nothing is frozen.
"4 hours" and "daily" are the two bar sizes. A *range* below is the coin's usual bar range (median of 60 bars): the measure of its noise.
Charts, marks and tables: `<store>/nl_results/crypto_engine2/audit/` (prices, never in git). Code: `scripts/nl/tests_crypto_engine2/audit/`.

## The answer

**1. The owner is right that this had never been measured, and right that there is rubbish in it.** Of 800 chart patterns looked at one by one, 28% are patterns a strict reader accepts, 34% are borderline and 38% are not patterns.
The frequent types are the worse ones: weighted by how often each fires, about 20% of the signals are accepted.

**2. "Channels are mostly right": confirmed in the generous sense.** 38% are clean and another 40% passable, so 78% are not wrong (interval 67% to 85%). Only flags and pennants do better (63% clean, 96% passable).

**3. "Head and shoulders are only half-finished": confirmed.** 20% are clean (13% to 30%), half are not that pattern at all. The signal does wait for the break of the neckline. What is missing is the shape: a bigger peak was
skipped, the shoulders are unlike, or the head is not the highest point. The first viewer added to it: it never drew the neckline.

**4. Single candles are recognised well:** 83% clean, 99% passable.

**5. Recognised does not mean informative.** On charts whose bars were drawn at random the engine finds as many patterns (77,994 against 77,425), and nearly as many of them pass the reader's checklist (27% against 29%).
A clean channel is really there on the chart. It appears just as often where nobody pushed the price.

**6. A breakout "usually followed" because it nearly always must.** The price leaves a range within 21 bars in 99% of cases, on the random charts in 99.5% or more.

**7. Do clean patterns behave better afterwards? Slightly better than the rubbish, no better than a plain breakout, and nothing is left after costs.** The rubbish did dilute the result a little (section 7).

## 1. How it was done

- **All signals.** The run kept its networks, not its signals. They were made again bar by bar with the run's own code when the result was recomputed. All 15,452 signals in the viewer's 1,152 records are among them; the forecasts agree within 0.001.
- **Sample.** Fixed by seed before a chart was seen: 40 signals for each of 20 chart patterns (half 4 hours, half daily; the cup has only 9 daily ones), spread evenly over years, size classes and the engine's probability. 40 for each candle and level rule, 24 for each neutral bar.
- **By eye.** Every sampled chart pattern was drawn as candles with volume and the engine's lines, without coin, date, probability, or anything after the signal. Verdict: valid, borderline, not a pattern, and what is wrong.
  For candles 24 of the 40 were looked at, for levels 12. The neutral bars (doji, inside, outside, narrowest of seven) are arithmetic and were not looked at.
- **By checklist.** For each pattern the conditions of the textbooks, as code, sizes in ranges and in shares of the pattern (appendix). Written before the first chart was seen, then corrected in two passes where the eye was right, on half of the sample. On the other half, looked at once:

| Chart patterns, half not used for correction (400) | Clean by eye | Clean or borderline |
|---|---|---|
| all | 28% | 62% |
| passed by the checklist (118) | 56% (47% to 65%) | 87% (80% to 92%) |
| best quarter by checklist score | 63% | 89% |
| worst quarter by score | 8% | 33% |

- The two agree on "clean or not" in 76% of cases (kappa 0.40). Good enough to sort 77,000 signals, not good enough to replace a reader.

**Who the reader was.** An AI agent playing the strict chartist, one person's eye so to speak. A second look at 36 charts gave the same verdict in 34, but in the same sitting, so that says little. **The owner's own marks are the benchmark that is missing** (design, section D).

## 2. Precision by pattern

"Clean": accepted without reserve. In brackets 95% intervals. "Checklist, all": share of all signals of the run that pass the code; the last column the same on charts of random bars.

| Pattern | Looked at | Clean | Clean or borderline | Signals 2020-24 | Checklist, all | Random charts |
|---|---|---|---|---|---|---|
| bear flag | 40 | **68%** (52-80) | 92% | 470 | 77% | 65% |
| flag | 40 | **60%** (45-74) | 98% | 407 | 68% | 65% |
| pennant | 40 | **60%** (45-74) | 98% | 219 | 48% | 36% |
| channel up (broken down) | 40 | 40% (26-55) | 80% | 1,672 | 46% | 42% |
| channel down (broken up) | 40 | 35% (22-50) | 75% | 1,739 | 42% | 44% |
| rectangle | 40 | 32% (20-48) | 60% | 1,528 | 40% | 46% |
| ascending triangle | 40 | 28% (16-43) | 68% | 3,394 | 41% | 41% |
| descending triangle | 40 | 28% (16-43) | 65% | 4,039 | 36% | 43% |
| double top | 40 | 28% (16-43) | 68% | 2,284 | 15% | 15% |
| double bottom | 40 | 22% (12-38) | 57% | 2,169 | 18% | 16% |
| cup with handle | 40 | 25% (14-40) | 57% | 118 | 19% | 20% |
| rounding bottom | 40 | 25% (14-40) | 65% | 3,898 | 15% | 19% |
| tight base | 40 | 22% (12-38) | 62% | 18,318 | 31% | 27% |
| **head and shoulders** | 40 | **20%** (10-35) | 55% | 1,267 | 11% | 14% |
| **inverse head and shoulders** | 40 | **20%** (10-35) | 45% | 1,249 | 10% | 10% |
| symmetrical triangle | 40 | 15% (7-29) | 42% | 16,200 | 25% | 22% |
| triple top | 40 | 12% (5-26) | 48% | 1,159 | 7% | 8% |
| triple bottom | 40 | 10% (4-23) | 38% | 1,181 | 9% | 8% |
| falling wedge | 40 | 8% (3-20) | 38% | 8,187 | 32% | 27% |
| rising wedge | 40 | 8% (3-20) | 38% | 7,927 | 35% | 25% |

| Candles, 24 each | Clean | | Levels, 12 each | Clean |
|---|---|---|---|---|
| three soldiers, selling climax | 96% | | thin air above | 92% |
| hammer, evening star, bearish engulfing | 88% | | support broken | 83% |
| shooting star | 83% | | bounce off a support | 75% |
| morning star | 79% | | resistance broken | 50% |
| engulfing, quiet surge | 75% | | rejection at a resistance | 33% |
| buying climax | 67% | | leaves the busiest zone | **0%** |

- With 40 charts a type, differences below about 20 points between two patterns mean nothing.
- The checklist is too kind to wedges and bases and too strict with head and shoulders. There the eye's figure counts.
- "Leaves the busiest zone" is the most frequent level signal (35,042) and nothing a reader would mark: mostly one ordinary bar in the middle of a sideways stretch.

## 3. What goes wrong

Sheet and chart number in brackets, for instance `head_shoulders_1` no. 3: folder `sheets/completed`.

| Fault | Where, of 40 charts each | Example |
|---|---|---|
| **A peak or low was skipped.** The lines go through a small swing while a bigger one stands beside it | head and shoulders 17, inverse 15, double top 9, triple 7 and 8 | `head_shoulders_1` 3, 10; `head_shoulders_3` 28 |
| **Unlike shoulders or lows** | triple top 23, triple bottom 21, inverse head and shoulders 11, double top 10 | `triple_bottom_2` 13; `head_shoulders_1` 1 |
| **No move before it.** A bottom without a fall, or in the middle of a rise | double bottom 19, cup 16, triple 13 each, inverse 10 | `double_bottom_2` 18, 24; `inverse_head_shoulders_2` 17 |
| **Lines that nothing touches.** One line hangs in the air for half the length; the price crosses the shape once instead of swinging in it | wedges 34 and 29, symmetrical triangle 30, channels 26 and 24, rectangle 26 | `falling_wedge_1` 5, 7; `channel_up_1` 1, 4; `symmetrical_triangle_2` 24 |
| **Called by the wrong name** | descending triangle 15, ascending 12, rising wedge 5 | `rising_wedge_1` 10 (an ascending triangle) |
| **No bigger than the noise** | descending triangle 9, ascending 8, double top 6 | `triangle_1` 7; `descending_triangle_1` 2 |
| **Slopes or bowls called "tight base"** | base: 15 slope, 16 too loose | `base_3` 29, 30 |
| **The move is long gone.** The break is reported far above the rim | rounding bottom 17 | `rounding_bottom_1` 1, 11 |

**Why the head and shoulders fail (all 2,516 signals).**
- 65% have more or fewer than three separate peaks once swings under half the pattern's height are ignored; 32% have unlike shoulders; in 29% the head is not the highest point of the stretch.
- The coded limits explain it. In usual ranges the rule asks for shoulders of 1.1 ranges, and lets them differ by 1.9. The tolerance is larger than the thing itself. The same in triple bottoms: lows may differ by 1.5 ranges where 2.2 of height are enough.
- The right shoulder is 5 bars old at the median when the break is called, while the whole pattern spans 32. Only 1% are called with less than two bars: "too early" is not the problem, "too small" is.

**What the first viewer added.** For shapes between two lines it joined the first and the last *touch*, not the line itself: at the median 70% of a line was visible, and in a third of cases less than 60%. The neckline was missing. For a forming pattern there was only a percentage and no
drawing. One break often carries several names: a quarter of the upward breaks have two or more.

## 4. Does the engine's probability say "a chartist would accept this"?

No. It says "my rule will fire within ten bars", and that quite exactly.

| Fifth by the probability in the bar before the signal, within each pattern | lowest | 2 | 3 | 4 | highest |
|---|---|---|---|---|---|
| clean by eye | 22% (15-31) | 23% | 30% | 36% | 33% (24-43) |
| clean by checklist | 26% | 31% | 33% | 33% | 36% |

Higher means a little better, no more. Size class (26%, 33%, 26% for large, middle, small), bar size (27% on 4 hours, 30% daily) and year (25% to 31%) make no difference that 800 charts could show.

## 5. What it misses

The checklist searched 600 random windows of 60 bars itself, with swings of three sizes and lines drawn through the swings.

- It found 1,025 patterns that pass. **The engine gives the same name to 29% of them and any pattern on the same side to 58%.** On random charts the same search finds 934.
- Of 24 finds the engine had nothing for, 14 are clean by eye, 7 borderline, 3 wrong. So the misses are real ones (`sheets/missed`).
- Three reasons: patterns longer than 50 to 60 bars are outside its window (nos. 8, 18, 20, 22); one shadow through a line destroys it, because its lines must hold every extreme (6, 13, 16); fixed lengths of 20, 30, 40 and 50 bars.

## 6. The early calls

A strong early call: probability among the top 1% for that pattern, first bar of such a stretch, 2022 to 2024.

| 4-hour bars | Said | Came within 10 bars | Usual | Came and clean (checklist) | Points or bars already there |
|---|---|---|---|---|---|
| tight base | 59% | 51% | 17% | 20% | 86% |
| symmetrical triangle | 56% | 55% | 14% | 12% | 90% |
| wedges | 44% | 46% | 7% | 12% | 88% |
| ascending, descending triangle | 21% | 21% | 3% | 8% | 91% |
| channels | 20% | 17% | 1.5% | 8% | 87% |
| double top and bottom | 17% | 17% | 2% | 2% | 99% |
| **head and shoulders, both** | **11%** | **13%** | 1% | **2%** | 92% |
| flag, bear flag | 7% | 5% | 0.4% | 5% | 78% |

- **The percentages are honest.** What is said is about what comes, on average 23% and 23%.
- **"Early" is late.** Where the pattern came, three quarters to all of its points already stood. The engine foresees the last step, four to five bars ahead: that a price near a line will cross it. That fits with its success on made-up markets.
- **The strongest head-and-shoulders call is wrong in seven of eight cases,** and in 36% (4 hours) an upward pattern fires within the same ten bars.
- **Is it a real early stage?** 60 strong calls were looked at without lines: 18 show a recognisable forming pattern, 24 could become one, 18 show nothing of the kind (`sheets/early`). Falling channels are best (6 of 12), double bottoms worst (1 of 12); some "flags" are only a steep rise.
- A strong call for one pattern comes with strong calls for others: 1 to 3.6 names at once.

## 7. What followed: clean against the rest

**Not blind and no proof:** the first engine has seen these years. One table, fixed before it was looked at; the errors of the differences and the check by year were added after. *Hit:* the price goes two usual ranges in the pattern's direction before it goes two against it. By chance that is 50%, wherever the price stands in the pattern.

| All chart patterns | Clean, 4 hours | Rest, 4 hours | Clean, daily | Rest, daily |
|---|---|---|---|---|
| signals | 19,657 | 47,165 | 2,825 | 7,331 |
| hits | 50.6% | 49.4% | 53.2% | 49.2% |
| above the same coin's usual (points) | +1.6 (+/- 1.0) | +0.6 (+/- 0.7) | +4.1 (+/- 2.1) | +0.3 (+/- 2.1) |
| the same on random charts | +0.1 (+/- 0.4) | -0.4 | -0.4 (+/- 1.0) | -1.2 |
| ten bars, against the size class, before costs (bp) | -1 (+/- 6) | -6 (+/- 4) | +17 (+/- 47) | -4 (+/- 26) |
| after costs (bp) | **-27** | -32 | **-9** | -30 |
| **plain break of the 20-bar high or low, no pattern:** hits | **51.4%** | | **53.9%** | |

(+/- one standard error, by week or month.) By family, clean minus the rest, in points of hits:

| | 4 hours | Daily |
|---|---|---|
| all chart patterns | +1.0 (0.7) | +3.8 (1.1) |
| **channels** | **+6.4 (2.1)** | **+11.8 (4.7)** |
| triangles, wedges, rectangles, bases | +1.2 (0.7) | +4.4 (1.1) |
| head and shoulders, double, triple | +1.9 (1.8) | +3.1 (4.9) |
| flags and pennants | +0.3 (4.9) | -4.2 (9.8) |
| bowls | +2.0 (2.8) | -4.9 (6.1) |
| candles after a move | +0.9 (1.8) | +5.9 (3.8) |

**How to read it**

- **The rubbish did dilute.** Clean patterns follow through a little more often than rejected ones, most visibly the channels (4 hours: 51% against 44%; daily: 60% against 46% of 179 and 273 cases). Dealing the word "clean" again within the same pattern and month reaches
  the observed +1.3 (4 hours) and +3.0 points (daily) in 0.1% and 0.2% of draws. Those figures are too good: signals of many coins on one day count as separate there.
- **But a clean pattern does no better than a plain breakout without one.** The rejected signals do worse than it; the clean ones only make that good. So the checklist removes a drag. It does not reveal a gain.
- **After costs no family stands above zero** by twice its error, clean or not. Channels on 4-hour bars gain 32 bp (+/- 19) before and 6 bp after costs; on daily bars the rejected channels earned more than the clean ones.
- **It is not steady.** Largest in 2021 (+3 and +6 points on the two bar sizes), zero in 2022, and in 2024 zero on 4 hours and +3 daily (p 0.11).
- Tops and bottoms hit above the usual on 4 hours, clean or not (+6 and +4 points), and gain nothing on their size class: whole markets turning at once.
- Seven families, two bar sizes, three measures: 42 differences. Two at twice their error are expected by chance; there are six, and they overlap. A hint worth one clean test, not a finding.

**The control was repaired once.** The first random charts dealt a stretch's own bars again without putting them back, so every fall had to be made good later and daily channels seemed to "work" there by 7 points. They were replaced by draws with replacement; the first table is kept.

## 8. What this means for the engine

1. The library's rules were thresholds for stocks turned into labels, and the network learned to foretell those labels. It learned well what was not well defined.
2. The first gain to be had is recognition: judge by a checklist, one name for one break, longer and tolerant lines, a stage for what is forming, lines drawn to the end.
3. No recognition, however good, can by itself carry money: clean patterns come as often by chance. A forecast must beat what the same shape does on a random chart. That is the bar of the design.
4. Buyer and seller pressure and reversal zones are the right place to look for more than geometry. What is known so far is thin (design, section B).

## Limits

- One reader, not the owner; 40 charts a type, 12 to 24 for candles and levels.
- Textbook conditions from memory of Bulkowski, Edwards and Magee, Murphy, Nison and O'Neil; no book was opened. Limits in numbers are the audit's own where the books give words.
- The checklist was corrected with the eye's verdicts on half A. Its agreement is quoted from half B only.
- Random charts keep each coin's bars and the volatility of each stretch, not volatility that follows on itself from bar to bar.
- The engine calls "range" what is a band of closes; it was not judged by eye.
- One exchange, spot coins, 2020 to 2024. Probabilities exist for 2022 to 2024 only.

## Appendix: what the code asks and what a reader asks

*As coded:* limits turned into usual ranges ("r"; the plan reads a stock's 2.63% as one usual range). *Reader:* necessary conditions, the numbers of `config/research/crypto_engine2.yaml`. Common to the reader's lists: the pattern is at least 3 r high; only swings of a third to half
of its height count; the first low is a new low; the break is a close beyond the line and comes within 1.5 times the last leg. Drying volume and heavy volume at the break are usual, not necessary. A bearish pattern is its twin upside down.

| Pattern | As coded | A reader asks |
|---|---|---|
| head and shoulders, inverse | three smoothed lows 5 to 25 bars apart in 60 bars; head 1.1 r beyond both; shoulders within 1.9 r; necks within 1.9 r and 1.1 r above the shoulders; 4 r fall before; right shoulder 3 bars old; close beyond the neckline | a move into it from beyond the neckline; exactly three lows; shoulders 25% to 80% of the head's depth and alike within 30%; head the lowest of all; time from side to side within 1 : 2.5; neckline through both swings, slope under 35% of the height |
| double bottom, top | two lows 10 to 50 bars apart within 1.1 r; neck 2.9 r above; 4 r fall before | lows within 25% of the height, 10 bars apart; no third low; neck in the middle; a fall from above the neck |
| triple bottom, top | three lows 8 to 30 bars apart within 1.5 r; rallies 2.2 r | lows within 25% of the height; exactly three; both rallies at least half the height; spacing within 1 : 2.5 |
| ascending, descending triangle | two tops within 0.75 r, 15 to 55 bars; low 1.9 r under them; later low 0.75 r higher | two touches of a level edge (15% of the height); lows rising by 20% and on a line; 15 bars; break at 35% to 95% of the way to the tip |
| symmetrical triangle, wedges | tightest lines over all extremes of 20, 30, 40 or 50 bars; two touches each, six together, counted every 5 bars; width halves; at least 2.5 r wide on average | two swings on each line, five in all, four changes of side; both lines touched in the first 40%, no stretch of 60% without a touch; width shrinks to 60%; break before 95% of the way to the tip |
| rectangle | the same lines, each moves less than a quarter of the width | the same swings; 15 bars; 2.5 r wide |
| channels | the same lines, width stays within 80% to 125%, drift of 1.5 widths | the same swings; 20 bars; parallel within 75% to 133%; drift of one width |
| tight base | range of 15 to 40 bars among the narrowest fifth of its own past; close above it | sideways (drift under 40% of its height); tighter than 75% of what chance gives for that length; two touches above and below |
| flag, bear flag | pole of at most 10 bars, 5.3 r and three usual moves; 5 to 15 bars that give back at most half and do not slope on | also: the pole is a straight run, made of closes and not of a spike, and no mere rebound from a fall; the flag is narrow and orderly |
| pennant | as the flag, highs fall and lows rise | also: the width shrinks by a third |
| cup with handle | rims within 1.9 r, 30 to 120 bars; depth 4.9 to 16.4 r; 40% of closes in the lowest third; handle in the upper half; advance of 6.9 r before | rims within 20% of the depth and no spikes; advance of 1.4 times the depth; a bowl fits; handle at most half as deep and as long |
| rounding bottom | a parabola explains 70% over 30, 45 or 60 bars; depth 4 to 19 r | also: broken near the left rim (35% of the depth); 30% of closes in the lowest third |
| hammer, shooting star | shadow twice the body, 10% of shadow on the other side; a usual range; 4 r fall in 21 bars; the lowest of 10 | the same, body under a third of the bar |
| engulfing | body covers the one before, half a usual range | also: the covered body can be seen |
| morning, evening star | long body, small one (30%) in its lower half, close beyond the middle | the same; the gaps the books ask for do not exist in a market that never closes |
| three soldiers | three bodies of half a range, closes in the upper 30% | the same |
| climaxes | 21-bar extreme, two ranges wide, three times the volume, close in the other half | also: a move of 3 r before; among the heaviest bars of 30 |
| quiet surge | ten quiet bars (70%), twice the volume, up one range | also: closes above the quiet bars |
| doji, inside, outside, narrowest of seven | arithmetic of one or two bars | the same |
| resistance or support broken, rejection, bounce | zone one range wide with three touches in 60 bars; volume above the mean at a break; half the bar is shadow at a rejection; hammer or engulfing at a bounce | touches 5 bars apart; the zone not closed through lately; close a quarter range beyond, or a clear turn |
| leaves the busiest zone, thin air above | from the volume by price of 20 bars | a zone that stands out (35% of the volume); leaves it by a range |
