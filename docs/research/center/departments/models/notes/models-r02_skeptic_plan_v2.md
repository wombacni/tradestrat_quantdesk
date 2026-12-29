# models-r02, the skeptic on the plan `ml_coin_week_rank_v2` (second draft: one net position a coin)

29 December 2026, before any figure of version 2. **Verdict: STANDS AFTER NAMED REPAIRS (1 to 6 before the freeze; 7 to 9 are lines of text).**
The rule of the stakes is sound. What is weak is the read: as written it can hardly ever confirm, two lines about the verdict are not true, and four places leave the reader a choice.

*Measured* = `scripts/research/center/models/skeptic/r02_v2_plan.py`: chances drawn from the saved daily series of the **first** version (weeks in blocks of four, 102 weeks, 20,000 draws), and counts over **all** coins of step 4, never a fifth. *Read* = plan, code. *Judged* = reasoning. No return of version 2 was computed and nothing of 2025 or 2026 opened. The code of version 2 does not exist yet; this note does not cover it.

## Faults, by weight

**1. The read can hardly confirm, and section 6 does not say so.** *Measured.* The table there gives the first condition alone. With the rest book asked for half of the return:

| Assumed truth in 2025 and 2026 | p met | **CONFIRMED** (p and rest) |
|---|---|---|
| **2022 to 2024 comes again, unchanged** | 74% | **14%** |
| 73% of it | 52% | 12% |
| Ratio 0.8, rest a third of the return | 37% | 10% |
| Ratio 0.4, rest a third | 16% | 5% |
| Ratio 0 | 5% | **2%** |

- The rest was a third of the return in the first version. A condition of one half then fails four times in five *when the p is met*. The better the book does through its known part, the surer it misses.
- That is no reason to soften the condition: it guards the only claim worth having. But "NOT SHOWN" is then nearly the only answer a good book can get, and it would say nothing about whether the book made money.
- *Repair:* print this table beside the other. Say in the section on verdicts that a book that earns through the eight signals alone ends as NOT SHOWN by design. The head orders the read knowing 14%, not 41%.

**2. "No condition is lost" is not true.** (section 5, reading of the first plan) *Read, measured.*
- The first plan asked p of the main form **and** a safe form above zero, with a cap and closing at 36%. That form lost 25.6 of 40 points in 2022 to 2024. It is gone. The stakes form being above zero does not replace it.
- *Size:* if 2022 to 2024 came again, the safe form would be at zero or below in 3 of 100 cases in which p is met; at a true ratio of 0.4 in 26.
- "Lost stakes and scaled parts can only cost" is false case by case: of the coins that pass 1.905, 20 to 31% end the week above twice the entry price, where the lost stake is the smaller loss. On average it costs.
- *Repair:* "One condition of the first plan, the safe form above zero, falls away, because nobody would hold that form. This makes a pass a little easier." Drop the word "only".

**3. The proof of the loader proves the past, not 2025.** (section 5, tables) *Read.*
- Rebuilding October to December 2024 cannot show what is new from 2025 on: spot stamps in microseconds (`crypto_archive.to_utc` handles them, the rebuild never uses that branch), renamed coins, new contracts, products that are no coins (the list `not_a_coin` was made from memory).
- `tables.refuse_jumps` **stops** at each jump beyond threefold until a person lists it as a swap or as a real move. The plan has a mechanical rule. The two collide in the middle of the read, and the person who decides then has seen the jump.
- "A pause" has no length. In `coin_neutral` it is one missing hourly bar (`crypto_raw.py`, line 64).
- *Repair:* (a) a test on a made-up spot file with microseconds; (b) after the read is entered and before any figure: closes and funding of the new perpetual tables against `nl_results/coin_neutral/panel`, which other code cut for the same days, with a stated tolerance; (c) "pause = at least one hour without a trade; the list is filled by the rule alone, for spot and perpetuals; no jump is judged by hand"; (d) products that are no coins: rule and date of the list before the read.

