# ef_gotobi_fix_later: the reader's own program

Reader: an rc-checker without a part in events_flow-r11. Order of the head of research, 1 January 2027.

- Program: `scripts/research/center/events_flow/recheck_ef_gotobi_fix_later.py`
- SHA-256: `fa46374001c7c160defa1b9bec86112006e8ca9fd2fe4f16eb70ab2c9ee6ce9b`
- Written down: 2027-01-01T12:52:10Z, before ours was run and before r11_later.py, r11_look.py, r11_cases.py, r11_bars.py
  or check_r11.py were opened.

## Tried on June 2000 to 2014 only

| | Section 1 of the plan | Reader's program |
|---|---|---|
| payment days | 849 | 849 |
| other days | 1,950 | 1,950 |
| extra (error) | 5.50 (1.33) | 5.4963 (1.3267) |
| payment days' mean | 7.05 | 7.0485 |

Money, losses and ratios of section 6 for 2000 to 2014 also come out as written (3.6% a year, loss 3.3%,
4.3% inside the night, ratios 0.80, 1.62, 0.54, 1.36; yardstick 3.5%, 16.3%, 0.41).

Differences met on the proof and how they were settled, before any later year:

- Yardstick "every Tuesday to Friday": counting Japanese holidays too gave 3.23% a year, 16.85% and 0.34;
  working days only gives 3.48%, 16.32% and 0.41. The page's figures are the working days; taken.
- "At most five minutes old": counted to the bar's end (849 payment days, extra 5.4963). Counted to the
  bar's start it gives 848 and 5.4850.
- Bills: DTB3 gives the page's 0.80; DGS3MO would give 0.78.

Own calendar from the law against the ministry's days 2000 to 2021 (dates only): no day differs.
Price files of 2000 to 2014 match the fingerprints of provenance.jsonl, those of 2015 to 2021 the ones
pinned in the settings. Three proof days checked by hand against the raw lines.

The program refuses any year above 2014 without `--open-locked-years` (tried: refused).

## After the read (1 January 2027)

1. With the hash written, `r11_later.py` was opened and rehearsed with `proof` (2000 to 2014): same figures
   as the reader's program, same 849 days, daily series equal.
2. `r11_later.py read` ran once: [`read.txt`](read.txt).
3. The reader's program, unchanged (same SHA-256), `--first 2015 --last 2021 --open-locked-years`:
   [`reader.txt`](reader.txt).
4. Both words: **held on the later years**. Lines a, b, c hold in both. 427 trades on the same days; daily
   series equal (correlation 1.0, largest daily gap 0).
5. The only gap in a figure: the ratio above bills counts 1,827 weekdays here and 1,824 in ours (first to
   last Japanese working day): 1.116 against 1.117.
6. Checked against the raw lines: 24 June 2016 (entry, exit, lowest bid), 10 March 2020, 5 January 2021.
