# events_flow-r11: the skeptic on the plan for the one later read (1 January 2027)

No return of 2015 to 2021 computed. Of those years I used the calendar, and compared the seven files' fingerprints. Scratchpad `ef11/skeptic3`. Sizes in hundredths of a per cent.

**Verdict: stands with these limits.** Rule, lines and program agree, and the chances are right. The freedom left is in section 7 (what happens when something goes wrong) and in one yardstick. Six musts, all small.

## Musts, before the freeze

1. **Two words, and nobody says which counts.** (read: plan lines 100, 101) The checker's program runs first, then ours; "both sets of figures go to the head", and a late fault is reported "with both figures". *Changes:* the word could be picked after the figures. *Settle:* the sentence of `mo_results_auction_short_later.md` line 125: the weaker word stands until the difference is explained (gone, too small, held). The checker matches his program to 2000 to 2014 and fixes its fingerprint first; then ours runs, then his.
2. **The promised repair cannot be done, and "before a figure is printed" is open.** (read) The gate wants every file equal to the frozen commit (`r11_later.py` 62 to 67); `prereg.freeze` refuses a new commit once the row of the read exists. So a mended program could only run past the gate. In today's order the checker's figures would also be known by then. *Settle:* a written repair note of the head that the gate accepts and prints, as in `cr_low_bid_later.md` line 124; no repair once either program has shown a figure. Write a start mark before the first price: today only a finished `read.txt` stops a second run, so a stopped one leaves no bar.
3. **No reading on 24 June 2016 would stop the program** after the word is computed and before it is printed (line 174, `drop`; KeyError shown on invented data). Whether that day has a reading I did not look up. *Settle:* `errors="ignore"`, and print "no reading".
4. **Three things a second programmer must guess.** The move is a logarithm (line 94), which the plan never says: to 2014 payment days are 7.05 so and 7.09 as a plain gain (computed), enough to turn line b near 3.0. Say also: lines are judged on unrounded figures; a group needs two days of each kind (never binding on the calendar: smallest 8 and 18).
5. **The yardstick for A17 is open.** (read) P4 asks for a gain beyond the yardstick and a ratio not below it. The plan names three yardsticks (front matter, line 16); the program prints no ratio for buying every Tuesday to Friday. *Changes:* not the word, but "Passed" could be argued afterwards. *Settle:* name one now, print its ratio and the gain beyond it.
6. **Wrong or quotable against us:**
   - Line 67, "1,031 others": the calendar gives **964** (428 + 964 = 1,392, the days asked in the checks). The chances were computed with the right days.
   - Line 32, "Nobody has computed a return of this rule after 2014": the source did, for 2018 to 2020 (line 37; round page, window A). Say "nobody at this desk". Add to what was opened: the Federal Reserve's daily swing by year, used in section 4.
   - Front matter, lines 24 and 25: with a and b both missed both words apply. Add to the second "and a and c hold".

## Shoulds

1. **"The pattern lives on" can be said of payment days that lose.** Invented case: payment days -3.1, others about -10, word "small" (computed). If payment days are not above zero, add: "the dollar did not rise on payment days; the other days fell". Without any effect this word still comes in 4 to 5 of 100.
2. Line 104, "whatever the word is", with "closed on 2000 to 2021" in line 61: after "gone" another hour could be asked of 2022 to 2026. Say: only after "held", only this rule.
3. Give the ratio's formula: every weekday, bills divided by 252, times the root of 252. There are 261 weekdays a year; with the true count 0.80 becomes 0.84 (computed, to 2014). Ours is the harder one.
4. The prices are not on the gate's list: seven yen files and `fred.parquet`. The seven match `provenance.jsonl` today (computed). Let the read print their fingerprints, and the checks of section 5, which it repeats and then throws away (lines 349 to 352).
5. `report("read")` can be called without the gate (line 162). Put the gate inside it.
6. Line 78, "a third to two thirds": the table gives 43 to 65 of 100. Say "two fifths to two thirds".
7. "The head decides" after a stop: the checks have passed, so a stop now means changed files. Say that only the files may then be mended, under a new plan.

## Checked and found sound

- **Rule** (read): window, days, five minutes, weights, error and cost are those of the first look; only `r11_bars.py` changed since `3a2fc2ec`, by a choice of column. Run in memory on 2000 to 2014: 5.50, 1.33, 7.05, 3.56% a year, losses 3.29 and 4.27, as printed.
- **Words in the program** (read, tests pass): every mix of a, b and c gives exactly one. 24 June 2016 stays in the deciding figure; the version without it is computed beside it and cannot change the word.
- **Loss inside the night** (read, test): bars beginning from 3:00 and ending by 9:55, cost taken off, from the last high of finished trades. No trade to 2014 lacks it.
- **Gate** (read, not run): no freeze, no row, another period or plan, a changed file and a finished read each refuse. **Stops** as in section 5; a year without prices stops too. The calendar equals the ministry's on every day.
- **Chances** (computed, own program, 6,000 draws): all twelve rows within 1 in 100, with and without the vote day. Honest about that day: the 250 is called an example, and the loss of chance is printed.

**stands with these limits**
