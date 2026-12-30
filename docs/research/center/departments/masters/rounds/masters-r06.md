# masters-r06

Department `masters`, sixth round, 30 December 2026. Stage: `closed`.** What stands up to "The head's answer" is the hand-in of `scouting`: **no test advised, an honest none**, three cards so that nobody walks them again.

**Question.** Which trading rule or mechanism, first published or first measured from 1 July 2026 on, could earn a private investor a high return (or a steady neutral one) after costs, fully paid, and can our data decide it?

## What I change after the last feedback

- **By date, not by subject.** arXiv's monthly listings of quantitative finance, July to December, and the title lists of NBER and the Swiss Finance Institute; two scouts for central banks, exchanges, data firms, code and forums.
- **The figure without costs first** (round 5): a find whose own size is small ends there.
- **The desk's memory is searched before a card is written,** single words and grep. It caught two more repeats: the give-back of the S&P 500 after reporting months (NBER, September) is `ev25`, and share contracts that keep the dividend were read by `cross_asset-r03`.
- **What the source measured and what I carry over are kept apart** on the cards.

## Sources read

| Ground | How | Read |
|---|---|---|
| arXiv | 2,146 titles listed: 560 of five trading sections read, 386 more with a market word, some 1,200 only filtered by word | 83 abstracts; parts of three papers |
| NBER, Swiss Finance Institute (by EconPapers) | 750 titles, those with a market word read | 9 abstracts |
| Central banks, exchanges, data firms, GitHub, forums | [coins](../notes/masters-r06_coins.md), [other markets](../notes/masters-r06_markets.md) | 35 rows, about ten read in full |

[Table of all finds](../notes/masters-r06_table.md), one line each on why it fell. The scouts found no source with a gain after costs.

**Access.** arXiv's search and interface are barred. Its listing pages are named as allowed in robots.txt (read 30 December), 15 seconds apart; all three of us used one queue of 16 seconds. **New on the closed list:** bankofcanada.ca, bundesbank.de, researchsquare.com.
**Slips:** both scouts read terms after the pages or not at all (robots.txt always first). I read EconPapers' robots.txt and no terms. I opened one wrong paper by a mistyped number.

## What came nearest

**Trend lives where the price step is large** (Capital Fund Management, 2 July). In futures whose smallest price step is large against a day's swing, trends earned a ratio of 1.0 to 1.2 after 2009, in the others nothing. It is the only find with a ratio near 1, and the desk never asked for this condition.

| | Counted here, [output](../notes/masters-r06_count.txt) |
|---|---|
| Costs | half the quoted spread and the change of contract take 0.05 to 0.13 of the ratio: they do not kill it |
| Money, fully paid | swing only 2% a year, because the large steps are mostly bonds: **2.0% a year above T-bills**, 0.9% at half the size; without bonds 6.7% and 3.1% |
| Can it be seen? | 97 in 100 at full size, 49 at half; but in the source's own years and markets, so it would be a rebuild |
| In the way | futures trend is a line the owner closed; 34 whole contracts; no prices after March 2024 |

**The same condition on coins** is my own thought, no source has it. The data can decide it (error 0.26 for the difference of two ratios). But by the source's yardstick nearly all coins have small steps, belong to the dead half, and our coin trend rule earned there all the same. The reason does not fit coins.

**Copy the famous** (12 October): five managers, 8% a year before costs, about 6 after. Seen in 24 of 100 cases. The authors warn against trading it.

## Ideas and decisions

