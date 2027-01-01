# masters-r12: the rule, the first check and the one test (draft 3, 1 January 2027, night)

**First question: do the positions add anything to last week's price?** Nobody has answered it in print. The ratio of the book comes second.

**What this rule is not.** No depot can come from it as it stands: in whole contracts an account of 25,000 dollars keeps 14 to 19% of the gain, one of 100,000 keeps 43 to 47%. And in the workshop it has not beaten simply owning the goods: 9.7% a year at a ratio of 0.81 against 12.9% at 0.86 (seven clean years, 11 goods, after all cost, some 310 forms tried). Its lead over last week's price alone was 1.7 points with an error of 5.2.

Draft 2 came after the skeptic and the second build, draft 3 after the head's word. Changed, and why, in section 7. None of the changes was chosen by its figure.

Written after the workshop (learning goods in learning years) and **before any price outside it was read**. Settings: `config/research/ma_positions_rule.yaml`.

## 1. The claim

Goods whose price rose although the funds sold go on rising for about three weeks; goods whose price fell although the funds bought go on falling. Who pays: funds that were in a hurry to get out or in, and whoever is slow to believe a move that nobody pushed.

## 2. The rule

1. **Goods.** The 26 of `ma_positions_ground.yaml` less the six marked `thin` in `ma_positions_costs.csv` (oats, orange juice, milk, platinum, palladium, rice): 20 goods. The mark was set from costs before any book was computed.
2. **Prices.** `carver_multiple`, weekdays only, last row of a date. Daily return within one contract: today's `price` over yesterday's `price` if `price_contract` is the same; on a roll over yesterday's `forward` if yesterday's `forward_contract` is today's contract; else empty. "Yesterday" is the row before of this good.
3. **Positions.** `cot_legacy`, the codes of each good joined in the order given: an older code is used until the first report of the next. Net = `comm_long - comm_short`. Change q = (net now - net at the report before) / `open_interest` at the report before. Empty if the code changed between the two or if they are not 5 to 9 days apart.
4. **First part.** q over its usual size: mean of |q| of all earlier reports of this good since October 1992, without this one, at least 20.
5. **Second part.** Past move: sum of log daily returns on the good's trading days after the count before, up to and with the day of this count (if no trading that day, the last before it). Over its known scale: standard deviation of the last 250 daily log returns up to the day of the count, at least 60. Empty if two or more daily returns in the window are missing.
6. **Score.** Among the goods that have both parts in this report: rank of each part from -1 (lowest) to +1 (highest), ties shared; score = sum of both. Fewer than 8 goods: no new part this week.
7. **Parts.** Long the quarter with the highest score, short the quarter with the lowest (number = a quarter of the goods, rounded, halves to even), equal stakes, each side adds up to one unit. **Goods with the same score share the places left for them equally** (two places left, four goods tied: half a place each). No alphabet.
8. **Fill.** At the close of the first trading day **after** the day `available`. **Reports counted before 1 January 2001 make no part:** from 1992 the report was printed only every two weeks, and weekly from some day in 2000 on (Federal Register, June 2006, by search summary); which weeks were printed is not known, so they fall out. They still serve for the usual size in point 4, long known by 2001. If goods differ, each counts its own days; the part is put on at the latest of these days of all ranked goods. It earns from the next day on.
9. **Holding.** The book is the mean of the three newest weekly parts, newest by the day of the count (a week without a part counts as a part that holds nothing, from the first day any good trades after its print; two reports printed on one day are both put on). Between fills the shares stay as they are (no daily repair, no compounding).
10. **Cost.** At the price of the day: round trip = (`spread_ticks` x `tick`) / price of the held contract + `fee_usd` / (price x `multiplier`), prices of the day before the trade; half of it on every change of a share, goods netted across parts; a whole one at each change of `price_contract` while held. Upper end: twice all of it, in all years. A cost below a tenth or above fifteen times `round_trip_bp` stops the program: then a price stands in another unit. (First a third; the quant pointed out that gas and cotton are known to have been dear enough in 2005, 2008 and 2011 to stop the one run without any fault.)
11. **Money.** Fully paid: each side binds its value, so the account earns half of the book of one unit long and one short. Bills on the money are beside it and not counted as gain.

## 3. Beside it, always

Hedgers' change alone; past move alone; the same book with positions dealt out by lot at equal tie to the past move (200 draws: rank of q = b x rank of past + rest, rests shuffled among the goods of a week, re-ranked); all 26 goods; trend of 250 days (sum of the last 250 daily log returns over the same scale, same weekly book); slope of the curve (price over `carry`, by year, same weekly book); all goods held long in equal stakes.
Trend of 20 days, built like that of 250.
**Left over:** the weekly gain of the rule before cost set against the weekly gains of other books, least squares, error with four weeks of memory: beside the past move alone, beside each trend alone, and beside all books together.

## 4. First check: the closed years from 2001 to 2014, once

