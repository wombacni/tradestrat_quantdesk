---
id: crypto_engine2
title: "DRAFT, not frozen. Crypto chart engine, second version: patterns a reader accepts, with the pressure and the zones behind them, judged against geometry"
team: "design by a design agent on the owner's order of 27 Dec 2026; rulings by the lead are missing (last section); line: crypto; parent crypto_engine (amendment A13)"
published_evidence:
  - "No paper was opened for this draft. Entries come from note 12 of the desk, from abstracts or search summaries read on 27 Dec 2026 (marked), or are own results"
  - "Own audit of the parent, 27 Dec 2026: 28% of its chart patterns are clean to a strict reader (one artificial reader); random charts give as many patterns; clean ones do no better than a plain breakout"
  - "Own result, crypto_engine: 0 of 52 price tests. A break after net buying against one after net selling: -10 bp, p 0.45. Signed volume adds 0.8 bp to the engine's picks"
  - "Garzarelli and others 2014 (abstract): FOR zones. Stock prices turn at past levels more often than they cross them"
  - "Osler 2002 (text, note 12): levels matter for hours and not for days"
  - "Cont, Cucuringu, Zhang 2023 (text, note 12): AGAINST the gauge at these horizons. Order flow forecasts for minutes, before costs"
  - "Barucci and others 2023 (search summary): AGAINST the gauge on daily bars. Order flow of coins acts within an hour, not over the day"
  - "Note 12 found no study showing that a consolidation breaks in the direction of accumulated signed volume"
role: alpha
universe: "as crypto_map: spot coins above the floor, point in time, dead ones included"
dataset: "ext/crypto_archive [crypto_archive@4284c263]; USDT in USD from ext/crypto (Kraken daily)"
dev_start: 2020-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "a strict reader for recognition; for forecasts a plain break of the 20-bar extreme without a pattern, the coin's own usual share, zones moved to random distances, and random charts of the same bars; for money the other coins of the same size class after costs"
factors: []
headline: grid_average
grid: {}
costs: {bps: 10, borrow_bps: 0, financing_spread: 0.025}
cash: zero
sizing: "none in the tests; a book only for what passes tier (iii): picks at equal weight in overlapping slices, long only, no leverage"
ppy: 365
max_tier: C
falsified_if:
  - "the engine shows patterns a reader accepts: not shown for a pattern with fewer than 42 of 60 fresh charts accepted or more than 6 rejected; not shown for the engine if that holds for more than half of its patterns"
  - "a clean pattern says more than a plain breakout: not shown if no test of F1 passes"
  - "the engine foresees the side of the break beyond geometry: not shown if no test of F2 passes"
  - "pressure before the break tells its side (the owner's claim): not shown if no test of F3 passes"
  - "reversal zones turn the price: not shown if no test of F4 passes"
  - "it pays: not shown if no test of M passes"
---
# crypto_engine2: patterns a reader accepts, and what is behind them

> **Replaced on 27 December 2026 by [`crypto_engine2_stage2_DRAFT.md`](crypto_engine2_stage2_DRAFT.md),** written after the owner's first marks. Kept as it was.
>
> **DRAFT, not frozen, 27 December 2026.** No code of this version exists beyond the audit, nothing was run, nothing may be run on it. It lies here and not in `next-level/prereg/`, where a draft adds a failing case to
> `bench/tests/test_programme.py` and would be swept up by `bench.prereg freeze-all`. Its front matter passes the parser; it moves there as `crypto_engine2.md` when it is ready to freeze.
> Numbers marked (open) wait for a ruling or for the owner's marks. Design with reasons: [`DESIGN.md`](DESIGN.md); audit: [`AUDIT.md`](AUDIT.md).

**Second version under amendment A13.** Parent: `crypto_engine`. **The one stated change: what counts as a pattern.** The parent took the output of threshold rules for patterns; here a shape counts if it passes a reader's checklist. Pressure (F3) and zones (F4) are new questions beside it, with
their own readings, and change nothing in the pattern part (ruling needed, D2).

