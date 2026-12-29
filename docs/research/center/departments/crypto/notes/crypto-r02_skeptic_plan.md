# Skeptic, crypto-r02: `cr_new_perp_short` before the freeze, and the page on `cr_climax_short`

## Last look, 29 December 2026

**Repairs confirmed. Freeze.** Seen: plan `2d8863fc`, `build.py` `806ed844`, `book.py` `71cecfce`, `report.py` `f9cf633b`. Faults 1 to 7 below are mended. (C)
- **Locks, played through again (`r02_locks.py`):** refused are a rule changed after step 1 and frozen anew, a program changed alone, a row with a wrong sum or commit, a changed `book.py` with or without a note, a mended `build.py` without a committed note, changed again after it, or after step 2 has left a file. Open is only the read with everything in order, or with `build.py` mended and its committed note.
- **Real tables of 2021 to 2024 (`r02_real_tables.py`):** `Run` and `outcome` refuse before anything is computed.
- **The figures worked out on paper still agree** (`r02_last_look.py`), and section 6a says what the code does.
- **One thing to know, no reason to wait:** if the program alone must be mended after the freeze and *before* step 1, `prereg.freeze` throws the reason away because the plan's text is the same, and the gate then refuses everything. It errs on the safe side. Way out: add a dated line to the plan as well, then freeze.

*Below: the last look as written before these repairs.*

**Verdict: freeze after these repairs.** 1 to 4 before the freeze, 5 to 7 are lines on a page or in the text. The rule itself is programmed as the plan says; I found no wrong figure. What is wrong lies in the locks and in what is still open afterwards.
**C** computed or tried, **R** read, **S** suspected. Seen: `newperp/` as of 02:38 (with `dry.py` and the refusal when files differ). Own programs: `skeptic/r02_last_look.py` (cases worked out on paper), `r02_locks.py` (the freeze played through in a small repository of its own). No real outcome, nothing of 2025 or later was opened; I did not start `dry` and did not look at a page of it.

### Faults by weight

**1. After step 1 the rule can be changed and read without a new step 1. (C)**
`build.py` 114 to 119 (`passed`) only asks whether a `step1.json` says passed; 122 to 123 (`entered`) only whether some row of `locked_reads.csv` names the plan. I played it through: frozen, step 1 passed, holding time in the plan and `book.py` changed, frozen again "with any reason", a row with a wrong sum entered: `read OPEN`. So whoever has seen 2021 to 2024 can still choose the rule for 2025 and 2026.
*Repair:* `step1.json` keeps the last frozen row (`sha256` and `commit`); `passed` is true only if both equal the last frozen row now; `entered` only if `hash` and `commit` of the row do so too. In the plan: *"After step 1 has been run, neither plan nor program is amended. A change is a new plan."*

**2. A fault met during the read cannot be mended, and nobody has said what then happens. (C)**
Once the row is entered, `prereg.freeze` refuses another commit (`its locked data has been read`), and `gate` refuses a changed program. If `build read` stops at an odd file of 2025, the only way on is round the lock, decided with the files open. `dry` tries step 1 on files to 2024 only.
*Repair, in the plan:* *"If the program stops before a figure of the read has been printed, only what stopped it may be mended, in `build.py` alone. The head writes fault, change and commit on the round page before the next start, and the result says so. After a figure was printed nothing is changed; a fault found then is reported beside the result with both figures."* The gate needs a way for exactly this: accept a changed `build.py` if a committed note names its sum.

