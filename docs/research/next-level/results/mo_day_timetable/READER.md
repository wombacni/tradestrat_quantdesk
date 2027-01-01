# mo_day_timetable: the reader's program, written down before the read

- Program: `scripts/research/center/momentum/recheck_mo_day_timetable.py`
- SHA-256: `b309fd9c1303fb4c0ee6b84e6467fad0f13aee66cae1cbc53ce8b537a3f9078b`
- Time: 2027-01-01T20:50:48Z
- Written from sections 2, 3 and 5 of the plan and the settings. No `r12_*.py` and no output of the round's programs was opened before the program's learning-year figures were saved. After that `r12_test.py`, `r12_bars.py`, `five_minutes` of `r12_lab.py` and `momentum-r12_proof.txt` were read to explain the differences; afterwards the program was only reformatted (same learning output).
- Choices where the plan is open: in the head of the program.

## Learning years, against section 1 of the plan

| | plan | round's program (proof) | reader |
|---|---|---|---|
| a year after middle cost | 9.6% | 9.57% | 9.535% |
| at the dearer cost | 8.4% | 8.36% | 8.32% |
| at double cost | 0.4% | 0.41% | 0.37% |
| ratio above bills | 0.71 | 0.71 | 0.709 |
| largest loss | 13.3% | 13.27% | 13.27% |
| made-up timetables beaten | | 100% | 100% |

Differences, each traced:
1. The round's program lays five-minute marks only between the first and the last bar of each year's file, so a mark after the last bar of the year is lost although the price is minutes old (Euro Stoxx 17:30 on 30 December 2011; Brent 14:30 on 31 December 2018, no trade there). The plan's rule gives a price. Without that one Euro Stoxx trade the reader gives 9.573%, 8.356%, 0.408%, 0.712: the round's figures.
2. Made-up timetables: the round draws euro and franc together and drops starts with few trades (Australia 11:00 and 17:00, Euro Stoxx 08:00); the reader draws each leg alone and enters no position over 16:45 to 19:00 New York. Start by start the two agree. Middle and 95th: round -8.31 and -1.74, reader -8.18 and -2.02.
3. The plan says 1,566 days; both programs count 1,565 weekdays.
4. "Furthest" in check 5 is the gap of daily changes in the round's program and the gap in level in the reader's. Both pass.
5. Both find Australia without prices on more than a tenth of the days in 2011 (19.6%) and also in 2013 (10.3%); the plan names 2011 only.