- **Part one, decides:** the book of 20 goods run from 2000 (warm-up) through 2014 without a break, gains counted **only on days of closed years**: 2001, 2003, 2005, 2008, 2010, 2011, 2013. Of these no price was read for this idea. Prices of 2000 are read for the warm-up only and no gain is shown; 1994, 1995 and 1997 stay unread.
- **Part two, printed, decides nothing:** only the goods withheld in all years and not thin (gas, gold, silver, the two wheats, the two cattle, sugar, cotton), ranked among themselves, all years from 2001 to 2014.

**Lines, all on part one, gain with all costs and rolls:**
1. Ratio after cost at least **0.4** (error of the ratio on seven years: about 0.4).
2. The positions add something: **(a)** at least as good as 90 of 100 draws by lot; **(b)** what is left over beside the other books (past move, trend of 250 days, slope, all goods long) is above zero by more than one error.
3. Above zero with twice the cost.

If one is missed the idea is closed, without another look at these years. **If only the price part earns, it is closed as trend, whatever its ratio** (head).

**Shown beside the lines, without a say, in the first lines of the report:** the lead over last week's price alone with its error (workshop, clean years from 2002: 1.7 points, error 5.2); the gain of the long side and of the short side; the gain without the three best goods; the gain with the thin goods in; the number of forms tried before (see `trials.csv`).

**Fixed (head, 1 January 2027):** no long-only form, no other holding time, no other list of goods, also not after the check.

## 5. The one test: 2015 to 2021, all 20 goods

Stays shut unless the first check passes all its lines **and** the rule leads last week's price alone by more than one error there. Then the lead asks, and the head decides with the account in view; then the plan is frozen. If not, the round closes and these years stay unread for the next idea about positions. Same rule, same program. Lines of the head, all on the gain with costs and rolls: after cost at least 4% a year above bills fully paid (that is 8% on one unit each side), ratio at least 0.7, above zero at the upper end of costs, and ahead of the past move alone in gain by more than one error of the difference. **A miss is called "not shown", not "against",** unless the gain is below zero: that is "against". After a "not shown" with a gain above zero nothing may follow but watching on days to come. The chance to pass is worked out in section 6 before the freeze. 2022 on stays closed.

## 6. What the samples can see

From 200 invented worlds a row, 20 goods, seven counted years, goods of one kind tied to each other (`masters-r12_build.md`, section C). Real chances are rather lower: the worlds have no fat tails and no change over time.

**The first question holds two questions, and the check can answer only one of them.**

| True lead over last week's price, points a year | A: do the positions hold anything? As good as 90 (95) of 100 draws by lot | B: is the rule better than last week's price alone? Lead above one error |
|---|---|---|
| positions hold nothing (the rule then trails by 4) | 8 (7) in 100: the wrong yes | 3 in 100 |
| 0: they hold just enough to pay for the noise they bring | 46 (31) | 18 in 100: the wrong yes |
| **1.7, as in the workshop** | **69 (56)** | **28** |
| **3** | **82 (72)** | **44** |
| 5 | 93 (88) | 64 |

The error of the lead is 3.6 points. So **A can be answered** at sizes one may believe, **B cannot** at the size of the workshop (28 in 100) and hardly at 3.

**Words, fixed before the check:**

| What comes out | Words |
|---|---|
| Line 2a met | "The positions hold something beyond last week's price"; below 95 of 100 draws with the word "weakly" |
| Line 2a missed | "Not shown that the positions hold anything" (a true lead of 1.7 is missed in 31 of 100 cases) |
| Lead above one error | "Ahead of last week's price, with one chance in six that this is luck" |
| Lead within one error of zero | "Whether the rule is better than last week's price **cannot be told** here", whatever its sign |
| Lead below minus one error | "The positions cost more than they bring" |

**Chance to pass all lines:**

| True ratio after cost | First check | The one test |
|---|---|---|
| no effect at all | 1 | 0 |
| 0.0 | 12 | 0 |
| 0.3 | 35 | 4 |
| 0.5 | 53 | 10 |
| 0.8 | 80 | 30 |
| 0.9 | 86 | 40 |
| only the price earns (0.6 to 0.9) | 6 to 8 | 0 |

20 goods swing about 9 to 10% a year on one unit a side. The head's line of 4% fully paid (8% on one unit) therefore asks for a ratio of 0.8 to 0.9 and binds before the line of 0.7.

## 7. What changed from draft 1

- Ties shared instead of by the alphabet: the second build found that three readings of the alphabet give 0.92, 0.98 and 1.19 in the workshop. My own program had, without my knowing, the best of them. The workshop figure on the round page is flattered by this.
- Reports before 2001 left out (draft 2: a week later; draft 3 by the head's word: out). Found by the skeptic from memory, confirmed by search summaries. This takes four years from the first check.
- Costs at the price of the day; upper end twice in all years (the desk's rule) instead of three times in the pits.
- Line 2b new; "ahead of the past move alone in ratio" left out of the first check, because six of ten worthless rules meet it.
