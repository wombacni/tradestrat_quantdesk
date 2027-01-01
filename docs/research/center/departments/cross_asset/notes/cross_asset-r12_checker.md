# cross_asset-r12: the checker's recomputation

Program: `scripts/research/center/cross_asset/check_r12.py <scratch> [faults]`. Learning half only, through
`r12_halves.learning`. Statistics only. All figures are before cost.

## Verdict

Agrees. All 159 cases of result 1 and all 1,743 case windows of result 2 are identical to the lead's: own return,
yardstick return, lead and number of yardstick papers (correlation 1.000000, largest difference 0.000000 points).
**Both runs share one fault in the payment table** (below). It moves result 1 by 0.016 points and leaves 33 new
papers out of result 2.

Sharpe ratio, largest loss and number of trades do not apply: these are mean leads of cases, not a daily book.

## The two side by side (percent)

| result 1 (new from November 2019, session 1 to the index day) | checker | lead |
|---|---|---|
| lead, index days alike (error) | 0.299 (0.213) | 0.30 (0.21) |
| lead, papers alike | 0.504 | 0.50 |
| index days alike, without the best day | 0.187 | 0.19 |
| papers / days | 159 / 14 | 159 / 14 |
| own return / yardstick | 0.700 / 0.401 | 0.70 / 0.40 |

All 14 index-day means agree.

| result 2 (months alike) | checker lead (error) | lead's (error) | cases |
|---|---|---|---|
| all, sessions 1-5 | 0.180 (0.088) | 0.18 (0.09) | 295 |
| all, 5-20 | -0.077 (0.203) | -0.08 (0.20) | 295 |
| all, 20-62 | 0.477 (0.343) | 0.48 (0.34) | 295 |
| all, 62-125 | 1.130 (0.706) | 1.13 (0.71) | 295 |
| all, 125-250 | 2.527 (1.383) | 2.53 (1.38) | 268 |
| preferred, 1-62 | 0.663 (0.395) | 0.66 (0.39) | 231 |
| small bonds, 1-62 | -0.380 (0.788) | -0.38 (0.79) | 64 |

## What was saved before the lead's files were opened, and one overstep

Result 1, every case of result 2, and the cells "preferred 1-62" and "small bonds 1-62" were saved before.
I first read the plan's sentence on result 2 as both kinds apart for every window. That run printed **ten cells the
plan does not ask for** (preferred and small bonds apart for the five other windows). They are taken out of this
note, are no result, and should be counted as looks taken or else never quoted. The five "all" cells were added up
after I had seen the lead's layout, from the cases saved before.

## The shared fault: file payments of short-lived papers are missing

`r12_repair.py` keeps only papers with at least 126 sessions (line 35), filters the file's dividends to those papers
(line 37) and writes that to `payments_mended.parquet`. So every new paper with fewer than 126 sessions in the file,
mostly the listings from mid 2021, has **no payment at all**, although the source has them.

- 46 file dividends on 33 new papers are missing (dated from their first price on). No older paper is touched.
- All 33 have their first dividend within 130 days, so by the plan they belong in result 2 and are not there
  (295 should be about 328). I computed no return for them: that is the lead's rerun.
- Result 1: 5 of 159 cases lack a dividend inside the window. With them: days alike **0.315** (error 0.215), without
  the best day 0.204, papers alike 0.520. The lead's figures understate by 0.016 points.

The mend: take all file dividends into the table, whatever the paper's length, then rerun the looks that use it.

## Other faults looked for (points of lead; same cases)

| | result 1 | 1-5 | 5-20 | 20-62 | 62-125 | 125-250 |
|---|---|---|---|---|---|---|
| lead as computed | 0.299 | 0.180 | -0.077 | 0.477 | 1.130 | 2.527 |
| older papers ending inside, raise the lead by | 0.003 | 0.000 | 0.003 | 0.015 | 0.037 | 0.267 |
| older papers' missing payments raise it by (at most) | 0.025 | 0.017 | 0.032 | 0.074 | 0.089 | 0.144 |
| new papers' missing payments lower it by (at most) | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.051 |
| mended payments, own less yardstick | -0.035 | -0.017 | -0.073 | -0.096 | -0.152 | -0.214 |
| without the 3 largest and 3 smallest leads | 0.260 | 0.205 | -0.100 | 0.497 | 0.836 | 2.261 |

- **Older papers ending inside a window** (paper-cases): result 1 137 of 23,553; sessions 125-250 2,754 of 35,915.
  They are carried flat at the last price. Over the longest window this is a tenth of the lead.
