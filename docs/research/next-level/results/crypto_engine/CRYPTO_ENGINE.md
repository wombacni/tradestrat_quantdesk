# The chart engine on coins: patterns are seen coming, and it earns nothing

27 December 2026. Exploratory, no tier. 52 tests on later prices and 12 on the shape of charts, all fixed before the run. Spot coins of the Binance archive, dead ones included;
rules judged on 2020 to 2024, the engine on 2022 to 2024. Nothing after 31 December 2024 was read. Plan with every definition: `../../prereg/crypto_engine.md`, amended on 27 December for token swaps.
1 bp (basis point) = 0.01%. "Bar" = 4 hours or one day.

## The answer

**None of the 52 tests on prices passes, and none is even left after the control for false finds.** The smallest p is 0.029; the first test of 52 needs 0.0019. Four p-values lie below 0.05, where luck alone gives two to three.

**1. Does the engine recognise patterns early in a way that makes money after costs? No.** On 4-hour bars the coins it likes best earn exactly what comparable coins earn (-0.2 bp in 20 hours) before costs, and 24 bp less after them.
This test had the power to see 13 bp. On daily bars: +12 bp before and -7 bp after costs, open in both directions.

**2. Do volume and the balance of buyers and sellers add anything? Not shown.** The same engine without them earns the same (difference 0.8 bp on 4-hour bars, where 4 bp would have been seen).
Breaks after accumulated buying do no better than others (-10 bp on 4-hour bars, p 0.45).

**3. Do patterns work better in small coins? No sign of it.** After a bullish or range pattern on 4-hour bars small coins earn 3 bp less than their class, large ones 7 bp more, both within chance. A round trip costs about 28 bp in small coins and 24 in large ones.

**4. Is early better than waiting? Not shown, and the hint has a dull reason.** "Early minus waiting" is above zero in all six tests. But the early purchases lose money themselves after costs, in all six groups. They look good only because buying the *finished* pattern lost more.

**5. The locked years 2025 and 2026 should stay closed for this test.** There is no rule to read them with.

**The engine does see patterns coming, and that means nothing for money.** It names forming patterns better than plain numbers in all four groups on both bar sizes. On made-up prices without any effect it did so too, in 95% to 100% of the markets.
A half-drawn triangle is likely to become a triangle, whatever the price does next.

## Did the run do everything? Yes

It took 3 hours where 7 to 8 were projected. Nothing was left out:

| | Planned | Done |
|---|---|---|
| tests | 52 + 12 | 52 + 12 |
| pre-trained networks (3 windows; engine 3 seeds, engine without signed volume 2) | 15 | 15 |
| January fits (2 bar sizes, 3 years; 5 and 2 seeds, one more each for the second learning rate) | 54 | 54 |
| monthly updates (11 months, 3 years, 2 sizes, 7 seeds) | 462 | 462 |
| coin-bars, 4 hours and daily | 1,105,518 and 184,646 | exactly the count made before the run |

**Why it was faster:**

- **Training stopped early, as the plan allows.** Pre-training may take seven passes and ends when two passes bring no gain. It took 3 to 5: 60 passes instead of 105. The best state was mostly that of the first or second pass.
- **The chip had no other work** and did about 6,500 charts a second instead of the 5,300 measured before (my arithmetic).
- Everything after the networks took 13 minutes instead of the 1.5 hours set aside. No book had to be built, since nothing passed.

**No old fit was used.** All 489 files carry the data version `4284c263`; the first was written at 04:34, after the start at 04:26. The five networks of the stopped first attempt lie apart in `fits_stopped_2026-12-27_fe92662f`. The log holds one warning, a harmless one about a read-only table.

## Verdicts

| Family | Tests | In the set | Pass | Best test: bp, p |
|---|---|---|---|---|
| **R1** single patterns | 14 | 0 | 0 | hammer, daily: -130, 0.10 |
| **R2** what the true balance adds | 6 | 0 | 0 | volume surge, daily: +313, 0.053 (no power) |
| **V** price levels | 12 | 0 | 0 | thin air above, 4 hours: -41, 0.039 |
| **G** groups of patterns | 8 | 0 | 0 | bearish, daily: -50, 0.39 |
| **E2** the engine's picks after costs | 2 | 0 | 0 | daily: -7, 0.78 |
| **E3** the same against all coins in a range | 2 | 0 | 0 | daily: +13, 0.34 |
| **S** what signed volume adds to the engine | 2 | 0 | 0 | 4 hours: +0.8, 0.31 |
| **F** early against waiting | 6 | 0 | 0 | continuation, daily: +253, 0.029 (no power) |

