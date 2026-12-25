---
id: crypto_engine
title: "Crypto, part three: the chart engine on coins, 4-hour and daily bars, with the true balance of buyers and sellers"
team: "lead (rulings by the lead, design by a design agent), on the owner's orders of 25 Dec 2026; line: crypto; parent chart_patterns (amendment A13), shared base: crypto_map"
published_evidence:
  - "No paper was opened for this plan. Entries come from notes of the desk (note 12 says how each source was read) or from memory, and are marked so"
  - "Own result: chart_patterns on US small caps. None of 86 tests about later prices passed; the engine did see patterns forming better than plain numbers did. Breaks of a resistance were followed by lower returns"
  - "Lo, Mamaysky, Wang 2000 (abstract): patterns carry some information; the abstract claims no trading profit"
  - "Osler 2002 (text): FOR the owner's order clusters. Stop-loss orders behind levels speed currency trends up, for hours and not for days"
  - "Llorente and others 2002; Barardehi and others 2022 (excerpt; text): AGAINST a breakout on heavy buying. Much one-sided volume is price pressure that is undone"
  - "A replication of the picture network on 662 coins (project page, not reviewed): FOR. 0.71 after 50 bp a side, mostly from selling short"
  - "Note 12 found no study showing that a consolidation breaks in the direction of accumulated signed volume"
role: alpha
universe: "as crypto_map: spot coins above the floor, point in time, dead ones included"
dataset: "ext/crypto_archive [crypto_archive@PENDING: the version code is written here and into the config by amendment before the run]; USDT in USD from ext/crypto (Kraken daily)"
dev_start: 2020-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "the other coins of the same size class at the same moment (e1), the same net of beta (eb), the same fifth of own past return (e2); for the engine the plain numbers of E0; for the signed volume the same engine without it; for books the equal weight of the same size classes"
factors: []
headline: walk_forward
grid: {}
costs: {bps: 10, borrow_bps: 0, financing_spread: 0.025}
cash: zero
sizing: "none in the tests; books of what passes hold the picks at equal weight in overlapping slices, long only, no leverage"
ppy: 365
max_tier: C
falsified_if:
  - "chart patterns say something about later prices of coins, in either direction: not shown if no test of R1 and G passes"
  - "the balance of buyers and sellers tells good breaks from bad ones (the owner's claim): not shown if no test of R2 passes"
  - "price levels matter: not shown if no test of V passes"
  - "a pattern breaks one way with higher probability when one side has been pushing: not shown if plain numbers with the true balance do not forecast the exit better than without it"
  - "the engine reads the exit better than plain numbers do: not shown if its Brier score is not better than that of E0 in the geometry set"
  - "forecasting the break pays: not shown if E2 and E3 do not both pass on one bar size"
  - "true signed volume makes the engine better: not shown if neither test S passes"
  - "seeing a pattern early beats waiting for it: not shown if no group passes the early test"
---
# crypto_engine: does the chart engine work on coins, and does the true balance help it?

**Status.** Draft of 25 December 2026, not frozen. No price was read. Second version of `chart_patterns` under amendment A13. **The one stated change:
the market.** With it comes the one input stocks did not have, the side of every trade. What had to be adjusted for it is listed in section 1; the
readings are also changed where the parent's result showed a weakness (two-sided rules, weights by event). Exploratory, no tier. Data, eligibility,
size classes, costs, orders, ends and readings are sections 1 to 4 of `crypto_map`, by import.

**Question.** On stocks the engine saw patterns coming and learned nothing about prices from them. The owner holds that patterns arise from a changing
balance of buyers and sellers around levels where orders cluster, and that a pattern then breaks one way with higher probability. On stocks that
balance had to be guessed from the direction of half-hour bars. Here it is known. So: (1) do patterns, levels and breaks say something about later
prices of coins, in either direction; (2) does the true balance tell good breaks from bad; (3) does the engine profit from it; (4) does early beat
waiting?

**Order and purity.** Third in the programme, run whatever the first two find, frozen before the first run of the first part. It takes the shared
tables, costs and made-up panels, no result. It does not depend on `crypto_models` and may be built beside it.

