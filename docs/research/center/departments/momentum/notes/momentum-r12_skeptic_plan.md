# momentum-r12: the skeptic on the plan `mo_day_timetable`, before the freeze

1 January 2027. Sizes in hundredths of a per cent (bp).
"Computed" means by me. "Read" means seen in code or notes. "Suspected" means not shown.
Prices were used from learning years only. Of closed years I read only the times of bars and, for the cash indices, the number of rows.
My looks at returns: 23, counting the price path around entry and exit as one look per index. Counted one by one they are 26, which is one over the limit of 25.

## Must be changed before the freeze

**1. The read crashes before its first check.**
- Where: `r12_test.py` line 221, `r12_bars.py` line 97, `r12_lab.py` line 58.
- Reason: there is a file ETXEUR 2019 (January 2019, Spain's index). `closed()` asks for it because it is in `files()`. `_bars` cuts the series at 14 December 2018, so nothing is left. `five_minutes` then takes `b.index[0]` of an empty table.
- Proof (computed): by its times the file has 0 bars after the cut. `five_minutes` on a made-up empty table gives `IndexError: index 0 is out of bounds`. I did not run `closed()` itself.
- Why nobody saw it: `proof` has no such file (learning has no 2019), and `invented` goes round `closed()`.
- What it changes: the program would have to be altered after the freeze. Section 2 of the plan ("closed files of 2012, 2015 and 2017 only") is also wrong: a file of 2019 exists and is unusable.
- To settle: handle an empty file, and test it with made-up prices.

**2. The door does not compare with the freeze.**
- Where: `r12_test.py` lines 299 to 314, against section 7 point 2 of the plan ("refuses ... with changed files").
- Reason (read): `git status` compares the files with the last commit, not with the frozen one. Whoever changes plan, settings or program after the freeze and commits gets through. The fingerprint and the commit in the row of `frozen.csv` are never read. The bench has this check (`scripts/nl/bench/prereg.py`, `require_frozen`), for the plan file only.
- To settle: compare the plan with its fingerprint, and all files of `OWN` with the frozen commit. `config/research/mo_minutes_ground.yaml` (the halves) is missing in `OWN`.

**3. The one result can be lost after the door has shut.**
- Where: `r12_test.py` lines 325 to 331.
- Reason (read): `started.json` is written first. The result is written only after `beside(m)`, which loads some 40 more files and has never run. A fault there leaves no word on disk and no second read.
- To settle: write and print the word before `beside` starts.

**4. The plan hides how thin the margin is: one bp.**
- Where: section 1 and section 2, "Cost".
- Proof (computed, learning years): about 1,340 trades a year. Each further bp for a round trip costs **5.4% a year**. 0.95 bp more and line a is missed; 1.8 bp more and nothing is left.
- Reason: the cost note says "No slippage" and "main hours" (`momentum-r12_costs.md`). The plan says neither. The entries lie five minutes after an opening, and Brent's exit lies on the settlement minute. Line c adds only 0.1 to 0.4 bp, so it does not test this.
- To settle: put both sentences and the 5.4% into the plan. Say that a CONFIRMED holds only for fills at today's average spread.

**5. Title and "who must trade" promise too much.**
- Where: title, heading, table of section 1.
- Reason: 65% of the learning gain comes from selling the three indices by day (computed from the proof file: 6.2 of 9.6). For these the plan itself says "not known for certain". For the currencies step C of the round says "Nobody is seen to be forced". Only Brent has a chain that closes.
- What it changes: a CONFIRMED would be read as "forced hours pay". The test judges a bundle. It can hold through one leg and proves no cause.
- To settle: say so in section 3, and take "must trade" out of the title.

## Should be changed

**6. Line b is the real bar, and the plan does not say it.** With the learning swing of 12.9% a ratio of 0.7 needs about 9% a year above bills, not 4. The learning years themselves reach 0.71, and 0.62 at the dearer cost (read, proof file). The closed years must repeat the chosen figure in full. Section 3 compares only a with d.

**7. Line d means nothing beside line a.** Sides are drawn evenly, so the made-up timetables centre on minus their cost (-9.2%), and the 95th stands at -1.3% (`r12_test.py` line 156). Whoever meets a has met d. It also does not guard "against years in which any timetable earned": a market that only falls gives the lot no gain on average. A fairer chance keeps the sides and draws only the hours. On the learning years that gives a middle of -8.4% and a 95th of -1.7%, and the timetable beats all 5,000 (computed). So the attack on the finding fails, but the line is decoration. Call it that.

**8. Brent has faded, and the plan shows only the mean.** By year before cost: 11.2, 4.4, 7.5, 14.6, **0.8 (2018), -1.4 (2021)**, against a cost of 3.2 (computed). Also, 4.0 of the 6.6 bp come in the last five minutes: out at 14:25 leaves 2.6, out at 14:35 leaves 4.9. So the leg hangs on a fill at the settlement minute.

**9. The t of the whole is missing.** After cost it is 1.8, after 96 looks. The table shows only t values of legs before cost, up to 4.9.

**10. A few days carry it.** The best 10 of 1,566 days bring 39 of the 57 points of six years. The best is 24 June 2016 with 5.6%. Without its ten best days the Nikkei leg has 0.2 bp left, the Euro Stoxx leg 0.0, Australia 2.0, Brent 4.3 (computed). Taking away only winners is harsh, but spreads on such days are not the middle ones. Show the word's figures without the best ten days, without weight.

**11. A stop has no word and leaves no trace.** `r12_test.py` line 323 ends without writing anything, so limits could be changed after their figures were seen. Write the outcome of the checks to disk, and say in section 5 what follows from a stop.

**12. `locked_reads.csv` is not written by the program.** Until the row is there, the bench allows the plan to be frozen anew after the read.

## Weaknesses to be named
- "No price at the exit, no trade" uses knowledge of the exit. It touches up to about 1% of days of a closed year (times only).
- Cost is today's, set against the prices of 2012 to 2020. A spread fixed in cents or points weighs more when the price is low. The learning mean of Brent was 45 dollars in 2016 and 111 in 2011. The test says what today's cost would leave, not what was earned then.
- The checks miss two things: the learning years themselves fail the line on missing days (Australia 19.6% in 2011, 10.3% in 2013), and the cash check passes in silence if a year has no rows. Neither bites in the closed years (below).
- Euro and franc are one bet (0.78 together), not two.
- The checker's own program has no lock. Only his word keeps it to one read.
- The round's rows in `trials.csv` add up to 95 forms, the plan says 96.

## Checked and found sound
- **Legs recomputed** from minute bars with my own code: Nikkei 3.55 (t 1.5), Australia 3.60 (2.3), Euro Stoxx 3.26 (1.1; the plan has 3.30, one day more here), Brent 6.60 (3.8, 735 days).
- **Bid-only quotes:** no sign that the gap makes the fall by day. The bid moves less than 0.6 bp in each five minutes around the home close and does not spring back in the next five. One reserve: the Nikkei rises by 1.0 bp between 15:05 and 15:15, and out at 15:15 leaves 2.2 instead of 3.6. In five minutes later and out five earlier leaves 4.4, 3.0 and 3.9 bp. A gap that is equally wide all day cannot be seen in these files.
- **Contract against cash:** day's changes agree at 0.95 to 0.997, furthest 5.1%. The round's own comparison with the cash index from opening to close shows no gap beyond its error (read).
- **Look-ahead in Brent:** none. Direction from 13:55, entry 14:00, the middle size ends the day before. Monday takes Friday.
- **Clock and daylight saving:** euro and franc lie 0.5 to 1.4 bp from the noon rate in every learning year, and 3.8 to 11.8 an hour off.
- **Franc sign** is right. **Parts of the account** never exceed 1.0 on any day of 2012 to 2020 (from the clocks).
- **15 January 2015, the franc shock:** the last bar before 11:00 Frankfurt ended 27 minutes earlier, so the rule does not trade the franc that day. The attack fails.
- **Missing days of the closed years:** at most 5.7%, so that check will not stop the read wrongly. Cash rows are there for all closed years.
- **The checks** print levels and correlations, no return of a leg.
- **Leaving out 2010** is right: its index files begin in mid-November.
- **9.57 here against 9.32 in the workshop** comes from counting a year as 261 days instead of 252 and from empty days.
- **The lines can fail:** a timetable with nothing behind it is AGAINST in 94 of 100 cases, and at half the size it is CONFIRMED in 4 (read, not recomputed). They agree with the charter's lines as the head gave them.

**Not done:** an end-to-end trial of the read with made-up prices. It would have gone through `closed()`, which was forbidden to me, and the automatic check stopped my attempt before it ran. The author should do it: fault 1 would have shown there.

**stands with these limits**, once points 1 to 5 are changed. As written it must not be frozen.
