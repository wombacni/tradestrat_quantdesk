# models-r02: the reader's log of the one read of ml_coin_week_rank_v2

Reader: rc-checker a8e383c (second person of version 2). Order: `departments/models/JOURNAL.md`, line of 2026-12-29 01:20 UTC (commit f80cef71), naming plan
8af1a6e80c1a and commit a37442ddc2. Both checked against `prereg/frozen.csv`, the plan file's hash and `require_go()` before anything was done. No coin, day or price is
named here.

**To be on record.** The order says the reader "had no part in step 1, the plan or the programs". Step 1 and the programs: none. The plan: before the freeze I wrote my
readings of the draft without any figure (`models-r02_checker_readings_v2.md`), and the plan's table "What the reader may not decide" cites that list. The plan's section 4
makes this second person the reader of section 5, so it is by design; the head should know it when the page says who read.

| When (UTC, 29 Dec 2026) | What I typed | What I saw |
|---|---|---|
| before 01:27 | rehearsal: `pytest week_rank_v2/test_v2_read.py` (the builder's two programs on made-up files of 2025 and 2026, store pointed at an empty scratch folder) | 16 passed in 5 minutes; `trials.csv` and `locked_reads.csv` unchanged, no register row |
| 01:27:33 | `v2_run.py --enter-read "rc-checker a8e383c, second person of version 2" --order "departments/models/JOURNAL.md, log, 2026-12-29 01:20 UTC"` | exit 0; one row in `locked_reads.csv`: id, period 2025-01-01 to 2026-11-30, hash 8af1a6e8..., commit a37442dd..., reader and order |
| 01:27:49 | `nohup caffeinate -i sh -c '<python> scripts/research_center.py run -- <python> .../v2_run.py --read forecasts; echo "exit code $?"' > <scratch>/ml_reader/forecasts.log 2>&1 &` | running |
| by 01:28:43 | (watching) | rebuild of the last three months to 2024: 23 columns, 0 cells differ |
| by 01:29:01 | | planned files that are not on the disk: 0 |
| by 01:29:40 | | tables: 602 spot coins, 692 perpetuals (hourly); holes: 0 hours, 0 contracts; jumps beyond threefold: 0 on spot, 0 on perpetuals |
| by 01:33:05 | | five-minute bars: 589 spot coins, 678 perpetuals. One numpy warning ("mean of empty slice"). No STOP. Largest memory so far 2.7 GB. Comparison with the sister's panel, quality counts and fits still to come |
| by 01:36:04 | | tables cut to 2026-12-01 00:00; against the sister's panel 99.9952% of the coin-days in both are equal (equal 334,846; funding 16; only theirs 1; only ours 1); coins of the forecast file: 468 as before, 124 new, 692 perpetuals; quality counts over their limit: 0. Both STOP gates passed; inputs and fits are running |
| about 01:40 | | the first program broke off at the first network fit: chip memory, 3.3 GB allowed by the code, 90 MB more asked. Exit code 1, no STOP, no forecast file, no hash, no outcome. Head's word: journal, log, 01:43 UTC |
| 02:38:28 | as before, new log `forecasts_2.log`, through `models/r02_v2_start.py --read forecasts --again "chip memory: ..."` (commit 3ba2a33b; read it: it sets `v2_fits.CHIP_GB` to 8 in memory and calls `v2_run.main`, nothing else; frozen files unchanged against a37442dd) | process 56430; "3.3 GB in the frozen code, 8.0 GB for this start", tables and both gates as before, no error by 02:39:28. Not waited for |

I committed nothing. The row in `locked_reads.csv` was committed by others at 01:28:08 (9256c600). The start row the program wrote into `trials.csv` is not committed yet.
The second program has not been started; it waits for the head's commit of the hash.
