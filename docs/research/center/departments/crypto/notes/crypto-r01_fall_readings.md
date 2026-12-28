# Checker, crypto-r01: `cr_fall_goes_on` read as a programmer, before the freeze

28 December 2026. No return of the rule was computed. Data read: the development tables, raw zips and book files to
31 December 2024; of 2025 and 2026 only file names and dates in the plan lists. Scripts:
`scripts/research/center/crypto/checker/` (`fall_cases.py` own case finder, written before `fall_card.py` was opened;
`fall_vs_card.py`, `fall_vs_card_panel.py`, `fall_data_checks.py`, `fall_holes.py`, `fall_raw_checks.py`,
`fall_path_holes.py`). Nothing under `falls/` was opened.

Size = could it move a figure: **large**, small, none.

## A. To settle before the freeze (large, or a contradiction, or data that are not there)

| # | Place | Reading 1 / reading 2, or the fault | I take | Size |
|---|---|---|---|---|
| A1 | §5 stress line against yaml `stress` | Text: "**every** open short is closed". YAML: "closes **winning** shorts". | Text (every) | **large** for the stress line, which is a gate |
| A2 | §6 "at most 60% open" | Short money: 6 cases. Gross (10% short + 10% long): 3 cases. Days with more than 3 open: up to 136 (3 days, 20%, hold 6); more than 6: 37. | Short money, 6 cases | **large** |
| A3 | §7 "without the three best cases" | A case = coin, day and setting (778 to 2024) / coin and day (529) / one episode of a coin (343). Best by money or by return. | Coin and day, all settings together, by net money of the pair | **large** |
| A4 | §3 return over n days; data holes | 26 to 28 Feb and 1 to 2 Apr 2022: 48 to 49 contracts (35%) have no bar in the raw monthly files (1d, 1h, 5m). The tables carry the last close. On 5 April WAVES and ZIL get a "2-day" fall that is a 4-day one (6 setting cases). Nothing says how old a close may be. | As the tables give it today; better: a coin counts for n only with a trade in the hour that ends where the fall begins | **large** (2022) |
| A5 | §6 impact; "um_5 ... depth" | `um_5/depth.npy` is **not dollars**: it is (bid - ask) / (bid + ask), from -1 to 1. Dollars must come from `reduced/.../bookDepth`, `percentage` +-1, column `notional`. | Those files; buy = +1, sell = -1; last minute before the fill | **large** if coded from the table; small else |
| A6 | §6, years without a book | Book files: 2023 and 2024, drawn coins only (24 of 83 and 42 of 192 case coin-days). None for 2020 to 2022 and, by file list, **none for 2025 and 2026**. So 58,000 is used almost everywhere. At the fill the least seen is 36,661 (bid) and 48,639 (ask), not 58,000 (the card took a two-hour median). | 58,000 as written | small, but the plan should say it |
| A7 | Locked data: funding | fundingRate is monthly only; the last file is 2026-11. **1 to 24 December 2026 has no funding**, and the plan runs to 24 December. | End funding-complete (30 Nov) or name the source | **large** for that month |
| A8 | Locked data: builder and universe | `tables.py` refuses files from 2025 on, so the tables for steps 3 have no named builder. 5-minute tables were cut for coins above a 5-million floor, the plan's floor is 1 million. `drop_shares` leaves out 241 perpetuals first seen from Dec 2025 by a hand list. Token swaps of 2025 and 2026 not scanned. | Name the builder and these four rules | small to **large** (2025, 2026) |

## B. Line by line

### Names, lives, universe (§2, §3)

| Place | Two readings | I take | Size |
|---|---|---|---|
| "a jump beyond threefold after a pause" starts a life | Tables split on 5-day holes, config renames and listed token swaps only; their loader refuses other jumps (none listed). "Pause" is not defined (`crypto_raw.py`: over 1 hour). | Tables' lives to 2024; define pause for later | none to 2024 |
| "read by symbol and time stamp" | BNX, ICP, TLM have two lives under one symbol; book and funding files go by symbol | Key = symbol and life | none |
| Run stops if fill prices differ by 0.1% | Entry and exit only / every fill. Missing 5-min bar: stop / list. At 01:00: 1 difference (XRP, 17 Jan 2020, before all periods), 6 missing 5-min bars (2020) | 01:00 entry and exit; missing = listed | none |
| "60 days of trading in this life" | Counted to the decision / to where the fall begins; a day with any trade | To the decision | small |
| "30 days that end where the fall begins" | Days d-n-29 to d-n, a day without trade as 0 / median of traded days only | Zeros count | small |
| "trades in each of the last six hours" | Clear. But the hour to 28 Oct 2024 21:00 is empty for **every** contract (in the raw files too), so on 29 Oct 2024 nobody counts: no case, no median coin | As written | small |
| "Median coin: of those who count" | Those of that n (the floor window moves with n), with BTC, ETH and the coin itself / without BTC and ETH / all coins with 60 days (the card) | As written, with BTC and ETH | small (1 to 3 cases a year) |
| Fall | Plain ratio is clear (log would give 40 to 80% more cases). "At least that deep": >= | As written | none |
| "no case of the same n and depth on the five days before" | No earlier **case** / no earlier day past the depth. 2 days 20%: 208 / 205; 3 days 20%: 326 / 322 | Earlier case, d-5 to d-1 | small |
| Does a case that was not traded (cap, under five matches, no fill bar) block the next five days? | Yes / no | Yes | small |
| BTC, ETH "never a case" | May they be matched coins? | Yes | small |

