# Checker, crypto-r02: `cr_new_perp_short` read as a programmer, before the freeze

29 December 2026. No return, mean, sign or share of the rule was computed. Read: the plan, the settings, `names.py`, `names.csv`,
the data sheet, the r01 readings; for form, raw files and book tables to 31 December 2024, `plan/universe.csv`,
`crypto_base/costs.py` and `crypto_base.yaml`. No other code of `newperp/` and no result file was opened. Counting scripts are in
the session scratchpad and are not the recheck code.

"Changes the result": **much** (can move a mean, a gate or a word), little, not at all. "Dev" = 2021 to 2024.

## A. The five that move the result most

| # | Place in the plan | Possible readings | I take | Changes |
|---|---|---|---|---|
| 1 | §6 D2 and "two comparisons **before costs**"; §5 lists "Funding" under **Costs**; the split names funding and costs apart | (a) before costs = both price legs only; (b) price **and funding**, without fee, spread, impact. New coins' funding in week 1 and in week 5 differ, so "both sides pay alike" holds for fees only | (b) | **much** (gate D2, the lead, the name of a find) |
| 2 | §3 hole / pause / end. "an hour **missing**"; "Pause or halt: everything else" | "Missing" = no row, or no traded bar. 28 Oct 2024, hour from 20:00: the rows are there with volume 0 (all contracts, BTC too); the 2022 holes have no rows. Reading "no row" turns 5 of 284 dev cases into a pause, closed early. "Pause" = any one untraded hour, or more than one (yaml is silent; `crypto_raw.py` used over 1 hour). One of the ten pauses or ends: that coin alone is sold, or the whole case is closed. "First traded price after it": open or close of that hour. Order against the forced closing: a pause that reopens beyond the barrier is booked at its price (loss over 100%) or as forced (-100%) | Hole = no traded bar; checked first, hour by hour. Any other untraded hour of the short = pause (end if it never trades again in the window and 5 days on). One of the ten: that coin alone. Close of the first traded hour. Pause overrides forced closing for that hour | **much** for the cases it hits; little on the mean in dev |
| 3 | §6 (2) old coins on a like day | "60 days old": since first bar / 60 days with trades. "Dollars": quote volume of that day. "Move": close/open or close/previous close. "45 days away": from the case's first full day, both sides / earlier only. Pool: every perpetual / exclusion list, without index, stable, SETTLED; BTC and ETH in or out. The old coin's day = first full day (decision the next 00:00) / = decision day. Ten "as for a case": the old coin itself left out, or not. "Each coin-day once": per period | 60 days with trades before the decision; 24 traded hours that day; close/previous close; 45 days either side; exclusion list without index, stable, SETTLED, BTC and ETH allowed; day = first full day; old coin left out of its ten; no match = dropped from this lead, listed | **much** (the name of a find) |
| 4 | §8 "free money covers both legs"; places | Free money = cash not tied up (25,000 plus booked gains and losses) / marked equity minus stakes / 25,000 minus stakes. Five places take exactly 25,000: under the first, **one booked loss, or only the entry fees of four cases, shuts the fifth place** until it is earned back | Booked cash less tied stakes, as written (first reading). Better: five places always open unless equity is below the stakes | **much** for the account figures; not the claim |
| 5 | §5 "every payment at its own stamp ... nothing is rounded"; "stamp of the fill is not charged, of the exit is" | Raw `calc_time` lies **up to under 50 ms after** the hour: 349,290 of 986,850 payments to 2024, never before. Raw comparison charges a payment at 01:00:00.012 at the fill and drops it at the exit; floored to the hour does the reverse. Same at the 5-minute bar of the forced closing | Stamp floored to the whole hour; charged if fill < hour <= exit | dev: **not at all** (no payment in the 01:00 hour); read: little, more for hourly payers |

## B. Line by line

