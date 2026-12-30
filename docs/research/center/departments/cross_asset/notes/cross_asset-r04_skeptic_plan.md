# cross_asset-r04: the skeptic on the plan of the screen

30 December 2026. No return after a signal and no return of a book was computed. I built the list of changes that (a) would make in 2015 to 2018 and described it by what is known at the signal, by dollars on the fill day and by counts of endings; prices cut at 31 Dec 2018. Code `scripts/research/center/cross_asset/skeptic_r04.py`, two add-ons in the scratch folder (`skeptic/more.py`, `more2.py`, outputs `out1` to `out3`). One person's code, not recomputed.
Marks: (c) computed, (r) read, (s) suspected.

484 changes by the 2% rule, 2.1 a year an issuer, at 84 of 109 issuers; ten issuers make 31%. The plan's table assumed 1.8 to 2.5. (c)

## Faults, worst first

**1. The hard fill is milder than the headline. Would flatter; drop line 1 loses its second half.**
"The worse of the close of t and the middle of the next day's range, no spread on top" costs 0.33% a change on any line-day of the list (small lines 0.39, large 0.30). The headline cost on the actual list of changes is 0.40%, since many lines pay 0.25 a side. The power table lets the hard fill stand in as 0.7%. After a signal it can cost more, if gaps close quickly; that is not known before the run. (c)
As written, "not above zero at the hard fill" is close to implied by "0.5 points at the headline cost". Double cost stands only "beside", so nothing hard decides.
*Cure:* the hard fill is the worse of the two prices **and** half a spread a side on top (0.33 + 0.40 = 0.73%, the 0.7 of the table). The same in 2019 to 2021.

**2. What happens when an issuer flickers on and off the list is not said. Would change the answer: worth 0.1 to 0.5 points a year, as much as the bar.**
109 issuers have 324 separate stretches with two lines on the list; the middle one lasts 20 sessions, 165 last under 21. A listed line leaves 606 times without having ended, 517 of them because its middle day falls under 100,000 dollars; 322 are back within 21 sessions. (c)
The plan says only "changed on the next close". It does not say whether the stake is sold when one line is left, who pays for coming back, or whether the yardstick, set at month's start, pays too. At 0.40% this costs the book between 0.1 (keep the last line, wait) and 0.5 points a year (sell and buy again each time). The power table has none of it. (c)
*Cure:* fix the list once a month, at the last close but one before the month's first session, for book and yardstick alike; in between a line leaves only by ending or by a changed or missed dividend. An issuer left with one line keeps it until the next month's list. Forced trades cost the same in both.

**3. Drop line 5 compares the rule partly with itself, and never bites. Would flatter the wording, not the figure.**
"To a sister drawn by lot" on the same days: 30% of the changes are at issuers with two lines, where the only sister is the line the rule buys. There the lot book is the rule itself. (c) In 160 made-up markets it dropped none of the 82 that passed line 1; line 2 dropped none either. (c)
*Cure:* draw among all lines on the list, the held one included, on days moved by a random 21 to 126 sessions. Or strike line 5 and say that four lines decide.

**4. The daily mean over issuers adds a little for nothing. Would flatter by about 0.1 points a year.**
If stakes are made equal each day, the bounce and the quick part of the gap are earned without a trade. From the measured gap (0.67% in a day, 1.15% in five, 1.80% in 21) this gives a single line 0.1 to 0.2 points a year, a yardstick of several lines less. (c, from the variogram)
*Cure:* one sentence: stakes are set equal at the month's start and left alone, in book and yardstick.

**5. The lasting reasons cannot be seen, and the plan does not say so. Wording, but it limits every later sentence.**
The ticker table holds no name of a series, no call date, no kind of coupon, no rank (r). Fixed-to-floating, cumulative and convertible lines cannot be told apart. The mean of 126 days takes out a difference that stays the same; it does not take out one that has just changed for good. That is the "half" row of the table, in which the lead is about zero.
What can be seen is mild: see "Sound", 2. *Cure:* say it under Claim, and show the lead of changes older than 126 sessions apart (deciding nothing).