**Not blind.** The parent, `crypto_map` and `crypto_models` have read 2020 to 2024. The audit has seen what followed clean and rejected patterns in these years: F1 is a repetition. A pass is a hint for the owner, no proof. 2025 and 2026 stay locked.

**Question.** (i) Does the engine show what a strict chart reader would accept? (ii) Does a pattern, its pressure or a zone foretell the next move beyond what the shape gives by itself? (iii) Does it pay?

**Prior.** Recognition for at least ten patterns 0.65. Any test of F1 to F4 passes 0.20. Any test of M 0.03.

## 1. Unchanged from the parent

Data, eligibility, size classes, costs, fills (close of the bar after the signal bar), 4-hour and daily bars, units (week, month) and blocks: by import of the shared base. Bitcoin leaves everything on volume in its months without fees. A signal needs the bar of t; everything it uses ends at t.

*Range (r):* median bar range (log, high over low) of the 60 bars to t-1.

## 2. Patterns

- **Search:** swings of 1.5, 2.5, 4 and 6 r on highs and lows; 12 to 120 bars; tops and bottoms from the last three or five swings, lines by least squares through the last two to four swing highs and lows (closes may pass them by 10% of the width), flags from the steepest run of the last 21 bars.
- **Kinds (16):** head and shoulders, double, triple and their inverses; ascending, descending and symmetrical triangle; rising and falling wedge; channel up and down; rectangle; flag, bear flag, pennant; cup with handle. Rounding bottom and tight base only as (open).
- **Checklist and grade:** `config/research/crypto_engine2.yaml`. Clean: every necessary condition met. Borderline: at most two missed, none by more than a quarter. Score: mean share of each condition reached, usual conditions at a third of the weight. The numbers are those of the audit; one further change
  is allowed, from the owner's marks alone, before the freeze (open).
- **One break, one name:** of all shapes on the same side within three bars the one with the highest score. Silence of ten bars after it.
- **Stages** as in the design; "complete" only after a close beyond the line.

## 3. The common yardstick

*Way first:* from the close of the bar of t, does the price reach +2 r before -2 r (highs and lows), within 20 bars; neither counts a half. Both goals are equally far, so the shape and the place in it give 50%.

*Random charts:* every bar replaced by one drawn with replacement from the same coin and stretch (20 days on 4-hour bars, 60 on daily ones), the stretch's drift removed. In a test year only bars of earlier years are drawn.

## 4. Tests

**Tier (i), recognition. No p-value, fixed bars.** 60 fresh charts for each kind, by seed, half on each bar size, none of the audit's or the owner's marked ones. Judges: the owner (20 of them) and one agent that has written no part of the engine; neither sees score, probability or what followed. Where both judged and
differ, the owner counts.

| | Bar |
|---|---|
| R1, each kind | at least 42 of 60 clean, at most 6 "not a pattern" |
| R2 | at least 60% of what the owner marks on 200 random windows is found within three bars, same side |
| R3 | stage right in 80% of 100 forming cases |

**If R1 fails for more than half of the kinds, tiers (ii) and (iii) are not run** (open, D3). Otherwise they run on all clean patterns of the kinds that hold.

**Tier (ii), forecast without money: 16 tests.** Every test on 4-hour and on daily bars.

| | Test | Reading | Count |
|---|---|---|---|
| **F1** | clean patterns against plain breaks (first close beyond the extreme of 20 bars, no clean pattern within three bars), in each of four families: channels; triangles, wedges, rectangles; tops and bottoms; flags, pennants, cup | way first in the direction of the break, difference inside the same week or month, side and size class; one-sided | 8 |
| **F2** | the model at the last forming stage | squared error of "up first" against the coin's own share of the year before; one-sided; 2022 to 2024 | 2 |
| **F3** | the gauge at the last forming stage: top minus bottom third of the year before | share "up first"; read both ways | 2 |
| **F4** | approaches to zones: (a) the zones against the same zones moved 2 to 4 r at random, (b) the strongest against the weakest third | 1.5 r back before 1.5 r beyond, within 20 bars; one-sided | 4 |

