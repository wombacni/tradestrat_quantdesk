# Quant, momentum-r01: `mo_narrow_or_wide`

28 December 2026. Phase 1 (build and checks) and phase 2 (the real figures, below) are done. In phase 1 no return, ranking or result of the three real places was computed, only numbers of names (`counts`).

## Files

| File | What |
|---|---|
| `scripts/research/center/momentum/narrow_or_wide.py` | loaders, choices, books, figures, tables; `made-up`, `counts`, `real` |
| `scripts/research/center/momentum/narrow_or_wide_checks.py` | `engine`, `null N SEED`, `plant N SEED`; `real` (phase 2: same path on real prices, 12.2%) |
| `scripts/research/center/momentum/narrow_or_wide_after.py` | phase 2: descriptions of the finished books |
| `scripts/research/center/momentum/trials.csv` | 61 rows of mine from the real runs, 30 of them marked SUPERSEDED; the skeptic's rows stand beside them |
| store `nl_results/center/mo_narrow_or_wide/made_up/tables.txt` | the finished tables on made-up markets (50 seconds, 1.6 GB) |
| store `nl_results/center/mo_narrow_or_wide/checks/` | output of the checks |

## Checks

| | Check | Result |
|---|---|---|
| i | Whole path, made-up markets without order | runs to the finished tables: 23 main rows, 8 checks. Joined score 1.45, not shown; formula within a quarter wherever the cost is above 0.3 points |
| ii | One start, equal volatility, stocks, 2,000 markets: place of the real three in mean return, ten tenths | 9.6 10.0 10.2 10.0 10.3 10.1 10.1 8.9 10.1 10.7%, chi-square p 0.90. Countries p 0.89. Industries failed at first (tenths between 8.6 and 12.4%, p below 0.01); 2,000 new markets gave p 0.85, so I read it as chance |
| iii | Unequal volatility, no order, 2,000 markets: mean score | stocks -0.01, industries 0.00, countries -0.06 (standard error 0.02); growth score -0.26, -0.16, -0.10 |
| iii | Joined score reaches 1.645 | unequal 5.0% (4.1 to 6.0), equal 4.5% (3.7 to 5.5) |
| iv | Planted lead of 15 points, stocks, 500 markets | found at 1.645 in 100%, unequal 97%; at 2.13 in 99.8%, unequal 91% |
| iv | The plan's leads for 80% power | see below |
| v | Real six parts below the 20th percentile, unequal, no order | 2001 to 2021 26.8%; 2016 to 2021 28.2%; **both 13.6% (12.2 to 15.2)**. Equal volatility: 17.0, 15.2, 6.5% |
| vi | Mean return of a holding time, redrawn books less slice | 1 name +2.4 bp (s.e. 2.4), 3 names +0.5 (1.3), 10 names +0.3 (0.7); numbers kept: +3.4 (3.9), +1.8 (2.3), +0.1 (1.2) |
| vii | Look-ahead | prices, memberships and ends changed after 4 dates (stocks), prices after 2 dates (industries, countries): no earlier choice or draw changes, the later ones do |
| viii | Same path as `book` of `best_stock`, best three, six starts, 32,554 days, 5 bp | all choices equal, largest gap 3e-15; mean of starts against `mean_book` 3e-16; random fives kept as numbers of shares 2e-15 |

| Planted lead a year | Found at 1.645, equal volatility | Unequal | At 2.13, equal / unequal |
|---|---|---|---|
| stocks 6.9 (measured 7.1 and 6.5) | 83% | 48% | 64 / 28% |
| industries 2.3 | 81% | 68% | 64 / 50% |
| countries 2.4 | 74% | 69% | 54 / 48% |

