# masters-r12: second build of the rule (quant, 1 January 2027)

Sections A to E: draft 3 of the plan. Below them: older years with an assumed print (draft 2), then the first build (draft 1) as it stood.

**No price outside the learning cells was read.** `opened` is empty; the closed modes were tried only on an invented store. Program `scripts/research/center/masters/r12_rule.py` (`workshop`, `first_check`, `test`), tests `tests/test_ma_positions_rule.py` (28, about 12 seconds, no store needed).

## A. The cost guard (settled)

With the first lower bound, a third of `round_trip_bp`, the one run would have stopped on natural gas above 9.09 dollars (cotton above 202 cents). It is common knowledge, not read from any file, that gas stood above that in parts of 2005 and 2008, both counted years. The head has set the bound to 0.1. A price in cents instead of dollars is off by 100 and still stops the program (tested on corn).

## B. Workshop, 2002, 2004, 2006, 2007, 2009, 2012, 2014

One unit long and one short, % a year, not compounded, cost at the price of the day, upper = twice.

| 11 goods | gross | no roll | with rolls | upper | swing | ratio gross | no roll | with rolls | upper | largest loss |
|---|---|---|---|---|---|---|---|---|---|---|
| rule | 12.3 | 10.3 | 9.7 | 7.2 | 12.1 | 1.02 | 0.85 | 0.81 | 0.60 | -14.6 |
| past move alone | 10.7 | 8.6 | 8.1 | 5.4 | 14.2 | 0.75 | 0.60 | 0.57 | 0.38 | -22.1 |
| trend of 20 days | 4.0 | 2.2 | 1.5 | -1.0 | 20.5 | 0.20 | 0.11 | 0.07 | -0.05 | -69.5 |
| trend of 250 days | 7.0 | 6.3 | 5.7 | 4.5 | 22.3 | 0.31 | 0.28 | 0.26 | 0.20 | -52.3 |
| slope of the curve | 5.7 | 4.7 | 4.0 | 2.3 | 20.1 | 0.28 | 0.23 | 0.20 | 0.11 | -41.9 |
| hedgers' change alone | 3.3 | 1.1 | 0.5 | -2.4 | 14.0 | 0.24 | 0.08 | 0.03 | -0.17 | -37.1 |
| all goods held long | 13.3 | 13.3 | 12.9 | 12.5 | 15.0 | 0.89 | 0.89 | 0.86 | 0.83 | -25.5 |

| 16 goods | gross | no roll | with rolls | upper | swing | ratio gross | no roll | with rolls | upper | largest loss |
|---|---|---|---|---|---|---|---|---|---|---|
| rule | 11.4 | 5.5 | 4.0 | -3.5 | 10.1 | 1.14 | 0.55 | 0.40 | -0.34 | -24.1 |
| past move alone | 5.5 | -0.1 | -1.7 | -8.9 | 12.1 | 0.45 | -0.01 | -0.14 | -0.73 | -48.8 |
| trend of 20 days | -3.6 | -8.5 | -10.6 | -17.5 | 17.1 | -0.21 | -0.50 | -0.62 | -1.02 | -115.6 |
| trend of 250 days | 5.0 | 3.4 | 1.2 | -2.6 | 19.7 | 0.25 | 0.17 | 0.06 | -0.13 | -48.2 |
| slope of the curve | 9.7 | 6.9 | 4.6 | -0.4 | 16.6 | 0.59 | 0.42 | 0.28 | -0.03 | -43.1 |
| hedgers' change alone | 5.3 | -0.8 | -2.6 | -10.5 | 12.3 | 0.44 | -0.07 | -0.21 | -0.85 | -39.6 |
| all goods held long | 13.1 | 13.1 | 11.9 | 10.6 | 13.0 | 1.01 | 1.01 | 0.91 | 0.81 | -20.5 |