All of the plan's six falsifiers are met: patterns, balance, levels, forecasting the break, signed volume in the engine, early against waiting. Each reads "not shown with these data and tools".

**The three statements of the engine**

| | 4-hour bars | Daily bars |
|---|---|---|
| **E1, geometry** (described only, says nothing about prices): forming patterns, error below plain numbers | 2.3% to 6.2% | 2.7% to 5.1% |
| E1: which way a range breaks (Brier score, lower is better), engine / plain numbers | 0.2037 / 0.2027 | 0.2033 / 0.1977 |
| **E2:** best fifth, bp after costs (before) | **-23.7** (-0.2) | **-7.3** (+12.5) |
| **E3:** best fifth minus all coins in a range, after costs (before) | -5.8 (+2.7) | +12.6 (+14.3) |

**Did the networks learn more than simpler tools?**

- **Than plain numbers** (E0, a regression on 18 figures such as past returns, volume and place in the range): about the shape, yes. About the direction of a break, no: they are slightly worse on both bar sizes.
- **Than trees on the same figures** (described): no. The trees' picks lose 25 bp on 4-hour bars and 16 on daily ones.
- **Than the balance alone:** knowing who bought and sold does not improve even the plain forecast of the break (change in the error: 0.000002).
- The direction *is* well forecast, by both: of the top tenth of forecasts 79% broke upward, of the bottom tenth 15%. A price just under the edge crosses it more often, because it is close. That earns nothing.

## Recomputed with own code

The run kept its networks and not its forecasts. I ran the stored 4-hour and daily networks again on the processor, on charts cut by own code. All 109,947 forecasts in the run's explanation records came out the same within rounding (0.001).
Universe, classes, betas, fills, costs, picks, pairing and chance figures are own code. The pattern detectors are the run's; five signals were found again independently (below).

| Test | Run: bp, p | Own: bp | Own p, blocks of time | Own p, coins dealt again | Events, run / own |
|---|---|---|---|---|---|
| Early minus waiting, continuation, daily | 253.2, 0.029 | 252.0 | 0.027 | 0.004 | 23,049 and 333 / 23,053 and 334 |
| Enters thin air above, 4 hours | -40.7, 0.039 | -40.7 | 0.018 | 0.066 | 1,080 / 1,080 |
| Early minus waiting, range, daily | 81.9, 0.043 | 81.8 | 0.021 | 0.048 | 23,049 and 2,113 / 23,053 and 2,113 |
| Early minus waiting, continuation, 4 hours | 29.0, 0.046 | 29.2 | 0.043 | 0.013 | 139,812 and 2,858 / 140,658 and 2,859 |
| Volume surge at the break, daily | 312.6, 0.053 | 312.5 | 0.061 | 0.010 | 365 and 2,092 / 365 and 2,092 |
| Early minus waiting, reversal, daily | 64.8, 0.081 | 64.7 | 0.076 | 0.072 | 23,049 and 1,826 / 23,053 and 1,827 |
| Early minus waiting, reversal, 4 hours | 8.1, 0.187 | 8.2 | 0.193 | 0.079 | 140,631 and 13,420 / 140,655 and 13,421 |
| Early minus waiting, range, 4 hours | 6.0, 0.180 | 6.0 | 0.138 | 0.171 | 140,632 and 14,969 / 140,656 and 14,973 |
| *control:* E2, 4 hours | -23.7, 1.000 | -23.7 | 1.000 | not repeated | 5,370 / 5,370 |
| E2, daily | -7.3, 0.783 | -6.9 | 0.780 | not repeated | 916 / 916 |
| *control:* E3, 4 hours | -5.8, 0.992 | -5.8 | 0.993 | not repeated | 5,370 / 5,370 |
| E3, daily | 12.6, 0.341 | 12.9 | 0.347 | not repeated | 916 / 916 |
| S, 4 hours | 0.8, 0.309 | 0.9 | 0.294 | not repeated | 5,370 / 5,370 |
| S, daily | 2.1, 0.396 | 2.3 | 0.414 | not repeated | 916 / 916 |
| Accumulated buying, 4 hours | -10.1, 0.447 | -10.1 | 0.453 | 0.299 | 7,837 and 10,744 / 7,838 and 10,745 |
| Tight base, 4 hours | -4.4, 0.569 | -4.5 | 0.586 | 0.425 | 16,226 / 16,228 |
| Hammer, daily | -129.8, 0.100 | -130.6 | 0.093 | 0.108 | 372 / 373 |
| Support broken, 4 hours | -27.7, 0.229 | -27.8 | 0.125 | 0.233 | 3,144 / 3,145 |

**The code did what the plan says.** The small differences in events come from 20 coin-days (of 184,646) that my eligibility lets in and the run's does not.

