# What surrounds a pattern: the impulse before it, who pushes, and the zones

27 December 2026. The owner's thought: many formations are continuation formations, so the impulse before them must count. "If in a symmetrical triangle the first leg was a strong downward impulse with a lot of volume, the probability is (I believe) higher that it breaks downward."
Part 1 to 4: what 2020 to 2024 say about it. Part 5: every definition. **Descriptive only.** The first engine, two other crypto tests and the audit have read these years; nothing here proves anything, nothing is frozen, and nothing from 2025 on was read.
In brackets or after ± one standard error, by week (4 hours) or month (daily), because coins move together. *Points* are percentage points.

## The answer

1. **As a general rule the belief does not hold in this data.** After an impulse and a triangle, rectangle or flag the price goes on in the impulse's direction first in 51.2% (± 0.9) of 11,807 cases on 4-hour bars and 49.0% (± 2.4) of 2,233 on daily ones. After the same impulse and an equally long pause *without* a pattern it is 50.6% and 49.9%.
   Stronger impulses do not raise it, nor does more volume.
2. **"It usually breaks in the direction of the impulse" is right, and it is geometry.** 60.9% of these patterns do. On the same bars dealt again at random it is 60.3%, on random walks 62.1%. The price of a flag simply stands nearer to the end of its pole. A symmetrical triangle, where it stands in the middle, breaks with the impulse in 49.1%.
3. **His own example comes out as he says, but only downward.** Strong, loud and *down*: 56.1% (± 2.8) of 1,033 patterns fall first, 57.4% (± 4.4) of the 94 symmetrical triangles. The comparable pauses: 46.9%. That is 9 points apart, a bit more than three errors.
   **The mirror image fails:** strong, loud and *up* goes on in 48.4%, below its pauses (51.9%). Both together: 51.3%, nothing.
4. **What the data hint at is another sentence: after a strong, loud move a coin with a clean pattern falls first a little more often, whichever way the move went.** 56.1% after a fall and 51.6% after a rise; after pauses without a pattern 46.9% and 48.1%. That is no continuation. It was seen only after the look at the table, so it is a question for the plan and no answer.
5. **Does the pattern add anything to the impulse, in the sense he means? Not shown,** apart from that one row. Of 123 rows with enough cases 6 lie beyond twice their error; chance alone gives about six.
6. **Nothing is left after costs** on 4-hour bars (-16 bp ± 9). His example, the downward one, would have to be sold short, which spot coins do not allow, and it lost 16 bp (± 18) against other coins before costs.
7. **What stays useful.** The class of a pattern, the size of its impulse and the volume are now measured for every call and shown. They describe a chart as a trained reader does. They do not yet tell the direction, and the page says so.

## 1. How it was asked

One table, written down in `direction.py` before its first run.

- **Event:** the first bar at which a clean shape stands and only the break is missing. The detector looks from both sides, so nothing is known of the side of the break. On 4-hour bars every third bar is looked at, on daily ones every bar; then the coin is silent for 20 bars.
- **"Goes on":** from that close the price reaches two usual ranges in the impulse's direction before two against it, within 20 bars. Both goals are equally far, so geometry gives 50% wherever the price stands. This is the fair measure. The share of *breaks* on the impulse's side is shown too; it depends on where the price stands and is only read against dealt bars.
- **Strong, loud:** the upper third by size and by volume of the impulse, limits from all events of that bar size. *His case*: both.
- **Baselines.** (a) all bars of the same coin and year; (b) the same detector on the coins' own bars dealt again (two draws) and on 120 random walks; (c) **the same impulse followed by an equally long quiet stretch in which the detector sees nothing.** For each event the five nearest of 11,471 pauses (4 hours) or 3,645 (daily): same direction and year, like size and volume of the impulse, length, range and place. On average events and their pauses differ by at most 0.05 standard deviations in each of the five.
- The belief *holds* where the share lies above (b) **and** above (c) by twice its error.

## 2. The table

**Goes on in the impulse's direction first, in %. 4-hour bars; the four continuation families together** (symmetrical, ascending and descending triangle, rectangle, flag)

