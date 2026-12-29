# momentum-r03: recount of the panel (checker)

## A. Own figures, written 16:53 CET, 29 December 2026, before panel.py, panel_check.py, the test, the builder's note, checks.json or any panel table was opened

Code: `scripts/research/sharadar/recheck_panel.py` (from raw files, specification and config only). Statistics only.

**1. Lines and endings.** 15,563 lines (6 of another category, S&P 500 members), 14,504 companies (1,038 with more than one line, 41 lines without CIK), 32,352,752 rows, 6,041 sessions 1997-12-31 to 2021-12-31. Ended 9,787, all booked: paid 5,943 (cash 3,937, shares 1,501, both 505), bankruptcy 2,426, regulatory 556, deal terms unknown 265 (missing 203, not believed 62), good standing 246, voluntary 198, deal pattern 81, distress 40, unknown 32. Paid share of last close: 1% 0.875, 10% 0.991, median 1.001, 90% 1.018, 99% 1.112. Mean booked return: reason_v1 -17.6%, strict -33.9%.

**2. Members.** 498 to 506 a day, mean 501.4; 101 days under 500, 3 over 505 (names on the list without a row: 109 line-days after the last price, 55 before the first, 17 without a price file). 96 of 96 quarterly lists exact. First day 1997-12-31 (498), last 2021-12-31 (505); 3,028,759 member rows, 1,094 lines.

**3. French, mean gap in points a month (correlation; companies here / French).**

| Step | 1998-2002 | 2003-2008 | 2009-2015 | 2016-2021 |
|---|---|---|---|---|
| S0 | +0.232 (.998; 6925/6121) | +0.295 (.997; 5572/4561) | +0.114 (.995; 4670/3691) | -0.007 (.997; 4556/3411) |
| S1 reason_v1 | +0.074 | +0.218 | +0.025 | -0.073 |
| S1 strict | -0.065 | +0.143 | -0.056 | -0.144 |
| S1 last_price | +0.230 | +0.294 | +0.112 | -0.008 |
| S2 | -0.104 (.999; 6693) | -0.009 (.999; 5166) | -0.049 (.999; 4360) | -0.140 (.997; 4412) |
| S3 | -0.085 (.9996; 6294) | -0.007 (.9996; 4844) | -0.063 (.999; 4069) | -0.068 (.999; 4003) |

**S3 passes** (first three spans within 0.10). Departures from an exchange 1,740: 1,678 paid an OTC close, 62 the fixed loss, 334 lines later return.

**4. Equal weight of the 500 against RSP**, 2003-05-02 to 2021-12-31: gap a year after adding 0.40 points +0.30 (compound) or +0.26 (mean daily); correlation daily 0.9940, weekly 0.9983. Daily correlation is under the 0.995 of the config. Other readings: members of the next session at the rebalance +0.28 / 0.9941; index changes swapped in between rebalances +0.15 / 0.9941.

**6. No look-ahead.** Cuts 2008-10-15 and 2017-03-10: 16.9 and 26.8 million rows, `primary` differs on 0, `member` on 0 days.

**7. By hand, ten endings (seed 7).** 8 make sense from the raw rows: paid in cash (DRTE +0.1%), paid in shares (HMP +2.1%), bankruptcy (CVGYQ -55%), left the exchange first (DVCR +0.1%, paid in cash after years over the counter). The two regulatory draws follow the rule but are doubtful: last price over 5 dollars and no fall in half a year (PPHI -55% on a price that stood still). Of 556 regulatory endings 37 have a last price from 5 dollars, 10 of them standing still.

**What the specification leaves open, and S3 under each reading (four spans).**

