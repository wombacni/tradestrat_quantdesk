# Journal of `cross_asset`

## Resume here

**`cross_asset-r04`, stage `testing`, running (30 Dec 2026).** The head approved `ca_pref_cheap_sister` (headline, variant a) and `ca_pref_stretched` (b, c) as ONE screen; cards 3 and 4 rejected.
**Gates in this order, stop where one stops:** (1) repair the dividends of preferreds, no return: missing, a day late, skipped, changed coupon; hit rate and inventions tried on series with dividends on file; how many living and ended series leave. (2) Second spread estimate and share of days without trade; above 0.5% a change: close. (3) `rc-checker` recounts list, gap and pull with own code. (4) Plan on the round page, then `rc-skeptic` (first: single wrong or stale prints, gap must stand on two traded days; lasting reasons for cheapness: call date, tax, floating, cumulative, leaving the exchange; lead from calls at 25; days hardly traded for 1,000 to 5,000 dollars). Fill: headline close of t with half the spread, hard case the worse of close and next day's middle. One honest line on the money of (a) against PFF and a plain mix. (5) Report before the run with the final list of what drops it; the head commits the plan and says "go".
No return of a rule before that. 2015 to 2018 can only drop; 2019 to 2021 once, on the head's order.
**Step 1 done:** `r04_repair.py`, `r04_list.py`, notes `_repair.txt`, `_list.txt`: 92 of 127 lines without dividends repaired; list 49 to 61 issuers (2015 to 2018), 70 to 82 (2019 to 2021); living and ended lines stay alike (77 to 92% of line-days); the pull is unchanged. **Step 2 done:** `r04_cost2.py`, note `_cost2.txt`: a change costs 0.34 to 0.44% in the middle (three estimates 0.11, 0.34, 0.44), 0.5 to 0.7% for lines of 100,000 to 300,000 dollars a day; gate passed, not by much. **Step 3 done:** recount agrees, one fault found and mended (file dividends of 218 short lines were dropped). **Step 4 done:** second version of the plan stands on the round page ("Plan of the screen, second version") with a table of what the skeptic changed and the final drop lines. Nothing runs. **The head said go (30 Dec 2026), plan committed as it stands.** Running: `rc-quant` builds and runs 2015 to 2018 once, writes `notes/cross_asset-r04_screen.txt`. One drop line fires: dropped, written up, no repair, no second setting. None: end with the figures, he decides on 2019 to 2021 in writing. The report must hold (b) with return, largest loss and ratio over T-bills, and the whole book of (a) beside PFF and 60/40 in money. Bill rate from `load_fred` or the monthly French table, not the daily one (rounded). Hand in: entry `entries/ca_pref_sisters.yaml` (plain at most 220 characters), trial rows, cards, journal.
Plan of work: settings `config/research/ca_pref_sisters.yaml`, `rc-quant` builds `scripts/research/center/cross_asset/pref_sisters.py`, tries it on made-up lines first, runs 2015 to 2018 only (code must refuse later days), rows in `trials.csv`; then `rc-skeptic` and `rc-checker` on the result; then report. 2019 to 2021 only on the head's written order.
Scratch files are rebuilt with `r04_lines.py`.

Before that (round 3):


`cross_asset-r03`, stage `testing`, **step B handed in** (29 Dec 2026). Nothing runs.
Bars (part A) in `ext/ca_nonstock_perps`, closed, sheet written. Costs of 12 weekends measured and recomputed: 0.472% (quant) or 0.513% (checker's reading of one sentence) against the line of 0.5%, mostly charge for what could not be measured; 63% of the Sunday windows unmeasured. Page section "Step B: result".
Waits for the head: reading of the fee sentence; close, or go on with busy contracts only (2,000 trades from Saturday to Sunday 18:00, three a side).
Trades of the 24 windows lie in scratch `cross_asset-r03/fills` until he has answered, then they are deleted.
Next if it goes on: plan of step C by the head's seven points (his answer to gate 1: stale quote, control from Sunday 21:00, fully paid stakes, list as known on Sunday, chance to pass all, paper's weekends apart, looks at weekends to come), tried on made-up weekends, `rc-skeptic`, then his freeze. No gain before his written order.

Left from round 2: `ext/ca_hl_accounts`, 457 days of all holdings, unread for any gain, locked; key in `~/.config/quantdesk/ca_hl_accounts.key`.

## Log

Newest first: date and time, who, what was done, where the files are, what comes next.

- 30 Dec 2026, lead of round 4: go received, quant started. Next: skeptic and checker on the result.
- 30 Dec 2026, lead of round 4: recount agrees, one fault mended; skeptic attacked the plan, second version written, reported. Next: head's go.
- 30 Dec 2026, lead of round 4: gates 1 and 2 passed. Next: recount, plan, skeptic.
- 30 Dec 2026, lead of round 4: cards 1 and 2 approved as one screen, 3 and 4 rejected. Next: gate 1, dividends.
- 30 Dec 2026, lead of round 4: missing dividends found, figures rerun without those lines, chances, four cards, page, handed in. Next: head's answer.
- 30 Dec 2026, lead of round 4: two scouts back, three grounds counted. Next: chances, cards.
- 30 Dec 2026, lead of round 4: handbook, lessons, feedback read, memory searched (15 searches), page opened. Next: scouts, counts.
- 29 Dec 2026, lead of round 3: costs measured, recomputed, handed in. Next: head.
- 29 Dec 2026, lead of round 3: gate 1 answered, step A started. Next: cost plan.
- 29 Dec 2026, lead of round 3: facts, literature, counts, chances, four cards, handed in. Next: head's answer.
- 29 Dec 2026, lead of round 3: handbook, lessons, feedback read, memory searched, page opened. Next: access check.
- 29 Dec 2026, lead of round 2: daily holdings loaded and checked, round handed in. Next: head's feedback.
- 29 Dec 2026, lead of round 2: screen of the club coins run once, checked, attacked; falls. Daily holdings loading. Next: check them, sheet, hand in.
- 29 Dec 2026, lead of round 2: step 1 of Hyperliquid and the football count done, page section "The counts". Next: head.
- 29 Dec 2026, lead of round 2: two scouts back, most exchanges abroad bar programs; Amazon's open bucket found; four cards, four requests, counts done. Next: head's answer.
- 29 Dec 2026, lead of round 2: handbook, lessons, feedback read; memory searched; list of 26 kinds of data written. Next: two scouts.
- 29 Dec 2026, lead: scouting done with five scouts; seven cards, one worth a further step (short after the arrival at a Korean exchange), no rule expected to beat the index that the sample can decide. Next: head's answer.
- 29 Dec 2026, lead: count of Bithumb's listings done by `rc-data`, recounted by the lead; 99 separate cases for the judge, too few. Next: head's word, close.
