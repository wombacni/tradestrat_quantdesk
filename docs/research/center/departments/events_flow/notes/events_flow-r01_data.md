# events_flow-r01: can the stored prices serve as fills for limit orders at the open and in the session?

28 Dec 2026, data engineer. Prices to 31 Dec 2021 only; 2022 to 2026 only names, dates and coverage files. No price after an event was
related to the event; no rule's performance was computed. Shares, counts and medians only.
Scripts: `scripts/research/center/events_flow/data_{build,open,open2,counts,faults}.py`, run in this order. Tables:
`$QUANTDESK_STORE/nl_results/center/ef_r01/` (`day.parquet`, one row per stock and day, and `t*.csv`). The reduced table of
`intraday_stocks` was not used; its member function (`lib.members`) was.

## Verdict (one line)

**Limits.** The stored daily open is the opening auction for Nasdaq-listed names (measured, Nasdaq-100) and **is not** for NYSE names on
days when the NYSE opens late, which are common exactly on gap days; do not fill NYSE limit-on-open orders at the daily open alone.

Definitions. ATR = mean true range of the 14 earlier days (from `us_panel`), as a share of the last close. Last close = as traded.
Daily open = raw `ext/alpaca_daily` open. "Large print" = the largest-volume minute from 9:30 to 9:44 (its vwap).

## 1. Is the opening price the auction?

### Nasdaq-100 against the official cross, May 2018 to 2021 (94,140 member-days with a cross)

Source minus cross, bp. "cross" / "source" = which of the two selects the gap days (cross or source at least k ATR under the last close).

| source | days | n | median | mean | p5 | p25 | p75 | p95 | >5 bp | >20 bp | >50 bp |
|---|---|---|---|---|---|---|---|---|---|---|---|
| daily open | all | 86,505 | 0 | -0.1 | -12 | 0 | 0 | 12 | 16% | 5.7% | 1.3% |
| daily open | cross, 0.5 ATR | 5,352 | 0 | 1.2 | -16 | 0 | 0 | 24 | 26% | 10% | 2.7% |
| daily open | source, 0.5 ATR | 5,438 | 0 | -3.0 | -32 | 0 | 0 | 18 | 27% | 12% | 4.3% |
| daily open | cross, 1 ATR | 1,373 | 0 | 1.5 | -21 | 0 | 0 | 33 | 32% | 14% | 4.4% |
| daily open | source, 1 ATR | 1,404 | 0 | -4.7 | -42 | 0 | 0 | 26 | 34% | 16% | 6.7% |
| daily open | cross, 2 ATR | 254 | 0 | 3.4 | -22 | 0 | 8 | 46 | 45% | 19% | 7.1% |
| daily open | source, 2 ATR | 255 | 0 | 0.0 | -32 | 0 | 7 | 41 | 45% | 19% | 7.8% |
| first bar open | all | 94,140 | 0 | -0.1 | -16 | 0 | 0 | 16 | 27% | 7.3% | 1.3% |
| first bar open | source, 1 ATR | 1,386 | 0 | -2.3 | -34 | -2 | 4 | 32 | 42% | 18% | 6.3% |
| first bar low | all | 94,140 | -21 | -30 | -93 | -41 | -6 | 0 | 77% | 51% | 19% |
| first bar low | source, 1 ATR | 2,226 | -63 | -86 | -249 | -114 | -29 | -2 | 93% | 83% | 59% |
| first bar close | all | 94,140 | 0 | -0.2 | -65 | -21 | 20 | 65 | 84% | 51% | 17% |
| first bar close | source, 1 ATR | 1,477 | -26 | -32 | -192 | -79 | 17 | 112 | 94% | 77% | 51% |

Fill decision at k = 1 (cross says 1,373): daily open says 1,404, 65 false, 34 missed (k = 2: 254 / 255 / 5 / 4). First bar low says
2,226 (853 false): never use a low. All first bars are at 9:30.
**The lean that could fake an edge is small for Nasdaq:** when the daily open selects the day it is 3 to 5 bp *under* the cross on average
at 0.5 and 1 ATR (buy too cheap), 0 at 2 ATR. Median 0 everywhere.