| Impulse | Events | **Goes on** | (a) usual | (b) dealt | (b) walks | (c) pause | **Less pause** |
|---|---|---|---|---|---|---|---|
| all | 11,807 | **51.2** ± 0.9 | 50.7 | 50.2 | 50.5 | 50.6 | **+0.6** ± 1.2 |
| weak | 3,186 | 51.9 ± 1.0 | 50.4 | 49.7 | 52.1 | 50.1 | +1.8 ± 1.6 |
| middle | 4,063 | 50.4 ± 1.5 | 50.4 | 50.2 | 49.5 | 50.1 | +0.3 ± 1.9 |
| **strong** | 4,558 | **51.4** ± 1.2 | 51.1 | 50.5 | 50.4 | 51.3 | **+0.1** ± 1.8 |
| quiet | 3,606 | 50.9 ± 1.5 | 51.9 | 51.2 | 51.2 | 50.5 | +0.4 ± 1.9 |
| usual volume | 3,938 | 51.9 ± 1.1 | 50.6 | 49.8 | 50.5 | 50.6 | +1.3 ± 1.7 |
| **loud** | 4,263 | **50.9** ± 1.1 | 49.7 | 49.6 | | 50.6 | **+0.2** ± 1.6 |
| **his case** (strong and loud) | 2,684 | **51.3** ± 1.3 | 50.1 | 49.7 | | 50.0 | **+1.3** ± 2.1 |
| his case, **down** | 1,033 | **56.1** ± 2.8 | 53.5 | 50.8 | | 46.9 | **+9.2** ± 2.8 |
| his case, **up** | 1,651 | **48.4** ± 1.6 | 48.0 | 49.0 | | 51.9 | **-3.5** ± 2.6 |

**By family**

| | Events | Goes on | dealt | pause | Less pause | Breaks with the impulse | dealt |
|---|---|---|---|---|---|---|---|
| **symmetrical triangle, 4 hours** | 1,195 | 49.2 ± 1.5 | 48.3 | 50.8 | -1.6 ± 1.8 | **49.1** ± 1.8 | 48.7 |
| his case | 252 | 49.4 ± 2.8 | 49.3 | 49.9 | -0.5 ± 3.6 | 43.7 ± 3.4 | 45.6 |
| **his case, down** | **94** | **57.4** ± 4.4 | too few | 45.6 | **+11.8** ± 5.6 | 55.3 ± 4.9 | too few |
| his case, up | 158 | 44.6 ± 3.8 | 38.6 | 52.4 | -7.8 ± 4.7 | 36.7 ± 4.9 | 43.2 |
| ascending, descending triangle, 4 hours | 2,567 | 49.6 ± 1.3 | 50.1 | 50.6 | -1.0 ± 1.6 | 50.4 ± 1.6 | 49.8 |
| rectangle, 4 hours | 1,420 | 51.4 ± 1.6 | 50.8 | 49.9 | +1.5 ± 1.7 | 52.6 ± 1.9 | 50.4 |
| flag, 4 hours | 6,625 | 52.2 ± 1.3 | 50.2 | 50.7 | +1.5 ± 1.8 | **69.0** ± 1.4 | **68.7** |
| four together, daily | 2,233 | 49.0 ± 2.4 | 50.4 | 49.9 | -0.9 ± 2.0 | 59.1 ± 2.6 | 60.9 |
| his case, daily | 554 | 44.1 ± 4.3 | 46.8 | 49.0 | -4.9 ± 3.3 | 65.4 ± 3.3 | 62.5 |
| his case, down, daily | 61 | 47.5 ± 9.6 | 52.4 | 47.9 | -0.3 ± 9.8 | 67.2 ± 7.4 | 61.7 |
| symmetrical triangle, daily | 211 | 49.8 ± 5.4 | 47.0 | 46.8 | +3.0 ± 4.9 | 50.2 ± 5.8 | 52.4 |

**The side the textbooks expect** (part 5), share that goes there first

