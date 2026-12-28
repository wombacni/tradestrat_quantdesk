# models-r02, the skeptic on the plan `ml_coin_week_rank`

28 December 2026, before any run. **Verdict: STANDS AFTER NAMED REPAIRS (1 to 6 before the freeze; 7 to 10 are wording that decides figures).**
No look-ahead found in steps 1 to 8. What is broken is the proof around the book: the leak check cannot see a leak, the "rest" is not the rest, the safe form cannot be funded, and the perpetual tables have two holes nobody names.

*Measured* = my scripts `scripts/research/center/models/skeptic/r02_plan_counts.py`, `r02_plan_rest.py`, `r02_plan_holes.py`, `r02_plan_nine.py` (counts, sizes, agreement of rankings, random numbers). *Judged* = reasoning. No return, spread or rank correlation with later returns of the ranking was computed. The counts rest on my own rebuild of steps 1 to 5 (volatility and beta by the plan's definitions, not by `make_grid`); of moves of 45% all coins of step 4 were counted, never a fifth.

## Faults, by weight

**1. Hurdle 9 cannot catch a leak in the forecasts; it rewards one.** (section 3, conditions 1 to 4) *Judged, by arithmetic.*
- Condition 4, "filled 24 hours later keeps at least 60%": a forecast that had seen the next seven days would still know six of them and keep 6/7 = **86%**. The published spread kept 81 of 93 = **87%**. The check gives the same answer for an honest slow signal and for a full leak, and its answer on spot was known before the threshold was set.
- Condition 3, "our rank correlation is above theirs": a leak raises ours. It is also skipped when C is not more than 0.5 above D.
- Conditions 1 and 2 compare the stored forecasts with themselves.
- The table calls a leak "unlikely" on the second person's check. That check (`recheck/lookahead.txt`) covered inputs before 1 June 2023 and refitted **ridge and trees of one month**, 64 forecasts at 00:00. Never refitted: the network (the largest single spread, 87 bp), any yearly fit, any forecast of an hour other than 00:00. The main form is yearly fits at six hours. (Inputs and the marks of what a fit may see were clean at all hours, so I too think a leak unlikely. The plan's conditions just do not show it.)
- *Repair:* rename condition 4 "fills" and drop the word leak. Add a test that can fail: tables after one January cut replaced by noise, the yearly fits of ridge and trees repeated and the stored network of that January run on the noisy tables; forecasts at all six hours must equal the stored ones, and the last outcome each January fit saw must be stamped 24 hours before its first decision. That is no return and can run before the freeze.

**2. The "rest book" still carries the failed signals.** (section 4, hurdle 5, step 2 verdict) *Measured,* 00:00, 2022 to 2024, neutral to volatility and beta:

| Rank correlation with | main | rest as planned | all eight taken out one by one |
|---|---|---|---|
| mean of the eight | 0.49 | 0.04 | 0.04 |
| momentum | 0.43 | **0.20** | 0.01 |
| crowding | 0.39 | **0.12** | 0.01 |
| funding | 0.27 | **0.10** | 0.02 |
| lottery gain (`max`) | -0.14 | **-0.19** | 0.00 |
| the sister's trees | 0.20 | **0.13** | 0.09 |
| shares main's best / worst fifth | 100% | 66% / 68% | 57% / 57% |

Only the equal mean leaves; part of the tilt towards momentum, crowding and funding stays (the lean against `max` even grows), and two thirds of the sister's trees (they did worst in the read, -0.82). Two thirds of the names are the main book's, so "at least half of the return" is partly given. Also: the score exists only for coins with a perpetual, but the regression runs over step 1, so 21% of the coins in 2022 enter "as the middle".
- *Repair:* put the **eight ranks separately** into step 3, and the rank of the sister's trees as a described second version. Say in the text that non-linear use of the same inputs stays in, so "beyond" means "beyond a linear mix of the eight".