*Gauge:* plain mean of pressure, divergence, absorption and last push (design, section B), each as a rank among the coin's own past 60 windows of the same length; up to the bar before t.
*Zones:* three separate turns within one range of price in 250 bars; peaks of volume by price; the 250-bar extremes. Strength: mean rank of turns, rejection, volume, freshness, both-sidedness.
*Model of F2:* logistic regression and boosted trees on about 30 figures, mean of the two, fitted each January on what is known, 120 bars and the horizon apart. No network in this plan. Percentages are shown with those of the same model on random charts.

**Tier (iii), money: 4 tests.** M1: bought at the break of a clean pattern in the best third by score. M2: bought at the last forming stage where model and gauge both point up. Held 10 bars, fill one bar late, against the other coins of the size class, after 10 bp a side and the half-spread; one-sided. Both must also beat
the plain break after costs.

## 5. Statistics and verdicts

- p: the larger of a placebo and a circular block bootstrap (4 weeks, 3 months). Placebos: F1 the word "pattern" dealt again among breaks of the same unit, side and class; F2 forecasts dealt among cases of the same unit; F3 bought minus sold dealt again among bars of the same third by return, inside the window; F4 the
  moved zones, 200 draws; M as in the parent.
- Benjamini-Hochberg at 10% over the 16, and apart over the 4.
- **Won, tier (ii):** in the set; at least three points (F2: error lower by 1%); same sign in four of five years (F2: all three) and two of three size classes; and not "won" on more than 5% of made-up markets.
- **Passes, tier (iii):** the five-point standard of `crypto_map`, section 6.
- Below 100 events, or 30 weeks or 24 months with events: p = 1, still counted. A test that needs more than six points (tier ii) is reported as "no power".

*Power, from the audit's errors (one test alone, 80%):* all clean patterns 3 points on 4-hour bars, 6 daily; channels 6 and 13. To be replaced by the noise check.

## 6. Noise check before the freeze

40 made-up markets of the shared base through search, checklist, gauge, zones, models and all 20 tests. At most 15% of markets with a find in either family, at most 8% of p below 0.05. *Planted:* 3 and 6 points of "way first" after clean channels; the same for the gauge; zones that turn the price in 6 points more cases.
The run does not start if six points are found in fewer than 3 of 5 markets for F1 channels (4-hour bars), F3 and F4. The share of clean patterns on made-up markets is reported beside that on real ones: **about the same is expected, and is no failure.**

## 7. What follows, fixed now

| Outcome | What it is called and what is done |
|---|---|
| R1 (at least ten kinds), R2, R3 hold; nothing in tier (ii) | **reading aid:** the viewer shows shape, grade, stage, zones and usual shares, and no direction |
| the same and something in tier (ii) is won | **reading aid with foresight:** the winning reading may be shown with its size beside the 50% |
| something in tier (iii) passes | the owner decides on one read of 2025 and 2026; no book before |
| R1 fails | the engine stays closed; the line rests |

No threshold is tuned on the result. The owner's marks are used for recognition only.

## 8. Limits

- Third time the same family of patterns is tested by the desk (86 and 52 tests before). F1 repeats a question on years in which a hint was seen.
- One owner, one agent as readers. A strict reader is still a taste.
- The checklist was written from memory of the textbooks and corrected on the audit's sample.
- Takers' volume says who was in a hurry, not who was right. Resting orders are not seen.
- Coins move together; 4-hour and daily bars share the same months.

## Rulings needed before the freeze

| | Point | Proposed |
|---|---|---|
| D1 | the parent's plan let the line rest "until there is a new kind of information" | the owner's order under A13; new are readers' marks and volume against the movement |
| D2 | one change at a time | one plan, families counted apart |
| D3 | stop after tier (i) if R1 fails for more than half | yes |
| D4 | the owner marks 200 charts before the build | yes |
| D5 | rounding bottom, tight base | in, if they reach 42 of 60; else out |
| D6 | the money tier | four tests |
| D7 | borderline patterns | shown as such, in no test |
