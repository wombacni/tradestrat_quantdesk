# jgb_mof: Japanese government bond yields, Ministry of Finance

Store: `data/store/ext/jgb_mof/`. Build: `build_archive.py download:curves clean:curves check:curves`. Loaders:
`loaders_archive.load_yield_curve("jgb_mof")`, `load_bond_returns_computed("jgb_mof", 10)`. Retrieved 2026-12-24.
Status: good.

## Source and terms
`https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/historical/jgbcme_all.csv` (history) and
`.../interest_rate/jgbcme.csv` (current month). Ministry of Finance Japan; the site's notice puts its content under
the Public Data License 1.0 unless stated otherwise (source citation).

## What it holds
`curve`: compound yields (percent) at 1 to 10, 15, 20, 25, 30, 40 years, 1974-09-24 to 2026-12-23, 13,366 days.
10 years from 1986-07-05, 30 years from 1999-09. `total_return_computed`: 2, 5, 10, 30 years, formula and caveats as in
[ust_gsw.md](ust_gsw.md) (here the yield is taken as a semiannual par yield; zero yields are set to 1e-6).

## Checks
No duplicates; longest gap 11 days (4 gaps over 7, holidays); -0.42 to 12.1%; no daily move above 75 bp. 10-year month
mean against OECD `IRLTLT01JPM156N` (FRED), 455 months: median absolute difference 0.025 points, largest 0.49.

## Do not use for
Traded prices; a US-close signal without noting that Japanese yields are known before the US close.