- **Detectors:** own versions of tight base, hammer, volume surge and accumulated buying agree on every bar. "Thin air above" agrees on all 222 daily signals; on 4-hour bars 1,219 are the same, of 1,223 in the run and 1,226 of mine.
- **Nothing uses a later bar.** I replaced every price and volume after 15 June 2023 by noise and cut all charts again. 735 million values from before that moment were compared, forecasts included: none differs.
- **Token swaps:** each piece of a swapped coin is a coin of its own, and the first signal of a new piece comes at least 29 days after the swap. No pattern window spans one. Among the price jumps beyond threefold that are left are known events (LUNA, FTT, DOGE); I did not trace the others.

## Probes

Nothing survived, so there was no find to break. The five strongest were probed all the same, as a check on the hints:

| bp | Early, continuation, daily | Thin air, 4 hours | Early, range, daily | Early, continuation, 4 hours | Volume surge, daily |
|---|---|---|---|---|---|
| as tested | 252 | -41 | 82 | 29 | 313 |
| entry one bar later | 208 | -38 | 83 | 33 | 272 |
| double costs (early and waiting both pay them) | 253 | no book | 82 | 29 | no book |
| large coins | 282 | -42 | 28 | 43 | -89 |
| middle coins | 114 | -8 | 111 | -11 | 817 |
| small coins | 354 | -54 | 94 | 43 | 435 |
| 2020 |  | -16 |  |  | 466 |
| 2021 |  | -35 |  |  | 820 |
| 2022 | 0 | -104 | 24 | 56 | 221 |
| 2023 | 253 | -11 | 154 | 5 | -127 |
| 2024 | 423 | -18 | 68 | 26 | 205 |
| without the best month | 216 | -36 | 71 | 23 | 162 |
| without the best 1% of the first side | 154 | -23 | 31 | 1 | 24 |
| without the best 1% of both sides | 251 | | 82 | 27 | 123 |
| the same signals moved in time, mean | 50 | -14 | 7 | 4 | 14 |
| moved signals at least as far out | under 1% | 20% | 6% | 4% | 6% |

- **The four early and warning hints are fairly steady, and still open nothing.** None is in the set, and "early" also needs early purchases that pay on their own. They do not (next table).
- **Thin air above** says that such a break is followed by *lower* returns. That is a warning at most, half of it comes from 2022, and on perpetuals it is -10 instead of -41 (run). Signals moved in time do as well in 20% of trials.
- **The daily volume surge** has no power (it needs 636 bp). It is negative in large coins and in 2023, and its median event does worse than that of the other breaks.

**Why "early" looks better than "waiting".** Each side bought on its own, own figures (in brackets one standard error):

| Bought alone, bp against the size class | Early, before costs | Early, after costs | Finished pattern, before costs | Finished pattern, after costs |
|---|---|---|---|---|
| continuation, 4 hours | 14 | -12 (+/- 5) | -15 | -41 (+/- 16) |
| reversal, 4 hours | 3 | -24 (+/- 4) | -6 | -32 (+/- 6) |
| range, 4 hours | 7 | -19 (+/- 4) | 1 | -25 (+/- 5) |
| continuation, daily | 4 | -21 (+/- 19) | -241 | -267 (+/- 102) |
| reversal, daily | 6 | -21 (+/- 27) | -59 | -85 (+/- 43) |
| range, daily | 13 | -13 (+/- 20) | -69 | -95 (+/- 31) |

- **All six early purchases lose after costs,** clearly so on 4-hour bars. The plan asks for an early book that pays; none does.
- **The finished daily patterns did worse than comparable coins even before costs.** Not buying them is what "early" wins by.
- One figure stands out: early continuation on 4-hour bars gains 14 bp before costs. It was not a planned reading, and a round trip costs 26.

## Small coins

Bullish and range patterns together, ten bars, against the other coins of the same size class, before costs (own figures, described only):

| | Large | Middle | Small | Small minus the others |
|---|---|---|---|---|
| bullish and range patterns, 4 hours | 7 | 6 | -3 | -6 (+/- 9) |
| five shapes, broken after accumulated buying, 4 hours | 3 | 10 | -36 | -46 (+/- 23) |
| five shapes, broken on a volume surge, 4 hours | 6 | 43 | -14 | -42 (+/- 30) |
| bullish and range patterns, daily | 4 | -47 | -6 | 9 (+/- 60) |
| five shapes, broken after accumulated buying, daily | 224 | -41 | -21 | -91 (+/- 201) |
| five shapes, broken on a volume surge, daily | -68 | 766 | 367 | -46 (+/- 397) |