Assumed: 380 stocks, 252 monthly dates, one common factor (8% a year, volatility 16%), the same expected return for every name; own volatility in the slice 35% (measured from holding times 37 to 38%), industries 16.6%, countries 13.0%;
"unequal" is a log spread of 0.4, 0.3, 0.25 between names (the skeptic's assumption, not measured); 400 books a market. The planted lead sits in the prices, so random books that hold such a name share it.

## Unclear in the plan, and what I did

1. **Parts left alone for twenty years drift.** In the made-up market one of the six parts of the real three held 69% of the money at the end (random 34%, slice 26%). Every period and every window therefore begins anew with a sixth in each part; inside it nothing is evened out.
   Six-part figures for 2001 to 2021 still carry the drift, and with it the active volatility, k and the years to proof.
2. The six-part book starts on the fill day of the sixth start, 1 June 2001; one start is measured from the same day. Entry costs before that day are left out for all.
3. Growth is the mean yearly logarithm; the formula is a statement about it. Cost is read on the median book (rule of 0.5) and on the mean book (formula).
4. **The formula exists only for one start.** The quarter rule is read there; beside the six parts stands half the squared active volatility.
5. Chances and tenths are shown before costs, because section 7 was; the money table after costs once.
6. Score after costs once. Books redrawn at every date trade far more in the monthly places, so after costs the real three would look good for that alone (country score 1.20 instead of 0.23 in the made-up run). That check is read before costs.
7. "Most helpful name": largest sum over holding times and parts of (its return less the slice's) / 3; without it its money earns the slice's return.
8. Volatility, skew, beta and falls of the index from monthly values; largest loss of stocks from daily closes.
9. The marks are the fill days, so "2016 to 2021" runs from 4 January 2016 to 31 December 2021.

## What looks wrong

1. **The loss table of `best_stock` is nearly empty.** Its loader reads the ends of series only up to 31 January 2020 of one index, so `paid` holds eight names, all with a loss of 0. Nothing is ever charged; the rule quoted in addition a is not what the code does. I kept the code's behaviour
   (check viii needs it) and count what the full table would charge. The full table cannot simply be joined by ticker: for ALTR, SE and COG its date lies years after the end of our series (for ALTR another company); I match by date within ten days, else "no entry".
2. **The line below the 20th percentile fires in about one of seven markets without any order**, not in 4%: the real three swing more than random threes, so both tails are fuller.
3. Section 7 assumes equal volatility. The made-up market without order already leaves it by more than a third in four cells (six parts: cost 1.20 against 0.8, both chances; countries: cost 0.13 against 0.2). Named cells are to be expected.
4. The plan's figures of a yearly rank correlation and an equal weight of the whole universe (standing rules for reports) are not in it; I added neither.

## Phase 2: the real figures

28 December 2026. Changes of the second set built first (whole loss table by ticker and date, struck rule removed, return table on top), made-up path run again, a planted loss of 55% reaches exactly the cases it should. Then `narrow_or_wide_checks.py real`: same path as `book` on real prices (31,395 days,
largest gap 3e-15), mean of the starts 2001 to 2014 **12.2% a year**, both with `best_stock`'s own table. Then the run, to 31 December 2021. All after costs once unless said; mean = 12 times the mean month; interval and t from months (Newey-West, 12).

### 1. Did the best three earn more?

| Place, years | Book | 10,000 became | Compound % a year | Mean % | Volatility | Largest loss | Sharpe above T-bills |
|---|---|---|---|---|---|---|---|
| **Stocks, six parts**, June 2001 to 2021 | real 3 | 181,775 | **15.1** | 17.8 | 26.7 | -71% | 0.62 |
| | slice | 89,911 | 11.3 | 12.5 | 18.9 | -59% | 0.60 |
| | SPY (later leavers missing from book and slice before 2016) | 55,542 | 8.7 | 9.7 | 16.4 | -55% | 0.52 |
| Stocks, one start, same years (middle start; compound: mean of starts) | real 3 | 148,934 (51,602 to 439,267) | 13.6 | 17.9 | 32.0 | -76% | 0.52 |
| | slice | 89,960 (64,099 to 110,196) | 11.2 | 12.6 | 19.6 | -59% | 0.58 |
| Stocks, six parts, 2016 to 2021 | real 3 | 34,496 | 22.9 | 23.9 | 24.8 | -37% | 0.92 |
| | slice | 24,326 | 16.0 | 16.5 | 17.5 | -35% | 0.89 |
| | SPY | 26,370 | 17.5 | 17.6 | 16.3 | -34% | 1.02 |
| **Industries** 1927 to 2021 | real 3 | 23.7 billion | **16.8** | 18.7 | 24.8 | -73% | 0.63 |
| | slice | 3.6 billion | 14.5 | 15.6 | 20.0 | -77% | 0.62 |
| | US market | 98 million | 10.2 | 11.5 | 18.5 | -84% | 0.45 |
| Industries 1963 to 2021 | real 3, slice, market | 137, 29, 4.1 million | 17.7, 14.6, 10.8 | 19.0, 15.2, 11.5 | 22.8, 17.4, 15.3 | -65, -49, -50% | 0.64, 0.62, 0.46 |
| **Countries** 1987 to 2021 | real 3 | 482,331 | **11.7** | 13.5 | 21.1 | -68% | 0.50 |
| | slice | 347,817 | 10.7 | 11.9 | 18.0 | -65% | 0.50 |
| | world by size, US included, emerging markets too | 194,154 | 8.8 | 9.9 | 16.5 | -57% | 0.42 |

| Real three less | Compound, points | Mean, points | 95% interval | t | Visible at 80% |
|---|---|---|---|---|---|
| Stocks, six parts: slice | 3.9 | 5.2 | -0.5 to 10.9 | 1.79 | 7.2 |
| Stocks, six parts: SPY | 6.4 | 8.0 | -0.6 to 16.7 | 1.82 | 11.0 |
| Stocks, one start: slice / SPY | 2.4 / 4.9 | 5.3 / 8.2 | -0.2 to 10.8 / -0.3 to 16.7 | 1.90 / 1.88 | 6.9 / 10.8 |
| Stocks 2001 to 2015, six parts: slice / SPY | 2.2 / 6.4 | 3.9 / 8.4 | -3.1 to 10.9 / -3.0 to 19.8 | 1.10 / 1.44 | 8.9 / 14.5 |
| Stocks 2016 to 2021, six parts: slice / SPY | 7.0 / 5.4 | 7.4 / 6.2 | -1.5 to 16.3 / -4.4 to 16.9 | 1.62 / 1.15 | 11.3 / 13.5 |
| **Industries: slice** | 2.3 | 3.1 | **0.9 to 5.3** | 2.75 | 2.8 |
| **Industries: market** | 6.6 | 7.2 | **4.0 to 10.5** | 4.38 | 4.1 |
| Industries 1963 on: slice / market | 3.1 / 6.9 | 3.8 / 7.5 | 0.9 to 6.6 / 3.3 to 11.7 | 2.58 / 3.50 | 3.6 / 5.3 |
| Countries: slice / world | 1.0 / 2.9 | 1.6 / 3.6 | -1.1 to 4.4 / -1.5 to 8.7 | 1.16 / 1.39 | 3.5 / 6.4 |

**The three earned more in every place, but per unit of swing the same as their slice** (Sharpe 0.62 and 0.60, 0.63 and 0.62, 0.50 and 0.50). About half of the lead over the slice (stocks 2.6 of 5.2 points, industries 1.3 of 3.1, countries 0.9 of 1.6) is what more of the slice would have given (beta 1.23, 1.10, 1.10);
what is left has t 1.08, 1.61 and 0.53.

### 2. The order inside the slice

| | Place in mean return | Place in growth | k | Score |
|---|---|---|---|---|
| Stocks, six parts | 98th of 100 | 95th | 1.32 | 1.75 |
| Industries | 99.8th or higher | 99.8th or higher | 1.32 | **2.75** |
| Countries | 94th | 87th | 1.18 | 1.30 |
| Joined | | | | **3.34** (needed 1.645) |

By the rule fixed in section 6 the order is worth more than luck, joined and in industries alone. Not blind: that the best industries beat the market was known. The joined score rests on industries, which cannot be bought in this form; without them the two others give 2.16.

### 3. What few names cost and risk (random threes; spread of the books, not an interval)

Chances and tenths in the first table are **before** trading costs, as in section 7 of the plan; the second gives the ten years after costs once.

| | Cost a year before / after costs, points | Formula | Behind the slice after 1 / 10 years, before costs | Tenths after 1 year, before costs | Unlucky tenth after 10 years, before costs | Largest loss, middle, against the slice, after costs |
|---|---|---|---|---|---|---|
| Stocks, six parts | 0.6 / 0.6 | (half active squared 0.55) | 53 / 58% | -12% / +13% | -36% | -62 against -59% |
| Stocks, one start | 1.2 / 1.2 | 1.13 | 53 / 60% | -18% / +19% | -51% | -65 against -59% |
| Industries | 0.4 / 0.6 | 0.36 | 52 / 56% | -10% / +11% | -31% | -79 against -77% |
| Countries | 0.2 / 0.4 | 0.21 | 51 / 54% | -8% / +8% | -24% | -65 against -65% |

| Ten years, **after** costs once | Behind the slice | Unlucky tenth | Lucky tenth |
|---|---|---|---|
| Stocks, six parts | 57.9% | -36% | +41% |
| Stocks, one start | 59.8% | -51% | +63% |
| Industries | 58.5% | -32% | +32% |
| Countries | 57.5% | -26% | +24% |

- "Costs nothing worth naming" (below 0.5): industries and countries with three yes, stocks with three no, stocks with five yes in six parts, no with one start; with ten yes. One name costs 3.6 (stocks, one start), 1.7 (six parts), 1.2 and 1.0.
- "Risks nothing": fails for three names everywhere, as foretold. The arithmetic holds within a quarter wherever the question was open.
- 10,000 in six parts of random stock threes, after costs once, windows of 1, 3, 5, 10 years: unlucky tenth 10,153, 11,470, 13,910, 16,462; middle 11,423, 14,081, 18,197, 24,251; lucky tenth 12,970, 17,579, 24,274, 36,388; slice 11,514, 14,393, 18,823, 25,771 (worst window 4,961, 5,106, 7,845, 17,494); real three 11,926, 15,983, 22,304, 33,273.
  Separate windows 20, 6, 4, 2.
- Six parts hold 10 different companies on average (5 to 17), the largest at 24% of the money (middle), 37% in the worst twentieth of months. The largest part held 40% at the end (random 30%, slice 20%). One sector in 7% of holding times (random 3%).
- Dead series, choices since December 2015: slice 37 cases, 16 names, one charge of +0.2% (a known payment); real three 2 cases, no charge; none worse than -5%. So the empty table of `best_stock` changed nothing here.

### 4. Checks (rows of their own)

| Three names | Score as planned | Redrawn | Double cost | Slice of a fifth | Without the most helpful name on both sides |
|---|---|---|---|---|---|
| Stocks | 1.75 | 1.74 | 1.75 | 1.62 | 1.83 |
| Industries | 2.75 | 2.89 | | | 2.87 |
| Countries | 1.30 | 1.43 | | | 1.13 |

### 5. Three faults after the first run, all repeated

1. **Country index empty.** The JKP region begins two months after my table, so its level was not a number. Only figures against the index were touched; six rows marked, countries run again, everything else identical.
2. **Seven false days in the delisted set** behind `stock_join` (splits and spin-offs without a row; its repair tolerates 1% and missed them). COG 2012: raw close 66.62, next day 32.44, two for one; the real three held it in four choices. Also CERN 2011 and 2013, MRO 2011, VAR 2017, TGNA 2017, ARNC 2020. Set to a return of zero that day, as `stock_join` does itself;
   each confirmed by a company report: [COG](https://www.sec.gov/Archives/edgar/data/858470/000119312512002307/d276992d8k.htm), [CERN 2011](https://www.sec.gov/Archives/edgar/data/0000804753/000095012311071072/c65170e10vq.htm) and [2013](https://www.sec.gov/Archives/edgar/data/0000804753/000080475314000006/a201310-k.htm),
   [MRO](https://www.sec.gov/Archives/edgar/data/0000101778/000010177811000034/form8k2011july1.htm), [VAR](https://www.sec.gov/Archives/edgar/data/0001681622/000168162217000023/varex10k2017.htm), [TGNA](https://www.sec.gov/Archives/edgar/data/39899/000003989920000006/tgna-20191231x10k.htm), [ARNC](https://www.sec.gov/Archives/edgar/data/4281/000110465920044246/tm2015195d1_8k.htm).

3. **Wrong country index** (found by the skeptic, repeated here: 20 to 22 countries; explained by `world_ex_us` and the US, the US gets a weight of 0.10, in `world` 0.38). The JKP region `developed` does not hold the US, though plan and label said "mostly the US". Now `world`, which holds the US and also emerging markets; the region is read from the settings.
   Real three less index, mean 4.56 (t 1.75) before, **3.59 (t 1.39)** now; compound 4.0 before, 2.9 now. Every figure without the index is identical (all tables compared cell by cell). Old tables: `real/before_world_index/`.

Fault 2 in figures:

| Stocks, six parts, 2001 to 2021 | Before | After |
|---|---|---|
| real three, compound; 10,000 became | 14.4%; 159,084 | 15.1%; 181,775 |
| less slice, mean points (t) | 4.65 (1.58) | 5.21 (1.79) |
| less SPY, mean points (t) | 7.43 (1.65) | 8.03 (1.82) |
| random threes, cost before costs | 0.54 | 0.61 |
| score; joined | 1.49; 3.20 | 1.75; 3.34 |

The mending raises the result, so read it with that in mind; the verdict is the same either way. Of my 61 rows in `trials.csv`, 30 are marked SUPERSEDED (stocks 18, countries 12). `best_stock` itself carries the same false days (its 12.2% for 2001 to 2014 is too low).
**For other work:** `us_panel` has false falls on the same events and worse: TGNA 2017-06-01 -78% (not marked suspect), ARNC 2020-04-01 -89%, WRK 2016-05-16 -85%, JWN 2018-03-26 +38% (not marked) and -26% a day later. Not mended.

### 6. What I looked for in the finished books

- **Single returns.** Slice of stocks: none above 150% (highest 148%), four below -80%: NVDA chosen January 2002 (-84%, held by the real three; worst day -32%), THC July and August 2008 (-82, -83%), MBI August 2008 (-85%). They fell over many days (worst day -37%), with a price on every day; before 2016 there is no second source.
  No one-day move above 60% in a name held by the real three; lowest -42%, highest +46%. Industries: twelve months above 40% (eight of them 1927 to 1933, coal 1974 and twice in 2000, autos August 2020), countries four (Australia and Hong Kong October 1987, Greece twice in 1990).
- **Held twice.** The real three never held two share classes. The slice did (Discovery, Google, News, Under Armour).
- **Few names.** Stocks: the five that helped most, NVDA 1.7 points a year, ATI 1.2, MU 1.1, PHM 1.0, GLW 0.9, make 5.9 of 5.8 points, so the other 206 names together added nothing; that is true of any skewed book, and with the best name taken from real and random books alike the place of the real three stays (99th of 100, score 1.83 against 1.75; section 4). The five that hurt most cost 2.3. Industries: five make 2.4 of 3.4 (aircraft, coal, toys, gold, health). Countries: 2.3 of 1.9, Austria alone 1.0.
- **Few months.** Without the best three months: stocks over the slice 3.5 (t 1.30), over SPY 5.5 (t 1.37); 2016 to 2021 over SPY **-1.0**. Industries 2.6 (t 2.45) and 6.6 (t 4.15). Countries 0.8 (t 0.68) and 2.1 (t 1.05).
- **Years.** Stocks ahead of the slice in 14 of 21, of SPY in 12 of 21; without 2003 the lead over the slice is 4.1. Industries 51 and 64 of 95. Countries 19 and 21 of 35; first half +3.7, second half **-0.4** points a year over the slice.

| Stocks, % | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| real 3 | 13 | -25 | 84 | 52 | 48 | -4 | 22 | -56 | 6 | 29 | -20 | 52 | 58 | -4 | 8 | 27 | 45 | -9 | 32 | 12 | 49 |
| slice | 3 | -16 | 43 | 24 | 29 | 8 | 13 | -42 | 17 | 23 | -7 | 24 | 45 | 11 | 0 | 13 | 22 | -7 | 28 | 12 | 32 |
| SPY | -8 | -20 | 24 | 10 | 7 | 14 | 4 | -34 | 25 | 14 | 3 | 17 | 28 | 15 | 0 | 15 | 22 | -5 | 32 | 16 | 31 |

2001 from June. Yearly figures of industries and countries are in the store (`*_after_years.csv`).

### 7. Against section 7 of the plan

One of 24 cells is named: **stocks, one start, growth cost 1.19 points instead of 1.9 (-37%)**. Cause: names of the slice drifted apart by 28.6% a year, not 35%. Its square gives 0.67 times the cost, 1.27; dividing by the slice's own return squared gives 1.13 (formula). The books show 1.16 (mean) and 1.19 (median), so tails (kurtosis 4.1, skew 0.5) add only 0.03.
Common movement is why the spread is small: a name swings 38% a year, the mean correlation between names is 0.31, which leaves 31.5% apart from each other. The other stock cells are smaller than expected for the same reason, by up to 28%.

### 8. Limits

Stocks before 2016 come from a pool without later leavers, so the lead over SPY is flattered by an unknown amount; the lead over the slice less so. False days smaller than about 30% before 2016 cannot be found with one source. Industries and countries are baskets nobody can buy at these prices. The plan has no equal weight of the whole universe and
no yearly rank correlation; I added neither.

Full tables: store `nl_results/center/mo_narrow_or_wide/real/` (`tables.txt` first run, `tables_stocks.txt` and `tables_countries.txt` the valid repeats, `before_world_index/` the state before the third repair, `tables_after.txt`, one CSV a table, CSVs hold the valid state); first run whole in `real_first_run/`.

## Next

Nothing open on my side. Lead: read, write the result; decide who mends the false days in `stock_join` and `us_panel`. The seven days now stand in the settings (`false_days`).
