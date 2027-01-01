# ef_gotobi_fix_now: the reader's own program

- Program: `scripts/research/center/events_flow/recheck_ef_gotobi_fix_now.py`
- SHA-256: `be3897e8f3670998fd627cb2cf21ce055300c3a5a39dc6847f423abd296084e1`
- Written down: 2027-01-01T13:22:27Z, before `load`.
- Written from sections 2, 3, 5, 6 and 7 of the plan and section 2 of `ef_gotobi_fix_later`. No program of the round was opened.
  Opened: `r11_now_test.py`, after the program had reproduced 2015 to 2021.
- Proof, 2015 to 2021: 427 payment days, extra 5.67 (error 1.45), payment days 5.73; lines, years, money, largest loss,
  ratios and the gain beyond the yardstick as in `results/ef_gotobi_fix_later/read.txt`.
- Calendar alone for 2022 to October 2026: 298 payment days, 666 other days, 14 marked windows, 8 of them payment days.
- Invented files (recipe of the test file, made by the reader's own script): the three clocks are found, the word is
  the expected one, one month an hour off stops, the period ends with August when September is missing.
- Added after the test file was seen: the hash check against the load's note and the end of a shortened period. The
  figures of 2015 to 2021 did not change.

Choices where the plan leaves room:

- A price is used if its bar ended at most five minutes before the hour asked.
- "Every Tuesday to Friday" means Japanese working days.
- A jump that turns back: the bar at 2:59 or 9:54 moves over 40 against the bar before and over 40 back in the next minute.
- A year of money = calendar months of the span / 12.
- Bill rate = the year's mean of DTB3, divided by 252 on each Monday to Friday; ratio over all Monday to Friday, times root 252.
- Gain beyond the yardstick = intercept of daily excess returns on the yardstick's, times 252 (the plan does not define it).
- Line c: groups of year and weekday from days from 1 February 2023 on only.
- P2 and P4 take the figures of 2000 to 2014 from the plan; that span is not recomputed.

## After the load (1 January 2027)

The load closed as complete. `r11_now.py read` ran once and ended with "STOP: no read" (`read.txt`, no return in it).
By the order the reader's program was **not run** on 2022 to October 2026; there is no `reader.txt`. The counts of days
without a reading in `read.txt` are therefore not confirmed by a second program.
