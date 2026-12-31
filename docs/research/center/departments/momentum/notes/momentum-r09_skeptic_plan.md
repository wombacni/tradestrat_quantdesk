# The skeptic on the plan and program of reruns_wave3

31 December 2026, before the freeze. No return of a rule, comparison book or pick on the bought prices was computed. "Computed": my own weights, counts and saved OLD paths. "Read": the file named. "Suspected": not shown. Paths are below `scripts/nl/tests_reruns_wave3/` unless said.

## Must be repaired before the freeze, worst first

**1. In four of ten comparisons the old path stands in cash at the start of the word span, the new one is invested.** *Computed* from `books.orders`.

| Word span from | Old path's first order | New path | Fund over the days the old path is in cash | Pushes d by, points a year |
|---|---|---|---|---|
| `sector_rel_resid_mom_d2`, 2 Feb 2001 | 28 Feb 2001 | invested since 1999 | **-9.7%** | **-0.63** |
| `mom_rot_sp500_d2`, 2 Jan 2002 | 30 Jan 2002 | invested since 1998 | -1.0% | -0.06 |
| `mom_rot_ndx100_d2`, 2 Mar 2007 | 29 Mar 2007 | first order 27 Feb | +1.0% | +0.12 |
| the plain books of both indices, same spans | 30 Jan 2002, 29 Mar 2007 | invested | the same | about the same |

`sector_rel_high_leaders_d2` is 83% invested against 100% at the start: about -0.17. (Exposure gap times the fund's return over the first 63 days; the books' own returns will differ.)
Cause: the parent's loader hides members before its own start (`research_momentum_rotation.py`, `Data.__init__`), and the sector rule needs a year of prices that begin in 2000. The settings take the first day of the data as the first day of the word (`span_word`).
*What it changes:* for `sector_rel_resid_mom` more than half of the 1.0 point that makes a word comes from a cash month, not from companies. By the plan's own error (0.91) its false alarm rises from 14 to about 34 in 100. "C cut less B" carries the same fault. Section 3, point 10 names only other holdings.
*Settle:* begin each word span on the first day on which old and new path are both invested: 2 March 2001 for both sector rules, 1 February 2002, 2 April 2007; plain books alike. Add a check that stops the run when the exposures of B and C differ by more than, say, 0.2 on the first day.

**2. The word is given to "the record", but for four of eight it judges mostly something else.** *Computed / read* (`folds.json`, `meta.json` of 22 December).
- `mom_rot_ndx100`: the 0.42 in the table of section 1 is a **three-month** rule in every test year from March 2010 to February 2021 (`mom_3_1`). The rerun tests the six-month rule. Section 1 says "re-chose them every year", not that the signal was another one.
- `mom_rot_sp500`: 2006 to 2008 had ten names, 2009 and 2010 a trend filter; the rerun has five and none.
- Share of the word span inside the years of the published headline: both sector rules **25%**, `ndx_leaders` **46%**, `mom_rot_ndx100` 68%, `mom_rot_sp500` 79%. The years outside are the ones with the most missing companies: the book that differs is 0.48 and 0.52 there against 0.27 and 0.32 inside (sector rules), 0.37 against 0.16 (`ndx_leaders`).

A sentence "`ndx_leaders` was flattered" would be read as "the 1.06 of 2013 to 2018 was too high", and could rest on 2007 to 2012, which the record itself had marked as survivors.
*Settle:* the longer span may stay, since it was fixed before a figure. But fix now that d and its interval are also printed for the headline years inside the word span, in the same sentence as the word; that the word belongs to "the rule on the old data of these years"; and put "another signal in 11 of 12 test years" into the table row of `mom_rot_ndx100`.

