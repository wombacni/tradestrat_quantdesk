# Journal of `momentum`

## Resume here

**Saved 29 December 2026, evening: the laptop is switched off. Nothing runs, no member is active, no return of any rule was computed. Nothing is committed (the head does that).** The scratch folder may be gone; nothing below depends on it.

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
| Specification and all assumptions | `notes/momentum-r03_panel_spec.md`, `config/research/sharadar_panel.yaml` | written before the build |
| Panel, 1998 to 2021 | `ext/sharadar/panel/` (`days/<year>.parquet`, `lines`, `ends`, `checks.json`, `meta.json`) | built; the four small repairs below are open |
| Code, test | `scripts/research/sharadar/panel.py` (`load(columns, start, end)`), `panel_check.py`, `tests/test_sharadar_panel.py` | green, ruff clean |
| Builder's note | `notes/momentum-r03_panel.md` | complete |
| Recount with own code | `notes/momentum-r03_panel_check.md`, `scripts/research/sharadar/recheck_panel.py` | complete: **agrees**, all 32,352,752 rows equal |
| Access list, costs, momentum by size | `notes/momentum-r03_access.md`, `notes/momentum-r03_costs_and_size.md` | complete |
| Round page | `rounds/momentum-r03.md` | **only begun** (feedback section, pointer to the specification) |

**Part 1 in figures.** French at S3 passes: mean gap a month -0.09, -0.01, -0.06 points in 1998-2002, 2003-08, 2009-15 (limit 0.10; before +0.23, +0.30, +0.11). Booking the endings alone (S1) does it only in the first and third span (+0.07, +0.22, +0.03); what closes 2003 to 2008 is taking a share out when it leaves the exchange (S2). S&P 500 lists: 96 of 96 exact. Equal weight of the 500 against RSP: gap +0.17 points a year (checker +0.30 with another reading of index changes), passes; **daily correlation 0.994 fails the limit of 0.995 fixed beforehand** (weekly 0.998); say so, do not move the limit.

**Choices made for the panel, and why.** Company = CIK, class = the most traded over the last 63 sessions, decided at month ends (known on the day). Exchange of the day walked back from today's through all moves, also those dated after 2021: names and dates only, no price; the wrong reading fails French in 2009-15. **The head should confirm this one exception to "nothing of 2022 on".** `spike` is known one session late, so a signal on day t uses only `jump`, `huge`, `no_volume`, `otc` of t. Endings: paid as on file (within 30% of the last close, else 0), bankruptcy and regulatory -55% after the last price, voluntary -30%, strict table and "last price" beside it. A rule should sell at the first over-the-counter close after a share leaves the exchange; `ends.parquet` books only the end of the price series.

**Open repairs of the panel** (small, by rc-data, then the checker's comparison once more):
1. 668 units of blank-cheque companies (symbol ending in U, "Secondary Class") count as common shares, 13,516 `primary` rows in 2021: add a flag `unit` to `lines.parquet`, keep them out of every rule.
2. `distress` is tested before `deal_pattern`, against the specification: 9 endings are booked at -55% instead of 0. Mend the code, not the specification.
3. The last data day is treated as a month end: `primary` can differ on that day in a cut file (4 rows). Live use would differ.
4. The note calls look-ahead in `exch` and `mark` "passed"; it is not testable (the cut build is given the exchange of that day). Correct the words. Also: exits to the counter are booked in the month of departure, not of the first OTC close (0.001 points).

**For part 3, from the scout.** Nasdaq volume was counted double: divide by 2.0 before 1 February 2001, 1.8 to the end of 2001, 1.6 in 2002 and 2003, 1.0 from 2004 (Ritter, read in full), before any ranking by dollars; first check whether Sharadar's volume is already adjusted. Half spread a side, **all cells the scout's interpolation, no table by size was found** (largest 1,000 / ranks 1,000 to 2,500 / rest): 0.40, 0.70, 1.70% to March 2001; 0.18, 0.35, 1.00 to 2005; 0.08, 0.15, 0.60 to 2015; 0.07, 0.12, 0.50 to 2021. No source on the top few names among small companies, none on the long side by size after 2000.

### Next step, exactly

1. rc-data mends the four points above.
2. Lead writes the note of part 2 as a draft plan `docs/research/next-level/prereg/best_stock_d1.md` (A16 asks for a frozen file; model: `reruns_wave1.md`). **Not begun, no file exists.** Thoughts so far, not decisions: two forms, the record's (`mean_book`, mean of the six starts; the figures 12.2% and P2 to P4 come from it) and the depot's (six parts left alone; 15.1% for June 2001 to 2021 in r01), the record's form decides the conditions; path A the old figure, B the old code on the old data today (also with the seven false days mended), C Sharadar's prices and members, and C cut to the names B could price, which separates "missing companies" from "other source"; the difference C less B on the same days with a bootstrap of whole months; words fixed beforehand (flattered, not flattered, not separable from chance); 5 bp a side as frozen, double, and the period's cost beside it before 2001; table of all first years; the new years 1999 to May 2001 shown apart; for P5 the head must decide BEFORE the figures whether 1999 to 2015 counts as one further set or the new years alone; picks with a marked day in the window counted. Conditions met before stay read from the record; 2022 on is not touched.
3. rc-skeptic attacks it, lead repairs, **then to the head; no return before his yes.**
4. rc-quant counts for part 3 (scatter centred within each year, no mean printed). Leaning, not decided: no S&P 500 member, NYSE, Nasdaq or AMEX, from 5 dollars and 2 million dollars a day (Nasdaq volume divided), held six months in six parts to save cost. Expect a chance well under 50 in 100: published lead of small winners over their own size about 3 to 4 points a year since 1994, and it must be computed for few names, not for a fifth.
5. Card `ideas/mo_<id>.yaml`, round page finished, report to the head.

**Word of the head, 29 December 2026, on the save:** the reading of exchange moves dated after 2021 (names and dates, no price) is confirmed; no price or return after 2021 before my order. The limit of 0.995 against RSP stands as written: say in the panel's note why 0.994 came out before anything is repaired for it, and do not move the limit. Then the four small repairs, then the note of part 2 to me.

## Log

Newest first: date and time, who, what was done, where the files are, what comes next.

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
