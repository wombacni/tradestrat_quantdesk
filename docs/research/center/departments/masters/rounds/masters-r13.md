# masters-r13: everything insiders do, read together

2 January 2027. A long round. Stage: scouting, foundation and design, mended after the skeptic (section 13). **No return after a sign or a rule was computed in any year; nothing of 2022 or later was opened.** Lead: `rc-lead`; two scouts.

## 1. What I change after the last feedback

- **The budget of looks stands before the first look:** 40 (last time 386 forms on seven years).
- **Every line says whether it is before or after cost,** and a second person builds the rule from the words before the check, because the order of ties was worth a quarter of the ratio last time.
- **The bill for a real account comes before the curve** (section 7), and so does the question where cost sits: last time the gain lay in the thin goods.
- **Plan and result of a look are two commits;** the program refuses without the first.

## 2. The question, and what the desk knows

An officer buys, sells by habit, sells out of habit, skips his sale, exercises and keeps, gives away, sells by plan. Do these together say more about the next three months than the best of them alone, and more than last year's price?

Memory searched with eight wordings. Purchases were asked five times and gave nothing that lasts (`ev02` -0.5 points a year against its group, `ev56` +0.7, `US08` -0.1 and -1.8, `US18` +1.3 and +0.4, `discovery` D1 no lead of 10 bp in five days). Silence, kept exercises, gifts, free sales, plans: never. `ml_signal_crowd`: 175 published signs joined became four times calmer and brought nothing after cost.

## 3. Foundation

45 sources ([scout A](../notes/masters-r13_scout_a.md), [scout B](../notes/masters-r13_scout_b.md); none of the papers counts cost).

