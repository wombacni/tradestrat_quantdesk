# models-r08: the skeptic (31 December 2026)

No return, mean, ratio or rank link of a signal or rule was computed. Swings come from books dealt by lot (14 shapes looked at). The plan's own inputs were built for holdings, trading and fees only.
[C] = computed by me, [R] = read, [S] = suspected. Page = `rounds/models-r08.md`, plan = `notes/models-r08_plan.md`.

**Advice to reject: stands, but not for the reason given.** The low swing is mostly the choice of ten a side. The reason that holds: the signals must earn a ratio of about 1.1 before costs, and nothing on record gives more than a fraction of it.
**Plan: stands after named repairs** (1, 2, 5 and 6 below). As written it must not run: its strength signal is not strength.

## Faults, by weight

1. **Signal S does not measure strength of the last year.** Plan step 6 and `r08_ways.py:40-42` fit with a constant over 104 weeks, so the own moves of the 104 weeks add up to zero (checked, exact). [C]
   The sum of weeks 52 to 5 then equals minus the sum of weeks 104 to 53 and 4 to 1. A fund that rose steadily gets zero. A fund with a year of history gets minus its last month.
   *Figure:* link between S as written and S without the constant: 0.48 to 0.86 by year, 0.48 in 2010, 0.58 in 2013. [C]
   *Repair:* add the constant back to the own move for S, A and R, and say so in step 6.

2. **Trading is counted at half of what the plan does.** The bill rests on lots that fade over 13 weeks (`r08_form.py`, page line 60, "about 5 times"). R is new every week and has the widest ranks beside S. I built the four inputs (weekly stand-in, no later price joined). [C]

   | | 2008-2014 | 2015-2021 |
   |---|---|---|
   | Link of the score with itself four weeks before | 0.41 | 0.34 |
   | Traded a year, times the money: page / plan's inputs | 5.1 / **9.0** | 5.6 / **11.2** |
   | Trading cost, points: page / plan's inputs | 0.41 / **0.70** | 0.33 / **0.65** |
   | Loan fee (more young funds are sold short) | 0.78 / 0.88 | 0.72 / 0.75 |
   | Whole bill with missed interest | 1.3 / **1.7** | 1.5 / **1.8** |

   Still under the head's 3%. *Repair:* put these figures into section 2 of the page, or slow R down before the plan is approved.

3. **The reason given for rejecting is not the head's, and is half wrong.** The two stop lines of step 1 (under 8 directions, over 3% cost and loan) are both passed. The advice rests on a guess of 1 to 2 points without an error beside it. "Swings only 5%" is no reason by itself: a ratio does not depend on the swing, only the bill does, and the bill is 0.3 to 0.4 swings.
   Without any bill the book would still need 0.75 x 4.6 = 3.5 points, about twice the guess. *That* carries the rejection. *Repair:* say on page and card that the head's lines are passed and the advice is a judgement on the signals.

4. **5% is a choice, and it is measured on one part, not on the four of the plan.** [C], 30 lots each, 2008-2014 / 2015-2021:

   | Shape | Swing % | Bill in swings |
   |---|---|---|
   | Page's lots, plan's form | 4.8 / 5.0 | 0.28 / 0.29 |
   | Lots with the funds' true links | 5.3 / 5.6 | 0.23 / 0.24 |
   | the same, half of the score fresh each time | 5.1 / 5.4 | 0.32 / 0.33 |
   | True links, no cap, score not made neutral | 7.4 / 7.5 | 0.16 / 0.18 |
   | True links, five a side | 7.4 / 7.7 | 0.18 / 0.19 |
   | Five a side, shorts from 100 million a day | 7.4 / 7.8 | 0.14 / 0.15 |
   | Stakes by one over own swing | 4.8 / 5.0 | 0.26 / 0.28 |

   - A signal book swings a little more than a dealt one (its picks share themes). The average of four staggered parts swings a tenth less than one part (4.6 against 5.1). The two cancel: about 4.6 to 4.9 for the plan.
   - **So the head's 7% was reachable: five a side.** With the plan's own inputs five a side trades 14 to 16 times the money. Its bill is then 2.1 points on about 6.7, or 0.31 swings against 0.37 for ten.
   - That lowers the ratio needed before costs from 1.12 to 1.06. **No shape I tried rescues the card.** Fewer names also means fewer bets.
   - Ten bought against the four broad funds sold short swings 4.5 / 4.8, but drops the two signals that live on the short side.
   *Repair:* one line on the page that 5% belongs to ten a side.

