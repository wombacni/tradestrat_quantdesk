# momentum-r03: the rerun best_stock_d1, checks and path B

Quant, 29 December 2026, 19:15. **SAVE in the middle of the work. Path C and C cut were NOT run on real prices, in any form.** On the panel only picks, marks and the one booked step of an ending were read (checks 2, 5, 6).
Nothing runs. Code and settings as they stand were committed by the coordinating side as a save (3a300452); that is no release of path C, and I committed nothing. Plan: `next-level/prereg/best_stock_d1.md` (4d9c89a79cb0), panel 38930961ddc7.

## State of the files

| File | State |
|---|---|
| `config/research/best_stock_d1.yaml` | written, used by every run below |
| `scripts/research/best_stock/rerun_d1.py` | written, ruff clean; commands `check 1..7`, `old`, `new --released <commit>` |
| `tests/test_best_stock_d1.py` | **DOES NOT EXIST.** Still to write: loader, text keys, planted ending, refusal of `new`, words and conditions at their edges, first day of each span. Must run without the store (`run.py` asks for `QUANTDESK_STORE` on import) |
| Refusal of `new` | written (`released`, `Place.open`), **never tried** |
| `new` on made-up prices | runs to the last table (check 7) |

Logs, statistics only: store `nl_results/best_stock_d1/logs/` (`check1..7.log`, `old.log`, `old.json`). Register rows of `old`, 24: store `nl_results/best_stock_d1/rows.csv`, **not entered in registry.csv** (the head decides). Daily series of B: `nl_results/best_stock_d1/old_daily.parquet`. The tables in `check7.log` are MADE-UP prices, no figure there means anything.

## The seven checks

| | Result | Figure |
|---|---|---|
| 1 | passed | largest daily gap to B's code 3.0e-16 (allowed 1e-9); 99 planted endings of -55% booked in full, 28 of them in held picks |
| 2 | passed | 849 picks, 54 known payments, 1 missing, no other reason; largest gap to `ends.parquet` 0 |
| 3 | passed | 1,000 markets: d +0.04 points on average (allowed 0.5); -1.0 or lower in 40.2 of 100 (table 41); "flattered" in 2.9 (table 2); allowed 4 either way |
| 4 | passed | 400 markets: "flattered" in 67.2 of 100 (needed 60) |
| 5 | passed | no choice moved: made-up 0 of 283 and 0 of 24 through the loader, panel 0 of 283 |
| 6 | passed | 849 of 849 picks as counted, no doubtful day; first days C 5 January 1999, C cut and B 4 June 2001 |
| 7 | passed | whole path in 28 s; 103 register rows and 24 of `old` = 127 (at most 130) |

**Not one of them was run by the code exactly as it stands.** After all of them `_until` was changed (reads the date column whatever the file calls its index, stops at a day after 2021); checks 2, 5 and 6 read SPY through it. Checks 3 and 4 are older still: they ran before `picks`, `report` and the made-up market of checks 1, 5 and 7 were mended; their own function `one_market` was not touched. Only `old` ran on the present code. **Repeat all seven (about 2 minutes together).**

**Two checks failed first, and why:**
- **Check 1.** I had also demanded 1e-9 with returns stored short (float32), as the panel stores them: 1.7e-9 a day. The loader is exact; the rounding is the panel's. I took this demand, which was my own and is not in the plan, out of the criterion and print it beside. **The head should look at this.** The skeptic had found under 1e-9. Also, none of the first planted endings hit a held pick; more were planted.
- **Check 2.** 846 picks instead of 849: my code left out the last month end (December 2021, no fill any more), the count has it. Code mended.

Check 7 stopped once at the table of calendar years (B has no 1999); mended.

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

1. Write the test file, try the refusal of `new`, `ruff` and tests.
2. Run the seven checks again on the final code. Run `old` again only if its code changes (it appends 24 rows to `rows.csv` of its `--work` folder).
3. Head reads and commits the code; then once: `rerun_d1.py --work <folder> new --released <commit>`. It refuses if `ext/sharadar/results/best_stock_d1/` exists.
