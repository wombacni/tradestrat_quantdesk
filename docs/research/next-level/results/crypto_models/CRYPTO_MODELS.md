# Learned models on coins: a real ranking for one day ahead, too thin to live on

27 December 2026. Exploratory, no tier. 35 tests on models, a search over 160 looks and 34 tests on what it found, all fixed before the run. Spot coins of the Binance archive, dead ones included;
models tested on 2022 to 2024. Nothing after 31 December 2024 was read. Plan with every definition: `../../prereg/crypto_models.md`, amended on 27 December for token swaps.
1 bp (basis point) = 0.01%. "Class" = the other coins of the same size class at the same moment.

## The answer

**Three models pass every condition of the plan at 24 hours: trees (M1), the network on raw bars (M2) and the mix of all (M3). The passes held in an independent recomputation. They are still no strategy to propose.**

- **What they do:** the coins they pick beat their class by 7 bp a day after 10 bp a side and the half-spread (trees: 7.6 bp, interval 2.4 to 13.0, p 0.004). Before costs it is 12 to 17 bp.
- **What they do not do:** make money. The books are long only, and the average coin lost 36% a year in these three years. The books lost 11% to 14% a year, with a largest loss of 73% to 79%. Bitcoin made 26% a year with 67%.
- **How thin it is:** at double costs nothing is left (-2 to +2 bp), nor at 25 bp a side (-4 to +1). Orders of USD 5,000 cost another 11 to 12 bp a side by the run's own rule. For the trees that is 9 bp a day, more than they earn.
- **It fades:** in 2023 and 2024 together the gain is 2 to 6 bp and no longer clear of chance (p 0.09, 0.24, 0.34).

**1. Do learned models find something the simple signals of the map did not? Yes, before costs.** The trees' ranking is worth 38 bp a day between the best and the worst fifth, against 19 for the best simple signal of the map and for ridge.
With six simple signals taken out, 31 bp are left. More than half of it sits in the coins to avoid, which a long-only book cannot earn.

**2. Does a bigger network on raw bars with true signed volume help? Partly, and not through signed volume.** It beats ridge at 24 hours (p 0.04, just inside the set), but not the trees, which see no raw bars and have far fewer parameters.
The bars help it at 7 days, where its book does not pass. The known side of the trades inside the bars is worth 0.7 of 19 bp at 24 hours: nothing measurable.

**3. Do the models find signals of their own? Not shown.** The search had 10 finds in 2020 to 2022. None was confirmed in 2023 and 2024, and none of the network's 12 groups of charts either.

**4. Is fitting again every month better than every year? Not shown, with a hint in favour.** +1.8 bp a day held (-0.7 to 4.6, p 0.15). The test could only see 3.9 bp. By the plan, later work fits once a year.

**5. The locked years 2025 and 2026 should stay closed for these models.** Reasons at the end; only the owner can order the read.

## How the run was finished

The run stopped on 27 December at 11:48, at its last steps. All 453 fits, the 35 tests, the search and the cluster tests were already stored.

- **Fault.** With nothing confirmed, the table of books held only models and lacked a column (`book_holds`) that only a confirmed find brings. The function that asks for it (`finds_that_pass`) then failed.
- **"0 confirmed" is right and no symptom of the fault.** It was decided earlier, by another function on another table, in which all 34 p-values were present. The smallest is 0.0065; the first of 34 tests needs 0.0029.
- **Finish.** A script outside the hashed folders (`scripts/nl/tests_crypto_models_finish/finish.py`) runs the frozen code from the start. It takes the 453 fits from the shelf (0 made, 453 found) and answers "none pass" where no find was confirmed.
  The code state stays `7eb950ff3371`, so the noise check still belongs to it. A repair inside the frozen file would have cost the noise check again (about 30 hours).
- **Proof on real data.** The six files the stopped run had written came out the same, byte for byte.
- **Proof on made-up markets.** With confirmed finds, the frozen code runs through, and all 14 outputs of the finishing script equal its own. Without finds, the frozen code stops with the same error; the script's outputs equal those of a copy of the code with the guard written in
  (`recheck/finish_proof.json`; arrays compared to nine decimals, because k-means on several threads repeats only to the last bit).
- **Memory.** In one process the search needs 15 GB. The script runs it first, on its own, by the same functions.

