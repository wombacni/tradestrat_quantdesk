# Crypto: the research programme

25 December 2026; results added on 27 December. The owner released the programme the same day and left the decisions to the lead
(section 10). **All three parts have run: section 13 has the results.** Sections 1 to 12 are the text as written before any price was read.
Three plans hold every definition:
[`crypto_map`](../../next-level/prereg/crypto_map.md), [`crypto_models`](../../next-level/prereg/crypto_models.md),
[`crypto_engine`](../../next-level/prereg/crypto_engine.md).

## 1. In short

- **Three parts on one shared base:** a wide map of simple signals and pairs, learned models with a search for new signals, and
  the chart engine on coins.
- **Holding times from 15 minutes to four weeks.** Large, middle and small coins above USD 5 million a day. Dead coins are
  included.
- **New against the stock tests:** the side of every trade is known, not guessed, and open interest and funding show how crowded a
  market is.
- **Honest expectation:** about 1 in 8 that we find a rule that earns more than holding after costs, about 1 in 20 that it also
  holds in 2025 and 2026. Cutting the losses of holding at about the same return in the tested years is more likely, about 1 in 5.
- **2025 and 2026 stay locked.** One rule at most gets one look at them, and you decide on it.

## 2. Your wishes and where they are answered

| Your wish | Part | Where |
|---|---|---|
| Momentum strategies | map; models | T1 to T4 (40 tests); past returns are among the models' inputs |
| As much as holding or more, with clearly less drawdown | map | R (12 tests, six rules); T1; **"the owner's measure"**, shown for every rule |
| Holding for minutes | map | short level: 15 minutes, 1 and 4 hours, 37 tests, judged after costs |
| Holding for hours and days | map; models; engine | middle level: 12 hours to 3 days, 62 tests; models at 4 and 24 hours; 4-hour charts |
| Holding for weeks | map; models; engine | long level: 7 to 28 days, 55 tests; models at 7 days; daily charts |
| Several chances, not one trade every few months | all | condition for any proposal: at least 24 round trips a year, never flat for more than 60 days; a table of chances for every rule |
| The balance of buyers and sellers as information | map; models; engine | B (65 tests); 17 of 58 inputs; R2 and S in the engine |
| Your reading (buying leads to gains) and the opposite (forced selling, then recovery) | map; engine | every test of the balance is read both ways, and the result names the reading that won |
| This week's themes again on the new data | all | section 4; pairs are family P (8 tests) |
| Price levels where orders cluster | map; engine | attract, hold, break: B5, B6 and five path tests; V in the engine (12) |
| A pattern breaks one way with higher probability | engine | does the true balance forecast the break better than without it (geometry); does it pay (E2, E3) |
| Chart patterns recognised early | engine | formation forecasts; early against waiting (6 tests) |
| See how the engine reads a chart | engine | the viewer on coins, with a new strip: who pushed while the pattern formed |
| Large and small coins | all | every result by three size classes |
| What is worth testing in smaller coins | map | K (38 tests), explained in section 5 |
| Not the junk | all | USD 5 million median daily volume over 30 days, on the day; filters against made volume; dead coins stay to their end |
| Do you find signals yourself? | models | 80 features searched on 2020 to 2022, judged on 2023 and 2024; the network's own twelve groups of charts, tested the same way |
| Neural networks | models; engine | a network on raw bars with signed volume; the chart engine |
| Parameters estimated again as data arrives | models; map; engine | monthly fits as the headline, tested against quarterly and yearly; T2 settings re-chosen monthly; engine updated monthly |
| Real money one day | all | fills one full bar late, spread from the data, three fee levels, waiting orders with partial fills, stated order sizes |
| Tradability from Germany is no condition | all | spot and perpetuals reported apart; fees as scenarios of 5, 10 and 25 bp; no venue assumed |
| "Nothing is there" is too harsh | all | "not shown with these data and tools", with the smallest effect we could have seen |

## 3. The three parts and their order