5. **The hold band is nearly the whole short side.** Plan 3.3 keeps a stake while it ranks in the first 20. In 2008-2014 fewer than 25 funds may be sold short in 19 of 91 decisions, fewer than 30 in 44. [C] There "first 20" means "not among the best few". Only 7 of ten shorts are among the ten worst. In 4 of 91 decisions the same fund is bought and sold short. [C] `r08_lot.py:pick` allows it and the plan is silent.
   *Repair:* band as a share of the side (say the first half), and a fund on one side only.

6. **Sentences that can be read two ways.** [R]
   - H: "three older funds" out of the set or the whole table; link of returns or of own moves; what if none has 252 sessions before the launch.
   - A and R use own moves of 63 and 5 sessions, step 6 defines weekly ones only. S counts weeks, the data end on a Thursday.
   - "First 20 of its side": among all funds or among those that may be sold short (the code does the second).
   - Theme stop: gain before or after costs; link by size or by sign; at the decision or over all years; does it hold when the gain is negative.
   - Section 6 shows a result "with and without" faulty weeks but does not say which decides. It must be "with": the fault is only known a day later.

7. **The guess of 1 to 2 points is fair to kind, not harsh.**
   - Launch: with the plan's inputs 4.1 of ten shorts are under five years old in 2008-2014, but so are 2.5 of ten longs. Net 0.5 points a year, then 0.03. [C] The page says 0.7 and 0.15; its own "one in ten later" gives 0.3, not 0.15.
   - Strength: the one record on funds (`xs_premia`) lost before costs in the same years. Attention and last week: no source, so zero is as good a guess as one.
   - At 2 points before costs the true ratio after costs is 0.06, and the look would pass in 3 of 100 cases; at 1 point in 1. [C] **The look could hardly change anyone's mind.**

8. **The years are less unseen than the plan says.** The launch paper covers 2000 to 2019, so five of the seven confirming years lie inside its sample too. The page admits it for development only. Fund momentum was already read here on 2009 to 2018. *Repair:* say it in the plan's head.

9. **The bill: direction right, size assumed.** [R]
   - The trading rule is six to ten times the measured middle, the fee sits between two sources five times apart. Both are said openly.
   - Full loan fee and full loss of interest together may count twice for easily lent funds: a broker who keeps the interest often charges no fee there. [S]
   - The 2022-2026 column carries over trading and fee of 2015-2021 without saying so. Its 2.0 points of interest hang on the broker alone.
   - None of this decides: with no loan fee at all the ratio needed before costs is still about 0.93.

10. **Small.** Young funds that may be sold short: page says "1 to 3" after 2011, its own table has 5 in 2021. Own swing of a fund with 26 weeks is about a tenth too low (five fitted numbers, `o.std()`).

## Checked and right

- Funds above 5 million a day: 216, 372, 603 at the end of 2008, 2014, 2021, from the raw table with my own lines. All sums across the columns fit.
- ETF lines ended by 2021: 1,149, as in the output of `r08_base.py`; 44 ever above the floor before the name rule (31 after it is plausible).
- T-bill means 0.27, 0.81, 3.98%. Missed interest as half of it on the whole money: right, no double count with the swing.
- Floor, twins, links, own swing use past days only. No look-ahead found but the last name, which the page admits.
- Net of broad markets holds: the four broad funds explain 3 to 6% of the dealt book's scatter.
- The theme stop can fire and does not always: in made-up worlds it stops 9 to 17 of 100 books that pass 0.75. Largest theme 16% of the scatter, about 12 equal themes.
- The chances in the plan's section 5.

## Not checked

The papers themselves; the spread estimate from minute bars; the comparison with the second source; the name rule fund by fund; daily instead of weekly inputs; endings by reason.

**Verdict: advice stands with these limits. Plan stands after repairs 1, 2, 5, 6.**
