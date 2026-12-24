# cboe_putcall: Cboe put/call ratio archives

Store: `data/store/ext/cboe_putcall/`. Build: `build_archive.py download:putcall clean:putcall check:putcall`. Loader:
`loaders_archive.load_put_call(product)`. Retrieved 2026-12-24. Status: limits (ends 2019-10-04; local research only).

## Source and terms
`https://cdn.cboe.com/resources/options/volume_and_call_put_ratios/` : `totalpc`, `equitypc`, `indexpc`, `vixpc`,
`totalpcarchive`, `equitypcarchive`, `indexpcarchive`, `pcratioarchive` (`vixpcarchive` answers 403). One copy.
**Cboe terms** (https://www.cboe.com/terms): one copy for personal non-commercial use; storing in a retrieval system,
deriving products and using the data to check other data need written consent. Same position as the other Cboe sets:
the owner lifted the hold for local research on 22 December (DECISION.md, section 8); never publish or commit.
`common.fetch` still refuses cboe.com; `build_archive._fetch` opens this one folder.

## What it holds
`putcall_daily`: one row per product and day (current file preferred over its archive), call, put, total volume and
ratio. total from 1995-09-27 (ratio only until 2003-10), equity and index from 2003-10-17, vix from 2006-02-24; all end
2019-10-04. `all_files`: every row of every file.

## Checks
No duplicates within a file, longest gap 7 days, total = call + put and ratio = put/call everywhere. **Current file and
archive disagree where they overlap** (2006-11 to 2012-06, about 1,460 days): the ratio differs by more than 0.02 on
1,335 days for index, 321 for total, 286 for equity (cleared OCC volume and product definitions against preliminary
volume). No second source.

## Do not use for
Anything live; a series across 2006-11 or 2012-06 without allowing for the definition changes; publication.
