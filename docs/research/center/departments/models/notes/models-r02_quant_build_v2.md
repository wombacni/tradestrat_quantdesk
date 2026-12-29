# models-r02, the quant: code of `ml_coin_week_rank_v2`

29 December 2026, to the sixth draft of the plan. Nothing frozen, nothing committed. **No return of version 2 was computed on real data. No file dated 2025 or later was opened, looked at or hashed;** read about them was only the list of file names that the download left (`plan/files_*.csv.gz`).

**State.** All four parts are done and green on made-up markets: engine, check, tables, both programs of the read. `--check` refuses until the plan is frozen, `--read` until a read is entered as well.
The gate compares the whole folder with the frozen commit: commit all of it before the freeze, change nothing after.

## Files, `scripts/research/center/models/week_rank_v2/`

| File | Content |
|---|---|
| `v2_engine.py` | steps 6 to 12: ledger of free money and positions, one book for all forms |
| `v2_run.py` | the check, its rows and files; forms at 10 bp and with leverage are ready for the read |
| `v2_verdict.py` | the four words of the read in their order, "the worse verdict", the line on the known signals |
| `v2_settings.py` | settings, freeze gate, gate of the read |
| `v2_raw.py` | hourly tables of any span from raw files, with a limit date; `--prove` |
| `v2_tables.py` | holes, then jumps; the new hours behind the stored tables; comparison with the panel of `coin_neutral` |
| `v2_fits.py` | inputs, fits of January, forecasts, hash; `--prove` on January 2024 |
| `v2_books.py` | steps 1 to 5 on the new forecasts, the eight signals, the ten forms, the second run with held jumps booked |
| `v2_read.py` | the two programs, the hash, rows, files, words |
| `v2_madeup.py` | made-up raw files, small for the loader, and a whole market to January 2026 |
| `test_v2_engine.py`, `test_v2_run.py`, `test_v2_raw.py`, `test_v2_read.py` | 95 tests; without the last file 80 seconds, with it 6 minutes; `ruff` clean |

    P=<python>; R="$P scripts/research_center.py run -- $P scripts/research/center/models/week_rank_v2"
    $R/v2_run.py --made-up <new folder>     # 40 seconds
    $R/v2_run.py --check                    # refuses until the freeze
    $R/v2_raw.py --prove                    # 50 seconds, 0.7 GB
    $R/v2_fits.py --prove --scratch <folder>    # 8 minutes, 3.7 GB, 0.6 GB of scratch

## What the tests show

- **The parent's book.** Without closing, without a limit on free money and at E / 42 a side: the parent's daily returns, price, funding, cost and turnover to 1e-9 on four random markets with jumps, deaths and pauses, also with the cap; on a whole made-up store the largest difference is 8e-12. The check makes this comparison again on the real market and prints the difference only.
- **The ledger** adds up to the equity to 1e-9 in every hour, in five forms on random markets with fivefold jumps and in markets where money is always short (largest gap 1e-14). No position loses more than its stake; every piece reckoned again from its own prices and stamps gives the same book.
- **By hand:** a short closed at 19.05 and not at 19.04 for an entry at 10; 18.96 with 1% of funding paid, 19.15 with 1% received, and in all three exactly the stake is lost; a fivefold jump with and without a pause, funding paid, none, received; a part due at an open of 24 after a pause; increase, decrease with pay-back in proportion, change of side; a part scaled to 1 / 2.002; scaling with an opposite old position; a dead coin; the dearer way (6.0 traded against 2.0); a leaving part that lays bare the other side; costs above what is paid back.
- **Leverage, own margin:** a short closed at 14.29 and not at 14.28, a long at 5.26 and not at 5.27. **Shared margin:** least equity over positions, with every short at the high and every long at the low of the hour.
- **No look-ahead** in five forms. As in the parent, only "never trades again" is taken from later rows.
- **The verdict:** each word by hand, its limits, the order, a missing figure stops it.

## Rebuild of October to December 2024 from raw files