| Reading (mine in brackets) | 98-02 | 03-08 | 09-15 | 16-21 |
|---|---|---|---|---|
| base | -0.085 | -0.007 | -0.063 | -0.068 |
| a line that left never returns (returns) | -0.079 | -0.000 | -0.061 | -0.067 |
| exit booked in the month of leaving (month of the OTC close) | -0.086 | -0.006 | -0.063 | -0.067 |
| REITs kept (dropped) | -0.082 | -0.010 | -0.055 | -0.083 |
| today's exchange after the last move (the move's 'to' holds on) | -0.056 | +0.004 | **-0.113** | -0.081 |
| no leaving rule, S1 returns with June and REIT filter | -0.067 | +0.019 | -0.095 | -0.087 |
| endings strict / last_price | -0.225 / +0.071 | -0.056 / +0.039 | -0.096 / -0.032 | -0.103 / -0.043 |
| half a payment leg priced counts as a choice (does not) | -0.086 | -0.007 | -0.063 | -0.068 |

Other open points: exchange move dated on its own day is taken as already moved; `primary` on the decision day uses the fresh decision (config says both "from the next session" and "the signal day uses it"); "half-year fall" from the close 126 sessions earlier (from the high: no reason changes, all endings of that kind have an action); a lone "delisted" counts as no action; formation for January to June 1998 taken from 1997-12-31; `known_on` named in the config, not in the columns of the specification; "21 traded sessions" has no effect as worded.

## B. Comparison with the builder (added after 16:53, section A unchanged)

**Verdict: agrees.** The panel is reproduced from raw files. Same 32,352,752 line-days; `ret`, `price`, `usd`, `exch`, `mark`, `member` equal on 100% of rows (2000, 2011, 2020 and all years); `lines.parquet` equal in every column; `meta.json` hashes match the current code, config and sources. Raw zips against `clean/`: every 50th line (312 lines, 677,523 rows) and actions, sp500, tickers cell by cell, 0 differences.

Correction to A: the figures headed "companies here" are lines.

| | Mine (A) | Builder | Cause, and who is right |
|---|---|---|---|
| `primary`, rows | equal on 99.77% (2000 99.71, 2011 99.87, 2020 99.61) | 74,913 fewer true | His: a line is not primary before its first month end (and 277 company-rows after the chosen line ended). With that reading in my code: 0 differences. His is the literal one; the spec is silent |
| Ends, return equal | | 99.91% (9 of 9,787) | His checks `distress` before `deal_pattern` (copied from `us_panel._pattern`); the specification says the reverse. **Spec is right: -0.55 booked on 9 where 0 is due** (deal_pattern 72 for 81) |
| French S1, gaps | +0.074 +0.218 +0.025 -0.073 | the same | strict differs by 0.001: the 9 endings |
| French S2 | -0.104 -0.009 -0.049 -0.140 | -0.104 -0.010 -0.049 -0.140 | his code books the OTC exit in the month of the departure day (his note says at the OTC close), 4 month rows less (listed at the previous month end), the 9 endings. With all three: identical |
| French S3 | -0.085 -0.007 -0.063 -0.068 | -0.086 -0.007 -0.064 -0.068 | the same three; identical. Both pass |
| RSP gap, daily correlation | +0.30, 0.9940 (hold) | +0.166, 0.9941 | he swaps index changes before the day's return; that reading in my code: +0.166, 0.9941. Spec silent. Fails the correlation under every reading |
| Members a day | 498-506, 181 line-days without a row | the same | |
| No look-ahead, `primary`, `member` | 0 differences at 2008-10-15 and 2017-03-10 | his panel equals my cut builds: 0 differences | |

**Faults in his work, by weight**

1. 668 SPAC units are lines of common shares (13,516 primary rows in 2021). He says so; the spec's category rule lets them in. Must be filtered before any rule. S3 without them: -0.086 -0.007 -0.064 -0.073.
2. The look-ahead pass for `exch` and `mark` shows nothing: the "adjusted" cut build is handed exchanges taken from moves after the cut. Without it 535,000 rows differ. The walk back is a fact about the past exchange if the vendor's list of moves is complete, which cannot be tested; say "not testable", not "passes".
3. Endings order against the specification (9 lines).
4. His cuts were both month ends. His code takes the last day of the data as a month end: at a cut on 2008-10-15 `primary` differs on 4 rows of the cut day (none before). A live use would differ from the history on its latest day.
5. His note: exit "booked at the first OTC row"; the code books it in the departure day's month (0.001 at most).

