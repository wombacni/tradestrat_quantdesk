# events_flow-r01: checker's recomputation of `ef_gap_auction` (development, 2017-02 to 2021-12)

`rc-checker`. Code: `scripts/research/center/events_flow/check_gap_01_build.py`, `check_gap_02_compute.py`; tables in
`$QUANTDESK_STORE/nl_results/center/ef_gap_auction_check/`. Written from the plan, the settings, the data sheets and the readings
note alone. Nothing from 2022 on was read (every reader cut and asserted at 2021-12-31).

## Own figures, saved 2026-12-29 00:28, before any of the program's files was opened

56,016 orders (stock-days; buy 27,318, short 28,698), 10 without an opening; 44,423 filled cases, 437 removed by repairs
(i 12, ii 3, iii 23, iv 399), 43,986 judged, none without a like stock. 1,210 days. bp a day, Newey-West 5 lags.

| | both legs | long | short |
|---|---|---|---|
| net lead | **-13.04** (se 5.70, p 0.989) | -36.15 (se 9.42) | 3.55 (se 7.17) |
| before cost | -5.72 (se 5.70) | -28.85 | 10.89 |
| twice the cost | -20.36 | -43.45 | -3.79 |
| net, without repairs | -13.02 | -35.99 | 3.45 |

Mean cost 7.3 bp. Conditions: 1 fail; 2 fail (without 2020 -12.42, without ten best days -18.87); 3 fail (-12.93; 17,684 cases
out); 4 fail (before cost NYSE -0.49, Nasdaq -5.21); 5 fail (25,000 ends at 13,158). **Verdict from these: AGAINST.**

| | cases | net both | before cost | net long | net short |
|---|---|---|---|---|---|
| 2017 | 5,242 | -8.44 | -1.09 | -19.25 | -3.47 |
| 2018 | 5,913 | -24.08 | -16.77 | -60.75 | 12.23 |
| 2019 | 6,157 | -8.68 | -1.38 | -19.28 | -0.18 |
| 2020 | 19,773 | -15.52 | -8.21 | -54.25 | -1.75 |
| 2021 | 6,901 | -8.30 | -0.98 | -29.56 | 10.43 |
| S&P 500 and Nasdaq-100 | 27,199 | 0.00 | 7.00 | -17.15 | 13.64 |
| S&P 400 | 9,338 | 9.16 | 16.23 | -4.58 | 15.97 |
| S&P 600 | 7,449 | -66.16 | -57.96 | -81.28 | -59.31 |
| NYSE | 28,117 | -7.74 | -0.49 | -23.91 | 4.24 |
| Nasdaq | 15,835 | -12.58 | -5.21 | -26.02 | -2.06 |

| account of 25,000 | a year | volatility | Sharpe | largest loss | filled limits |
|---|---|---|---|---|---|
| place = a tenth | -12.24% | 12.5% | -0.98 | -50.2% | 19,722 |
| fully paid (half the daily return) | -6.13% | 6.3% | -0.98 | -28.8% | 19,722 |

Years, tenth: 2017 -8.0, 2018 -19.3, 2019 -14.1, 2020 -4.7, 2021 -13.4%.

## Choices where the plan and the readings leave something open

- "From 5 dollars" on the last close **after** an ordinary dividend is taken off (section 9, point 2, "every use").
- A short side blocked by Rule 201 counts as "order wanted": not a like stock.
- Labels without a panel column are mapped by `config/ticker_changes.yaml` (CBS/VIAC for SKYD, EQR for VMRK); 16,176 member
  days of 21 other labels have no panel series and are out (foreign-domiciled names, AGN, STX, TEL, INFO and others).
- Splits for repair (i) from the action list; "no auction data" = no auction row of either side for the label and day.
- "Fully paid" is taken as section 6 words it: half the daily return, as arithmetic. The account trades repaired cases, early-close
  days count as zero days. FALSE PRICE (independent source) was not in my order and was not recomputed.

## Comparison with the program (after the figures above were saved)

**Agrees.** Verdict AGAINST both ways, all five conditions fail both ways.

One error of my own was found by the comparison and corrected: repair (iii) did not take off the dividend of the day (section 9,
point 2). Corrected, 16 order days fall to (iii), the number the plan states. The tables in the store are the corrected run.

| | own, first | own, corrected | program |
|---|---|---|---|
| net lead, both legs, bp | -13.04 | -13.06 | -13.43 |
| before cost | -5.72 | -5.75 | -6.11 |
| long / short, net | -36.15 / 3.55 | -36.15 / 3.49 | -36.33 / 3.39 |
| without 2020 / without ten best days | -12.42 / -18.87 | -12.46 / -18.89 | -12.26 / -19.31 |
| without days on which the list gaps | -12.93 | -12.95 | -13.33 |
| before cost, NYSE / Nasdaq | -0.49 / -5.21 | -0.48 / -5.05 | -1.32 / -4.23 |
| judged cases | 43,986 | 43,990 | 43,953 |
| account, tenth: a year / largest loss / Sharpe | -12.24% / -50.2% / -0.98 | -12.24% / -50.2% / -0.98 | -12.21% / -50.1% / -0.98 |
| fully paid: a year | -6.13% | -6.13% | -4.94% (halved, its comparison line: -6.12%) |

