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
  - "forecasting the break pays: not shown if E2 and E3 do not both pass on one bar size"
  - "true signed volume makes the engine better: not shown if neither test S passes"
  - "seeing a pattern early beats waiting for it: not shown if no group passes the early test"
---
# crypto_engine: does the chart engine work on coins, and does the true balance help it?

**Status.** Draft of 25 December 2026, with the lead's rulings of 26 December (last section), not frozen. No price was read. Second version of `chart_patterns` under amendment A13. **The one stated change:
the market.** With it comes the one input stocks did not have, the side of every trade. What had to be adjusted for it is listed in section 1; the
readings are also changed where the parent's result showed a weakness (two-sided rules, weights by event). Exploratory, no tier. Data, eligibility,
size classes, costs, orders, ends and readings are sections 1 to 4 of `crypto_map`, by import.

**Question.** On stocks the engine saw patterns coming and learned nothing about prices from them. The owner holds that patterns arise from a changing
balance of buyers and sellers around levels where orders cluster, and that a pattern then breaks one way with higher probability. On stocks that
balance had to be guessed from the direction of half-hour bars. Here it is known. So: (1) do patterns, levels and breaks say something about later
prices of coins, in either direction; (2) does the true balance tell good breaks from bad; (3) does the engine profit from it; (4) does early beat
waiting?

**What this test cannot say.** Whether prices recover after forced selling. The selling climax is one of eleven members of the bullish reversal group,
and far too rare to speak for it: on made-up markets a recovery of 2% or 4% planted after it was found in none of six. That question belongs to
`crypto_map`, cells B3, which have far more events. Nothing found or not found here bears on it.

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
| `balance()`: volume of rising minus falling half-hours | the place in the network and in E0 | **replaced by bought minus sold by takers over all volume,** per bar, for its last quarter, and its running sum inside the range. In E0 the last one is the balance of the whole range so far |
| `models.py`: `Engine`, `SeriesNet`, training, ridge, logistic, trees | sizes and losses | the share bought by takers as an eighth channel of the fine bars. In the trunk of bars it is the balance per bar in other words (balance = 2 x share - 1) and enters once; fine bars of another number |
| half-hours, 13 a session, 10 sessions | the second trunk | 4-hour bars: 8 half-hours each for 10 bars; daily bars: 24 hours each for 10 days. Always complete, so the coverage rules fall away |
| pre-training on S&P 500 charts | the idea | on **1-hour charts of the same coins** inside the training window; their fine bars are twelve 5-minute bars each |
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
the parent's thresholds were set. **u0 = 0.0263:** the median, over all eligible stock-days, of the 60-session median range on three made-up panels of 800
stocks of the parent (0.0260, 0.0263, 0.0266), the same figure as u. In practice the rule reads the chart stretched by u0/u (log) about the close of t,
which is the same thing; shares inside a shape, such as the depth of a handle, are shares of the stretched chart. Nothing is fitted, nothing per pattern.
Thresholds given in usual ranges or ranks stay. `--stage coverage` then counts signals by pattern, year and class, without outcomes. No threshold is changed after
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

p: the larger over eb and e2, each the larger of placebo and block bootstrap. As in crypto_map, section 4, the placebo is first
computed; for every test with a computed p below 0.2 in a direction it is asked in, 20,000 deals are drawn before the set is formed, and the drawn p takes the place of the
computed one. Not drawn: directions whose bootstrap alone gives a p above 0.10 (doubled where the test is read both ways). The set is formed once. e2 uses
fifths of the own return of 21 bars. "Own 60 bars" are the 60 before the signal bar. Bitcoin leaves R2 and the four rules of V on volume (both breaks, the busiest
zone, thin air) in its months without fees, and all of part E. R2(b) *is* the owner's hypothesis in its
simplest form; a minus sign there is the opposite reading, that a break on built-up buying is exhausted.

## 4. The engine (12 price tests)

*In a range, exit, formation, the four heads:* the parent's definitions word for word, with "bar" for "session". *E0:* the parent's plain numbers with
the true balance in place of the guessed one, fitted again every month on all that is known, its strength chosen each January; otherwise the engine would win by
being fresher. *E0-:* the same without any balance. *Engine-:* the engine without the taker channel and the balance: these inputs are zero, so that size and start are the same.

*Walk-forward.* Window grows from January 2020; test years **2022, 2023, 2024**. In full each January from networks pre-trained on 1-hour charts of
the same window (same heads, seven pre-training epochs at most, **three seeds**; seeds 4 and 5 start from the networks of seeds 1 and 2); updated each month with one pass over the new bars and three times as many old ones
at 0.3 of the rate. Five seeds. The gap covers the exit and the move after it, 31 bars. Daily bars are few (about 60,000 coin-days to the end of 2021,
a guess), so the daily engine starts from the 4-hour one of the same window. Engine-: two seeds with a pre-training of their own, also without signed volume, and it is compared with the engine's first two seeds.

