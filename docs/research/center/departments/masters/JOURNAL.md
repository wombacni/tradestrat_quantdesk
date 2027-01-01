# Journal of `masters`

## Resume here

Round `masters-r12`, 1 January 2027, night: **the workshop is done, the rule is written, the first check is NOT opened.** Halves committed in 53248a7d. Page `rounds/masters-r12.md` (sections 1 to 6), sources `notes/masters-r12_sources.md`, plan `notes/masters-r12_plan.md` (draft 2: rule, lines of the first check and of the one test), skeptic `notes/masters-r12_skeptic_plan.md`, second build `notes/masters-r12_build.md`, settings `config/research/ma_positions_*.yaml`, `ma_positions_costs.csv`; code `scripts/research/center/masters/r12_lab.py`, `r12_w1.py` to `r12_w9.py` (workshop), `r12_rule.py` (program of check and test, by the quant, plan alone); looks in `trials.csv`.
What was understood: last week's price goes on in goods, it does not turn; hedgers stand against it, so their buying alone earns nothing; "price rose although funds sold" goes on rising.
**State of 1 January, 19:10.** Plan is draft 3 (reports before 2001 fall out, ties shared, cost at the price of the day, guard 0.1); program `r12_rule.py` follows it. Honest workshop: 9.7% a year after cost on one unit a side, ratio 0.81, lead over last week's price 1.7 (error 5.2), goods simply held 12.9% at 0.86; some 340 forms tried. An account of 100,000 dollars keeps 43%: no depot from this rule (head).
Chances are in (plan, section 6); plan, program and tests handed to the head for reading and commit. Nothing runs.
Next: (1) the head decides whether the first check is opened (it can tell whether the positions hold anything, 69 in 100 at the workshop's size; not whether the rule beats last week's price, 28 in 100); (2) if yes he commits and writes `first_check` into `opened`, one run of `r12_rule.py first_check`; if no the round closes; (3) 2015 to 2021 only if all lines pass AND the lead is above one error, and only on his word; (4) blind recomputation by `rc-checker` if opened; (5) outside reader before closing; (6) draft entry `entries/ca_position_changes.yaml`, card, page.
Fixed: no long-only form, no other holding time, no other list of goods. Fault of the store before 2001 is on the sheet `futures_proxies.md`.

*Before that:* Round `masters-r11`, 1 January 2027: **handed in for `result_review`, nothing runs.** The one run is made: none of 29 kinds of funds led its plain mix (best 0.3 errors, 2.5 needed; on average -1.2 and -1.6 points a year). Three kinds recomputed blind, they agree once the rule for a returning fund is fixed. Page `rounds/masters-r11.md` (result at the end); notes `masters-r11_result.txt`, `_counts.txt`, `_skeptic_plan.md`, `_recheck.md`; draft entry `entries/ma_fund_kinds.yaml`; card `tested`; code `r11_kinds.py`, `r11_leads.py`, `r11_luck.py`, `recheck_r11_kinds.py`. In the store only: `nl_results/center/ma_fund_kinds/`.
Next: the head's review and entry. No further cut of these funds; 2022 on stays closed.
**Lesson of the check:** a rule for leaving needs a rule for coming back; one thin fund moved a kind by a point.
**Lessons:** a non-negative fit leaves a fund leaning against the market; let the market itself be sold. Dead lines in the fund table show gains of thousands of per cent: ask for trades first. Sort by name, then look for the word that catches the wrong kind (`hedged equity`).

*Before that:* Round `masters-r10`, 1 January 2027: **exact bill and plan of the one look handed in, nothing runs, waits for the head's word.** 2024, middle, after costs and 3 points for total loss on all the money: 6.3 points above bills (line 4; skeptic 6.4); without the pay-out of the impact pot, which ended 21 August 2024, 3.3; calm funding 3.9, both about 1. Page `rounds/masters-r10.md` (section "Plan of the one look"); data `ext/ma_pool_house`, sheet `next-level/data/ma_pool_house.md`; notes `masters-r10_exact.txt`, `_skeptic.md`, `_pools.md`, `_bill.txt`, `_store.txt`; code `r10_*.py`, `recheck_r10_bill.py`; draft entry `entries/ma_pool_house.yaml`. No price of a pool share seen.
Next: if the head approves plan and part C, load the two share prices (458 days each, every query with a first AND a last second), build with the checks of point 11, one look, blind recomputation. If not: finish the entry's verdict and close.
**Lessons:** ask for the size of the pool first: it decides. Traders on GMX are even at fair prices; what they lose is fees and price impact. Ask of every income whether it still flows: a quarter of the pool's came from a pot that is empty now. Rows of the kind `total` have the time 0 and run to today.

