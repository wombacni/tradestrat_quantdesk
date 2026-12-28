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

**7. Monthly fits in the read.** *Judged from the quant's times.* 24 fits of five networks each are some ten hours, for a line without a claim. It also offers the reader a prettier number: monthly looked better in development. *Repair:* leave it out.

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
