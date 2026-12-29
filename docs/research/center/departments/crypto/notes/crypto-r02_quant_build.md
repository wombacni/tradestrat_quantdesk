# Quant, crypto-r02: the program of `cr_new_perp_short`

29 December 2026. Built and tested on made-up markets, compared with the desk's tables in counts. **No result on real data was computed or printed, for no year.** Second round the same day: `build dev` on the raw files, a dry run with made-up prices, refusal when anything differs from the freeze. Third round: the skeptic's repairs, and a test at the size of 2025 and 2026. No file dated 2025
or later was opened; that all planned files up to November 2026 lie on the disk was checked by name only. Nothing is committed, the plan is not frozen.

## Files (`scripts/research/center/crypto/newperp/`)

| File | What |
|---|---|
| `build.py` | the locks, raw zips to tables (`<store>/nl_results/center/crypto/newperp/dev` and `/read`) |
| `cases.py` | periods, who is a case, the ten, the same coin four weeks later, old coins on a like day |
| `book.py` | one case (holes, pause, end, forced closing, funding, costs, crash hour), its path by the hour, the account |
| `report.py` | error by week, gates, the four words, name of a find, page, json, cases, daily series, rows for the register |
| `compare.py` | the comparison mode, counts only |
| `dry.py` | the whole way of step 1 with made-up prices on the real tables |
| `world.py` | made-up markets; `shares` = size check |
| `test_newperp.py` | 55 tests, 33 seconds |
| `run.py` | the commands |

## Commands, in this order

`PY` = Python of the main checkout, `QUANTDESK_STORE` = its store, `R="$PY scripts/research_center.py run --"`, `N=scripts/research/center/crypto/newperp`.

| # | Command | Time | Most memory, all processes together |
|---|---|---|---|
| 1 | `$PY -m pytest -q $N/test_newperp.py` | 33 s | not measured |
| 2 | `$R $PY $N/run.py compare` (keeps nothing) | 28 s | 1.98 GB |
| 3 | `$R $PY $N/run.py build dev` (**done**, 210 MB; needs no freeze) | 37 s | 1.70 GB |
| 4 | `$R $PY $N/run.py dry <folder in scratch>` (**done**) | 11 s | 1.72 GB |
| 5 | the head commits plan, settings, names and program, then freezes with that commit | | |
| 6 | `$R $PY $N/run.py step1` (once) | as 4 | as 4 |
| 7 | the head enters the read in `locked_reads.csv`: id `cr_new_perp_short`, kind `locked`, `hash` = the plan's sum and `commit` = the commit of the last frozen row | | |
| 8 | `$R $PY $N/run.py build read` (about 260 MB) | 1.0 min, made-up files | 1.53 GB |
| 9 | `$R $PY $N/run.py step2` (once) | 6 s, made-up files | 0.94 GB |

The builder uses one worker beside the program itself (two until this round), so at most two work at a time; the system adds a small helper of Python's.

**How 8 and 9 were measured** (`scripts/research/center/crypto/r02_newperp_size.py`, not part of the freeze): a store in scratch with the archive's own file list and a made-up zip under **every** one of
the 66,551 names up to November 2026, so nothing is scaled up. 652 contracts, 18,240 hours, 5.0 million 5-minute bars, 269 cases, 257 to 269 comparisons. Hours from November 2024 on were drawn file by file; the rest are four
drawings a month under many names. The files are about as long as the real ones, the disk was fast and warm. The scratch store is deleted. No real file of 2025 or later was opened.

**The tables carry the sum of `build.py`, `cases.py`, settings, names, `costs.py` and `crypto_archive.py`.** If one of them changes, `dry` and the steps stop and ask for the build again.

**What `step1`, `step2` and `build read` refuse**
- no frozen plan, or a changed one (its sum);
- any change against the commit of the last frozen row: the folder `newperp/` (new files too), the settings, `config/research/crypto_base.yaml`, `crypto_base/costs.py`, `crypto_archive.py`. Before step 1 a dated
  amendment is possible. `prereg.freeze` drops its reason if the plan's text is unchanged, so a dated line must go into the plan as well;
