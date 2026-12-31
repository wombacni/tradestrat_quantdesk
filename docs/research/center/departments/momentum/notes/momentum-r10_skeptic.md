# momentum-r10: the skeptic on the plan and the program

31 December 2026, before the freeze. No return after an opening of 2022 or later was computed or seen. Marks: (C) computed, (R) read, (J) judged.

**Verdict: may be frozen after repairs 1 to 6.** None touches the rule. The rule, the selection and the price chain stand.

## Points, worst first

1. **The lock opens on files nobody released.** `git diff <commit> -- CODE` (`r10_lock.py`, `why_not`) says nothing about untracked files, and today all `r10_*` files are untracked. (C) In a copy of the repository with only the plan committed, frozen, released and entered, `why_not` returned "" although the released commit held neither the programs nor the settings, and again after `r10_read.py` was altered. `scripts/nl/bench`, which judges "frozen", is not in the list and could be altered too. *Repair:* every entry of CODE must exist in the released commit (`git cat-file -e`) and `git status --porcelain --untracked-files=all -- CODE` must be empty; add `scripts/nl/bench`; a test in a real small repository, not with a stubbed `git`.
2. **The lock hangs on the name of the window, not on the date.** `LIM` in `r10_build.py` is defined and never used. (C) On made-up data `bought("old")` and `crosses("old")` gave openings and closings of 2022 while the lock said no, as soon as the end of `old` was later. One changed line in the settings does that, and the settings are compared only when the lock is asked. *Repair:* `bought`, `crosses`, `_first_bar`, `prices` ask the lock whenever the end is at or after 2022-01-01; test it.
3. **A crash can leave the headline on the screen and nothing in the file.** `report` prints line by line, `later_result.json` gets the figures only after the last line. (C) On made-up prices it died at the exchange rows with the word already out. *Repair:* compute everything, write result and series, then print. Say in the plan that a start mark without figures is removed only by the head, in writing.
4. **The plan's odds do not fit its own expectation.** It expects "about 28 and 21", but the odds plant the same figure in both ways. (C) Same draws, 28 by cases and 21 by days: **CONFIRMED 42, NOT SHOWN 57, AGAINST 1**, not 57 / 42 / 1. At half of that (14 and 11): 16 / 67 / 16. So "NOT SHOWN is the likeliest word unless the effect is as large as it was" is wrong: it is likeliest even then. "About once in five" is about one in six. *Repair:* two rows and two sentences.
5. **The 8 bp for Nasdaq were measured on the wrong cases.** The 763 hold 249 with an official auction, which in the later years pay 0. (C) The 514 that need the stand-in lean 6.7 (2.1) and 6.8 (2.1), upper end 10.2: by the plan's own recipe **11, not 8**. Mean deduction 13.7 instead of 13.0. NYSE without its 4 official cases: 19.6, so 20 stands. *Repair:* 11, rehearsal and odds again.
6. **Lost cases are not reported.** (C) On made-up prices five cases without a price vanished without a word. The saved list, `earlier.json` and the store are under no sum. *Repair:* the read stops before any figure unless the rebuilt list has 2,981 cases on 859 days and the same sum over date and label as a sum written into the plan; it prints cases without a price; the earlier ratio must be 0.97.
7. **If the lean grew after 2021 the reader sees a profit that is not there,** and the plan does not say in which direction. (C) Lean as before: headline 3.9 bp too low; 1.5 times: 0.7 too good; twice: 5; three times: 14. *Repair:* say so in section 2 and in the sentence for CONFIRMED ("rests on stand-in prices for four cases in five"). Let the read show the bought opening against the official one on the 638 cases, deciding nothing; for the NYSE it is only a hint.
8. **One figure for all lists bends every cut.** (C) NYSE lean by list: 5 (S&P 500), 20 (S&P 400), 39 (S&P 600); Nasdaq 0, 7, 12. For the whole it holds: weighted to the later mix of list, depth and trading 15.0 and 8.7. The second line pays 13.4 and leans 7.0, what it leaves out pays 13.5 and leans 20.4: it is shown about 6 too low. *Repair:* one sentence there; no new deductions.
9. **P4 is no second condition as printed.** Ahead of T-bills in both spans is the same test as P2 above zero. A17 grants T-bills as yardstick to "a book with as much long as short"; this one is only short. Against SPY the earlier years pass narrowly (0.97 against 0.92, own beta -0.06); at stand-in prices 0.82 would not. *Repair:* print P4 against SPY too (gain beyond beta above zero, ratio not below SPY's); the head fixes before the read which one counts. (R, J)
10. **"The lock is in the program" claims too much.** The saved list holds the 9:27 price and, a row later, that day's close; anybody can divide them without the lock. The signal needs both. *Repair:* say that the lock guards these programs, not the store. (R)

## Attacks that failed

- **Looking ahead by company number:** with rows before the day only, 10 of 7,129 heavy falls of 2022 to 2026 get another number, one case of 2,981 is lost, none is won; 2017 to 2021: 9 and two. Results must stand under the number that very morning. (C)
- **Signal, lists, thirds, usual day:** all shifted by a day; bars end by 9:27; amended filings out. (R)
- **Like shares:** their lean on case days is 0.01 and 0.03, S&P 600 -0.03, wildest third 0.08. At least 98 like shares for every case. (C)
- **Splits after 2021:** no case on a day on which the split factor changes; every bought and official line meets our raw close of the day before. A split would not touch the gain, both prices are of one day. (C)
- **Holes:** no case without a daily close, 183 of 1.64 million like shares; no official opening or closing missing on the 638; corporate actions run through 2026. (C)
- **The thin calendar of late 2026:** it stops in early October; 8-K filings keep their usual number to December and carry 736 of the 740 cases of 2026. (C)
- **Saved tables of rounds 8 and 10:** no opening of 2022 or later in any of them. Wrong commit, HEAD, no word, altered tracked file: refused (C). A second read is refused while the result file stands (R).
- **The account as a road to AGAINST:** fair, for losing money is no ground for a depot. It adds 20 points at a true zero, 13 at 10 bp, 1 at 28. (C)
- **The strict ratio:** right for an account that earns nothing on cash, and the harder reading. (R, J)

## Not checked

Whether the lean of 2022 and later is the old one; the exchange a share had on its day; loans and fills; whether the bought opening is always a real trade; the full path `prices("later")` on real prices; web sources.

**The plan stands with these limits: repairs 1 to 6 before the freeze, 7 to 10 in words.**