*Decisions.* At every bar. E2, E3 and S pay for what changes against the picks of five bars before (the parent's rule); where the moment five bars later
has no picks, nothing takes over and the sale is charged as well (the parent left it out). Both sides of F pay a full round trip. No
picks at a moment with fewer than ten coins in a range.

| Test, on each bar size | Reading | Count |
|---|---|---|
| **E2** | the best fifth of the coins in a range by probability of an upward exit, held 5 bars: e1 after 10 bp and the half-spread above zero | 2 |
| **E3** | the same minus all coins in a range, both after costs | 2 |
| **S** | the same book of the engine minus that of engine-, after costs | 2 |
| **F** | early minus waiting, for continuation, reversal, range: the best fifth by P(a pattern of the group completes in 10 bars) x P(exit upward), against buying the completed signal of the same patterns; both held 10 bars, both charged a full round trip | 6 |

One-sided. p of all twelve: the larger over **e1 and eb** (net of the market), since in a rising market a forecast of upward exits may favour coins of
high beta. The estimate shown is that of e1. A fifth instead of the parent's tenth, because a tenth of 100 coins is ten. **Early minus waiting is paired by unit**
(week on 4-hour bars, month on daily bars): the difference of the two means inside every unit that has both, weighted by the events of its smaller arm,
at most ten, since one trade in one month made the parent's largest figure. Both sides trade the same patterns: those with enough cases to be learned.
Beside, described only: early against the completed signals of every pattern of the group, paired and as two plain means.

*Geometry (12, own table, described only):* exit upward, Brier score: engine better than E0 (2), **E0 better than E0- (2: does the balance tell which way a range
breaks?)**; formation better than E0, four groups (8). They are about the shape of the chart. No pass, route or falsifier rests on them: whether the balance tells which
way a range breaks, and whether the engine reads the exit better than E0, is reported here and decides nothing.

**Families:** Benjamini-Hochberg at 10% over the **52 price tests** and, apart, over the **12 geometry tests**, so that these cannot loosen the first. Together 64.

## 5. Statistics and verdicts

Units: week for 4-hour bars (blocks of 4), month for daily bars (blocks of 3). A rule **passes** by the five-point standard of `crypto_map`, section 6
(its false-discovery set here, best year, two of three classes, same sign against equally volatile coins, long-only book at 10 bp, alpha beyond holding, trend,
reversal and momentum). Part E
passes on a bar size with E2 and E3 together; a group with its early test and an early book that itself pays after costs. **The sign of the return
that follows counts, not the pattern's name:** a signal followed by a higher return can be bought, also a "bearish" one; a signal followed by a lower return is a warning
and opens no route. In R2, a contrast of two groups of breaks, a minus sign says that the opposite group did better, and that group's book is judged.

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
the same with the sign turned; a recovery after a selling climax (to show how little this test sees of it); the parent's balance effect inside ranges. The networks move month by month here as in the run.
If E2 **and** E3 do not both find the parent's planted effect on one bar size in at least 3 of 5 panels, the run does not start. Nor does it start while a planned
panel is missing or a limit could not be evaluated.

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

Only **passes** (all five points) counts here and for the falsifiers. "Pattern without a tradable gain" and "warning" are reported and open nothing.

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
- Spreads on the made-up markets are constant in time. If early and completed signals fall into dear and cheap weeks, the noise check cannot show the cost bias
  between the two sides. Pairing by unit removes the part between units, not that inside them.
- For whoever opens the locked period later: the loader of the shared base (`crypto_base/tables.py`, `load(end)`) refuses locked dates but does not shorten
  the bars to an earlier end; the tables simply stop on 31 December 2024. This run refuses any other end.
- Rows of the 4-hour and the daily study share the same months. They are not two confirmations.

**Size and time.** Speeds measured on made-up markets with 5-minute bars, one network of 1.0 million weights, this machine: 5,200 to 5,400 charts a second in
training on 1-hour and 4-hour bars, 3,700 on daily bars; about half of that while other jobs use the graphics chip. Hours for 230 eligible coins at every bar of
2022 to 2024 (a made-up market of 330 coins; seven pre-training and five fine-tuning epochs assumed):

| Part | Machine to itself | Shared, as measured |
|---|---|---|
| charts, patterns, levels, profiles | 0.2 | 0.2 |
| pre-training on 1-hour charts, 3 windows: engine 3 seeds, engine- 2 seeds of its own | 4.9 (2.9 and 2.0) | 10.5 (6.3 and 4.2) |
| January fits, two bar sizes, 3 years: engine 5 seeds, engine- 2, one more each for the second learning rate | 1.9 | 4.0 |
| monthly updates and forecasts | 3.3 | 7.0 |
| E0, trees, drawn deals, readings, books, records, page | 1.5 | 1.5 |
| **run** | **about 12** | **about 23** |
| noise check (before it; 100 to 150 coins, so free of the number of real coins) | not measured | 7 with two processes, 10 with one |

The left column is arithmetic from the speeds above, not a measured run. Of the engine-'s hours, 2.0 are its own pre-training. Noise check: one market of each part
timed beside other jobs (76, 271 and 588 seconds; the monthly updates are 145 of the last, one hour over 25 markets). **Memory at 230 eligible coins,** process
and chip together, scaled up from a measured market of 110 coins (about 82 eligible): **21 GB for minutes** while the 1-hour charts are cut, 18 GB in the
pre-training, 14 GB after it. With all charts held at once, as first built, it would have been about 30 GB. So nothing large may run beside the pre-training.
Finished fits are kept: the run can be split over nights. If it does come above 20 hours, engine- is updated yearly only, by amendment before the run. Disk: 5
GB. **Bars:** built from the 5-minute files (half-hours, volume by price) and the hourly files; no one-minute data, and nothing from the drawn tables of trades
by size and depth (tier C).

**Trials.** One entry of the line `crypto`, child of `chart_patterns`; 52 tests with a verdict and 12 described. Register purpose `dev`.

**Code.** `scripts/nl/tests_crypto_engine/`, `config/research/crypto_engine.yaml`. The parent's modules are imported and never edited; the patterns with percent
thresholds are written again for the stretched chart and checked, signal by signal, against the parent's own detectors. The run refuses without a frozen plan, the
version code, a ruling on every open point and a passed noise check of the same code and settings at full size.

## Rulings before the freeze

26 December 2026, by the lead, after the code was built and tried on made-up markets only. No real price had been read by this test.

| | Point | Ruling |
|---|---|---|
| O1 | the share bought by takers and the balance per bar are the same number | enters the trunk of bars once |
| O2 | how a percent threshold is scaled | the rule reads the chart stretched by u0/u about the close of t |
| O3 | u0 | 0.0263, derived in section 2 |
| O4 | fine bars of the 1-hour charts | twelve 5-minute bars |
| O5 | where engine- starts | from its own pre-training without signed volume; its time is in the table |
| O6 | how often the engine decides, what a pick pays | at every bar; the change against the picks of five bars before |
| O7 | few coins in a range | no picks below ten |
| O8 | past return in e2 | 21 bars |
| O9 | how often E0 is fitted | every month |
| O10 | Bitcoin's months without fees | left out of R2, of the volume rules of V and of part E |
| O11 | "a minus sign can only be a warning" | replaced: the sign of the return that follows counts, not the pattern's name (section 5) |
| O12 | forced selling | not tested here; it belongs to `crypto_map` B3 |
| O13 | size and time | accepted; three pre-training seeds because 220 to 270 coins a day are eligible in 2024; five seeds of fine-tuning |
| | geometry | described only, in its own table; its two sentences left the front matter |
| | the gate "3 of 5 panels" | decided by the full noise check |

*Second round, 26 December 2026,* after an independent review of the code, still from made-up markets only:

| | Point | Ruling |
|---|---|---|
| R1 | sale of picks that no later picks take over | charged (O6; the parent left it out) |
| R2 | monthly updates in the noise check | on |
| R3 | what counts for falsifiers and for section 7 | "passes" alone |
| R4 | p of E2, E3, S and F | the larger over e1 and eb; the sign against equally volatile coins stays |
| R5 | gate of the planted balance | E2 and E3 on the same bar size, in 3 of 5 panels |
| R6 | early minus waiting | paired by unit, the same patterns on both sides; the unrestricted form beside |
| R7 | memory | monthly networks on the disk; pre-training first, its 1-hour charts freed before the others are cut |
| R8 | `load(end)` of the shared base | unchanged, noted in section 8 |

*First, reduced noise check* (made-up data, code before these rulings and before the last edits of the shared base): 12 markets for the rules with
2.5% of p-values below 0.05 and no find; 6 with trees and 4 with small networks, no find. Planted: accumulated buying of plus and minus 2% found with the right
sign in 3 of 3 on both bar sizes; 1% and 2% after a tight base in 3 of 3 on 4-hour bars, in 0 and 1 of 3 on daily bars; the balance inside ranges by E2, E3 and S
in 2 of 2. Forming patterns are "foreseen" on 4-hour bars without any effect, as on stocks. The full check replaces these figures.
