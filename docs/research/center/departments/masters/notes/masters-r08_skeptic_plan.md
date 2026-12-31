# The skeptic on the plan of `ma_week_a_year_ago`

31 December 2026, before any return. (C) computed by me, (R) read, (S) suspected. No return after a signal was computed on any year; counts, lists, reports, dividends and made-up numbers only.

**Verdict: freeze after repairs 1 to 5** (1 and 2 change the result, 3 to 5 the text). Timing, data and arithmetic hold. One condition lets the wrong reason through, and one statement about the seen years is false.

## Must be repaired

**1. Condition 4 passes for plain long-term reversal.** Weeks 45 and 48 lie inside the twelve-month window, where last year's losers should go on losing (momentum); 54 and 57 lie outside, where they should recover (reversal). The mean of the four lets the two cancel.
Made-up worlds (C), in which weeks 54 and 57 lead by exactly as much as week 52, so the calendar is worth nothing:

| Weeks 45 and 48 lead by | true 18: passes all five | true 9 |
|---|---|---|
| minus two thirds of it | 96 | 36 |
| minus one third | 85 | 33 |
| zero | 50 | 25 |

With the repair the middle row falls to 0 and 5. A true calendar effect loses nothing at 18 (97) and one point at 9 (38 to 37). *Words for the plan:* "4. C = mean of the four **and** D = mean of weeks 54 and 57 alone. L - C more than half of L, and L - D more than half of L. Equality is a miss." This is stricter, so it breaks no order of the head.

