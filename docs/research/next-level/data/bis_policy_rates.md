# bis_policy_rates: central bank policy rates, BIS

Store: `data/store/ext/bis_policy_rates/`. Build: `build_archive.py download:rates clean:rates check:rates`. Loaders:
`loaders_archive.load_policy_rates(freq, area)`, `load_policy_differential_usd(freq, area)`. Retrieved 2026-12-24.
Status: good.

## Source and terms
`https://data.bis.org/static/bulk/WS_CBPOL_csv_flat.zip` (https://data.bis.org/bulkdownload, dated 2026-12-23). BIS
statistics terms: use unrestricted if the BIS is cited and the use is not misleading (https://data.bis.org/help/legal).

## What it holds
`policy_daily` (640,881 rows, 1945-01-01 to 2026-12-21) and `policy_monthly` (end of period, to 2026-11), 49 areas,
percent. `differential_usd_daily` / `_monthly`: `diff_vs_usd = rate(area, t) - rate(US, last US value on or before t)`,
percentage points; rows before the US series starts are dropped.

## Checks
No duplicates. -0.75 to 790,799% (hyperinflation; 3,100 daily rows above 100%: filter before use). Euro members'
own series end when they join (AR also ends before 2026). US rate against FRED `DFF`: median absolute difference 0.01
points, 99th percentile 0.58, largest 10.3 (1986-12-30, year-end effective rate against the target).

## Do not use for
Money-market or forward rates actually earned (a policy rate is not a financing rate); point-in-time claims on the
meeting day itself.
