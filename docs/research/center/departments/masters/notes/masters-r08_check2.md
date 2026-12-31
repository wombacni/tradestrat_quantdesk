# masters-r08: second check of the repaired table (checker, 31 December 2026)

**Verdict: agrees on the figures and on the list of PASS rows.** Saved figures only; no price file, no return computed, nothing from 2022 on opened.
A rerun of `r08_table.py` to scratch gives the CSV byte for byte (that shows the file is current, not that the program is right).

## 1. New draw (seed 20261232; 10 PASS/open, 8 no figure, 12 others; first draw not rebuilt, so overlap not excluded)
Lead, t, cost, net, years: **30 of 30 agree**. With line and group as well: **24 of 30**.

| file, line | table | mine |
|---|---|---|
| knowledge base, "292" and "266" | `line` 292, 266 | these are entry numbers; physical lines 11512 and 10309 (all 110 KB rows are so) |
| search/smid_weekly/trials.csv 220 | fund, no figure | Japan series: outside |
| search/literature/trials.csv 109 | share, no figure | `de_midcaps`: outside |
| search/holdings/trials.csv 56 | no figure | marked VOID in the row: void |
| center/momentum/trials.csv 107 | open | purpose `check`, "decides nothing": no rule (also lines 98, 116) |
| knowledge base, mom_rot_sp500_d1 | names another cause than cost | failure class `none`: no cause named, not judged |

Across the table: 55 abroad rows (54 smid_weekly, 1 literature) stand as share or fund, all "no figure"; 18 of the 72 "another cause" rows have class `none`.

## 2. All 23 PASS rows, recomputed from their source lines: 23 of 23 agree (lead, t, cost, net, years, all four conditions)
Thin: news_clock 4 and pressure 39 pass on a printed t of 2.0, one decimal (could be 1.95). intraday 2 and 12 are one rule at two costs.

## 3. Faults of the first check
- Gone: intraday 133/134 (9.75, 9.83: no lead); `best`/`precision` map rows (145, none judged); net on opposite rows (1,154 checked, 0 wrong);
  us_stocks 300/309 (367.5 and -296.1 bp, both survive cost); news_clock lines 5 (24 cells) and 18; second_looks 25/26 (not killed by cost).
- smid_weekly 96/98/99/111: now read and correct (lead 195 to 247 bp). Group "t under 2" rests on the scaled after-cost t (96: 1.99 from a t of 1.7,
  one decimal, so 1.93 to 2.05). It follows the stated departure from the rule; by the letter they are "open".
- news_clock 55: out of PASS, but "t under 2" (t 1.8 after exit cost). By the rule that says nothing: mine "open". The stated departure covers only books with a lead a year.
- Cosmetic: `t_net` 0.00 or -9 on 20 rows is a placeholder, not a saved figure; no group is wrong because of it now.

## 4. Group table on the round page
Adds up: 4,996 (void 211 + repeats 15 = 226; open 129; closed 15 + 4 = 19; PASS 23) and with 5,795 outside 10,791. All counts match the CSV.

**Effect on the PASS list: none; the 23 stand.** Counts would move: 55 rows from "no figure" to outside, 3 out of "open", at most 5 into it.
**Not checked:** area pages; rows outside the draw and the named ones; no new search for overlooked rows; luck and count figures; money figures and idea table of the round page.