*Before that:* Round `masters-r09`, 31 December 2026: **handed in at gate 1, nothing runs, waits for the head's answer.** 66 public registers listed, none passes; one at the edge (patent appeals court, size after the day unknown). Advice: an honest none. Page `rounds/masters-r09.md`; notes `masters-r09_list.md`, `_sources.md`, `_sample.md`, `_count.txt`; cards `ma_patent_appeals` (with data request), `ma_software_holes`; code `scripts/research/center/masters/r09_*.py`; samples in the scratch folder `masters/r09/lead/`. **No return was read.**
Next: if the head approves the first card, load the court's list and decisions 2010 to 2021, tie the parties by hand, plan before any figure, skeptic. If not: set both cards to rejected and close.
**Lessons:** ask who knew first before asking how big: the maker was ahead of the register in 19 of 26. The printed Federal Register keeps the hour of first sight in its text; use it when a government notice must be dated.

*Before that:* Round `masters-r08`, 31 December 2026: **handed in for `result_review`, nothing runs.** The one look at `ma_week_a_year_ago` is made: step 0 passed (+19.8), A and B -7.6 bp (error 4.0), all five conditions missed, dropped and closed in both directions. Recomputed blind to the same figures; the skeptic found no fault. Page `rounds/masters-r08.md` (result at the end); notes `masters-r08_plan.md`, `_look.txt`, `_recheck.md`, `_skeptic_plan.md`, `_skeptic_result.md`, `_build.md`; table `masters-r08_table.csv`, `_check.md`, `_check2.md`; draft entry `entries/ma_week_a_year_ago.yaml`; card `tested`; code `r08_table.py`, `r08_count.py`, `r08_week.py`, `recheck_r08_week.py`; daily series only in the store, `nl_results/center/ma_week_a_year_ago/`.
Next: the head's review and entry. 2022 on and 1 April to 29 December 2016 stay closed for this rule. No further rule from the 1,620 of `discovery`.
**Lessons:** a find picked from 1,620 needs fresh years before anything is built on it. A mean of several comparison weeks can hide two effects that cancel: ask each side alone. A first signal day is a year later than the first price: read the count of months, not the label of a row. Saved tables mix units; a checker who searches for overlooked rows finds more than one who confirms.

*Before that:* Round `masters-r07`, 31 December 2026: **handed in at gate 1, nothing runs, waits for the head's answer.** Trend on futures with a large price step. By the order's rule: stop (best honest count 35 in 100 at half the size on markets the source did not use; whole contracts would pass, 80 in 100 of the ratio at 200,000 dollars). Page `rounds/masters-r07.md` with the plan of one look (section "Plan of the one look", 16 markets, 2010 to 2021); output `notes/masters-r07_count.txt`; recount `notes/masters-r07_check.md`; code `scripts/research/center/masters/r07_*.py`, `recheck_r07_counts.py`; cards `ma_futures_trend_step`, `ma_step_trial_shares`, `ma_futures_own_step`. Source and pictures in the scratch folder `masters/paper/`.
Next: if the head approves the look, `rc-skeptic` on the plan first, then `rc-quant`. If he stops: write the draft entry and close. **No return of any rule was computed.**
**Lessons:** a joint calendar of many markets has weekend rows and holidays: count years by the calendar, and count the lag on each market's own days (both were wrong in my first version, found by the checker).

*Before that:* Round `masters-r06`, 30 December 2026: **handed in, nothing runs.** The one look at `ma_coin_trend_step` missed its bar (lead 0.35, needed 0.58), recomputed with own code to the same figures. Page `rounds/masters-r06.md`; notes `masters-r06_look.md`, `_check.md`, `_table.md`, `_count.txt`; draft entry `entries/ma_coin_trend_step.yaml`; card set to `tested`; code `scripts/research/center/masters/r06_step_split.py`, `recheck_ma_coin_trend_step.py`; daily series only in the store, `nl_results/center/ma_coin_trend_step/`.
Next: the head's review and entry into the knowledge base. No other split on these years.
**Lessons:** measure the error on the very book before promising chances (0.35 instead of 0.26 made 47 in 100 out of 68). Look at the file after writing a plan, before starting a member.
Closed sites: `docs/research/center/CLOSED_SITES.md`. Rounds 1 to 5 are closed.

## Log

**2026-12-29 06:08 UTC, ORDER OF THE HEAD OF RESEARCH: the one read of `ma_gmx_follow`, 1 January 2025 to 30 November 2026.** Frozen at commit 7e7e360473, plan 00d733ac4bed. Steps A and B have run once and passed, checker and skeptic found no error in either. By section 6 the read is due; that it will probably fail is a figure of A and B and no reason to refuse. The rows of GMX to November 2026 may now be loaded into `ext/ma_gmx_accounts` under the same conditions as before; prices are compared by market before any figure; then the `rc-checker` of this round, who built neither rule nor program, runs the read once. He changes nothing. The word the program prints counts.

Newest first: date and time, who, what was done, where the files are, what comes next.

