# index_changes_zenodo: index constituent changes (Zenodo 7789601)

**Status: usable with limits (owner's ruling of 24 Dec 2026).** The owner ruled that the set may be used where the
desk judges it correct. Where it can be checked it is: from 2007 its Nasdaq-100 membership agrees with the desk's own
file on 99.2% of member-days after pairing renamed symbols. What cannot be checked here stays unverified and must be
named as a limit by any test that uses it: Nasdaq-100 membership before February 2007, and the change lists of the
S&P 400, S&P 600, Russell 1000, 2000 and 3000. Its S&P 500 list agrees with the desk's on 90.1% (mostly renames): for
the S&P 500 the desk's own file stays the source. The licence doubt below is unchanged: local use only, never
published, never committed.

Store: `data/store/ext/index_changes_zenodo/`. Build: `build_archive.py download:changes clean:changes check:changes`.
Retrieved 2026-12-24.

## Source, terms, provenance
https://zenodo.org/records/7789601, 17 workbooks, stated CC BY 4.0, published 2023-03-31 by a private person; the
record names no source. **The workbooks themselves name one:** the S&P 500 and Nasdaq-100 "Researcher Dataset" files
are titled "by Siblis Research" and carry the legal disclaimer of Siblis Research Ltd, a commercial data vendor. Nothing
shows the uploader may license that material, so the CC BY label is doubtful.

## What it holds
`changes` (11 change lists, about 25,000 rows), `ndx100_month_end`, `sp500_month_end` (their membership matrices),
`ndx100_disagreements`, `sp500_disagreements` (days per year, symbol and side). Ends early 2023.

## Check against the desk's membership files (`meta/*_membership.csv`)
Their daily membership = latest matrix column with later changes undone. Agreement = member-days in both / member-days
in either. "Paired" joins two symbols that are missing on the other side on exactly the same days (mostly renames; one
Nasdaq pair, MXIM with HSIC, is a coincidence).

| | Nasdaq-100, 2007-02 to 2023-01 | S&P 500, 1996-01 to 2023-02 |
|---|---|---|
| symbols as written (labels such as "(OLD)" dropped) | 93.5% | 88.2% |
| paired | 99.2% | 90.1% |
| desk additions found within 7 days | 152 of 173 | 623 of 699 |
| desk removals found within 7 days | 139 of 172 | 598 of 683 |

Paired by year,
Nasdaq-100: 97.0 to 99.8% up to 2019, 100% from 2020. S&P 500 paired: 85% in the late 1990s, 90% about 2010, 96% in 2020;
much of the rest is renames not paired (same company under old and new symbol for different spans). Their matrices agree
with their own change lists at 99%+. The desk files are no ground truth (Nasdaq-100 from Wikipedia), so agreement may
partly reflect a common source.

## Do not use for
Membership in any test; publication.
