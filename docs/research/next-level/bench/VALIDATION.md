# Test bench: does it work, and what is a verdict worth?

Team 2A, 22 December 2026. Library: `scripts/nl/bench/`. Figures of part 3: `validation.json`, made by `scripts/nl/bench/calibrate.py` (commands in its header,
seeds fixed). Simulated data only; no strategy was run on real prices. Real ETF returns were used once, to set the simulator's volatility, tails and correlations.

## The answer first

- **A Tier A verdict can be trusted as a statistic.** Of 9,030 simulated strategies without any edge none reached it (at most 0.04% with 95% confidence); of 3,000 that only
  carried market exposure 4 did (0.13%).
- **A "no" says little for weak or young strategies.** With 10 years of development data a strategy with a true Sharpe ratio of 0.5 reaches Tier A in about one case in ten, with 25 years in
  about three in ten. Most pre-registrations expect a true Sharpe between 0.15 and 0.5. "Nothing passes" is therefore the likely outcome of this programme even if several ideas are
  sound. The right words for a failure are "not shown", with the smallest detectable Sharpe next to it, not "does not work".
- **Tier B is not evidence of skill.** 7 to 12% of strategies with market exposure and no alpha reach it, because replication (6) can stand in for alpha (3), and market exposure replicates.
- All rates assume that criteria 1, 8 and 9 (economic reason, tradable, re-implementation) are met. They are upper bounds in that respect.

## 1. Is the arithmetic right?

| Check | Result |
|---|---|
| Hand-computed examples of 3 to 5 days: drift, cost, borrow, financing, cash, lag, missing price, delisting, split, dividend, whole shares, roll, open and close fills | agree |
| `quantdesk/backtest.py`: one instrument; many instruments rebalanced daily | gross returns agree to 1e-12. Net differs for a known reason: the old engine ignores the trade that undoes the drift, and subtracts costs where this one multiplies |
| Second implementation by an independent worker who had not written the library | see the table below |
| `statsmodels` for Newey-West | agree to 1e-8 |
| `sleeves.py` against the lead's own version, written from the text of `multi_premium` | 25 random books, weights agree to 3e-6 (the search step of that version) |
| Timing | a signal that knows the return of t+1 earns it at lag 0 and not at lag 1; one that knows t+2 earns it at lag 1 |

| Second implementation | Random cases | Largest difference |
|---|---|---|
| Daily engine (shorts, leverage, gaps, delistings, lags 0 to 2) | 240 | 9e-16 |
| Whole-share account | 240 | 1e-15, no share count differs |
| Futures account with rolls | 240 | 0 |
| Newey-West t | 240 | 9e-13 |
| Overfitting probability (CSCV) | 241 | 0 |
| Deflated Sharpe | 240 | 7e-13 |
| Walk-forward with plateau choice | 240 | 0 |
| Bootstrap quantiles (distribution) | 200 | within simulation noise |