| rule, % a year, error in brackets | 11 goods | 16 goods |
|---|---|---|
| fully paid (half), with rolls | 4.9 | 2.0 |
| ratio with rolls | 0.81 (0.44) | 0.40 (0.39) |
| lead over past move alone, gross | 1.6 (5.2) | 6.0 (4.6) |
| lead over past move alone, with rolls | 1.7 (5.2) | 5.7 (4.6) |
| left over beside past move alone | 7.7 (4.2) | 9.5 (3.6) |
| left over beside trend of 20 days | 11.7 (4.7) | 11.8 (4.1) |
| left over beside trend of 250 days | 11.1 (4.8) | 10.8 (4.2) |
| left over beside the four books of line 2b | 6.8 (4.3) | 8.4 (3.8) |
| left over beside all five | 6.5 (4.3) | 7.3 (3.6) |
| as good as or better than, of 200 draws by lot | 99.5% | 99.5% |
| long side / short side, with rolls | 12.3 / -2.5 | 9.4 / -5.4 |
| without the 3 best goods, with rolls | 0.6 | -2.0 |
| without the 5 best months, with rolls | 4.2 | -0.3 |

With rolls by year, 11 goods: -6.2, 5.8, 29.5, 4.6, 16.2, 5.1, 13.1; 16 goods: 6.9, -10.6, 12.9, 4.4, -1.0, 4.4, 10.8.

Against it: in these seven years simply holding the 11 goods earned more (12.9) at a higher ratio (0.86) than the rule. The short side lost, 2006 alone is 43% of the gain, three goods are nearly all of it, and the lead over last week's price is a third of its error. "Left over" is gross of cost and the rule was found on these cells.

**Units** (learning goods): prices sit on whole ticks in 97 to 100% of days (hogs 76%, palladium 28%; palladium is thin), and the price of 2014 times `multiplier` is within a factor of about two of `contract_usd` for all 16. The round trip paid is 0.7 to 2 times the usual in the middle, cocoa 3 times.

## C. What the samples can see

**The invented worlds.** 20 goods, reports from 1992, prices from 2000, seven closed years counted, 200 worlds a row, 200 draws by lot. Daily moves of two goods of one unit (oils, soy, gold and silver, wheats, cattle) are tied by 0.7, of others by 0.15. Each good swings 25.5% a year, the mean of the learning goods that are not thin. A round trip costs twice the usual, about what the workshop paid. A week's move is a push by funds (30% of its variance) and news; hedgers take the other side of the push, with noise, so that the tie of positions to the past move is that of the workshop. Error of a share near 50%: 3.5 points. Not in them: fat tails, goods that swing unlike each other, effects that change over time. Real chances are rather lower.

**Swing.** The book of 20 goods swings **9.2%** a year there. With the 11 workshop goods the same world gives 11.2%, the workshop itself 12.1%; scaled up by that, 20 goods swing about 10%. The line "4% fully paid" is 8% on one unit a side, so it asks for a ratio of **0.8 to 0.87**, more than the line of 0.7.

### C1. Does the rule add to last week's price?

The whole move goes on with one strength and the push comes back with another, both as a drift over the next four weeks. The two strengths are set so that the past-move book earns 8 points before cost and the rule has the true lead wanted (after cost, one unit a side; true = mean of the 200 worlds). The error of the lead is 3.6 points in the middle world, in every row. Share of worlds that say yes:

| true lead | rule after cost (ratio) | lead > 0 | lead > 1 error | lot 90 (2a) | lot 95 | four books (2b) | left over past move > 1 error | > 2 errors | lines 1 and 3 |
|---|---|---|---|---|---|---|---|---|---|
| -4.2, positions add nothing | 0.5 (0.06) | 14% | 3% | 8% | 7% | 18% | 19% | 4% | 21% |
| 0.0 | 4.6 (0.50) | 51% | 18% | 46% | 31% | 64% | 64% | 27% | 64% |
| 1.7 | 6.3 (0.68) | 72% | 28% | 69% | 56% | 82% | 83% | 48% | 78% |
| 2.9 | 7.7 (0.83) | 78% | 44% | 82% | 72% | 89% | 89% | 64% | 86% |
| 4.9 | 9.8 (1.05) | 90% | 64% | 93% | 88% | 96% | 96% | 84% | 94% |

