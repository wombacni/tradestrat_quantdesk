# The skeptic: plan of the screen `ef_results_fall_short`

28 December 2026, before any figure. Plan = `rounds/events_flow-r01.md`, lines 73 to 99. No return of an event computed, no price from 2022 on opened. [C] computed, [R] read, [S] suspected.

## Must fix

1. **The hurdle can hardly fail, because it counts filled cases only.** 72.4 less 7 is 65 before the screen starts. Made-up random prices with that fall, a limit 6 bp up and ten minutes [C]: 71 to 93% filled, 65 to 70 bp a filled case before cost,
   *even if two thirds of the fall comes in those ten minutes*. The loss sits in the unfilled (108 to 224 bp missed). So 50 a filled case at 60% filled passes with 30 bp a signal, less than half of what was there.
   Settles it: a hurdle a **signal** (unfilled = 0), beside the sale at 10:01 on the same cases.
2. **The power figure answers another question.** 77% holds for a *true* 50 and 90% filled. The hurdle is an *in-sample* 50 of a signal picked among twelve cuts; by the plan's own halving that is a true 25: 32%. At the permitted 60% filled the error is 26, not 21: 62% and 25% [C].
   The card's own 29 net gives 40%. By the plan's own words ("a coin toss at best") a pass does not justify the read. Settles it: state the power for the halved figure and the real number of fills, and say why the years are spent anyway.
3. **The order is sent before its price is known.** The limit needs the close of the 10:00 bar, which ends at 10:01:00; the order is live from 10:01:00 on, and the 10:01 bar's high may date from its first second. No time for data or order. "Live from 10:02" is only a side figure; it is the tradable one.
4. **"One cent" on which price?** `read_bars` gives split-adjusted prices unless told otherwise (`minute_store.py` 209 to 230). In 29 of the 525 cases they differ from the traded price, in 23 by more than half [C]. Limit, fill test, 5 and 10 dollar floors and the official close must all be on traded prices.

## Should fix

5. **Seen form not pinned.** The 72.4 used the first minute bar's open, the last minute bar's close as "last close", volume and turnover from minute bars, and a sale at the first bar within five minutes *after* 10:01 (`reduce.py` 114 to 147, `s05_checks.py` 17 to 20). The plan names none of these, looks *back* five minutes, and changes the exit to the official close.
   The daily open differs on late NYSE openings. The old table still exists and gives 1,478 and 525 [C]: demand 525 cases and 72.4 bp first, then change one thing at a time.
6. **Three of the five conditions are nearly known.** Years: 151, 54, 80, 13, 47 before cost, all positive after 7. Fills: see 1. Easy-borrow part: 445 of the 525 cases [C]; if all earn 50, it falls under 25 only if the other 80 earn 189. Real tests are only the ten best days and the day-weighted 35. No condition on double cost, the account's return or the worst case.
7. **Bid above the limit.** Under Rule 201 the order may not be shown or executed at or under the best bid [R, SEC question page]. That page does not say whether it is repriced or refused; nothing was found for Alpaca. The plan books a fill at the limit: too low a price if repriced, no trade at all if refused. Minute bars cannot tell. Show the share of cases whose 10:01 bar *opens* over the limit, with and without them.
8. **Borrow is assumed for the hardest moment.** No history of the easy-to-borrow list; lists and turnover are a stand-in. State it as unproven, not "defended". The missing names are probably the ones that fall most [S].
9. **Data faults now enter through the exit.** Daily close and last minute bar are over 5% apart on 206 member-days (note `data`, section 5). The plan names no repair step. List every case where the two exits differ by over 1%.

## Undefined, two coders would differ

10. No trade from 9:56 to 10:00: dropped, or counted as unfilled in the 60%? "Stops trading before 15:50": no bar for how long? "Deepest fall at 10:00": last price or low (no effect here: only 2 days have over five signals [C])? "(lists, or 50 million) and 10 dollars" or "lists, or (50 million and 10 dollars)": 445 or 452 cases [C]. Hurdle on all signals or on the five taken?

## Attacks that fail

- **Look-ahead in the signal:** none found; all inputs end by 10:00, results times are filing times.
- **Trading through by a cent as proof of a fill:** fair for a small order that is live and allowed. Last trade at bid or ask moves the limit by a spread, not the logic. Reopening after a limit-up halt fills at the limit, which is harsh, not kind.
- **7 bp:** fair for a small account; no spread is crossed. IS02 charged 13 for crossing it twice. **Closing auction as exit:** real, order in by 15:50.
- **Rule 201 in force for all:** right side to err on; only 381 of 525 are still 10% down at 10:00 [C], but the rule lasts all day.

**Verdict: stands with these limits**, once 1 to 4 are changed before the first figure. As written it would pass almost by construction, and a pass would say little about the fill and nothing about whether the effect is real.
