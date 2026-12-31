# momentum-r08: the skeptic on the plan of one look

31 December 2026, before any return. **C** = computed by me (counts, sizes, made-up numbers), **R** = read, **J** = judgement. I looked at no return of a case.

**Verdict: may run after these repairs (1 to 6). As written, six bars are really one, that one is half decided already, and two of the comparisons do not compare what their words say.**

## The skeptic, worst first

**1. The bar of 29 is mostly known in advance, and its days half was never looked up.** Known before cost: 45.2 from the first bar, **cases equal** (R, `study()` in `pressure/lib.py`: `excess_open` is a mean over cases). The 47.5 a day on the page is from **9:31**. From the opening no figure by days is on record; less the same 9.5 it is about 38, so 31 after cost against a bar of 29.
1,581 of the 1,713 cases are the old ones (225 out, 132 new, C), so the new mean can move only by about 6 to 7 bp by chance. Chance to pass, **whatever the truth is** (C, normal errors, first minute assumed alike by days): cases 93, days 60, both **59 in 100**. If the NYSE's first bar stands 5 or 10 bp over the auction: 44 or 29; if 5 under: 74.
*Repair:* say this at the top of the plan. The result is reported as "45.2 became x, because of official prints, changed cases, new like shares", each step apart, not as a test passed.

**2. The comparison "all shares with results" tests nothing.** It holds good news, no news and 9,593 of 24,336 shares without any price before the bell (C). If those shares stand near zero, whoever passes bar 1 passes this one 100 times in 100 (C). The question is whether **heavy trading** adds to a bad-news fall.
*Repair:* falls of at least 0.75 swings with results and **2% or less** traded: 2,793 on 675 days (C). Same auctions, each group less its own like shares, weighted to the cases' mix of list and depth (0.75 to 1.5, 1.5 to 3, over 3 swings), because the cases are deeper: 941 of 1,713 beyond 3 swings against 778 of 2,793 (C). Bar: above zero both ways. The error of the difference is about 16 (J from the page's scatter), so "volume adds" may be said only above 1.645 errors. "All with results" is shown.

**3. The sale at 9:31 is not open to many of the cases, and its price is a guess.** 482 of 1,713 stood 10% or more down at 9:27 (C). If they open there, Rule 201 starts with the opening and a sale at the bid is barred at 9:31. The desk's waiting order kept 37 of 66 bp (R, `ef_results_fall_short`).
Cost: 15.1 there and back came from a fit that is gone; only 6 cases have a stored quote at 9:35 (C). The desk's 150 quotes at 9:35 on results mornings have a median **half** spread of 26.7 bp (R, `full_summary.json`). With the first the auction is about 2 bp worse, with the second about 13 better. A bar of 10 worse lies outside both: 93 passes in 100 (C).
*Repair:* shown, no condition; cases under -10% apart; both costs beside each other. If it stays a condition, the bar is zero, since its words are "the simpler sale does as well".

**4. The stand-in bar cannot say that the NYSE can be judged.**
- 10 bp is a third of the hurdle and goes straight into the lead. With a true lean of 5 it passes 85 times in 100, with 10 still about 41 (C, 120 bp scatter a case assumed).
- "Stand-in" has two readings (first bar, bought opening). For the 215 NYSE cases opened at 9:32 or later the first bar is another moment, not a worse reading of the same one.
- It covers the opening only, not the closing price used from 2022 on.
- It speaks for 2017 to 2021. The cases have doubled since, and trading before the bell with them.

