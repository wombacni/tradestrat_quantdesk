# The chart engine, version 2, stage 1: recognition

27 December 2026. Built and measured on 2020 to 2024; nothing from 2025 on was read, nothing is frozen, no price after a signal was looked at.
**Later the same day the owner marked the 240 charts; the rules, and the proposals of section 6, are changed in [`MARKS1.md`](MARKS1.md).** This page describes the engine before that (today: `ENGINE2_RULES=stage1`).
Basis: [`AUDIT.md`](AUDIT.md), [`DESIGN.md`](DESIGN.md). Stage 2 (who pushes, zones, forecast, money) is not part of this.

## The answer

1. **What the engine shows is now mostly what it is called.** Of 470 fresh calls of its own, 69% are clean to a strict reader (65% to 73%), against 29% of the first version's 760 of the same kinds. Two of the 470 are no pattern at all; before it was more than a third.
2. **The target of 70% clean is reached by nine of nineteen kinds:** both flags, pennant, rectangle, falling wedge, triple bottom and the three triangles. With 25 charts a kind only the bear flag is above 70% beyond doubt.
   **That is fewer than half, so the stop rule applies: stage 2 covers these nine at most,** until the owner's marks say otherwise.
3. **It misses a lot.** Of the 217 first-version signals the audit called clean, version 2 gives the same name to 64 (29%) and any clean name on that side to 83 (38%). It was made strict, and it is.
4. **Random charts show as many patterns as real ones:** in 10,000 bars 86 on real coins, 80 on the same bars dealt again, **117 on a plain random walk.** Better recognition does not change that. A clean pattern is there; it is no evidence yet that anybody stands behind it.
5. **No look-ahead:** 7,947 comparisons of calls on 48 real coins, no difference (section 2).
6. **The owner's 240 charts are ready** (section 7).

**Read the first point with care.** The reader is the agent that built the rules. The charts were new and mixed with old ones, but the old ones could often be told by their lines. The owner's marks are the real test.

## 1. What was built

`scripts/nl/tests_crypto_engine2/detect2.py`, all numbers in `config/research/crypto_engine2.yaml` under `detect2`.

| Step | What happens |
|---|---|
| swings | turning points of 1.5, 2.5, 4 and 6 usual bar ranges; one counts from the bar that confirms it. The *usual range* is the median bar range of the 60 bars before (coins trade around the clock, so bar range and true range are the same) |
| candidates | tops and bottoms from the last six swing lows of each size; every pair of swing highs with every pair of swing lows as two lines; the steepest run and the pause after it; two rims with a bowl between. 12 to 120 bars |
| checklist | 12 to 22 necessary conditions a kind and two usual ones (volume). Each gives a value, passed or not, and a margin. *Clean*: none failed. *Borderline*: at most two, each by less than a quarter |
| quality | 0 to 100: a condition just met counts 50, one at its ideal 100, usual ones a third |
| stage | "k of n conditions are met at this bar". What can still come (a further touch, the break) is open, not failed. "Complete" is said only at a close beyond the line |
| one name | the best clean shape names the break, the others are kept as second readings; then ten bars of silence on that side |
| drawing | both lines over their whole length, neckline, move into the pattern, every touch |

19 kinds. The tight base and "leaves the busiest zone" are gone. Rectangles, symmetrical triangles and pennants are now found on either side. Candles stay as the audit left them (83% clean).

**The audit's faults, and what answers them**

| Fault | Condition |
|---|---|
| a bigger swing skipped | head is the lowest of all; no lower low or higher high skipped; one head and no second; starts at a new low |
| unlike shoulders or lows | shoulders alike within 28% of the height, both with a width; lows on one level (20%) |
| no move before | the move came from 35% to 45% of the height beyond the neck |
| lines nothing touches | five separate touches, four changes of side, no stretch of 60% without a touch, 60% of the swings reach a line; the run into the break and lone shadows are no touches |
| the neckline was not drawn | drawn to the last bar, with its two points |

## 2. No look-ahead

The test was written first (`tests/test_crypto_engine2.py`): the calls up to bar t must be the same, to the last figure, when the series ends at t, when it ends at t+50, and when another future follows. It covers complete and forming calls, on made-up walks and drawn patterns.
On real coins: 24 coins on each bar size, a stretch of 700 bars each, cut at three random bars in three ways: 432 cuts, 7,947 calls compared, **0 differences**. A measure that peeks five bars ahead, planted on purpose, is caught.
One flaw came out this way: sums differed in the last digit with the place of the data in memory. Every figure is now rounded to nine decimals.

The other tests: a drawn textbook example of each kind and its twin is found with a quality of at least 75; drawings with each of the audit's faults are refused for the right reason.

## 3. Precision on fresh charts

25 calls a kind (triple top 20: no more exist), half on 4 hours, half daily, by seed. While the rules were set only coins with an even number were looked at; these are from the odd ones. The rules were fixed before the sample was drawn and not touched after.