**4. A network cannot be fitted twice with the same result.** *Read (leak test of the first version).* The same fit repeated agreed only 0.835 with the stored one; from a start moved by a ten millionth 0.69. So a second try gives another book, and nobody could tell a repeat after a crash from a repeat after a look.
- *Repair:* the first complete set of forecasts counts. Its hash and time go into the register **before** any outcome of 2025 or 2026 is joined to it. A fit that breaks off is repeated and listed. Forecasts and figures are two programs.
- Say also on which table equal scores are put in random order (step 3): "all decisions of the read, all columns of the new forecast file, one call". Its shape changes the draw.

**5. A stake can still lose more than itself, or lose nothing, at a pause.** (steps 5 and 11) *Read.* The closing is tested with the high of the hour. A position that leaves at an **open** is not tested.
- *Case:* short at 10, no trade for some hours, next open at 24. The part is due and is paid back "in proportion": minus 40% of the stake, taken from free money. The other way round: the jump is beyond threefold and follows a pause, so the plan ends the old coin at its last close, and a short that lost everything is booked as no loss.
- *How often:* in 2022 to 2024 one open lay more than 25% above the last close, after a pause, and the largest was 1.30. Rare, but the read has unknown coins and 10 October 2025.
- *Repair:* test the limit at every open first, before anything is paid back. If a position is held through a jump that the rule calls a new unit, list it and give the figure once more with the jump booked, as `coin_neutral` did. If the two disagree on the verdict, the worse one counts.

**6. The money rule needs three exact sentences.** (steps 8 and 11) *Read.* Two programmers would differ:
- *Closing:* "the position's remaining value (stake, open gain or loss, booked funding) becomes zero in that hour, no fee." "Whole stake lost with the funding" can be read as the stake **plus** funding already paid, which books that funding twice.
- *Scaling:* the size of a net change does not move evenly with the share of the new part, because a new short can shrink an old long and *free* money. Say "the largest share between 0 and 1, by halving; 0 if none fits", and that decreases without the new part come first.
- *Step 6:* "the whole book is at most as large as the account" holds at entry only; after losses the stakes at entry exceed the equity. The true rule is the one in section 4: free money never below zero.

**7. Monthly fits in the read.** *Judged from the quant's times.* 24 fits of five networks each are some ten hours, for a line without a claim. [Lead, 29 December: wrong figure. The monthly schedule only updates the January network; by `fits.csv` about two hours. The second reason decides.] It also offers the reader a prettier number: monthly looked better in development. *Repair:* leave it out.

**8. The check.** *Read, measured.*
- The money half is almost known: half of the first version is 20.1%, only the lost stakes are open. *Over all coins:* 0.4, 0.5 and 0.8% of coin-weeks pass 1.905 (2022, 2023, 2024). Against holding on, a stake rule costs a book with half the equity short about 1.6, 4.1 and 2.1 points a year. So **about 17 to 18%**, not "about 20 less something". Below 15% is unlikely.
- "Below 15% the head decides" is no gate: no figure stops anything. Say so, or name what would stop it.
- The handbook asks for a second person's recomputation before a read. The plan names none for version 2. *Repair:* the reader rebuilds the check on 2022 to 2024 with own code for steps 6 to 12, and the read starts only when both agree to a stated tolerance.

**9. What a reader could take from the page that is false.**
- *The override is half told.* The first plan's section 8 also says **"the read stays closed"**, and its falsifier says "STOP, no read". Version 2 overrides that as well, and it is the weightier sentence. Quote both.
- *"Too close to the hurdle"* fits hurdle 2 (14.6 against 15). Hurdle 5 was missed by far (32% against 50%), and version 2 cannot change it. One sentence beside the quotation.
- *"No third version ... the line is closed":* the first plan promised the same. Write whom it binds: head and department; the owner may decide otherwise, and the page would say so.
- *"Kept 13% to 20% of 40% a year"* reads as a fifth of it. Write "13 to 20 of 40 points".
- *"Left the first version with more than the failed book on the same signals":* not shown. The lead over the known part is +10 points, 95% -11 to +30.
- *"5% is the strict choice":* not for 2026. The same note shows 8, 10 and 16.7% on some contracts at the end of 2026, with slices unread. It moves the limit only from 1.905 to 1.71. Write "at or above every rate seen to 2025".
- Amendment A13 (2) asks for a deflated Sharpe ratio over all trials of the line. The plan counts trials but does not name the figure.

## My odds