How to read it:
- Two questions hide here. "Do the positions hold anything?" is no only in the first row: there the rule trails by 4 points, because half of its rank is noise. "Is the rule better than last week's price?" is no in the first two rows: at a true lead of zero the positions do hold something, just enough to pay for the noise they bring.
- For the first question the wrong yes is the first row: lot 95 7%, lot 90 8%, four books 18%, two errors left over 4%. Against the first row, lot 90 and lot 95 find most at a wrong yes below 10%: 69% and 56% at a true lead of 1.7.
- For the second question the second row is the wrong yes as well: then no figure is sharp. The lead above one error says yes wrongly in 18% and finds a true lead of 1.7 in 28%, of 4.9 in 64%.
- A true lead of 1.7, the one of the workshop, is half an error. Seven years cannot tell it from zero by the lead itself.

### C2. Chance to pass all lines

| world | size | true ratio after cost | line 1 | 2a | 2b | 3 | **first check** | 4% paid | ratio 0.7 | upper cost | lead | **the one test** | both |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no effect | 0 | -0.36 | 2% | 12% | 16% | 2% | **1%** | 0% | 0% | 2% | 8% | **0%** | 0% |
| push comes back, the rest goes on | 0.0047 | 0.00 | 12% | 31% | 44% | 13% | **12%** | 0% | 0% | 16% | 22% | **0%** | 0% |
| | 0.0086 | 0.29 | 38% | 56% | 66% | 44% | **35%** | 6% | 14% | 42% | 37% | **4%** | 2% |
| | 0.0112 | 0.49 | 60% | 70% | 80% | 66% | **53%** | 16% | 26% | 63% | 45% | **10%** | 5% |
| | 0.0151 | 0.80 | 82% | 88% | 92% | 84% | **80%** | 40% | 59% | 88% | 56% | **30%** | 23% |
| | 0.0166 | 0.92 | 89% | 92% | 96% | 91% | **86%** | 56% | 70% | 92% | 60% | **40%** | 34% |
| only the price part earns | 0.0168 | 0.58 | 68% | 8% | 22% | 68% | **8%** | 20% | 34% | 68% | 0% | **0%** | 0% |
| | 0.0218 | 0.87 | 91% | 6% | 24% | 92% | **6%** | 42% | 62% | 88% | 0% | **0%** | 0% |

True ratio = mean of the worlds over 2001 to 2021.

The first check keeps the worlds out in which only the price earns. The one test is hard even for a good rule: at a true ratio of 0.5 it passes one time in ten, at 0.8 three, at 0.9 four. A miss there says little, as the plan states.

## D. An account in whole contracts

Invented world as above, 200 worlds of seven years (2015 to 2021), 20 goods at today's contract values, today's cost. Small contract where the cost file has one, charged with `small_round_trip_bp`. The wanted stake is rounded to whole contracts when it changes, never above the capital (fully paid); rolls are paid. Gain and swing in % of the capital, after cost.

| capital | gain | swing | ratio | share of gain left | share of ratio left | money at work | goods held |
|---|---|---|---|---|---|---|---|
| any fraction | 4.6 | 4.6 | 0.99 | 100% | 100% | 64% | 15.4 |
| 25,000 | 0.8 | 3.0 | 0.27 | 18% | 27% | 12% | 1.1 |
| 50,000 | 1.5 | 3.6 | 0.42 | 33% | 42% | 25% | 3.7 |
| 100,000 | 2.2 | 3.9 | 0.56 | 47% | 56% | 32% | 6.1 |
| 250,000 | 3.0 | 4.4 | 0.67 | 64% | 67% | 44% | 8.9 |
| 1,000,000 | 4.0 | 4.8 | 0.85 | 87% | 85% | 60% | 13.1 |

In a weaker world (ratio 0.69 at any fraction) the shares of the gain are 14, 28, 43, 61 and 83%. The reason is the size of one stake: a good in one weekly part gets a thirtieth of the capital (one fifth of a side, a third of the book, half of the money), 3,333 dollars at 100,000. Cattle, hogs, sugar, cocoa, coffee, cotton and Kansas wheat have no small contract in the file and need 20,000 to 160,000 dollars.

## E. Readings new since the first build

