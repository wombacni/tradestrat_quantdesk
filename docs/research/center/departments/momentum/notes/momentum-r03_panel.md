# momentum-r03: the panel from the bought prices, as built

Data engineer, 29 December 2026. Spec: `momentum-r03_panel_spec.md`. No ranking and no rule's return was computed.

## What was built

`$QUANTDESK_STORE/ext/sharadar/panel/` (371 MB): `days/1997..2021.parquet`, `lines.parquet`, `ends.parquet`, `meta.json`, `checks.json`. Code: `scripts/research/sharadar/panel.py` (`build`, `check`, `load(columns, start, end)`, which refuses anything after 2021-12-31) and `panel_check.py` (the checks; a second file). Test: `tests/test_sharadar_panel.py` (made-up data, 6 tests, green; `ruff check` clean). Build about 75 s, check about 4 minutes; peak memory 3.7 GB (build), 4.2e9 bytes (check). The companies are built in 5 portions for that. 58 GB free after.

Totals, all balancing: 17,140 lines chosen, 15,563 with a day to 2021 (1,577 listed later), 14,504 companies (1,038 with more than one line), 6,041 sessions, 32,352,752 rows (the vendor's rows of these lines: the same), 6 lines not domestic common, 444 REIT, 886 blank-cheque. No line twice on a day, no price or closeadj of zero or less, no missing return after a line's first row, 0.0% missing sessions.

## Checks

**Look-ahead: passes, with one condition.** Files cut at 2004-06-30 (10.9 million rows) and 2013-06-30 (22.5 million): `member`, `primary`, `price`, `usd`, `ret`, `known_on`: 0 differences; no row only on one side. `exch` and `mark`: 0 differences when the cut ticker table carries the exchange of that day; with today's ticker table left in place 534,943 / 523,664 (exch) and 125,354 / 111,090 (mark) rows differ, because that table has one exchange per line, today's. `category`, SIC code and CIK are today's too and cannot be tested.

**French (CRSP), equal weight, mean gap in points a month: PASSES at S3.** Lines and companies are monthly means.

| step | 1998-2002 | 2003-2008 | 2009-2015 | 2016-2021 | lines (four spans) | companies | CRSP firms |
|---|---|---|---|---|---|---|---|
| S0 as quality.py | +0.232 | +0.295 | +0.113 | -0.007 | 6925, 5572, 4670, 4556 | 6841, 5509, 4617, 4426 | 6121, 4561, 3691, 3411 |
| S0 from 1 dollar | -0.165 | +0.044 | -0.142 | -0.172 | 6455, 5139, 4249, 4301 | 6373, 5077, 4197, 4171 | same |
| S1 reason_v1 | +0.074 | +0.218 | +0.025 | -0.073 | 6932, 5576, 4673, 4560 | 6847, 5513, 4620, 4429 | same |
| S1 strict_v1 | -0.065 | +0.142 | -0.057 | -0.144 | as above | as above | same |
| S1 last_price | +0.230 | +0.294 | +0.112 | -0.008 | as above | as above | same |
| S2 exchange of the day | -0.104 | -0.010 | -0.049 | -0.140 | 6693, 5166, 4360, 4412 | 6609, 5104, 4307, 4279 | same |
| **S3 as French chooses** | **-0.086** | **-0.007** | **-0.064** | -0.068 | 6294, 4844, 4069, 4003 | 6218, 4787, 4020, 3907 | same |

Correlation by month at S3: 0.9996, 0.9996, 0.9990, 0.9990; largest single month 0.8, 0.4, 1.2, 0.7 points. S2 exits from an exchange: 1,740 (1,678 paid the first OTC close, 62 the loss in the config). No split needed. **What closes the gap of 2003 to 2008 is S2, not the booked endings:** a share held over the counter earns about 0.2 points a month more than CRSP counts.

**RSP: FAILS on correlation** (May 2003 to 2021, 4,701 days): gap +0.166 points a year after the fee (limit 0.5), daily correlation 0.9941 (limit 0.995). Diagnosis, no rule changed: weekly correlation 0.9983, daily from 2009 0.9978, by year 0.978 to 0.991 in 2003 to 2008; the daily difference has lag-1 autocorrelation -0.45, which is what a bouncing last trade looks like. Likely RSP's own closing print in its thin early years; not proven. 2009 alone is 1.3 points apart.

**Members.** All 96 quarterly lists reproduced exactly (no name differs). Members by the list 499 to 507 a day (505 to 507 from 2016, share classes), rows 498 to 506; with a price 99.6% (1997), 99.94% or more after; 181 member days of 66 symbols have no row (one symbol over 20 days). Days outside 500 to 505 rows: 57 in 1998, at most 9 in any other year. Ended members on their last day: 209 paid, 4 good standing, 1 terms unknown. Ever members that ended, by year and reason: `check` prints it.

**Against `meta/sp500_membership.csv`:** share of member days both lists have, by year, 49% to 91% on the symbols as they stand, 89% to 95% with former symbols mapped. Of 203,992 member days only one list has, 112,434 are under a symbol only Sharadar has and 70,205 under one only the store has: mostly names, not dates. Same event, 578 additions: 379 same day, 186 within 1 to 5 days, 13 more; 564 removals: 334, 216, 14.

**Endings** (9,787 ended lines, all booked): paid 6,173 (5,943 known, 168 missing, 62 not believed), bankruptcy 2,426, regulatory 556, good standing 246, voluntary 198, deal pattern 72, distress 49, terms unknown 35, unknown 32. Known payments against the last close: median +0.1%, 1st and 99th percentile -12.5% and +11.2%. No action on file: 399, 164 of them in 2021.

**The 164 of 2021 are mostly not failures and mostly not companies: 160 are SPAC units** (symbol ending in U, filed by the vendor as "Domestic Common Stock Secondary Class"; 136 first traded at 9.5 to 11; their actions are `delisted`, `listed`, `relation`). Only 4 carry SIC 6770, because SIC code and name are the merged company's today.

**closeadj (three decimals).** Shares above 2 million dollars a day whose closeadj is under 1 (rounding can then exceed 0.1% a day): 0.13% to 0.98% of rows by year; under 0.2 (can exceed 0.5%): 0.04% to 0.15%. A bound, not a measured error.

**Dividend dates** against Alpaca's ex-dates, July 2020 to 2021: 8,746 of 10,229 matched (same amount within 0.5%, 7 days), 99.91% same day, 0.09% early, none 1 to 3 days late. The unmatched were not looked at.

**Other.** Untraded line days 9.0% at most (2001), 1.6 to 2.1% from 2017. Runs of 10 or more untraded sessions: 14,568 (longest 1,229). Spikes (there and back) 29 to 320 a year, above 1 million dollars 0 to 33. No company has two primary lines on a day.

## Faults found

1. **SPAC units are in as common shares:** 668 lines; 96,099 rows in 2021 (17,717 in 2020), 13,516 of the 2021 ones primary. Not removed: the spec chooses lines by category.
2. **Fixed before the figures above:** the first build read no exchange move after 2021, so a line that moved later carried today's exchange through the whole panel (the look-ahead check showed it). S3 before the fix: -0.086, -0.008, -0.064, so the verdict did not turn on it. Lines whose last move differs from the ticker table rose from 2,195 to 2,707.
3. `primary` is true on 91% of rows in 2021 (98% to 99% to 2019): second classes and units, and new listings before their first month end.

## Readings chosen where the spec was silent

- Walk back uses every exchange move in `actions`, also after 2021 (a fact about the past exchange, no price; no other row after 2021 is read). A cut build uses only moves to the cut.
- Primary: median over the rows of the last 63 sessions, untraded days as zero; `at_least` therefore changes nothing. Among a company's lines one with a row on the deciding day comes first; else any with a row in the window. A new line is not primary before its first month end.
- Members: changes between 1997-12-31 and the first list (1998-03-31) are undone from that list. A day's membership is the state after all changes dated that day or before.
- Ended: the vendor's last day and the last row both before the last day read.
- `spacmerger` counts as merger without terms. A row of `acquisitionstock` whose buyer has no price that day makes the payment missing. Cash-or-shares choices: the lowest believable of each choice (and of the base mix).
- Ending patterns from `config/us_panel.yaml`: shape on split-adjusted closes, price levels on the traded price.
- `known_on` (in the config, not in the spec's column list) is a column of `days`.
- A spike needs the line's next row to be the next session.
- S2: the exit is booked at the first OTC row with volume within ten sessions (compounded from the last listed close), loss by the exchange left (NYSE, NYSEMKT: the NYSE figure; all others the Nasdaq one); OTC days are dropped, a return to an exchange starts afresh. A line that left is not booked a second ending. A move with no OTC price after it keeps the S1 booking.
- S3: "end of June" is the last session of June; January to June 1998 use 1997-12-31. S2 and S3 use the exchange of the day from the config's list, S0 and S1 the last exchange as `quality.py` does.
- RSP: equal weights after the third Friday of March, June, September, December; between those a removed member's weight goes to the entrant; endings booked by reason_v1.

## What the panel must not be used for

- No signal or fill on a `spike` on its own day.
- Do not hold into `otc` days and take `ret` as CRSP's world: sell at the first OTC close, or say otherwise. `ends.parquet` books only the end of the price series, not the leaving of the exchange.
- Not "all common shares" without removing units (and deciding on blank cheques and second classes).
- Not for daily tracking claims to better than the RSP check shows, above all before 2009.
- Not for size (no market value), not for a point-in-time industry, REIT or share category, not after 2021.
- 1998 has few vanished companies (data sheet): begin in 1999.
- Penny prices: `ret` from closeadj is coarse where closeadj is below 1.