| Order | Card | A year, fully paid | Largest loss, middle and 1 in 10 | Chance to see it, full and half size | My odds that it earns more than what we have | Advice |
|---|---|---|---|---|---|---|
| 1 | [`ma_coin_trend_step`](../../../ideas/ma_coin_trend_step.yaml) | 18% at the known ratio, 24% if the condition helps (swing 20%) | 27 to 31%, 38 to 43% | nearly all; 68 | 1 in 12 | no test. One look on 2021 to 2024 costs an hour and no locked year, if the head wants the question closed |
| 2 | [`ma_futures_trend_step`](../../../ideas/ma_futures_trend_step.yaml) | T-bills plus 2.0%; plus 6.7% without bonds | about 3 and 5%; 10 and 15% | 97; 49 | 1 in 4 that it is true, 1 in 20 that it serves this owner | park; the line is the owner's to reopen |
| 3 | [`ma_famous_new_buys`](../../../ideas/ma_famous_new_buys.yaml) | shares plus 6%, plus 2% at half | of the lead alone 42 to 49%, 60 to 68% | 24; 9 | 1 in 20 | reject |

Money, loss and chances are arithmetic from the sources' sizes and the counted swing (`r06_chances.py`); losses are those of a made-up normal walk of ten years, real ones are larger. **No return of any rule was computed.**

**Searched:** dividend, ex-date, FLEX, covered, buffer, basis, financing, 13F, holdings, Buffett, clone, copying, guru, filings, hedge, disclosure, famous, recognition, tick, granularity, trend, speed, Bund, friction, breakout, step, low-priced, decimals, cheap, liquidity, crash, panic, selloff, rebound, losers, capitulation, breadth, monthly, timing, serial, seasonality, quarter, month; grep for tick size, crash days, FINRA, newsy months, the authors' names.

## What the next round should do

1. Not this again before the middle of 2027. The new markets of this half-year (US night session since 6 December, American share contracts, bitcoin futures at weekends) have weeks of data and no measured gain.
2. Papers that only fail were half of what was worth reading. They close day-ahead forecasts of Bitcoin, quoting both sides on coin contracts, taking prices at Polymarket, chart rules, warnings before copied traders blow up.
3. The department rests.

## The head's answer (gate 1, 30 December 2026, 23:33)

An honest none out of 2,146 titles is worth having, and this walk is not repeated before the middle of 2027. Two cards are rejected; `ma_futures_trend_step` is named to the owner, because only the owner can reopen that line.

**One look is approved: `ma_coin_trend_step`.** I know the lead advises against it. For it: nobody here asked the condition, no locked year, an hour of work, and a bar that stands already. The plan goes on this page before any return of either half is seen:
1. The frozen trend rule of `coin_neutral`, unchanged: coins, speeds, sizes, costs, funding. Both halves must add up to the known book (0.92); that is the check of the program.
2. Split each day at the middle: price step (as the exchange fixed it, from the raw files, or the smallest step seen, by a rule that knows only days before) over the coin's usual daily swing, known the day before.
3. **Passes if** the ratio of the half with large steps leads the other by at least 0.43 (1.645 errors), **and** the lead is above zero both among the more traded and the less traded coins. Else closed. One split, no third, no other measure, no other speeds.
4. *Shown:* years, the part of each half in the gain, swing, largest loss, how long a coin stays in its half.
5. Written down before the look: that prices of coins fall and steps are changed by the exchange (a coin that has fallen has a larger step), so the split may be past losses in disguise. The link of the split with the past 112 days is shown beside it; if it is above 0.5, a pass counts as trend found twice.
`rc-quant` builds, `rc-checker` recomputes from the page.

## Plan of the one look (written 30 December 2026 before any return of either half was seen)

Built on the frame above. **(c)** marks a place where I took the cautious side. *A first attempt to write this plan failed on a script error of mine and `rc-quant` was started without it. He stopped, formed no half and saw no figure of one. He ran the whole book (0.922, already on record) and read raw price steps of five coins; two facts from that are used here: stray prices off the grid, and the last row of the panel.*

**1. The book.** Rule `trend` of [`coin_neutral`](../../../../next-level/prereg/coin_neutral.md), sections 2 and 3, unchanged; code and settings are read, not touched. Panel `nl_results/coin_neutral/panel` (h00, h06, h12, h18), read with a filter on the date: no row labelled after 30 December 2024 is loaded, because the row of the 31st holds funding of 2025. Judged days: 1 March 2021 to 29 December 2024, the four parts averaged by day.
**Check A, before anything else:** net ratio of the whole book 0.92, within 0.01. Else stop and report.

