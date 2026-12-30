# cross_asset-r04: recount of the screen (rc-checker)

30 December 2026. Own code `scripts/research/center/cross_asset/check_pref_sisters.py`, from the plan and spec
alone. **Verdict: agrees**, no drop line fires. Inputs cut at 2018-12-31. Data sheet checked against the source (prices, volumes, filed dividends agree;
seven filed dividends of one ticker are not in the repaired table).

## A. Own figures, saved before the quant's code or output was opened

Readings then chosen: 2% gap = held against the cheapest; monthly list filled at the close of the **first**
session; hard fill = worse of close and next middle **plus a full spread a side**; yardstick pays the same;
PFF 0.17% a side.

| Lead, points a year | before costs | headline | hard fill |
|---|---|---|---|
| 2015 to 2018 | 2.25 | 1.47 (se 0.62) | **-0.64** (se 0.54) |
| without top three issuers | 1.89 | 1.16 | -0.74 |
| middle of range | 1.91 | 1.19 | -0.62 |
| all dividends on file | 2.57 | 1.76 | -0.59 |

(a) 3.93% a year, ratio 0.54; yardstick 2.42, 0.30 (monthly figures). (b) -1.90%, (c) 1.86%.

## B. After opening: on his two readings (month-end fill, hard fill with one half spread a side)

| Figure | checker | quant |
|---|---|---|
| lead headline / before / hard | 1.50 / 2.28 / 0.13 | 1.50 / 2.29 / 0.15 |
| headline; hard, by year 15 to 18 | 1.47 1.78 1.71 1.01; -0.04 -0.30 1.11 -0.25 | 1.48 1.78 1.74 1.02; 0.00 -0.26 1.11 -0.23 |
| error headline / hard | 0.64 / 0.56 | 0.63 / 0.56 |
| issuers a month | 63.5 (55-74), 106 in all | 63.3 (55-74), 106 |
| free changes in four years | 507 | about 508 (127 a year) |
| drop 2, without top three | 1.19 | 1.20 |
| drop 3, middle of range | 1.22 | 1.22 |
| drop 4, all on file (hard) | 1.82 (0.25) | 1.84 (not given) |
| (a) return / largest loss / ratio daily | 4.19 / -13.7 / 0.64 | 4.19 / -13.71 / 0.64 |
| yardstick | 2.65 / -13.1 / 0.37 | 2.65 / -13.07 / 0.36 |
| (a) hard; yardstick hard | 2.33 0.31; 2.22 0.29 | 2.35 0.31; 2.21 0.28 |
| (b) return / loss / ratio daily | -1.81 / -11.8 / -0.55 | -1.78 / -11.75 / -0.54 |
| (b) cases closed+open; a case before / after, % | 724+20; 0.63 / -0.20 | 722+20; 0.64 / -0.19 |
| (c) return / loss / ratio daily | 1.76 / -2.3 / 0.42 | 1.78 / -2.28 / 0.42 |
| (c) cases; a case before / after, % | 167+7; 1.41 / 0.58 | 166+8; 1.45 / 0.62 |

Correlation with his series: daily books 0.997 to 0.9998, daily lead 0.998, monthly lead 0.999 or more.
(b), (c) with PFF at 0.02% a side (**arithmetic on costs, not planned**): 0.93% a year, ratio 0.05, a case
after 0.09%; and 2.42%, 0.69, 0.81%.

## C. Causes of the gaps, and who is right

1. **Hard fill, -0.64 against +0.15: he is right.** I added "half a spread on top" to the half spread already
   paid. The sentence allows it, its figure does not: "0.75% a change" is 0.35 (worse of the two, any line-day,
   `r04_monthly`) plus 0.40 (half a spread a side), and the skeptic's cure says so. Mine would be about 1.15.
2. **Return of both books, 0.25 points apart: he is right.** A list drawn at the last close but one, signal
   to t-1, filled at t, means the last close of the month. "Set at the month's first session" led me a day
   late. The lead hardly moves (1.47 against 1.50; hard -0.64 against -0.65).
3. **Ratios 0.54 against 0.64:** monthly against daily figures. The plan does not say which.

## D. The sign at the hard fill (on his month-end timing; readings, not settings to choose from)

| Reading | hard lead |
|---|---|
| worse of the two plus one half spread a side (**best supported**) | +0.13 |
| second half spread on buys only (the draft's "the entry also pays") | +0.35 |
| 0.75% a change flat, no worse price | +0.71 |
| second half spread on both sides ("on top" of the headline) | **-0.65** |
| 2% measured as difference of mean gaps (844 free changes, not 507) | **-0.41** |
| yardstick not charged the hard fill (against "every trade in both") | **-0.30** |

So yes, readings turn it; the words and figures of the plan support +0.13 to +0.15. It is zero for any
purpose: error 0.56, three of four years negative, +0.02 without the top three. A free change cost 1.10% on
average there, not the 0.75 the plan reckoned with.

## E. Reading ahead

- **His code: none found** in a trade at t. List, size, spread, gaps and missed dividend end at t-1; at t only
  the fact of a price row, and the next middle as cost of the hard fill (intended). The 30% deduction is booked
  on the line's last day, known only later; no decision reads it. "63 days of prices" is counted over the
  whole window (20 lines under it, mine alike): harmless.
- **The dividend table reads ahead** (`r04_repair.py`, data sheet, not the screen): month, day, size of found
  dividends and hole amounts come from the line's whole life to **31 Dec 2021**, so from prices after t and
  after the 2018 limit (877 found, 53 holes to 2018 among preferreds here). Drop line 4 removes them all and
  the lead is higher (1.82, hard 0.25): no flattery seen. A run on 2019 to 2021 should say this or repair
  point in time.

## Unclear in the plan

The hard fill sentence; what "2% above it" measures; the fill day of the monthly list; daily or monthly ratio;
PFF's spread; no rule for an issuer without any measurable gap; costs on a paid-out line; "out at a third";
"under that in the sisters" (each or their middle); b and c gains over closed or all cases.
Section D is not in `trials.csv` (not my file).