**3. "The best one is named with best of ten": best by what is not said, and nothing in the program names it.** *Read* (section 5; no such line in `run.py`). Return, Sharpe ratio, t and lead over equal weights can name four different forms. The forms also begin on different days: Nasdaq-100 in March 2007, the S&P 500 board in February 2000, the others in February 1999. In `best_stock_d1` 1999 alone made the lead.
*Settle:* fix one measure (I would take the t of the monthly lead) in plan and code. Print for the S&P 500 forms also the common span from February 2000.

**4. The bar of five conditions can hardly be met by half of the forms, and the plan does not say so.** *Computed* from the saved old paths' monthly lead over the fund, 3,000 draws, four of the five conditions (equal weights left out, so the truth is lower).

| Form | Lead needed for t 2.8, points a year | Chance to pass at a true lead of 4 | of 6 |
|---|---|---|---|
| five names, S&P 500 / Nasdaq-100 | 9.7 / 10.9 | 6 / 5 | 14 / 14 |
| `ndx_leaders` / on S&P 500 / `slope_rank` | 7.0 / 7.6 / 7.2 | 14 / 11 / 10 | 37 / 30 / 31 |
| top tenth, S&P 500 / Nasdaq-100 | 4.5 / 8.2 | 39 / 9 | 80 / 25 |
| `mom_div` / near the high / above the sector | 4.1 / 4.0 / 2.4 | 48 / 50 / 96 | 90 / 91 / 100 |

The bar is sensible for ten forms. But "no form stands out" is nearly certain beforehand for the concentrated books, also with a real lead of 4 points, and front matter and section 5 turn that into "nothing is left is not contradicted".
*Settle:* print this table in section 6 and fix the sentence: "no form stands out" is not "nothing is left".

**5. The new run may be compared with old paths of another code or another plan.** *Read* (`run.py`, `main`). `--old` writes code state and plan hash into `old.json`; `--new` never looks at them. Section 2 expects that causes of drift are found after `--old`, which is just when code or plan may change. `released()` compares only the released commit with today's files.
*Settle:* `--new` refuses unless `old.json` carries the same plan hash and no file of `CODE` differs between its commit and the released one.

**6. What happens if the new run dies is not written down.** *Read.* `new_started` is written before the prices are loaded. After a stop some words are printed, some paths saved, and `result.json` is missing. The only way on is to delete the file by hand. `--new --only mom_div_d2` also uses up the one start for all others.
*Settle:* one sentence in section 2 (same commit, only after a fault that is no figure, the head writes it down), and refuse `--only` together with `--new`.

## Limits: say them, no reason to stop

**7. "Weaker" will come about three times in ten with nothing lost.** *Computed* from the plan's table: the first column adds up to 324 in 100, so 3.2 of ten readings. The plan has the column but no sentence; the round page has one. Put it beside the word in section 5, or call the word "lower, within chance".

**8. The word speaks of missing companies, d holds more.** C less B also contains the members' file, sector labels, source and endings. *Computed:*
- The sectors of old and new agree on 96.8% of member days (S&P 500, 2001 to 2017); 0.06% have none.
- C cut may hold more names a day than B: 1 to 3 (rotation books), up to 5 (`ndx_leaders` on S&P 500, 2007). The old source priced them, but its membership file did not know them under today's symbol (companies renamed since).

So "C cut less B" is not only "source", and "C less C cut" misses companies that B could not hold either. *Settle:* write it, and say that "flattered" is blamed on missing companies only if C less C cut is itself -1.0 or lower. The front matter's first `falsified_if` should then name that difference.

**9. The matching of companies takes flat series for the same company.** *Computed.* A line lying still under an offer is matched to an unrelated old series that also hardly moves (`same_share: 0.6` with `same_day: 0.0015`, no second condition; shares found 0.60 to 0.86). Nine S&P 500 lines with the store alone, seven with the delisted set, each in one year (about 1,150 member days in the first set); one line in the Nasdaq-100 with the delisted set (Sigma-Aldrich, 2015). The plan's sentence "all were the same company" is true for the 1,212 Nasdaq-100 pairs with the store alone and was not checked for the S&P 500 (7,919 pairs).
These are bought-out companies just after their jump, which momentum rules like to hold: C cut keeps them although the old data lacked them, so "the missing companies alone" comes out a little too small. The word (C less B) is not touched. *Settle:* ask for the correlation in every case, or for a move of some size on enough days; then count the pairs whose old symbol the line never carried.