### S&P 400/600 (and 500): daily open (a) against first minute-bar open (b), Feb 2017 to 2021

| group | days | n | mean a-b, bp | >5 bp | >20 bp | >50 bp |
|---|---|---|---|---|---|---|
| 500/NDX | all / daily open 1 ATR / 2 ATR | 621,756 / 8,056 / 1,651 | 0.0 / -0.8 / -1.4 | 7 / 14 / 14% | 2.0 / 6.4 / 7.0% | 0.4 / 2.9 / 3.2% |
| 400 | all / 1 ATR / 2 ATR | 470,209 / 4,926 / 1,129 | -0.1 / -1.7 / -2.4 | 3 / 8 / 12% | 1.7 / 5.5 / 8.6% | 0.5 / 3.3 / 5.2% |
| 600 | all / 1 ATR / 2 ATR | 712,954 / 6,239 / 1,848 | 0.0 / -3.1 / -3.2 | 3 / 5 / 6% | 1.6 / 4.1 / 4.4% | 0.7 / 2.8 / 2.9% |

Median and p25 to p75 are 0. (a) and (b) agreeing does **not** prove the auction: both can be the same small early trade.

### First minute, by index and listing exchange

Exchange = latest in the SEC security master (`ZipLime__security-master`; dead names often "unknown"). Against the Databento official flag:
of 139 Nasdaq-listed names 116 are NASDAQ there, 2 NYSE, 3 OTC, 18 unknown.

| group | first bar 9:30 | 9:31 | 9:32 to 9:35 | later | first-minute volume, % of day (median / p10) | largest of first 15 min is after the first bar |
|---|---|---|---|---|---|---|
| 500 NYSE, all / gap 1 ATR | 96.7 / 89.4% | 2.1 / 3.4% | 1.1 / 3.1% | 0.1 / 4.1% | 1.13 / 0.42 ; 1.18 / 0.02 | 21 / 39% |
| 500 Nasdaq | 99.5 / 98.2% | 0.4 / 0.3% | 0.2 / 0.4% | 0.0 / 1.1% | 1.98 / 0.84 ; 2.82 / 1.13 | 9 / 10% |
| 400 NYSE | 97.0 / 74.6% | 1.4 / 5.3% | 1.3 / 9.3% | 0.3 / 10.9% | 0.80 / 0.33 ; 0.89 / 0.03 | 30 / 40% |
| 400 Nasdaq | 99.9 / 96.5% | 0 / 0.5% | 0 / 0.2% | 0.1 / 2.8% | 1.49 / 0.65 ; 2.13 / 0.86 | 15 / 15% |
| 600 NYSE | 97.6 / 69.6% | 0.9 / 6.6% | 1.0 / 11.6% | 0.6 / 12.2% | 0.89 / 0.33 ; 1.14 / 0.07 | 31 / 37% |
| 600 Nasdaq | 99.0 / 94.8% | 0.1 / 0.8% | 0.2 / 0.7% | 0.7 / 3.7% | 1.54 / 0.60 ; 2.35 / 0.86 | 18 / 16% |

The daily open lies outside the first bar's low-high range by more than 20 bp on under 0.6% of days: no help in telling them apart.
The exchange can be told roughly: the security master for living names, the Databento official flag for Nasdaq-100 names.

### The NYSE problem