### Fill, exit, matched coins (§3, §4)

| Place | Two readings | I take | Size |
|---|---|---|---|
| Fill bar without a trade | No case / next traded bar (0 to 2024) | No case, listed | none |
| Exit hour without a trade | Halt / contract end. All 26 (coin, day, hold) to 2024 are ends | End rule of §5 | small |
| Exit after the end of a period | Drop the case / close at the last bar / let run into the next period. 2024: 7 setting cases decided in its last six days | Period = decision days; run to own exit; 2024 and 2026 close at the last bar allowed | small |
| "The five chosen from those who count" | Count for the setting's n. "Not fallen over one, two or three days": each against that n's median, also if the coin does not count for that n | As said | small |
| "no open case themselves" | A case of this setting / of any setting. Open for this hold, until a stop, or at all for 6 days. Cases cut by the caps count or not. A case that exits today at 01:00 is open at 00:00. With "this hold" the five differ between holds | A case of any (n, depth), open for the setting's own hold, stops and caps ignored | small to **large** |
| "log deviation of daily returns" | ln(std of plain returns) / std of log returns. Untraded days; least number of days | ln(std of plain returns), untraded days left out, at least 20 | small |
| "divided by its deviation among the candidates" | Candidates without the case coin; Euclidean stands only in the yaml | So | small |
| Matched coin without a fill bar | Sixth nearest / its money idle | Sixth nearest | small |
| "one that stops trading is closed at its last price" | End (no trade for 5 days) / any missing exit bar (a hole would close it) | End only; else last traded price | small |
| Fewer than five candidates | Never binds to 2024 before open cases are removed (fewest 28) | | none |

### Stop, forced closing, stress, contract end (§5)

| Place | Two readings | I take | Size |
|---|---|---|---|
| Entry price | Hourly close / with costs | Close | small |
| Bars watched | From the bar ending 01:05 to the bar ending at the exit, included; stop goes before time exit on that bar | So | small |
| "higher of high and next close" against "if the coin jumps over the stop ... that high is what is paid" | Max in all cases / the high alone on a jump | Max always | small |
| Next 5-min bar missing | Next traded bar / the high | Next traded | small |
| "half-spread of that moment" | `um_60/hs` is hourly only: last whole hour / rebuild from `um_5/gap` and `hs_day` | Last whole hour (also for the five) | small |
| "the five are sold at the next bar's close" | Next 5-min / next hourly bar | 5-min | small |
| 5-min holes in a holding path (13 of 529 coin-days, most on 28 Oct 2024, 16 bars) | Stop not seen / use the hourly high | Not seen | small |
| Forced closing, "price paid" and "-50%" | Price before or after costs; -50% includes fee and earlier funding or comes on top | Price before costs; -50% replaces the price result; entry costs and funding on top; no exit cost | small |
| Stress, "falls 15% within one hourly bar" | close/open or close/previous close; who counts at that day's 00:00, for which n | close/previous close; n = 1 | small (the trigger) |
| Stress and stop in the same hour | Open comes first / stop first | Stress first unless stopped in an earlier hour | small |
| Stress line and main figure | Main form without it | Without | none |
| "taken off while held ... at that hour" | Known only five days later; twice the half-spread on the short only / on all six | Short only; the five normal, at the hour of the coin's last trade | small |

### Money and costs (§6)