**10. `require_versions` does not check the bought files that are read.** *Read* (`data.py`, `require_versions`, `_raw`). It hashes `panel/meta.json`, while the prices come from `clean/stocks.parquet`. *Computed:* today all five clean files carry the hashes in `meta.json`. A new monthly download without a new panel would pass unseen. Compare the hashes at the start.

**11. Small.**
- `slope_rank`'s own book writes every vanished name off at -30% (`tests_slope_rank/rule.py`, `drifted`), also a paid takeover; this moves the sizes of later orders, not the booked return.
- Settings: "nine forms seen"; the plan says ten.
- The strict table is not run for the two plain books, so the top tenth can stand out without a cautious side. Say so.
- 181 S&P 500 member days have no bought price; "100 in every year" is rounded.
- The rule "under 80 in 100, add the sentence" uses the error guessed beforehand. The printed interval will tell better; say which one counts.

## Attacks that failed

- **Faithful to the parents.** *Computed*, names held after each fill, `books.orders` on the old data against the parents' saved holdings: `slope_rank` 790 of 790 days alike (largest gap in weights 1.1%), the board on S&P 500 members 956 of 956, `ndx_leaders` 2007 to 2012 280 of 280. From 2013 it differs until early 2015, as the plan expects from the fresh start. `mom_div`: 753 to 800 of 816 days per cell; the rest is drift for `--old` to explain. Mean of forms, phases, cells, costs, lag, cash and switch cost: as the parents (*read*).
- **Starting days (question 7):** apart from the cash of point 1 the plan is right. *Computed:* the start alone changes 0.0 to 0.6% of a book over the word span; the slowest, `sector_rel_resid_mom`, is above 1% of the book until February 2002.
- **Look-ahead.** Later knowledge enters `data.py` for identity (symbols, hand list), endings (booked, never seen by a rule) and sectors (today's on both sides). The mask of C cut uses a whole year's matching, but only to say which company it is. `closeadj` is scaled by later splits, which no ratio sees; at most 0.7% of the money sits in lines below 0.50, where three decimals matter.
- **Nasdaq-100 labels.** *Computed:* no label day is counted twice; gaps are the two stated labels and three single days. Of 56 lines without a check by returns, 24 have a reused or changed symbol; I read all 24 against the vendor's names: none wrong. Member days agree with the old file for 1,328 of 1,338 pairs; the ten others are ends of old series, renames and point 9.
- **Endings.** Every line that ends has its entry in all eight sets (*computed*); the strict table is never above the headline one; the engine books an own entry also within the last five days (*read*, `delisting_table`).
- **Error of d.** The formula is right for books whose differing names swing like the rest. The plan's calibration takes the swing against the fund, the table the swing against the members: not like for like. *Computed* like for like: too large by 1.3 to 3.2 times. And on `best_stock_d1` (2001 to 2014, crash years, half of the book another one): 5.3 against a known 4.0. "Cautious side" stands.
- **Real size.** *Computed:* the whole program on made-up prices with 1,095 names ran through in 272 s, 130 register rows, memory at most 2.9 GB.
- **Words in code:** `word`, `higher`, `lead_word`, `stands_out`, `against` do what section 5 says; every word can occur.
- **Gates and licence.** No figure without freeze, release line and clean code. `config/price_corrections.yaml` and `ticker_changes.yaml` are missing in `CODE` but inside the code of `daily@` (`config/datasets.yaml`). Output for the repository: statistics and counts, no name, no series. All rows are `robustness`.

## Verdict

**stands with these limits**, once points 1 to 6 are repaired. Point 1 alone could have made a word; as the draft is, it must not be frozen.