Looking at five NYSE cases: a first print of a few hundred to ten thousand shares at 9:30, the daily open equal to it, and the large print
one to eight minutes later. The daily open is the first eligible trade on the consolidated tape, not the NYSE auction (inference from those
cases and from Alpaca staff forum answers that another exchange's opening print can set it; no official rule text was found).
"Late print" here = the large print is after the first bar, at least 5 times its volume and at least 1% of the day's.

- Share of days with a late print: 500 NYSE 6% of all, **27%** of days with daily open 1 ATR down, **41%** at 2 ATR; 400/600 NYSE 4%,
  **20%**, **38%**; 400/600 Nasdaq 1.4%, 1.2%, 2.5%.
- Daily open minus large-print vwap on late days, gap 1 ATR, bp (p5 / p25 / median / mean / p75 / p95): 500 NYSE -138 / -31 / 5 / 9 / 45 / 163;
  400/600 NYSE -278 / -49 / 17 / 52 / 122 / 453. Over 50 bp apart: 40% and 65%. The vwap of a minute is not the auction price; on days
  with the print in the first bar it differs from the daily open by -57 to 64 bp (p5 to p95, 500 NYSE, gap 1 ATR).
- Fill decision, 400/600 NYSE, k = 1: 4,776 days have the daily open under the limit; on 953 (20%) the large print's vwap is not;
  1,629 days pass by the vwap and not by the daily open (all days, any print time).
- A second vendor (the daily store, 73% of member-days) equals the daily open on 91 to 97% of days and against the Nasdaq cross errs the
  same (mean +2 bp at cross 1 ATR). On NYSE late days it sides with the daily open, not with the large print: same construction, so it is
  **not** an independent check of the auction. No NYSE official opening price is in the store.

### What to use

1. **Nasdaq-listed:** the daily open, limit condition on it; charge 5 bp extra on the fill (the measured lean). Validated on
   Nasdaq-100 only; S&P 400/600 Nasdaq names are built the same way but were not checked against a cross.
2. **NYSE or unknown, and as the conservative variant everywhere:** fill only if **both** the daily open and the large print's vwap are at or
   under the limit, at the **higher** of the two. On Nasdaq-100 against the cross this gives: k = 1 false fills 6 instead of 65, missed 74 of
   1,373 instead of 34, fill price mean +8 bp too expensive (median 0.9, p95 44); k = 2: 0 false, 10 missed of 254, mean +14 bp.
   It uses the minute after the order to decide the fill, so it also drops days that rebound at once: pessimistic. For NYSE names its error
   against the real auction is **unknown**. A test must show daily-open and both-rule results side by side and Nasdaq and NYSE apart.

## 2. Closing auction

Nasdaq-100: daily close = official cross on 99.1% of days (over 50 bp 0.01%); the 16:00-window largest bar 97.5%; last regular bar
p5/p95 -6/+6 bp. S&P 400 / 600: daily close = auction bar 98.1 / 97.5% (median 0, over 50 bp 0.07 / 0.10%); last regular bar is p5/p95
-9/+9 and -18/+20 bp away. **Use the daily close** (except the faults of section 5).

## 3. Counts for A (daily open at or under last close minus k ATR), Feb 2017 to 2021

Eligible: member of the day (500/NDX before 400 before 600), price at least 5 USD, no split or spin-off ex-date in the action list, no early
close, ATR known: 1,765,121 stock-days of 1,842,122 with bars, 4.92 years. Median, p90, max per day are over all sessions.

| group | k | stock-days/yr | days/yr | median/day | p90 | max | 10 busiest days | results/yr | other 8-K/yr | no filing/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| 500/NDX | 0.5 | 6,811 | 243 | 9 | 49 | 501 | 14% | 632 | 267 | 5,900 |
| 500/NDX | 1 | 1,637 | 208 | 2 | 10 | 472 | 33% | 430 | 79 | 1,125 |
| 500/NDX | 1.5 | 670 | 170 | 1 | 6 | 262 | 27% | 304 | 39 | 327 |
| 500/NDX | 2 | 336 | 131 | 1 | 4 | 56 | 14% | 214 | 20 | 102 |
| 500/NDX | 3 | 142 | 80 | 0 | 2 | 18 | 11% | 108 | 8 | 26 |
| 400 | 0.5 | 4,301 | 236 | 5 | 24 | 378 | 16% | 417 | 137 | 3,734 |
| 400 | 1 | 998 | 190 | 2 | 6 | 324 | 34% | 281 | 42 | 672 |
| 400 | 1.5 | 408 | 138 | 1 | 4 | 161 | 23% | 201 | 19 | 188 |
| 400 | 2 | 228 | 105 | 0 | 2 | 53 | 14% | 147 | 13 | 68 |
| 400 | 3 | 107 | 65 | 0 | 1 | 8 | 11% | 80 | 6 | 20 |
| 600 | 0.5 | 4,964 | 241 | 6 | 25 | 496 | 18% | 633 | 174 | 4,147 |
| 600 | 1 | 1,219 | 208 | 2 | 9 | 340 | 28% | 445 | 63 | 710 |
| 600 | 1.5 | 592 | 171 | 1 | 6 | 126 | 15% | 326 | 33 | 232 |
| 600 | 2 | 362 | 139 | 1 | 4 | 31 | 9% | 235 | 23 | 104 |
| 600 | 3 | 172 | 90 | 0 | 2 | 11 | 9% | 124 | 10 | 37 |
| all | 0.5 | 16,076 | 249 | 21 | 91 | 1,375 | 16% | 1,682 | 578 | 13,782 |
| all | 1 | 3,854 | 240 | 7 | 24 | 1,136 | 32% | 1,155 | 184 | 2,507 |
| all | 1.5 | 1,670 | 221 | 3 | 14 | 549 | 21% | 830 | 91 | 747 |
| all | 2 | 926 | 192 | 2 | 10 | 140 | 11% | 596 | 56 | 273 |
| all | 3 | 420 | 143 | 1 | 4 | 34 | 9% | 312 | 24 | 84 |

**Own gap** (gap less the group's median gap of the day; known only at the open, so a diagnostic, not an order rule), all groups:
k 0.5 / 1 / 1.5 / 2 / 3: 8,554 / 2,879 / 1,620 / 1,048 / 502 stock-days a year, max a day 390 / 198 / 95 / 46 / 19, 10 busiest days
5 to 7%. By group at k = 1: 1,016 / 769 / 1,094; at k = 2: 328 / 275 / 446.

Flags. "Results" = 8-K item 2.02 accepted after 16:00 of the session before and up to 9:28, or the earnings calendar's first tradeable
session. "Other 8-K" = another 8-K in that window. Unmapped company: 0.2% of rows. A limit-on-open order must be in before 9:28, so both are
knowable. Time zone: `accepted_at` is stored as UTC and was converted to New York; the hour counts then peak at 16:00 (section 7).

## 4. Counts for B (opened above the limit, a minute low 9:35 to 15:29 at least 1 cent and 2 bp under it)

| group | k | stock-days/yr | days/yr | median/day | p90 | max | 10 busiest | results/yr | other 8-K/yr | no filing/yr | also through at 9:30-9:34 | fill-minute USD p10 / p25 / p50 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 500/NDX | 1 | 13,555 | 247 | 33 | 126 | 423 | 6% | 459 | 469 | 12,614 | 11% | 128k / 273k / 673k |
| 500/NDX | 1.5 | 4,789 | 233 | 8 | 42 | 360 | 12% | 373 | 182 | 4,229 | 10% | 160k / 354k / 887k |
| 500/NDX | 2 | 1,888 | 203 | 3 | 16 | 242 | 18% | 293 | 80 | 1,512 | 12% | 202k / 463k / 1.25m |
| 500/NDX | 3 | 427 | 139 | 1 | 4 | 61 | 16% | 170 | 23 | 233 | 19% | 402k / 938k / 2.6m |
| 500/NDX | 4 | 166 | 87 | 0 | 2 | 22 | 13% | 95 | 10 | 61 | 21% | 594k / 1.4m / 3.5m |
| 400 | 1 | 9,884 | 247 | 23 | 95 | 299 | 6% | 378 | 256 | 9,225 | 9% | 23k / 50k / 117k |
| 400 | 2 | 1,249 | 191 | 2 | 10 | 188 | 18% | 244 | 45 | 958 | 11% | 36k / 81k / 210k |
| 400 | 4 | 136 | 73 | 0 | 2 | 17 | 12% | 94 | 5 | 37 | 26% | 101k / 249k / 676k |
| 600 | 1 | 13,467 | 249 | 30 | 127 | 420 | 6% | 508 | 388 | 12,546 | 8% | 6k / 14k / 39k |
| 600 | 2 | 1,614 | 214 | 3 | 13 | 242 | 16% | 355 | 67 | 1,189 | 13% | 9k / 23k / 70k |
| 600 | 4 | 240 | 104 | 0 | 3 | 18 | 9% | 160 | 13 | 67 | 25% | 21k / 62k / 170k |
| all | 1 | 36,907 | 250 | 88 | 350 | 1,057 | 6% | 1,345 | 1,114 | 34,385 | 9% | 13k / 41k / 152k |
| all | 1.5 | 12,137 | 247 | 21 | 109 | 969 | 12% | 1,093 | 432 | 10,592 | 9% | 18k / 59k / 223k |
| all | 2 | 4,751 | 239 | 8 | 39 | 672 | 17% | 892 | 191 | 3,659 | 12% | 23k / 78k / 304k |
| all | 3 | 1,203 | 202 | 2 | 12 | 207 | 12% | 549 | 65 | 588 | 20% | 40k / 133k / 508k |
| all | 4 | 542 | 156 | 1 | 6 | 52 | 9% | 349 | 27 | 165 | 24% | 46k / 150k / 586k |

Time of the first fill, all groups (9:35-10:00 / 10-11 / 11-12 / 12-14 / 14-15:30): k = 1: 24 / 24 / 17 / 21 / 15%; k = 2:
27 / 17 / 14 / 22 / 20%; k = 4: 49 / 18 / 10 / 12 / 11%. "Also through at 9:30-9:34": an order resting from the open would have filled
earlier, at a time the table does not record; a test must choose when the order is live. 8-Ks filed during the session before the fill are not
flagged. **Capacity:** in the S&P 600 a quarter of the fill minutes trade under 25,000 USD.

## 5. Data faults and the exclusion rule

Member-days, Feb 2017 to 2021:

| flag | stock-days | on a listed split/spin date | what was proven |
|---|---|---|---|
| opening gap over 40% either way | 163 | 67 | splits and spin-offs (AAPL, AFL, AIV, ...); of the rest most are results or deals |
| low over 40% under the open | 62 | 1 | second source agrees where it has the name (29 of 29): mostly real (2020, GME) |
| daily close and last minute bar over 5% apart | 206 | 0 | mostly 9 to 18 March 2020 |
| daily open and first bar over 5% apart | 39 | 0 | |
| gap differs from the second source by over 15 points | 115 | 86 | rest: reused symbol in the *second* source (VIVO), FMC, HOS, PRG |

- **Worst fault, `us_panel` itself:** on 8 of 304 listed split days its close-to-close return is off by far (beyond 30%): WRK 2016-05-16,
  EBIX 2016-08-02, RRD 2016-10-03, TGNA 2017-06-01, SRC 2018-06-01, ARNC 2020-04-01, AAN 2020-12-01 (CKH 2017-06-02 looks real). The
  action list calls spin-offs `reverse_splits`, and the panel shows a loss of up to about 90% where the holder lost little or nothing of
  that size (WRK, TGNA among them). Any return, momentum or ATR feature that crosses one of these days is wrong, not only the day.
  Repair belongs to the panel's owner (`known_returns`); nothing was changed.
- **Bad prints:** JWN 2018-03-26 (open and close about a third off the tape's large prints), which makes a false large gap down on 03-27.
- **Unlisted events:** WYN 2018-06-01 (spin-off) and GRUB 2021-06-15 (new security under the old symbol) are in neither action list nor
  panel; the second source lacks both. They survive the rule below. Look at every case over 40% before a test.
- 51 non-listed |gap| over 40% remain among eligible days; apart from those two no cause was proven.

Exclusion rule, in order (counts of dropped member-days / of which A cases k = 1 / k = 2):

| step | dropped | k=1 | k=2 |
|---|---|---|---|
| 1 daily open, earlier close and ATR exist | 25,513 | 0 | 0 |
| 2 price at the last close at least 5 USD | 35,445 | 272 | 77 |
| 3 no split or spin-off ex-date today (published before) | 185 | 157 | 127 |
| 3b not within 14 sessions after a broken panel day (list above; repair) | 30 (counted after step 7) | 0 | 0 |
| 4 no early close (calendar) | 15,858 | 670 | 57 |
| 5 repair: raw and panel overnight step within 3 points | 102 | 48 | 7 |
| 6 repair: daily close of D-1 within 3% of its closing-auction bar | 215 | 7 | 3 |
| 7 repair: daily open within 15% of the large print | 60 | 21 | 15 |
| left | 1,764,744 | 18,879 | 4,527 |

Steps 5 and 7 use the day's own open or minutes: they are data repairs, and they can drop real crash opens (step 5: 48 cases at k = 1,
mostly March 2020). Report a test with and without them. Step 4 removes 670 k = 1 cases; it is a choice, not a fault.

## 6. Coverage (share of member-days with minute bars)

| year | 500/NDX | 400 | 600 | source |
|---|---|---|---|---|
| 2017 | 99.8 | 96.5 | 98.4 | bars |
| 2018 | 100 | 96.8 | 98.8 | bars |
| 2019 | 100 | 97.8 | 98.2 | bars |
| 2020 | 100 | 98.8 | 97.7 | bars |
| 2021 | 100 | 99.0 | 98.3 | bars |
| 2022 | 100 | 99.0 | 98.4 | manifest first/last |
| 2023 | 100 | 99.3 | 99.1 | manifest first/last |
| 2024 | 100 | 99.3 | 98.7 | manifest first/last |
| 2025 | 100 | 99.2 | 98.9 | manifest first/last |
| 2026 | 99.9 | 98.6 | 97.9 | manifest first/last |

Counted by label, so a company renamed within the lists can count as missing; `minute_archive_hindsight.md` (company counted once) has
99% and more. The later years do not see holes inside a series.

Cases at k = 1 in companies whose series later ended (renames not counted; dates to 2026): A 18.3% (500/NDX 9.7, 400 18.5, 600 29.7),
of which distress or unknown 1.6%; B 19.4% (10.3 / 19.6 / 28.4; 1.5%). All eligible days: 20.2%. Vanished names are in.

## 7. Non-earnings 8-K among members of the day, 2017 to 2021

63,548 filings without item 2.02; **9,538 accepted 9:30 to 16:00** on a session (`news_clock` had 9,022 on its own set: confirmed in size).
Items with at least 300 filings (a filing counts under each of its items):

| item | before 9:30 | 9:30-16:00 | 16:00-17:30 | after 17:30 | all |
|---|---|---|---|---|---|
| 1.01 contract | 2,229 | 1,086 | 6,265 | 735 | 10,334 |
| 1.02 | 227 | 122 | 756 | 65 | 1,173 |
| 2.01 | 401 | 200 | 768 | 83 | 1,455 |
| 2.03 | 822 | 694 | 3,842 | 384 | 5,754 |
| 3.02 | 207 | 47 | 453 | 51 | 759 |
| 3.03 | 185 | 112 | 528 | 42 | 867 |
| 5.02 managers | 3,200 | 2,350 | 10,788 | 985 | 17,374 |
| 5.03 | 436 | 420 | 1,803 | 165 | 2,825 |
| 5.07 votes | 526 | 1,448 | 4,972 | 434 | 7,388 |
| 7.01 | 6,531 | 2,264 | 6,972 | 1,411 | 17,203 |
| 8.01 | 5,135 | 2,876 | 9,904 | 1,464 | 19,413 |

By hour of acceptance (New York): 6h 3,284; 7h 3,348; 8h 5,428; 9h 3,692; 10h to 15h 1,300 to 1,900 each; 16h 25,519; 17h 10,276;
18h to 22h 3,200 together.