Cases, corrected run: 43,942 in both, 48 only mine, 11 only the program's. Daily correlation of the claim series 0.9918 (long
0.9944, short 0.9999), of the account 0.9993. Main figure apart 0.37 bp.

### Where the 0.37 bp come from (`check_gap_03_trace.py`, taken over one after the other)

| taken over from the program | net lead, bp | step | who is right by the plan's words |
|---|---|---|---|
| (own, corrected) | -13.064 | | |
| no SKYD and VMRK | -12.984 | +0.08 | own: the panel holds them as CBS, VIAC, EQR; the readings say "map by ticker-change table". The program drops two S&P 500 companies for all five years |
| usual print size (splits) | -12.983 | 0.001 | own, see fault 1 |
| dividends of the day | -12.983 | 0.000 | own, see fault 1 |
| results flags (company numbers) | -13.437 | -0.45 | both have faults, see below |
| short sales held back by Rule 201 may be like stocks | -13.432 | +0.005 | open in the plan |
| program | -13.432 | | |

After these steps the case sets are identical (43,953) and the daily series before cost correlate at 1.000000 (largest day 0.08 bp
apart). What is left in 47 cases (six S&P 600 days): a like stock exactly at half an ATR (program in, mine out; "within" supports
the program) and "from 5 dollars" before or after the dividend (open).

### Faults in the program, none moves the figure by 1 bp

1. **Names by date are cut off.** `gap_load.names_of` takes the spans of the minute loader's state, which end early for many labels
   (CHK 2018-03, FTR 2017-03, ESV 2016-03, LM 2016-12; 235 labels and 19,273 member days lie outside). There the action list is not
   applied: 55 member days with an ordinary dividend carry none (these spans, and BF.B and MOG.A, written with a dash in the label
   and a dot in the list), one dividend of over 5% (FTR) stays in, and the reverse splits of FTR, ESV and CHK are missing from the usual print size, so repair (i) removes good days after them.
2. **SKYD and VMRK** are absent (2,447 member days), see above; 21 further labels have no panel series either way.
3. **Results by company number only** from the membership lists: a company with a new number is missed (PRGO 2017-05-31: its 8-K
   of the evening before is under the new number). The plan says "by company number and by ticker, both".
4. **Fully paid:** the headline of `account_fully_paid.csv` (-4.9% a year) re-simulates places of a twentieth; 1,021 of 20,153
   limits then buy no whole share. I reproduce it (-4.96%, daily correlation 0.999). Section 6 says half the return and half the
   loss "as arithmetic; no order, no case ... changes": the halved line (-6.1%) is the plan's figure.
5. `result.json` calls the account's Sharpe ratio "above T-bills" and gives -0.98, which is without T-bills; `account.csv` has -1.06.

### Faults on my side in the results flags (part of the -0.45 bp)

The security master lists some tickers under foreign company numbers (First Commonwealth under F, Ames National under A), and the
calendar ties old General Motors' number to GM; my union of numbers took them in. I also count calendar rows of form 8-K/A (DKS,
CHD, HAE, BIO and others), which the program leaves out; the plan's "no amendments" is written after the 8-K only.

### Checked by hand from the raw files (`check_gap_04_hand.py`)

Ten common cases (drawn with seed 7; auction prints, minute bars, panel, actions read directly): last close, ATR, 9:27 price, limit,
opening, close, return and cost, largest deviation from the program 0.000. Differing stock-days traced to the causes above: COST
2017-05-08, NYMT 2018-09-26 and 2019-09-18, M 2020-03-12 (my dividend error), GAP 2020-04-07 (the same, other way), DKS
2017-05-12, CHD 2019-05-03, HAE 2020-08-04 (calendar 8-K/A), F 2018-07-25, A 2021-07-19, GM 2019-05-09 (my company numbers), SKYD
and VMRK (program without panel series).

### Unclear in the plan

- "By company number and by ticker": no table is named that ties them, and the security master has wrong rows. It is the largest
  source of difference. Calendar rows from amended filings are not mentioned.
- Whether "from 5 dollars" and the dividend: before or after it is taken off.
- Whether a short sale held back by Rule 201 counts as "order wanted".
- "Within half an ATR" (text) against "under" (settings name); exact ties exist.
- Which names stand behind a member label that has no panel column.
- "A twentieth ... as arithmetic": halved series or a new simulation.

**Verdict on the program:** it did what the plan says in everything that carries the result. The faults above are real and should be
noted or mended in the code, but by these figures none changes a sign, a condition or the verdict. Not recomputed: FALSE PRICE
(independent source), pessimistic price, the other rows of section 7.
