# crypto-r09: reading of the change to the look program (31 December 2026, no real move seen or computed)

**Verdict: freeze.** No fault that changes a figure or a verdict. Read as a diff; `run`, `moves()`, `report()` not used on real prices.

**P1 to P6 and version 4: all done.** Form 2 has its own words; even gain = one sign a day, 2,000 draws (equal to a plain loop of mine on made-up data); ROSE and HNT loaded, no case lacks a day file in any window; premium files skipped by name; released commit and both refusals; window with a payment dropped; dollars end 15 minutes ahead; "head decides", share first, checksums, mean-price rules 2 to 5 are in.
**Nothing broken:** rules 1 to 6 as in version 3; column names match (open, mean, b-2, b2, no_file). Line 228 is 288 bars ending at stamp - 15 min: on real dollars 1,121 bars and 114 full 24-hour windows agree with the minute files (0 gaps); 24-hour filter new against old: 1,897 both, 0 differ. No duplicate keys in stamps, controls, known.
**`frozen()`:** FROZEN names all four local modules of the run, the plan and the settings. Today it refuses (settings not committed).
**Tests:** 30 pass, ruff clean. Of four faults put into a scratch copy, one is caught:
- caught: even gain with one sign a case instead of a day;
- not caught, line 228: the 24 hours end at the stamp (no test of `day_dollars` or `cases`);
- not caught, line 390: rerun allowed when only `look.parquet` exists (no test of `main`);
- not caught, line 340: windows added instead of taken off in the share given back (only the text is tested).
All three lines are right as they stand. The blind recomputation should cover line 340.
**Made-up prices through `moves()` and `report()`** (holes, missing day, ended contract, missing spread, NaN e135, contracts without calm): run. Two crashes only on inputs the real data do not have: line 358 if no case at all has a calm stamp (1,521 do), line 104 via 340 if no case is paid every 4 or 8 hours (1,549 are). Both would come after `look.parquet` is stored.

**Limits, not mended, no reason to hold the freeze:**
- Lines 328 to 332: `um_5/quote.npy` and `um_5/done.json` now decide the list (line 223 on) but have no checksum; version 4 lists only the five.
- Line 319: any name of a commit passes, `HEAD` too, if the files equal it. Give the released hash in the call.
