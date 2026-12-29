# momentum-r03: the panel from the bought prices, as built

Data engineer, 29 December 2026. Spec: `momentum-r03_panel_spec.md`, recount: `momentum-r03_panel_check.md`. No ranking and no rule's return was computed. Figures are those of the rebuild after the checker's four repairs (last section but one).

## What was built

`$QUANTDESK_STORE/ext/sharadar/panel/` (371 MB): `days/1997..2021.parquet`, `lines.parquet`, `ends.parquet`, `meta.json`, `checks.json`. A rebuild: `panel.py build --into side`, `check --into side`, `swap side`. Code: `scripts/research/sharadar/panel.py` (`build`, `check`, `load(columns, start, end)`, which refuses anything after 2021-12-31) and `panel_check.py` (the checks; a second file). Test: `tests/test_sharadar_panel.py` (made-up data, 9 tests, green; `ruff check` clean). Build about 75 s, check about 4 minutes; peak memory 3.7 GB (build), 4.2e9 bytes (check). The companies are built in 5 portions for that. 58 GB free after.

Totals, all balancing: 17,140 lines chosen, 15,563 with a day to 2021 (1,577 listed later), 14,504 companies (1,038 with more than one line), 6,041 sessions, 32,352,752 rows (the vendor's rows of these lines: the same), 6 lines not domestic common, 444 REIT, 886 blank-cheque. No line twice on a day, no price or closeadj of zero or less, no missing return after a line's first row, 0.0% missing sessions.

## Checks

**Look-ahead: passes for `member`, `primary`, `price`, `usd`, `ret`, `known_on`; not testable from these files for `exch` and `mark`.** Files cut at 2004-06-30, 2008-10-15 (inside a month) and 2013-06-30: 0 differences in those columns, no row only on one side. The ticker table has one exchange per line, today's: left in place, 534,943 / 523,664 rows differ in `exch` and 125,354 / 111,090 in `mark` (2004 / 2013); they agree only when the cut table is handed exchanges taken from moves after the cut, which proves nothing. The walk back is right if the vendor's list of moves is complete. `category`, SIC code and CIK are today's too and cannot be tested.

**French (CRSP), equal weight, mean gap in points a month: PASSES at S3.** Lines and companies are monthly means.

| step | 1998-2002 | 2003-2008 | 2009-2015 | 2016-2021 | lines (four spans) | companies | CRSP firms |
|---|---|---|---|---|---|---|---|
| S0 as quality.py | +0.232 | +0.295 | +0.113 | -0.007 | 6925, 5572, 4670, 4556 | 6841, 5509, 4617, 4426 | 6121, 4561, 3691, 3411 |
| S0 from 1 dollar | -0.165 | +0.044 | -0.142 | -0.172 | 6455, 5139, 4249, 4301 | 6373, 5077, 4197, 4171 | same |
| S1 reason_v1 | +0.074 | +0.218 | +0.025 | -0.073 | 6932, 5576, 4673, 4560 | 6847, 5513, 4620, 4429 | same |
| S1 strict_v1 | -0.065 | +0.143 | -0.056 | -0.144 | as above | as above | same |
| S1 last_price | +0.230 | +0.294 | +0.112 | -0.008 | as above | as above | same |
| S2 exchange of the day | -0.104 | -0.009 | -0.049 | -0.140 | 6693, 5166, 4360, 4412 | 6609, 5104, 4307, 4279 | same |
| **S3 as French chooses** | **-0.086** | **-0.007** | **-0.063** | -0.068 | 6294, 4844, 4069, 4003 | 6218, 4787, 4020, 3907 | same |

Correlation by month at S3: 0.9996, 0.9996, 0.9990, 0.9990; largest single month 0.8, 0.4, 1.2, 0.7 points. S2 exits from an exchange: 1,740 (1,678 paid the first OTC close, 62 the loss in the config; the return is booked in the month of departure). No split needed. **What closes the gap of 2003 to 2008 is S2, not the booked endings:** a share held over the counter earns about 0.2 points a month more than CRSP counts.

**RSP: FAILS on correlation** (May 2003 to 2021, 4,701 days): gap +0.166 points a year after the fee (limit 0.5), daily correlation 0.9941 (limit 0.995). Limit and panel unchanged. Why: next section.

## Why RSP is at 0.994 (`panel_rsp.py`; tests a to f fixed before the run, g added after)

**Verdict: the yardstick, not the panel: the bouncing closing print of the fund accounts for the whole miss (over 90% of the distance to 1), the panel for under a tenth of the miss at most.**

- **a.** Difference panel less RSP: lag-1 autocovariance -89 bp2 (autocorrelation -0.45), sd 14 bp. Correlation at 1, 2, 5, 21 days: 0.9941, 0.9964, 0.9977, 0.9998. With the bouncing part out (noise in the fund's price, from the autocovariance) the daily figure is 0.99945.
- **b.** Third witness, the desk's other prices, same names and days. `daily` store with the delisted set (624 columns matched; 54% of members in 2003, 93% or more from 2016): panel~witness 0.99993 (sd 1.6 bp), witness~RSP 0.9925, panel~RSP 0.9927. `us_panel`, 2016 to 2021 (97.6% to 99%): 0.99998, 0.9982, 0.9983. By year panel~witness is 0.9980 or more in every year while witness~RSP is 0.971 (2003) to 0.999. The witness misses the fund as the panel does. Witness columns are laid on panel lines by agreeing returns (60% of common days), which leans towards agreement on the matched names.
- **c.** SPY against the S&P 500 total-return index (`ext/index_daily`): **0.99185, below the limit too**, autocorrelation -0.45; 0.970 to 0.983 in 2003-08, 0.996 and more from 2009. 21 days: 0.9997. `second_source_nav.csv` has no RSP. Its funds' closes lie 1 to 4 bp (median) from value (JNK 22); SPY's return against value: median 3 bp, 99th percentile 54 bp.
- **d.** By RSP's dollars traded, thirds of days: 0.9886, 0.9947, 0.9980 (median 11, 40, 102 million dollars). By year 0.978 to 0.991 in 2003-08, 0.996 and more from 2009. Thinness and calendar years cannot be separated here.
- **e.** Daily correlation (gap, points a year): as built 0.994104 (0.166); fee as a daily deduction 0.994104 (0.116: a constant cannot move a correlation); index changes one day later 0.994107 (0.156); only at the rebalance, the checker's reading, 0.994045 (0.288); rebalance the session after the third Friday 0.993919 (0.149); daily equal weight 0.992299 (0.654).
- **f.** The 20 days farthest apart (median 1.3 points; 12 in 2008, 3 in 2003, 3 in 2009, 2 in 2020): 16 are undone by half or more on a neighbouring day (9 the next, 7 had undone the day before), 0 are rebalancing days, 3 have an index change, on 0 does one member move the panel by half the gap. Without them 0.99647.
- **g (added).** RSP's close from the desk's other vendor: 0.99478 against the panel, 0.99945 against Sharadar's RSP (they differ in 2006-08). SPY's two vendors are the same (1.00000) and both 0.992 against the index. So it is the fund's closing print, not this vendor.

Against the earlier reading of this note: it is not only thin early RSP; SPY, the most traded fund, misses its index the same way in 2003-08. Why those prints bounce (bid or ask, or time of the last trade) is not shown.

**Members.** All 96 quarterly lists reproduced exactly (no name differs). Members by the list 499 to 507 a day (505 to 507 from 2016, share classes), rows 498 to 506; with a price 99.6% (1997), 99.94% or more after; 181 member days of 66 symbols have no row (one symbol over 20 days). Days outside 500 to 505 rows: 57 in 1998, at most 9 in any other year. Ended members on their last day: 209 paid, 4 good standing, 1 terms unknown. Ever members that ended, by year and reason: `check` prints it.

**Against `meta/sp500_membership.csv`:** share of member days both lists have, by year, 49% to 91% on the symbols as they stand, 89% to 95% with former symbols mapped. Of 203,992 member days only one list has, 112,434 are under a symbol only Sharadar has and 70,205 under one only the store has: mostly names, not dates. Same event, 578 additions: 379 same day, 186 within 1 to 5 days, 13 more; 564 removals: 334, 216, 14.

**Endings** (9,787 ended lines, all booked): paid 6,173 (5,943 known, 168 missing, 62 not believed), bankruptcy 2,426, regulatory 556, good standing 246, voluntary 198, deal pattern 81, distress 40, terms unknown 35, unknown 32. Known payments against the last close: median +0.1%, 1st and 99th percentile -12.5% and +11.2%. No action on file: 399, 164 of them in 2021.

**The 164 of 2021 are mostly not failures and mostly not companies: 160 are SPAC units** (symbol ending in U, filed by the vendor as "Domestic Common Stock Secondary Class"; 136 first traded at 9.5 to 11; their actions are `delisted`, `listed`, `relation`). Only 4 carry SIC 6770, because SIC code and name are the merged company's today.

**closeadj (three decimals).** Shares above 2 million dollars a day whose closeadj is under 1 (rounding can then exceed 0.1% a day): 0.13% to 0.98% of rows by year; under 0.2 (can exceed 0.5%): 0.04% to 0.15%. A bound, not a measured error.

**Dividend dates** against Alpaca's ex-dates, July 2020 to 2021: 8,746 of 10,229 matched (same amount within 0.5%, 7 days), 99.91% same day, 0.09% early, none 1 to 3 days late. The unmatched were not looked at.

**Other.** Untraded line days 9.0% at most (2001), 1.6 to 2.1% from 2017. Runs of 10 or more untraded sessions: 14,568 (longest 1,229). Spikes (there and back) 29 to 320 a year, above 1 million dollars 0 to 33. No company has two primary lines on a day.

## Faults found

1. **SPAC units are in as common lines:** 668 (96,099 rows in 2021, 17,717 in 2020). Now marked `unit` in `lines.parquet` and never `primary`; the rows stay. The French check still counts them (without them S3 of 2016-21 is -0.073, checker).
2. **Fixed before any reported figure:** the first build read no exchange move after 2021, so a line that moved later carried today's exchange throughout (the look-ahead check showed it). S3 before: -0.086, -0.008, -0.064.
3. `primary` is true on 91% of rows in 2021 (97% to 99% before): second classes and units, and new listings before their first month end.

## The checker's four repairs, and every figure that moved

1. **`unit`** (config `units`): the vendor's category "Domestic Common Stock Secondary Class" and (symbol ends in `U` and digits, or a `spacunitseparation` action names it). Finds all 668: 598 by action and symbol, 70 by symbol alone (67 first traded at 9.5 to 11.5, all with a related line). Caught that is no share of a SPAC: at least one tangible equity unit (CHNGU), also no common share. Nothing found that is a common share; not proven. **Not caught:** about 8 U-symbols of shell companies filed as primary or plain common class (2012 to 2021), where the unit is the only line; the files do not name them as units.
2. **Deal pattern before distress.**
3. **The last data day is a month end only if the exchange calendar has no later session in its month.**
4. **Wording:** look-ahead of `exch` and `mark` "not testable"; exits over the counter booked in the month of departure (the code always did).

Moved: `primary` true to false on 17,273 rows (all unit rows that were primary: 147 in 2014, 62 2015, 41 2017, 127 2018, 1,214 2019, 2,166 2020, 13,516 2021), false to true on 17,140 (the company's share; 133 rows of 2021 have none); share primary in 2021 91.116% to 91.107%. No other day column differs. `lines.parquet`: column `unit` added, the rest equal. Endings: 9 lines from distress to deal pattern (72 to 81, 49 to 40; by year 1999 1, 2004 1, 2006 3, 2009 1, 2010 1, 2013 2), mean booked return -17.638% to -17.587% (strict -33.974% to -33.882%). French: S1 strict 2003-08 +0.142 to +0.143 and 2009-15 -0.057 to -0.056; S2 2003-08 -0.010 to -0.009; S3 2009-15 -0.064 to -0.063; largest month of 2009-15 in S1 2.0 to 2.1 (reason_v1) and 1.9 to 2.0 (strict). Companies, lines, members, RSP, rounding, dividends, look-ahead counts at 2004 and 2013: unchanged; the cut of 2008-10-15 is new (16,890,029 rows, 0 differences with the exchange handed in).

## Is Nasdaq volume already free of double counting? (`panel_volume.py`)

**The files do not settle it; take it as not shown, and compare dollars across the two exchanges before 2004 with care.** Median of a line's volume in the 60 sessions after over the 60 before, Nasdaq lines relative to NYSE lines:

| date | dollars | shares (added after) |
|---|---|---|
| 2001-02-01 (rule) | 0.56 | 0.66 |
| 2002-01-01 (rule) | 0.91 | 0.93 |
| 2004-01-01 (rule) | 1.01 | 1.03 |
| controls 2003-01-01, 2003-02-01, 2005-01-01 | 0.92, 0.89, 0.93 | 0.92, 0.89, 0.96 |

(Ratio of the two median levels moved by 0.52, 0.94, 1.15; controls 0.94, 0.97, 0.97.) Only February 2001 shows a step beyond the controls, as unadjusted data would; it falls in the collapse after the Nasdaq peak, when its trading shrank anyway. 2002 and 2004 show none.

Lines that left Nasdaq for the NYSE, shares after over before: 0.63 in 1998-2000 (105 lines), 0.65 in 2005-07 (20); dollars 0.54 and 0.70. NYSE to Nasdaq: 0.70 (5) and 1.04 (9). Equal in shares across the two periods, which speaks against a large extra count before 2001 that was gone by 2005; the later sample is small.

## Readings chosen where the spec was silent

- Walk back uses every exchange move in `actions`, also after 2021 (a fact about the past exchange, no price; no other row after 2021 is read). A cut build uses only moves to the cut.
- Primary: median over the rows of the last 63 sessions, untraded days as zero; `at_least` therefore changes nothing. Among a company's lines one with a row on the deciding day comes first; else any with a row in the window. A new line is not primary before its first month end.
- Members: changes between 1997-12-31 and the first list (1998-03-31) are undone from that list. A day's membership is the state after all changes dated that day or before.
- Ended: the vendor's last day and the last row both before the last day read.
- `spacmerger` counts as merger without terms. A row of `acquisitionstock` whose buyer has no price that day makes the payment missing. Cash-or-shares choices: the lowest believable of each choice (and of the base mix).
- Ending patterns, settings from `config/us_panel.yaml` (order as in the specification): shape on split-adjusted closes, price levels on the traded price.
- `known_on` (in the config, not in the spec's column list) is a column of `days`.
- A spike needs the line's next row to be the next session.
- S2: the exit is booked at the first OTC row with volume within ten sessions (compounded from the last listed close), loss by the exchange left (NYSE, NYSEMKT: the NYSE figure; all others the Nasdaq one); OTC days are dropped, a return to an exchange starts afresh. A line that left is not booked a second ending. A move with no OTC price after it keeps the S1 booking.
- S3: "end of June" is the last session of June; January to June 1998 use 1997-12-31. S2 and S3 use the exchange of the day from the config's list, S0 and S1 the last exchange as `quality.py` does.
- RSP: equal weights after the third Friday of March, June, September, December; between those a removed member's weight goes to the entrant; endings booked by reason_v1.

## What the panel must not be used for

- No signal or fill on a `spike` on its own day.
- Do not hold into `otc` days and take `ret` as CRSP's world: sell at the first OTC close, or say otherwise. `ends.parquet` books only the end of the price series, not the leaving of the exchange.
- Not "all common shares" without dropping `unit` lines (and deciding on blank cheques, second classes and the 8 shells above).
- Not for comparing dollar volume of Nasdaq and NYSE lines before 2004 as if counted alike.
- Not for daily tracking claims to better than the RSP check shows, above all before 2009.
- Not for size (no market value), not for a point-in-time industry, REIT or share category, not after 2021.
- 1998 has few vanished companies (data sheet): begin in 1999.
- Penny prices: `ret` from closeadj is coarse where closeadj is below 1.
