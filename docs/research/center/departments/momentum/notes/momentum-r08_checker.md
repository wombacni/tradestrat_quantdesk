# momentum-r08: recount by the checker (31 December 2026)

**Verdict: agrees.** Cases of the form `known` are identical case by case; scatter, errors, cost and money agree within 1%.
My figures were saved before theirs were opened. No return after an opening auction was computed with its sign (one random
sign a day, not kept). 2022 to 2026: counting only. Code, tables and my output (`mine.txt`): scratch folder `momentum/check/`.

`notes/momentum-r08_count.txt` and `momentum-r08_bill.txt` **do not exist**: the quant's output was not saved. Compared with
the saved `cases_prices.parquet` and with a run of `r08_bill.py` (reads only). `r08_prices.py` was not run (it writes files).
## Mine against theirs
| `known`, with results | mine | theirs |
|---|---|---|
| DOWN 2017-21: cases / days | 1715 / 742 | same, 0 cases differ |
| UP 2017-21 | 1911 / 763 | same |
| DOWN 2022-26 | 2999 / 859 | same |
| UP 2022-26 | 2664 / 815 | same |
| DOWN by year 2017..21; 2022..26 | 344, 360, 424, 267, 320; 371, 545, 613, 720, 750 | same |
| DOWN by list (1/2/3), 17-21; 22-26 | 994/349/372; 1630/668/701 | same |
| DOWN NYSE / Nasdaq 17-21 | 977 / 738 | same |
| Rule 201, DOWN 17-21 / UP / DOWN 22-26 / UP | 12 / 15 / 20 / 23 | same |
| DOWN per day: max, days >5, >10 (17-21; 22-26) | 9, 43, 0; 20, 154, 43 | same |
| both official prints DOWN / UP | 1715 / 1909 | same |
| opening print 9:32 or later DOWN / UP | 216 / 250 | same |
| Databento cross DOWN / UP 22-26 | 638 / 546 | same |
| DOWN 22-26 NYSE / Nasdaq / none | 1641 / 1292 / 66 | 1630 / 1289 / 80 (gap 1) |
| `p05` DOWN 17-21: cases / days | 1822 / 756 | 1806 / 752 (gap 2) |
| stand-in first bar: mean bp, share >20 (all) | 36.7, 41.0% | same |
| the same, NYSE; Nasdaq | 54.5, 58.0%; 13.1, 18.6% | same |
| RMS of a case (less like shares) | 515 bp | 516 |
| error of the mean: days equal / cases equal | 14.8 / 13.5 bp | 14.8 / 13.6 (gap 3) |
| cases / days in it | 1702 / 737 | 1703 / 738 (gap 3) |
| closed years, stretched: days / cases equal | 15.4 / 11.4 | 15.4 / 11.5 |
| swing ratio, cost, money at work, easy to borrow | 1.12, as theirs | agree |


Raw check: 40 random cases, pre price, pre dollars and yesterday's raw close agree with the source files, 40 of 40.

## Gaps, each named
1. Exchange 2022-26: `r08_prices.sharadar()` turns `-` into `.`, the wrong way round (labels have `-`, Sharadar `.`), and
   keeps `@year`. Those never match. The rest of "none" are renamed tickers (GPS and the like) in both. Mine is right.
2. `p05`: their ticker match keeps `@year`, so dead companies get no result day. With their reading (exact label, yc and
   suspect from the previous full day, returns against the true previous session) I get 1806 / 752, 0 cases apart.
3. Pool of like shares: theirs holds every member share that is not a DOWN case with results and without Rule 201. So it
   includes UP cases, DOWN cases without results, Rule 201 cases and shares that fail the eligibility filters. Mine:
   eligible, no case of any kind. No effect on the scatter; it would matter for a signed mean.
## Faults and remarks
- **Choice after 9:27:** a calendar row counts whenever it says pre_market, even if accepted up to 9:30. Cases resting
  only on rows after 9:27: DOWN 2 (17-21), 0 (22-26); UP 3 and 3. Small, but the frozen plan should cut at 9:20 or 9:27.
- "At least one bar 9:30 to 15:59" uses knowledge after 9:27 (drops 1 case). In a run: order placed, no fill, state it.
- **Direction:** `r08_prices.py` prints the *signed* mean of first bar over official opening for DOWN falls without
  results. That is a return after the opening auction, with its sign, on the signal's other half. Not on the cases; cites
  `ef_gap_auction` as already tested. The head should know it is in the program, or the line should go.
- `cases_prices.parquet` holds after-opening prices of 2022-26 cases (`o0`, `sh_open`, `sh_close`, `open_cross`) beside
  `gap`. Nothing is computed from them; drop the columns before the file is used again.
- `r08_bill.py` drops moves over 50% (`abs(r) < 5000`), an outcome filter; it removed no case here (1703 of 1703).
- I found no choice of cases by any price after the opening, and nothing in `r08_cases.py` or `r08_bill.py` that shows a
  direction. Chances in the bill follow from the errors by formula and were not rerun on my side.
## Unclear in the definitions
Ticker match for `SYM@year` labels; whether "half days left out of `p05` altogether" also cuts the panel's days; which
shares and which eligibility make up "other shares"; "opened at 9:32 or later" by the print (216) or by the first bar (9).