**Closest entries.** `chart_patterns` (parent), `trend_restart`, `qm_breakout`, `path_shape`, B3 and B5 of `crypto_map`.

**Prior.** Any test of the 40 rules passes: 0.15. One that pays after costs: 0.05. The balance splits breaks (R2): 0.12, in the owner's direction
0.05. The true balance improves the forecast of the exit: 0.35. The engine beats E0 on the exit: 0.30. Formation better than E0 for some group: 0.95
(it was so for all four). Both price tests E2 and E3 on one bar size: 0.05. Early beats waiting: 0.06. **A tradable rule in the end: 0.05.**

## 1. What is reused and what changes

| Part of `chart_patterns` | Reused | Changed |
|---|---|---|
| `patterns.py`, `library.py`, `levels.py`: 7 patterns, 30 of the library, zones, volume by price | the code; all lengths, in **bars** instead of sessions | percent thresholds (section 2); three gap patterns dropped, a market that never closes has no gaps: breakaway gap, exhaustion gap, filled gap; added: a support broken downward |
| `targets.py`: range, exit within 21 bars, move after the exit, formation within 10 and 21 | all | returns against the size class; the balance |
| `balance()`: volume of rising minus falling half-hours | the place in the network and in E0 | **replaced by bought minus sold by takers over all volume,** per bar, for its last quarter, and its running sum inside the range |
| `models.py`: `Engine`, `SeriesNet`, training, ridge, logistic, trees | sizes and losses | one more channel in both trunks (share bought by takers); fine bars of another number |
| half-hours, 13 a session, 10 sessions | the second trunk | 4-hour bars: 8 half-hours each for 10 bars; daily bars: 24 hours each for 10 days. Always complete, so the coverage rules fall away |
| pre-training on S&P 500 charts | the idea | on **1-hour charts of the same coins** inside the training window |
| `walk.py`: gap, choices, shelf of finished fits | all | monthly updates (section 4) |
| `evaluate.py`: placebo, bootstrap, neutral forecast, Brier, early against waiting, families | the functions | classes for thirds; units and event weights of the map; two-sided rules |
| `explain.py`, `viewer/`, `EXPLAIN.md` | the records and the page | section 6 |
| readers L1 to L3 | not run again | L1 to L3 found nothing and `crypto_models` has its own network on raw bars |

## 2. Bars and thresholds

*Bars:* **4 hours** (closing at 00, 04, 08, 12, 16, 20 UTC) and **daily** (00:00 UTC). Each bar size is a study of its own: own signals, own engine,
own tests. The end of a day is a convention in a market that never closes: daily patterns on days cut at 12:00 UTC are shown beside.

*Fill:* close of the bar after the signal bar, as in the parent and as the desk's rule asks: 4 hours or a day later. Beside: one hour after the signal
bar. *Horizon:* 10 bars (40 hours; 10 days), beside 5 and 21.

*Percent thresholds.* The parent's thresholds (a pole of 15%, a cup of 12% to 35%, a fall of 10%) were set for stocks. A coin moves roughly three
times as much in a day and about as much in 4 hours (rough figures, to be replaced by the count). So the logarithm of every percent threshold is
multiplied by u / u0. u: the coin's median bar range (high over low, log) of 60 bars to t-1. u0: the median daily range of the made-up stocks on which
the parent's thresholds were set, one number written into the config before the freeze. Nothing is fitted, nothing per pattern. Thresholds given in
usual ranges, shares or ranks stay. `--stage counts` then counts signals by pattern, year and class, without outcomes. No threshold is changed after
that count.

*Minimum.* As the parent: a signal needs the bar of t, the body ends at t-1, a rule is silent for 10 bars after a signal. Below 100 events, or 30
weeks (4 hours) or 24 months (daily) with events: p = 1, still counted. The cup, 91 events on stocks, may fail this.

## 3. Rules (40 tests, two-sided)

The parent looked in the textbook direction only and could not count what went against it. Here every rule is read both ways, on 2020 to 2024, H = 10
bars.

