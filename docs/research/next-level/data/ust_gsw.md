# ust_gsw: US Treasury yield curve of Gurkaynak, Sack and Wright

Store: `data/store/ext/ust_gsw/{raw,clean}/`, `provenance.jsonl`. Build: `python scripts/nl/data/build_archive.py
download:curves clean:curves check:curves`. Loaders: `loaders_archive.load_yield_curve("ust_gsw", "par")`,
`load_bond_returns_computed("ust_gsw", 10)`. Retrieved 2026-12-24. Status: good.

## Source and terms
`https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv`, Federal Reserve Board (staff research
product, "not an official statistical release", subject to revision). The Board's disclaimer: information on its site
is public domain unless indicated, cite the Board.

## What it holds
| table | content |
|---|---|
| `gsw_all_columns` | the file as published: Svensson parameters, forwards, par and zero yields, 1 to 30 years |
| `curve` | long: `par` (coupon equivalent) and `zero` (continuously compounded), percent |
| `total_return_computed` | daily computed returns at 2, 5, 10, 30 years |

1961-06-14 to 2026-12-18, 16,342 days. 2 and 5 years from 1961, 10 years from 1971-08-16, 30 years from 1985-11-25.

## Computed returns (not traded prices)
The desk's method for DGS10 (`build_long.par_bond_returns`): buy at t-1 a par bond with semiannual coupon y(t-1) and
maturity N, reprice it at y(t) with the full N years, add the coupon for the calendar days passed:
`price = c/y * (1 - (1+y/2)^-2N) + (1+y/2)^-2N`, `ret = price - 1 + c * days / 365.25`. Input: GSW par yields.
The bond does not age (no roll-down), no financing, a fitted yield and not a traded bond. Holes over 10 days give no
return.

## Checks (`clean/checks.json`)
No duplicates, longest gap 5 days, yields 0.055 to 17.16%. GSW par minus FRED constant maturity, percentage points,
median / median absolute / largest: 2y 0.012 / 0.024 / 0.59; 5y 0.015 / 0.032 / 0.69; 10y 0.07 / 0.092 / 0.61
(2008-11-03); 30y 0.062 / 0.068 / 1.07. Computed 10-year return against the desk's DGS10 series: daily correlation
0.963, monthly 0.985, median absolute monthly difference 0.16 points.

## Do not use for
The level as an observed or tradable bond; signals on the day itself (the file is published with a delay of about a
week and history is re-fitted).
