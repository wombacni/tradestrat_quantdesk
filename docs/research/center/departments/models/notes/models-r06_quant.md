# models-r06, gate 1: the one run

*Lead, after the skeptic: the 95% intervals below take months as independent and are too narrow; with blocks of six months A has 0.12 to 1.34 published and 0.02 to 1.22 a day later. "Four times as good" means the ratio, not the money. B from 2017 to 2021, a day later: 0.06.*

30 December 2026. **Answer by the rule's table: closed.** All three conditions fail on form A, and the third fails even with only 0.25 of the dollars short left. No share left would do: without any short-side cost at all the ratio after trading costs is still under 0.7.

Program `scripts/research/center/models/r06_gate1.py`, settings `config/research/ml_signal_crowd.yaml`, tests `tests/test_ml_signal_crowd.py` (16, green), all figures `notes/r06_gate1.json`, monthly series in the store under `nl_results/center/ml_signal_crowd/`. One run, no fault of the code found after it, no further form tried. Nothing after 31 December 2021 was read (limit in every read, asserted).

| Condition on A (lower of the two timings) | Asked | Found | |
|---|---|---|---|
| before costs, 2005-2021 | 1.0 | **0.62** | fails |
| before costs, 2013-2021 | 0.75 | **0.66** | fails |
| after costs, the larger of K and 0.55 left | 0.7 | **-0.22** | fails |
| after costs, 0.25 left | 0.7 | **0.14** | fails: closed |
| the head's third, K alone | 0.7 | **0.00** | fails |

With `daily_predictor` instead: 0.60, 0.62, -0.24, 0.12. "Hangs on the delay" does not apply. With the published timing alone A fails the first and the third condition as well (0.73, 0.79; 0.25 after costs with 0.25 left).

## The three forms (ratio = mean over swing of long less short, a year)

| | A equal shares | B shrunk mean and variance | C accounts, price, trading only |
|---|---|---|---|
| before costs 2005-2021, published / delayed | 0.73 / 0.62 | 1.36 / 1.02 | 0.61 / 0.53 |
| before costs 2013-2021, published / delayed | 0.79 / 0.66 | 1.12 / 0.77 | 0.66 / 0.57 |
| 95% interval of the delayed one, all years | 0.14 to 1.10 | 0.54 to 1.51 | 0.06 to 1.01 |
| after costs with K (lower timing) | 0.00 | 0.30 | -0.03 |
| after costs, larger of K and 0.55 | -0.22 | -0.38 | -0.17 |
| after costs, 0.25 | 0.14 | 0.19 | 0.14 |
| mean and swing a year before costs, delayed | 1.5%, 2.4% | 1.6%, 1.6% | 1.5%, 2.7% |
| mean and swing after costs with K | 0.0%, 2.4% | 0.5%, 1.6% | -0.1%, 2.8% |
| largest loss before / after costs with K | -8% / -14% | -5% / -9% | -10% / -15% |
| a dollar on each side, K: money a year over T-bills, swing, largest loss | 0.6%, 5.8%, -28% | 2.7%, 6.5%, -32% | 0.4%, 5.7%, -28% |
| the same with 0.55 / 0.25: money a year | -0.8% / 1.1% | -0.8% / 1.0% | -0.7% / 1.2% |
| fully paid, K: money a year over T-bills, swing, largest loss | 0.3%, 2.9%, -15% | 1.3%, 3.3%, -18% | 0.2%, 2.9%, -15% |
| costs a year: trading; short side at K (of it lost interest) | 0.4%; 1.1% (0.5%) | 0.5%; 0.6% (0.3%) | 0.4%; 1.2% (0.6%) |
| dollars short left at which nothing is earned | 0.37 | 0.35 | 0.39 |

T-bills paid 1.15% a year in these years. The gate is on A only; B has no gate. B alone meets the two conditions before costs, narrowly (1.02 and 0.77), and none after costs. Its K (0.14 to 0.22) is the case the skeptic warned of; with 0.55 left it is the worst of the three.

## By year, form A