**Did the networks really train? Yes.** The log prints the loss of January's choice of settings beside every later fit, so it repeats. The stored weights tell the rest:

- All 213 stored networks and all 213 sets of forecasts differ from each other.
- The weights of two seeds of one year differ by about three quarters of their length. In seed 1, which I followed month by month, every update moved the weights by 5% to 10% of their length, over 84 to 401 batches.
- Run again on the processor, the stored networks give the stored forecasts (largest difference 0.0000003).
- *They did not learn much:* January's choice fell on 2 or 3 of at most 12 passes, and forecasts of two seeds agree only moderately (mean correlation 0.34 to 0.48). In two of three Januaries the network's loss on the choosing months was above ridge's (not quite the same rows).

**Counts:** 1,105,406 rows, 10,949 decisions, 435 coins (432 counted before the swaps were split). 453 fits as planned. No coin-day without a spread. The run took 4.3 hours. The log holds no warning before the stop.

## Verdicts of the 35 tests

bp over the holding time. "Spread" = best less worst fifth, neutral to volatility and beta, before costs. "Book" = long only, after costs, against the class; in brackets net of beta. **Bold** = in the set after the control for false finds.

| | 4 hours | 24 hours | 7 days |
|---|---|---|---|
| spread M0 ridge | **6.3** | **18.8** | **48** |
| spread M1 trees | **9.9** | **37.7** | **96** |
| spread M2 network | **4.9** | **25.3** | **93** |
| spread M3 mix | **8.2** | **35.4** | **119** |
| book M0 | -8.6 (-8.8) | 0.5 (1.0) | 8 (12) |
| book M1 | -5.1 (-5.4) | **7.6** (8.0) | -6 (5) |
| book M2 | -0.2 (-0.3) | **6.8** (6.7) | 26 (28), no power |
| book M3 | -4.7 (-5.0) | **7.1** (7.9) | 17 (24) |
| M1 better than ridge | **3.5** | **7.1** | -14, no power |
| M2 better than ridge | **8.4**, does not count | **6.3** | 17, no power |
| M3 better than ridge | **3.9** | **6.6** | 9, no power |

Books at 4 hours were listed without power, but the result is plain: ridge, trees and mix lose 5 to 9 bp every four hours.

| Fitted | bp a day held | p | |
|---|---|---|---|
| monthly minus yearly | 1.8 | 0.15 | no power |
| quarterly minus yearly, equal seeds | 1.5 | 0.15 | no power |

**Passes** (tests 1 to 3 in the set, without the best year, in two of three size classes, against equally volatile coins, alpha t of at least 2 on four simple books): **M1, M2 and M3 at 24 hours**, alpha t 2.4, 2.8 and 2.3. Nothing at 4 hours or 7 days.
Three of these tests (spread, book, better than ridge of M2 at 24 hours) stood on the list without power; the plan lets them count because they were found.

| Falsifier: the claim is "not shown" if ... | Verdict |
|---|---|
| there is something to learn: no spread in the set | **shown** (12 of 12) |
| a learned model adds to ridge | **shown** at 4 and 24 hours |
| the ranking pays: no book in the set | **shown** at 24 hours, relative to the class only |
| raw bars hold more than the table | shown at 24 hours by the letter of the plan; weak, see below |
| fitting monthly helps | **not shown** |
| the engine finds signals of its own | **not shown** |

**Ruling N9 mattered once.** "Network better than ridge at 4 hours" (8.4 bp, p 0.0001) does not count: before costs the network is 0.2 bp *behind*. It only trades less. The other finds of this test hold before costs (1.8 to 10.1 bp).

## Recomputed with own code

All 35 tests: own eligibility, classes, betas, fills, costs, regressions, books and chance figures; the forecasts were read straight from the 453 stored fits. bp, p.

