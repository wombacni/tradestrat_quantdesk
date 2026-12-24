# bund_curve: German zero curve, Deutsche Bundesbank

Store: `data/store/ext/bund_curve/`. Build: `build_archive.py download:curves clean:curves check:curves`. Loaders:
`loaders_archive.load_yield_curve("bund_curve")`. Retrieved 2026-12-24. Status: good.

## Source and terms
`https://api.statistiken.bundesbank.de/rest/data/BBSIS/D.I.ZST.ZI.EUR.S1311.B.A604..R.A.A._Z._Z.A?format=csv&lang=en`
(Svensson term structure of listed Federal securities, daily). Bundesbank statistics are free to reuse with the source
named and unchanged (ESCB reuse policy; the Bank's own terms page was not opened).

## What it holds
`curve`: residual maturity 0.5 to 30 years in half years, annual compounding, percent, 1997-08-07 to 2026-12-23,
7,459 days; 30 years from 2000-08. `total_return_computed`: 2, 5, 10, 30 years; formula as in
[ust_gsw.md](ust_gsw.md), the zero yield restated semiannually and treated as a par yield (duration understated at long
maturities).

## Checks
No duplicates, longest gap 6 days, -1.02 to 6.69%, no daily move above 75 bp. 10-year month mean minus OECD
`IRLTLT01DEM156N`, 352 months: median 0.108 points (zero curve against a benchmark yield), largest 0.48.

## Do not use for
Traded prices; history before August 1997 (only monthly there, not taken).