| # | Place | Possible readings | I take | Changes |
|---|---|---|---|---|
| 6 | Names: SETTLED copies and lives | BNXUSDT/SETTLED (3,549 common hours) and TLMUSDT/SETTLED (2,961) carry identical closes. MINAUSDTSETTLED has 2 traded hours on 6 Feb 2023, MINAUSDT starts 7 Feb. One symbol = one life / a long pause starts a new one (TLM 9.5 months, ICP 3.5) | Plain symbol; SETTLED never a case, never in the ten or the pool; one life per symbol | little |
| 7 | Names: "no new name of an older coin" | `names.csv` is fixed, so no two ways to code it, but from memory it holds **DODOXUSDT** (DODO, perpetual 2021), **RAYSOLUSDT** (Raydium, RAY 2021), **LUMIAUSDT** (was ORN on spot), **DUSDT** (DAR, 2022, in the 2025 names); LUNA2 is a new chain under an old name. The plan says "in doubt out" | As the file says. The lead decides before the freeze | little |
| 8 | First bar | First row / first row with volume above zero. No difference in 300 dev names | With volume | not at all |
| 9 | First full day, "at most three days after" | 24 traded 1h bars. In all 300 dev names it is the day after the first bar; no first bar at 00:00 | As written | not at all |
| 10 | Dollars traded on it | Sum of 24 1h `quote_volume` / 1d file / 5m sum (295 hours of 6.9 million differ by over 0.1%). No dev name within 2% of 10 million; 12 fall below | 1h sum | not at all |
| 11 | The ten: 30 days | Days d-30 to d-1 before decision day d; median of daily dollars; "traded" = one traded hour in the day / all 24 | So; one traded hour | little (10th and 11th within 1% in 20 of 284 cases) |
| 12 | The ten: the 2022 holes | 27 and 28 Feb and 2 Apr have no rows for some contracts, among them SOL, XRP, LUNA, FTM, SAND, MANA (February). "Traded on each of the 30" then drops them for 30 days / hole days are excused | As written (dropped); 7 dev cases decided in that stretch have another ten | little; say it in the plan |
| 13 | The ten: 60 days | Days with a trade before the decision / calendar days since first trade (differ on 2 of 1,461 days) | Days with a trade | not at all |
| 14 | The ten: exclusion list | `plan/universe.csv`, `excluded` empty (path not in the plan); indices and stables also out / not (never top ten) | universe.csv, both out | not at all |
| 15 | The ten: ties, no price at the fill | Symbol order / none. No trade in the fill hour: next rank / last price / that tenth idle | Symbol; last traded price (chosen at decision, not changed) | not at all in dev |
| 16 | Fill and exit stamps | Fill = close of the 1h bar with `open_time` 00:00 of the decision day; exit = close of the bar 168 hours later, ending 01:00 | So | not at all |
| 17 | Fill a day later (shown) | Exit stays / moves a day; ten re-chosen / same | Both move a day, same ten | little |
| 18 | Forced closing: first bar, last bar | First 5m bar with `open_time` = fill time (01:00); last one ends at the exit | So | not at all |
| 19 | Forced closing: f | Net funding in (fill, the bar's start] / including a payment inside the bar; per payment rate x price at stamp / **entry** (position = stake / entry) | So; entry = fill close before costs | little |
| 20 | Forced closing: "the whole stake is booked as lost" | Short = -1 flat, price and funding together / -1 plus funding **paid** before on top (double count); entry fee, half-spread, impact of the short on top of -1; an exit cost / none | -1 flat; entry costs on top; no exit cost on the short. In the split: price -1, short funding 0 | little |
| 21 | What the ten do then | Close of the next 5m bar (also if that is past the exit); coin silent in it: next traded; funding to that bar; fee and 1 bp | So | little |
| 22 | "Price at the stamp"; "traded prices stand in" | Close of the 1h bar ending at the floored hour / 5m close / open of the next. 1h and 5m agree (below) | 1h close, last traded if silent | not at all |
| 23 | Half-spread: **not defined anywhere in plan or yaml** | What is a bar's half-spread? The desk's `bar_gap` = (taker buy average - taker sell average) / 2 / close, NaN if one side only; negative values then: kept / cut to 0 / absolute. Desk takes a **median** of 12 bars, the plan says mean | `bar_gap`, mean of the signed values, then floor 1 bp; 10 bp if none of the 12 has both sides | little (a few bp a case), but it cannot be coded from the plan |
| 24 | Half-spread and fees at pause, end | 12 bars ending at the exit used / at the hour of the last or first trade; "twice" on the short only / also the ten; impact also | At that hour; twice for the ended coin only (short or one of the ten, at 1 bp x 2); impact as usual | little |
| 25 | Impact, stored book | Side: bid (-1) at entry and ask (+1) at exit / mean or sum of both; `notional`, last minute at or before the fill; order 2,500 both times / position value at exit; book file without that minute | Side hit; 2,500; `reduced/.../bookDepth`; no snapshot = 48,000 | little |
| 26 | Cost base | Rate x stake at both ends / x notional at that fill | Notional at that fill | little |
| 27 | Both legs, sign | Positive rate: short receives, each long pays on its tenth; price of a long coin at stamp over its own entry | So | not at all |
| 28 | Missing funding files | "A case without a funding file": short only / any of the eleven; no file for the month / no payment in the window. Dev: ICP, TLM, BNX (files of the plain symbol start at the relisting, none under SETTLED) | 0 and listed, for the short; a long coin likewise | little |
| 29 | §6 cluster, degrees of freedom | Week = Monday to Sunday holding the decision 00:00 / holding the first full day; error = sqrt(G/(G-1) x sum of squared weekly sums of deviations) / N | Decision; so | little |
| 30 | The four words | Clear. "Without its three best" = three largest net results, mean of the rest | So | not at all |
| 31 | §6 comparison (1), same coin 28 days on | Ten chosen anew at the new decision / the old ten; 10-million rule again / not; "only coins with both" = has a fill; D2 lead = mean of paired differences | Anew; not again; so | little |
| 32 | Cluster of the leads | By week of the case's decision / of the comparison's | The case's | little |
| 33 | Printed: "without the week that adds most" | Week with the largest **sum** / largest mean | Sum | little |
| 34 | "All cases open on 10 October 2025" | Holding window touches that UTC day / the hour of the fall | The day | little |
| 35 | "Known coins" | `spot_first_month` < `first_month` / 30 days of spot as in K3 | Earlier month | little (split only) |
| 36 | Account: order, places | Exits before entries at 01:00; a forced closing frees its place at once; same day by first-day dollars | So | little |
| 37 | Account: hourly marks, largest loss, money a year | Loss from the running peak as share of the peak / of 25,000; year = change of marked equity / sum of cases by decision year | Share of peak; marked equity, over 25,000 | little (shown) |
| 38 | Account: the loan | Both legs doubled or short only; five places still; f as share of the notional or of the own stake; loan cost (front matter: 0) | Both legs; five; f over notional; no interest | little (shown) |
| 39 | Hour in which the mean coin falls 15% | Which coins (all listed by the exclusion list that traded both hours / 60 days old); close/previous close or close/open; every such hour or the worst; applied to the account or to all cases | All; close/previous close; every one; account only | little (shown) |
| 40 | Last decision; read bounds | 1 Jan to 23 Nov 2026 by decision day. A coin listed late December 2024 with its decision on 1 Jan 2025 (DF, PHA) is in the read | So | little |
| 41 | Development, case crossing 31 Dec 2024 | "Every exit by the end": exit 01:00 on 1 Jan 2025 would need a 2025 file. Decisions to 24 Dec only. DEXE and HIVE (decisions 26 and 25 Dec) then fall in **neither** period | Exit no later than 31 Dec 24:00; say that they are lost | not at all |
| 42 | Development, comparison crossing | 26 of 284 cases have a 28-day comparison that ends after 2024: dropped from D2 / run to the last price of 2024. The 5-day end test near 31 Dec needs 2025 (no dev case is silent there) | Dropped; like days whose seven days end after 2024 too | little |

## C. Counted on 2021 to 2024

1. **Funding stamps:** yes, after the hour by less than 50 ms (349,290 of 986,850 payments), never before. Intervals 8, 4 and
   2 hours; no payment stamped in the 01:00 hour, none hourly.
2. **1h against 5m closes at the same end:** of 6,649,047 traded hours **3 differ** (two in January 2020, BTC on 10 Nov 2023
   15:00 by 0.07%) and 4 lack the last 5m bar.
3. **Form:** 1h and 5m files have no header line in 2020, 2021 and early 2022; funding files have one. Ended contracts keep
   rows with volume 0 for months. The 2022 holes are missing rows, 28 Oct 2024 is rows with volume 0.
4. **Dev cases, my finder:** 284, as in §8. The short is silent in some hour of its week in 6: BTCST (23 hours, an end) and five
   in the 28 Oct 2024 hour.

## D. Wording proposed

1. §6: "Before costs means the price of both legs and the funding of both legs; fee, half-spread and impact are left out."
2. §3: "An hour has no trade when its row is missing or its volume is zero. First it is asked whether it is a hole (Bitcoin or
   three or more of the ten without a trade): the last price stands. Any other such hour of the short is a pause, or the end; of
   one of the ten, that coin alone is closed. A pause closes at the close of the first traded hour, also beyond the forced-closing
   price."
3. §6 (2): "60 days with trades; 24 traded hours that day; move = close over the previous day's close; 45 days on either side of
   the case's first full day; contracts kept by the exclusion list, no index, stable coin or SETTLED copy; the day stands for the
   first full day; the old coin is not among its own ten."
4. §8: "A case is taken while fewer than five are open" (or state that booked losses can shut a place).
5. §5: "A funding stamp counts as the whole hour in which it lies (the files run up to 50 ms late)."
6. §5: "A bar's half-spread is half of the takers' average buying price less their average selling price, over the close; bars
   with one side only are left out; the mean of the signed values, then the floor."
