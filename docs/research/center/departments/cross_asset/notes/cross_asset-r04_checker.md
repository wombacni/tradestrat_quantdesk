# cross_asset-r04: independent recount (preferred sisters)

Code `scripts/research/center/cross_asset/check_r04.py` (load, list, gap, repair, cost; `reconcile` was added after the comparison).
Own figures were saved before the first person's code and files were opened. Statistics only; gap to 2018-12-31; nothing after 2021.
Source spot check: 12 lines, 11,798 price rows and 370 dividend entries of the raw zips equal the clean tables (0 differences).
Lines: 1,247 preferred, 13 without CIK; 1,068 with 63 days; 460 issuers, 204 with two or more lines.

## 1. List: issuers / lines. VERDICT: same figures, once "middle day" is read their way; F not reported by the first person

| | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|---|
| R, middle session of the year (own reading) | 50/191 | 52/194 | 57/201 | 61/218 | 71/240 | 84/268 | 85/252 |
| R, first person (= median of daily counts, reproduced exactly) | 49/183 | 54/199 | 59/207 | 61/218 | 70/234 | 82/257 | 82/245 |
| F, middle session | 38/130 | 40/145 | 49/166 | 58/209 | 68/231 | 81/259 | 81/243 |
| stay % R, listed N (theirs: 90 85 77 83 86 88 88) | 90.0 | 85.2 | 77.3 | 82.8 | 85.8 | 88.4 | 87.9 |
| stay % R, ended Y (theirs: 86 89 92 92 90 88 87) | 85.8 | 89.0 | 92.0 | 91.7 | 89.6 | 87.9 | 87.5 |
| stay % F, listed N | 91.7 | 86.3 | 77.2 | 83.1 | 86.4 | 89.6 | 90.9 |
| stay % F, ended Y | 59.4 | 68.2 | 78.0 | 88.0 | 81.3 | 76.9 | 85.0 |

## 2. Gap 2015-18, root of the middle issuer's mean squared change, %. VERDICT: same (R, mid price); their third row is not set F

| h | 1 | 2 | 3 | 5 | 10 | 21 | 42 | 63 | 126 | 250 |
|---|---|---|---|---|---|---|---|---|---|---|
| R last, first person (93 issuers) | 0.65 | 0.81 | 0.94 | 1.11 | 1.41 | 1.78 | 2.13 | 2.40 | 2.81 | 3.21 |
| R last, own, 40 days a pair once | 0.65 | 0.82 | 0.94 | 1.11 | 1.41 | 1.78 | 2.13 | 2.40 | 2.81 | 3.21 |
| R last, own, 40 days at each h | 0.65 | 0.82 | 0.94 | 1.11 | 1.41 | 1.78 | 2.15 | 2.39 | 2.85 | 3.30 |
| issuers, at each h | 93 | 92 | 92 | 91 | 88 | 87 | 82 | 80 | 74 | 64 |
| R mid of range, each h | 0.51 | 0.70 | 0.82 | 1.03 | 1.30 | 1.75 | 2.10 | 2.33 | 2.81 | 3.19 |
| F last, each h (83 to 56 issuers) | 0.69 | 0.87 | 0.97 | 1.15 | 1.41 | 1.82 | 2.17 | 2.39 | 2.85 | 3.36 |
| F mid, each h | 0.54 | 0.74 | 0.84 | 1.04 | 1.31 | 1.77 | 2.12 | 2.31 | 2.81 | 3.30 |
| R last 2015 | 0.52 | 0.65 | 0.74 | 0.85 | 1.08 | 1.35 | 1.67 | 1.86 | 1.88 | - |
| R last 2016 | 0.71 | 0.89 | 0.99 | 1.19 | 1.46 | 1.80 | 2.47 | 2.88 | 3.58 | - |
| R last 2017 | 0.54 | 0.66 | 0.75 | 0.89 | 1.09 | 1.36 | 1.73 | 2.00 | 2.81 | - |
| R last 2018 | 0.62 | 0.78 | 0.86 | 1.05 | 1.35 | 1.67 | 1.90 | 1.99 | 2.23 | - |