- Trend of 20 days: fewer than two empty returns, as in the past move. In the workshop it may not reach into the year before, so it starts in February; the trend of 250 days uses the last 250 open days, as the scale does.
- "All books together": the past move, both trends, the slope, all goods long. Not the hedgers' change alone: with it the rule would be explained by its own two halves.
- "Lines on the gain", "against" if the gain is below zero (section 5): after cost with rolls.
- The loader reads reports from October 1992 but no price before 1 January 2000, in the test as well.
- Error of "left over": four weeks of memory with falling weights, no small-sample factor; years that do not touch are laid side by side.
- Cost of the plain holding: rolls only. Ties left over when both sides reach the same group of tied goods cancel.
- Coffee has workshop prices only from 2007 on, so until then there are 10 goods.

---

# Older years with an assumed print (draft 2, superseded)

Reports printed to the end of 2000 taken seven days later; 1993, 1996, 1998, 1999 and the seven years above. Cost at the price of the day.

| | 11 goods | 16 goods |
|---|---|---|
| rule: gross / no roll / with rolls / upper | 13.2 / 10.7 / 10.0 / 6.7 | 12.1 / 5.2 / 3.4 / -5.3 |
| ratio, same order | 1.09 / 0.88 / 0.82 / 0.55 | 1.18 / 0.50 / 0.33 / -0.50 |
| swing; largest loss | 12.1; -15.3 | 10.3; -24.1 |
| past move alone: gross / with rolls; ratio with rolls | 10.6 / 7.3; 0.51 | 6.4 / -2.0; -0.17 |
| all goods held long, with rolls; ratio | 7.0; 0.50 | 6.5; 0.53 |
| lead over past move alone, with rolls | 2.7 (4.3) | 5.4 (3.6) |
| left over beside four books | 8.3 (3.4) | 8.1 (3.0) |
| draws by lot beaten | 100% | 100% |
| long / short side, with rolls | 10.0 / -0.1 | 5.5 / -2.1 |
| without 3 best goods / 5 best months | 2.5 / 6.0 | -0.2 / 0.5 |

With rolls 1993, 1996, 1998, 1999: 11 goods 7.9, 1.3, -2.1, 34.2; 16 goods -3.3, -6.0, 4.7, 14.1. The year 1999 is 31% of the gain of eleven years; without it the ratio is 0.64 instead of 0.82. Places were shared between tied goods in 330 of 551 weeks.

---

# First build (draft 1), as it stood

Built from `masters-r12_plan.md` alone. Not read: the lab and the workshop scripts, `trials.csv`, the round page. **No price outside the learning cells was read**: `opened` is empty, and the two closed modes were tried only on an invented store.

- Program: `scripts/research/center/masters/r12_rule.py` with the word `workshop`, `first_check` or `test`.
- Tests: `tests/test_ma_positions_rule.py` (22, about 10 seconds, no store needed).

### 1. Workshop (learning goods, learning years, years not joined)

One unit long and one short, % a year, not compounded. "No roll" leaves out the cost of rolls.

| 11 goods, not thin | gross | no roll | with rolls | upper cost | swing | ratio gross | ratio no roll | ratio with rolls | ratio upper | largest loss |
|---|---|---|---|---|---|---|---|---|---|---|
| rule | 13.1 | 11.8 | 11.5 | 8.8 | 12.5 | 1.05 | 0.95 | 0.92 | 0.71 | -19.5 |
| past move alone | 11.9 | 10.6 | 10.3 | 7.5 | 14.4 | 0.83 | 0.74 | 0.71 | 0.52 | -30.1 |
| hedgers' change alone | -0.3 | -1.6 | -2.0 | -4.8 | 13.9 | -0.02 | -0.12 | -0.14 | -0.34 | -64.1 |
| trend of 250 days | 5.4 | 5.0 | 4.5 | 3.1 | 23.7 | 0.23 | 0.21 | 0.19 | 0.13 | -73.5 |
| slope of the curve | 5.7 | 5.1 | 4.6 | 2.7 | 20.3 | 0.28 | 0.25 | 0.22 | 0.13 | -60.0 |
| all goods held long | 7.6 | 7.6 | 7.3 | 6.9 | 14.0 | 0.54 | 0.54 | 0.52 | 0.49 | -40.7 |

