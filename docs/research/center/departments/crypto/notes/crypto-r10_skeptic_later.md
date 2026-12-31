# cr_low_bid_later, the skeptic on plan and program before the freeze (31 December 2026)

[C] tried on made-up bars or on names and dates of files, [R] read, [S] suspected. No file dated 2025 or later was opened or counted for its content; `first` and `read` were not run.
"L" = `scripts/research/center/crypto/r10_later.py`. The 38 tests pass; the plan loads as valid. **Verdict: stands with limits; six things to mend before the freeze.**

## MUST MEND (worst first)
1. **CONFIRMED can come from one single episode.** [C] L:366-370, 385. Eight crowd events within 16 days, nothing else in the period: all joined into one episode, so drawing again changes nothing.
   The "range" is 12.97% to 12.97%, both lower ends lie above zero, word CONFIRMED. The six crowd events are counted before joining. The plan draws joined events just to prevent this. With 10 October this is the likely shape: one storm of some days.
   The lines are the head's. He must know that the lower end is empty with one episode and weak with a few, and decide before the freeze (for example: crowd events counted after joining).
2. **The cuts file can move the result, and nothing checks it.** [C] L:187-197, 559-567. A cut may stand at any bar of any contract. Cuts half an hour before one made-up crash that went on: mean 9.8% became 10.8%, 11,500 dollars a year more.
   The new contract has no 24 hours of dollars yet, so it cannot be drawn. `not_coins` can strike any name in the same way. A misspelt name is passed over in silence.
   Mend: refuse a cut that is not a place named in `first_step.txt`, and any name that is not in its IN list; print fills of the struck names beside the word.
3. **A fault cannot be mended as section 8, point 6 allows.** [R] `prereg.py` `freeze` refuses any new commit once a row of the read exists; the row must exist before `first`; `gate` (L:47-65) wants the program byte for byte as frozen.
   So one bar off the grid (L:117) or one odd file ends the read for good, or somebody edits `frozen.csv` by hand. Mend: write the way down and build it before the freeze (which file names the mended commit, who signs, what is printed).
4. **Files in microseconds vanish without a word.** [C] L:116-119. A made-up week in microseconds: 0 of 2,016 bars kept, no error, because the numbers are whole and lie past the end. Contracts would end there: total losses and missing crashes.
   The hourly files fail the same way (L:268), so HOLES stays empty; only STANDSTILL would show it. Funding (L:298) would be zero. Mend: stop when a bar lies at or after the end of the period, in all three readers.
5. **One contract that ends with its fill bar spoils form N.** [C] L:320, 330, 374. No later trade gives an empty purchase price, the loss of every lot that held it is empty, the middle of the lots is empty ("largest loss nan%"), line 6 says NO.
   One such fill among 780 turned WORTH WATCHING into NOT SHOWN. The funding of form N gets empty too (L:302). A cut right after a fill bar does the same. Mend: such a fill has no path and no funding in form N, as its result is already zero.
6. **268 names are never printed.** [C] L:108. The plan: "All names in and out are printed by the first step". Contracts the archive list excludes have no first month and drop out before the list: the output shows 3 names out, not 271.
   By their names nearly all are shares, funds and metals, so the choice looks right. But the head cannot check what he does not see. Mend: print them.

## SHOULD SAY OR PRINT
7. **The yardstick is empty where it matters most.** [C] L:445. If all fall at once, fewer than five others are left and the stake lies idle at zero. Made-up crash of the whole market: others 0.0%, line 3 holds with any gain at all (2.4% an event was CONFIRMED).
   It helps line 3 when the rule gains and hurts it when the rule loses. In 2021 and 2022 this was 3% of a lot's fills, in 2023 and 2024 none. Print share and dollars of the fills with an idle yardstick; if it is large on 10 October, line 3 and P4 say nothing.
8. **"Crowd" means less than before.** [C] Over 50 fills was a quarter of the contracts that could be drawn in 2023 and 2024 (210). The list now holds 666 names against 382 (ended ones included); made-up, with 55 of 600 falling, a lot holds 2.2 of 25. Six such events can be small ones. A lot's fills are printed: say it beside the word.
9. **The tables are open after the first step.** [R] L:156-178, 592. `first` leaves all prices of 2025 and 2026 in the store, where any script can read them without the gate. `read` prints their checksums, but there is nothing to compare with.
   Print the checksums in `first`, compare in `read`; say that nobody but the reader touches the folder in between.
10. **Form N's stricter lower end does nothing.** [R] L:380-387. Its word asks for lines 1 to 6 only; the 2.5% is printed and never used. Section 3 sounds as if it were a hurdle.
11. **Relisted names.** [R] A coin that comes back under its name within five days, at less than threefold the price, is taken for the same contract and is not named by the first step. 14 SETTLED names lie in the period (for example LIT, PUMP). Name every pause of an hour and more, contract and date only.
12. **New coins were chosen with later knowledge.** [R] From December 2025 on a contract is in if it has a spot pair on 25 December 2026: 65 of the 666. Coins that failed early are more likely to be missing [S].
13. Small. [R] Funding of a month without a file is zero in silence (L:295). By file names some 150 contracts have five-minute files in months without a funding file, all 14 SETTLED ones among them; mostly files that go on after the end [S]. Print the fills it touches. The bills (L:458-461) are the mean of whatever days the file holds, without checksum or end date: print both.
   `QUANTDESK_NL_ROOT` leads the gate to another folder's `frozen.csv` and `locked_reads.csv`: refuse when it is set. A Bitcoin bar without a trade in a fill bar makes the printed Bitcoin figure empty; no line hangs on it.

## CHECKED AND SOUND
- **The door** [R, tests]: without freeze, equal files and row nothing dated 2025 opens; page, both settings, program, tests, `r10_look.py` and `r10_after.py` are bound; a second run is refused; figures are printed only at the end. `nl_results/center/crypto/r10_later` holds only the proof.
- **Module state** [R]: `r.ZERO` is set to the start of the tables before any date is made; the lot is drawn from its own seed. Fills of 2023 and 2024 equal the look to the last digit.
- **First step** [R]: names, dates, holes, standstills; no number of fills, no size, no direction. A crash without a pause is not named. A contract named for a jump after a pause tells only that it moved threefold.
- **Files by name** [C]: 666 contracts, 13,287 five-minute files to November 2026. The hourly files cover the same months. The only gap is ANT, ended in 2024 and listed again in November 2026. SETTLED copies of one coin lie in different months, so none is counted twice. No contract settled in USDC is in.
- **Words** [C, tests]: AGAINST comes first; an empty number never gives a better word; the lower of the three words counts; form N never gets more than WORTH WATCHING.
- **Ended contracts** [R]: total loss for the rule and among the others alike. **Funding** [R, tests]: a long pays a positive rate, at stamps after the end of the fill bar, hourly ones too.
- **Money** [R]: cost booked at the purchase, loss measured in dollars against 25,000, result on the day of the sale, bills taken off every day, P2 to P4 on the middle lot as in A17.