**Published values** (sources and links in `sources_stats.md`; several are from the authors' slides, because the journal files could not be opened):

| Statistic | Printed | Computed |
|---|---|---|
| Deflated Sharpe, 100 trials: hurdle a day, result | 0.1132, 0.9004 | 0.1132, 0.9004 |
| Deflated Sharpe, 46 trials | 0.9505 | 0.9505 |
| Probabilistic Sharpe, three cases | 0.913, 0.982, 0.953 | 0.913, 0.982, 0.953 |
| Minimum track record, years, four cases | 2.73, 2.83, 3.24, 4.99 | 2.73, 2.83, 3.24, 4.99 |
| Standard errors of Lo (2002), Table 1 | 88 entries | all within 0.0005 |
| Benjamini-Hochberg (1995), 15 p-values | 4 rejected | 4 rejected |
| Bootstrap block length, two AR(1) cases | 11.47, 8.99 | 11.47, 8.99 |

No published worked example was found for the overfitting probability. It rests on the second implementation.

## 2. Does it catch mistakes?

- **Changed code.** 173 deliberate single errors were put into a copy. The first tests missed 18; 13 of those now have a test. Of the other five, three change nothing, one is harmless and one touches only a cost in the simulator.
- **Look-ahead probe.** 20 cheating signals and 12 honest ones, 10 random seeds each, with the present version: 16 cheats are caught every time, no honest signal is rejected. Three more, which use the
  place where the data end, give a warning instead (so does one honest signal that reads the holiday calendar). **Not detectable:** a table stamped with its reference date instead of its publication date (a
  warning asks for the date), and data that a signal loads by itself.
- **Minute bars.** 760 runs of leaky signals all caught, 160 honest runs all passed. An early close that is missing from the calendar can only be warned about.
- **Defects found by the attack in the first version**, all repaired before any real use: a signal could overwrite the prices it was paid on; an all-cash account had a Sharpe ratio
  made of rounding noise; a price missing on the last day counted as a delisting; evidence was not tied to the candidate; dates kept as text passed the guard; the deflated Sharpe used
  the spread of the grid only; the code commit could be frozen again after the locked read.
- **The guard is a seat belt, not a lock.** It cannot stop someone who loads the data by hand or keeps a copy of a locked panel, and git is the only record that a line of `locked_reads.csv` was deleted.

**Speed.** 12 cells, 100 instruments, 20 years, daily rebalancing: 0.43 seconds (limit: one minute).

## 3. How often is the bar right?

54,072 simulated candidates: 12 cells each, 10 instruments, 5 basis points a side, lag 1, 4 locked years, 15 replication years, one replication set. Markets have fat tails, volatility
that clusters, correlations that rise in stress, and slightly negative autocorrelation. Headline: grid average unless stated. Numbers are percent of candidates; brackets are 95% intervals.
"As amended" means protocol amendment A4: for a grid-average headline the overfitting probability is reported and is no gate.

### 3.1 Strategies that deserve to fail

| Strategies | Years | n | 2: interval above 0 | 3: alpha t 2.0 (diversifier: mix gain) | 4a: deflated Sharpe | 4b: PBO at most 0.2 | 5: locked | 6: replication | 7: plateau etc. | **Tier A as amended** | Tier A with PBO gate | Tier A or B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no edge, true net Sharpe 0 | 10 | 3010 | 3.6 | 1.1 | 1.3 | 12.1 | 19.4 | 3.2 | 7.1 | 0.0 (0.0 to 0.1) | 0.0 | 0.2 |
| no edge, true net Sharpe 0 | 15 | 3010 | 3.1 | 1.9 | 1.2 | 12.4 | 20.7 | 2.9 | 7.4 | 0.0 (0.0 to 0.1) | 0.0 | 0.3 |
| no edge, true net Sharpe 0 | 25 | 3010 | 3.4 | 1.9 | 1.6 | 12.8 | 20.4 | 3.5 | 9.7 | 0.0 (0.0 to 0.1) | 0.0 | 0.5 |
| raw rules after their costs | 10 | 1001 | 1.7 | 0.5 | 0.7 | 13.6 | 12.4 | 1.8 | 4.0 | 0.0 (0.0 to 0.4) | 0.0 | 0.1 |
| raw rules after their costs | 15 | 1001 | 1.8 | 0.7 | 0.5 | 16.4 | 12.7 | 1.5 | 4.5 | 0.0 (0.0 to 0.4) | 0.0 | 0.0 |
| raw rules after their costs | 25 | 1001 | 0.9 | 0.1 | 0.2 | 15.0 | 14.5 | 1.4 | 4.5 | 0.0 (0.0 to 0.4) | 0.0 | 0.0 |
| market exposure, no alpha | 10 | 1000 | 30.2 | 0.8 | 13.7 | 9.5 | 53.1 | 42.9 | 41.7 | 0.2 (0.1 to 0.7) | 0.0 | 7.2 |
| market exposure, no alpha | 15 | 1000 | 37.7 | 1.0 | 19.4 | 14.3 | 58.5 | 40.5 | 52.4 | 0.1 (0.0 to 0.6) | 0.0 | 9.2 |
| market exposure, no alpha | 25 | 1000 | 44.6 | 0.8 | 26.6 | 17.3 | 58.8 | 43.7 | 66.6 | 0.1 (0.0 to 0.6) | 0.0 | 12.3 |
| no edge, judged as diversifier | 10 | 1001 | 2.7 | 0.5 | 0.6 | 12.7 | 18.3 | 3.7 | 5.0 | 0.0 (0.0 to 0.4) | 0.0 | 0.1 |
| no edge, judged as diversifier | 15 | 1001 | 1.8 | 0.1 | 0.3 | 12.7 | 18.5 | 3.2 | 7.0 | 0.0 (0.0 to 0.4) | 0.0 | 0.2 |
| no edge, judged as diversifier | 25 | 1001 | 2.5 | 0.2 | 1.0 | 12.2 | 19.9 | 3.2 | 8.2 | 0.0 (0.0 to 0.4) | 0.0 | 0.6 |

- The interval of criterion 2 lets 3.1 to 3.6% of no-edge strategies through, not the nominal 2.5%: bootstrap intervals are slightly too narrow when volatility clusters (measured coverage 92.7 to 95.8% instead of 95%, lowest with volatility clustering). The other criteria make up for it.
- The condition of amendment A4 (at most 1.0% with no edge, 2.5% for market exposure) is met. It also holds if candidates are judged as diversifiers and criterion 6 is dropped
  altogether, which bounds any number of replication sets: 0.06% and 0.47%.
- In a programme of 13 candidates without any edge, fewer than 0.01 false Tier A results are expected. For 13 candidates with market exposure only, 0.02 Tier A and 0.9 to 1.6 Tier B.

### 3.2 Strategies that deserve to pass

| Alpha strategy | True Sharpe | Tier A, 10 y | 15 y | 25 y | with PBO gate, 10 y | 15 y | 25 y | Tier A or B, 10 y | 15 y | 25 y |
|---|---|---|---|---|---|---|---|---|---|---|
| all cells equally good | 0.3 | 1.0 | 2.1 | 4.3 | 0.0 | 0.1 | 0.4 | 7.7 | 12.3 | 18.0 |
| all cells equally good | 0.5 | 9.5 | 16.0 | 29.5 | 0.3 | 1.1 | 1.8 | 26.3 | 36.9 | 54.8 |
| all cells equally good | 0.8 | 42.6 | 58.8 | 72.9 | 5.0 | 4.8 | 9.4 | 63.7 | 71.4 | 77.9 |
| all cells equally good | 1.0 | 64.9 | 78.5 | 85.3 | 7.1 | 11.1 | 12.0 | 77.1 | 83.4 | 86.0 |
| cells differ (best to a third) | 0.3 | 1.1 | 1.8 | 3.1 | 0.2 | 0.5 | 0.9 | 7.7 | 12.5 | 19.1 |
| cells differ (best to a third) | 0.5 | 5.6 | 12.7 | 17.6 | 1.7 | 6.3 | 11.7 | 26.1 | 37.6 | 54.7 |
| cells differ (best to a third) | 0.8 | 23.5 | 38.5 | 55.8 | 15.7 | 30.6 | 51.3 | 56.7 | 73.6 | 80.4 |
| cells differ (best to a third) | 1.0 | 43.9 | 57.4 | 74.1 | 35.6 | 53.4 | 72.3 | 76.2 | 82.1 | 86.8 |

As a diversifier, uncorrelated to a benchmark with a Sharpe of 0.4:

| True Sharpe | Tier A, 10 y | 15 y | 25 y | mix gain alone, 10 y | 15 y | 25 y |
|---|---|---|---|---|---|---|
| 0.0 | 0.0 | 0.0 | 0.0 | 0.5 | 0.1 | 0.2 |
| 0.3 | 0.2 | 1.1 | 2.8 | 3.9 | 5.2 | 5.2 |
| 0.5 | 5.2 | 12.8 | 22.3 | 12.8 | 17.8 | 26.9 |
| 0.8 | 37.5 | 56.2 | 71.6 | 41.3 | 62.5 | 83.4 |
| 1.0 | 57.6 | 79.6 | 85.9 | 66.2 | 84.6 | 96.5 |

What each criterion lets through:

| Criterion (15 years, equal cells) | 0.3 | 0.5 | 0.8 | 1.0 |
|---|---|---|---|---|
| 2: interval above zero | 29.1 | 58.6 | 89.8 | 96.6 |
| 2: positive at double cost | 84.9 | 96.7 | 99.9 | 100.0 |
| 3: alpha t at least 2.0 | 41.2 | 77.4 | 96.3 | 99.3 |
| 3: alpha t at least 3.0 | 16.3 | 48.7 | 85.4 | 94.9 |
| 4a: deflated Sharpe 0.95 | 14.6 | 40.0 | 79.2 | 92.4 |
| 4b: PBO at most 0.20 | 11.4 | 12.3 | 12.2 | 14.2 |
| 5: locked period, 4 years | 54.7 | 68.8 | 80.9 | 86.8 |
| 6: replication, 15 years | 32.2 | 69.1 | 95.4 | 99.0 |
| 7: plateau 70% | 84.4 | 95.6 | 99.8 | 100.0 |
| 7: largest year at most half | 48.9 | 76.2 | 97.2 | 99.4 |
| 7: without the best 10 days | 52.5 | 81.3 | 97.5 | 99.5 |

- No single criterion is to blame. At a Sharpe of 0.5 the deflated Sharpe and the interval cost most; at 0.8 and above it is the **four-year locked period**, which fails 13 to 19% of good strategies by chance.
- A hurdle of 3.0 for the alpha t (`loser_eom`) costs about a third of the chance at a Sharpe of 0.5.

### 3.3 The overfitting probability

| Shape | True Sharpe | Years | PBO 5 / 25 / 50 / 75 / 95% | share at most 0.20 |
|---|---|---|---|---|
| plateau | 0.0 | 15 | 0.11 / 0.32 / 0.50 / 0.69 / 0.88 | 12% |
| hill | 0.3 | 15 | 0.02 / 0.15 / 0.31 / 0.52 / 0.80 | 34% |
| plateau | 0.3 | 15 | 0.11 / 0.33 / 0.51 / 0.70 / 0.88 | 11% |
| hill | 0.5 | 15 | 0.00 / 0.04 / 0.14 / 0.33 / 0.68 | 59% |
| plateau | 0.5 | 15 | 0.10 / 0.31 / 0.50 / 0.68 / 0.88 | 12% |
| hill | 0.8 | 15 | 0.00 / 0.00 / 0.03 / 0.12 / 0.38 | 85% |
| plateau | 0.8 | 15 | 0.11 / 0.30 / 0.49 / 0.69 / 0.87 | 12% |
| hill | 1.0 | 15 | 0.00 / 0.00 / 0.01 / 0.05 / 0.26 | 93% |
| plateau | 1.0 | 15 | 0.10 / 0.30 / 0.51 / 0.70 / 0.89 | 14% |

It asks: does the best cell in one half of the data stay in the upper half in the other? Where all cells are equally good the winner is random and the answer is a coin toss, **however good the strategy
is**. The gate rejected 86 to 89% of such strategies, at a true Sharpe of 1.0 as at 0. It works as intended where cells differ and one is picked. The lead confirmed this with separate code and plain normal returns.

### 3.4 Average or walk-forward

| Strategy | True Sharpe | average 10 y | walk-forward 10 y | average 15 y | walk-forward 15 y | average 25 y | walk-forward 25 y |
|---|---|---|---|---|---|---|---|
| no edge | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| alpha, equal cells | 0.5 | 9.5 | 0.2 | 16.0 | 1.0 | 29.5 | 2.5 |
| alpha, equal cells | 0.8 | 42.6 | 3.2 | 58.8 | 3.6 | 72.9 | 8.1 |
| alpha, cells differ | 0.5 | 5.6 | 3.8 | 12.7 | 12.2 | 17.6 | 29.3 |
| alpha, cells differ | 0.8 | 23.5 | 26.0 | 38.5 | 52.2 | 55.8 | 73.9 |

The walk-forward is judged with the gate, because it does pick a cell. With equal cells the average is far better; where the cells differ a lot the walk-forward is level or better, clearly so with 25 years. All 13 pre-registrations use the average.

### 3.5 How to read a result

Smallest true Sharpe that the development data find with 80% power (median):

| Years | Grid average | Walk-forward (5 years shorter) |
|---|---|---|
| 10 | 0.80 | 1.13 |
| 15 | 0.66 | 0.81 |
| 25 | 0.52 | 0.58 |

**Expect less than the backtest shows.** Development Sharpe of strategies that passed criteria 2, 3 and 4 (cells differ), against the truth:

| Years | True Sharpe planted | Development Sharpe of all | of those that pass 2, 3 and 4 with PBO gate | their true Sharpe | their locked Sharpe |
|---|---|---|---|---|---|
| 10 | 0.3 | 0.322 | 0.969 | 0.3 | 0.478 |
| 10 | 0.5 | 0.528 | 1.045 | 0.5 | 0.564 |
| 10 | 0.8 | 0.849 | 1.183 | 0.8 | 0.826 |
| 10 | 1.0 | 1.053 | 1.291 | 1.0 | 1.089 |
| 15 | 0.3 | 0.306 | 0.823 | 0.3 | 0.439 |
| 15 | 0.5 | 0.53 | 0.854 | 0.5 | 0.576 |
| 15 | 0.8 | 0.836 | 1.037 | 0.8 | 0.901 |
| 15 | 1.0 | 1.05 | 1.185 | 1.0 | 1.117 |
| 25 | 0.3 | 0.31 | 0.629 | 0.3 | 0.292 |
| 25 | 0.5 | 0.515 | 0.72 | 0.5 | 0.603 |
| 25 | 0.8 | 0.83 | 0.93 | 0.8 | 0.9 |
| 25 | 1.0 | 1.029 | 1.083 | 1.0 | 1.107 |

With 10 years of data a strategy that passes and truly has 0.5 shows about 1.0 on average.

**Picking the best cell and hiding the search**, for comparison:

| Best cell shown as the only trial | 10 y | 15 y | 25 y |
|---|---|---|---|
| no edge: interval above 0 | 10.1 | 9.2 | 9.9 |
| no edge: criteria 2, 3 and 4 | 3.5 | 3.5 | 4.2 |
| no edge: Tier A | 0.1 | 0.0 | 0.1 |

**Benjamini-Hochberg at 10%** over a programme of 20 (with three true ones of Sharpe 0.8, or none):

| Years | Programme of 20 | False discovery rate | Chance of any false one | True ones found |
|---|---|---|---|---|
| 10 | null | 10.4% | 10.4% | - |
| 10 | 3of20_plateau | 8.6% | 23.6% | 67% |
| 10 | 3of20_hill | 8.5% | 23.5% | 67% |
| 15 | null | 8.7% | 8.7% | - |
| 15 | 3of20_plateau | 7.5% | 24.1% | 84% |
| 15 | 3of20_hill | 7.2% | 23.4% | 86% |
| 25 | null | 9.0% | 9.0% | - |
| 25 | 3of20_plateau | 10.2% | 34.5% | 98% |
| 25 | 3of20_hill | 10.2% | 34.5% | 97% |

### 3.6 The same through the real engine

420 candidates (15 years, raw rules after costs) went through `run_grid`, `headline`, `tier.from_results` and `tier.check` instead of the fast path of the simulation. Largest difference in any number: 2e-10. Decisions that differ: 0. Time: 6 minutes.

## 4. Limits

- The simulated tails are a little milder than the real ones (daily skewness and kurtosis are close, the most volatile months are calmer: 50% against 62% annualised), so false positives may be slightly understated.
- Real strategies have edges that fade, costs that rise and data with errors. The power table has none of that: real chances are lower.
- **Known premia count as alpha here.** In the simulation the only reward for risk is the market, and that is the benchmark. Since amendment A6 other factors are reported and are no gate. A strategy that merely
  holds momentum, value or credit risk can therefore pass criterion 3, and the 0.13% does not cover that case: read the reported factor alphas before calling a pass "skill".
- One replication set and 12 cells were simulated. More sets help a good candidate and one without alpha alike.
- Sample Sharpe ratios are not exactly centred: about 5% too high for good strategies, because most samples are calmer than the average one.
- The simulation knows neither survivorship nor selection of ideas from published results. The deflated Sharpe counts only our own trials, not those of the literature.
- The four defects noted in `quantdesk/validation.py` (used by the site) were not touched: a constant series gets a huge Sharpe; `deflated_sharpe(n_trials=100)` without trial Sharpes silently deflates nothing;
  the variance across trials uses N instead of N-1; the block length takes the lag as the paper words it, while reference code takes one more.