| | Part | Question | Tests that count |
|---|---|---|---|
| 0 | shared base | tables, eligibility, costs, statistics, made-up markets; counts of coins and signals | none |
| 1 | **crypto_map** | which simple signals go with later returns, where and for how long? | 154 on prices, 12 on risk = **166**; 5 on price paths are described only |
| 2 | **crypto_models** | do models see more, and what do they find themselves? | 35 on models, up to 44 on discoveries = **79**, after a search over 160 |
| 3 | **crypto_engine** | does the chart engine work on coins, and does the true balance help it? | 52 on prices, 12 on chart shapes = **64** |

*All three parts run, whatever the map finds.* *Why this order.* Cheap and readable first. The map builds the tables and cost
figures the others need, and has the simple rules a model must beat.

*No contamination.* All three plans are frozen **before the first run of the first**. Parts 2 and 3 may use the map's tables,
costs, coin counts and made-up markets. They may not use which signals did well. If you want something changed after seeing a
result, it becomes a new version with its own count. Changes after a noise check are allowed once, from made-up data only, before
the freeze.

*The engine can be built beside part 2;* it needs only the shared base.

## 4. How this programme reruns the week's themes on coins

| This week on stocks | Its answer there | The same question on coins |
|---|---|---|
| Relative strength over one to four weeks (`x_rs_short_map`) | none of 135 cells passed | map T2 and T3, with Bitcoin in the place of the sector; now read in both directions |
| Learned models (`x_rs_short_models`) | no model beat ridge, none paid | crypto_models, 35 tests; ridge may win this time |
| Chart patterns and the engine (`chart_patterns`) | patterns were seen coming, prices were not | crypto_engine, 64 tests, with the true balance of buyers and sellers |
| Pairs in ranges (`pairs_range`) | none of 10 tests passed | map P, 8 tests: coins against Bitcoin and Ether, twins, quiet markets |
| Momentum with the companies that disappeared (`reruns_wave1`) | the missing names had not flattered the records | map T1 to T4, on coins that include the dead ones from the start |

## 5. What is worth testing in smaller coins

Fewer professionals means slower and more one-sided prices. It also means wide spreads and small orders: at the floor, an order
without impact is about USD 500. Seven effects, 38 tests:

| Idea | Why it could exist | What speaks against it |
|---|---|---|
| Large coins move first, small ones follow with a delay | attention and arbitrage arrive later | thin coins show old prices, which looks the same; we wait one bar |
| The day's extreme winners and losers | crowds chase, then leave; forced sales overshoot | the spread is widest right there |
| New listings | early holders sell for weeks | few cases, all different |
| Hours of the day and the weekend | who trades changes with the clock | known ideas; costs come due every day |
| Heavy volume without a price move | someone builds or unloads a position | made volume looks the same; two filters |
| Illiquid coins and lottery-like coins | holders want to be paid, or overpay for a chance | hard to trade by definition |
| Small against large in general | more risk | mostly one bet on the market's mood |

Most gains in published coin studies sit in small coins. So do the costs. And much of the reported profit came from selling short,
which counts for nothing here.

## 6. Data and periods

- **Source:** the free Binance archive; your own research and trading only, never passed on, so nothing of it goes to git or the
  site except statistics.
- **Used:** 5-minute, hourly and daily bars with taker-buy volume (spot from 2017, perpetuals from 2020), funding (2020), open
  interest and long/short ratios (September 2020), trades by size (2021) and depth (2023) for up to 100 coins a year: the 30 most
  traded and 70 drawn at random, only among coins that clear the USD 5 million floor at some time.
- **Coins listed at mid-year,** spot: 111 (2020), 228 (2021), 320 (2022), 339 (2023), 378 (2024). How many clear the floor is
  counted first; we plan with about 100 (a guess).
- **Development** to 31 December 2024. **Locked** from 1 January 2025 to 24 December 2026. The loader refuses these files before
  opening them.
- **Not blind:** the desk has read Bitcoin and Ether, and trend rules on 37 other coins, to December 2026. We know that on Bitcoin
  and Ether both trend and holding lost against T-bills in 2025 and 2026. So trend rules are judged without Bitcoin and Ether, and
  for them the locked years are a check, not a proof. Comparisons between coins, and signed volume, are unseen there.

**What the sample can decide**