**6. The worth to the owner is reckoned on a sum the plan cannot hold.**
"50 to 150 dollars on 10,000": with 51 to 61 usable issuers and stakes of 1,000 to 5,000 dollars the book needs 50,000 to 300,000 dollars. On 10,000 a stake is about 180 dollars, seven shares, and some 230 orders a year; at one dollar an order (my assumption) the fees exceed the lead. (c)
*Cure:* state the sum and the orders; if the owner's sum is near 10,000, say that (a) is not for him in this form.

**7. Can be read in two ways by a second coder.** Wording, each needs half a line.
- "The cheapest" of three or more: pairwise gaps have no single order. I took the lowest mean gap; it is the bought line in 97% of the changes. Say it, and that among several the largest gap decides.
- Whether sessions before the line came on the list count among the 126 (I counted them).
- Next day's middle on an ex-dividend day: the dividend must be put back (0.02% a change if not).
- Drop line 4: only filed lines **before** choosing, not only such changes after; are the 221 filled holes "on file"?
- Where the money of an ended line goes, in the book and in a yardstick set only monthly.
- Length of the blocks of months in the test of 2019 to 2021.
- The shape in the power table is the one from before the dividend table was mended (r04_plan_power.py, SHAPES). Small.

## Attacks that failed

1. **Single or stale prints.** With the middle of the day's range instead of the last price, the gap is still over 1.5% on both sessions in 81% of the changes and under 1% in 1%. Bought line at the day's low 15%, sold at the high 18%, both 2%. The second session does the work (670 changes without it, 484 with it). "Both lines traded" does nothing: days without trade are 0.05%. But the gap is young: five sessions before the signal its middle is 0.74%, 21 before it is -0.5%. The rule buys what fell in the last week. (c)
2. **Lasting reasons that show.** Bought lines are the lower coupon in 49%, the higher in 46%; held lines have 0.02 points more coupon than their sisters, stand above 25.50 on 48.6% of days against 45.9%. Held lines are more often within 90 days of their end (4.0% against 2.5%): the rule leans to lines about to be called, with little money in it (next point). (c)
3. **Selling into calls.** Lines that ended near 25 stood 0.58 above it 63 sessions before, 0.42 at 42, 0.38 on the last day: no fall when the call becomes known. Bought lines ended within 90 days in 10 of 484 cases, sold ones in 6. 43 held lines ended on the list, 40 near 25, none under 15. Neither paid by calls nor hurt by them. (c)
4. **Size.** On the fill day the thinner line trades under 20,000 dollars in 1.2% of the changes, under 50,000 in 3.7%, middle 313,000. A stake of 1,000 is no problem; 5,000 is over a tenth of the day in 3.7%. (c)
5. **A bet on rates.** High less low coupon moves together only weakly across issuers (link 0.07 over 21 sessions). The tilt of the held lines changes sign (mean 0.03 of a full step) and explains a swing of about 0.2% a year. November 2016 alone has 41 changes, 61% into the lower coupon: show it, it need not decide. (c, 2015 to 2018 only)
6. **Repaired dividends.** Such lines are 16% of line-days and 21% of changes; their changes are not crowded round the payment days (4% against 9% for others). Day and size come from the whole life, also after the signal; drop line 4 catches that. (c)
7. **Can 2015 to 2018 drop anything?** Yes, but only by cost: in made-up markets the measured shape passes line 1 in 82 to 100 of 100, the half shape in 8 to 12. It cannot support anything, as the round says itself. (c)

## Is it worth a run

For a strategy that can be Passed: no, the plan says so (5 in 100). As a cheap answer to one clean question: yes, the data are ready. The run should be stopped by a hard price, and today it is not (fault 1).

**Verdict: stands with these limits. Run after changes 1 and 2; 3 and 4 in the same edit; 5 to 7 are sentences.**
