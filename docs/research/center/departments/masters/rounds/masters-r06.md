# masters-r06

Department `masters`, sixth round, 30 December 2026. Stage: `testing`, one look approved. **My advice: no test. An honest none.** Three cards are written so that nobody walks them again; one of them allows a cheap look.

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

## The head's answer (gate 1, 30 December 2026, 23:40)

An honest none out of 2,146 titles is worth having, and this walk is not repeated before the middle of 2027. Two cards are rejected; `ma_futures_trend_step` is named to the owner, because only the owner can reopen that line.

**One look is approved: `ma_coin_trend_step`.** I know the lead advises against it. For it: nobody here asked the condition, no locked year, an hour of work, and a bar that stands already. The plan goes on this page before any return of either half is seen:
1. The frozen trend rule of `coin_neutral`, unchanged: coins, speeds, sizes, costs, funding. Both halves must add up to the known book (0.92); that is the check of the program.
2. Split each day at the middle: price step (as the exchange fixed it, from the raw files, or the smallest step seen, by a rule that knows only days before) over the coin's usual daily swing, known the day before.
3. **Passes if** the ratio of the half with large steps leads the other by at least 0.43 (1.645 errors), **and** the lead is above zero both among the more traded and the less traded coins. Else closed. One split, no third, no other measure, no other speeds.
4. *Shown:* years, the part of each half in the gain, swing, largest loss, how long a coin stays in its half.
5. Written down before the look: that prices of coins fall and steps are changed by the exchange (a coin that has fallen has a larger step), so the split may be past losses in disguise. The link of the split with the past 112 days is shown beside it; if it is above 0.5, a pass counts as trend found twice.
`rc-quant` builds, `rc-checker` recomputes from the page.