| Level | Roughly independent periods | What it can see |
|---|---|---|
| short (to 4 hours) | 1,461 days | almost anything; costs decide |
| middle (to 3 days) | 261 weeks | 0.1 to 0.3 points for one test alone, 0.2 to 0.5 inside the family |
| long (to 4 weeks) | 65 windows of four weeks, about two market cycles | only large effects: 0.7 points in a week alone, 1.2 in the family |

Return against holding cannot be settled over seven years. Loss against holding can.

## 7. What counts as a pass

Fixed before the run. A signal passes if it
1. survives the control for the number of tests (at most about one in ten finds false);
2. holds without its best year and in two of three size classes, or is a declared small-coin effect that holds in both halves of
   the period;
3. pays as a long-only book after 10 bp a side and the measured half-spread;
4. adds something to holding, plain trend, reversal and momentum.

Perpetual shorts are shown and never counted. Then, and only after all three parts have run, **one** rule is proposed, the
simplest that passed, with one read of the locked period. A winner that is a trend or drawdown rule also needs a period on a paper
account, because we know 2025 and 2026 for it. For drawdown rules a pass means: the bad weeks are milder than those of the same
coins *simply held smaller*, on large coins and on all coins.

**The owner's measure:** in how many of 10,000 resampled histories did the rule earn at least as much as holding, with a largest
loss of at most two thirds?

## 8. How likely is what

Judgement, from this week's literature note and the desk's own results.

| Outcome | Chance |
|---|---|
| Some price signal passes the statistics in the map | 50% |
| One that also pays after costs and adds something | 10% |
| A pairs signal passes; and pays | 12%; 2% |
| A drawdown rule passes; and reaches your measure | 40%; 20% |
| A short-term signal (to 4 hours) pays | 10% |
| A learned model beats a plain ridge regression; one that pays and adds something | 12%; 7% |
| A signal found by the search holds in the judging years; and pays | 35%; 6% |
| The true balance improves the forecast of a break; a chart rule pays | 35%; 5% |
| Your reading of the balance is the right one, where something passes | 35% |
| **A rule that earns more than holding gets proposed; and holds in 2025 and 2026** | **12%; 5%** |

*Why so low:* published coin factors shrank when their errors were fixed, trend on Bitcoin fell from a Sharpe ratio of 1.57 to
0.54, and gains sit where trading is dear. *Why still worth it:* the data are better than anything we had for stocks, the market
is less professional, and the questions about the balance get their first fair test.

## 9. Time and storage

Projected, not measured. One laptop, two processes.

| | Noise check | Run | Disk |
|---|---|---|---|
| shared tables | | 3 to 5 h | 12 GB |
| map | 9 h | 5 to 7 h | (in the tables) |
| models | 13 h | 17 h | 6 GB |
| engine | 12 h | 14 h | 5 GB |
| **all** | **34 h** | **about 41 h** | **23 GB** |

- **About 75 hours of computing, eight or nine nights.** Building and testing the code comes on top.
- **Download:** about 23 to 27 hours for everything planned (the first half-hour ran at 11 files a second): open interest and
  ratios take about half of it, trades and depth 9 hours.
- **Disk:** about 100 GB for the archive and 25 GB for research. Of about 190 GB free the download keeps 40 in reserve, which
  leaves 150. It fits because the second copy of the drawn trade and depth tables (40 GB) is skipped.
- **All tests run on 5-minute bars or longer.** One-minute resolution enters only in two groups of cells, B6 (resting orders) and
  B7 (large against small orders).

## 10. Decisions taken

You asked on 25 December to run everything without asking back. The lead decided:

| | Question | Decision |
|---|---|---|
| 1 | May the archive be used? | Yes: you confirmed it for your private project. **The training setting of the AI account stays yours to check;** the archive's terms ask that no provider trains on the data |
| 2 | What counts as "like holding, with clearly less drawdown", and as "several chances"? | Return at least that of holding, largest loss at most two thirds of holding's; at least 24 round trips a year, no flat spell above 60 days |
| 3 | Do parts 2 and 3 run if the map shows nothing? | Yes, all three run. All three are frozen before the first real run |
| 4 | One-minute bars? | No. 5 minutes for every test; one-minute resolution only in B6 and B7 |
| 5 | Is the locked read enough for a trend or drawdown winner? | No. It also needs a period on a paper account |

## 11. What we leave out, and why

