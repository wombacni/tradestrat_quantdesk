# momentum-r04: the skeptic on the plan of the gate `mo_semis_close` (30 December 2026)

Attack before the run. Returns after 15:40 were used only squared or with one random sign a day; nothing in the direction of a signal was computed.
Marks: **[computed]** by me, **[read]** in plan or code, **[suspected]** not shown. "Line" = `scripts/research/center/momentum/r04_gate_count.py`.
My programs lie in the scratch folder `momentum/skeptic` (`sim.py`, `sim2.py`, `dose.py`, `rank.py`, `joins.py`, `ctl.py`, `exit.py`).

## Must change before the run

**1. The size of the funds enters none of the four pass conditions.**
- The order is weight x (fund size x move) / usual half hour (line 119). Within one day fund size and move are the same for every share, so the halves are sorted by weight / usual half hour alone. [computed] The two rankings are identical on all 148 days (largest rank difference 0).
- The main figure and difference 2 weigh all members equally (lines 159, 161). So the gate gives the same answer if SOXL held one dollar. "More where the order is larger" is tested only as "more in shares that trade little for their weight".
- [computed] The "larger order" half is the thin half: mean daily rank correlation of the order with the usual half hour -0.69, with the index weight -0.45.
- *Moves the outcome:* fully; a pass could not be read as the fund's order.
- *Settles it:* a condition that uses the order's change over time inside one share: slope of the return on the order with day and share effects taken out, errors by day. The sample can carry it. [computed] Error 2.0 bp per average order, so t 3.4 at the source's 7 bp. If the lag of thin shares also grows with the day's move and that is taken out too: error 3.3, t 2.1.

**2. The false-pass table leaves out the most likely false cause: momentum of the sector.**
- Line 187 adds "plain momentum" to the main figure only and gives the matched shares the same momentum. A late move of semiconductors as a group lifts the main figure and difference 2 together. The plan names this as a weak point (round page, line 80) but gives it no number.
- [computed] 20,000 draws, the plan's rule; last column: the rule and the slope of point 1 at t over 1.65.

