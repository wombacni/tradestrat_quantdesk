# momentum-r03: the rerun best_stock_d1, checks and path B

Quant, 29 December 2026. **Ready for the head's reading. Path C and C cut were NOT run on real prices, in any form,** not as a count either (C cut). On the panel only C's picks, their marks and the one booked step of an ending were read (checks 2, 5, 6).
I committed nothing. Plan: `next-level/prereg/best_stock_d1.md` (4d9c89a79cb0), panel 38930961ddc7.

## Final state

All runs below: 29 December 2026, 19:17:16 to 19:18:42 CET, on exactly these files (hashes equal before and after):

| File | sha256 |
|---|---|
| `scripts/research/best_stock/rerun_d1.py` | 31f083f2afd547bbc644202bbbb8296976fb710b708c1f69b206e75e01bfdf04 |
| `config/research/best_stock_d1.yaml` | 3a2887e10bbff574e9a02e70fc493648007edae747c8d4786772722e9e0f7a7a |
| `tests/test_best_stock_d1.py` | 1a9bb076cbbd536ad4d76042c98524e36ddb5ea3b2758c15868a4cd4ffde10a8 |

29 tests green without a store (made-up data, 15 s); ruff clean. **If a byte of script or settings changes, everything runs again.**
Logs, statistics only: store `nl_results/best_stock_d1/logs/`. Register rows of `old`: `nl_results/best_stock_d1/rows.csv`, 24, no doubles, **not entered in registry.csv** (the head decides). Daily series of B: `old_daily.parquet` there. The tables in `check7.log` are MADE-UP prices.

## The lock before C

`new --released <commit>` goes on only if all of this holds:
1. The commit is on the checked-out branch.
2. **The head's own mark:** the committed `docs/research/next-level/prereg/released.csv` (columns `id,commit,time,by`) names this commit for `best_stock_d1` in its latest row of that id. A line that is not committed does not count. **The file does not exist; I did not create it.** The commit column of `frozen.csv` cannot serve: it names the commit of the plan, made before the code.
3. Every file under `code` in the settings equals that commit; the frozen plan is the one named.
4. No earlier run: a finished one is refused, and one that broke off too (then the head decides).
Then, before the result folder is made and before any return: data versions, panel hash, 849 picks, and no doubtful day at the picks of **C and of C cut** (section 3.5).

Tried in the real folder, with an empty store: no commit, the save 3a300452, the present HEAD, an unknown commit: all refused. The tests do the same in a repository of their own and run `new` to its last file on made-up prices. The lock cannot tell who wrote the line; it guards against a slip, not against intent.
**To release:** commit the code, then commit the line `best_stock_d1,<that commit>,<time>,head` in a second commit.

## The seven checks, final code

| | Result | Figure |
|---|---|---|
| 1 | passed | largest daily gap to B's code 3.0e-16 (allowed 1e-9); 99 planted endings of -55% booked in full, 28 of them in held picks. Beside it: 1.7e-9 with returns stored short |
| 2 | passed | 849 picks, 54 known payments, 1 missing, no other reason; largest gap to `ends.parquet` 0 |
| 3 | passed | 1,000 markets: d +0.04 points on average (allowed 0.5); -1.0 or lower in 40.2 of 100 (table 41); "flattered" in 2.9 (table 2); allowed 4 either way |
| 4 | passed | 400 markets: "flattered" in 67.2 of 100 (needed 60) |
| 5 | passed | no choice moved: made-up 0 of 283 and 0 of 24 through the loader, panel 0 of 283 |
| 6 | passed | 849 of 849 picks as counted, no doubtful day; first days C 5 January 1999, C cut and B 4 June 2001 |
| 7 | passed | whole path in 29 s; 102 register rows and 24 of `old` = 126 (at most 130) |

**Why the 1.7e-9 stands beside check 1 and not in it:** the plan asks whether C's loader equals B's code, and it does to 3e-16; the 1.7e-9 is the panel's own rounding (returns kept in four bytes), which no loader can undo, and the demand on it had been mine, not the plan's. The skeptic had found under 1e-9 on another made-up market.

