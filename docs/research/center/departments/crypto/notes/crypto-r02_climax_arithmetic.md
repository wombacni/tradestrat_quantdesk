# `cr_climax_short`: why no plan is handed in for the freeze

Lead, 29 December 2026. Only figures on record and centred scatter; no result of the short was computed.

**Which figure.** The register's -70 bp (p 0.008) is run 1 of `crypto_map`, on tables with five token swaps read as returns. -60 bp (p 0.011) is run 2 on corrected tables and the same as the recomputation. Both are cell `B3_M_buying_H72h`: spot coins above 5 million dollars a day, 2020 to 2024, net of beta times the market, **less moves of the same size without the buyers**. On perpetuals the same reading gives -54. -60 and -54 count.

**What the card overlooked: the weights.** The cell averages by week and counts at most ten cases of a week. An account pays each case alike.

| Same event, spot, 72 hours, before costs | bp |
|---|---|
| By week, at most ten cases of a week count, events alone | -73 |
| the same less comparable moves (the test) | -60 |
| Every week alike, less comparable moves (`plain_mean`) | -38 |
| **Every case alike, against the market (`after_events.csv`)** | **-36** |
| Every case alike, the coin alone | **+60**: a plain short lost |

Counted case by case it is half as large; why is not known.

**Costs in the hour of the fill:** half-spread 3.3 bp in the mean of that very hour (6.3 for 95 of 100), so 17 bp for the short and 12 for ten coins against it: **29 bp**. Without the hedge it loses on record, see the last line.

**Error, clustered by week, as traded (stop 25%, hedge, funding): 32 bp a case** in 2021 to 2024, not the 19 of the card: cases of one week move together against ten large coins.

| True effect before costs | Net | Chance to pass both steps, every case alike; ten a week; two a day |
|---|---|---|
| 36 bp, the only figure on record that counts each case alike (spot) | +7 | 7; 5; 4 of 100 |
| 54 bp, perpetuals, weighted by weeks | +25 | 17; 14; 14 |
| 73 bp, the largest figure of the table | +44 | 30; 24; 29 |
| 18 to 27 bp, half | below zero | 1 to 3 |

**Reading.** At that size costs take four fifths, and a true +7 bp could not be told from nothing. Twice the stake doubles gain and loss and changes no chance. My advice: reject before the freeze. It stays a reason not to buy in such an hour.

**The skeptic agrees** ([note](crypto-r02_skeptic_plan.md)): for 50 chances in 100 the effect before costs must be 88 to 111 bp; he knows no fair form that passes, a cheaper hedge or a loan included. It falls for lack of power after costs; the warning itself is not refuted.

**Leak, mended:** the first run of `r02_power.py` did not centre two selections again and showed that the first ten cases of a week lie above the mean of all, the first two of a day below it. No level was seen. Logged in `trials.csv`.
