# momentum-r04, quant: the program of the gate `mo_semis_close` (30 December 2026)

**State: built and tested blind. The real run has not been made.** No mean, sign, slope or t of a return after 15:40 was computed without random day signs. Nothing filed or dated in 2022 or later was opened.
Next: the skeptic reads the program, the lead decides the open points below, then one command.

## Built
- `scripts/research/center/momentum/r04_gate_run.py`: case table, four conditions, 14 described lines, modes `--blind`, `--real`, `--hashes`.
- `tests/test_mo_semis_close.py`: 22 tests on made-up data, no store needed, 7 seconds.
- `--real` stops before any figure unless the release file holds both sums, no result file exists, and the table has the plan's counts (148 days, 82 and 66, 37 in the spring, 39 and 33 members, 4,101 cases, 71 software days). It leaves a mark before it computes, so a crash also ends the one run.
- 20 rows go to `trials.csv`: 6 figures of the pass rule, 14 described lines.

## Tests
| Asked | Result |
|---|---|
| push in proportion to the order | found exactly without noise, on average with noise |
| sector drift; drift growing with the move; shares that always lag; lag growing with move x thinness | slope zero |
| slope and error | equal to a textbook regression with errors by day |
| size of the errors, made-up noise shared within a day | in the allowed band around 5 in 100 |
| filed reports, day of filing, split | used from the day after; carried across a 15 for 1 split |
| look-ahead | later days changed, or the same day after 15:40: signal columns unchanged |
| matched shares | right row with both tables shuffled |
| pass rule | closes for each of 9 single failures, also for a missing figure |
| blind mode | all returns of a day turn together, nothing else changes |
| real path on made-up data | runs once, writes files and rows, refuses the second time |

## Blind, on the real table
- **The same table as the lead's:** 4,101 rows, no difference in any column.
- 200 seeds: conditions met in 1.0, 8.5, 53.0 and 17.5 of 100, **gate open in 0**. With 1,000 other seeds open in 0.1.
- Slope's t over 200 seeds: mean 0.04, sd 1.08, 5th and 95th percentile -1.63 and +2.02.

| Scatter, bp | Here | Lead |
|---|---|---|
| main figure | 2.14 | 2.1 |
| matched difference | 2.96 | 3.0 |
| size slope | 2.38 (20,000 draws); as the program estimates it 2.3 | 2.4 |

No gap to explain. Effects planted on the real table under random signs, gate open of 100 (1,000 draws; lead's figure in brackets): order 3.5 bp 8 (10), 5 bp 30 (32), 7 bp 74 (75), 10 bp 99 (99); drift 7 bp 5 (5); thin half 3 more 7 (6); lag with move and thinness 5 (5).

**The slope's test is a little too easy.** Under pure chance its t passes 1.65 in 6.5 of 100, not 5 (20,000 draws); 1.79 would be the honest limit. A dozen days carry most of its scatter, the five largest 53%. With the other conditions the gate still opens by chance in about 0.

## Where the plan leaves a choice (please confirm or change before the run)
1. **"The slope without weights and without the last term taken out"**: read as two lines, each with one thing left out. It could mean one line with both left out.
2. **Rebuilt sizes, November and December 2021:** these flows stand in a report filed in 2022. Not opened; the last 11 event days carry the size of October 2021 by the fund's return.
3. **Numbers not in the settings file** stand in one block `PLAN` in the program: cut 0.99 and 20 calm days (the file has them as text, checked), five best days, software codes 7370 to 7374 and the least of 16 share lines (both from the count program), 4 January 2016 to 31 August 2019.
4. **2016 to 2019, wrong share under a label:** Under Armour's two classes are swapped for part of 2016, Fox for a day in 2019. I leave out a pool share whose last bar of the day before is over 5% from its official close: 42 rows of 62,318, 6 of them had been matched. Added by me, only for this described line. No member and no matched share of 2020 to 2021 is affected.
5. Each year, rises and falls show all three figures; the order keeps its mean over all days, so slopes compare. "Five best days" is the main figure only.
6. Software: plain difference of the two group means, no hedge.
7. Errors of the means with n - 1; the slope without a correction for few days, as in the rule program.

## Unsure of
- SOXX's last close is not corrected for its dividend; 3 of the 148 days are dividend days. The plan says "from its last close", so kept.
- 33 members have bars, 32 have a case.
- The earlier years: 145 days, 27 to 28 of 30 members a day, 28 with bars. Members are those of October 2019, so shares that had left the index by then are missing.
- Rebuilt sizes against the next report: 0.87 to 1.04 of the true ones (carried by price 0.41 to 1.31), before the miss is closed. They use later reports.
- In the pool one share moved over 20% between 15:41 and the close on a day of 2020 (seen without its sign; daily file and bars agree). It is matched to no member.
- The sums cover program and settings, not `quantdesk/minute_store.py` and `universes.py`. The result prints a sum over the case table with unsigned returns; it must read `8adff1a70abd3a11`, as in the blind runs.

## The real run (from the working folder)
Release file: any text file with both sums as separate words, for example the output of `--hashes`, saved on the lead's word.

    export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
    PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
    $PY scripts/research_center.py run -- $PY scripts/research/center/momentum/r04_gate_run.py --real --release <release file>

- program `bbfd462e35d932218b414c8a7698d7f5c5b8aa56c1619c485af0f1eff7534850`
- settings `94553d812fef2ae4ddd7057745affcae57289d7ec82d5b0b36a616d835b88a72`

Takes about one minute. Own checks: scratch folder `momentum/quant` (`check1.py` to `check3.py`).