- the read, unless `step1.json` says passed **and** names sum and commit of the last frozen row, and the row of the read names both too. An amendment after step 1 therefore shuts the read for good;
- a step that has left any trace: json, cases, daily series, its page in `notes/`, or a row in `registry.csv`.

**A mended `build.py`** (section 6a) is accepted for `build read` and `step2` only, if nothing else differs, step 2 has left no trace, and `build.py` and `crypto-r02_newperp_repair.md` are both committed and the
note holds the new sha256 in full. The page of step 2 then begins with that sum. The tables must be built again.

**Real prices are marked.** `Run` asks the gate for tables from the archive, and `book.outcome` refuses them unless `Run` has asked. `dry` marks its own as made up.

A step writes `stepN.json`, `stepN_cases.csv` and `stepN_daily.csv` (net, at double cost, exposure) to the store, no price in them; its page to `crypto-r02_newperp_stepN.txt` here;
one row for each form to `registry.csv`. The json names the sum and the commit of the freeze.

## Comparison with the desk, 2021 to 2024

**282 cases**, as expected: 49, 20, 92, 121 by year; known 143 (35, 13, 60, 35), new 139 (14, 7, 32, 86); 119 weeks. 12 names lie below 10 million dollars, 4 decisions outside.
Four weeks later: 256 (25 end after 2024, one has no trade). Like day: 276, none for 6.
A second finder, on the desk's tables alone, gives the same 282, the same days and the same ten in the same order. Different: 0 of 6,315,751 hourly closes and dollars, 0 of 942,255
funding rates that are not zero, 0 of 1.6 million 5-minute closes, highs and gaps. 
**The gaps in the desk's 5-minute tables, explained.** 21 weeks: 21 cases whose contract has fewer than 30 days with trades up to the end of 2024 (20 of December 2024, and BTCST, 9 days in 2021); the desk cuts
5-minute bars only for coins that pass its floor, which asks for 30 days. 6,084 bars = 3 weeks x 2,028 bars: like days of ICP (two) and TLM (one) after their long pause. The desk keeps them under a second name
(`.../1`), and my comparison looked under the first only. It now looks under both: 1,606,989 bars, none missing, none different.
The hourly and the 5-minute close never differ. In the weeks: 6 cases with a hole for everybody, 1 with another silent hour of the short, 1 of one of the ten, 3 without a funding file,
42 with a stored book, no payment in the hour of the fill.

## Size check of the whole program (282 and 265 cases, 117 and 72 weeks, deviation 31 to 32% a case)

Shares in 100, plan (section 7) in brackets. 200 worlds have an error of about 3, 100 worlds up to 5.

| Lag planted | Worlds | Stopped | CONFIRMED | WORTH WATCHING | NOT SHOWN | AGAINST |
|---|---|---|---|---|---|---|
| 0 | 200 | 72 (66) | 1 | 0 | 14 | 13 |
| 0.38% | 200 | 72 (60) | 2 (2) | 0 (2) | 12 (16) | 14 (20) |
| 1.95% | 100 | 43 (29) | 10 (13) | 5 (7) | 30 (32) | 12 (18) |
| 3.9% | 100 | 11 (7) | 41 (42) | 9 (12) | 34 (33) | 5 (6) |
| 3.9%, days 2 to 40 | 100 | **50** | 26 | 5 | 15 | 4 |

The read alone says CONFIRMED in 4 of 100 without an effect (5 at 0.38%), 15 at half, 49 at the full size. The error by week fits: mean error 2.0 to 2.2%, true scatter of the means 1.9 to 2.4%.

**Two things the head should know before the freeze.**
- **The forced closing itself costs about 0.3% a case** in these worlds (3 of 100 cases; it is reached at 1.905 times the entry price and books 100% instead of 90.5%). It is not in the plan's 0.38%.
  That is why more worlds are stopped than the plan says at small sizes. With real coins the share may differ.
- **D2 does not stop a lag that lasts to day 40; it tosses a coin.** Without scatter the gate fails, as ordered. With real scatter the lead is zero on average and above zero in half of the worlds.
  The name of a find holds better: "on new perpetuals" was allowed in 3 of 100 such worlds.

## The dry run on the real tables (prices made up)