**3. Two holes in the perpetual tables, unnamed.** (steps 4, 7, 8, 12, 13) *Measured.* **39 perpetuals have no bar for 72 hours from 26 February 2022 and 37 none for 48 hours from 1 April 2022, while the same coins traded on spot in every one of those hours.** Both begin at 00:00 UTC. SOL, XRP, LTC, TRX, NEAR, SAND, WAVES are among them: half of the 83 coins of 2022. The archive is missing, the market was not.
- By the plan these coins are "paused": marked at a stale price for days, the other half of the book moving; then one jump (WAVES opens 54% higher). Daily volatility, largest loss, forced closing and the ten best days all read this. Parts of those days choose from half of the coins.
- *Repair:* name both spans before the run and fix the treatment (mark and test for forced closing at the spot price times the last ratio; or give every figure without 26 February to 8 March and 1 to 11 April beside the headline). State the count of such marks.

**4. The safe form cannot be funded as written, and no exchange holds it.** (section 2, "Safe form")
- "Margins need at most 0.96 of the equity": *measured,* half of every part is **1.00** of equity (0.96 is the figure after netting, 2024). Netting and a margin for each part exclude each other. Margins stand on the equity at entry: after a fall of 10% within the week they need up to about 1.1.
- An exchange account has one position, one mean entry price and one margin a coin. *Measured:* 16 to 25 coins a day are long in one part and short in another. The plan closes the losing part alone at its own entry price.
- **It does not flatter; it costs.** Losing 50% at a move of 45% gives away 5% of the position. *Measured* over all coins, share of position-weeks touching 45% against a short: 2.4%, 3.3%, 3.8% (2022, 2023, 2024); against a long 2.4%, 0.2%, 1.1%. That is about 22 bp a week or **up to 11 points a year** (judged: no drift; less, because 30% of the upward hits pass 50% in the same hour).
- The cap is no safety belt either: at entry weights 7, 8 and 4 coins a day are above 4%, and it cuts 9%, **16%** and 2% of equity from the short side.
- So hurdle 2 (20% a year) is met by a main form of roughly 30 to 34%, not 20%: `r02_hurdles.py` tested the main form's return against it.
- *Repair:* margin and forced closing on the **net position of a coin** at its mean entry price, with free cash stated (for example a margin of 0.4); say what equity losses do to new parts, whether the exit fee is charged, and whether "short over all parts" is before or after longs.