- Their rows "all" reproduce exactly (mid: 250 own 3.09, theirs 3.07). Their "issuers 93" holds at short h only: 74 at h = 250 even in their reading.
- Their "only lines with dividends on file" (79 issuers, 0.69 ... 3.33) is table R less every line with a `found` entry (reproduced
  exactly), not set F of the definitions. True F: 83 issuers (84 with 40 once), figures within 3%.
- No by-year table in their files: could not be compared.

## 3. Attack on the pull back. VERDICT: it holds (no first-person figure). Ratios MSC250/(250 MSC1) ; (MSC63/63)/(MSC5/5); free walk = 1

| R (F in brackets) | 250 to 1 | 63 to 5 |
|---|---|---|
| base, last price | 0.10 (0.09) | 0.37 (0.35) |
| base, mid of range | 0.16 (0.15) | 0.41 (0.39) |
| (a) both traded t and t-1, wrong prints out, last / mid | 0.11 / 0.16 | 0.37 / 0.41 |
| (b) without the ten largest at h = 21 | 0.10 (0.10) | 0.34 (0.34) |
| (c) both lines over 300,000 dollars a day | 0.14 (0.12) | 0.48 (0.37) |
| extra (d): on the list at the start only | 0.09 (0.09) | 0.37 (0.34) |
| extra: (a)+(b) with mid price | 0.16 (0.16) | 0.37 (0.39) |

Same issuers at every h: 0.09 to 0.17 and 0.35 to 0.49. Only 0.4% of on-list line-days fail (a) (wrong prints 0.23%).

## 4. Repair, 30 of 92 lines with `found` entries (seed 20261230). VERDICT: falls are there; no first-person figure to compare

| mean fall / table amount | on the day | 31 sessions before | 31 after |
|---|---|---|---|
| against sisters (210 days, 24 lines) | 0.89 (median 0.91) | -0.00 | 0.03 |
| against all other preferreds (346 days, 30 lines) | 1.02 (median 0.96) | -0.01 | 0.01 |

- This test is circular: day and amount were both chosen from these very falls (amount = mean fall / 0.94).
- Check by dates only: a sister has a dividend ON FILE within 3 days of the found date in 59% of cases (all found: 70%), against
  6 to 13% at 45 days before or after. Holes: 50% against 1 to 2%. The dates are mostly real; the amounts are not independently shown.

## 5. Spread, Abdi-Ranaldo, % (middle / 75th), R. VERDICT: DIFFERS by 6 to 17%, cause found

| | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|
| own: days on the list (297 to 367 lines, 20 days) | 0.29/0.44 | 0.41/0.60 | 0.34/0.45 | 0.36/0.52 |
| first person: sister also on the list (217 to 269 lines; reproduced exactly) | 0.26/0.38 | 0.36/0.54 | 0.31/0.42 | 0.31/0.48 |
| F, own reading | 0.32/0.47 | 0.43/0.64 | 0.35/0.46 | 0.37/0.55 |

- Definition 3 has no sister condition, 4 adds it; their code calls both "on the list". For a rule on pairs theirs is the relevant figure.
- Reading "(c - m) of the next day" as (c1 - m1) instead of the paper's (c - m1) gives about half (0.15/0.23 to 0.22/0.37). Both used the paper's.

## Fault found in table R (small in effect, to fix before a plan)

The table drops ALL on-file dividends of 218 lines (3,260 entries; 119 of the lines belong to issuers with 2+ lines), against definition 2.
Cause in `r04_repair.py`: on-file rows are kept only for lines whose WHOLE-LIFE median price is 10 to 35, with 126 days and a
median of 50,000 dollars a day: a filter that uses the future. Put back: middle-session issuers 51 54 58 61 71 84 85; gap issuers
93 to 99; h=1 0.65 to 0.67, h=250 3.21 to 3.28; ratios unchanged (0.10; 0.36).
Also from the future: found dates and amounts use each line's whole life to 2021. Harmless for this description (F agrees), not for a rule.

## Where the definitions can be read two ways (my reading)

"Middle day" (middle session; they: median of daily counts). "40 such days" (at each h; they: once a pair). "Sum over pairs, divide by
the number" (pooled observations; mean of pair means moves h=5 by 5%). "On the list" with or without a sister (without). "(c - m) of the
next day" (paper's). Negative 4 x mean (zero; they keep the sign; quartiles unaffected). "Stay" (before the sister condition, as they did).