- **Holding for seconds, or trading the order book.** It needs a machine next to the exchange. The literature finds effects below
  the fees.
- **Larger networks and ready-made time-series models.** Tried or read about this week, without gain.
- **Collecting funding as a strategy of its own.** It was negative in 2025, and it is not one of your wishes. Funding serves as a
  warning signal here.
- **On-chain data.** The desk found no signal that held out of sample.
- **Stops and targets before a signal is shown.** They reshape results and do not create them.

## 12. Weak points

- One exchange, about two cycles, and one factor that moves nearly all coins.
- Size means trading volume, since no free history of market values is complete.
- Spreads are estimated from trades. Exact quotes are not in the archive.
- 309 named tests on the same seven years. Each part controls its own false finds; the programme as a whole will still show some.
  That is why only one rule goes further.

## 13. Results (27 December 2026)

**One rule and three models passed their plans. None is a strategy to propose now.** 2025 and 2026 were not opened.

| | `crypto_map` | `crypto_models` | `crypto_engine` |
|---|---|---|---|
| Tests | 154 on prices, 12 on risk | 35 on models, 34 on discoveries | 52 on prices, 12 on chart shapes |
| Left after the control for false finds | 20 of 154; 0 of 12 | 21 of 35; 0 of 34 | 0 of 52 |
| **Passed the plan** | **1:** hold a coin only above its price of 28 days ago | **3:** trees, network and their mix, one day ahead | **none** |
| What it made | 24% a year, largest loss 35% (Bitcoin 30%, 81%), 2018 to 2024 | 7 bp a day more than coins of the same size, 2022 to 2024 | picks: -24 bp (4 hours), -7 bp (daily) after costs |
| What speaks against it | t 2.17 where 2 is asked, all of the margin from March 2020; t 1.0 against Bitcoin with its own trend rule | the books **lost** 11% to 14% a year with a loss above 70%; nothing left at double costs; weaker since 2023 | patterns are seen coming, on random prices as well |
| The owner's measure | not met against Bitcoin (36% of resampled histories) | not met | no rule to measure |
| Details | [`CRYPTO_MAP.md`](../../next-level/results/crypto_map/CRYPTO_MAP.md) | [`CRYPTO_MODELS.md`](../../next-level/results/crypto_models/CRYPTO_MODELS.md) | [`CRYPTO_ENGINE.md`](../../next-level/results/crypto_engine/CRYPTO_ENGINE.md) |

**Your questions, answered shortly**

- **As much as holding, with clearly less loss?** Less loss: yes, with the trend rule. As much return: not against Bitcoin. All 12 drawdown tests failed.
- **Short holding times?** None of 37 tests up to four hours pays after costs.
- **Does buying lead to gains?** The sign is right where something shows (coins that had fallen), and it is too small to pay. In the models and the engine the known side of the trades adds almost nothing.
- **Small coins?** Warnings only: after an extreme day they fall behind. Patterns work no better there.
- **Fitting every month instead of every year?** A hint in favour (+1.8 bp a day, p 0.15), not shown. By the plan later models are fitted yearly.

**What follows, by each plan's own rules**

- **Map:** the 28-day trend rule goes on the common list. Before any proposal it needs a period on a paper account, since trend in 2025 and 2026 is partly known.
- **Models:** the three passes stand behind it on the list, without the owner's measure. No second set of inputs or targets on these years.
- **Engine:** no book, no rule. The line of chart patterns rests until there is a new kind of information.
- **The one read of 2025 and 2026 stays unused.** Only the owner can order it. The scan for token swaps has to run on those files first.

**Against the odds written down before** (section 8): "a rule that earns more than holding gets proposed" had 12% and did not happen. "A model that beats ridge" had 12% and did.

**Three faults on the way.** Five coins had changed the unit of their price; the map ran twice because of it. The models' run stopped at its last step and was finished from its stored fits.
One table of the models was wrong for the networks. Details and fixes: [`pending/README.md`](pending/README.md).

**Beside the programme:** an audit of the chart engine found 28% of its patterns clean to a strict reader. A second version reaches 69%, on recognition alone. It waits for the owner's marks: [`engine2/STAGE1.md`](engine2/STAGE1.md).