**3. Real outcomes of 2021 to 2024 can be seen now, without a freeze. (R, C)**
The tables of `build dev` lie in the store since 02:39 and hold real prices. `read_tables("dev")` asks no lock (`build.py` 361), nor does `report.Run` (line 88). `Run(read_tables("dev"), period("dev")).claim` is the result. I did not do it. A slip in a test or a notebook is enough. (The desk's own tables always allowed it to somebody who writes his own program; no lock helps there.)
*Repair:* `market()` marks its tables as real, `dry` marks its own as made up, and `Run.__init__` asks `gate` for real ones.

**4. The dry run keeps the level of the funding. (R)**
`dry.py` 46 deals each contract's own funding rates again over its own stamps. Their mean stays, and the page prints "funding" as a part of the mean result. For contracts listed late in 2024 the week of the case is a large part of their stamps. That is a weak sight of one part of the outcome.
*Repair:* give each payment a random sign, or take out the contract's mean first. If a dry page has already been read, log it in `trials.csv` as seen: average funding of the contracts, not of the weeks.

**5. The page gives a name to a result that is none. (C)**
`report.py` 290 and 312 to 313: with AGAINST the page still prints "how it may be named: a short on new perpetuals".
*Repair:* only for CONFIRMED and WORTH WATCHING; else "no find, no name".

**6. A promise the page does not keep. (R)**
Plan, section 6, WORTH WATCHING: "It is no proof and the page says so." No such words in `report.py`. The same for step 1 ("a pass is no evidence") and for section 8 ("its figure is not the claim").
*Repair:* three fixed sentences in `page` and `write`.

**7. Sentences of the plan. (R)**
- Section 1: read by other rules "never for coins in their first 60 days". Wrong for the book of spot against perpetual in `coin_premia`, which asks for a median of 30 days only. Write **30 days**; that still covers the week of the rule.
- Section 3, pause: "closed at the first traded price after it, **whatever it is**" against section 10 (at or beyond the level it is a forced closing). Section 10 goes first, but cut the three words and add "see section 10".
- Section 7, money: 3.6% there, 3.5% in the table above.

### Still open to whoever runs or reads it

- **Whether the read is ordered at all.** "On the head's written order" lets him look at the size of step 1 first. Add: *"If both conditions hold, the read is ordered. If the head does not, he gives a reason that does not lie in the figures of step 1."*
- **What follows a word.** Only WORTH WATCHING has a next step. Add: *"CONFIRMED: recomputation by the checker, then to the owner. NOT SHOWN and AGAINST: closed; no other version is tried on these years."*
- **Which figure counts if the checker's differs.** Add: *"If his word is another one, the weaker word stands until the difference is explained."*
- **"Once"** hangs on a file in the store. Whoever deletes `step1.json` or points `QUANTDESK_STORE` elsewhere runs it again unseen. Low weight, since nobody does it by mistake. Cheap: refuse also when the page of the step lies in `notes/` or the register has its row.

### Checked and sound

- **Thirteen figures worked out on paper agree with the program (C):** a case with entry 200, exit 150, funding of both signs, one of the ten up 10% and paying (net 25.6353%); twice the costs; 10 bp and twice the spread; the short alone; a level lowered to 171.43 by 20 points of funding paid, touched at 171.44, not at 171.42; the whole stake booked, entry costs only, a payment at the end of the hour not charged to the ten; a pause with payments in it.
- **Read line by line:** signs, no payment at the fill and one at the exit, ten sold in the next bar, holes before pauses, end after five days, costs once a side, "before costs" with funding, D1, D2, error with G/(G-1) and p with G-1 (recomputed), the order of the four words, both comparisons, order and places of the account, loan at (1.5 + f) / 1.05, crash hour.
- **Later knowledge (R):** cases, ten and account use nothing after 00:00 of the decision. Comparison 2 looks up to 45 days ahead, as the plan says, and touches only the name.
- **Files of 2025 (C):** refused before opening without freeze, step 1 and row; December 2026 always. A changed or new file in the program folder is refused.
- **The quant's 48 tests pass here.** Names in Chinese letters print without fault.
- **Not checked:** `build read` and step 2 on real files, and the count of 282 cases by my own program (I had 284 with the earlier list of names).

**Stands with these limits:** the chance to pass stays at 42 of 100 at the size on record and 13 at half of it.

---

*What follows is the first attack, on the plan as it was before the repairs. Its points 1 to 11 are answered in the plan.*

29 December 2026. **C** computed by me, **R** read, **S** suspected or from memory.
Scripts in `scripts/research/center/crypto/skeptic/`: `r02_names.py`, `r02_counts.py`, `r02_errors.py`, `r02_funding.py`, `r02_climax.py`.

**Verdicts**
- **`cr_new_perp_short`: freeze after these repairs** (points 1 to 8 are needed, 9 to 11 are wording). No fatal fault found. But the head must know before he freezes: the chance to pass at the size on record is about **43 in 100, not 50**, about 31 if the later coins scatter 1.25 times as far, and 13 at half the size.
- **`cr_climax_short`: do not freeze.** The lead's stop is right. I know no fair form with 50 chances in 100.

**Seen of outcomes:** nothing. No mean, sign, share of wins or share of forced closings of a case was computed or printed. Of 2025 and 2026 only names, months and kinds of files in the plan folder were opened. To be logged by the lead (`trials.csv` is not mine): counts, centred scatter and chances from the five scripts.

## Plan 1, worst first

### 1. The chance to pass is overstated for the crowd that is judged (C)

The table draws the read from all cases of 2023 and 2024, of which 42 in 100 were known coins. The read holds 12 known names among 273 (`names.csv`). Drawn from the new coins of 2023 and 2024, centred again by year, with the plan's own test (t with G-1, factor G/(G-1)):

| True effect before costs | Plan: read; both | New coins only: read; both | the same, scatter 1.25 times |
|---|---|---|---|
| 3.9% | 55; 50 | **46; 43** | 33; 31 |
| 3.3% | | 36; 32 | 28; 25 |
| 1.95% | 20; 15 | 18; **13** | 16; 11 |
| costs only | 6; 3 | 7; 3 | 5; 2 |

"Both" is the read times step 1 (93, about 90 by my guess, 71, 40), since the two share no case. With 210 cases instead of 265: 40 and 16 for the read.

- **D2 is costed as if the coins did nothing four weeks later.** If half of the effect is still there on days 30 to 37, step 1 passes 77 instead of 92 at 3.9%, and both steps 40 instead of 48 (all coins). If all of it is there, 50 and 26. The record has young coins falling behind after day 7 too (K3, day 7, held 7: -3.8%).
- **Where the size comes from cannot be redone from the text.** I get 3.9 only with 2.25% for known coins (half way between 3.9 and 0.6) and 5.5% for new ones. The line that resembles the judged crowd is "new spot coin" alone. By year against like coins it reads -8.3, +5.3, -6.2 and **0.0 in 2024** (`tests.csv`, line 124). Weighted by the plan's new coins of each year (15, 7, 36, 90) that is 2.1%.
- No line on record fits the 155 names that never had a spot pair.
- **What speaks for the plan, and it does not say so:** K3 filled a whole day later (`readings.py` line 94: close of the next daily bar), so the record is of days 3 to 10. With the early fill, near the plan's 01:00, the known and the new coins are at **-5.8% and -5.6%** (`variants.csv` lines 128 and 124). So 3.9% is a fair *full* size. The attack "3.9 is too high because it is against the mean coin" fails: for new coins the figure against Bitcoin is larger, -5.8%.
- **My own sizes: full 3.9%, half 1.95%.** With a quarter weight on the full size, a third on half and the rest on nothing, about 15 chances in 100 to end as SHOWN.

**Change** section 7, first table, and the sentence "Assumed size". Proposed: *"Assumed size: known coins 2.25% (between 3.9 against like coins and 0.6 against Bitcoin), new coins 5.5%, by the cases of development 3.9%. The new coins of 2024 alone showed 0.0 on record, and 155 of the 273 judged names have no line on record. Drawn from new coins only, the read says SHOWN in 46 of 100 at 3.9% and in 18 at half; both steps 43 and 13; with 1.25 times the scatter 31 and 11. If half of the effect lasts to days 30 to 37, D2 takes about eight more at the full size."* The head then writes his reason for a test under 50 (handbook, section 4, point 5).

### 2. A forced closing costs the whole stake, and its price moves with the funding (R, S)

- At 1.9 the plan books a loss of about 90% plus costs. When the exchange closes an isolated position, what is left of the margin goes to its clearance fee and insurance fund (S, memory of Binance's rules). **The honest booking is -100%.**
- 1.9 is a fixed price in the settings, "funding paid included" only caps the loss. Funding is taken from the margin, so the closing price falls. With a maintenance margin of 5%: price / entry = (2 + funding received or paid) / 1.05. After 20 points of funding paid it is 1.71. Of 288 cases of development seven have a funding sum more than 5 points from the middle, three of them more than 10 (C, centred). At 2% an hour a day takes 48 points.
- 1.9 matches a maintenance margin of 5.3%; 1.45 with a loan matches 3.4%. With the same 5% it is 1.43.
- The exchange uses the mark price, the plan the highest traded price. That is on the harsh side in a spike. It should be said.

**Change** "Forced closing". Proposed: *"The short is closed by the exchange when a 5-minute high, from the first bar after the fill on, reaches entry x (2 + f) / 1.05, with f the funding received (+) or paid (-) until then as a share of the stake. The whole stake is then booked as lost, funding received before included. The ten coins are sold at the close of the next 5-minute bar. If this and the exit fall into the same bar, the forced closing counts. With a loan: (1.5 + f) / 1.05. Traded prices stand in for the exchange's mark price."*

### 3. The name of a SHOWN is given away by a coin toss (C)

It hangs on the sign of two mean leads. If the effect is wholly one of young coins, so that the lead over the same coins four weeks later is truly zero, the lead comes out above zero in **71 of 100** SHOWN results (56 at an effect of 6%), because it shares the cases with the result. The page would say "new perpetuals" when nothing speaks for it.

**Change** the bullet "The name of a SHOWN". Proposed: *"'On new perpetuals' may be written only if the mean lead over both comparisons is above zero with a one-sided p of at most 0.05 each, clustered by week. If a lead is above zero without that, the first sentence reads 'a short on new perpetuals paid; whether that is more than a short on young coins (busy days) is not shown'. If a lead is zero or below, it reads 'a short on young coins' or 'on busy days'."*

The same in section 6: D2 also stops by chance (4 of 100 beyond D1 at the full size, 9 at half). Replace *"If D2 fails, the finding is 'young coins do badly'"* by *"If D2 fails, a lead of the first week over a later one is not seen, and nothing is read."*

### 4. What would expose a false SHOWN is printed in development only (C, R)

"Without the busiest week", "without the three best", "costs twice", "a day later" stand under step 1. Section 6 names nothing of the kind for the read.
Ways to a wrong SHOWN: the week of 10 October 2025 (29 names of October 2025, those of early October open in the crash, when exchanges closed winning shorts by force, S); the ten coins rising rather than the new coin falling; funding received; a price in the wrong unit.
How far one week can go: net effect zero, eight cases of one week 20 to 60 points better: SHOWN in 10 to 11 of 100 instead of 6. **The error by week holds this off well; it is not a hole, only a reader's doubt.**

**Add** to step 2, one line, no verdict: *"Printed next to the verdict: the mean split into price of the short, price of the ten coins, funding and costs; and mean and p without the week that adds most, and without all cases open on 10 October 2025."* Also *"All lines printed in step 1 are printed in step 2."*

### 5. A hole in the files, a pause and an end are three things; the text knows two (C)

- **Files are missing.** SOL, XRP, LUNA, SAND, FTM and MANA have no bar for 72 hours from 26 February 2022, SOL, XRP and LUNA none for 48 hours from 1 April 2022, while the market ran on. These are legs of the ten. By the text they are "a pause: closed at the first price after it".
- Development: 6 of 284 new coins have an hour without a trade while held (BTCST 23 hours, five by one missing hour of 28 October 2024), one of them in the hour of the exit; 57 of 2,840 legs of the ten.
- **Contracts that ended go on in the files** (found in crypto-r01). A bar is not a trade.
- LUNA ends in May 2022 inside a basket: the sentence on ends does not say that it holds for the ten too.

**Change.** Proposed: *"Traded means volume above zero. The three rules hold for the short and for each of the ten. No trade from some hour to the exit: ended if no trade follows within five days, closed at the last traded price, twice the half-spread. Else a pause, closed at the first traded price after it. An hour that is missing for Bitcoin or for three or more of the ten at once is a hole in the files: the last price stands. Every case with one of these is listed."*

### 6. Funding: missing is not zero (C)

ICP, TLM and BNX have no funding payment in the store for their whole week, and the first month of JUP has no file. The loader writes 0. For the 273 names of 2025 and 2026 the files of the first two months exist (names only).
At the fill (01:00) and the exit no payment fell in 2021 to 2024: 118 cases paid every 8 hours, 160 every 4. With hourly payments in 2025 and 2026 every case has one at both stamps, and the text is silent.

**Add:** *"A payment at the stamp of the fill is not charged, one at the stamp of the exit is. Payments are kept at their own stamp and never rounded to one an hour. A case without a funding file is shown and counts in the main figure with 0; the figure without such cases stands beside it."*

### 7. The list of names: later knowledge touches 54 of 273 names, and names alone can show it (C, R)

- The exclusion works only on contracts first seen from December 2025 (`config/crypto_archive.yaml`, `um_shares_listed_from`; `crypto_archive.py`, `drop_shares`). **219 of the 273 names are free of it.**
- Of the 54 others, 35 stand on a list written from memory on 25 December 2026, 7 had a spot pair in the same month, and **12 were saved by a spot pair of a later month** (BREV, NIGHT, ZKP, MEGA, ZAMA, OPN, ROBO, AIGENSYN, GENIUS, OPG, 牛来, PREDICT).
- Direction (S): coins that later earn a spot pair did well, real coins that nobody recalled probably did badly. Both work **against** the short. The hand-made list can lean either way: one remembers coins that moved. I do not think it can produce a SHOWN.
- **Reused tickers.** PUMPUSDT exists from April 2025, its old contract was renamed in July 2025, and PUMPBTCUSDT begins in June 2025. So PUMPBTC is the April coin under a new name (S) and is counted as a second new perpetual, while the coin that took the ticker in July is missing. The coin that took LIT in December 2025 is missing in the same way, BOB of November 2025 as "not the first".
- "The first perpetual" means the first against USDT. Some coins of 2022 had one against BUSD before (S).

**Add:** *"Printed beside the read, no verdict: names first seen to November 2025 only (219), which no later knowledge has touched."* In `names.py` add `"PUMPBTC": "PUMP"`, and say in section 2 that new coins under an old ticker (LIT, PUMP, BOB) are lost. Do not add them by hand now.

### 8. The account cannot pay five cases after its first loss (R, C)

Five cases at 2,500 short and 2,500 long are 25,000 dollars, all of the account. After one forced closing the fifth case is not "fully paid". Two programmers will differ: skip it, shrink it, or go below zero.
In development at most ten cases were open at once; five places took 261 of 284. 2025 has about twice as many names a month.

**Add:** *"A case is taken only if free money covers both legs in full; else it is skipped and counted."* The claim is about all cases, so write next to it: *"The account holds only part of the judged cases; its figure is not the claim."*

### 9. Comparison 2 has no unique answer (R)

"The nearest day" reads as nearest in time; the code takes the smallest sum of |log2 of the volume ratio| and |difference of the move| / 5 points. The order in which cases choose decides who gets a day. For cases of November and December 2024 the 45 days reach into 2025.
**Proposed:** *"Nearest = smallest sum of |log2(volume ratio)| and |difference of the day's move| / 5 points, ties by date, then symbol. Cases choose in order of decision, then symbol. Only days whose seven days end inside the period at hand. Entry, exit, forced closing and the ten coins as for a case."*
Comparison 1: *"the lead is taken over the cases that have both."*

### 10. The ten are not "ten large coins" (C)

They are the ten most traded, and that includes what is hot: TRB in 41 cases, SATS 30, REEF 11, STORJ 10, NEIROETH 7 of 284. Of 2,880 legs, 534 were not among the 20 most traded of the last year. The rule is clear and uses nothing later, so keep it. Change the words: "Does the coin fall behind **the most traded coins of the month**", and "hedged with large coins" wherever it stands.
On whose costs: half-spread of the ten is a flat 1 bp in the code, "own mean of twelve bars" in the text. Say which.

### 11. Small ones

- "Cost at the exit": say that the exit uses the twelve bars that end at the exit. The measured half-spread of the fill is known only after the hour. That is a cost, not a signal, so it is no look-ahead.
- Costs with 48,000 dollars of book, as charged in all of the read: 20 (fees) + 10.6 + 2 (spreads) + 2 x 2.6 (impact) = **0.38%**, not 0.33% (C).
- Week = Monday to Sunday by the moment of decision, UTC. A decision at Monday 00:00 belongs to the week that begins.
- 23 of 288 cases have no 5-minute table in the store of 2021 to 2024. The raw files exist, so the program must read those.
- Of ten legs of 250 dollars the one in Bitcoin can be off by a fifth, because the smallest step there is a thousandth of a coin (S). No effect on the claim.

## Attacks that failed

- **First full day.** All 288 cases: the calendar day after the first bar. Text and code agree in every case. One case lies within 10% of the volume floor.
- **Look-ahead in the rule.** Day, volume, the ten coins and the order of the account are known at 00:00. The new coin is never among its own ten.
- **Error by week.** 223 of 284 cases share days with a case of another week, so I expected too small an error. It is not: week 1.95%, two weeks 1.57 to 1.68, four weeks 1.42, overlapping pairs 1.76. For new coins of 2023 and 2024: 3.5, 3.3, 3.4, 3.0. Clustering by week is the careful choice. (Centring within years shortens the errors of long blocks a little.)
- **The test at no effect** says SHOWN in 5 to 7 of 100. Lopsided cases and few weeks do little harm.
- **Whole weeks drawn again**, centred within year and kind: right. Drawing whole months gives 52 instead of 52 at 3.9%, and 10 instead of 20 at half the size.
- **265 cases:** 273 names, 288 of 300 had the volume in development. Fair. But 232 of the 273 names are of 2025: the read is mostly one year.
- **Leak of `r02_power.py`:** mended. The selections are centred again (line with `q.assign`) before both draws; the later cases of plan 1 are centred by year and kind.
- **Earlier reads.** `coin_neutral` and the book on America ask for 60 daily closes. The desk's own test of young perpetuals stopped on 29 December 2024. For the pairs of `coin_premia` I did not check the age.
- **Paid in full at a new contract:** a stake without a loan is always allowed (S, memory).

**`cr_new_perp_short`: stands with these limits.** A NOT SHOWN will be the likely end even if the effect is real, and will say little.

## Plan 2: the page on the climax short

**Figures checked against the tables (R):** -60 and p 0.011, 5,993 cases (`recheck/events.csv`); -70, p 0.008 (`run1`); -54 on perpetuals (`variants.csv` line 81); -73 for the events alone; -38 `plain_mean`; -36 and +60 at 72 hours (`after_events.csv` line 30). All right.
**The weights (R):** right. `stats.py` line 90 and 195: mean of a week times min(cases, 10), and B3 is not pooled.
**Costs:** 2 x (5 + 3.3) + 2 x (5 + 1) = 29 bp. Right.

**Two sentences go too far:**
- *"In busy weeks, where most cases lie, there is less of it."* The table does not show it alone. -36 stands on 7,696 cases, -73 on the 5,993 with a like move to compare. And every week alike is also smaller (-38 against -60), so quiet weeks have less too. Proposed: *"Counted case by case it is half as large; why is not known."*
- *"What an account had on record"*: the account would have been on perpetuals from 2021, the -36 is spot and has 2020 in it. Proposed: *"the only figure on record that counts each case alike (spot)"*.

**Is the stop right? Yes (C).** Error by week 32 bp in development and 39 bp in a read as large as 2023 and 2024. For 50 chances in 100 over both steps:

| Form | Net effect needed | Before costs of 29 bp | Before 22 bp (hedge kept as one position) | Chance at 36, 54, 73 bp, costs 22 |
|---|---|---|---|---|
| every case | 66 | 95 | 88 | 7, 17, 35 |
| first ten of a week | 70 | 99 | 92 | 6, 16, 32 |
| first two of a day | 67 | 96 | 89 | 7, 17, 33 |
| first of a day | 82 | 111 | 104 | 6, 13, 25 |

The largest figure on record is 73, and its weights cannot be traded: how many cases a week will have is known at its end. The short without the hedge had the wrong sign on record. **There is no fair form that passes.** A cheaper hedge or a loan does not change that.

**`cr_climax_short`: falls before the freeze, for lack of power after costs, not because the warning is refuted.** The knowledge base entry should say so.