Not recounted: the comparison with `meta/sp500_membership.csv`, dividend dates, the rounding shares. His sentence that S2, not the endings, closes 2003 to 2008 holds in his order of steps only: the June and REIT filter on the S1 returns alone gives +0.019 there.

For the specification: say which exchange holds after the last move (the other reading fails S3, -0.113 in 2009-15), index changes between rebalances, the order of the ending patterns against `us_panel`, `primary` before a first decision, whether units count.

State at the end (17:01, SAVE from the beat): finished. One-off probes (raw check, cuts, month rule) are in the session scratch only; price copies there are deleted.

## C. The repaired panel (meta 38930961ddc7): own figures, written 18:49, before its tables or panel.py were opened again

Read before: specification, config, the builder's note (which states his figures). Code: `recheck_panel.py second`.

- **Units:** 668 lines (598 by symbol and action, 70 by symbol alone, 0 by action alone); the other grouping of the sentence gives 668 too. No member line is a unit (0 member rows).
- **Primary, units never a candidate:** true on 31,850,560 rows (mine, filled before a first decision) or 31,775,702 (literal). Cuts 2011-08-10 and 2019-05-31: 0 differences in my builds, cut day included.
- **Ends:** 9,787; deal pattern 81, distress 40; mean booked return -17.587% (strict -33.882%).
- **French S3, 1998-02 to 2015:** -0.085, -0.007, -0.063 (exit at the OTC close); -0.086, -0.007, -0.063 (exit in the departure month).
- **Members 1998-2021, for the test:** 1,094 lines. Left the exchange while members or within 6 months after: 18 lines (18 departures; 17 with an OTC close within ten sessions, 1 without; 6 while members, 12 after). 3 more are recorded as moving over the counter only after their last price (no close to find). Ended lines ever members 475: paid known 399, bankruptcy 49, terms missing 15, not believed 4, good standing 5, distress 1, regulatory 1, voluntary 1. Ended within 6 months of membership 358: paid known 333, missing 11, not believed 3, bankruptcy 6, good standing 5.
- **Missing** (symbol, year of the last price; * = ended over 6 months after membership): PET1 1998, PPW 1999, PVN 2005, KMG1 2006, KRFT 2015, IGT1 2015*, CCE1 2016, EMC1 2016, FTI1 2017, BHI 2017, JNS 2017*, CSC 2017*, PX1 2018, BMS 2019, AVP 2020*. **Not believed:** PWJ1 2000, ECO1 2003*, PGN1 2012, RTN 2020.

### Comparison (18:51): agrees

| Item | Result |
|---|---|
| `unit` | 668 lines, column equal on every line; no member line |
| `primary`, 32,231,952 rows without units | 0 differences under the literal reading; mine filled before a first decision differs on 74,858 rows (his false), the same reading gap as in B. True on 0 unit rows |
| `ends` | 9,787: reason, payment state and all three tables equal; the nine are deal pattern (81, distress 40) |
| `ret`, `price`, `usd`, `exch`, `mark`, `member` | 0 differences on 32,352,752 rows against my tables rebuilt from raw |
| French S3, three spans | checks.json -0.086, -0.007, -0.063; mine the same with the exit in the departure month, passes |
| Last data day | his code cut at 2008-10-15, 2011-08-10 (both inside a month) and 2019-05-31 (month end): `primary` and `member` 0 differences, cut day included |
| Rows | rows a year equal meta.json and the files; no line twice on a day |

No open difference. What stays: `primary` is false for a line before its first month end (say so in the test plan); the look-ahead of `exch` and `mark` is not testable from these files; units are out of `primary` but their rows are still in the panel, so a rule that does not filter on `primary` must filter on `unit`. The member counts in C rest on columns that are equal to the panel's.