*Repair:* fix the bought opening as the one stand-in, first bar beside it; test opening and close; bar: mean lean in the flattering direction **plus 1.645 errors** at most 10 bp, both ways, late openings apart; that upper end is taken off every NYSE case in a judge. The words become "no large lean was seen in 2017 to 2021". What settles it is the official auctions of the 1,633 NYSE cases (owner's key), **before** a judge is planned.

**5. Three conditions cannot fail once bar 1 holds.** Given bar 1, "without the ten best days", the 5% a year and the loss under 30% hold 100 times in 100 (C). They are not dishonest, but "six conditions met" would be. *Repair:* list them as shown figures, or write beside each "follows from the first".

**6. The words.** (a) No words exist for a miss of the ten days, of the account, or of two bars at once. (b) "Too small for the judge" at 28 against 29 is not a finding: say "the bar was missed", with the error (14.8 days, 13.6 cases). (c) "Only 2022 to 2026 can judge it" promises a judge that hardly exists, see answer 1. *Repair:* one sentence for each bar and for any mixture; add: "Passing was likely beforehand and is no new evidence for the effect."

## Definitions with two readings: fix one before the run

1. Like shares: thirds ranked over **eligible** shares (the bill ranks all members; 22 cases change third, C). "No signal either way" means price **and** volume. "Fewer than five" never happens: smallest pool 94 (C); delete the fallback.
2. The bill's pool held rises with results and Rule 201 shares and dropped moves over 50% (R, `r08_bill.py`, `excess`). The look needs its own code and **no filter on the outcome**.
3. No opening print: no trade, counted. No closing print: bought back at the next official print, never dropped. Like shares without a print drop out, with their number.
4. Late opening: like shares over their own auctions; say so.
5. "Ten best days": by the day's mean lead after cost, the same ten for both ways of counting.
6. The cap: see answer 4. Whole shares: 97.8% of 2,500 dollars is placed, 2 cases cost over 2,500 a share (C).

## Knowledge from after 9:27

- `bars > 0` asks for a bar in the session: 35 eligible share-days in ten years (C). Replace by "order sent, no fill". The corporate-action filter uses the day's own close (`act`); take the action list known that morning.
- `cases.parquet` still holds 32,462 first-bar prices from 2022 on (C, counted, not read); only `cases_prices.parquet` was cleaned. Drop them before the look.
- Sound: results cut at 9:27, no case rests on a missing time stamp (C), swing, usual day, lists and Rule 201 from the day before (R).

## The four answers

**1. Is 29 fair? No, it only looks strict.** It is what the judge sees 60 times in 100, days equal, **if nothing shrinks**. The rule is the best of about 55 looks, cut after the first figure. Chance of all bars on fresh data (C; page's scatter, real cases a day, 9:31 at -3, no lean): true net **0: 1, 15: 9, 29: 37, 38: 58** in 100. These years are not fresh, so point 1 counts, not this row.
In the closed years, seen both ways at 5%: true net 15: **19**, 20: 32, 29: 57, 38: 81 (C). So by the head's own "both ways" the gate is missed at 29 as well, and at the page's own half (15) a judge misses a true effect four times in five. I would not raise the bar now; I would have the head write down, before the run, whether he would open five years for that chance. If not, the look decides nothing.

**2. Can a private account sell at 9:28? By order type yes, by borrow unknown, and the doubt sits where the money is.** Order until 9:28, and a fall before the bell does not start Rule 201 (R, sources note). Not shown: borrow. In `P05` the falls over 10% had 80 bp, the smaller ones 8 (R, with and without results). Those are 482 of 1,713 and 970 of 2,999 cases (C), and the likeliest to need a locate (J). "80 in 100 easy" is by size, not by fall. *Wanted:* the lead above and below -10% shown, and a log of the broker's list at 9:25 on results mornings from now on.
An account of 25,000 dollars sits on the old day-trading minimum: one loss and it was barred in 2017 to 2021; the rule is being phased out until October 2027, broker unchecked (R, `events_flow-r01_fills.md`). State 30,000 or more, or say it.

**3. Same news? No.** Like shares have no results at all; "all with results" are mostly not bad news. Fair is point 2.

**4. More cases than places?** 2017 to 2021 never (at most 9), so the look cannot test it. From 2022: 43 days, 158 cases over (C). The plan has no rule; the bill's swing figures at three and five places take them **by alphabet** (R). *Repair:* the account divided by the larger of ten and the number of cases, so nothing is chosen.

## Attacks that failed

Like shares are plentiful; no case hangs on a stale price (8 of 1,713 older than 30 minutes, C); ten days hold only 4.7% of the cases (C); late NYSE openings are at most 10 minutes late (C).

## Not checked

Borrow on any morning; how the broker reserves money for opening shorts; the first minute by days; whether the auctions from 2022 on can be had; the size of the lean on the cases (its sign is a return). My 120 and 150 bp scatters for stand-in and first minute are assumptions.

**Line: stands with these limits** (a look that can stop, never support).

## The program

31 December 2026, second look, before the run. `r08_look.py` was not run and not loaded with real cases; selection columns, sizes without sign and made-up prices only (C). **May run after repairs 1 to 5.**

**1. Bar 2 by days is not weighted to depth, and the fault is on our side.** `versus()` weights inside a day and then gives every day one vote, so a day with a single shallow light fall counts in full. The test checks only `["cases"]`. Made-up leads that hang on depth alone (80 beyond 3 swings, 8 else, heavy and light alike) on the real selection: cases equal 0.0, **days equal +11.6 bp** where 0 is true. The real function on 40 made-up markets: +1.7 and +10.8.
*Repair:* u = 1 / (days x rows of the day), for cases and control. Weight of a control row = its u x (sum of u of the cases in its cell) / (sum of u of the control in its cell). Mean = sum of weight x lead over the sum of weights; error by day from the same weights. This gives 0.0. Test both ways of counting.

**2. Three swings are not ten percent (my own repair was too coarse).** 476 of 1,701 cases stand 10% or more down, 159 of 2,785 controls. The old record has 80 bp there and 8 above it. With exactly these made-up leads the comparison shows **+13 (cases) and +14 (days, repair 1 included)** where 0 is true. *Repair:* split the cell beyond 3 swings at -10%, in every list. The thinnest cell then has 16 controls for 142 cases, and the error of the comparison grows to about 20 (J). Say so.

**3. One false row decides bar 3.** `WTW@2018` is matched to today's WTW, another company. With this one of 900 NYSE rows the scatter is 253 bp and 1.645 errors are 13.8, over the bar of 10 by themselves; without it 83 and 4.5. *Repair:* use the bought opening only where the bought raw close of the day **before** is within 2% of ours. That finds the three false rows (two Nasdaq) and knows nothing of the day.

**4. Words.** "Volume adds only above 1.645 errors" stands in the plan, not in the program: a bar 2 met by 1 bp prints just "Not stopped". *Repair:* a fixed sentence, "It is not shown that heavy trading adds anything", unless both ways are above 1.645 errors.

**5. "Runs once" holds only if it ends.** The result file is written last; a crash after the first lines leaves the figures on the screen and the way open. *Repair:* write a start mark before step 0. Commit plan, programs and test before the run.

**Smaller:** the lean of the 215 late NYSE openings is not shown apart, and the plan does not say that its upper end comes off a judge's NYSE cases (both in my point 4). 970 of 1.53 million like-share rows have no closing print and take the next day's; the plan says they drop out.

**Loosened?** Not beyond my repairs. Bar 2 asks for zero where the first form asked 22, by my wording; with nothing there it still passes by luck about four times in ten (J). The 3 bp of step 0 are harmless: 13 more cases move the mean by about 1.

**Attacks that failed:** the selection is the count's, 1,701 of 1,701, without a look at the day after 9:27; every case and nearly every control has both prints, no exit is late; no official opening is 10% off the first bar and no closing print of a case 2% off the last bar; cost, bar 1 both ways, errors by day, sign of the lean, places on full days are right; no closed-year opening price is left. The nine tests pass.