**Every one of 23 columns equals the stored tables to the last bit:** 480 spot coins and 395 perpetuals, 2,208 hours; open, high, low, close, volume, taker volume, trades, half-spread, first five minutes of the quarters, standstills; for perpetuals also funding, open interest and both ratios. No coin too many, no jump beyond threefold in that span.
- *One finding on the way.* The stored half-spread has the floor of 0.5 bp, not a gap, where a coin with 5-minute bars had no estimate. Today's `costs.charged` leaves a gap (changed on 27 December, after the tables were cut). It concerns only coins that did not trade for a month, in no hour with a trade. The loader follows the stored tables.
- *The lock is tested:* a span beyond 2024 cannot be made without the entered read; a spy on every file access saw no name at or after the limit.
- *Made-up files of 2025:* spot stamps in microseconds give the same bars as perpetuals in milliseconds; a fivefold price after three hours of pause starts a new coin in both markets, without a pause it is booked; exactly threefold does not count; a pause is one whole hour; a coin that died in 2022 comes back as another piece.

## Readings: what the plan leaves and what is built

| Plan | Built |
|---|---|
| "More than a few" cases of free money below zero | more than five. A case is a booking that takes it below zero, or further below |
| Share of a new part after 40 halvings | below one billionth it counts as none |
| Money of a lost stake, "at the last mark before" | a position changed in the same hour: at the fill price of that hour |
| Stakes lost over all positions opened | opened since 1 January 2022, first week included |
| The dearer way: a part decided before a closing | is entered; only the one stake is lost |
| Holes: "traded before and trades again later" | of one piece of a contract. After more than five days of silence it is another piece, so no hole reaches further |
| Holes and the forecasts | the inputs of the forecasts are built on the tables without filled holes, as those of the first version were; the jump rule and the book use the filled ones. The run-up of 2024 stays as stored, also the hour of 28 October 2024 |
| Coins of the forecast file | the 468 of the old one, then every new one whose asset clears the floor on either market, by the function that trimmed the stored tables |
| Coins that get a half-spread | those that have one in the stored tables, and those the same function names on the joined bars |
| The comparison | by symbol and day; where a symbol has two pieces on a day, the later. "Its cause" for a day that differs is one word: close, funding, only ours, only theirs |
| Jumps held through | through which any form held the old coin; then every form runs once more with all of them booked. If the position then meets a further jump, that one is booked too |
| A repeat of the books | the word that counts is the worst of all runs, also of those before |

## For the head and the lead

- **New parts will be scaled down on many days.** The size uses the whole account, so costs and open gains have to come out of free money that is hardly there. On a made-up market: 492 of 1,089 days, though only 3% of the new money stayed out. A count of days alone would look alarming; the check prints both.
- **"Nothing borrowed" can break in the form of this test only when money is short and rankings turn.** On the made-up store: no case. On six random markets built for it 0 to 19 fills ended below zero, at worst by 28% of the equity (counted before the present definition of a case, which counts fewer). The check says so in words if it happens.

## The fits, proved on real tables (forecasts against forecasts, no outcome)

`v2_fits.py --prove`: 2024 is cut off from the stored tables and put behind them again as if it were new; then January 2024 chooses and fits, and forecasts all of 2024.

| | Result |
|---|---|
| Inputs of the last 17 days that both ways know | 851,316 values, **none different** |
| Ridge, choice and fit, 779,480 rows | 318,828 forecasts of 2024, **none different from the stored ones** |
| Trees, choice and fit | the same: **none different** |
| Five stored networks on the new inputs and bars | largest difference **0.00000009** |

So the way of the read gives what the first version had, for a whole year it had not touched. Fitting networks was run on made-up markets only (two seeds, one pass); a network cannot be repeated exactly in any case.

## The whole path, proved on a made-up store with made-up raw files to 31 January 2026

- **The first program:** stops when a planned file is missing on the disk; stops at the comparison when all closes are off by a tenth of a per cent, with no fit made; refuses a second start without a reason; broken off after the fits it goes on from the shelf; its hash stands in `trials.csv`; after that it does not run again.
- **Nothing of outcomes:** everything it says and every file it leaves is searched for "loss", "return", "spread", "Sharpe", "correlation", "setting", "penalty". The chosen settings lie in the fit files without their loss.
- **The second program:** all four words reached; ten forms; a position held through a jump to five times the price after three hours, and the forms once more with it booked; a hole of 25 contracts filled; 20 rows in both registers; no second start in silence; a mended repeat keeps the worse word.
- **Refusals:** without the entered read (eight doors tried one by one), with another forecast file, with none.
- **Her signals** at six hours come from a panel of my own, equal to the one of `crypto_panel.py` in every value (three hours tested on made-up tables).