| Kind | Clean, version 2 | Version 1 | Clean or borderline, 2 | 1 | Calls 2020-24 | On random charts |
|---|---|---|---|---|---|---|
| **bear flag** | **92%** (75-98) | 68% (52-80) | 100% | 92% | 756 | 745 |
| **flag** | **84%** (65-94) | 60% (45-74) | 100% | 98% | 763 | 727 |
| **pennant** | **84%** (65-94) | 60% (45-74) | 100% | 98% | 324 | 138 |
| **rectangle** | **80%** (61-91) | 32% (20-48) | 100% | 60% | 637 | 899 |
| **falling wedge** | **80%** (61-91) | 8% (3-20) | 100% | 38% | 867 | 934 |
| **triple bottom** | **76%** (57-89) | 10% (4-23) | 100% | 38% | 65 | 64 |
| **symmetrical triangle** | **76%** (57-89) | 15% (7-29) | 100% | 42% | 1,670 | 967 |
| **ascending triangle** | **72%** (52-86) | 28% (16-43) | 100% | 68% | 614 | 577 |
| **descending triangle** | **72%** (52-86) | 28% (16-43) | 100% | 65% | 827 | 516 |
| double top | 68% (48-83) | 28% (16-43) | 100% | 68% | 194 | 217 |
| channel up | 68% (48-83) | 40% (26-55) | 100% | 80% | 1,027 | 1,075 |
| triple top | 65% (43-82) | 12% (5-26) | 95% | 48% | 42 | 63 |
| channel down | 64% (45-80) | 35% (22-50) | 100% | 75% | 891 | 1,014 |
| rounding bottom | 64% (45-80) | 25% (14-40) | 100% | 65% | 142 | 257 |
| double bottom | 60% (41-77) | 22% (12-38) | 96% | 57% | 202 | 240 |
| head and shoulders | 60% (41-77) | 20% (10-35) | 100% | 55% | 382 | 375 |
| cup with handle | 52% (33-70) | 25% (14-40) | 100% | 57% | 96 | 129 |
| inverse head and shoulders | 48% (30-67) | 20% (10-35) | 100% | 45% | 553 | 360 |
| rising wedge | 44% (27-63) | 8% (3-20) | 100% | 38% | 1,022 | 989 |
| **all** | **69%** (65-73) | 29% (25-32) | 99.6% | 62% | 11,074 | 10,286 |

(In brackets 95% intervals.) Differences below about 25 points between two kinds mean nothing. Twins share their rules, so falling against rising wedge (80% and 44%) is largely chance: together 62%.

- **What still goes wrong:** one shoulder is only a few bars small (18 of the 23 head-and-shoulders that are not clean); the first leg of a rising wedge is the bottom before it (13); a channel line rests on two touches (16); bowls are ragged or fall into a V (16).
- **Quality says something:** 51% clean below 78 points, 64% to 82, 75% to 86, 86% above. Asking for 82 points would leave about half the calls and lift the clean share to about 79%. Read off this very sample, so to be confirmed on another.
- Bar size makes no difference (4 hours 70%, daily 67%).

**How strict was the eye?** 95 old charts lay unmarked among the new ones. The first audit had called 24 clean, 35 borderline, 36 no pattern; this reading 21, 45 and 29. The same verdict in 60%.
So "clean" is counted as strictly as before, but the line to "no pattern" lies lower, and 0.4% rejected is too good.

## 4. What version 2 makes of the first version's signals

760 signals that the first audit judged (without the tight base). 20 stand too early in a coin's life for version 2.

| Audit's eye | Version 2 on the *old* lines: clean | borderline | dropped | Version 2 with its *own* lines: same name, clean | same name, borderline | nothing of that name | any clean name |
|---|---|---|---|---|---|---|---|
| clean (217) | 74 | 59 | 79 | **64** | 46 | 102 | 83 |
| borderline (257) | 25 | 60 | 165 | 18 | 42 | 190 | 46 |
| no pattern (286) | 8 | 39 | 231 | **5** | 24 | 249 | 33 |

- Of the 87 that version 2 names the same, the eye had called 74% clean and 6% no pattern.
- Same name and clean, of the audit's clean ones: flag 16 of 24, bear flag 10 of 27, pennant 9 of 24, channel up 6 of 16, cup 5 of 10, inverse head and shoulders 4 of 8, channel down 3 of 14, double bottom 3 of 9; triangles 2 of 28, head and shoulders 1 of 8, triple tops and bottoms 0 of 9, rounding bottom 0 of 10.
- **This table is no test.** The tolerances were set with these 760 in view. Both halves of the audit's sample give the same picture (30 of 110 and 34 of 107).
- Why clean ones are lost: the swings do not reach the lines (46), a long stretch without a touch (30), a pause too short for a pennant or flag (16), smaller than the noise (10).

Full table: `stage1/first_version.csv` in the store.

## 5. How often: real, dealt again, random