Real: hours and bars with a trade, dollars, spreads, funding stamps, books, names. Made up: every price (a seeded walk for each contract with the scatter of its own hours). Funding: less the contract's mean, dealt anew, every payment with a random sign. Files in
the session scratch only. **The first dry page kept each contract's average funding, and I read its figures, the funding line among them** (one page, before this was mended; logged in `trials.csv`; page deleted; not passed on). Whether anybody else opened it I do not know. The run went through at the first try: 282 cases, 256 and 281 comparisons, page, json, cases, daily series, 18 rows in a register of its own; `registry.csv` has the same sum as before.
What it shows of the real files: 8 cases with a remark (one end, one of the ten that ends, six with a hole), 3 without a funding file, no spread that could not be measured at a fill,
**half-spread at the fill 4.1 bp on average with the plan's formula** (signed values, then the floor; section 5 says 5.3, taken from absolute values).

## Questions, and the reading taken (accepted by the lead on 29 December 2026)

| # | Place | Taken |
|---|---|---|
| 1 | Sections 2 and 6: known coins "for 2021 to 2024 alone", but "here and in step 2" | printed in both steps |
| 2 | Is comparison 2 shown in step 1? | yes, no gate |
| 3 | Like days "end inside the period" | the whole week inside, decision too |
| 4 | A pause that reopens beyond the level: when are the ten sold? | close of the same hour, as for a pause |
| 5 | An hour has trades, but its 5-minute bars are not complete | the hourly high counts too, at the last bar of the hour (more forced closings) |
| 6 | "Costs twice" (section 6) and "10 bp and twice the spread" (section 8) | first: fee, spread and impact doubled; second: impact as it is. Daily series "at double cost" = the first |
| 7 | The short is silent in the hour of the fill | alone: no order, no result, listed; in a hole: last price. None in 2021 to 2024 |
| 8 | "Three or more of the ten" | all ten count, also those already closed |
| 9 | Five days after the exit pass 30 November 2026 | no December file is opened; silent to the end of the tables = end, marked |
| 10 | Loan | no interest (settings: 0); impact for 5,000 dollars; the long leg is never closed by force (**this one helps the rule**, the plan says nothing; shown line only) |
| 11 | "Without a funding file" | a month of the planned week without a file, or no stamp in it |
| 12 | "Open on 10 October 2025" | by the planned week, whatever closed it before |
| 13 | "Would have had to be paid in" | lowest point of the sum of booked results below zero |
| 14 | Stored book | the last minute before the fill, else 48,000 dollars |
| 15 | Daily return of the account | change of the marked account over its value the evening before; the page adds gains over 25,000. Not defined once the account is at zero |

## Faults found on the way

- Interval of the Sharpe ratio was too wide (yearly instead of daily figures in the formula): mended before any table here.
- After a forced closing, one of the ten that is silent for the rest of the hour was sold at that hour's earlier close: mended, tested.
- Made-up 5-minute bars were missing after a silent hour: found by the slow second calculation of a case (`by_the_hour`, written without `book.py`), which now agrees on over 250 cases with holes, pauses, ends
  and forced closings. The size check was run again afterwards.
- A file on the archive's list but not on the disk was passed over in silence; now the build stops.

## Not tested

- `step1` with real prices, `build read` and `step2`: the locks refuse them, as they should. Step 1 has gone from the real tables to the page with made-up prices, step 2 with a made-up market only.
- The raw files of 2025 and 2026: form, jumps from a new unit of the price (listed if they fall into a case, booked as they stand), hourly payers, five names in Chinese letters.
- The return of the index beside the account (the plan promises none).
- Whether the real share of forced closings is near that of the made-up worlds: not looked at, it would be a result.
- `build read` on real files of 2025 and 2026; its size and time are measured on made-up ones.

## A slip outside this folder, mended

In the third round a failed edit left a path empty, and `ruff --fix` ran over the whole repository at 02:42. It changed the form of seven tracked files (five under `scripts/nl/`, `ck_common.py` and `ck_compare.py` of the
department models). All differences were ruff's; the seven files were put back to the committed state a minute later. No untracked file outside this folder had been touched.