**What failed on the way:** check 1 at that demand of mine; check 2 with 846 picks (my code left out December 2021, which has no fill any more; mended); check 7 at the table of years (mended). The new tests found one double register row (first year 2015 is the span 2015 to 2021; now one row).
**Changed after the save, on the lead's reading:** the stop for doubtful days also for C cut; the turn of the lead at the dearer cost shown in return and in Sharpe ratio; the other half of the plan's sentence beside the word. `old` and the picks came out unchanged.

## B against A: B repeats A

All 5,179 daily returns of the record's saved run (June 2001 to 2021) are equal, gap 0. So loading to 2021 instead of 2026 changes nothing.

| Span | Figure | A | B | allowed |
|---|---|---|---|---|
| June 2001 to 2014 | return a year | 12.2% printed, 12.163 from its saved days | 12.163 | 0.1 point |
| | largest loss | -71% printed, -71.465 | -71.465 | 0.5 point |
| | Sharpe ratio | 0.47 printed, 0.4734 | 0.4734 | 0.005 |
| June 2001 to 2021 | Sharpe ratio, alpha, beta | 0.5603787, 0.0634548, 1.2239133 (summary.json) | the same | |

## B and B mended, 5 bp (10 bp in `old.log`)

| Span | Path | Record form: return, Sharpe, largest loss | Depot form | SPY |
|---|---|---|---|---|
| June 2001 to 2014 | B | 12.16%, 0.473, -71.5% | 10.86%, 0.438, -71.0% | 5.66%, 0.301, -55.2% |
| | B mended | **12.99%**, 0.497, -71.5% | 11.90%, 0.469, -71.0% | |
| June 2001 to 2021 | B | 14.77%, 0.560, -71.5% | 14.40%, 0.552, -71.0% | 8.70%, 0.464, -55.2% |
| | B mended | 15.33%, 0.577, -71.5% | 15.14%, 0.574, -71.0% | |
| 2015 to 2021 | both | 19.98%, 0.750, -37.2% | 20.46%, 0.759, -36.4% | 14.84%, **0.825**, -33.7% |

B mended less B, record form: +0.83 points a year to 2014 (interval -0.08 to 2.72), +0.56 to 2021, 0 from 2015. They differ on 89 days, by more than 0.1 point only on days from January to May 2012. The plan expected about 1.0; the depot form gives 1.04.
**d of the plan is measured against 12.99%, not 12.2%.**
Depot form, 10,000 to 2021: B 158,774 and mended 181,419; r01 had 159,084 and 181,775 (0.2% more). Not traced; first guess: r01 charged only what is traded, here the whole part is sold and bought.

## Readings I chose

1. Rounded figures of A: B is held against A's saved days, unrounded, read to 2021; the printed figure stands beside.
2. One long run a path, cut to the spans; 2015 to 2021 therefore begins on 2 January 2015 with the parts running.
3. Sharpe ratio, alpha, beta as the record (`evidence.nw_alpha`, bill known the day before); return and largest loss as `run.figures`.
4. Interval: percentiles, years held fixed; a part month (June 2001) counts as a month. Blocks of six leave out the last odd month.
5. Depot form: a sixth in each part at the close before the span, at each renewal 2 x 5 bp on the whole part.
6. Cost of the time: by the day of the fill, on what is traded.
7. C cut: match as in the count; if two lines claim one old series the better match stays.
8. "Without its best year": the calendar year with the largest lead over SPY, out of both.
9. The name that helped most: by the sum of its gains over all six starts; then it is struck from the members and the rule runs again.
10. P4's later years: alpha and lead over SPY from the record.
11. Other tables of endings, if ever needed: June 2001 to 2021 only, to stay under 130 rows.

## Next, exactly

1. The head reads and commits the code, then commits his line in `released.csv`.
2. Once: `python scripts/research_center.py run -- python scripts/research/best_stock/rerun_d1.py --work <folder> new --released <commit>` (about a minute or two; daily series and `finished.json` go to `ext/sharadar/results/best_stock_d1/`, `new.json` and the rows to `<folder>`).
