# events_flow-r11: the skeptic on the plan for 2022 to October 2026 (1 January 2027)

No price, page or file of the source for 2022 or later opened; `load` and `read` not called. Used: calendar, invented files, open years, bill rates, the noon rate's yearly swing, the ministry's list and monthly totals (read on its site today). Scripts: scratchpad `ef11/skeptic4`. Sizes in hundredths of a per cent.

**Verdict: stands with these limits.** Rule, lines and words are tight, and page and program agree on them. The freedom left is in the files: how the load ends, which files count, what follows a stop. Seven musts, all small.

## Musts, before the freeze

1. **A load that breaks off half way can be read as if it were complete.** (read, `r11_now.py` 135 to 146, 186 to 197) After a refusal at, say, May 2026 the files to April lie there; `files()` takes the four years and any one month, ends the period in April and says nothing. And a captcha or login page carries no form, so for a month of 2026 it counts as "not offered" (137 to 141). Section 7 and the request say that a refusal ends the read. *Settle:* `load` writes a closing note (complete, or first month not offered and what the page said) and `read` refuses without it; a page without any form is a refusal; no `load` once `started.txt` exists.
2. **2026 in another cut is not foreseen.** (read; that it will happen is suspected: the year is over, and the source gives finished years as one file) Then January is "not offered" and the read stops with "files are missing". *Settle now:* if the source has 2026 only as a whole year, that file is taken and cut after 31 October before any check; or the read ends with 2025. One of the two, in page and program.
3. **The price files are not tied down.** (read) They cannot be pinned beforehand, but `load` writes their SHA-256 and `read` never compares (191). The files of 2015 to 2021 and `fred.parquet` (clock, bills, P2 to P4) were pinned in the plan before; here they are neither checked nor printed. *Settle:* compare with `provenance.jsonl`; call `later.prices()` against the pinned list.
4. **After a stop "the head decides about the data alone".** (read, section 7) Decides what? Another clock, a wider limit, another source would all fit. The checks also stand in `r11_now.py`, which may be mended. *Settle:* a stop by a check is no fault to be mended; it ends this plan, and anything further needs a new one. Say that a wrong stop (one false jump at 9:54) is accepted.
5. **The clock check can miss months that are an hour off.** (computed, invented files) With June and July 2026 shifted by an hour, or the autumn week of 2024, the program still says "THE READ MAY GO ON", gap 0.0: the middle of a season hides them. 2026 comes in ten separate files. *Settle:* same limit of 2.0 by calendar month for the chosen clock. It would not stop good files: 2015 to 2021 the largest month is 0.81.
6. **The count of idle money still reads "to be settled by the freeze".** (read, section 5) Frozen like that it is open. That the head settles it before the freeze is fair: interest rates are known, no return of the rule is. *Settle:* one sentence in the past tense, who and when.
7. **The marked windows are 14, not 13.** (computed) 22 September, 21 and 25 October 2022; 30 April, 1, 2 May, 11, 12 July 2024; 30 April, 1, 7 May, 30, 31 July, 4 August 2026. The 13 are the official days. The 8 payment days are right.

## Shoulds

1. **"Decide in both directions" is not so.** Line c can only take STILL ALIVE away; it cannot give GONE. And the table lacks the case the page is about. Alive until January 2023 at 5.73, nothing since (computed, 6,000 draws): STILL ALIVE 6, WEAKER 40, GONE 54; half since: 44, 47, 9. Add both rows.
2. **The softer count: the reason is right, its size is missing.** (computed) By the harder count payment days must average about 8.0 for P5 and 10.7 for P3; the best seen is 7.05. "No result could pass" should read "none of the size ever seen". By the softer count P5 needs 2.9 and P3 at 2.6 cost 4.0, so a word at 3.0 will often not be Passed. Print "alive and P3": 81, 19, 6, 0.
3. P2 to P5 are left to the eye: `passed:` in the settings is used nowhere, and the promised sentence on bills is not printed. Print yes or no for each.
4. His program may break on the new files after ours has shown figures, and then "nothing is changed". Say what holds: our word, "not confirmed", P6 not met. Let him try it on the invented files first.
5. Cost: "measured" is true of the spread only (39 payment days, one month a year). The 0.70 is a broker's page read as a search summary. Interest over New York's close, left out in the page before, is not mentioned here; it should have helped the holder of dollars in these years.
6. Interventions: the list by day ends on 30 September 2026. For October the monthly releases (29 September to 26 November) say zero; add that. Leaving out days on which the state sold dollars most likely flatters a buyer of dollars (suspected); say so beside the figure.

## Checked and found sound

- **Words** (read, tests pass): every outcome gets exactly one; GONE first; same order on the page. Costs, money a year, both ratios, yardstick and gain beyond it are as described; proof equals the read of 2015 to 2021.
- **Calendar** (computed): 298 and 666 days, 230 since publication, smallest groups 7 and 15; equal to the ministry's to 23 December 2026. Official days equal the ministry's file.
- **Choice of clock** (read): by the noon rate alone, no return enters. In winter all three clocks are the same, so the seam at 1 January is harmless; a tie goes to the first named.
- **Gate** (read): freeze, row, equal files, start mark and second read each refuse.
- **Chances** (own program): three rows without the two mornings within 1 in 100. Swing share 0.36 to 0.55 in 2015 to 2021 against the 0.39 used: the column "a quarter larger" is the fairer one in some years.

**stands with these limits**