| Family | Tests | Count |
|---|---|---|
| **R1** single patterns | base, flag, cup with handle, double bottom, ascending triangle, hammer, engulfing; 4 hours and daily | 14 |
| **R2** what the true balance adds | the five shapes together, on each bar size: (a) *buying at the break:* share bought by takers in the signal bar in the top third of the coin's own 60 bars, minus bottom third; (b) *accumulation before it:* imbalance of the 10 bars before above zero minus below; (c) *surge:* volume at least 1.5 times the mean of 50 bars after a dry spell, minus the rest (as the parent) | 6 |
| **V** levels | resistance broken on volume, support broken on volume, rejection at a resistance, bounce off a support, leaves the busiest zone upward, enters thin air above; both bar sizes | 12 |
| **G** groups | continuation (flag, cup, triangle, pennant, quiet surge), bullish reversal (11), range (base, rectangle, symmetrical triangle), bearish (11); both bar sizes | 8 |

p: the larger over eb and e2, each the larger of placebo and block bootstrap (crypto_map, section 4). R2(b) *is* the owner's hypothesis in its
simplest form; a minus sign there is the opposite reading, that a break on built-up buying is exhausted.

## 4. The engine (12 price tests)

*In a range, exit, formation, the four heads:* the parent's definitions word for word, with "bar" for "session". *E0:* the parent's plain numbers with
the true balance in place of the guessed one. *E0-:* the same without any balance. *Engine-:* the engine without the taker channel and the balance.

*Walk-forward.* Window grows from January 2020; test years **2022, 2023, 2024**. In full each January from networks pre-trained on 1-hour charts of
the same window (same heads, seven pre-training epochs at most); updated each month with one pass over the new bars and three times as many old ones
at 0.3 of the rate. Five seeds. The gap covers the exit and the move after it, 31 bars. Daily bars are few (about 60,000 coin-days to the end of 2021,
a guess), so the daily engine starts from the 4-hour one of the same window. Engine-: two seeds, and it is compared with the engine's first two seeds.

| Test, on each bar size | Reading | Count |
|---|---|---|
| **E2** | the best fifth of the coins in a range by probability of an upward exit, held 5 bars: e1 after 10 bp and the half-spread above zero | 2 |
| **E3** | the same minus all coins in a range, both after costs | 2 |
| **S** | the same book of the engine minus that of engine-, after costs | 2 |
| **F** | early minus waiting, for continuation, reversal, range: the best fifth by P(a pattern of the group completes in 10 bars) x P(exit upward), against buying the completed signal; both held 10 bars, both charged a full round trip | 6 |

One-sided. A fifth instead of the parent's tenth, because a tenth of 100 coins is ten. Early minus waiting is averaged by event with the map's
weights, since one trade in one month made the parent's largest figure.

*Geometry (12, own family):* exit upward, Brier score: engine better than E0 (2), **E0 better than E0- (2: does the balance tell which way a range
breaks?)**; formation better than E0, four groups (8). They are about the shape of the chart. A pass there is no pass on prices.

**Families:** Benjamini-Hochberg at 10% over the **52 price tests** and, apart, over the **12 geometry tests**. Together 64.

## 5. Statistics and verdicts

Units: week for 4-hour bars (blocks of 4), month for daily bars (blocks of 3). A rule **passes** by the five-point standard of `crypto_map`, section 6
(its false-discovery set here, best year, two of three classes, long-only book at 10 bp, alpha beyond holding, trend, reversal and momentum). Part E
passes on a bar size with E2 and E3 together; a group with its early test and an early book that itself pays after costs. A rule with a minus sign can
only be a warning.

*Power* (assumptions of the map).

| | One test alone | Inside the family of 52 |
|---|---|---|
| engine's best fifth, 4-hour bars, held 40 hours (1,096 test days) | 0.23 points | 0.34 points |
| the same, daily bars, held 10 days | 1.4 points | 2.0 points |
| a rule with 1,000 events, 4-hour bars, 10 bars | 0.7 points | 1.0 point |
| the same, daily bars | 1.6 points | 2.5 points |

