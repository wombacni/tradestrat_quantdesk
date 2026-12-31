# crypto-r09, the look on 2021 to 2023: blind recomputation (rc-checker)

Own code `scripts/research/center/crypto/r09_check3.py`, from the round page alone. Part 1 was saved before the lead's output and program were opened.

## Part 1: own figures (bp a case unless said)

Cases: 1,641 on 530 days, 159 contracts (1,897 expected at -0.3% or lower; 24 h condition drops none). No case lost for a file or a missing trade. Half spread never missing.

| Headline cost | Form 1 first; mean price | Form 2 first; mean price |
|---|---|---|
| move / payment / cost | -69.10 / 79.99 / 14.67; -67.15 / same | -8.48 / 0 / 14.59; -5.13 |
| net (t, largest of three errors) | -3.78 (-1.01); -1.83 (-0.39) | -23.07 (-2.78); -19.71 (-2.47) |
| error day / contract / both | 3.68 / 3.37 / 3.73 | 8.31 / 5.63 / 7.04 |
| 5 to 95% of net, days; contracts | -9.6..2.4; -9.2..2.0 | -36.4..-9.1; -32.2..-13.4 |
| without 0.53; twice cost | -7.39; -18.45 | -26.61; -37.66 |
| 2021 / 2022 / 2023 | -8.46 / 0.32 / -5.34 | -23.29 / -27.87 / -19.90 |
| without 2021 | -3.11 (t -0.78) | -23.04 (t -2.59) |
| largest loss; at twice | 19.5%; 61% | 77%; 124% |

Share of the payment given back (form 1): plain 86.4%, range 78.6..93.8 (days, the wider); windows beside off (n 1,546) 90.3%, 79.6..101.6; mean price 83.9 and 91.4; without 2021 86.2.

Windows beside (form 1): before n 1,546, window 15.6 against gain 14.6, diff -1.0 (err 7.9), missed; after -1.4, diff 16.0 (5.7), met; third n 1,331, window 13.1 against 13.0, diff -0.1 (8.3), missed. Form 2: before n 1,549 window 12.2 against gain -3.8; after -2.9; third n 1,334 window 4.6 against -16.7; all missed. Calm (form 1): n 1,496, move 4.0 against -62.2 of the cases.

Sum of net results: form 1 -6,205, form 2 -37,864, so rule 5 counts as failed. Best days form 1: 2022-05-11 2,789, 2022-11-09 1,128, 2021-01-04 783, 2023-09-07 675, 2021-05-11 642. Best contracts: STORJ 1,727, LUNA 1,549, GTC 798, RIF 786, XVS 712. Worst case -1,493.

Rules: form 1 fails 1, 2, 3, 4, 5 and meets 6. Form 2 fails all six.
Words: form 1, "the price gives back too much to pay the cost" (upper end 2.4 bp, under 5; at the mean price 5.8, the headline governs). Form 2, "too little is left after the rush to pay the cost". 2024 stays closed.

Raw values checked against the zips on three cases (paid rate, move, payment, five-minute dollars): equal.

Choices where the page is open: 95% of minutes against "the whole interval"; flat or times hours/8 by middle error at 0 minutes, all stamps (4 h and 2 h: flat, except six of 2 h 2021); missing file judged by form; a window dropped for a payment inside takes the case out of both (b) windows; missing half spread also times 0.53 (never used).

## Part 2: against `crypto-r09_look.txt` and `r09_look.py` (opened after part 1): AGREES

Case by case against `look.parquet`: list, ranks, moves, payments, costs at both prices and the windows before and after are identical (1,641 cases, corr 1.000000, gap under 0.0001 bp). So net, errors, t, years, largest loss (19.5%; 76.9%), shares (86% and 90%), the rules (form 1 fails 1 to 5, form 2 all six) and the bound words are the same.

| Gap over 0.1 bp | Mine; lead | Cause | Who is right |
|---|---|---|---|
| Third window, form 1: lead | n 1,331, -0.1; n 1,335, 0.7 | three cases (STMX, CYBER, NMR 2023) with a payment in the window two hours after stay in the lead's third window (+0.76 bp); one GASUSDT case (+0.01) | open: P6 drops "a window", version 3 wants "a price in all windows used" |
| Third window, form 2: lead | n 1,334, -21.2; n 1,335, -21.6 | GASUSDT 10 Nov 2023 08:00: 96 of 105 premium minutes; `early()` has no 95% rule | the page: the case should be out (lead's fault, small) |
| Calm move, forms 1; 2 | 4.0; 9.3 (n 1,496, 1,497) against 3.9; 9.5 (n 1,490, 1,491) | `controls.csv` was drawn by the old draw (paid rate, last five minutes): 10 cases have a calm stamp by the page and no row, 6 of them with files | the page; shown only |
| Range of the net, form 1; 2 | -9.6..2.4; -36.4..-9.1 against -9.9..2.3; -36.4..-9.3 | random draws (200,000 draws by day: -9.7..2.4; -36.6..-9.4) | both; the last decimal is noise |

Planted faults of the skeptic's "Through" list: none is in the program. Contract, windows, calm moves, mean price, the ranking and the stamp price give identical values per case; the 24 hours end 15 minutes ahead (`q[p-291:p-3]`), read in the code.

Seen in the code, no effect on figures: `day_dollars` keeps only the last store row of a relisted symbol (the list is the same); a form with no gain prints "ten best days inf%", which should read "no gain".

Unclear in the plan: "whole interval has premium bars" against "95 of 100 minutes"; which cases the third window uses; how the range of the net is drawn.
