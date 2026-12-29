---
id: ml_coin_week_rank_unranked
title: "The eight known signals on Binance perpetuals on the days when the confirmed ranking left them out, long and short, fully paid"
team: "research center, department models, round models-r04 (approved by the head on 29 Dec 2026 as a test in two steps)"
published_evidence:
  - "Desk, ml_coin_week_rank_v2 (parent): FOR. Coins ranked a week ahead, 21.9% a year in 2025 and 2026, p 0.017. AGAINST: its eight known signals alone, the form used here, 5.9%, p about 0.27"
  - "Desk, coin_neutral: AGAINST. The same eight signals on the 60 largest perpetuals, renewed daily, -0.27 in 2025 and 2026"
  - "Pang, Wang 2026, arXiv 2611.01951: AGAINST. A learned weekly ranking of coins falls to nothing once timing and coverage are right"
role: alpha
universe: "Binance USD-margined coin perpetuals that trade enough themselves, on days when the parent did not rank them (no or too little spot trade) and coin_neutral did not have them among its 60; dead ones included"
dataset: "ext/crypto_archive: Binance USD-margined perpetuals (hourly and 5-minute bars, funding, positioning), as cut by the parent"
dev_start: 2022-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-11-30
replication: []
benchmark: "zero after costs: equal money long and short; beside it the parent's book"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "as the parent: 42 parts, each one 84th of the equity long and one 84th short; one net position a coin, backed by its own stake at 100% of its value at entry; nothing borrowed, nothing shared"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "step 1, 2022 to 2024: stopped if the book makes zero or less after costs, or zero or less in 2023 and 2024 together"
  - "read: AGAINST if it makes zero or less after costs"
  - "read: not CONFIRMED unless its one-sided p is at most 0.05 and it stays above zero without 10 and 11 October 2025"
---
# ml_coin_week_rank_unranked: the same signals on the days the rule left a coin out

**Status.** Second draft of 29 December 2026, after the skeptic's attack and a second person's readings, before any return of this list was computed, in any year. For its freeze see `frozen.csv`.

**Plainly.** Our one confirmed rule ranks a coin only while it trades a lot on Binance's spot market. Most perpetuals there do not, on most days, and the rule passes them over. Do the eight simple signals inside the rule tell good from bad on these passed-over days too, after all costs?

**To stand at the top of the result page, whatever comes out.**
(a) **Not other coins: the same exchange's coins on other days.** 68% of the list's coin-days in 2025 and 2026 belong to coins that the parent ranked on other days of these two years, 84% to coins that it or `coin_neutral` ranked. Only 9% (about 12 coins a day) were never on either list, too few to test alone. The first wording of this round, "coins the rule never ranked", was wrong.
(b) It repeats the eight known signals, **not the learned rule that was confirmed**: the learned models need spot data that a part of these coins does not have.
(c) **Same signals, same weeks: a yes here and the parent's yes are not two independent answers.**
(d) Not blind: the market's course and the gain of shorts on new contracts in 2025 and 2026 are known.

## 1. What was seen

*Of these coins:* names, days, dollars, and whether an input exists (`r04_unranked.py`, `r04_unranked_data.py`); the scatter of their daily changes to 2024. **Never:** a return of a ranking or a book on this list, in any year.
*Of these weeks:* Binance's coins of 2025 and 2026 have been read by about thirteen books of the desk (eleven by the parent's page, then `cr_new_perp_short` and `ma_gmx_follow`). This is the fourteenth. If none had anything, one of fourteen would show a p of 0.05 or less in about half of all cases.
`cr_new_perp_short` held new perpetuals in their first week; here a contract must be 60 days old.

## 2. The rule

**Everything as in `ml_coin_week_rank_v2`, form "stakes", with its score "known part"; the frozen code is imported, not copied.** Changed is the list of coins, and what follows from there being no spot price:

1. **List at a decision h** (00, 04, 08, 12, 16, 20 UTC; the decisions of the parent's forecast files). A perpetual is ranked if all hold, by what is known at h, asked of the tables **with the two holes of 2022 filled** (a filled hour counts as traded, its dollars and trades stay zero; the parent's step 0):
   - *Size:* the parent's own eligibility for the market of perpetuals (`universe(...)["um"]`), in force since the last midnight: a bar on each of 30 days, median 5 million dollars a day, silent in at most 2% of 720 hours, median 5,000 trades a day, a half-spread, not flagged for made volume (size classes by spot plus perpetual dollars, as there).
   - *Age:* a trade in at least 60 spans of 24 hours that end at h, counted for the contract as the tables have it (a hole of five days or a jump after a pause starts a new one). *Alive:* a trade in the last such span. *Cost known:* a half-spread at h.
   - *Not the parent's:* its coin (asset code, so 1000X is X) was not in the parent's step 1 at **any decision from h - 168 hours to h, both included**, so the parent holds no part of it that it bought before. For the first week of 2025 that comes from the forecast file of 2020 to 2024.
   - *Not the sister's:* it is not among the 60 that `coin_neutral`'s own filter gives over all perpetuals on days that end at h (30-day median at least 10 million dollars, 60 daily closes, half-spread).
   - *A coin:* the archive's list leaves out shares, metals, funds and fiat; perpetuals without a spot pair listed from December 2025 on are in only if named as coins in `config/crypto_archive.yaml`, written on 25 December 2026: 29 contracts, 5% of the coin-days of 2026. A coin is easier to name when it did something. Nothing is added or taken out by hand.
   - Two contracts of a coin: the first in the table.
2. **Eight signals** of `coin_neutral` for each perpetual at h, by the parent's functions. Each is ranked over the list (-1 to 1), a missing one counts as the middle (0); the score is the sum of the eight ranks over 8.
3. **Neutral** as the parent's step 3 over the list: the ranked score less its regression on a constant, the rank of own volatility, its square and the rank of beta. *Volatility and beta by the same formulas from the perpetual's prices instead of the spot coin's:* volatility from hourly returns of the 30 days to h, beta from 4-hour returns of the 60 days to the last midnight against the mean of all perpetuals eligible by size on the day before, the parent's and the sister's included. Equal scores are put in the parent's seeded random order, called once on all decisions of the step and all perpetuals of the parent's world.
4. **All the rest is the parent's:** best and worst fifth, nothing with fewer than 20 coins; fill at the open a full hour later; units fixed for seven days; 42 parts, one net position a coin; fully paid stakes; a short lost at about 1.9 times its entry price; 5 bp a side and the measured half-spread; funding at every stamp; ended contracts; marks; jumps as there.
   *A half-spread that is not known at the fill is charged 20 bp,* fixed beforehand (lesson 56). No listed contract of 2022 to 2026 lacked one at 00:00.