A round trip costs about 0.3 to 0.4 points in middle and small coins. So on 4-hour bars this test sees what would pay; on daily bars only large
effects. The parent needed 0.5 to 1 point on stocks.

*Noise check before the run,* on the map's made-up panels with open, high, low and signed volume: 60 panels of real size for the rules (150 coins), 20
with small networks (100 coins) for part E, 40 of real size with cheap learners in place of the networks. At most 15% of panels in each part may have
a find among the price tests, at most 8% of p below 0.05. *Planted:* 1% and 2% after a tight base; a drift after breaks with accumulated buying, and
the same with the sign turned; the parent's balance effect inside ranges. If the engine finds the parent's planted effect in fewer than 3 of 5 panels,
the run does not start.

## 6. What the owner sees

*Explanation records* for about 1,200 windows of the test years: a random sample, the engine's 50 highest and lowest per bar size, signals of every
pattern. **Development only; nothing of 2025 or later.** Same page, three changes:
1. a switch between 4-hour and daily bars; labels say "bars"; the fine chart shows half-hours or hours;
2. under the volume a strip with **bought minus sold per bar and its running sum,** so that one sees who pushed while the pattern formed; the volume
   by price is split into bought and sold;
3. for coins with a perpetual a thin line of open interest and funding.

As before: levels, range, patterns with their lines, probability of each exit and each forming pattern, its build-up over 20 bars, which bars moved
the forecast, similar charts, and on a click what happened next. The weight of the new strip in the forecast is shown like that of the bars. For each
window the page also says what the engine without signed volume thought. The page stays in the store: the archive's terms forbid passing the data on,
so neither prices nor the page go to git or the site.

*Twelve clusters* of the engine's inner numbers with their average shape and balance: description here; the test of clusters sits in `crypto_models`.

## 7. What follows, fixed now

- **Something passes and its book pays:** it is last in the common order of `crypto_map`, section 9. One rule, one read, the owner decides.
- **Only geometry passes:** the engine stays a tool for looking at charts. No strategy.
- **Nothing passes on prices:** "not shown with these data and tools", for coins as for stocks. The line of chart patterns then rests until there is a
  new kind of information, not a new network. Thresholds are not tuned.

## 8. Limits

- Second market for the same 34 patterns: with the parent's 86 tests about later prices this makes 138 looks. Each family is controlled in itself.
- Three test years. 4-hour bars of one coin overlap in all windows; the week is the unit for that reason.
- One factor for all percent thresholds is a simplification: some patterns will be more frequent than on stocks, others rare.
- Taker volume says who was in a hurry, not who was right, and one large order can be split into many.
- Resting orders are not seen; levels come from past prices and volumes only.
- Rows of the 4-hour and the daily study share the same months. They are not two confirmations.

**Size and time** (from the parent's measured 2,100 windows a second; to be measured again).

| Part | Hours |
|---|---|
| bars, zones, profiles, patterns on about 1.5 million coin-bars | 1.5 |
| pre-training on 1-hour charts, 3 windows x 5 seeds | 4 |
| engine, two bar sizes, 3 years x 5 seeds, monthly updates | 5 |
| engine-, two seeds | 2 |
| E0, trees, readings, records, page | 1.5 |
| **run** | **14** |
| noise check (before it) | 12 |

Above 20 hours, engine- is updated yearly only and the 1-hour pre-training gets three seeds; by amendment before the run. Memory below 12 GB. Disk: 5
GB. **Bars:** built from the 5-minute files (half-hours) and the hourly files; no one-minute data, and nothing from the drawn tables of trades by size
and depth (tier C, only coins that clear the floor at some time).

**Trials.** One entry of the line `crypto`, child of `chart_patterns`; 64 tests named. Register purpose `dev`.

**Code (to be written).** `scripts/nl/tests_crypto_engine/` as a thin layer over the parent's modules, whose session count and config become
arguments; the parent's own tests must still pass unchanged. `config/research/crypto_engine.yaml`. The run refuses without a frozen plan, the version
code and a passed noise check.
