# Journal of `momentum`

## Resume here

**Saved 29 December 2026, 19:12, for ANOTHER SESSION. Stage `testing` of `best_stock_d1` (FROZEN, plan 4d9c89a79cb0, commit 9134ee0812; P5 judged by January 1999 to May 2001 alone). `mo_small_leaders` rejected at the count. No member goes on; all agents of the old session are out of reach, start new ones.**

**PATH C AND C CUT WERE NOT RUN on real prices, in no form.** Nobody knows a return of the rule on the new data. They stay closed until the head has read and committed the code and given his word.

| File of the rerun | State |
|---|---|
| `config/research/best_stock_d1.yaml` | written, in the save commit 3a300452, **which is no release of path C** |
| `scripts/research/best_stock/rerun_d1.py` (`check 1` to `7`, `old`, `new --released <commit>`) | written, in the save commit 3a300452, **which is no release of path C**. Read by the lead to about line 385 (loaders, C cut, figures, words, conditions): no fault found. **Not yet read:** register, reports, the refusal of `new`, checks |
| `tests/test_best_stock_d1.py` | **does NOT exist**, to be written; the refusal of `new` was never tried |
| `notes/momentum-r03_rerun.md` | complete to this point, with the readings chosen and two checks that failed first and why (check 1: an extra demand of the quant's own, 1.7e-9 against 1e-9, was taken out; the head should look at it) |
| Logs, `old.json`, `rows.csv` (24 rows, for the head to enter in `registry.csv`) | `data/store/nl_results/best_stock_d1/logs/`, daily series of B beside it |

**The seven checks, all PASSED:** (1) loader against B's code on one made-up market: gap 3e-16, 99 planted endings of -55% booked in full. (2) 54 known payments and 1 missing among 849 picks, gap 0. (3) 1,000 markets without order: d +0.04 point on average, -1.0 or lower in 40 of 100 (table 41), "flattered" 2.9 (table 2). (4) 400 markets with a planted loss: "flattered" in 67 of 100 (needed 60).
(5) destroyed days change no choice: 0 of 283 month ends on the panel. (6) 849 of 849 picks, hash, first days. (7) whole path on made-up prices; the figures in its log mean nothing. 127 register rows in all, limit 130. **After the checks the script was changed once more** (the reader now stops at a day after 2021), so the checks are to be run again on the final code; each takes under a minute.

**B repeats A exactly:** 5,179 of 5,179 days alike with the saved record. Record form, 5 bp:

| | B | B mended | SPY |
|---|---|---|---|
| June 2001 to 2014, a year; Sharpe ratio; largest loss | 12.16%; 0.473; -71.5% | **12.99%**; 0.497; -71.5% | 5.66%; 0.301; -55.2% |
| June 2001 to 2021 | 14.77%; 0.560; -71.5% | 15.33%; 0.577; -71.5% | 8.70%; 0.464; -55.2% |

So d of the plan is C less 12.99% (not less the printed 12.2%). The mended days are worth 0.83 point, not the "about 1.0" of the plan, which came from the depot form (1.04). The plan's text stays.

**Next, exactly:**
1. New `rc-quant`: finish the test file (loader, text keys, planted ending, refusal of `new`, edges of the words, first days), run the tests, ruff and the seven checks and `old` once more on the final code, complete the note.
2. New lead reads the rest of the script and reports to the head: checks, B against A, files. **STOP there.**
3. The head reads, commits, freezes the code commit and gives his word. Only then `new --released <commit>`, once.
4. `rc-checker` recomputes from the plan with own code, `rc-skeptic` attacks the result; then result page, entry, `passed.yaml` by the head.

**Third start, 29 December 2026 (night): stage `scouting` finished, handed in.** Nothing runs, no return computed. Checker: repaired panel agrees on every row (so it is released by the head's word). Draft plan `next-level/prereg/best_stock_d1.md` written, attacked (`notes/momentum-r03_skeptic_plan.md`), repaired, front matter valid. Card `ideas/mo_small_leaders.yaml` with the advice not to test. Round page complete.
**Next, exactly:** the head decides P5 (lead proposes (b), the 29 new months alone), freezes the plan and pushes; then rc-quant writes `config/research/best_stock_d1.yaml` and `scripts/research/best_stock/rerun_d1.py`, runs the seven checks of section 7, then B and B mended against A, report to the lead, then C once; rc-skeptic on the result, rc-checker recomputes from the text. Everything below is the state of the second save and history.

**Saved a second time on 29 December 2026: the laptop is switched off again. Nothing runs, no member is active, no return of any rule was computed. Files since commit 407f7c35 are not committed (the head does that).**

### The head's order for `momentum-r03`, stage `scouting` (copied, the conversation may be gone)

The owner bought data for exactly this and wants a strategy with a high return. Paths, for the lead and in full to every member: working folder `/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/vigilant-lichterman-aab310`; Python `/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`; `QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`; scratch: the session's folder, subfolder `momentum-r03`.
Read first: `next-level/data/sharadar.md`, `us_panel.md`; `results/best_stock/RESULT.md` with its plan; `mo_narrow_or_wide` and the pages of r01 and r02 with the feedback; `lines/high_return/search/areas/smid_weekly.md` (SW14); PROTOCOL.md A17 (and A16 for reruns); lessons 1 to 58.

**Licence, binding for everybody:** programs print statistics only. No table of prices, no history of a security, no bulk file goes into a context, a note, git or the site. A single company may be named with a return where a check needs it. Everything derived day by day stays in `ext/sharadar/`.

**Part 1, the panel** (rc-data builds, rc-checker recounts from the text with own code). `ext/sharadar/panel/`, US common shares, 1998-01 to 2021-12 for now: one line a company (permaticker; share class by a written rule), total return, price as traded, dollars traded, member of the S&P 500 on the day, kind of ending and what it paid. Endings booked by their reason from `actions` (cash or shares as paid; bankruptcy and regulatory delisting as a loss on the cautious side, `by_reason_v1` as the model, all assumptions in one table). Days that double or halve and come back, and rises above 300%: marked, no signal and no fill on them. Volume zero means no fill. Tests: no look-ahead in membership and class; French's equal-weighted averages again with endings booked: does the gap of +0.1 to +0.3 points a month in 1998 to 2015 close? Also the S&P 500 members weighted equally against a published equal-weight figure. Of 2022 on nothing is loaded into the panel yet.

**Part 2, best three on better data** (standing rule: rerun of a frozen rule, no new choice). The half-year form exactly as it runs in the depot and stands in `config/passed.yaml` (best three of the past half year, held half a year, all starting months), S&P 500 members with all vanished ones, from 1999 to 2015, where the old test had about half to four fifths of the members, and to 2021 as a comparison with the known figure. Write the note of the rerun first (what is rerun, on what, which figures are shown, what would change the word Passed: P1 to P6), have rc-skeptic read it, and **SEND IT TO THE HEAD BEFORE A RETURN IS COMPUTED.** His guess: the old 12.2% a year for 2001 to 2014 was flattered; a clean answer in either direction is wanted. The depot itself is the owner's and is not touched.

**Part 3, one card for new ground, count only:** strong momentum in companies below the S&P 500, held in few names, fully paid. Reason: published momentum is larger in smaller companies, professionals are kept out by size, the owner can hold small stakes. Against it: r02 found mid-sized winners undecidable to 2021; SW14 c gave +3.2 points in 2017 to 2021 from one year; momentum broke down in 2009; published figures are before costs and rest on the smallest shares; the short side is out.
Write down: the size class by dollars traded known on the day (above about 2 million dollars a day at the prices of the time, below the large ones), number of names, holding time, ranking window: ONE form chosen for a reason from published work, not a grid; the average of sensible windows beside it if need be. Costs by size and period; the years to 2002 need their own cost. Count cases and give the chance in 100 to see the lead at the published size and at half of it, against an equal-weighted index of the same class and against the S&P 500 in money. How 1999 to 2015 would be split between a part that may stop and a part that decides, and what 2016 to 2021 and the closed years from 2022 can still say. Published portfolios of these years (French, momentum by size) are known: say what is therefore not blind.
**No return of any rule, no mean of a ranking, before the head's word.**

Team: rc-data, rc-checker, rc-quant for counts, rc-skeptic for the note of part 2, at most one rc-scout (robots.txt and terms by one member first). Heavy computations through `research_center.py run --`; at least 30 GB stay free. Commit nothing. The turn ends with a report: the panel's checks, the note of part 2 ready for the head's yes, the card of part 3 with its numbers and odds.

### Done

| What | Where | State |
|---|---|---|
| Specification, assumptions | `notes/momentum-r03_panel_spec.md`, `config/research/sharadar_panel.yaml` (block `units` new) | complete |
| **Panel** `ext/sharadar/panel/` | 25 year files, `lines` (with `unit`), `ends`, `checks.json`, `meta.json` (38930961ddc7) | **new and whole**: all four repairs in, swapped in one go, rows of every year equal the count in `meta.json` |
| Code and test | `scripts/research/sharadar/panel.py`, `panel_check.py`, `panel_rsp.py`, `panel_volume.py`, `tests/test_sharadar_panel.py` | 9 tests green, ruff clean |
| Notes on the panel | `notes/momentum-r03_panel.md`, `notes/momentum-r03_panel_check.md` | builder's complete; checker's is on the panel BEFORE the repairs |
| Access, costs, size | `notes/momentum-r03_access.md`, `notes/momentum-r03_costs_and_size.md` | complete |
| Counts for part 2 | `notes/momentum-r03_count_rerun.md`, `scripts/research/center/momentum/r03_count_rerun.py` | complete, but run on the panel before the repairs (4cf283364088): repeat once, 15 seconds |
| Counts for part 3 | `notes/momentum-r03_count.md`, `r03_count.py`, `r03_wide.py`, `config/research/mo_small_leaders_count.yaml` | complete, on the repaired panel; **not yet read against by the lead** |
| Round page | `rounds/momentum-r03.md` | **half written**: feedback section and pointers only |

**Part 1.** French at S3 passes (-0.09, -0.01, -0.06 points a month). **RSP misses the limit: 0.994 against 0.995; the limit stays. Missed because of the yardstick:** the fund's closing price bounces and is undone the next day (lag-1 autocorrelation of the difference -0.45; correlation over 21 days 0.9998; without the bounce 0.9995). The same equal weight from the desk's other prices agrees with the panel at 0.99993 and misses against RSP too (0.9925); SPY itself reaches only 0.992 against its own total-return index. Fee, calendar of index changes and rebalancing day move it by 0.0002 at most.
**Whether the panel is released is the head's decision.** Exchange moves after 2021 (names and dates) are confirmed by him.
Known limits: `unit` finds the 668 units, takes at least one other unit with them and misses about 8. Nasdaq's double-counted volume: the files do not settle whether Sharadar adjusted it (a step only in 2001, inside the Nasdaq collapse; lines that moved to the NYSE speak against a large extra count). The class of part 3 to 2003 hangs on this: with the divisor 120 to 230 names a month fall out.

**Part 2, counts.** The old source ranked 48 to 55% of the members in 2000 to 2005, 85% in 2015, 99% from 2019; the panel nearly all. Same picks: 298 of 558 to 2015, 209 of 216 after. 262 of 267 new picks had no price in the old source, none differs by membership. No mark and no day without volume at any new pick; 55 picks end while held, all takeovers.

**Part 3, counts** (form: outside the S&P 500, from 2 million dollars a day and below the members' median, top tenth by 6 months without its most volatile third, 5 names a month, six parts, held 6 months). **Not decidable:** 16 points a year needed against the class and 20 against SPY over 1999 to 2021 (80 of 100); chance to see the lead 24 in 100 at the size of 1980 to 1998 (6.9 points), 11 at half; 9 at the size of these years (2.8), 6 at half; no lead at all shows in 5. Splitting makes it worse (at most 13.5 in 100 pass both parts). 2022 on would need 29 points a year.

### What was running

Nothing. All members have handed in. No return of any rule was computed.

### Next step, exactly

1. Repeat `r03_count_rerun.py` on the repaired panel; `rc-checker` compares the repaired panel on what the repairs touch (`primary`, `ends`, S3).
2. **Lead writes the note of part 2 as a draft plan `docs/research/next-level/prereg/best_stock_d1.md`: NOT BEGUN, no file exists.** A16 asks for a frozen file; model `reruns_wave1.md`, front matter by `scripts/nl/bench/prereg.py` (with `side_reads`). Thoughts, not decisions: two forms, the record's (`mean_book`, mean of six starts; 12.2% and P2 to P4 come from it) and the depot's (six parts left alone; 15.1% June 2001 to 2021 in r01); the record's form decides. Path A the old figure, B the old code on the old data today (also with the seven days mended), C the panel's prices and members, and C cut to the names B could price (separates missing companies from other source). C less B on the same days, bootstrap of whole months; words fixed beforehand (flattered, not flattered, not separable from chance). 5 bp a side as frozen, double, and the period's cost beside it before 2001. Table of all first years; 1999 to May 2001 shown apart. A share that leaves the exchange or ends: written rule needed (first price over the counter; `ends.parquet`). The open points of the frozen rule stand in the count note. For P5 the head decides BEFORE the figures whether 1999 to 2015 is one further set or the new years alone. 2022 on is not touched.
3. `rc-skeptic` attacks it, lead repairs, **then to the head at once; no return before his yes. Do not wait for part 3.**
4. Lead checks the count of part 3 (error, mapping of the published size, cost), writes the card `ideas/mo_<id>.yaml` with the odds above and, as it stands, the advice not to test; finishes the round page; reports.

**Word of the head, 29 December 2026, second save:** the panel is RELEASED for part 2 once the checker has compared the repaired state. The miss against RSP stays on record as missed; the reason is the fund's closing price, shown by two independent figures (0.99993 against the desk's other prices, 0.9998 over 21 days). Part 3: read the count against, then the card with your advice; at 9 to 24 chances in 100 I expect "not decidable" and no plan.

## Log

Newest first: date and time, who, what was done, where the files are, what comes next.

- 2026-12-29 19:12, lead of r03: SAVE for another session. Rerun: code written, seven checks passed, B repeats A exactly; C not run; test file and note open.
- 2026-12-29 night, lead of r03: panel compared again (agrees), plan of the rerun drafted, attacked and repaired, card and round page written; handed in.
- 2026-12-29, quant (momentum-r03): `r03_count_rerun.py` repeated on the repaired panel, no figure moved; section 5 added to `notes/momentum-r03_count_rerun.md` (errors of C less B from the half years before each month end: 4.2 to 5.3 points a year for June 2001 to 2014). No later return of a pick computed.
- 2026-12-29 night, lead of r03: SAVE (laptop off again). RSP cause found (the yardstick), four repairs in, counts for parts 2 and 3 in; plan of part 2 not begun.
- 2026-12-29 evening, quant (momentum-r03): SAVE obeyed, stopped after a finished run. Counts written: `notes/momentum-r03_count_rerun.md` (best three, old against new) and `notes/momentum-r03_count.md` (strong momentum below the S&P 500: 9 chances in 100 at the size of these years, 24 at the size of 1980 to 1998, 1999-2021, after cost, over the class). No return of a rule, no mean seen. Open: one repeat of `r03_count_rerun.py` on the repaired panel (15 seconds); whether Sharadar's Nasdaq volume is already adjusted.
- 2026-12-29, data (r03): panel steps 1 and 2 finished and swapped in (ext/sharadar/panel), 9 tests green, note notes/momentum-r03_panel.md updated; RSP miss is the fund's closing print, not the panel. Stopped on SAVE; nothing of this left running, nothing committed.
- 2026-12-29 evening, lead of r03: SAVE (laptop off). Panel built and recounted (agrees), costs and access notes in; note of part 2 and count of part 3 not begun.
- 2026-12-29 17:01, checker (momentum-r03): panel recounted, agrees (all rows; French identical once three readings are named). SAVE from the beat, stopped. See notes/momentum-r03_panel_check.md: fix the distress/deal_pattern order, filter SPAC units, reword the exch look-ahead pass.
- 2026-12-29 evening, lead of r03: record read, structure of the bought files counted, specification and round page written, builder and scout started.
- 2026-12-29 night, lead of r02: count, two scouts, five cards, page; handed in with the advice to close.
- 2026-12-29 night, lead of r02: round opened, handbook, record and store read, counting begins.
- 2026-12-28 night, lead: real run read, skeptic and checker started.
- 2026-12-28 night, lead: result review answered: tables of all first years, headline, entry (`low_power`) and proposals corrected.
- 2026-12-28 night, lead: skeptic (stands with limits) and checker (agrees) read, country index repeated, results, entry and proposals written, handed in.
- 2026-12-28 night, lead: real run read, skeptic and checker started.
- 2026-12-28 night, lead: quant's checks read, second set of changes, real run released.
- 2026-12-28 night, lead: plan accepted by the head, additions written, quant started with the checks.
- 2026-12-28 night, lead: skeptic returned 14 points, plan repaired, sent to the head.
- 2026-12-28 night, lead: gate 1 answered; card rewritten, settings and plan written, skeptic briefed.
- 2026-12-28 evening, lead: scouts read, sources checked, power computed, five cards and the round page written.
- 2026-12-28 evening, lead: round opened, scouts briefed.