| Place | Two readings | I take | Size |
|---|---|---|---|
| "10% of a setting's money" | Starting money / money of the day | Starting, fixed | small |
| Caps: when is a place free | Open at 00:00 / after the 01:00 exits; stops free a place | After the exits, stops free | small |
| "largest median traded value first" | Window of that n | So | none |
| Same coin twice in one setting | Hold 6, next case on day d+6 overlaps one hour (6 such pairs) | Allow | none |
| Daily return "marked at 01:00" | Date = start or end of the 24 hours; day of entry costs | Date of the start (= decision day); costs on the fill's day | small (2024, fortnights) |
| Days counted | All calendar days of the period, idle = 0; always divide by 18; a setting without a case is 0 and not "above zero" | So | none |
| Half-spread | `um_60/hs` at the fill row includes the bar ending 01:00. NaN only on the 30 lives without 5-min tables; none is a case to 2024, but they can be matched coins; 20 bp stands only in the yaml | Table; 20 bp | small |
| Cost base | Fraction of the notional at that fill / of the entry money | At that fill | small |
| Impact order | One setting's order / all settings' orders in that coin, side and time netted ("orders follow from the average") | Netted per coin, time, side | small (at most about 9 bp a fill) |
| "twice the spread" | Doubles the 20 bp too | Yes | none |
| Funding "after the fill to the exit" | (fill, exit]. To 2024 no stamp falls on an odd hour, so none at 01:00; hourly-funding coins later may. Both legs: short gets, longs pay | (fill, exit] | small |
| "price at the stamp" | Hourly close of the trade price (no mark price); last traded if none. Funding 0 and missing look alike in the table | So | small |

### Gates, tests, words (§7, front matter)

| Place | Two readings | I take | Size |
|---|---|---|---|
| Net money a year | Mean x 365 | So | none |
| "90% interval by drawing fortnights" | Moving 14-day blocks / calendar fortnights; circular or not. A lower end near 0 can flip the gate | Moving circular blocks, percentile 5% | small (can flip) |
| Largest loss | Peak to trough of the running sum, first peak 0 | So | none |
| "Without LUNA, FTT, SRM, ANC, RAY" | Drop cases where the short coin is one / also from the five. LUNA = LUNA_CLASSIC and LUNA2; RAYSOL is not RAY. Caps run again or not | Short coin only, both LUNA; no re-run | small |
| "2024 alone" | By day of mark / of decision | Mark | small |
| Stress line "above zero" | Net money a year of the stress line | So | none |
| "without the best fortnight" | Best 14 days in a row / best of fixed blocks; removed or set to 0 | Best 14 in a row, set to 0 | small |
| "(1) at 10 bp and twice the spread" | Both at once / each alone | Both at once | small (can flip) |
| Conditions (2) to (4) "stays above zero" | Mean above 0 / p at most 0.05 | Mean | **large** for the word, if read as p |
| Newey-West p | Normal / t; Bartlett, no small-sample factor | Normal | none |
| Lead: "mean of its cases and settings" | All (case, setting) pairs of the day equally / per setting first. Capped cases in or out. Per unit of short money. 14 lags = 14 case days or calendar days | Pairs, taken cases, case days | small |
| Step 2 "more than one error below zero" | Newey-West error / bootstrap | Newey-West, 14 lags, x 365 | small (can flip) |
| "30 largest rises within six days after a fall of 20%" (my later list) | From the fill close to the highest 5-min high; any n; every day past 20% or first days | From the fill; any n; every such day | none |

## C. Data fields that do not hold what the plan may expect

1. `um_5/depth.npy`: imbalance, not dollars (A5). `um_5/near.npy`: not written by `tables.py`; not needed.
2. No volume column: `trades` is the number of trades, `quote` dollar volume. "Volume above zero" = `trades > 0` = `quote > 0` (no exception). Untraded bars are already NaN.
3. `um_60/hs` is hourly; NaN on 30 lives without 5-min tables.
4. `um_60/funding`: 0 where nothing was paid or nothing is known; no price with it.
5. Holes in the source: A4, and the hour to 28 Oct 2024 21:00.
6. Raw against tables: 200 random 00:00 closes, 0 differ.

## D. Counts against the card (section 1)

Cases by year 2020 / 21 / 22 / 23 / 24, plan as I read it, before caps. Card in brackets where different.

| Days | 20% | 30% |
|---|---|---|
| 1 | 1 / 18 / 21 (20) / 16 / 41 | 1 / 2 / 9 / 5 / 11 |
| 2 | 6 (5) / 40 / 47 (44) / 37 / 78 (77) | 1 / 7 / 12 (10) / 11 / 20 |
| 3 | 8 (7) / 87 (86) / 69 (68) / 46 / 116 (114) | 2 (3) / 11 / 15 (14) / 14 / 26 |

The card is another definition, in this order: (1) median coin of all coins with 60 days, no floor, without BTC and ETH;
(2) quiet after any deep day; (3) traded that day, not six hours, 30-day median from 25 days; (4) another panel
(`coin_neutral/panel/h00`, carries a close 24 hours, the tables 120). With (1) to (3) in my code four of the six rows
equal the card exactly. The other two differ by one case each in 2022: WAVES and ZIL, 5 and 6 April 2022 (hole A4: no
close for them in the card's panel on 3 April, a stale one in the tables).

No fill bar is missing for any case to 2024, and no case lies on a coin without 5-minute tables.
