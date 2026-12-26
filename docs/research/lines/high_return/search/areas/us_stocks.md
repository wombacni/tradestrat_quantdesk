# Area us_stocks: stock selection on US shares, weekly to monthly, 10 to 50 names

Search catalogue under `../BRIEF.md`. Code and `trials.csv`: `scripts/research/search/us_stocks/`. Everything here is
**screened in-sample at most**; nothing is a tested strategy.

## Ideas and variants, written down on 26 Dec 2026 BEFORE any return was looked at

Ranked by prior (my judgement: published evidence that survives in larger stocks, long side, low turnover). At most
three variants each. "S" = S&P 400 and 600 with dead names, "L" = S&P 500 members.

| Id | Idea | Variants fixed in advance |
|---|---|---|
| US01 | Conservative formula: calm half, then payout and momentum | a: as published (vol 252 days, net payout yield + 12-1); b: ranks within sector |
| US02 | Cash-based operating profitability | a: cash profit / assets within sector; b: gross profit / assets within sector |
| US03 | Shareholder yield and shrinking share count | a: net payout / market value; b: fall of the share count over a year |
| US04 | Avoid the worst: everything but the junk | a: all names without the flagged ones; b: the 50 most traded of them |
| US05 | Quality, value and momentum in one score, sector-neutral | a: equal thirds; b: quality and value only |
| US06 | Residual momentum, scaled by its own noise | a: residual 12-1 over residual volatility; b: plain 12-1 (baseline) |
| US07 | Fundamental momentum, alone and with price momentum | a: surprises in earnings, sales and margin; b: with 12-1 |
| US08 | Insider buying clusters | a: three or more insiders buying within 90 days; b: ranked by dollars bought / market value |
| US09 | More institutions holding (13F breadth) | a: change in number of managers; b: new less exits |
| US10 | Value on earnings, cash flow and sales | a: value within sector; b: cheap third with a strong F-score |
| US11 | Low accruals, low asset growth | a: accruals; b: asset growth |
| US12 | R&D relative to market value | a: R&D / market value in the whole universe |
| US13 | Rebound of stocks dropped from an index | a: held 12 months from the day the list was public |
| US14 | Momentum with a drawdown control | a: winners of the calm half; b: winners with market filter; c: winners that are profitable |
| US15 | Weekly reversal without news in liquid mid caps | a: 5-day residual loser, no results in 5 days, weekly |
| US16 | Low volatility alone (baseline of US01 and US14) | a: calmest 40 within sector |
| US17 | Small, profitable, liquid: size premium with a filter | a: smallest third of S with positive cash profit |
| US18 | Share count shrinking and insiders buying | a: both conditions, held while true |
| US19 | January rebound of tax-loss losers | a: December losers held to end of January |
| US20 | Short interest as an avoid list | needs data |

Common rules of every screen (`engine.py`): signal on the last session of a month with everything public by then,
traded at the close of the next session, held to the next trade; 40 names, equal weight, a holding stays while it
ranks in the best 80; price at least 5 dollars, median dollar volume of 63 sessions at least 3 million; costs a side
5 bp above 100 million dollars a day, 15 bp to 15 million, 20 bp below, and the double; dead names with
`by_reason_v1` in S. Benchmarks: the equal weight of the same eligible stocks (main), the same with the book's own
volatility mix (trap check), and the funds. Samples: S 2017-01 to 2021-12; L 2010-07 to 2021-12 (fundamentals start
with XBRL in 2009), price-only rules from 2005.