| 16 goods, all | gross | no roll | with rolls | upper cost | swing | ratio gross | ratio no roll | ratio with rolls | ratio upper | largest loss |
|---|---|---|---|---|---|---|---|---|---|---|
| rule | 12.8 | 9.4 | 8.5 | 1.4 | 10.4 | 1.24 | 0.90 | 0.82 | 0.13 | -21.8 |
| past move alone | 7.7 | 4.4 | 3.4 | -3.5 | 12.1 | 0.64 | 0.36 | 0.29 | -0.29 | -37.3 |
| hedgers' change alone | 4.6 | 1.1 | 0.1 | -7.3 | 12.0 | 0.39 | 0.09 | 0.01 | -0.61 | -29.5 |
| trend of 250 days | 7.4 | 6.3 | 4.9 | 1.0 | 20.4 | 0.36 | 0.31 | 0.24 | 0.05 | -47.4 |
| slope of the curve | 13.0 | 11.3 | 9.9 | 4.9 | 16.8 | 0.77 | 0.67 | 0.59 | 0.29 | -41.1 |
| all goods held long | 8.0 | 8.0 | 7.2 | 6.0 | 12.1 | 0.66 | 0.66 | 0.60 | 0.49 | -30.8 |

| rule | 11 goods | 16 goods |
|---|---|---|
| fully paid (half), with rolls | 5.8 | 4.2 |
| error of the ratio (11 years) | 0.36 | 0.35 |
| lead over past move alone, gross (error) | 1.2 (4.3) | 5.1 (3.6) |
| lead over past move alone, with rolls (error) | 1.2 (4.3) | 5.0 (3.6) |
| as good as or better than, of 200 draws by lot | 99.0% | 99.5% |
| draws, ratio gross at 10 / 50 / 90% | 0.25 / 0.52 / 0.83 | 0.11 / 0.48 / 0.76 |
| tie of positions to past move, rule / draws | -0.45 / -0.41 | -0.46 / -0.42 |
| changes of shares a year | 50.2 | 47.9 |
| long side / short side alone, with rolls | 10.6 / 1.0 | 9.0 / -0.5 |
| without the best 5 months, with rolls | 7.8 | 5.4 |
| without the 3 best goods, with rolls | 3.7 | 2.7 |
| ranked weeks; never filled because the year ended | 551; 12 | 552; 12 |
| days with a position; mean stake a side after netting | 93%; 0.62 | 93%; 0.58 |

Rule with rolls by year, 11 goods: 1993 21.5, 1996 12.5, 1998 4.8, 1999 17.8, 2002 0.8, 2004 12.5, 2006 25.7, 2007 4.2, 2009 13.5, 2012 -0.1, 2014 13.4.
16 goods: 6.4, 12.1, 18.7, 5.0, 11.7, -1.9, 17.5, 8.0, 1.5, 3.4, 11.0.

What to hold against these figures: the plan was written after looking at these very cells, so they say nothing about proof. With 11 goods the lead over the past move alone is a quarter of its error. Nearly all of the gain is the long side, in goods that rose 7 to 8% a year anyway. Checked: no jump that comes back the next day, largest daily move 12%, no single day above 4.7 points, 11.2% a year left without the ten best and ten worst days.

### 2. Invented worlds

20 goods, real costs, 1992 to 2014, counted on the 11 closed years, 200 draws, 100 worlds each; swing of the book 11.6 to 11.9%. Positions have the same tie to the past move everywhere. Size = drift a day in daily swings per normal weekly move, for four weeks.

| world | size | ratio gross | with rolls | past alone, gross | line 1 | line 2 | line 3 | all three |
|---|---|---|---|---|---|---|---|---|
| no effect | 0 | 0.00 | -0.14 | -0.03 | 5% | 10% | 12% | **3%** |
| price goes on, positions add nothing | 0.012 | 0.68 | 0.54 | 1.27 | 64% | 5% | 89% | **5%** |
| the same, stronger | 0.020 | 1.14 | 1.00 | 2.15 | 96% | 0% | 98% | **0%** |
| push comes back, the rest goes on | 0.006 | 0.47 | 0.33 | 0.17 | 42% | 57% | 67% | **39%** |
| | 0.009 | 0.72 | 0.59 | 0.28 | 76% | 80% | 88% | **71%** |
| | 0.012 | 0.97 | 0.84 | 0.39 | 89% | 91% | 96% | **85%** |
| | 0.016 | 1.31 | 1.17 | 0.55 | 99% | 98% | 100% | **97%** |