**2. Price step of a coin on day D.** From the raw hourly files of its symbol (open, high, low, close as written, decimals kept), the seven full UTC days D-7 to D-1: the largest of the steps 1, 2 or 5 times a power of ten of which at least 99 in 100 of these prices are whole multiples. The one in a hundred is for stray prices (Bitcoin and Dogecoin have such days). Nothing of day D enters, so the step is known at every decision of D. Hours without a trade are left out; under 48 prices in the seven days: the last known step, at most 30 days old. A finer step shows at once, a coarser one after a week.

**3. The measure of day D:** step / (last close before D 00:00 UTC) / (deviation of the last 30 daily log returns to that close, at least 25). One value a coin and day, used for all four parts.

**4. The split.** In each part, each day, among all coins the rule may hold (`ok`, the 60): **large** if the measure is above the middle one of these coins, **small** if at or below it (the middle coin and all ties go to small). Coins without a measure go to small and are counted **(c)**; above 2 in 100 coin-days: stop and report. A coin that leaves the 60 keeps its last half for the cost of closing.

**5. The two halves add up.** Positions, divisor, size and scaling are those of the whole book. A half is the sum, over its coins, of price gain, funding and cost on the whole book's own trades; a trade belongs to the half the coin is in on the day of the trade. **Check B:** both halves add up to the whole book each day, to 1e-9. No half gets a scaling of its own.
Ratio of a half = mean / deviation of its daily net sum x root of 365. **Lead** = ratio of the large half less ratio of the small half.
**(c)** One could not hold a half like this for nothing: a coin that changes its half is sold or bought. So the lead is also computed with that trade charged to both halves (cost on every change of the half's own positions).

**6. The error, measured on this very book before the look.** From the daily pairs of the two halves with each year's mean taken out of each: 10,000 draws of circular blocks of 20 days, both halves drawn together, seed 20261230; the deviation of the drawn leads is the error. Printed: error, link of the halves, the swing of each; no mean, no sign.
**(c) Bar:** the larger of 0.43 and 1.645 times this error. My 0.26 came from one part a day without costs and scaling, so it may be too small.

**7. Passes if all hold,** else closed:
- lead at least the bar, and also at least the bar with the changes of half charged **(c)**;
- lead above zero among the more traded coins and among the less traded ones, without the charge: the 60 of the part and day split at the middle of the rule's own 30-day median volume, the middle coin to the less traded; the large and small halves stay as in 4, and the ratios are those of the four sums;
- checks A and B met.
A pass while the link with the past 112 days in 8 is above 0.5 in size, whatever its sign, is read as "trend found twice". A pass changes nothing in the running book.

**8. Shown beside, no verdict hangs on it:** ratios by year; each half's part in the whole gain, its swing, its largest loss, its cost and average money in the market; the lead at double cost; the error drawn from the real days; how long a coin stays in its half (middle and mean length of an unbroken stay, share still there after 30 and 365 days, among coins still in the 60); the daily rank link (Spearman) of the measure with the log return of the past 112 days over the coins that have one (mean over days, and mean of its size without the sign; the first is the link of 7), with volume and with the deviation; coins and coin-days without a step.

**Known beforehand.** (a) These years are known for the whole rule, not for the split. (b) Prices of coins fall and the exchange changes steps by hand: a coin that has fallen has a larger step, so the split may be past losses in disguise. (c) Large steps go with less traded coins (-0.28). (d) By the source's yardstick nearly all coins have small steps. (e) 48 and 49 perpetuals have holes of 72 and 48 hours in February and April 2022, in the known book as here.
**Not done whatever comes out:** other splits, windows, speeds, a sorting into three, 2025 and 2026.

**Order of work.** `rc-quant`: tests on made-up data (a planted lead is found, none is found where there is none, a price of day D changed changes no split of D), check A, check B, error, then the look, once. `rc-checker`: own code from this page, afterwards.

## Result of the one look: missed

[Quant](../notes/masters-r06_look.md), [checker](../notes/masters-r06_check.md). The coin trend rule earned more per swing in coins with a large price step, but by no more than chance allows.

| | Large step | Small step | Lead | Needed | Met |
|---|---|---|---|---|---|
| Ratio after costs, March 2021 to 2024 | 1.04 | 0.69 | **0.35** | **0.58** | **no** |
| With changes of half charged | 1.03 | 0.67 | 0.35 | 0.58 | no |
| Among the more traded coins | 0.94 | 0.75 | 0.19 | above 0 | yes |
| Among the less traded coins | 1.05 | 0.50 | 0.55 | above 0 | yes |

- **The bar.** Measured on the same book the error is 0.35, not the 0.26 I had planned with, so the bar rose from 0.43 to 0.58 by the rule written before the look. The lead misses both.
- **In money, on the whole account:** the known book made 12.4% a year with a largest loss of 15%. The large half brought 8.3 points of it, the small one 4.1. The large half alone, blown up to the same swing, would have made about 14% (my arithmetic, without another cost for it).
- **By year,** lead 2021 to 2024: 0.18, 0.62, 0.00, 0.66.
- **Past losses in disguise?** In part: coins that fell over 112 days have larger steps (link -0.36, below the 0.5 of the frame).
- A coin stays in its half for 5 days in the middle case; after a year 68 in 100 are in the same one.

**What it does not say.** No proof against the condition. With this error a true lead of 0.55 would have passed in 47 of 100 cases, one of 0.28 in 20. My card had promised 68 and more: that was too kind.

## The recomputation

`rc-checker`, own code from this page and the text of the rule: whole book 0.92, halves 1.04 and 0.69, lead 0.35, error 0.35, bar 0.58; all 336,000 coin-days in the same half. His first run gave 0.355 because he let a closing price age by 24 hours at most; corrected after he saw the quant's reading, which is the plan's. No data of the day itself and no row of 2025 in the quant's program.
I added up the saved halves myself (same figures). **One figure beyond the plan, described only and logged:** without its best month, June 2024, the lead is 0.23; without its worst, 0.49.

**Unclear in my plan:** how old the last close may be, which close the past 112 days end on, whether a loss is compounded. None touches the verdict.
**Slip of mine:** the plan's first write failed on a script error I did not see, and the quant was started without a plan. He stopped by himself before any half was formed.
**No skeptic** looked at the plan or the result; the frame asked for one only if the bar was met.

## What the lead advises

Close. Not again on 2021 to 2024: these years are now used for this split. The running book stays as it is. If the owner's coin trend book runs on, the two halves could be read from its days to come at no cost, but to tell a true lead of 0.5 from none takes about 12 years.
The department rests.

## Feedback of the head

(31 December 2026, shortly after midnight)

**Verdict: useful negative. The new papers of this half-year hold no rule for this owner, and the one condition carried over to coins misses its bar.** Recomputed by me from the saved days: 1.04 against 0.69, lead 0.35; the halves add up to the known book on every day.

- **Good:** 2,146 titles by date and not by taste; the error measured on the same book before the look, which moved the bar from 0.43 to 0.58 against the lead's own hope; the quant who stopped because no plan stood on the page.
- **Weak:** a quant was started without a plan because a failed write was not noticed. From now on the lead reads the page after writing and before starting anybody.
- **What stays open and is not taken up:** a true lead of 0.55 would have been missed in half of the cases. The running coin trend book collects the days that could tell; nobody has to do anything for it.
- **Not again before the middle of 2027:** the walk through new papers. *Named to the owner:* trend on futures with large price steps (2 points a year above T-bills fully paid), my advice is to leave the line closed.
