# boe_curves: Bank of England gilt and OIS spot curves

Store: `data/store/ext/boe_curves/`. Build: `build_archive.py download:curves clean:curves check:curves`. Loaders:
`loaders_archive.load_yield_curve("boe_curves", "gilt_nominal_spot" | "ois_spot")`. Retrieved 2026-12-24.
Status: good (10 years and below), limits at 30 years.

## Source and terms
`glcnominalddata.zip` and `oisddata.zip` linked on https://www.bankofengland.co.uk/statistics/yield-curves. The page
says electronic storage is acceptable under the conditions of https://www.bankofengland.co.uk/legal (personal or
internal non-commercial use; database data under the Open Government Licence). Revised by the Bank; no republishing
by this desk.

## What it holds
The workbooks' "spot curve" sheet only (not forwards, not the monthly short end): `gilt_nominal_spot` 1979-01-02 to
2026-11-30 (12,111 days, to 40 years), `ois_spot` 2009-01-02 to 2026-11-30 (4,525 days). Continuously compounded,
percent. The current month is in a separate download not taken. 30-year gilt values from 2016-01; 10-year OIS from 2016.
`total_return_computed`: gilts only (2, 5, 10, 30 years); formula as in [ust_gsw.md](ust_gsw.md), with the zero yield
restated semiannually (`2*(exp(z/2)-1)`) and **treated as a par yield**, so duration is understated at long maturities.
No returns from OIS (a swap rate, not a bond).

## Checks
No duplicates, longest gap 5 days, gilt -0.16 to 15.9%. 94 maturity-days moved over 75 bp (1979-1992 and
2022-09-28, mostly the shortest maturities). Largest computed daily return at 30 years 20.7% (2022-09-28, gilt
crisis). 10-year month mean against OECD `IRLTLT01GBM156N`, 575 months: median absolute difference 0.065 points,
largest 1.30 (1979).

## Do not use for
Traded prices; 30-year history before 2016.