**Read by me.** *From first to last page:* Hong and Li, silence, draft 2016 (63 pages); Aboody, Hughes, Liu and Su, exercises kept (32). *In part:* Heckmann, Jacobs and Schwarz, the joint score, accepted by the JFQA, 2026 (main text and all its tables, pages 1 to 64; of the appendix the definitions of most signs and the US rows).
**Read by a scout from first to last page:** Biggerstaff, Cicero and Wintoki 2020; Gao and Ma, draft 2013; Larcker and others 2021; Carpenter and Remmers 2001; Avci and others 2021; Jeng, Metrick and Zeckhauser 1999; Marin and Olivier 2006. All others in part, as abstract or as a search summary, marked line by line. **Not opened: Cohen, Malloy and Pomorski 2012** (only the authors' own summary), Cicero 2009, Yermack 2009 (summaries).

**The paper that asks our question already gives most of the answer.** Heckmann and others count 16 signs for and 17 against a company, buy at +2, sell at -2, hold one month; US 2003 to 2021, after six factors:

| US, points a month, before cost | each company alike | by company size |
|---|---|---|
| follow every insider trade | 0.91 | -0.03 |
| the joint score | 1.18 (bought 1.27, sold +0.08: **the sold do not fall behind**) | **0.11** (t 0.5) |
| joint less every trade | +0.27 (t 4.9) | +0.14 (t 0.9) |
| all rich countries, held three months: joint; joint less every trade | 0.66; 0.17 | 0.02; 0.13 |

- Joining helps, by some two points a year at three months, and it lives in small companies. Against the **best** single sign: not reported. Six learning machines were no better than the plain count.
- Cases are timed by the day of trade; by the day of filing the mean of all regions is 0.06 a month lower.
- **What is new here is narrower than the order hoped:** exercises, gifts and plans are not in their score; above a line of liquidity, by filing time, after cost, against like shares and against the past year's price nobody has asked.

**Silence is two things.** One habitual seller skips his month: good (Hong and Li, +0.26% a month over like shares, t 1.7, three months, 1988 to 2013; less where lawsuits are unlikely: nothing). A whole company where nobody trades for half a year: bad (Gao and Ma, -2.5% a year against companies with sellers, but -1.4 in 2003 to 2007 and weak by size). Both can be true, and both are signs here.

## 4. The chain, and what each source says of its links

(a) habits are real: yes, two thirds of them break in the third year, so a break is the usual case and no rare event. (b) What breaks a habit is a choice: in part; who left or sold in another month looks the same. (c) A choice against his own purse says more: for purchases yes, for kept exercises disputed (+4.1% in months 2 to 13 over size, but all who exercised and even those who did not beat that yardstick). (d) Several alike say more: a little (more silent persons: no error-proof gain). (e) Slow price: for silence yes, for the joint score half is gone after six months. (f) Not only price: **counted here, section 6.** (g) After cost: nobody has shown it.
On the other side: who reads every form alike, or sees no form and thinks nothing happened. He goes on because the work is dull and the gain small. **That is a weak wall:** data sellers have offered the habit split for years (from memory).

## 5. The signs

Formulas in [`r13_signs.py`](../../../../../../scripts/research/center/masters/r13_signs.py), each with an invented person who must get it and one who must not (`check`); cutting later forms away changes no earlier month. Officers and directors; the minute of acceptance decides; a line counts if filed within ten business days (gifts three to sixty). Decision day t is the third session of a month, when the last sale of the month before is on file; fill at the close of t+1.

| Sign | Way | In words | What speaks against it |
|---|---|---|---|
| `buy` | + | bought for 10,000 dollars or more, no plan, no habit of three years that is known | large companies since 2003: nothing; five screens here. Only 12% of these buyers have traded long enough to have a habit at all, so Cohen and others lend it no size |
| `silent` | + | sold in this calendar month two years running, not this year, still files and holds shares | t 1.7; nothing known after 2013. 23% of them sold in one of the two months before, 48% sold last year by a named plan: "skipped this month", not "sells no more" |
| `kept` | + | paid 10,000 dollars or more for options with over a year to run and let go of nothing for ten days | the past year's price explains exercises (Carpenter and Remmers); the source waits 30 days (five gave it the same), 14% of ours sell after day ten |
| `free_sale` | - | sold a fifth or more of all he holds, 100,000 dollars or more, outside plan, habit, tax and exercise | sales as a whole foretell nothing |
| `sold_early` | - | exercised options with over **six** years to run and sold 90% at once, no plan | the source's "early" group, about -5% in its year by my mean of its five rows; all sellers together zero |
| `silent_buyer` | - | bought in this month two years running, not this year | t -1.9 |
| `gift` | - | gave away 100,000 dollars or more, not inside the family, **and told it later than two business days after** | no fall after gifts told at once; the figure after the form is for holders of over 10%, not for officers |
| `short_plan` | - | sold under a plan less than 60 days old by the footnote | no error given in the source |
| `quiet` | - | nobody in the company bought or sold for half a year | fades after 2002 |
| `habit_sale` | 0 | the seller of `silent` who sells again | **the control:** it must show nothing |

*Example, silence:* an officer sold in March 2013 and March 2014, got a grant in November 2014, sold nothing in March 2015. On 3 April 2015 the sign is there; the order goes in on 6 April. A colleague who sold on 30 March 2015, on file on 1 April, is the control.

## 6. The breaking questions

[File](../notes/masters-r13_file.txt), [counts](../notes/masters-r13_counts.txt). 7.3 million lines of officers and directors, 2006 to 2021; on average 2,430 companies a month above the line (1m dollars a day, 5 dollars, a year of prices), ended ones included.

**Is the file whole? Yes, with three holes.** 96 to 98% of the liquid companies have a form every year; no month is thin; one person under two numbers in 0.2% of pairs; 99% of sales are filed within ten business days. *Holes:* (1) no Form 5 at all, so the gifts reported latest, whose givers did best, are missing; (2) no box for plans before 2023: a plan is known only if the footnote says so (30 to 60% of sales), and its day only in half of these; (3) a third of all "exercises" are vesting shares without a strike: no choice, out. Taken for kept options they would have filled the sign with pay days.

| Above the line | Cases a year | Held at once (middle, lowest month) | Past year's place | Named by price, size and industry alone |
|---|---|---|---|---|
| `buy` | 1,640 | 356, 170 | 0.43 | 0.65 |
| `silent` | 2,140 | 402, 158 | 0.47 | 0.69 |
| `kept` | 494 | 98, 51 | 0.57 | 0.66 |
| `free_sale` | 1,359 | 324, 72 | 0.59 | 0.66 |
| `sold_early` | 490 | 109, 15 | 0.66 | 0.73 |
| `silent_buyer` | 277 | 56, 22 | 0.53 | 0.69 |
| `gift` | 509 | 87, 37 | 0.58 | 0.72 |
| `short_plan` | 596 | 116, 26 | 0.60 | 0.68 |
| `quiet` | 4,270 | 488, 300 | 0.45 | 0.68 |
| *buys after a fall of 20%* | 416 | 60, under 5 | 0.25 | **0.88** |
| *buys at his other company* | 1,214 | 264, 142 | 0.50 | 0.61 |
| *sells here, buys there* | **21** | 5, under 5 | 0.64 | 0.59 |

Last column: a machine that knows only size, past year, half year, last month, swing and industry tries to pick the companies with the sign, learned on other years; 0.50 is a coin, 1.00 would mean the sign holds nothing of its own. Past year: 0 worst, 1 best, middle 0.50.

**Out here, with the reason** (the bounds, 30 companies held and 0.80 in the last column, were written down after the table was seen; no sign lies near them):
- *Buying after a fall* is the fall in another coat (0.88). It is looked at only inside `buy`.
- *Sells here and buys there:* 21 cases a year.
- *Buying at his other company:* cases enough, but no source gives it a direction or size in the US. Signs come from sources, so it stays out.

**How the nine signs go together.** Mostly apart: no link above 0.16, except silence and its control (0.33, the same companies). What takes money off the table goes together (`sold_early` with `kept`, `free_sale`, `gift`, twice as often as chance). 64% of company-months carry a sign, 18% two or more: **a sign is the rule and not the exception.** In the middle month 51 companies stand at +2 and more (lowest month 19), 458 at +1, 710 at -1, 93 at -2 and less. One person shows two signs in the same month in 0.8% of cases, so "the picture of one person" must be drawn over a year, not a month.

## 7. The sums

[Output](../notes/masters-r13_sums.txt). Three months held, monthly thirds: four round trips a year. Two cost lines for one side: **0.7 points a year** by rank (models-r05), **1.2 on the hard line** with 0.40% for half a spread under 5 million dollars a day, where 27% of the company-months lie (`silent` 0.9, `buy` 1.4, `quiet` 1.7).

| For 4 points a year after cost | Lead needed before cost: usual, hard |
|---|---|
| long only, over like shares; over the index too, if like shares keep up with it | **4.7, 5.2** |
| long, an index future sold | 5.2, 5.7 |
| neutral, ordinary account, T-bills 0.5%, fee 0.5 to 1.5%, both sides together | **6.4 to 7.4,** 7.4 to 8.4 |
| neutral, ordinary account, T-bills 4% | 9.9 to 10.9, 10.9 to 11.9 |
| neutral, each short with its own dollar | 10.4 to 15.9 |

**What the sources measured for these forms, before cost:**
- Silent sellers less silent buyers, three months, 1988 to 2013: 7.7 points a year over like shares (t 2.6), **3.5 by company size** (t 1.1); by four factors 6.1 and 6.8. The silent sellers lead by 3.2, the silent buyers fall behind by 4.5.
- The joint score less every trade, rich countries, three months: 2.0 alike, 1.6 by size; US, sold shares: no lag.
- **So the neutral form needs at yesterday's T-bills about what the best source measured with every company alike, twice its figure by size, and at 4% more than any.**

**How wild:** at 4 points a ratio of 0.7 allows a swing of 5.7% a year. Books by lot against like shares: 40 companies 6.0%, 80 4.2%, 200 2.9%, 400 2.1%. **Forty names swing nearly three times as much as four hundred.**
**Accounts:** 25,000 dollars make 40 places of 625, and 320 orders a year, at a dollar each 1.3% of the money; 100,000 make 100 of 1,000. As many short and fully paid: half of that a place.

**What one half can show** (6.5 years, swing 1.3 times that of lots). With 400 held a true lead of 3 points stands two errors above zero in 80 of 100, 2 points in 46; with 100 held 4 points in about half. The joint book of section 10 (both sides): true 3 points 73, 4 points 93; its narrow form from two signs on: 4 points 19. **So only the wide joint book can be judged, not the narrow one an account would like.**

## 8. The lot: written, not drawn

[`r13_halves.py`](../../../../../../scripts/research/center/masters/r13_halves.py). Of each year 2009 to 2021 one half year is for learning, one is left alone; six or seven of the learning halves begin in January, which ones says the lot. **What belongs to a half is the month of the return, not the case:** a company chosen in May earns May and June in one half and July in the other. So nothing held for three months leaks a return. What leaks is likeness of neighbouring months; the check shows the first two months of each block apart.

**The seed is the commit that brought the program, found by the program itself.** Tried in a throwaway repository, refused: a draw before the commit, a second draw, a list written by hand or changed, a new list after an old one was committed, returns before the list is committed, months of the closed half, the closed half without a committed plan, and a second opening even with its mark deleted. Throwing the list away and making an empty commit gives the same lot again.

```
git commit ... (all r13 files)            then
$PY scripts/research/center/masters/r13_halves.py draw        then commit r13_halves.csv; never touch r13_halves.py again
```

**The half left alone is not unseen for everything:** five screens here read purchases in both halves, and Heckmann's US years 2003 to 2021 hold both. A yes there would confirm a printed result on other shares, by filing time and after cost. It says nothing about later years; those would need 2022 on.
*What prices were used for before the lot:* traits on the evening of t, and the swing of books dealt by lot among all companies, over all months of 2009 to 2021 (section 7, B and F). Only swings were printed, no mean, nothing after a sign. `r13_sums.py` refuses to run once the lot is on file.

## 9. Like shares, fill and cost

**Like shares:** the twenty nearest companies of the same of twelve industry groups, above the line, without this sign for three months; near by place in dollars traded (counts double), past year without the last month, half year, last month, daily swing. Chosen at t, kept to the end. They fit: case and like shares differ by 0.02 of a place in size and in the past year, 0.04 at most for any sign ([all signs](../notes/masters-r13_look1_before.txt)).
**Fill:** filing known by the evening of t, order for the close of t+1. **Cost:** half a spread of 0.03, 0.05, 0.11 or 0.20% by rank in dollars traded, each way; the hard line of section 7 beside it. Endings by the desk's table (bankrupt -100%, thrown out -55%, a deal the last price).
**Lead** = mean of the cases less like shares in each holding month, mean of the three tranches. **Error** over months, with two neighbouring months.

## 10. The joint book, the budget, and one line for all signs

**The joint book** ([`r13_like.py`](../../../../../../scripts/research/center/masters/r13_like.py)). Score of a company = good signs less bad signs, each of the nine counted once if anybody showed it now or in the two months before. **Every company above zero is bought, every one below zero sold, money in proportion to the score,** renewed each month. Like shares are companies with a score of zero. A narrow form takes scores of two and more. Among equal scores an account takes the one with more persons, then a lot with a fixed seed.

| Looks | What | Number |
|---|---|---|
| 1 to 10 | each sign alone: `silent` with its control, `buy`, `kept`, `free_sale`, `sold_early`, `gift`, `silent_buyer`, `short_plan`, `quiet` | 10 |
| ~~11 to 14~~ | ~~`kept` and `sold_early` against all who exercised; inside `buy` and `silent`~~ left out (section 17) | 0 |
| 15, 16 | the person: his signs of twelve months, one against two or more | 2 |
| 17, 18 | the board: one person against several who chose alike; for and against at once | 2 |
| 19 to 21 | **joint, all nine with equal weight, no choice by results:** bought, sold, both | 3 |
| 22 | its narrow form | 1 |
| 23 to 25 | weights by each sign's own lead, shrunk by its error; weights learned each year from past learning months; the mean of equal and learned | 3 |
| 26 to 29 | what hurts: the same machine on past year and last month alone; joint without the best sign; joint without `buy`; the same scores dealt by lot among like companies | 4 |
| 30 | joint in the less and the more traded half | 1 |
| 31, 32 | one and six months held | 2 |
| 33 to 36 | as an account on both cost lines: 40 and 100 names long, future sold, neutral | 4 |
| 37, 38 | joint freed of swing; joint over the yardstick of the price book (section 18) | 2 |
| | kept back (four freed by 11 to 14) | 4 |
| | description after look 1, section 14 | 2 |

**One line for all nine signs, in the sign's direction, before cost:** *pillar* 2 points a year and two errors, above zero without its best half year (`silent` also a point above its control); *block* its own cost and one error; else *not carrying*. No sign is ever turned round.
**What chance does with this line:** a worthless sign is called block or better in 13 of 100 worlds (16 without a control), a pillar in 2 or fewer. Of nine worthless signs at least one is called block in about 8 rounds of 10, and one a pillar in up to 2 of 10. So a block alone means nothing, and the joint book of looks 19 to 21 uses no word of this line.
**Stops.** No pillar after look 10: looks 19 to 21 are taken once, and the round ends. After look 21 the bought side under 4.7 and both sides under 6.4: no account, looks 33 to 36 stay closed.
**"More together than the best alone"** in the check: both sides of the joint book together two errors above zero, **and** their lead for each point of swing above that of the best single sign, chosen in the learning half. Beside it: what the joint book keeps without that sign.

## 11. Look 1, settled before it is taken

**The seller who did not sell, and his control who did,** learning half, three months, before cost. First, because it carries the new part of the chain, has the most cases of a choice and the only source that measured against like shares.
Cases: 27,682 and 20,235 on 156 decision months, both halves. [Trial](../notes/masters-r13_look1_before.txt) on 200 invented worlds: nothing planted, 0.0 points found; 3.2 planted, 3.1 found; error 0.8 in a tame world, about 1.1 expected in the real one. The control is another kind of seller (54% sold in the two months before, against 23%), so the difference of the two is a hint at the choice, no proof.

| The line (before cost, points a year) | Word | Of 200 invented worlds: nothing, 2, 3.2 planted |
|---|---|---|
| lead 2.0 or more, two errors, 1 point or more above the control, above zero without its best half year | **pillar** | 1, 55, 151 |
| lead 0.6 or more (its own cost), one error, above the control | **block** | 24, 104, 42 |
| else | **not carrying** | 175, 41, 7 |

## 12. First odds, before any figure

| | Head | Lead, first | Skeptic | Lead, after him |
|---|---|---|---|---|
| The signs together say more than the best alone, on the half left alone | 1 in 5 | 1 in 6 | 1 in 12 (1 in 20 in the narrow form) | **1 in 8** |
| Point 9 (neutral 4 points and 0.7, or long 4 above index and like shares) | 1 in 15 | 1 in 35 | 1 in 60 | **1 in 45** |

## 13. The skeptic on the design, and what was mended

A fresh `rc-skeptic` ([note](../notes/masters-r13_skeptic_design.md), own code `skeptic_r13.py`; no return, nothing of 2022). **Verdict, literally: "Open the workshop after these changes: before the lot points 1, 2, 3, 7 and 12; before look 1 also 8; points 4, 5, 6, 9, 10 and 11 are words, cost lines and three looks, due before look 2. The design stands with these limits."** All twelve are made:

| | Found | Mended |
|---|---|---|
| 1 | the joint book had no cut and no like shares; its count on the page was of another book (79 and 176 instead of 38 and 189) | section 10; counted anew with its power |
| 2 | the lot could be redrawn after an empty commit, a list written by hand passed, the closed half opened as often as asked | section 8; tried again, all refused |
| 3 | only look 1 had a line; of nine worthless signs one leads by 2 points in 56 of 100 rounds | one line for all, chances in words, the stop asks for a pillar |
| 4 | "two to three times what any source measured" was wrong: the silence paper has 7.7 points for the neutral form | section 7. **My mistake,** on a page I had read |
| 5 | the half left alone is not unseen for the joint question | section 8 |
| 6 | `gift`, `buy`, `kept`, `sold_early` were not what the sources measured; 61% of the gifts stood where the source finds no fall | gifts told late only; over six years to run; words for the other two |
| 7 | **look-ahead:** 4% of `silent_buyer` rested on purchases filed after t; an unstable sort moved 1% of `silent` | habits count once on file; two more invented persons; tables built anew |
| 8 | size halves and half years printed beside look 1 without being counted | taken out; size is look 30 |
| 9 | cost too low for thin companies | the hard line |
| 10 | signs dealt by lot and exercisers as a yardstick were missing | looks 11, 12, 29 |
| 11, 12 | silence is no proof of a choice against the control; the coin left the season open | words; six or seven halves from January |

*Attacked in vain:* the arithmetic of silence, when "kept" is known, joint filings, today's company numbers, leaks through the month of the return, like shares, companies under an agreed deal, the error of the trial, the figures of section 3. His own rebuild agreed in 99 to 100% of cases, but for the fault under 7. The mended programs were checked by me and by the invented persons, not by him again.

## 14. Look 1: the seller who did not sell (taken once, 2 January 2027, 01:55 UTC, programs of commit ec99c39b)

Learning half by the lot: 77 months, seven half years from January and six from July. [Figures](../notes/masters-r13_look1.txt), before cost:

| Three months held, points a year | Lead over like shares | Error | Months above zero |
|---|---|---|---|
| **silent** | **+0.4** | 0.8 | 56% |
| control, sold again | 0.0 | 1.2 | 49% |
| first less second | +0.4 | 1.1 | 49% |

**By the line: NOT CARRYING.** It wanted 0.6 points and one error for a block, 2 points and two errors for a pillar. The source's 3.2 points are 3.5 errors away: for companies of this size, in these months, that figure is ruled out. Two points are just at the edge; half a point stays possible and would not pay its own cost.

**Is it the machine? No.** Without any sign, all companies above the line made 24.6% a year in the learning months, two broad funds of smaller companies 24.1 and 25.4, and they move together 0.99. Prices that more than double in a month add 0.2 points to the average of all companies. One like share dealt by lot in place of each case gives +0.1, scatter 0.7. Nothing is mended.

**What makes the figure: nothing one could point at** ([description](../notes/masters-r13_look1_apart.txt), ordered after the look; two new comparisons, counted).
- *Half years:* 5 of 13 above zero, scatter 2.8 where the months alone let expect 3.3. Without the best, 0.0.
- *Industry groups:* nine with enough companies, none beyond two errors.
- *Traded less or more:* -0.3 (error 1.5) and +0.7 (1.0). The source has it in companies few watch.
- *Month of the holding:* +0.1, +2.4, -1.1 (errors 1.0 to 1.2). The second stands 2.2 errors above zero, the third one below: with some 25 numbers on the table that is what chance gives, and no source names the second month.

**Understood.** If the skipped sale were a choice out of knowledge, the silent would lead both their like shares and the sellers who went on, most in the less traded half, in most half years and from the first month on. If it were the kind of company (large, heavily traded, much paid in shares), silent and control would lead alike. Neither is there: both stand at zero, so the kind of company is matched away and the choice leaves no trace. Two readings remain, and this look cannot part them: the effect was one of 1997 to 2008 and went when filings became easy to read by machine, or it always sat in companies below our line. For the chain this means that link (b), "what breaks a habit is a choice", finds no support where a private account can trade; the links about deeds (bought, kept, sold freely) are untouched by it. `silent` stays in the joint book of all nine, as written, and out of any chosen one.

## 15. Plan for looks 3 to 10: the other eight signs in one run (no return read)

[`r13_looks3to10.py`](../../../../../../scripts/research/center/masters/r13_looks3to10.py); it runs once, behind a commit that holds it and all programs of look 1 unchanged.

- **What was fixed before the lot and stays:** signs, directions, like shares, fill, three months in thirds, learning half, error, and the line of section 10. **Look 1 changes nothing.** The lead is counted in the sign's direction: for a bad sign, how far its companies fall behind.
- **Order:** `buy`, `kept`, `free_sale`, `sold_early`, `gift`, `silent_buyer`, `short_plan`, `quiet`. One look each. Printed: lead, error, half years above zero, without the best half year, the returns of both sides, positions, the word. No other cut.
- **The line:** *pillar* 2 points a year and two errors, above zero without its best half year. *Block* its own cost (0.5 to 0.9 by sign) and one error. Else *not carrying*, also when it points the other way.
- **Cases** ([count](../notes/masters-r13_looks3to10_before.txt)): every sign has all three tranches in all 77 months. Positions in the middle month: `quiet` 1,129, `buy` 407, `free_sale` 362, `short_plan` 151, `sold_early` 130, `kept` 110, `gift` 98, `silent_buyer` 69.

**What the line can tell,** 150 invented worlds (the error the program named in look 1, 0.8, was that of these worlds):

| Called pillar, block, in 100 | error | worthless | true 2 points | true 4 points |
|---|---|---|---|---|
| `quiet` | 0.7 | 0, 3 | 46, 51 | 99, 1 |
| `buy` | 0.8 | 1, 15 | 52, 43 | 99, 1 |
| `free_sale` | 0.9 | 1, 19 | 54, 42 | 99, 1 |
| `kept` | 1.4 | 1, 15 | 30, 37 | 80, 15 |
| `short_plan` | 1.4 | 3, 21 | 38, 33 | 83, 15 |
| `gift` | 1.5 | 3, 15 | 25, 38 | 76, 21 |
| `sold_early` | 1.6 | 3, 17 | 29, 27 | 66, 23 |
| `silent_buyer` | 1.9 | 5, 18 | 25, 29 | 55, 29 |

**Eight worthless signs give at least one pillar in 16 of 100 worlds and at least one block in 73.** So one pillar alone is weak news, most of all for the thin signs, and blocks are none. A true 2 points is missed as a pillar in half of the worlds or more: "no pillar" closes an account, not the question.

**What follows, settled now:**

| After the run | Then |
|---|---|
| no pillar among the nine | looks 19 to 21 (joint, all nine, equal weight) once, and the round ends |
| one pillar or more | the order of section 10 goes on with looks 11 to 18, then 19 to 21 |
| in both cases | no sign is turned round, redefined or dropped from the joint book of nine |

`buy` is no fresh look: five screens have read purchases in these years.
Looks used: 4 of 40. After this run 12.

## 16. Looks 3 to 10: the other eight signs (taken once, 2 January 2027, 02:00 UTC, programs of commit 8129371c)

Learning half, 77 months, before cost, in the sign's direction ([figures](../notes/masters-r13_looks3to10.txt)):

| Sign | Points a year | Error | Half years above zero | Without the best | Word |
|---|---|---|---|---|---|
| `buy` + | +1.2 | 1.0 | 10 of 13 | +0.8 | block |
| `kept` + | +0.8 | 2.0 | 6 | -0.5 | not carrying |
| **`free_sale` -** | **+2.3** | 0.9 | 9 | +1.9 | **pillar** |
| `sold_early` - | -1.0 | 2.1 | 6 | -1.9 | not carrying |
| `gift` - | +0.7 | 1.1 | 7 | -0.1 | not carrying |
| `silent_buyer` - | +1.3 | 1.9 | 6 | +0.1 | not carrying |
| `short_plan` - | +3.0 | 1.6 | 7 | +2.3 | block |
| **`quiet` -** | **+2.4** | 1.0 | 9 | +1.7 | **pillar** |
| *`silent` + (look 1)* | *+0.4* | *0.8* | *5* | *0.0* | *not carrying* |

**The nine against nine worthless signs** with the same books, 200 invented worlds ([output](../notes/masters-r13_nine.txt); only series already taken were read):

| | The nine | Worthless, mean | Worlds as high or higher |
|---|---|---|---|
| mean of the nine leads | +1.2 points | 0.0 | 0 in 100 |
| **the same in errors, with what the signs share in truth** | **2.4** | -0.1 | **2 in 100** |
| in the right direction | 8 of 9 | 4.5 | 2 in 100 |
| pillars; blocks or better | 2; 4 | 0.2; 1.4 | 1; 5 in 100 |
| **spread of the nine ratios** | **1.02** | 1.01 | 46 in 100 |
| mean of the three good; of the six bad | +0.8; +1.5 | 0.0 | 14; 0 in 100 |

**Understood.**
- **Together there is something, and it is small:** about one point a year a sign. That is a result of the nine, not of two. Two errors in invented worlds are easier than in truth, because real signs move together (up to 0.40, where shared companies alone give 0.02), so the 2.4 errors are the honest figure and the "0 in 100" is not.
- **Nothing says that the two pillars are better signs than the rest.** The nine differ among themselves just as much as nine equal signs would by chance (1.02 against 1.01). To pick `free_sale` and `quiet` now would be to pick luck. This speaks for equal weights and against a choice, as the plan has it.
- **It sits with the bad signs,** against most sources: they call sales empty and found no lag of sold shares in the US. Ours are narrower (a fifth of his holding, out of plan, habit and tax). And it is the side that costs a loan.
- **The money is not there.** Mean good side 0.8 and mean bad side 1.5 make 2.3 points before cost; the neutral form needs 6.4 to 7.4, the long one 4.7. Adding up would have to treble it.
- *What could still pose as the effect:* like shares swing a little less than the cases of nearly every sign (`quiet` 0.56 against 0.51 of a place) and are a little larger (0.42 against 0.39). By arithmetic the gap in swing would need a slope of some 48 points a year from the calmest to the wildest share to make 2.4; a slope of 10 makes half a point. So it can colour the figure and not make it. It is taken off on the joint book (section 18).
- `quiet` and `free_sale` hardly ever stand at the same company at once (a third as often as chance), and their monthly leads are linked by less than 0.25. So they are not one thing seen twice.

Looks used: 12 of 40. By section 15: a pillar, so looks 11 to 18 come next.

## 17. Plan for looks 15 to 18: one person or the board? (no return read)

**Looks 11 to 14 are left out (head).** They set a part of a sign against another part (`kept` and `sold_early` against other exercisers, `buy` after a fall, `silent` without a plan) and would have seen a true 2 points in only 9 to 28 of 100 worlds; hints are not followed, so they could have decided nothing. They were never run, and their program is deleted.

[`r13_looks15to18.py`](../../../../../../scripts/research/center/masters/r13_looks15to18.py), one run behind one commit. Signs, directions, like shares, fill, three months in thirds, learning half and error as before; each look is **one** number, plus meaning "as the chain says". Before cost.

| Look | First group less second | Positions |
|---|---|---|
| 15 | a new good sign of somebody whose twelve months add up to two or more, less exactly one | 415, 488 |
| 16 | the same for the bad signs | 258, 447 |
| 17 | two or more persons the same way in three months and nobody the other, less one alone; mean of good and bad side | 333, 358; 222, 280 |
| 18 | companies with one person for and another against, over like shares without any sign; **no direction** | 420 |

`quiet` belongs to no person and is in none of them. Invented persons check the sums.

**Line for 15 to 17:** a link *stands* at 1 point a year and two errors; *hint* at one error; else *not shown*. **18:** the rule of adding up is *in doubt* if the figure lies two errors from zero.

| [150 invented worlds](../notes/masters-r13_looks15to18_before.txt), "stands" in 100 | 15 | 16 | 17 |
|---|---|---|---|
| error, points | 1.0 | 1.1 | 0.9 |
| no difference | 3 | 3 | 1 |
| true 2 points | 54 | 43 | 67 |
| true 4 points | 96 | 91 | 99 |

Three worthless links: one "stands" in 7 of 100 worlds, a hint or better in 47.

| Result | Then |
|---|---|
| look 17 stands | the narrow joint form (look 22) asks for two persons the same way instead of a score of two |
| 17 does not stand, 15 and 16 both do | look 22 asks for a person whose twelve months add up to two |
| neither | look 22 stays as written |
| 18 in doubt | written beside the joint book; its rule is not changed |

**Nothing here can change the joint book of section 18.**

## 18. Plan for the joint book: looks 19 to 21, 26, 29, 37, 38 (no return read)

[`r13_joint.py`](../../../../../../scripts/research/center/masters/r13_joint.py), one run behind one commit, seven looks. All nine signs, equal weight, score and sides as written before the lot (section 10); learning half, lag 1, **every line before cost**.

| Look | What |
|---|---|
| 19, 20, 21 | lead of the bought; how far the sold fall behind; both together |
| **37** | **both together, freed of swing: the headline** |
| 26 | the same machine on **price alone**: as many companies with the same weights, bought the winners of the past year that fell last month, sold the other way round |
| 38 | the joint book over the yardstick of look 26 |
| 29 | the same scores **dealt by lot** among like companies, 200 deals |

*Beside it, no looks:* headline by half year, turnover, trading cost of both lines taken off.

**How the swing is taken off, and why so.** The monthly lead is freed of its own share in two moves: the mean of all companies above the line, and the wildest fifth less the calmest fifth of them. Not by closer matching, because what is feared is that the cases *move* more, and matching only evens out their *place*; and because book and like shares stay the same, so raw and freed stand side by side. The price is an error a little wider, and that is reckoned in. [Tried](../notes/masters-r13_joint_before.txt) on 150 invented worlds in which wild shares trail calm ones by 20 points a year and no sign is worth anything: the bought side shows -0.4 raw, -0.1 freed; both sides 0.0 and -0.1, because the gap is nearly the same on both.

**Why looks 26 and 38 need another yardstick.** Like shares are matched on past year and last month, so a book chosen by these shows nothing over them by construction. Both stand here over like shares of the same industry, dollars traded and swing only.

**Dealing by lot.** Each year one company's twelve months of scores go to another of the same industry, size half and swing half that was above the line as long. The dealt book is as large as the true one (20 and 31% of companies bought and sold against 21 and 33) and changes as often. *My first way, whole lives of scores, gave books of little more than half the size and was thrown out after a trial on invented returns.*

**The book as it comes out:** 498 companies bought, 826 sold in the middle month (fewest 284, 635); a third of the bought and 27% of the sold side traded a month; cost of both sides **1.4 points a year usual, 2.4 hard**.

### (a) The headline
Both sides together, freed of swing. Not the bought side, because most of what we saw sits with the bad signs; and not the raw figure, because the gap in swing is known.

### (b) What ends the round

| Settled word | When |
|---|---|
| **ACCOUNT POSSIBLE** | headline at 6.4 points a year or the bought side, freed, at 4.7 |
| **REAL BLOCK** | no account, but the headline stands two errors above zero, above 95 of 100 deals by lot, and the joint book leads price alone on the same yardstick |
| **ENDS THE ROUND** | everything else. The half left alone stays unread |

*Foretold from the single figures:* bought about 0.8, sold about 1.9, together 2 to 3 points, error about 1. So an account is not expected (a true 3 never showed 6.4 in 150 worlds), and "real block" is about an even chance. **Since these are the same months and the same signs, a headline of two and a half errors is no second proof:** it only says that adding up keeps what the nine had.

### Is a real block worth the half left alone? My advice
| Chance in 100 on the 78 unread months, error 0.9 to 1.1 | true 1 | 1.5 | 2 | 2.5 | 3 |
|---|---|---|---|---|---|
| two errors above zero | 14 to 19 | 26 to 37 | 43 to 59 | 61 to 78 | 77 to 91 |
| *and* more for each point of swing than the best single sign | 9 to 13 | 20 to 31 | 37 to 55 | 57 to 76 | 74 to 90 |

- What the learning half shows is as a rule too high, by a third at a fair guess. **So open the unread half only if the headline stands at least three errors above zero:** then two thirds of it still has an even chance to be seen. At two to three errors the chance is 20 to 45 in 100, a miss would prove nothing, and the half would be spent.
- What a real block is good for: not for a book of its own (section 19). Good for a list of companies *not* to buy, or a tilt, in a book that trades anyway and pays the cost for other reasons. 2 points on the sold side are worth something there only as far as such a book would have held these companies.
- If it is opened: one look, the headline, line two errors, with the second question ("more than the best single sign") beside it, and a word written for the miss. 2022 and later stay closed in any case.

## 19. What of the bad side can be had? (counts and arithmetic, no return)

Sold short only among companies above 10 million dollars a day: **455 of 803 companies a month, 58% of the money of the sold side** (above 50 million 193, 25%). `quiet`, which carries most of the count, keeps 44%, `free_sale` 71%. Trading costs 0.4 points a year there, 0.5 on the hard line. If the sold fell behind by 1.9 points a year there as everywhere, which nobody has looked at and the sources doubt, then 1.9 less 0.4 for trading and 0.5 to 1.5 for the loan leaves **1.0 down to nothing**; the lost interest takes another 0.5 at the T-bills of 2009 to 2021 and 4 at today's. **So no private account earns this side by selling short; it can only avoid it.**

## 20. Looks 15 to 18: one person or the board? (taken once, 2 January 2027, 02:20 UTC, programs of commit 65ef89db)

[Figures](../notes/masters-r13_looks15to18.txt), points a year before cost, in the direction of the chain. *Written down before the joint book was started; both fall in the same minute, and no commit lies between them.*

| Look | First less second | Error | The two groups | Word |
|---|---|---|---|---|
| 15 person, good signs | +0.9 | 1.2 | +1.2 and +0.3 | not shown |
| 16 person, bad signs | **-0.9** | 1.0 | +1.6 and +2.5 | not shown |
| 17 several persons alike | +1.6 | 0.9 | good +2.0 and +0.5; bad +3.7 and +2.1 | **hint** |
| 18 for and against at once | -0.9 | 1.1 | | adding up not contradicted |

**Understood.**
- **The picture of one person is not there.** Who did the same good thing twice in a year says perhaps a little more, who did the same bad thing twice says less than who did it once. The two looks point against each other, and together they are zero. So the first half of the round's question, several signs of one person, has no answer of any size: a true 2 points would have been called in about half of the worlds.
- **The board is the better place to look.** Where several persons chose alike, both sides lean the right way by the same 1.5 points. But 1.8 errors are a hint by the line, and three worthless links give a hint in 47 of 100 worlds. By the rule it is not followed.
- **For and against at once** gives about nothing, as adding up supposes.
- By section 17: neither link stands, so the narrow form (look 22) would stay as written. The joint book is touched by none of this.

Looks used: 16 of 40.

## 21. The joint book (opened once, 2 January 2027, 02:20 to 02:32 UTC, programs of commit 65ef89db)

[Figures](../notes/masters-r13_joint.txt). Learning half, 77 months, all nine signs, equal weight, points a year **before cost**:

| Look | | Lead | Error |
|---|---|---|---|
| 19 | bought over like shares | +1.4 | 0.8 |
| 20 | sold behind like shares | +2.3 | 0.9 |
| 21 | both sides | +3.6 | 0.9 |
| **37** | **headline: both, freed of market and swing** | **+4.4** | **1.1** |
| 29 | the same scores dealt by lot, 200 times | +0.5, highest +3.2 | scatter 1.0 |
| 26 | price alone, its own yardstick | **+5.6** | 2.3 |
| 38 | joint book, the same yardstick | +3.2 | 1.0 |

Headline above zero in 11 of 13 half years, +4.0 without the best, -0.5 and -2.3 in two of the last five. Swing 2.3% a year.

**Settled word: ENDS THE ROUND.** No account: 4.4 is under 6.4, the bought side, freed, +1.5 (error 0.9) under 4.7. No "real block" either: of its three conditions two are met (four errors above zero; above all 200 deals) and the third is not. **Price alone earned more than the joint book on the same yardstick,** nearly all of it, as the recount shows, by leaning on a rising market.

**The third condition compared badly, and the fault is mine.** The headline was freed of market and swing because the gap was known; the two books of this condition were set raw against raw. The price book leans 0.20 on all companies, which made 24.6 points a year: 5.0 of its 5.3 in the recount. Freed like the headline it has 1.4 (error 2.3) and the joint book 3.8 (1.0). **Cleaned alike the word would have been "real block", and the gate of three errors for the unread half would have been passed.** The pair was seen only after the word (section 22), so the word stands; no account hangs on it, 4.4 is under 6.4 either way. Nor did I say beforehand what chance does with this condition: at an error of 2.6 it was close to a coin toss.

**Understood.**
- **Read together, the nine signs hold something in these months,** and it adds up over the two sides: 3.6 points raw, where the single figures let me foretell 2 to 3. It is the same months and the same signs, so this is no second proof. Deals by lot earn +0.5 and not zero; why is open (some companies are dealt their own scores, some of it may be the kind of company).
- **Freeing it of swing did not shrink it, as feared, but raised it by 0.8.** The book leans a little against the market (share -0.03), and the market rose by 25 points a year in these months. A careful reader takes the raw 3.6. And the book has hardly met a falling market (section 23).
- **Money, from the raw 3.6:** less trading 2.2 on the usual line, 1.2 on the hard one; less a loan of 0.5 to 1.5 and the lost interest of 0.5 it is **0.2 to 1.2, and -0.8 to 0.2.** At T-bills of 4% it loses. **For a private account nothing is left.** *(First written from the freed 4.4, one point higher; mended after the outside reader.)*
- Two thirds sit on the sold side, which a private account can avoid and not earn (section 19).

Looks used: 23 of 40. By the head's order and section 18 the rest is not taken: the narrow form (22), **chosen and learned weights and the mean of both (23 to 25), the joint book without the best sign and without `buy` (27, 28)**, size (30), one and six months (31, 32), accounts (33 to 36). Those in bold were ordered in the direction and are left out (27 and 28 were made good afterwards, section 26). **The half left alone stays unread, and the third condition alone shut it.**

## 22. The recount

A fresh `rc-checker` built everything from the raw files with own code ([`recheck_r13.py`](../../../../../../scripts/research/center/masters/recheck_r13.py)), from a page of words without figures ([words](../notes/masters-r13_words.md)), and wrote his figures down before he opened ours ([note](../notes/masters-r13_recheck.md)).

| Points a year before cost (error) | Recount, blind | Round |
|---|---|---|
| bought; sold; both sides | 1.7 (0.7); 2.0 (0.8); **3.7 (0.8)** | 1.4; 2.3; **3.6 (0.9)** |
| both, freed | 4.5 (0.8; 1.0 widened as ours) | 4.4 (1.1) |
| price alone; joint, same yardstick | 5.3 (2.3); 3.3 (1.0) | 5.6 (2.3); 3.2 (1.0) |
| `free_sale`; `quiet`; `short_plan` | 2.6 (0.9); 2.4 (1.0); 3.2 (1.7) | 2.3; 2.4; 3.0 |
| `buy`; `silent`; `silent_buyer`; `kept`; `gift`; `sold_early` | 1.0; 0.4; 0.9; 1.1; 0.6; -0.5 | 1.2; 0.4; 1.3; 0.8; 0.7; -1.0 |

**No figure differs by more than half its error, and every word stands.** Joint series move together 0.96 blind, 0.99 with our readings.
- **A fault of mine, confirmed as a count:** the table of daily prices kept empty cells, so 246 of 23,208 purchases (1%) were lost at companies with two symbols. Mended, `buy` is 1.0 (error 1.0) and not 1.2: still a block, by a hair. The joint book loses 0.1.
- **A second one without weight:** `free_sale` looked at exercises filed after t, some 30 company-months of 18,000.
- **Left open by my words:** habits also count trades filed late; the shortest option of a day decides; `sold_early` asks no 10,000 dollars; how the pots of shares are added up. His plain reading of these gives the same picture, which is the better news.
- **A slip of his, counted as three looks:** unasked he printed the price book over the full like shares (4.4, error 2.2) and both loose-yardstick books freed of market and swing (price 1.4, error 2.3; joint 3.8, error 1.0). So price alone earned mostly by leaning on the market. That was seen after the word and changes nothing.

The programs are left as they ran; `r13_signs.py` names both faults at its head. Whoever opens the unread half one day mends them first and builds the tables anew. Looks used: 26 of 40.

## 23. The outside reader

A fresh `rc-skeptic` without any part in the round read it ([note](../notes/masters-r13_outside_reader.md); no return opened).

**His verdict, literally: "The account had a fair chance and is rightly closed; the question had half of one, because the condition that ended the round compared two uncleaned books although the headline was cleaned, and the ordered comparison without the best single sign was never run. The word stands, the unread half stays shut, and what remains is a lead of some 3.6 points before cost in the learning months, not luck of the months but unexplained, and too small for a private account: stands with these limits."**

- **"Do they say more together than the best of them alone?"** was the question, and the page had no answer. Half of one can be read from saved figures: the joint book brings 1.6 points of lead for each point of swing, `free_sale` and `quiet` about 1.0 each. Whether the other eight hold anything *without* the best one was not looked at. So: **steadier together, not shown to be more.** *(Looked at afterwards: section 26.)*
- **His best attack: profit and book value are not matched.** The source of `quiet` finds its silent companies smaller, cheaper by book value and less profitable, and `quiet` is 420 of 803 sold companies. A good part of the sold side could be that. Dealing by lot does not test it. I have no answer to this.
- **The lot was kind.** Early 2009, summer 2011, August 2015, late 2018 and March 2020 all fell to the half left alone. "Every weather is in both parts", as the program of the lot says, is wrong; that file stays as it is because the seed hangs on it.
- **Fading likely, not shown:** first eight half years 5.2, last five 2.7, error of the gap 1.9.
- **Pace:** first look to last took 37 minutes of a round given three days. Most plans were older than that, so no figure is bent by it, but the faulty third condition was written in this stretch and read by no skeptic.

*Mended after him:* six places in sections 20 and 21, and the list of what was not taken.

**What a believer would still try** (his odds): like shares matched on profit and book value too, one look in the learning half (1 in 2 that 2 points or more stay); the sold as a list of companies not to buy, above 10 million dollars a day, in a book that trades anyway (1 in 5 for a point a year); the score as one voice in a ranking learned anew each year (1 in 8 after cost); the headline once more on the unread half (2 in 3 for two errors, 1 in 60 for an account).

**On the unread half** he advises: keep it shut until a frozen rule exists that somebody would use, since no answer there leads to a trade. For opening speaks that it holds the falling markets. **I agree.** My own forecast for it would be 2 to 2.5 points before cost.

## 24. What the next round should do, and what a stranger must know

1. **Nothing more on this as a book of its own.** 2 to 3 of 3.6 points sit on a side that must be borrowed.
2. **If a long book of US shares stands one day:** ask the sold side as a list to avoid. First one look in the learning half with profit and book value matched (`sec_fundamentals` has both by filing day). If less than 2 points stay, the nine signs are mostly weak companies, and the idea is closed.
3. **Before anything is opened again:** mend the two faults at the head of `r13_signs.py`, build anew, recount; compare raw with raw and freed with freed.
4. **The unread half** (78 holding months, `r13_halves.csv`): not fresh for purchases nor for a joint score in print. It can confirm one frozen rule, once, and holds the falls of the market.
5. **From 2023 the law changed the signs:** 90 days' wait under a new plan, gifts told within two days. `short_plan` and `gift` as written end there.

**Lessons.**
- A condition needs the same cleaning as the headline, and its chance written beside it. A skeptic should read the *last* plan, not only the first.
- Look for the paper that already asked the question before writing the signs.
- Equal weight beat any choice here by being tried first: the nine differed no more than luck.
- Try every path of a program on invented returns: three faults of the joint program came out that way, none by reading.
- Let the second person build from a page of words. He found the fault that my own invented persons could not see.

**First odds against the outcome:** the signs together beat the best alone, 1 in 8, meant for the half left alone: not opened. In the learning half it came out yes (section 26). Point 9, 1 in 45: not met in the learning half.

## 25. Three last looks: the question, not the account (plan, 2 January 2027; no return read)

*Ordered by the head after the hand-in. Whatever comes out, the word of section 21 and the closed half stand.* [`r13_last.py`](../../../../../../scripts/research/center/masters/r13_last.py), one run behind one commit, learning half, before cost, raw figures against raw figures. The two small faults of section 22 stay in, so that all figures compare.

**A. Is it old factors in another coat?** The monthly leads already taken, set against six published US factors of Kenneth French over the same windows, fourth session to fourth session (sum of the days, learning months only): market, size, value, profit, investment, past year's strength. *Headline:* what is left of both sides. *Beside it, as description, each counted as a look:* bought, sold, `quiet` alone, with their shares in profit and value.
**Line: 2 points a year and two errors left = not explained by the old factors. Less = mostly old factors, or not to be told.**

- **The error becomes about 1.05** (now 0.9): six fitted shares widen it 1.23 times, what they explain makes it smaller again.
- **What chance gives** (2,000 invented leads each on the true factor months, [trial](../notes/masters-r13_last_before.txt)): a lead that is all profit factor meets the line in 2 of 100, one that is half of it in 37, one wholly of its own in 90; 2 points of its own in 46.
- **Said beforehand:** in these months the factors themselves made little but for the market (21 points a year): size 4.4, profit 2.9, value 1.5, investment -0.5, past year -0.4 (public figures, seen in the rehearsal). To take 2 points away by profit alone the book would need a share of 0.7 in it. So A can hardly come out as "mostly old factors", and a yes is worth less than it sounds. Its shares in profit and value tell more than what is left.
- *What it cannot do:* the factors are built from companies weighted by size; ours count alike and are smaller. A factor can share the name and miss the thing. So "not explained" is not yet "new", and matching would be the harder test.

**B. Without the best single sign.** Best = most lead for each point of swing in looks 1 to 10: **`free_sale`, 0.96** (`quiet` 0.88, `short_plan` 0.71). The sign leaves the score, and companies that showed it in the three months leave everything, like shares too: otherwise they would stand among the companies with a score of zero and help from the other side. Bought 495, sold 573 in the middle month.
**C. Without `buy`,** the same way: bought 237, sold 814.

**Line for "more together than the best alone":** B stands two errors above zero, both sides together, **and** the full book has more lead for each point of swing than `free_sale`. *The second half is known already* (1.58 against 0.96), so B decides.

| Two errors above zero, in 100 invented worlds | true 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| B (error 0.8) | 1 | 20 | 61 | 94 |
| C (error 1.0) | 0 | 14 | 45 | 82 |

*Foretold from the single figures:* B 2.5 to 3, C 2.5 to 3. These are the months and signs already seen, so a yes says how the lead is made up and is no second proof.

**What matching on profit and book value would take (not built).** `sec_fundamentals` has equity, operating income, net income and shares outstanding with the minute of filing. All three are on file for 83 to 85% of the companies above the line from 2013 on, 76% in 2012, 43% in 2011, 14% in 2010 and none in 2009, when small companies did not yet have to file in this form. So it would mean learning months from 2012 on, 59 of 77, an error about a seventh wider, splits between the day of the share count and t to be mended, and about an evening with a second pair of eyes.

Looks after this run: 32 of 40 (A four, B and C one each).

## 26. The three last looks (taken once, 2 January 2027, 03:30 UTC, programs of commit 03357b00)

[Figures](../notes/masters-r13_last.txt). Learning half, points a year before cost (error):

| | Raw | Left beside six old factors | Share in profit; in value |
|---|---|---|---|
| **both sides** | +3.6 (0.9) | **+4.5 (1.0)** | -0.02 (0.04); 0.00 (0.04) |
| bought | +1.4 (0.8) | +1.2 (0.8) | -0.05 (0.04); -0.04 (0.03) |
| sold | +2.3 (0.9) | +3.3 (0.9) | +0.03 (0.04); +0.05 (0.04) |
| `quiet` alone | +2.4 (1.0) | +3.2 (0.9) | **+0.11 (0.04)**; 0.00 (0.04) |

| | Both sides | Bought; sold | Lead for each point of swing |
|---|---|---|---|
| full book | +3.6 (0.9) | +1.4; +2.3 | 1.58 |
| **B without `free_sale`** | **+3.8 (0.9)** | +1.4; +2.4 | 1.54 |
| C without `buy` | +3.2 (1.2) | +0.9; +2.3 | 1.07 |
| *`free_sale` alone* | | *+2.3* | *0.96* |

**Words by the lines. A: NOT EXPLAINED BY OLD FACTORS. "More together than the best alone": YES.**

**Understood.**
- **The book is no old factor by name.** It hardly leans on any of the six; they explain 13% of its swing. But this was said before the look: in these months they earned so little that the line could hardly be missed. The yes is worth less than it sounds.
- **What the shares say about the reader's suspicion:** he saw rightly where to look. Companies where nobody trades do move like weakly profitable ones (share 0.11, 2.8 errors) and like last year's losers (0.07). But that is worth 0.3 points of their 2.4, and in the sold side as a whole nothing of it is left to see (0.03). Nothing points to value. A factor of large companies can miss what is small and weak in ours, so matching would still be the harder test.
- **The best sign can go and nothing is missed:** 3.8 without `free_sale`, 3.6 with it. So the lead does not hang on one sign, and the other eight hold something by themselves. Without `buy` it is 3.2, less steady.
- **Where "more" comes from:** the sold side alone has 0.97 for each point of swing, no more than `free_sale`. What the book adds is the other side, and with it steadiness: two weak leads that hardly move together. It does not make the lead for a dollar larger in kind.
- It is the same half and the same nine signs as before, so nothing here is a second proof, and the money of section 21 is unchanged: **-0.8 to 1.2 points a year for a private account at T-bills of 0.5%.** The word stands, the half left alone stays unread.

Looks used in the end: 32 of 40.

## Feedback of the head

**Closed on 2 January 2027: insiders, read together, do say something; it is too little to be sold to a private account.**

- **Very good:** the paper that had asked the same question was found first and named against ourselves. Signs, like shares, book and line stood before the lot; the lot cannot be turned. The nine were judged against nine worthless ones and not by the best of them, and so nobody fell in love with the two that led. A blind recount from a page of words gave 3.7 where we had 3.6.
- **What we know now:** in the learning half the companies with good signs less those with bad ones lead like shares by 3.6 points a year before cost (error 0.9), above all 200 deals by lot; six old factors do not take it away, nor does leaving out the best sign. Two thirds sit on the side one must borrow. After trading, loan and lost interest -0.8 to 1.2 points are left.
- **Weak:** the last condition of the word compared two uncleaned books and had no skeptic; it alone shut the other half. The word was left as it was, which is right. From now on a skeptic reads every plan that decides, not only the first.
- **And mine:** nine looks in one run and two programs in one minute were my order. The plans stood before, so no figure is bent, but the thought between them was short.
- **Kept as a building block,** the first of this cycle: nine signs for companies *not* to hold, in a long book that trades anyway. First step then: profit and book value of the companies themselves matched, learning half, 2 points must stay. The other half opens once, for a frozen rule that somebody would use.