| Year | Signals | K | Published | Delayed | After costs, K, delayed |
|---|---|---|---|---|---|
| 2005 | 70 | 0.45 | 1.4% | 1.2% | -0.4% |
| 2006 | 84 | 0.57 | 2.1% | 2.1% | -1.3% |
| 2007 | 103 | 0.48 | -1.3% | -1.6% | -5.0% |
| 2008 | 113 | 0.29 | 8.1% | 8.2% | 6.2% |
| 2009 | 131 | 0.31 | -5.1% | -4.9% | -6.1% |
| 2010 | 135 | 0.33 | 1.4% | 1.0% | 0.2% |
| 2011 | 141 | 0.33 | 3.1% | 2.5% | 1.7% |
| 2012 | 149 | 0.31 | 2.7% | 2.5% | 1.7% |
| 2013 | 156 | 0.32 | 2.7% | 2.5% | 1.7% |
| 2014 | 162 | 0.30 | 3.0% | 2.8% | 1.9% |
| 2015 | 170 | 0.29 | 2.6% | 2.2% | 1.2% |
| 2016 | 170 | 0.29 | 6.3% | 5.8% | 4.6% |
| 2017 | 174 | 0.32 | -0.8% | -1.1% | -2.5% |
| 2018 | 175 | 0.32 | 0.8% | 0.6% | -1.2% |
| 2019 | 175 | 0.32 | -2.5% | -2.7% | -4.6% |
| 2020 | 174 | 0.32 | -4.5% | -4.9% | -6.0% |
| 2021 | 174 | 0.27 | 10.6% | 9.7% | 8.8% |

## Other readings, form A (before costs, lower timing / after costs with K)

- 2008 and 2021 give 18 of the 30 points summed over all years (published). B and C by year: JSON.
- 2005-08: 1.03 / -0.08. 2009-12: 0.11 / -0.29. 2013-21: 0.66 / 0.15.
- Without January 2021 0.61 / -0.02; March 2020 0.64 / 0.01; March to May 2009 0.81 / 0.14.
- Without the best three months: all years 0.49 / -0.20; 2005-08 0.58; 2009-12 -0.18; 2013-21 0.43. Floor of 50 names 0.55 / -0.06. With the 26 fund signals 0.59 / -0.04.
- By kind: accounts 0.47, price 0.20, analysts 0.24, trading 0.23 (3 signals), 13F 0.65 (5 signals; 0.34 after costs), events 0.24, other -0.28. Options: no book, since in at least one year no signal counts. Spread times 1.5 / 2: -0.09 / -0.18 after costs with K. Fee of 2%: -0.15.
- Largest share of one signal in a month 4.9% (2005; 3.2% in 2006, then 1 to 2%). Largest move by one signal: -0.3 points (`MomRev`, April 2009). No single signal carries the book; single share names cannot be seen in the portfolios.
- **Single signals beside it:** 174 with 36 live months or more, average ratio 0.18 published, 0.15 delayed (1.9% and 1.6% a year at 10% swing), 74% above zero. The joined book is four times as good as the average signal. Mean link between live signals 0.04.

## Second line, long sides only, equal shares, nothing cancelled

Less the market: 0.4 points a year published, 0.3 delayed, -0.1 and -0.2 after 0.5 points of costs; swing 8.0%, ratio -0.01 and -0.03, beta 1.28. After taking out the beta -2.5 points a year before costs. Less all names of the size sort at equal weights (published timing): 0.8 points before, 0.4 after costs, swing 1.4%, ratio 0.62 and 0.27.

## Checks before and after the run

- Made-up worlds: 25 runs without an effect average a ratio within 0.15 of zero, 25 with a planted one find it within 0.15; known costs come back to the last digit; the three answers are each reached.
- Look-ahead: on the **real** tables everything after December 2012 was replaced by noise; shares, sizes and K to 2013 are unchanged for A, B and C, 2014 differs.
- Long less short equals highest less lowest port in every cell. None of the 13,817 live months of the monthly signals lacks its first day, in either daily file.
- Form A written a second time by me in plain loops: months and K agree to the last digit. The checker's own rebuild is separate; I have not opened it.

## Points the text left open, and how I read them

1. **M and n of K** are the names in December of the year before. `K` is capped at 1 (never reached).
2. **K for B:** swing of the parts and names are averaged with B's shares; for A and C that is the plain mean.
3. **B, "60 at least":** the length of the window. One counting signal has fewer than 60 good months in 120 (2018, 2019); it stays in. Shares are links' inverse times ratio over swing, both of the sized series.
4. **Turnover:** 7 signals of the file have only one of the two tenths since 2005 (6 of them are ours); that one is taken. Class middles come from all 145 found signals, the 26 included. The middle of the 145 is 6.4%; the 6.5% on the round's page is the middle of the whole file.
5. **A dollar on each side:** the month's net return over `left` times the sum of sizes of that month, so its mean is not the book's mean divided by one number. Fully paid is half of it, over T-bills (a dollar in shares, a dollar as collateral in T-bills, nothing on the short money).
6. **After costs, "lower timing"** is chosen for each figure by itself; it was the delayed one every time.
7. **Long line:** an idle signal's share holds the yardstick. The delay takes out the first day's long side less the market. Costs are one buy and one sale on the share renewed plus 4.5%, without the 0.35. Largest share of one signal: share times size over the sum of the live ones.
8. Intervals are for independent months, a formula, deciding nothing.