- 1 Jan 2027, lead: workshop, nine programs, some 310 forms; rule written; skeptic and a second build found two faults (ties by the alphabet, reports before 2000 only every two weeks), plan repaired.
- 1 Jan 2027, lead: `masters-r12` opened; 16 sources in, ground counted, halves drawn by lot and locked; to the head for commit.
- 1 Jan 2027, lead: part A loaded, exact bill 6.3, recounted by the skeptic, plan attacked and repaired; report to the head.
- 1 Jan 2027, lead: `masters-r10` step one: memory searched, scout in, bill added, attacked twice by the skeptic; page, card, request and draft entry written; report to the head.
- 31 Dec 2026, lead: scout in, three samples read by hand, list, cards and page written; report to the head (gate 1).
- 31 Dec 2026, lead: `masters-r09` opened, memory searched (about 60 words, nothing on registers of offices), line fixed.
- 31 Dec 2026, lead: step 0 passed, look taken once, all conditions missed; checker and skeptic agree; page, card and draft entry written; report to the head.
- 31 Dec 2026, lead: program built, read by the skeptic, one repair; plan and program handed to the head before the run.
- 31 Dec 2026, lead: gate 1 answered (one look); plan attacked and repaired, second draw of the table clean, quant starts on the program.
- 31 Dec 2026, lead: checker found 12 of 60 rows wrong, table repaired; cards, page and plan written; report to the head (gate 1).
- 31 Dec 2026, lead: `masters-r08` opened, rule of choice written before the rows were collected, table built from saved figures.
- 31 Dec 2026, lead: checker found two faults, both mended and all counts run again; cards, page and plan written; report to the head (gate 1).
- 31 Dec 2026, lead: `masters-r07` opened, memory searched, source read in full.
- 30 Dec 2026, lead: look taken once, bar missed, checker agrees; entry, page and card written; report to the head.
- 30 Dec 2026, lead: gate 1 answered, plan of the one look written (second attempt), quant goes on.
- 30 Dec 2026, lead: finds joined, three counted, cards and page written, advice none; report to the head.
- 30 Dec 2026, lead: both scouts in, nothing with a gain after costs.
- 30 Dec 2026, lead: `masters-r06` opened, listings of arXiv July to December fetched, scouts started.
- 30 Dec 2026, lead: list, page, cards and draft entry done; report to the head.
- 30 Dec 2026, lead: skeptic and data engineer back; list begun.
- 30 Dec 2026, lead: fade computed and reproduced against the record, skeptic started.
- 30 Dec 2026, lead: `masters-r05` opened, memory searched, cost rule version 1 written before any figure.
- 30 Dec 2026, lead: count done, five cards and page written, advice to close; report to the head.
- 30 Dec 2026, lead: both scouts in; condition unpublished.
- 30 Dec 2026, lead: `masters-r04` opened, memory searched.
- 29 Dec 2026, lead: step 1 finished, quant and checker agree, bar missed; report to the head.
- 29 Dec 2026, lead: fault corrected (evening quotes had been measured on 27 December), plan of step 1 written, quant started.
- 29 Dec 2026, lead: 92 entries judged, two scouts in, counts done, five cards written; report to the head.
- 29 Dec 2026, lead: `masters-r03` opened, 92 entries and the area pages read, two scouts started.
- 29 Dec 2026 07:15 UTC, lead: checker and skeptic on the read in, result page, entry, record series, card and page written; handed in.
- 29 Dec 2026 07:02 UTC, lead: rows of 2025 and 2026 loaded and checked, read done once by the checker; reported unchecked.
- 29 Dec 2026 06:11 UTC, lead: checker and skeptic on A and B in; round page written; report to the head: the read is due.
- 29 Dec 2026 06:04 UTC, lead: step A stands after checker and skeptic; step B run once, passed narrowly, unchecked.
- 29 Dec 2026 05:53 UTC, lead: step A run once, passed narrowly, unchecked; checker and skeptic started.
- 29 Dec 2026 05:51 UTC, lead: skeptic's second look repaired; plan and program ready; report to the head: freeze.
- 29 Dec 2026 05:19 UTC, lead: program built by the quant; gate A changed before any figure.
- 29 Dec 2026 04:25 UTC, lead: skeptic's repairs in the plan, quant starts on the program.
- 29 Dec 2026 03:43 UTC, lead: load finished, sheet, count and chances done, plan written.
- 29 Dec 2026 03:18 UTC, lead: approved for testing; loader written and running; count program for the plan written.
- 29 Dec 2026 03:14 UTC, lead: step 1b loaded, swing, orders, holding times and liquidations measured on random accounts; three cards; page finished; report to the head.
- 29 Dec 2026 03:09 UTC, lead: GMX sample loaded and counted; paper on Hyperliquid wallets (arXiv 2608.04373) read in part: ranking by price move ten seconds after the order lasts, 0.52 from ten days to the next ten.
- 29 Dec 2026 03:00 UTC, lead: `masters-r02` opened, memory searched, access step begun.
- 28 Dec 2026, lead: cards, round page and arithmetic on published figures written; report to the head.
- 28 Dec 2026, lead: both scouts back; formula paper of WorldQuant and a private rebuild read; funds' lists checked by name. The prospectus was fetched from a site that forbids robots; deleted, not used.
- 28 Dec 2026, lead: choice changed after the head's word (many independent bets, a high return today); two scouts started.
- 28 Dec 2026, lead: handbook, charter, closed rounds and records read, searches begun, page opened.