**2. The saved row did not start in April 2016.** Its prices start on 4 January 2016 and the signal needs 251 sessions, so its first signal day is **30 December 2016** (C, with the row's own panel class; R: `discover_singles.csv` line 79 says 25 months, not 33). The +18.7 bp is two years, not 2.74.
- Step 0 as written mixes 189 sessions this rule has never read with the seen ones and calls them seen. That spends unread months on a gate and blurs the comparison with 18.7.
- *Words:* "Step 0: signals 30 December 2016 to 31 December 2018, the 25 months of the saved row." In "Known beforehand": "+18.7 bp, 30 December 2016 to 2018, 25 months".
- April to 29 December 2016 is then unread. The head's word names A to March 2016, so he must choose: add it to A (A to 29 December 2016, 60 months), or leave it closed and say so. It hardly moves the chance at 9 bp (38 either way), it steadies t and span A.
- The errors in the plan survive: with 25 months I get 4.1 bp for both spans, as he does.

**3. Step 0 needs fixed limits on what it shows and what follows.** *Words:* "Step 0 prints L, its error and pass or fail, no condition 4 or 5, no cell, no year. A pass is no evidence: these are the months the rule was picked on. After a miss the program may be corrected only for a fault that is shown on made-up data; the yardstick stays."

**4. The chance to print is not 39.** 39 supposes that the industry takes nothing. The only evidence on file says it takes 25% (55 to 42 bp) and 38% (87 to 54) of the 21-session sister, and all of it in the last period (R, `trials.csv` line 1940, `discovery.md`). *Words:* "A true half passes in about 16 to 23 of 100 cases, 39 at best."

**5. Two small gaps in the text.** "Lowest tenth": write "(place + 0.5) / number in the cell below 0.10", as the saved row did. Old weeks: "same eligible shares, own cells, same days as L; a day counts only if all five weeks have it".

## Answers to the head

**Q1. All conditions together** (C, 20,000 draws, months with blocks of one and three, industry form correlated 0.85 with L, old weeks 0.25):

| | true 18 | true 9 | true 0 |
|---|---|---|---|
| his errors (4.8, 8.1) | 97 | 38 | under 0.5 |
| calm A 3.3, wild B 10.5 | 96 | 39 | under 0.5 |
| errors 1.3 times | 87 | 30 | 1 |
| industry leaves 75% / 62% | 89 / 72 | 23 / 16 | |

His 97 and 39 are right and so is his link: correlation of the industry form from 0.5 to 0.95 moves 9 bp between 30 and 42, that of the old weeks by one point. **Under 40, yes.** Two conditions cost most, equally: without condition 1 it is 46, without condition 5 it is 45; without 3 or 4 it is 39 and 38. The cause is a bar of 9 for a truth of 9, a coin toss by design. **Condition 2 can never fail:** L above 9 is above 7. The plan has four conditions, not five.

**Q2. The yardstick does not make or break it.** (C, every fifth day of the 25 months.) 95% of the saved row's shares are eligible under the plan; 76% of its chosen are chosen again; 22% of the plan's chosen are companies the row could not rank. Its chosen lie in the plan's cells as its lists do (within 4 points), so the old lead did not come from size or swing. If the 24% that change were worth nothing, 18.7 would still be about 14. So step 0 will nearly always pass; it is a guard against a broken program, and as such sound. The bar of 9 is right for that.

**Q3. Dividends and splits: harmless.** 3.2 to 4.2% of the chosen have an ex-day in the holding week, 4.0 to 4.7% of all; the gap of under one point times any plausible drift is below 0.1 bp. It does recur (68 to 75% of those with one in the signal week). Late dividends: 99.91% of 8,746 stand on the same day as in our own panel, none late (R, `panel/checks.json`). Splits: 2 to 3 in 10,000. Endings in the holding week: 9 to 19 in 10,000 of the chosen, 8 to 11 of all; in A and B none of the chosen ends with a loss of 30% or more, they are nearly all takeovers. The choice of ending table does not matter.

**Q4. Partly.** With repair 1 the weeks separate the calendar from plain reversal. They **cannot** separate "same report week" from "drops out of the twelve-month window": both happen at week 52 only. Only the split by reports can, and it is shown, not judged. Reports recur after 251 sessions (30% of 148,355; 12% after 252). The plan's distance finds last year's report for 56% of the shares that report in the holding week, 251 would find 62%. Keep 252, it is the row's own; another distance is a new variant.

**Q5. No off-by-one.** `features.py` line 104: close 246 over close 251 ago = returns of t-250 to t-246. Held t+2 to t+6 (`dlib.forward`, close t+1 to t+6). Distance 252, as the plan says.

## Only to be said

- **The card's reason carries little.** Only 9.2% (A) and 8.0% (B) of the chosen report in both weeks, against 4.5% of all. If the reports are the reason, those cases must earn about 100 bp each for 9 bp in the mean, 200 for 18. "Mostly the week of the same report" is false for nine cases in ten.
- **A pass will flatter.** At a true 9 a passing L reads about 13 (C).
- **A miss at half size proves little.** With the lead's odds of one in eight, the look ends in "dropped" in about 95 of 100 cases.
- **7 bp is a model.** The lowest third trades 5.9 to 6.7 million dollars a day in the middle. At 14 bp a true 9 loses money.
- **B holds the echo of the crash:** signals of late February to April 2021 rank by the crash weeks of 2020. Show L without them.
- Chosen shares sit a little high in the swing of their cell (0.54 to 0.60 instead of 0.50), the top tenth as well; no lean by direction. Being inside the yardstick takes a tenth of the lead, as in the saved row.
- The industry rule loses 1.0 to 1.5% of the cases; no cell falls under 20 names; no day under 172 chosen.
- SIC code, kind of share and company number are today's (R, panel specification). No sign of harm, not measured.

## Not checked

The run program (none exists yet), the account of ten places, auction fills, `sharadar_reason_v1` case by case, 2019 to June 2020 under the new yardstick, whether other rounds read April to December 2016 for a sister rule.

**Stands with these limits.**

## The program

31 December 2026, `r08_week.py` read whole, before the freeze. **Verdict: freeze after repair 1.** It does what the plan says; I found no fault that moves a figure. No return after a signal was computed on a real year; `step0` and `look` were not started.

1. **A changed program can still open A and B.** `run_look` only adds a NOTE when the program is not the one of step 0, and it does so after the figures exist. *Repair:* in `guard`, for `look`, beside the check of plan and settings: `if s.get("program") != sha(Path(__file__).resolve()): raise SystemExit("REFUSED: the program is not that of step 0")`; the NOTE goes; one test.
2. **Plan, table of chances, true 0:** "under 0.5" becomes "0.5 to 1.2". My figure rests on an industry form that follows L at 0.85.
3. *To be said:* `HEAD_WORD` is the hash of an open file, so any agent can make it. It stops accidents, not intent. After a missed step 0 the file `step0.json` blocks a second run; only the head may remove it.

**Checked with my own code (C)**
- *Rule:* plain loops written from the plan against `work`, on six made-up worlds with gaps, marks, endings, late starters and missing SIC codes. 576 day figures (L, industry form, four old weeks) agree to 1e-16, and the same days are empty. This covers days, cells, tenth, fill, exit, endings, like shares, five cases and five others.
- *Choice on the real panel:* 99.9% of the program's chosen in A and B are those of my earlier count. The last signals are 22 March 2016 and 22 December 2021, sales inside the spans.
- *Error:* against the exact variance of the blocks, two spans of 51 and 18 months: 3.23 (exact) and 3.24 (program) for one month, 3.34 and 3.36 for three. The seed moves it by 1.5%.
- *Read:* equality is a miss in all five; condition 4 uses L, C and D on common days; the loader stops at the span's last day. His tests pass.

**The 1.2%: harmless, and mostly a trait of his panels.** 400 fresh empty panels: 1.0% pass all five, 1.25% condition 1; L strays by 3.99, the error says 3.85, a gap within the noise of 400 draws. The industry form follows L at 0.984 there, because his shares have no industry in them, so condition 5 stops almost nothing. With 0.98 my own draws also give 1 in 100. An L above 9 at an error of 4 is luck in 1.2 of 100 cases. The new bound (4 of 60) is weak but honest: a program with 5% false passes would slip under it in about 8 of 10 runs. The 570 and 400 panels carry the proof, not that test.

**The 14 readings:** none favours a pass by more than the 2% of the error in no. 7, and with an error near 4 the bar of 9 binds, not t. No. 4 (other chosen shares count among the others) works against a pass. No. 5 is what I meant. The gap in the last row of the count comes at least partly from reports filed in trading hours: 12% of them, he leaves them out, I had kept them.

**My five repairs landed as meant.** Step 0 also prints t, which is L over its error, so nothing new.

**Not checked:** the account by lot and the other lines under "Shown" beyond reading them; endings and ex-days against a second source.