| | 4 hours | dealt | Daily | dealt |
|---|---|---|---|---|
| four continuation families | 51.3 ± 0.9 | 50.4 | 49.6 ± 2.2 | 48.5 |
| **wedges** (against their slope) | **53.3** ± 1.7 | 48.8 | 55.0 ± 3.2 | 50.5 |
| channels (along, or with a strong impulse) | 49.8 ± 1.0 | 50.7 | 45.8 ± 2.7 | 51.9 |

Wedges are the only family that leans to the books' side on both bar sizes. Two errors on one of them, one of many rows: a candidate for the plan, no finding.

**Money, 4-hour and daily bars.** Bought or sold in the direction of the break, if that was the impulse's, one bar later, ten bars, against the other coins of the size class, in bp:

| | Trades | Before costs | After costs |
|---|---|---|---|
| four together, 4 hours | 6,806 | +10 ± 9 | **-16** ± 9 |
| his case, 4 hours | 1,594 | +23 ± 25 | -4 ± 25 |
| his case, down | 598 | -16 ± 18 | -42 ± 18 |
| his case, up | 996 | +45 ± 38 | +18 ± 38 |
| symmetrical triangle, 4 hours | 575 | +1 ± 28 | -25 ± 28 |
| four together, daily | 1,204 | +151 ± 86 | +125 ± 85 |

The daily figure is large and so is its error; nothing in it reaches two.

## 3. Doubts about the one row that stood out

Asked after the table was seen, so these can weaken the row and not strengthen it (`direction.py probe`).

- **Is it the week?** Partly. When coins crash they crash together: 31% of the 1,033 cases lie in three weeks of 135. Against all bars of all coins *of the same week* 4.5 points are left (± 2.2), after 2.6 against the same coin's usual year. Without those three weeks: 58.2% (± 2.6), 5.0 above the week (± 2.6).
- **Is it every year?** 54%, 61%, 60%, 54% from 2020 to 2023, and **49% in 2024** with 311 cases.
- **Is it steady against all baselines?** Above the pauses clearly, above dealt bars by 5.3 (± 3.3), 1.6 errors. By the rule fixed beforehand the belief does **not** hold here either, though nearly.
- **Is it continuation?** Then the mirror image would have to show it. It shows the opposite: -2.5 points (± 1.1) against the week. The two halves cancel.

## 4. How to read this, plainly

- **To the owner's sentence:** the direction of the impulse is a good description of what a triangle *is* (the pause of a move). It is a poor forecast of where it goes. In five years and some 430 coins a symmetrical triangle was a coin toss: 49 of 100 broke with the impulse.
- **Where his impression comes from** can be seen in the figures. Six of ten continuation patterns *do* break with the impulse, seven of ten flags. A reader who watches charts will see that and be right. Only a random chart does the same, because the price stands on that side when the pattern is complete.
- **The part that may be real is his own example.** Strong selling with volume, a pause, further down. It deserves one clean test, and with it the other reading: that loud coins with a clean pattern fall whichever way they came from. The two give opposite answers after a strong *rise*, so one test can tell them apart ([stage 2 draft](crypto_engine2_stage2_DRAFT.md), F1 and F2).
- **What was not asked:** the owner's trained eye on a single chart. The second marking round asks him for the direction before anything is shown. If he does better than 50% where the measured context does not, he sees something that is not in these definitions, and that would be worth more than this table.

**Power.** An effect of 3.4 points against the pause would have been seen on 4-hour bars for the four families together (80% chance), 5 for symmetrical triangles alone, 6 on daily bars, 6 for his case, 8 for his case downward. Smaller ones may be there.

## 5. The definitions

Everything ends with the bar **before** the decision bar. Code: `scripts/nl/tests_crypto_engine2/context.py`; numbers: `config/research/crypto_engine2.yaml`, `context`. *u*: the coin's usual bar range, the median of 60 bars; coins trade around the clock, so bar range and true range are the same.