| Quality at least | Real coins, in 10,000 bars | Same coins, bars dealt again | Random walk | Walk with wild and calm spells |
|---|---|---|---|---|
| all | 85.8 | 79.7 | **117.1** | 94.8 |
| 70 | 82.5 | 76.2 | **110.9** | 90.7 |
| 80 | 53.2 | 46.5 | **65.7** | 55.3 |
| 85 | 25.7 | 21.5 | **26.8** | 23.9 |
| 90 | 4.9 | 3.3 | **2.8** | 3.0 |

- Random walk: 24 steps a bar, 60 walks of 5,000 bars each kind, 292,200 judged bars.
- Judged on real coins: 1.29 million coin bars. Version 1 fired 77,425 times on them, version 2 11,074 times; 96% of its breaks have one name.
- **A pattern found is not a pattern meant.** This is the base rate every later claim has to beat.
- More on real charts than on dealt ones: pennants (324 to 138), symmetrical and descending triangles (1,670 to 967; 827 to 516), inverse head and shoulders (553 to 360). Fewer: rectangles, rounding bottoms. Shapes that narrow need a storm that calms down, and dealing the bars destroys that. It need not mean more than this.

| Calls by year | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| all | 616 | 3,305 | 2,498 | 1,746 | 2,909 |
| quality 80 and more | 379 | 2,013 | 1,618 | 1,100 | 1,748 |
| quality 85 and more | 165 | 951 | 836 | 503 | 856 |

By kind, year and threshold, real and dealt again: `stage1/per_year.csv` and `per_type.csv`.

**Forming patterns** are frequent: on 55 of 154 bars drawn at random one could be seen (36%). Whether they are rightly called has not been measured; 18 are among the owner's charts.

## 6. What is proposed

| | Kinds |
|---|---|
| **into stage 2** | flag, bear flag, pennant, rectangle, falling wedge, triple bottom, ascending, descending and symmetrical triangle |
| **wait for the owner's marks**, shown but not in stage 2 | head and shoulders and its inverse, double top and bottom, triple top, both channels, rising wedge |
| **drop** | cup with handle (52%, 96 cases in five years), rounding bottom (64%, 142 cases; it was admitted only if it reached 70%), tight base (already gone) |

- None of the limits was loosened to save a kind, and none should be.
- Head and shoulders went from 20% to 60% and 48%, and the gross faults are gone: none of 50 was no pattern. What remains is taste about small shoulders. Here the owner's eye decides.
- The rare ones (triple top 42, triple bottom 65 cases) will never carry a test alone.

## 7. For the owner: marking 240 charts

**Open by double-click:** `/Users/wombacni/Documents/tradestrat_quantdesk/data/store/nl_results/crypto_engine2/mark/viewer.html`

- About 40 minutes at ten seconds a chart; stop and go on whenever you like, the browser remembers.
- Keys 1, 2, 3: real pattern, borderline, no pattern. Arrow right: next. N: another name. T: a note.
- The engine's checklist and stage appear after your mark, so that they do not teach you their opinion. The button "Prüfliste zeigen" opens them earlier; the file records that.
- At the end click "Urteile speichern" and put `marks_<date>.json` from the download folder into the folder of the page.
- Mixed and unmarked: 114 calls of version 2 (six a kind, over all qualities), 18 forming ones, 48 signals of version 1 that the audit rejected, 60 windows in which the engine sees nothing. Coin, date and origin are not in the page; `key.json` beside it holds them (please do not open it before).
- Then: `python scripts/nl/tests_crypto_engine2/mark/marks_report.py` prints his precision for both versions, what was missed, the agreement with the agents' readings, and which conditions separate his "real" from his "not".

Checked in a browser over a local address: all 240 charts draw, marks survive, the exported file is complete and is read by the report. Last bar shown: 21 December 2024. Size 1 MB. Not checked: opening by double-click itself.

## 8. What remains uncertain

- **One reader, and not a blind one:** the same agent wrote the rules and judged the charts.
- 25 charts a kind. Intervals are 30 to 40 points wide; whether a kind at 72% or one at 68% passes is partly luck. The plan asks for 60 a kind before anything is frozen.
- Recall is known only against version 1's own signals. The 60 empty windows will give a first figure from the owner.
- The stage is counted, not verified.
- Limits in the checklist are the agent's reading of the textbooks, set by eye on the even coins and on the audit's charts.

## Files

- Code: `detect2.py` (rules), `made_up.py` (drawings, walks), `coins.py`, `measure.py`, `first_version.py`, `fresh.py`, `sheets.py`, `render2.py`, `mark/` in `scripts/nl/tests_crypto_engine2/`; tests in `tests/test_crypto_engine2.py`.
- With prices, in the store only (`nl_results/crypto_engine2/`): `stage1/` (all calls, tables, `fresh/` with the 48 sheets and the marks), `mark/`.
- Again, with `ENGINE2_RULES=stage1`: `measure.py all` (first, since saved calls are only read by the code that made them), `ahead`, `walks`, `tables` (about 30 minutes together, three processes); `first_version.py`; `fresh.py report`; `mark/build.py`.