**A coin that changes lists while held** stays to the end of its seven days, as every position of the parent does; the parts bought later no longer take it.
*In both books at once:* a coin cannot come from the parent's book into this one. The other way it can: it enters the parent's list while this book still holds parts of it. That is not known beforehand, and closing it early would be a new rule of holding. On a usual day 1 to 5 of about 80 to 180 coins, at most 44. **The result prints how many coin-days and how much of the net gain lie in such overlaps** (a part is held here, the coin stood in the parent's step 1 on that day or one of the six before).

**The inputs are there** (counted at 00:00, no price opened): funding, open interest and the ratio of all accounts on 97% of coin-days or more in every quarter. The top traders' ratio exists on only 1 to 38% in 2022 and is complete from 2023 on: 2022 is a book of seven signals, as it was for the parent.

| Coins on the list, middle day | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| by quarter | 29, 33, 56, 70 | 60, 79, 103, 92 | 81, 109, 107, 109 | 135, 146, 181, 168 | 132, 115, 82, 98 |

Counted by a second person from this text (`check/r04_list_recount.py`). About 13 days of 2022 have fewer than 20 coins, none later. In 2025 and 2026 about a quarter of the list has no spot pair at all.

## 3. Step 1: 2022 to 2024. It may only stop the test

These years are development and prove nothing. **No form is changed after them.**

*Proof of the program first, before any figure of the new list is printed:* fed with the parent's list instead of the new one, it must give the parent's published "known part" of 2022 to 2024 (30.6258% a year, the first version's engine) to 0.0001 points. In the read likewise 5.9038% (the engine with stakes). *The proof does not cover the new list, nor volatility and beta from perpetuals;* these rest on the made-up markets and on the second person below.

**Go on only if both hold,** after costs, 8 January 2022 to 31 December 2024: (a) the book makes more than zero; (b) it makes more than zero in 2023 and 2024 taken together, days of the same run, that is without 2022, whose collapses carried `cr_fall_goes_on`. "Makes" is always the mean daily net return times 365. Each year is shown. Else: **STOPPED**, and the read is not made.

**A pass is no evidence:** a rule without any effect passes in 37 of 100 cases, and the signals were better in these years than after them (the parent's known part made 15.3% a year at this size to 2024 and 5.9% after).

*Second person.* Before the read an `rc-checker` rebuilds list, score and book of step 1 with own code from this text. The read is made only if both agree: the same coins at 99.9% of the list's places, daily correlation at least 0.999, return within half a point a year, the same word. The head's order for the read names the note in which this stands. A fault found then or later is mended and step 1 repeated with its reason; **the first figures stay, and the worse of the two outcomes counts.**

## 4. Step 2: one read, on the head's written order

Decisions 1 January 2025, 00:00, to 30 November 2026, 20:00; judged 8 January 2025 to 30 November 2026 (692 days), by an `rc-checker` who had no part in the programs. **The tables are those the parent's read cut** (`nl_results/center/ml_coin_week_rank_v2/read/tables`), whose closes and funding agreed on 99.9952% of coin-days with a panel of other code; their hashes are compared with the list written before the freeze. Nothing is cut or loaded anew.
*Stops before any figure:* a hash differs; a name on the list that the archive's own lists call no coin; the parent's known part does not come out; one of the parent's six quality counts is above the parent's limit in a half-year. They are counted over all hours of the span of every contract that is ever listed; bars and far opens on perpetuals alone; perpetual against spot over the pairs that exist, and the number of contracts without a pair is printed.
**After a STOP two ways are open, as in the parent's plan:** a fault in our tables or code is mended and everything begins anew with the same text, or the read ends without a figure. No limit is moved, no coin and no day is taken out by hand.

**One claim: on Binance perpetuals, on days when neither the parent nor `coin_neutral` ranked them, the eight signals make money after costs in 2025 and 2026.**

1. **AGAINST:** zero or below.
2. **CONFIRMED:** one-sided p at most 0.05 (Newey-West, 10 lags), and still above zero without 10 and 11 October 2025.
3. **NOT SHOWN:** everything else.

There are three words. The parent's WORTH WATCHING does not exist here.

p, return, largest loss, "without the two days", jumps through which a position was held (second run, the worse word counts), runs that break off and faults found late: as settled in the parent's plan, section 5.

**Chances in 100,** if the true return is the same in both steps, which is kind (`r04_unranked_chances.py`, random numbers). The swing of the read is put at 10% a year (8 to 12%), from the parent's known part (13.2% on 66 coins) and the number of coins here; that of step 1 at 21% in 2022 and 14% after, from the coins' own scatter.

| True return a year | Step 1 passed | CONFIRMED if read | **Everything passed** (swing 8 to 12%) |
|---|---|---|---|
| 0 | 37 | 5 | **2** |
| 7.5% | 68 | 22 to 36 | **15 to 25** |
| 15% | 90 | 53 to 82 | **48 to 74**, at 10% swing 60 |
| 22% | 98 | 81 to 98 | **80 to 96** |

*Why (b) asks for "without 2022" and not "without any one year":* the second would let a true 7.5% through in 53 instead of 68 of 100 cases, and guards against years in which no such collapse is known.

**Odds.** Step 1 passed: 68 of 100. Of the read, once step 1 is passed: lead CONFIRMED 22, NOT SHOWN 43, AGAINST 35; skeptic 18, 45, 37. **From today a CONFIRMED has about 12 to 15 of 100.** A single look cannot tell 7.5% from nothing.

## 5. Beside it, fixed here, no gate

None of this gets a word, and none is named in the first lines except where this plan says so.

- **The link with the old yes:** daily correlation with the parent's book (stakes) and with its known part, printed already in step 1; the constant of a regression of the daily net return on both together (Newey-West, 10 lags), a year and with its t; the share of the return left. **It proves no independence:** with a daily correlation of 0.2 the constant keeps about 85% of the return even if both books live on the same premium (skeptic).
- Long and short parts; years; months; without the three best coins; contracts first traded within the span (from 1 January 2022, from 1 January 2025) against older ones; coins with and without a spot pair; stakes lost; share of funding; overlaps of section 2; rank correlation of the score with the week to come, by quarter.
- *The sum of the gain on coins that up to that day were never on either list* (the parent's files from 2020, the sister's 60 within the span): about 17% of the coin-days, while the 9% of (a) look up to the end.
- *The return without the contracts that only the list of names of 25 December 2026 lets in.* If the word is CONFIRMED, the first lines give the return without these contracts in any case.
- *The mean charge beside the fee,* in bp a side, against the parent's (its known part in the read: 1.7). Every bp too little costs about 0.64 points a year.
- **Twice the costs** (10 bp and twice the half-spread). **Stress**, the parent's: maintenance 10%. **Twice the money**, the parent's two forms: each position on its own margin at 50%, and one shared margin without forced closing, labelled so.

*Not run:* other sizes, ages, holding times, fifths, a subset of signals, a learned model, both lists in one book. No form is chosen after the figures.

## 6. What follows, written before the read

**What we expect of the running depot = 7.5% + 0.2 x (return of the read - 4%), never below 4 nor above 10.** The return is the one of the run whose word counts. That is about 9 at the edge of CONFIRMED, 7 at zero, 5 at -10%; after STOPPED about 6.5. The word itself moves nothing. *Where it comes from:* the depot at 7.5% with one chance in ten of nothing, this list at 4% with a spread of 7, both truths linked at 0.5, and a fifth of the weeks' luck shared (skeptic). A judgement, not a measurement.

| Word | Next |
|---|---|
| CONFIRMED | It is worth asking the owner whether the depot's choice shall be widened. A book of both lists is never tested here: it needs a plan of its own and days to come, beside the running depot, which stays as it is |
| AGAINST | The line "these signals on more coins" is closed. The depot goes on: it runs the learned form, this tested the simple signals |
| NOT SHOWN | Nothing. No second look at these years |
| STOPPED | The read stays unused. No other form is tried |

**Passed (A17): not possible, whatever comes out.** This is a variant of `ml_coin_week_rank_v2` (P1): same signals, same engine, another list. It changes nothing in the parent's P5 either way, because the parent's learned ranking is not run here. A yes and a no are both written beside the parent's weak points, with the figure.

## 7. Limits

One exchange. Fills at the open plus half-spread; many of these contracts are small, 5 million dollars a day is the least. **Nothing in the data shows positions that the exchange closed on the winner's side (10 October 2025), caps on open interest, spans in which a contract takes no new positions, notices of delisting or raised margins.** All are likelier in small contracts, and they hit the shorts, so the result is an upper bound for an account. The maintenance rate of 5% is a strict choice for older contracts and may be too mild for new small ones (8 to 17% on a few in 2026). The list of coins without spot was written on 25 December 2026; it says what is a coin, not what did well.

Settings: `config/research/ml_coin_week_rank_unranked.yaml`. Code: `scripts/research/center/models/week_rank_unranked/`; it imports `week_rank/` and `week_rank_v2/`, which stay as frozen.