**5. The table of chances leaves out the hurdles that bind.** (section 7) *Measured with random numbers;* the correlations are my assumptions (sister 0.3 to 0.5, six hours 0.94, 60 largest 0.85, the safe form's cost from fault 4), hurdles 6 and 9 taken as met:

| True Sharpe ratio | 1.0 | 1.6 | 2.1 | 2.5 |
|---|---|---|---|---|
| four hurdles, by the plan | 13% | 47% | 75% | 90% |
| hurdles 1 to 5, 7, 8 | 5% | **about 25%** | **about 50%** | 63% |
| of these: alpha t of 2 alone | 12 to 20% | 49 to 58% | 81 to 87% | 95% |

A book as good as the published spread says (2.1) is stopped every second time, and a stop closes these years ("no second version"). That may be wanted; it must be said in figures. Three hurdles hardly ever bind and only look strict: 1.2 at 10 bp follows from 1.6 at 5 bp (loss 0.33), "above zero without the ten best days" is met in 95% at 1.6, and each hour at 0.8 in 83 to 97%.
- *Repair:* print the joint chance, and let the head say with that number whether he wants nine gates. No number needs moving.

**6. Tolerances of hurdle 9 that hide something.** 3 bp a day is **24% of the edge**, 11% a year, a Sharpe ratio of about 0.55: as large as the whole gap to one sister book. It is not needed: a part's gain in fixed units is the published outcome of the same coins times E / 42, apart from countable items. *Repair:* reconcile **part by part** at 00:00 against `Beside.perp_eb` before beta, name the leftovers (560 fills without a trade, 1,788 exits, late entry within 24 hours), and allow 0.5 bp.
Nor is the gap "explained" by four yes: nothing asks the steps A to E to add up. If C is 0.4 above D and A 1.0 above C, all four can hold. Call it "no error found", or demand the ladder with the size of each step in the text.

**7. Step 2's verdict rule.** *Arithmetic.*
- p of 0.05 over 716 days needs a Sharpe ratio of 1.17. "Half of step 1" binds only above 2.35, so it is empty.
- "Rest above zero" is met half the time by a rest worth nothing, though the claim rests on it.
- The verdict falls on the **main** form, which nobody would hold, while the safe form is only shown.
- 10 and 11 October 2025 are only shown, yet the plan says winning shorts are not closed by force in it: a confirmation may hang on two days that could not be earned.
- *Repair:* CONFIRMED also needs the safe form above zero after costs and p at most 0.05 without those two days; a stated floor for the rest (half of the main form's return, as in hurdle 5). For the first figure say plainly that p decides.

**8. Two verdicts for one outcome.** (section 8) Hurdle 1 met, hurdle 9 missed and hurdle 5 missed: SUSPECT or STOP? *Repair:* an order; SUSPECT first, and it lists the others.

**9. What two programmers read differently.**
- *60 largest:* of all perpetuals, or of those with our forecast? *Measured:* the sister's 60 hold **55** of our coins (52 in 2023). In D "same 60" cannot be true if it must also give 0.55 and 0.71. Name three sets: the sister's own, the common one, ours.
- *C's score:* the mix of step 2 or the final score of step 3? The sister's construction already removes beta.
- *A year's return:* mean times 365 or compounded? Hurdle 2 and the halves of 5 and 6 hang on it. The sister uses the mean.
- *Hurdle 8:* mean over six hours or 00:00, step 4 coins; and *mean coin* (hurdles 5, 9): spot or perpetual, with funding or without; *own beta* by regression or by weights.
- *Eight signals "as in the code"* for every coin: the code's filter (60 largest, 10 million, 60 days) has to be opened; say so, and which least number of days holds.
- *Single hours:* each part a seventh of equity, not E / 42.
- *Trees alone (form 27):* 29% of the trees' forecasts are tied, and `ordered` draws by the size of the table: with one or six hours a day 9% of the best fifth differ. Fix the table's shape. The mix is untouched (0 changes).

**10. The weekly regression is slightly kind to us.** (section 4) The sister's four parts run from 01, 07, 13 and 19 hours, labelled with the day of the decision (`crypto_books.books`), ours from 00 to 00. Ten hours of 168 do not overlap on average, which shrinks the measured link by about 6% and lifts the constant by a point a year at most. *Repair:* mark the sister's units hourly, same clock.

## Attacked and not broken

- **Is it the published contrast?** Yes. Same neutralising over all eligible spot coins, then fifths among perpetuals (`describe.py`, `spread_on_perpetuals`), same fill (row + 2, open). One difference, in the plan's favour: the published figure drops coins that do not trade within 24 hours *after* the decision. *Measured:* 548 of 644,180 coin-decisions.
- **Known at the hour?** Forecasts exist for every eligible coin at all six hours (0 missing); one decision is missing (24 March 2023, 12:00, exchange halt) and falls under step 5. A half-spread is missing for 391 coin-decisions. No part is ever empty (least 6 names a side).
- **Dead coins:** 56 perpetuals end in 2022 to 2024; 654 coin-decisions run into an end. The text gives no hindsight. Last close less three times the cost is mild, but too rare to matter.
- **Funding stamps:** at 00, 02, 04 ... 22 only, fills at 01, 05, 09 ... 21. They never meet, so "after the fill up to and including the exit" has one reading. 0.7% of coin-decisions have no stamp in 24 hours (1.8% in 2022) and are charged nothing.
- **Wrong coin or changed unit:** 296 pairs of spot and perpetual, lowest daily correlation 0.93. The five token swaps lie in spot only. No unit change inside a perpetual from 2022.
- **42 parts, turnover, netting, 1,089 and 716 days, power of 1.77:** they add up.
- **Hurdle 6, three coins; hurdles 3, 4, 8:** can fail for the right reason. 3 and 8 are half known from spot (108, 95, 76 bp a week).
- **Room to choose afterwards:** small. 27 forms by name, one main form, no better one can be passed on.

**For the head (judged).** The mean of the 00:00 book is nearly known (12.6 less 2.4 bp a day, about 37% a year). Hurdle 1 therefore asks mainly for the volatility: 1.6 is met up to 23% a year. Step 1 is a test of risk, funding of the form and overlap with the failed book, not of the edge.

**Stands with these limits**, once 1 to 6 are in the text.