- **Small coins, with few professionals, are not where patterns work.** Broken on accumulated buying they did worst (-36 bp against their class). As one of many splits that proves nothing, but it points against the hope.
- The engine's picks lose 28 bp after costs in middle and 23 in small coins; in large ones they come out at +2.
- Size here means trading volume. Who trades a coin is not known.

## What the owner's hypothesis looks like now

The owner holds that patterns arise from a changing balance of buyers and sellers, and that a break after accumulated buying carries on. On stocks the balance was guessed; here it is known.

- **A break after ten bars of net buying** against one after net selling: -10 bp on 4-hour bars (p 0.45), +109 on daily ones (p 0.39, no power).
- **Heavy buying in the breaking bar itself:** -2 bp (4 hours).
- **For the engine** the balance is worth 0.8 bp a pick, and nothing for telling which way a range breaks.
- In `crypto_map` more buying among fallen coins was followed by small gains. There it had no pattern attached and did not pay either.

## Tests without power

"No power" means the test could not have seen an effect of 100 bp (4 hours) or 200 bp (daily).

- **The 16 named before the run** stay on the list by the run's own error figures. 4 hours: cup, flag. Daily: cup, flag, hammer, double bottom, triangle, engulfing; buying at the break, surge; break, broken support, rejection, bounce, thin air above; early continuation.
- **Five join them:** bounce off a support on 4-hour bars (needs 106 bp), daily tight base (245), daily accumulated buying (479), daily continuation (508) and daily bearish patterns (201, just over the line).
- **On daily bars hardly anything was asked.** Of 20 rules only three have power: leaves the busiest zone, bullish reversal and range patterns. The falsifiers on patterns, levels and balance rest on the 4-hour bars.
- **Too few events, p = 1:** daily cup (9), flag (54), bounce (85).
- **The selling climax** cannot be judged here. It is one of eleven members of a group, and on made-up markets a planted recovery of 4% after it was not found once.
- **Well asked:** the engine on 4-hour bars (E2 sees 13 bp, E3 11, S 4) and the groups there (21 to 68 bp). A gain that would pay for a round trip of 24 to 30 bp would have been noticed in E2.

## What follows, by the plan

- **No book, no rule, no read of 2025 and 2026.** Nothing goes on the common list of `crypto_map`.
- **The line of chart patterns rests** until there is a new *kind* of information, not a new network. The plan says so for this outcome. After 86 tests on stocks and 52 on coins the answer is the same.
- Thresholds are not tuned on this result.
- **The engine stays a tool for looking at charts.** It is good at that.
- "Finished bullish patterns are followed by lower returns" was seen on daily bars. By the plan a lower return is a warning and opens no route, and it is not in the set.

## The viewer

One page for the owner's machine only, 1,152 real examples: `<store>/nl_results/crypto_engine/explain/viewer.html` (42 MB, open with a double click). It shows the candles with volume, bought minus sold, levels, the patterns with their lines, the
engine's probabilities and how they built up over 20 bars, and which bars moved the forecast. Checked: every example ends at its decision bar; what came later appears only after a click and is marked "unknown to it"; the last bar ends with 31 December 2024.
Similar charts may be of a later date than the example and are labelled so. The prices are licensed: the page never goes into git or onto the site.

## Deviations and remarks

1. The run was started twice. The first start, on tables with the token-swap error, was stopped during pre-training before any test (amendment of the plan).
2. `tests.csv` calls all tests "open". The plan's "no power" is applied here, by hand.
3. The engine makes no picks where fewer than ten coins are in a range. That leaves 5,370 of 6,576 test bars on 4-hour bars and 916 of 1,096 days.
4. "Early" and "waiting" are not equally large: about 23,000 early purchases against 333 finished continuation patterns on daily bars. The pairing by month weighs by the smaller side, as planned.
5. `clusters.json` held one daily "cluster" that was a single chart, so the scaled price path of one coin. I took its series out of the repository copy; the full file lies in the store beside the viewer.
6. On daily bars 11 of the 31 patterns were too rare to be learned (4 hours: the cup alone). Early continuation there means the ascending triangle and the volume surge only.
7. The records number 1,152 instead of about 1,200: rare patterns had fewer signals to show.

## Limits

- One exchange, three test years for the engine, one factor behind nearly all coins. The two bar sizes share the same months.
- A "pattern" is what the written definitions say. Orders are assumed small.
- **Not recomputed:** the regression on plain numbers, the trees, the geometry table, the perpetuals, days cut at noon, the clusters, and the detectors of the remaining patterns. The random dealing for E2, E3 and S was not repeated, since two of them lie below zero and none is near the set.
- Tables of the recomputation: `recheck/`; code: `scripts/nl/tests_crypto_engine_recheck/`.