## What the reader types

Before: the plan is frozen, `--check` is done, the reader's own rebuild of steps 6 to 12 agrees, the head's order is written down. Nothing in the folder is changed. `$P` and `$R` as above.

| | Command | What he sees | If it stops |
|---|---|---|---|
| 1 | `$P scripts/research/center/models/week_rank_v2/v2_run.py --enter-read "<name>" --order "<file and date of the head's order>"` | one line: the read is entered. Then he commits `locked_reads.csv` | "is not frozen", "differ from the frozen commit", "must be somebody who did not build": report, enter nothing by hand |
| 2 | `$R/v2_run.py --read forecasts` | 23 columns rebuilt, 0 cells differ; coins, holes, jumps in numbers; share of coin-days equal to the panel; coins of the new file; inputs that both ways know; one line for each fit with rows and seconds; at the end decisions, rows, coins, hash | **"STOP"** (rebuild, stamps, agreement below 99.9%): he stops too, sends the head the line and `panel_differences.csv` from the store, repairs nothing. **"planned files are missing":** the head reads `missing.csv` and decides; on his word the same command with `--again "<his word>"` goes on without them. **Broke off** (sleep, power, memory): the same command with `--again "<what happened>"`; finished tables and fits are found again |
| 3 | commits `trials.csv` with the hash | | |
| 4 | `$R/v2_run.py --read books` | progress by form; then the words: first the line on the known signals if the rest book makes less than half; the verdict; each form with money, largest loss, years | **"not the one whose hash was entered"**: stop, report. **Broke off before a figure was shown:** again with `--again "<what happened>"`. **A fault found after figures were shown:** report first; only on the head's word `--again "<the fault>"`. The first files go to `run_1/`, the worse word counts |
| 5 | commits `results/ml_coin_week_rank_v2/read/`, `registry.csv`, `trials.csv` | | |

**Added by the lead after the skeptic's part 2 (29 December, before the freeze):**
- *Command 2 also stops* when the new tables are worse than the plan allows (six counts by half-year, `quality.json`), before any fit. On the years to 2024 all counts pass: at most 0.12% of opens far from the last close, 0.08% of days on which perpetual and spot part, 1.8% of days without funding.
- *After a mend and a new freeze* command 2 sets the folder of the old code aside by itself (`read_set_aside_1`) and begins anew.
- *Before command 1* the head's order must say that the second person's check agrees. After it not a letter of the plan changes.
- *"REPORT TO THE HEAD before the books"* appears if inputs of the last days of 2024 differ between the old and the new way: he stops after command 3 and reports.
- *Mended:* the rank correlation by quarter read the wrong coins as soon as a perpetual is not in the forecast file. In the tables to 2024 none is missing, so no earlier test could see it.
- *Earlier words* are taken from result files and from `trials.csv`, before the present rows are written. 99 tests, under six minutes.

The files: `result.json` and `forms.csv` in the result folder, daily series in the store, `nl_results/center/ml_coin_week_rank_v2/read/series/`. In the store also `holes.csv`, `jumps.json` and `panel_differences.csv`, which name coins and days and stay out of the repository.

## What the read needs

| | |
|---|---|
| Time | first program about 2 to 2.5 hours (**estimate**: tables 10 to 15 minutes, inputs 6, fits 1.5 to 2 hours scaled by rows from the first version), second about 10 minutes |
| Memory | **3.9 GB at most, measured** on the stored tables to 2024, which are the largest step; the rest is estimated below that |
| Disk | about 3 GB at the peak: new hours 1.0, forecasts and fits under 0.1, scratch for the network's bars 1.4, deleted at the end. It refuses to start with less than 34 GB free |

## Limits of the proof

- No file of 2025 or later was opened. What real files of 2025 hold that made-up ones do not (new kinds of contracts, odd stamps, renamed coins) shows at the comparison with the panel, before any fit.
- The real panel of `coin_neutral` holds days of 2025 and 2026 and was not opened; the comparison ran against a made-up one of the same form.
- A program that dies between its last figure and its rows leaves the row "read, books started" and nothing else.