| Test | Run | Own |
|---|---|---|
| spread M1, 24 h | 37.7, 0.0001 | 37.7, 0.0001 |
| spread M3, 24 h | 35.4, 0.0001 | 36.5, 0.0001 |
| spread M2, 24 h | 25.3, 0.0001 | 25.4, 0.0001 |
| **book M1, 24 h** | **7.6, 0.0041** | **7.6, 0.0040** |
| **book M2, 24 h** | **6.8, 0.0198** | **6.8, 0.0191** |
| **book M3, 24 h** | **7.1, 0.0175** | **7.4, 0.0151** |
| M1 better than ridge, 24 h | 7.1, 0.0256 | 7.1, 0.0253 |
| M2 better than ridge, 24 h | 6.3, 0.0403 | 6.3, 0.0398 |
| M3 better than ridge, 24 h | 6.6, 0.0032 | 6.9, 0.0023 |
| spread M3, 7 days | 119.0, 0.0001 | 118.7, 0.0001 |
| *control:* book M0, 24 h | 0.5, 0.430 | 0.5, 0.426 |
| *control:* book M1, 7 days | -5.6, 0.606 | -7.9, 0.652 |
| *control:* monthly minus yearly | 1.8, 0.153 | 1.7, 0.154 |

- The largest gap is 2.3 bp, at 7 days, where a slot in the random order of equal forecasts moves a book. All 35: `recheck/tests_own.csv`.
- **Rows:** 720,184 of the run's rows in the test years are eligible by own rules too; own rules let in 120 more (two coins, ten days each).
- **Nothing uses later data.** Every price, volume, spread, funding rate, open interest and ratio after 1 June 2023 was replaced by noise and the inputs were built again: 42 million table values, 22 million raw-bar values and the marks of what a fit may see came out the same. Ridge and trees for June 2023,
  fitted on the noisy tables, gave the stored forecasts exactly (`recheck/lookahead.txt`).