- **Older papers' missing payments** (paper-cases with a gap longer than 1.5 usual intervals): result 1 406;
  sessions 125-250 1,229. Over 125 sessions they lift the lead by at most 0.14 points (suspended payments count as
  missing here). For small bonds at 1-62 it is 0.25 points, for preferred shares 0.05.
- **New papers' missing payments** inside a window, by the same gap test: none up to session 125, 7 cases at
  125-250. The test cannot see a paper with no payment at all: 100 of 407 new papers have none in the table.
  33 of them are the fault above. Among the rest, 33 papers are priced for a year or more with no dividend in the
  table or the source; most are small bonds. That looks like missing data, and result 2 leaves all of them out.
- **Stale closes**: no more than 5 new-paper cases in any window end without trade, and no more than 4 start so.
- **Single papers**: the means of the short windows hold. At 62-125 the lead falls from 1.13 to 0.84, at 125-250
  from 2.53 to 2.26. Preferred 1-62 rises from 0.66 to 1.09.

## Prices after the signal

None enters a yardstick condition or a return window beyond its end. Later information does choose the sample and
the record of payments:

- `par25` is the middle traded price of sessions 0 to 9, known after the purchase at session 1. Every kept case was
  at 20 to 30 at session 1; papers dropped by the flag are not visible through the door, so its effect is unmeasured.
- `out` ("no new issue") uses volume of sessions 60 to 119 and later payments (`r12_listing.py`).
- Mended payments are read off the price falls of a paper's whole life. In these cases they add more to the yardstick
  than to the new paper, so they do not create the lead.
- Result 2 asks for a payment within 130 days, which is known only later.

## Source check

Close, traded close and volume of all 715,669 learning rows equal the cleaned Sharadar tables. All 9,064 payments
marked `file` equal the source's dividends in date and value. The 2,364 `mended` ones have no source counterpart, by
construction. The raw zip files were not opened. The mended table was shared input of both runs, so agreement says
nothing about its sizes.

## Where the plan was open (choices made; none made a difference to a case)

1. Result 2: which windows are split by kind (see the overstep).
2. Result 1 does not say whether a payment within 130 days is asked. Not asked here, nor by the lead. 73 of the 159
   cases have none.
3. The factor on a mended first payment is not capped; it is above 1 for 10 of 29 such papers in result 2.
4. Sessions: every paper has a row on every date of the file from first to last price, so own and market sessions
   are the same.
5. "Listed more than 250 sessions" taken as more than 250 after the first price; "130 days before" includes the day.
6. A thin index day goes to the kept day before; one paper is moved.

## Third recount: result 3, on the mended payment table

Everything above was computed on the table before the mend. This section uses the table as mended since: no file
dividend from a paper's first price on is missing any more. Only result 3 was computed (`... result3`); results 1
and 2 were not rerun.

Result 3: new papers with a payment within 130 days, close of session 20 to close of session 125, percent. Saved
before any file of the lead's on this result was opened. 293 cases, 36 months of listing, 13 blocks.

| lead over | months alike | error | papers alike |
|---|---|---|---|
| (i) all older papers of the kind | 1.068 | 0.656 | 0.304 |
| (ii) older papers at 24.50 to 25.50 | 1.671 | 0.782 | 0.921 |
| (ii), money of ended papers goes on | 2.010 | 0.628 | 1.470 |

- In (ii), 11.80 percent of paper-cases end inside the window (1,455 of 12,328). The middle case has 45 papers.
- Letting the money go on **raises** the lead. This is not a sign error (a second way gives the same cases): after an
  ended paper's last day those still there made -3.76 percent in the mean, but +0.36 in the middle; 43 percent of the
  paper-cases are below zero and a tenth of them are below -23.21. A paper that ended was out before a fall that the others
  took, and carrying it flat spares the yardstick that fall.
- Choice made: "those still there" are the papers of (ii) priced up to session 125; their equal mean over the stretch
  from the ended paper's last day to session 125 is compounded on what the ended paper had returned by then.

### Compared with the lead's look 5 (opened after the figures above)

Agrees. All 293 cases are the same; own return, both leads and both yardstick counts are identical case by case.

| percent, checker / lead | months alike (error) | papers alike |
|---|---|---|
| (i) all older | 1.068 (0.656) / 1.07 (0.66) | 0.304 / 0.30 |
| (ii) near 25 | 1.671 (0.782) / 1.67 (0.78) | 0.921 / 0.92 |
| (ii), money goes on | 2.010 (0.628) / 2.01 (0.63) | 1.470 / 1.47 |
| ended inside the window | 11.80 / 12.0 | |

The only gap above 0.02 points is the share of ended papers, and it is a matter of counting: 11.80 is over all
paper-cases, which was asked; the lead's 12.0 is the mean of the shares case by case (12.015 here too). Both right.