| Field | Definition |
|---|---|
| **impulse** | the leg into the first corner of the pattern, on the upper or on the lower line, whichever leg is longer. The corner is the most extreme bar near the first touch (a third of the pattern's length before it, three bars after). The leg is the longest one of up to 60 bars that starts at its lowest point and never gave back more than half of itself. For a flag: the pole. For tops and bottoms: the move into the first one |
| its size | in u of the time before the leg began; as a multiple of the pattern's height; bars; size over the root of the bars ("speed") |
| its volume | mean of its bars over the mean of the 50 bars before it |
| who traded | share bought by takers (those in a hurry), less the same share in the 50 bars before; positive if it goes with the leg |
| given back | the most the pattern has retraced of it, and where the price stands now |
| **strong** | at least 5 u and at least the height of the pattern. Else the class is open |
| **trend** | before the impulse's end, and now: 1 or -1 if the close and the slope of the mean of 120 bars agree, or if the last two highs and lows of 4 u both rise or both fall; the two add up |
| place | in the range of the last 250 bars; distance from the mean; next zone above and below |
| volume inside | second half of the pattern over its first; the pattern over the impulse. "Dries up": 0.8 and less |

**The class and the side the textbooks expect.** From memory of the books, none was opened: E = Edwards and Magee, *Technical Analysis of Stock Trends*; M = Murphy, *Technical Analysis of the Financial Markets*; B = Bulkowski, *Encyclopedia of Chart Patterns*; O = O'Neil, *How to Make Money in Stocks*.

| Pattern | Class | Expected side | Source |
|---|---|---|---|
| **symmetrical triangle after a strong impulse** | **continuation** | **the side of the impulse** (the owner's example: strong, loud, down: breaks down) | E: about three of four go on; M the same; B counts it weaker, with a lean upward |
| the same without a strong impulse | open | none | E, M |
| rectangle after a strong impulse | continuation | side of the impulse | E, M: more often than reversal |
| flag, bear flag, narrowing ones too | continuation | side of the pole | E, M: among the most reliable |
| ascending triangle | continuation after a rise, reversal after a fall | up, either way | E, M, B |
| descending triangle | mirrored | down, either way | E, M, B |
| rising wedge | reversal after a rise, continuation after a fall | down | E, M |
| falling wedge | mirrored | up | E, M |
| channel against a strong impulse | continuation (a large flag) | side of the impulse | E, M |
| any other channel | trend | along the channel until it breaks | M |
| head and shoulders, double and triple top; their mirrors | reversal | down; up | E, M, B: only after a trend that can be turned |
| cup with handle | continuation | up | O |
| rounding bottom | reversal | up | E |

**The gauge of buyers and sellers,** -100 to +100. Four readings, each as its place among the coin's own 60 earlier stretches of the same length; the gauge is their mean.

| Reading | Definition |
|---|---|
| pressure | bought less sold over all volume, since the pattern began |
| divergence | between the last two swing highs, and the last two lows: net buying less the move of the price, both scaled. A lower low with net buying on the way is positive |
| absorption | for the bars that reach into the outer quarters of the pattern: their return less what their bought and sold volume usually does (a line fitted on the 60 bars before). Selling at the lower edge that does not move the price is positive |
| last push | bought less sold in the last quarter of each of the last five bars |

**The zones.** Every price level of the last 250 bars, a quarter u apart, is judged as a band one u wide by five things in equal parts: number of turns (five is full), how far the price was thrown back (10 u is full), volume traded there against the other levels, how recent the last turn is, whether it has served both sides. **The strength is the share of all
these levels that are weaker:** 50 is no better than a zone placed at random. Shown are levels with three turns, peaks of volume and the two extremes, at least 1.5 u apart.

**Look-ahead.** `tests/test_crypto_engine2_context.py`: for complete and forming calls on made-up walks the whole record must be the same, to the last figure, when the series ends at t, when it ends at t+50, and when prices, volumes and buyers after t, or from t on, are others. A field that peeks three bars ahead, planted on purpose, is caught. The events of section 2 pass the same test. On real coins 120 calls were compared twice each: no difference.