| Truth | Plan's rule opens | with the slope of point 1 |
|---|---|---|
| order pushes by 7 bp | 81 | 78 |
| order pushes by 5 bp | 45 | 37 |
| order pushes by 3.5 bp | 18 | 11 |
| semiconductors drift 7 bp, no order | **34** (plan's table says 5 for plain momentum) | 1 |
| the same, thin half 3 bp more | **77** | 4 |

- So a sector drift with a small lag in thin shares opens the gate as often as the real thing (77 against 81). Limit: my slope assumes a push in proportion to the order, and a lag that is constant for each share.
- *Settles it:* add these two rows to the plan's table, and a condition that brings them down to about 5.

**3. Condition 4 cannot fail, and the differences are not tested without the spring.**
- [computed] In every world where the main figure reaches 5 bp, condition 4 changed nothing (pass rates equal with and without it, to the point).
- [computed] The 37 days from 20 February to 30 April 2020 hold 53% of the squared scatter of the main figure, 70% of difference 1 and 67% of difference 2. The five largest days alone hold 38, 51 and 47%.
- The head's words are met for the main figure only. Both differences may come from that spring alone.
- *Settles it:* ask the sign of all three figures without those days. Cost in power: none at 3.5 to 7 bp; the sector row falls from 34 to 24. [computed]

**4. The settings file holds two of the four conditions.**
- [read] `config/research/mo_semis_close.yaml`, block `pass`: `main_bp`, `main_errors`, `mean_t_of_the_two_differences`. Missing: both differences above zero, main figure above zero without the spring. The dates of the spring stand there without a rule.
- *Settles it:* file and page say the same before the run.

## Should change

**5. The usual volume leaves out the closing auction, where such orders mostly go.**
- [read] Line 29 reads `session="regular"`; `quantdesk/minute_store.py` says the closing cross is in the 16:00 bar, not in a regular one.
- [computed] For the members the bars 16:00 and 16:01 hold 1.34 times the dollars of 15:30 to 16:00 (median; 0.87 to 1.78 between shares). The "22% of the usual half hour" is therefore about 9% of half hour and auction together.
- [computed] Counting the auction moves 12% of the cases into the other half.
- *Moves the outcome:* difference 1 somewhat; the text ("a quarter of the last half hour") more. *Settles it:* state both shares; choose one denominator before the run.

**6. A closed gate does not say that the mechanism is absent.**
- 5 bp is 2.4 errors, so the 1.65 errors never bind. [computed] At half the source's size the gate opens in 18 of 100, at 5 bp in 45. The card still says 54 at half size: that is an older rule.
- QQQ holds semiconductors and gets the orders of TQQQ and SQQQ, so 1.2 QQQ takes part of the push away. [suspected, size unknown]
- *Settles it:* write now that "closed" means "not as large as the source", which is reason enough to drop `mo_forced_close`, and correct the card.

**7. The sizes "known on the day" are far off when it matters.**
- [computed] Carried by price from the report before, against the next report: SOXL 0.41 to 1.31 of the true size, SOXS 0.45 to 0.96 (always too small). From two reports back, which is usual late in a quarter: SOXL 0.39 to 1.56, SOXS 0.31 to 0.66. At the end of April 2020 both were 0.39.
- *Moves the outcome:* nothing today (point 1), but it weakens any condition that uses the order. *Settles it:* keep the filed sizes for the condition, show the rebuilt ones beside it, as planned.

**8. The earlier years could answer point 1 but decide nothing.**
- The halves need no fund size, so the same split can be run on 2016 to 2019. If the thin half leads there as much, difference 1 is not the order. The plan only "describes" this. *Settles it:* write beforehand which result there would take the pass back.

## Notes

**9.** The hedge of 1.2 was picked as the least scatter among six multiples in this very window (`h.py`, printed in `gate_raw`: 26.0 bp, 26.4 at 1.0). No direction, little effect, but the page does not say it.
**10.** The years are partly known: IN09 made 2.1 bp (t 0.6) over 2 standard deviations against 4.0 over 1, and its later half was negative after costs. [read] The page quotes the 4 bp, not that larger moves gave less, which speaks against the claim.
**11.** 148 days lie in 75 weeks, and 73% follow another within five calendar days. [computed] Errors by day take them as independent; the error by week is only described. [suspected] small.
**12.** Line 106 also leaves out of the pool every share SOXL held in any report to 28 December 2021. Harmless, not in the file.
**13.** The program holds the count only. The run, the described lines and the years 2016 to 2019 are not written, so I have not checked them.

## Attacks that failed

- **Look-ahead in the reports:** used only from the day after filing (lines 91, 115); first filing 26 December 2019. Clean.
- **Splits:** SOXL 15 for 1 (2 March 2021) and SOXS 1 for 12 (28 August 2020) sit in the adjusted close, and size is carried on it with the close of the day before (line 94). Clean.
- **Matching by cusip:** 30 of 30 share lines matched in all nine reports, no double. Weight without minute bars 5 to 8%, foreign and later-bought companies.
- **4,868 to 4,101 cases:** all explained by membership: 28 members with bars on 105 days, 27 on 43 days. No lean.
- **Old weights:** two reports later 0 to 7% of the weight is in new names. Small.
- **Stale prices at 15:40:** 1.5% of the entries come later than the 15:41 bar. Small.
- **Wild returns:** 34 cases over 500 bp, all on four days of March 2020; no fault of the data seen.
- **Three nearest shares:** the error is 3.3 with one, 3.0 with 3, 5, 10 or 20, and 3.0 when matched on usual volume too. The daily figure shifts by 0.4 to 0.8 bp in standard-error terms. The choice of three does not matter; 66 different shares fill 84 places a day.
- **The simulation itself:** I get the plan's 81, 5 and 0 again. The two t values correlate by 0.12, so 1.17 gives 5.9% instead of 5. Fine.

## Verdict

**Run after changes** (points 1 to 4). As written, a pass would show that semiconductors drift into the close, not that the funds push them.