- **Four further simple books, own version:** alpha after costs t 3.3, 2.9 and 2.7 for M1, M2, M3 (run: 2.4, 2.8, 2.3; my comparison books trade once a day, the run's every four hours).

## Probes of the three passes

Book at 24 hours against the class, bp a day after costs, with p where tested (the larger of class and net of beta).

| | M1 trees | M2 network | M3 mix | ridge |
|---|---|---|---|---|
| as tested | 7.6 (0.004) | 6.8 (0.019) | 7.4 (0.015) | 0.5 (0.43) |
| **double costs** | **-2.3** (0.83) | **1.9** (0.28) | **0.0** (0.52) | -6.4 |
| **25 bp a side** | **-3.9** (0.94) | **1.1** (0.37) | **-1.3** (0.68) | -7.7 |
| cost a side that eats the gain; charged | 23; 13 | 31; 13 | 26; 13 | 14; 13 |
| 2022 | 11.6 | 12.4 | 17.3 | 12.8 |
| 2023 | 7.3 | 1.2 | 4.0 | -5.4 |
| 2024 | 3.9 | 6.6 | 0.8 | -5.9 |
| **2023 and 2024 together** | **5.6** (0.09) | **3.9** (0.24) | **2.4** (0.34) | -5.6 |
| large coins alone | 12.6 (0.009) | 5.9 (0.28) | 14.3 (0.009) | 9.4 (0.10) |
| middle coins alone | 1.9 (0.38) | 4.4 (0.21) | 3.4 (0.26) | -7.2 |
| small coins alone | 27.3 (0.058) | 6.6 (0.55) | 18.7 (0.047) | 1.0 |
| entry one hour later | 9.0 (0.004) | 6.4 (0.020) | 7.0 (0.017) | 0.1 |
| forecast 12 hours old | 3.1 (0.15) | 3.1 (0.15) | 1.9 (0.29) | -4.4 |
| forecast one day old | -2.3 (0.79) | 2.2 (0.27) | 0.0 (0.48) | -1.9 |
| on perpetuals, 5 bp, funding charged | 8.2 (0.006) | 7.2 (0.013) | 8.9 (0.006) | 3.3 (0.15) |
| on spot, only coins that have a perpetual | 3.2 (0.16) | 5.4 (0.047) | 5.6 (0.048) | -1.1 |
| without the best month | 6.4 | 5.7 | 6.3 | -0.4 |
| without the best 1% of days | 4.2 | 3.5 | 4.5 | -2.5 |
| extreme returns of all coins cut (day's best and worst 1%) | 7.1 (0.003) | 8.0 (0.005) | 8.7 (0.005) | 2.3 |
| decided at 04, 08, 12, 16 or 20 h | 7.8 to 10.1 | 5.4 to 7.2 | 4.9 to 10.9 | -2.2 to 4.7 |
| fitted yearly; quarterly | 4.4; 4.3 | 2.0; 2.5 | 5.2; 4.8 | 0.8; 0.6 |
| same forecasts moved in time (300 trials), mean | -5.9 | -1.3 | -3.6 | -2.8 |
| moved forecasts at least as good | 0% | 1% | 0% | 21% |
| other coins' forecasts at least as good (300) | 0% | 0% | 0% | 2% |

- **What survived:** the hour of the day, a later entry, perpetuals, single months, extreme coins, and both placebos. This is a ranking, not an artefact.
- **What fell:** higher costs, the last two years taken alone, and middle coins alone (a third of each book). A forecast is worth little after half a day, so the turnover (38% to 77% of the book a day) cannot simply be cut.
- **Beta (lesson 16):** the models do not live on it. The forecasts go with beta by -0.09 (trees), -0.08 (network) and -0.18 (mix); the coins held have a mean beta of 0.97, 0.97 and 0.95, and the figures net of beta are as good as those against the class.
  The mix leans a little against the market: +27 bp on falling days, -12 on rising ones. For the trees it is +16 and -1.
- **Single seeds of the network** make -0.9 to 5.3 bp; only one of five is below p 0.05 alone. The mean of five is what works.
- **Waiting orders do not help:** 91% are filled, and what is missed costs more than what is saved.

**Against simple signals** (own figures, 24 hours, same rule; described only)

| | Spread | Book after costs |
|---|---|---|
| few accounts long | 18.7 | 7.4 (0.039) |
| top traders against all | 19.4 | 0.4 (0.47) |
| strong over 28 days | 9.3 | -3.3 |
| fell in 24 hours | 4.7 | -20.4 |
| low funding | 3.9 | -2.0 |
| bought less sold | -0.2 | -13.8 |
| trees (M1) | 37.7 | 7.6 (0.004) |

- **One simple signal did as well as a long-only book:** few accounts long. The map treats it as not shown, since over its longer sample it hung on the most extreme coin moves.
- Beyond low funding, few accounts long, top traders and the last day's losers, the gain of the trees still has 7.8 bp a day (t 2.6).
- **What the trees use** (loss of spread when a group of inputs comes from another coin): past returns 14 of 35 bp, place in the range 11, positioning on perpetuals 8, volatility 5, trading 1, **the balance of buyers and sellers 1**.

## The network on raw bars, and signed volume

What the spread of the network loses when it is shown the inputs of another coin (bp, one-sided p):

| | 4 hours (spread 3.2) | 24 hours (18.6) | 7 days (101) |
|---|---|---|---|
| all raw bars | -2.2 (0.79) | 6.6 (0.10) | **60 (0.005)** |
| only the share bought by takers inside the bars | 0.3 (0.35) | 0.7 (0.35) | 6 (0.02) |
| the same, set to "balanced" | -0.5 (0.84) | -0.4 (0.64) | 5 (0.05) |
| the nine columns on buyers and sellers in the table | 0.5 (0.26) | 1.1 (0.29) | -1 (0.60) |

- **The bars carry something for a week ahead,** and it is mostly not signed volume. In the family of 35 the week-ahead book and lead over ridge did not pass, and both are on the list without power.
- **At 24 hours "raw bars hold more than the table" is a weak statement.** The lead over ridge has p 0.04, is negative in large and small coins, and trees reach a larger one from the table alone.

- *Not a planned test:* seed 1 of the January fits, decisions at 00:00 UTC. The run's table `importance.csv` is wrong for the two networks, because it compares five seeds together with a single one (even the market columns, equal for all coins, seem to matter there). It is right for ridge and trees.
- **More weights did not help either:** the dense network with 3.2 million weights on the same table, fitted yearly, has a spread of 26 bp and a book of 0.7 bp at 24 hours.
- The plan's warning stands: this network does not see shapes in bars at realistic sizes.

## The search and the clusters

**The plan's confirmation:** a find of 2020 to 2022 has to show the same direction in 2023 and 2024, in one false-discovery set with the 24 cluster tests. The finds, all at 24 hours; best less worst fifth of the feature, bp:

| Find | 2020 to 2022 | 2023 and 2024 | p | Own figure |
|---|---|---|---|---|
| perpetual price over spot, 4 h | -35 | -6 | 0.18 | |
| return of 4 h less the market's | -29 | 0 | 0.55 | |
| return of 4 h | -31 | -4 | 0.35 | -4, 0.35 |
| largest bar's part of the move, 7 days | -27 | -4 | 0.25 | -4, 0.26 |
| the same, 24 h | -21 | -4 | 0.36 | -4, 0.38 |
| illiquidity, 24 h | 28 | 1 | 0.42 | 1, 0.42 |
| illiquidity, 7 days | 25 | 3 | 0.33 | 3, 0.32 |
| funding, 4 h | -26 | 2 | 0.62 | |
| change of open interest, 7 days | -23 | 3 | 0.77 | |
| **volume traded near the top of the 7-day range** | 28 | **14** | **0.0065** | 14, 0.0069 |

- **Nine of ten faded to nothing.** Most were already small in 2022, the last year of the search.
- **The tenth is the only one worth a line:** coins that did much of their volume near the top of the week's range went on doing better. Alone it would be clear; among 34 tests it is not (0.0029 needed). It may not be built on without a new plan.
- **Clusters:** the closest are group 3 (-46 bp in 7 days, p 0.03) and group 6 (+111, p 0.04). The groups partly sort market weather and not charts: ten weeks hold between 24% and 75% of a group's windows (all windows: 20%). Three of the 24 tests had too few events. Average charts: in the store, `nl_results/crypto_models/run/`.
- **Power:** a find needed about 16 bp a day in the judging years, a cluster 25. No planted effect was ever sent through the search. "Not shown" is weak here.

## Tests without power

"No power" means the test could hardly have seen a realistic effect. By the plan's list and not found: the four books at 4 hours, the network's book and lead over ridge at 7 days, the lead of trees and mix over ridge at 7 days, both tests of refitting.
By the run's own error figures the books of ridge, trees and mix at 7 days belong there too: they needed 58 to 70 bp a week.

## Does anything deserve the one read of 2025 and 2026?

**Not these models, by the plan and by the figures.** Only the owner can order it.

- **The plan's order puts the map's 28-day trend rule before any model,** and one rule at most is proposed. Among the models the trees would be first.
- **They miss the owner's measure.** The largest loss is 73% to 79% where holding all coins lost 86% to 87%; two thirds of that would be 58%. Both halves of the measure held in at most 0.4% of the resampled histories. The run's list of candidates is empty.
- **What the read could show:** 723 days detect 8.3 bp a day with 80% probability. If the trees' 7.6 is true, the chance to confirm it is about 74%; if the 5.6 of 2023 and 2024 is true, about 51%.
- **What it could not show:** that anyone could earn it. At the costs of a private account (25 bp in the plan) the gain is below zero in the years already read.

## What follows, by the plan

- **All three parts have now run.** The common list holds the 28-day trend rule of the map, then the trees, the network and the mix at 24 hours, as passes without the owner's measure.
- **Later models are fitted once a year,** since test 4 did not pass. The three passes rest on monthly fits: with yearly fits the trees make 4.4 bp instead of 7.6. The owner prefers parameters that adapt; this test leans his way and cannot prove it.
- **No second set of inputs, sizes or targets on these years.** A slower or cheaper version is a new plan, on the owner's word.

## Deviations and remarks

1. The run stopped and was finished as described above. The proper repair waits in `docs/research/lines/crypto/pending/README.md`.
2. Finishing took several starts because of the memory limit of the day. None changed a stored file, and only the complete one wrote to the register (292 rows). The limit was 12 GB; three starts were stopped at 13.7 to 15.6 GB, and the search that counted peaked at 13.7 for a few seconds.
3. The noise check never ran the last steps with nothing found, so it could not see the fault.
4. `importance.csv` is wrong for M2 and MF (above). No test depends on it.
5. The run's column `t` in `models.csv` is a t-value, not a return.
6. The family of the search had 34 tests, not 44, since only 10 finds went forward. With 44 nothing changes.
7. No price series is in the result files. Names of typical coins and days stay in the store.

## Limits

- One exchange, three test years, one factor behind nearly all coins. The same years were read by the map before.
- About 29 coins held at a time, orders assumed very small (about USD 500 at the volume floor), spreads estimated from trades.
- **Not recomputed:** the grouping of the network's clusters, four of the ten finds, the waiting orders, the owner's measure by resampling, and the fits themselves (only ridge and trees of one month were fitted again).
- Code of the recomputation: `scripts/nl/tests_crypto_models_recheck/`; tables: `recheck/`.
