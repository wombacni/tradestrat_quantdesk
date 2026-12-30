# models-r06: finding shares by the fingerprint of their past returns

30 December 2026, lead. No return of a rule; no name printed. Program of the rehearsal: `scripts/research/center/models/r06_fingerprint.py`. The firm-level file is **not loaded**; only its table of contents was read (211 columns, 5,544,521 rows, 56 blocks).

## What in the file is made of prices (definitions read in the makers' code)

| Column at month t | What it is | Use |
|---|---|---|
| `MomSeasonShort` | the return of month t-11, a single month, dividends in, missing set to 0 | **first print:** gives back the whole series of monthly returns, up to 11 months before the last row |
| `MaxRet` | the largest daily return of month t | **second print,** independent; reaches the last month |
| `Mom6m`, `Mom12m`, `IntMom`, `MRreversal`, `LRreversal` | compounded returns of stated months | fill months that the first print lacks; check |
| `High52`, `ReturnSkew` | price over the year's high; skew of the month's days | third print where the first two are short |
| `FirmAge` | months since the first month in the source | first month (only from 1998 on does ours say something) |
| `ExchSwitch` | came from another exchange within a year | against our exchange code |
| last row of a number | last month | against our last day |
| `VolMkt` | mean monthly dollars traded over a year, divided by market value | **gives market value,** which the bought prices lack: our dollars traded over `VolMkt`. To be proved on a sample before use |

## Steps, in this order

1. Read only these columns, months to December 2021. Rows from 2022 on are not opened.
2. Turn `MomSeasonShort` into returns by month. A value of exactly 0 counts as missing (the makers fill gaps with 0).
3. For each number of the file, compare with all common lines of `ext/sharadar/panel`; a month agrees within 0.10 points.
4. **Sure:** at least 6 months agree, at least half of all common months, and at least 3 more than for the next line; **and** `MaxRet` agrees within 0.10 points in at least half of these months. Both sides are used once; where two claim one, the one with more agreeing months stays and the other is open.
5. Shares with under 6 months of the first print: by `MaxRet` alone, at least 6 months and the same lead. Else not found.
6. Checks that did not help to find: first and last month within one month, `ExchSwitch`, names by year against the size sort of the portfolios.
7. **Proof that signals sit on the right share and month:** `Mom12m` and `High52` computed afresh from our prices; at least 95% within 1 point.
8. Printed: found share by year, by size, by living and vanished, by reason of the end. Never a name or a pair. The map stays in the store.

**Good enough:** 95% of the share-months above our line of 2 million dollars a day in each year from 2000 on, and vanished shares not more than 3 points below living ones. Otherwise stop: a map that loses the dead brings the old fault back.

## How many months are needed (measured on 14,359 common lines, 1999 to 2021, twelve windows)

Share of lines that no other line matches in every month:

| Months | returns within 0.05 | within 0.10 | within 0.50 | largest day, within 0.10 |
|---|---|---|---|---|
| 1 | 5% | 3% | 1% | 2% |
| 2 | 94% | 84% | 27% | 40% |
| 3 | 99.6% | 99.4% | 86% | 91% |
| 6 | 99.85% | 99.85% | 99.76% | 99.84% |
| 12 | 99.95% | 99.94% | 99.92% | 99.93% |

Three months nearly suffice, six do.

## Rehearsal with the names hidden

Left: the desk's other price set (another vendor, February 2016 to December 2021, 5,234 lines), as if it had no names. Right: Sharadar. The symbol is looked at only afterwards.

- Step 4's rule finds **98.6%** of the lines whose symbol exists on both sides: living 98.9% of 3,393, vanished 97.0% of 661.
- 27 matches carry another symbol. The largest day agrees in every matched month there too (at least 8 months), so two sets hold the same prices under two symbols. The data sheet already knew of 27 symbols that mean another company; whether they are the same 27 was not compared.
- The true partner agrees in 96% of the months (middle line), in 66% at the lower tenth. Asking for 70% instead of half loses a third of the lines. A likely reason, not looked into: dividends booked on other days.
- 365 lines of Sharadar were claimed twice, mostly old and new symbols of one company in the left set (not looked into). In the file a number is one share, so a double claim there is a fault: step 4 handles it.

**What the rehearsal does not show:** 1999 to 2015, and CRSP itself. CRSP counts the loss on leaving the exchange, we book the last price; that touches the last month only. Shares under a year on file have no first print.

## For a later round

The gate closed on 30 December, so the file was not loaded and no map exists. How to take it up again:

1. **When:** a question needs accounts, market value or another company figure for US shares of 1999 to 2021 **with the vanished ones**, at a month's pace. Not for another way of joining the published signals.
2. **What to load:** request `ml_osap_firm` holds terms, address and size. The makers let single columns be read: the eight or nine columns of the map and the few that the question needs are enough, not 1.9 GB.
3. **Order:** steps 1 to 8 above; the bar under "Good enough" comes before any use. `r06_fingerprint.py` has the comparison (`alone`, the loop in `main`); the left side is to be replaced by returns rebuilt from `MomSeasonShort`, the largest day by `MaxRet`.
4. **What it gives:** the link number of the source to our `sec`, by month; every column of the file on our prices; probably market value through `VolMkt` (unproved).
5. **What it does not give:** anything fresh. The file comes once a year with ten months' delay and with later corrections in it. A rule built on it needs its own current source before it can run.
6. The same method finds shares between any two price sets without common names, for example `us_panel` and Sharadar.