So: a true ratio after cost of 0.6 passes seven times in ten, 0.3 four times in ten. Error of a share near 50%: 5 points. The invented returns are bell-shaped with one common factor; real goods move in groups, which makes the real check noisier than this table.

Looking ahead: all prices after day t and all reports printed on t or later were changed (and, second, cut off), for four days around a print; the book up to t stays the same to the last digit, and after t it changes. A report used on the day of its count is noticed. The book agrees with a slow count by loops straight from section 2 (one invented world with closed days).

### 3. Where the plan can be read in two ways

**These matter.**

1. **Ties in the score.** "Alphabetical order of the good" allows three readings, and ties are common, because the score is a sum of two whole ranks. In 208 of 551 weeks the first two give other goods, in 332 the first and third. Figures on the 11 goods (16 goods), ratio gross and with rolls:
   - one list, best first, ties by name; first quarter long, last quarter short (**used**, chosen before any figure): 1.05 and 0.92 (1.24 and 0.82)
   - each side for itself takes the first names: 1.11 and 0.98 (1.30 and 0.89)
   - one list, worst first, ties by name (what a computer does that sorts upwards): 1.31 and 1.19 (1.25 and 0.83)

   The alphabet moves the ratio by 0.27, most of an error. The plan should name one reading before the freeze, and not by these figures. Sharing the stake among tied goods would take the alphabet out, but is a change of the plan.
2. **"The plain mean of the goods held long."** All goods held long in equal stakes (used; the usual yardstick), or the long side of the book alone. Both are printed.
3. **"Ahead of the past move alone by more than its error"** (section 5): before or after cost, gain or ratio. Used: gain after cost, rolls included. Both gains are printed. The two books do not swing equally, so a lead in gain and one in ratio can differ in sign.

**These hardly matter.**

4. "The latest of these days for all": all goods with both parts (used, one day for all books beside each other), or only the goods held (14 of 551 weeks differ). If one ranked good never trades again, the part is never filled.
5. "The shares stay as they are": the stake in money stays and the gain is the sum of stake times daily return (used), or the number of contracts stays and the stake drifts. Tie of the daily gains of the two: 0.999.
6. "The last 250 daily log returns": the last 250 rows of the good, 60 of them not empty (used), or the last 250 that are not empty.
7. A week without a part: every day of count is a place (used), or every calendar week. Differs around 19 December 1997, 21 December 2001 to 8 January 2002 and 14 to 18 February 2003, where goods have different days of count or two counts fall into one week; 2001 and 2003 are counted years. An empty part takes its place on the first day any good trades after the print.
8. Draws by lot: one b for the whole run (used), or one a week. The rest is dealt and ranked again as the plan says; that loosens the tie a little (-0.41 against -0.45).
9. "All earlier reports since October 1992": the loader cuts at 1 October 1992, so the first change is that of the second October report.
10. Trend of 250 days and slope are not defined. Used: the same weekly book ranked by the sum of the last 250 daily log returns over the same scale; and by the yearly slope between the held and the `carry` contract. In the first check the trend has only 60 to 250 days until autumn 1993.
11. Workshop: the book is closed at the last close of each year and pays for it; a count whose count before lies in the year before has no past move.
12. Gain a year = sum over years counted; swing = daily swing times the root of days a year in the sample (255, not 252). Error of the ratio: root of (1 + half the ratio squared) over years.
13. Part two: "one error below zero" is taken on the ratio after cost with rolls.
14. Upper cost is applied to rolls too. An empty return counts as zero gain (31 days while held, soy meal and soy oil).

**To know, not a reading.** Each part has one unit a side, but the three parts net, so the book holds 0.62 a side on average. "Fully paid = half" is therefore careful: the money lies idle for a good third.

### 4. State

Done: program, tests, workshop run, invented worlds. Next: the head compares with his build and settles point 1. Nothing was opened.
