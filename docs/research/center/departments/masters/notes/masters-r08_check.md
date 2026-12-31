# masters-r08: check of the table against its sources (checker, 31 December 2026)

Saved figures only; no price file opened, no return computed, the programs were not rerun. CSV and `trials.csv` lines below are physical lines.

## 1. Sample (seed 20261231; 25 PASS/open, 35 others): 48 of 60 agree on figures and group, 12 do not
| source:line | table | mine |
|---|---|---|
| search/intraday:133 | PASS, lead 11.35 | same row states `always_session_bp=1.6`: lead 9.75, **no lead of 10 bp** |
| results/x_rs_onset_map:407 | open, lead 1,485 bp | `precision` = share of winners, not a gain: no rule |
| results/x_rs_filter_map:31, :80, :174, :104 | open, open, t<2, t<2 (184 to 367 bp) | `best` = winner precision too: no rule |
| search/etf_allocation:454 (EA57) | open, fund, t 2.43 | futures: outside; only alpha t 1.46 is on record |
| search/etf_allocation:98 (EA24) | open, t 2.09 | alpha t 1.12 scaled up; computed bonds from 1986: not passed by the page's rule |
| search/events:244 (ev38 placebo) | open | a placebo on an SMB series: no rule, outside |
| search/smid_weekly:42 | open, t -3.4, no lead | that t is list 400 only; whole rule -1.9 (-2.6 at spreads) |
| search/etf_allocation:354, :364 | t under 2 | only an after-cost t: by the written rule unknown (no figure) |

Net columns wrong on every opposite row, groups unharmed: e.g. x_rs_short_map:59 net -43.09 (mine +1.09), :33 -61.6 (+19.6), chart_patterns:60 -75.4 (+32.3), discovery:1261 -77.7 (+17.7). `net`, `t_net` are never flipped.

## 2. Should have been `open`, is not (none found that surely should be PASS)
- smid_weekly:96, 98, 99, 111 (SW14, R2000 momentum): `net active (t), double cost, turnover` not parsed, "no figure". Line 96: lead 244 bp, after cost t 1.7 (failed), years all up, t before unknown (1.99 if scaled): open.
- smid_weekly:27-50 (`gross active (t)` rows): the whole-rule figure is dropped, three list sub-rows with no lead stand instead.
- us_stocks:300 (US36 a): +5.4% (t 2.1), turnover 1.6 = 338 bp, years 4/5: survives cost. us_stocks:309 (US41 a, -7.5%, t -2.5, sold: years 4/5): open. The "2nd agent engine" format (US33-US42) is not parsed.
- news_clock:5, cells "up turned none D+3" (-49.9, t -2.6), "down turned none" (+49.3, t 2.5), "up turned earnings"; :18 items 5.02 (-125.6, t -2.4), 7.01/8.01 (-41.5, t -2.2): "no figure"; cells, years unknown.
- second_looks:29, 35 (AVOID, momentum 1000, +2.65%/+1.86% a year, t 2.5/2.0, all years up) and :13-17: "no figure" (they survive cost).
- 60 "no figure" rows read: besides these, only sub-slices and pairs "A less B" (t mostly under 2); ev34 lines are industry books (rightly left out).
- pressure, news_clock, intraday_stocks, events, chart_patterns, both x_rs maps: my own search (|lead|>=10, |t|>=2) finds no other row that should be PASS.

## 3. Whole sources and knowledge base
- `others()` never judges: second_looks, literature, volatility, breadth_gates, exits, portfolio are "outside" or "no figure" whatever they say. Wrong for second_looks:25, 26 (cf01 c, US closed-end funds, +3.3/+3.6% a year, t 3.8/3.6, double cost still +1.4/+1.6): survive cost. Exits (734 rows on US share books) and VIXY rules are also left out; no four-figure pass seen.
- results/x_rs_short_models/tests.csv is not read (12 rows; the knowledge base row covers it).
- KB default: every failure class but `no_gross_edge` becomes "not killed by cost", a claim of lead>=10, t>=2 and survival never looked at. `low_power` often means after-cost t<2, i.e. failed: mo_narrow_or_wide (+5.2 points, t 1.79) should be open; x_rs_smid_map (all t<2) is "t under 2"; best_stock (after cost = SPY) failed.
- KB_HAND (19 entries, not 20): ml_signal_crowd "t under 2" is wrong (Sharpe 0.73 over 17 years, range 0.02 to 1.22: t about 2.3 to 3); it fails on years. reversal_open_funds: group right (5 of 14 years below zero), reason uses 2022+. earn_react_intraday: 11.2 bp is 2023+; to 2021 it is 0.5, "no lead". tsy_eom (Treasuries, spread under 1 bp), x_overnight_only (SPY, QQQ, IWM) are outside by the rule. night_day's 7.5-9.7 bp is night less session, not the rule's lead.

## 4. Program faults
judge(): (a) intraday ignores `always_session_bp`: **PASS rows intraday:133, :134 fall** (9.75, 9.83 bp). (b) t of after-cost figures scaled up although the rule says they say nothing: 12 of 16 etf "open" rest on it (cf. closed_end cf03: -1.3 becomes +6.7). (c) rows lacking two or three figures are "open" (72 of 176), even without any lead (8 smid). (d) opposite side: net columns unflipped; group logic itself right. (e) years: one value would always pass (none present).
Parsers: map `best`/`precision` as bp: **18 of the 33 map "open" rows are not gains**. etf_allocation all "fund": futures, industry and Japan series counted (about 8 of 16 open). events "index or group" keeps SPY, IWM, TLT, SMB rows and a placebo (about 9 of 21 open). momentum open rows are side cuts of mo_semis_close, whose main lead is 9.0.
Fragile PASS: intraday_stocks:95 (plain 11.3; the same rule's main form leads random entry by 6.9 only); news_clock:55 (plain 44.3 used although like shares after exit 26.1, t 1.8, is on record: open).
PASS goes from 27 to 25 for sure, 23 if both fragile rows are moved.
luck(): counts reproduce in kind (passed 23; discovery 93 of 1,620 confirmed; mean not re-simulated). Rows without cost can never pass in the draws (8 rows); "best t seen 7.5" is a plain gain (intraday_stocks:94), not a lead over like shares.

## Count page (r08_count)
By hand NC08 A (error 5.8, 75, 31, 23 years), V_break (19.8, 86, 39, 17), IN01 alpha (4.3/4.7, 33, 15, 85): all agree.
`bills()` drops the 0.35 cents a share and keeps only the minimum: at 10,000 dollars and a 25-dollar share it is 3.2 bp, not 1.1 (5,000: 3.2, not 1.8).

## Not checked
Raw prices and counts of r08_count; area pages for most rows; exits, portfolio, literature row by row; the automatic KB rows one by one; discovery "no figure" rows.