**CONFIRMED 4, NOT SHOWN 51, AGAINST 45** (judged: true ratio around 0.1 with a spread of 0.5, the rest a third of the return with a spread of its own; the drawing gives 3.9% and 45%). The lead's 7 is a little kind, because it was made from the first condition. AGAINST at 45 is fair.

## Attacked and not broken

- **(2 + f) / (1 + m), and -f / (1 - m) for a long:** right, sign of f included. At the limit 9.5% of the stake is left and is given away: the strict side.
- **Can the stake go below zero inside an hour?** Not through funding: at most 9.5% is left at the limit, the largest single rate in the tables is 3%, on 1.9 times the entry that is 5.7%. Costs of an exit (largest half-spread 1.9%) fit as well.
- **The engine test** (no closing, no limit on free money, E / 42 a side, first version's days to 1e-9) is sharp: a wrong sign, a missed cost or a netting fault shows. It says nothing about closing and free money; for these the hand cases must cover increase, decrease, change of side, closing with paid and with received funding, and scaling with an opposite old position.
- **"Rest at least half" when the return is small:** no problem. With the p met the book has made at least about 13% a year at this size, so half of it is a real amount.
- **CONFIRMED under a true ratio of 0:** p alone 5.2%, all together 1.7%. Below 5%.
- **Moving the p to the stakes form:** fair. Half the size leaves the ratio as it is, and the form is the one that would be held.
- **716 days, power table, costs of 4.2 points, 41 of 100:** they add up.
- **"The lower return counts" and the pooled line** are gone with the correction; nothing of my attack on them is left.

**Stands after repairs 1 to 6.** The code needs its own look before the freeze.

---

# Fifth draft and engine

29 December 2026, before any figure of version 2. **Verdict: FREEZE AFTER the six lines below, all text, and after part 2** (the run, the raw loader and the two programs of the read, which I have not judged).
*Measured* = `skeptic/r02_v2_engine_cases.py` (made-up coins), `skeptic/r02_v2_words_check.py` (the drawing once more, first version's days, another seed), the quant's 48 engine tests run by me. No return of version 2 on real data, nothing of 2025 or 2026.
The engine was still being edited while I read it (leverage was added). My line-by-line reading and my cases hold for the file with SHA-256 `c9514988182f...`; any later change needs a look at the difference.

## Lines to settle before the freeze

1. **WORTH WATCHING and the end of the line contradict each other.** The word leads to a simulated book; the paragraph "After the read" says that anything but CONFIRMED closes the line. Say: "closed for research in every case but CONFIRMED; with WORTH WATCHING the unchanged rule may still be put before the owner as a simulated book."
2. **Holes and jumps: which rule comes first?** A hole filled from spot is no longer a pause, so the order decides whether a coin is split. Say: "holes first, then jumps, on the filled tables."
3. **The first program must not print the choosing loss of a fit.** The January 2026 fit is chosen on days of 2025; its loss is a figure about outcomes, and it is seen before the hash is entered. The second person named this (his part D, 2); the plan's table does not.
4. **Two bookings of the engine are not in the text.** (a) Funding that asks for more than a position is worth takes only what it is worth (counted as "funding beyond the stake"). (b) Free money can also fall below zero when what goes out is worth less than its costs; step 8 names "one exception".
5. **"Together would have confirmed in 14 of 100 cases"** is my figure for the p and the rest book alone. With the safe form and the p without two days it is lower. Write "in at most 14".
6. **Small ends:** the tables are cut at 1 December 2026, 00:00, and "never trades again" is judged there; the funding stamp of that instant lies in the December file and counts as zero; the random order uses "all decisions the forecast file has" (hours of a standstill are missing); the check's Sharpe ratio for WORTH WATCHING is the unrounded one of the quant's run; the number of trials behind the deflated Sharpe ratio is stated.

## 1. My nine points

| | | |
|---|---|---|
| 1 chance of a yes | met, differently | one claim, four words, a full table of chances. The claim shrank with it, and the plan says so |
| 2 "no condition is lost" | met | the dropped conditions are named, "that makes a yes easier" |
| 3 proof of the loader | met in the text | microseconds, comparison with the panel before the fits, no jump by hand. The code is part 2 |
| 4 networks do not repeat | met | first complete set, hash and time first; line 3 above is what is left |
| 5 loss at a pause | met | open tested first, jump booked in a second run, the worse verdict counts |
| 6 money sentences | met | but for line 4 above |
| 7 monthly fits | met | left out |
| 8 the check | met | 17 to 18%, "that is no gate", a second person with own code |
| 9 honesty | met | all three sentences overridden are quoted; hurdle 5 stands beside "too close"; whom the promise binds; 5% and 2026; deflated ratio |

## 2. The four words

- **Order complete, no gap.** At or below zero: 1. Above zero: 2, else 3, else 4. A result with a small p that is zero or below without the two October days falls to 3 or 4, never between.
- **Open to choosing afterwards? No,** once line 6 is in. The fee, the half and the three coins are fixed, and "three best coins" has its definition in the first plan.
- *One loose thread, small:* CONFIRMED does not ask for the three coins, WORTH WATCHING does; and WORTH WATCHING does not ask for the two October days, CONFIRMED does. *Measured:* 2 to 3% of the CONFIRMED draws are gone without three coins, 2 to 3% of the WORTH WATCHING draws without their two best days. No change of rule needed; **print both figures beside either word.**
- **The claim is as small as it now is:** "this form made money after costs, not that the learning did", at the top, and a first line if the rest book makes less than half.
- **The two plain sentences are there and right:** 12 of 100 with nothing left (4 + 8), AGAINST at 47 the likeliest single outcome.
- *"No evidence by itself"* is a touch too strong. With half left the word comes about twice as often as with nothing left (18 against 8). By my own beliefs a true ratio of zero or below has a chance of 42% before the read, 16% after WORTH WATCHING, 7% after CONFIRMED. "Weak evidence" is the honest word. No condition of mine.

## 3. The table of chances

**Sound; my own run gives the same figures.** I looked for what makes CONFIRMED look easier and found nothing that matters:
- *Halving, scaling the mean by coin, 25 blocks:* right. Starts do not wrap round, which lowers the mean by 0.7 points a year: against us.
- *Lost stakes as a constant:* leaves out their swing. At 0.4 to 0.8% of coin-weeks this is small beside 14.6% of volatility.
- *Two best days for the two named ones:* harder than the plan; it never decides.
- *Judged row:* uses my 0.1 and 0.5 as I meant them.
- What the table cannot show: the draws have the swings of 2022 to 2024. "All left" is not a forecast; the page says so in its next lines.

## 4. "What the reader may not decide"

Closes what decides a verdict. Still open are lines 2, 3 and 6 above. Below 99.9% agreement the read stops and goes to the head: good, since no figure exists then.

## 5. Leverage

Prices right: (1.5 + f) / 1.05 = 1.429 and (0.5 - f) / 0.95 = 0.526, f as a share of the value at entry. My cases: short lost at 14.29 and alive at 14.28, long lost at 5.26 and alive at 5.27, entry 10. Labels honest: "without any forced closing", no gate, not chosen afterwards.
*Wish:* one sentence for the owner that twice the size doubles gain, swing and loss alike, and that it leaves the Sharpe ratio where it is before lost stakes.

## 6. The engine against steps 6 to 12

**Nothing does something else than the text, but for the two bookings of line 4.** All figures below were worked out first; expected and engine agree to 1e-9, 15 of 15.

| Case (entry 10, half long, half short) | Equity expected and found |
|---|---|
| Part due at an open of 19.06, above the limit | 0.500: lost, not paid back |
| The same at 19.04 | 0.548 |
| Funding -2% before, open 18.86 and 18.84 (limit 18.857) | 0.500 and 0.548 |
| Funding +2% before, open 19.22 and 19.24 (limit 19.238) | 0.549 and 0.500: the funding goes with the stake |
| One stamp asks for 0.095, the stake is worth 0.05 | 0.500, counted |
| Change of side with a scaled new part | share 0.776471, new entry at 5.00; 0.745455 |
| Two parts at 10 and 12, pause, back at 60 | 0.5125: the pooled stake, no more |
| Nothing free, the short is lost, the long pays its own exit | share 1 / 1.001; 0.499001, free money never below zero |
| Lost, then the coin never trades again | 0.500, not booked twice |
| Leverage: four cases of section 5 | as there |

- The comparison with the first version (no closing, no limit) and the hourly sum are tested by the quant to 1e-9 on random markets; I ran his tests on this file, 48 passed.
- *To watch in the check, no fault:* how often and how far free money is below zero. The plan sets no size at which that would be one. If it is more than a few cases or more than 1% of equity, "nothing borrowed" is not true and the page must say it.

---

# Part 2, before the freeze

29 December 2026. **Verdict: FREEZE AFTER the five lines below.** Four are text; line 3 needs a small program of its own or the word "reported only". No fault found that moves a figure.
*Measured* = `skeptic/r02_v2_rehearsal.py`, `r02_v2_rehearsal_inputs.py`, `r02_v2_quality.py`, on real files to 31 December 2024: counts of differences and of gaps in the data, no return. *Read* = plan (seventh draft) and the nine programs. Nothing of 2025 or 2026 was opened or listed, nor the panel of `coin_neutral`.
Files judged (SHA-256, first 12): books 99787b821b55, engine 812d961f3b9d, fits dc8c85406c42, raw a4470e9d2301, read 570544cda9b1, run 6b3931a7a61d, settings ee1900c20751, tables 2ec946b20de8, verdict f527c51c1c43. The engine changed since part 1 (reasons for money below zero); my 15 cases still agree.

## Lines to settle

1. **What a STOP allows** (the head's question, below). Write: "After a STOP two ways are open. (a) The fault is in our tables: the code is mended, the text of the plan stays, the code is frozen again, and everything begins anew. (b) Otherwise the read ends without a figure. The limit is not moved, no contract and no day is taken out by hand."
   - The entry in `locked_reads.csv` hangs on the hash of the plan's text, and `enter` refuses a second one. **After the read is entered not one letter of the plan may change,** or the read cannot go on. Say so.
   - If the panel is the side at fault, the program cannot go past the stop. That is (b), unless the head names another way *now*.
2. **After any mend of `v2_raw`, `v2_tables` or `v2_fits` the folder `read/` in the store is set aside as a whole.** The programs do not see to it: finished tables are taken again if `done.json` lies there, finished fits are found by name alone ("2025_M1"), without a mark of code or data. A mended loader would go on with the old tables.
3. **Seven counts for what the comparison does not see,** made on the new tables before the second program starts, with the limits of the table below. Over a limit: the same STOP.
4. **A run that dies after its rows.** `register` writes return and word of every form to `registry.csv` and `trials.csv`; only then `save` writes the files. If it dies between the two, a repeat knows nothing of the first word, since `earlier` reads `run_*/result.json` alone. Write: "A word that stands in `trials.csv` counts as a verdict, also without a result file."
5. **Three sentences the code does not keep.** (a) "`LOCKED_FROM`, `DEV_END`, `walk.end` are changed": only `crypto_base.readings.LOCKED_FROM` is; the others are not asked. (b) "A fit that breaks off is repeated and listed": `fits.csv` is written anew at each start and holds no broken fit; what remains is the row "started again" with its reason. (c) Inputs of the last 17 days that differ between the old and the new way are printed, but nothing follows. Write: "expected none; any other number is reported to the head before the books."

## 1. The comparison with the panel

**Can it stop wrongly? Hardly.** Both sides take raw closes of the same symbols; no joined coin changes the unit (I looked for one: none has two checked symbols). A stamp after the last trade of a dying contract differs, one day a contract.
- 0.1% is narrow in one way: *judged,* with some 500 contracts one contract that is wrong all the time is 0.2% and stops the read. That is right.

**Can it pass wrongly? Yes, easily,** for all it does not look at:

| Not seen | Why it matters |
|---|---|
| **Everything of spot** | eligibility, most inputs, volatility, beta |
| Opens of the perpetuals | every fill |
| Highs and lows | every closing of a stake |
| Half-spreads, volumes, positioning | costs, eligibility, inputs, three of the eight signals |
| Funding that is missing in the archive | both sides book zero and agree |
| A fault of `crypto_archive.py` | both read through it |
| Days that one side lacks | listed, not counted; a coin that is missing altogether passes |

*Repair (line 3):* counts that need no second source. What they were on the stored tables, by half-year, and a limit well above the worst:

| Count | Worst half-year 2022 to 2024 | Stop above |
|---|---|---|
| Bars whose high or low does not hold open and close, both markets | 0 | 0.1% |
| Opens more than 2% from the last close, both markets | 0 perpetual, 0.12% spot | 0.5% |
| Day's move of perpetual and spot more than 3 points apart | 0.08% | 0.5% |
| Perpetual hours with trade without a half-spread | 0.8% | 3% |
| Full coin-days of a perpetual without a funding stamp | 1.8% | 4% |
| Perpetual hours with trade without open interest | 0.7% | 5% |
| Middle half-spread, perpetual and spot | 1.3 to 1.7 and 2.5 to 4.9 bp | reported only |

The third is the one that counts: spot and perpetual files differ in form and stamps from 2025 on, so a fault in one shows against the other. The limits are my judgement.

**Does a stop let anybody bend the result?** Little, since no forecast and no figure exists then. What could be bent is which contracts are in. Line 1 closes that.

## 2. The fits

**They see nothing after their cut.** *Read:* an outcome counts if known 24 hours before the first decision of the year, for choice and fit; the choosing part is the last fifth of the days before it. The 17 days: a decision before them ends seven days and two hours later, a coin that never trades again is known to be over five days after that, twelve in all.
- The January 2026 fit learns from 2025 and sees no row of 2026.
- Which coins stand in the forecast file is chosen with the volumes of both years. It has no effect: eligibility is by day, ranks run over eligible coins only.
- **The first program shows no outcome.** Losses are dropped where they are made; the fit files hold setting and forecasts. The tables hold prices, and with the forecasts beside them anybody could reckon. That is a rule, not a lock.

## 3. The ends

Right. Last decision 30 November 2026, 20:00; last fill in the bar that begins at 21:00; last mark 1 December, 00:00; the funding of that instant is zero. A coin silent in the last hours is closed at its last close, as the plan says.

## 4. Words, second run, repeats

- **The four words, their order, the two figures beside them, the worse verdict:** as the plan has them. The p uses the t distribution with 691 degrees of freedom.
- **Held jumps:** a piece is found by its end, chains of jumps are followed, all forms run once more. *Read; tested by the quant on made-up files only,* since the second half of 2024 holds no jump.
- **Without a trace?** Not through the commands: a row "started" stands before anything is computed, a second start asks for a reason. It dies silently only between rows and files (line 4). Calling the functions by hand is possible, as always.
- **The second program can also stop at "eligible" if filled holes change a size class.** With the hole of 28 October 2024 (270 contracts) it did not. If it happens: a STOP, line 1.

## 5. Things equal to 2024 and different from 2025 on

I looked for more faults of the kind the lead found, on real data. The stored tables were cut at 1 July 2024 and made to **forget the 30 spot coins and 91 perpetuals that came after.** The read's own programs then cut the second half of 2024 from the raw files. So new contracts, new rows behind the old ones, dropped perpetuals and a later first hour are all there. Compared by the name of the coin with the first version's own code:

| | Different |
|---|---|
| Coins of the forecast file | 438 old and 30 new; the same 468 |
| Hole found | the one hour of 28 October 2024, 270 contracts |
| Eligible, step 4, picked perpetual, mix, volume, 60 largest, size class | **0** of 145,554 |
| Volatility, beta | rounding, at most 0.0000001 |
| Outcome of the picked perpetual (the place of the lead's fault) | **0** |
| All eight signals at six hours | **0** |
| Market of the engine: open, high, low, traded, funding | **0** of 395 perpetuals |
| Marks and half-spreads | only where a coin does not trade |
| 61 inputs of the fits, 164,424 rows | **0** of 10 million |
| Targets | rounding, at most 0.000002 |
| When an outcome is known; bars and days of the network | **0** |

**No further fault of this kind.** Not covered: a coin split by a jump, and the fitting itself (the quant's own proof stands for it).

**The reader's commands are complete** but for line 2 and one step before the first: the order must say that the second person's check agrees, because no program asks for it.

## 6. New lines of the plan

No contradiction but line 5. What a reader could still choose is only what to do after a STOP (line 1) and after a crash (lines 2 and 4).
