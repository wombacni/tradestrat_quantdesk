# models-r08: plan of the development look (second draft, after the skeptic, 31 December 2026)

Card `ml_fund_wide_rank`. **Not approved, no return of a signal or rule computed.** Years 2008 to 2014, one run. 2015 to 2021 only by the head's word, 2022 on closed (the loader reads no later day).
**Not unseen:** the paper behind signal H covers 2000 to 2019, so all of the development and five of the seven confirming years; fund strength was read here on 2009 to 2018 (`xs_premia`).
Base tables: `scripts/research/center/models/r08_base.py` (days to 31 December 2021). For this look the runner cuts them once more at 31 December 2014.

## 1. The set, on each decision Friday F (last session of the week); every input ends one session before F
1. Category "ETF" of the bought table. Notes, closed-end funds, units out.
2. Name rule `kind()` in `r08_set.py`: levered, inverse, options, volatility, arbitrage, currency- or rate-hedged out. *Known fault: the table has only the last name.*
3. Middle dollar volume of the last 63 sessions at least 5 million to be bought, 20 million to be sold short.
4. At least 26 weekly returns inside the last 104 weeks.
5. Funds of one index: groups by complete linkage, weekly returns linked at 0.98 or more; the one with the most trading stays.
6. Slopes on SPY, EFA, EEM, IEF by least squares with a constant, weekly log returns, last 104 weeks (or since launch). **Own move = return less slopes times the broad funds' returns; the constant stays in it** (taken out, a steady climber would show no strength at all: skeptic, fault 1). The same slopes make daily own moves for A and R. The swing of the weekly own moves must be 10% a year or more: a fund that hardly moves by itself cannot earn its loan fee. No look at a return was needed to choose this.
7. Relatives: links of weekly own moves over the 104 weeks, at least 26 common weeks, else 0. Groups by average linkage at 0.5.
8. Weeks run from Friday to Friday; the running week ends on Thursday, the last day known.

## 2. Four signals, equal weights, signs fixed here
Each becomes a rank inside the set, from -0.5 to 0.5, ties at their middle; the score is the mean of the four.

| | Measured by | Sign | Why | Who pays |
|---|---|---|---|---|
| **H** launch in a hot theme | funds under 1,260 sessions old, first day after 31 December 1997: mean 252-session return before the first day of up to three relatives, less SPY's; times the share of the 1,260 sessions still to run. Relatives here: funds that pass steps 1 and 2, had 252 sessions before that day, and whose weekly **returns** since the launch are linked to it at 0.8 or more; the closest three. No such fund, or a run-up below zero: 0. All older funds: 0 | minus | specialised funds are launched when their theme is dear, and it stays dear for years | buyers of a story in the news |
| **A** attention | log of mean shares traded a day, last 63 sessions against the 252 before them (at least 126), where it is above zero **and** the sum of daily own moves over the same 63 sessions is above zero; else 0 | minus | a crowd that has just arrived pays too much | late buyers |
| **S** own strength | sum of the weekly own moves 52 to 5 weeks back (fewer if younger, at least 26), over own swing | plus | news about a branch or country is taken in slowly | those who sell winners too early |
| **R** last week against relatives | sum of daily own moves of the last five sessions less the mean of its up to three closest relatives (link of weekly own moves 0.5 or more, funds of the set), over own swing; no relative: 0 | minus | a hurried order in one fund moves it away from its likes and it comes back | the hurried |

Left out, with the reason: strength over two to four years ("ETF momentum", found on 2004 to 2018, best of many look-backs, so our years are its sample); calmness (lesson 13); flows, holdings, premium to net asset value (not in the store).

## 3. The book
1. The slopes on the four broad funds are taken out of the score by least squares over the set.
2. Ten stakes long, ten short, 5% of the money each, so half the money a side, fully paid. At most two funds of one group a side.
3. A stake stays while it is still in the set and ranks in the first half of the funds its side may hold (all of the set to buy, those from 20 million to sell). Free places go to the best rank. The long side picks first; a fund held long is not sold short.
4. Decided every fourth Friday on data to Thursday, filled at Friday's close. Four such books, one starting each week, a quarter of the money each. **The average of the four is the result;** the four are shown.
5. A fund that ends is paid at its last price less 0.5% (assumed), the money waits for the next decision.
6. Costs: 5 bp a side from 20 million dollars a day, 8 below, double in 2008 and 2009. Loan fee 1% a year from 100 million dollars a day, 2% from 20, plus 1.5 points in the first three years. No interest on the money from short sales. **Second run at twice the trading cost and twice the fee.**

## 4. What is shown, what decides
**Decides:** ratio of the average book after costs above T-bills, 2008 to 2014.
**Stop** if it is under 0.75, or if one theme brings half or more of the gain after costs, summed over all seven years. Themes are fixed now: at each decision a stake belongs to the one of 20 long-lived funds with which the link of its weekly own moves is highest (not by size of a negative link) (XLB XLE XLF XLI XLK XLP XLU XLV XLY IYR IBB SMH GLD USO UNG FXI EWZ EWJ TLT UUP).
**Shown beside it, deciding nothing:** the long half alone on all the money against SPY and against the average of all funds that may be bought; each signal's rank link with the next four weeks by year; money by year, side and theme; largest loss; twice the costs; without H; 200 books dealt by lot from the same set and rules.
**No second form.** Learned weights are tried only if the equal ones pass, as a counted variant that has to beat them. No other look-back, floor or number of stakes.
Rows in `trials.csv`: the book, the long half, twice the costs.

## 5. What the look can say
The signals change fast: the score is linked to itself of four weeks before at 0.41 in 2008 to 2014, the last week's move at 0. The book trades about 9 times the money a year and pays 1.7 points in all, so 0.75 after costs asks for a ratio of 1.1 before. At 2 points before costs, the kind end of what the sources promise, the look passes in 3 of 100 cases.

| True ratio after costs | Measured 0.75 or more in seven years | Seen in 2008-2014, 2015-2021 (5% one-sided) | Both spans together | 2022-2026 |
|---|---|---|---|---|
| 0.75 | 50 of 100 | 63, 63 | 88 | 51 |
| 0.375 | 16 | 26, 26 | 40 | 21 |
| 0 | 2 | 5, 5 | 5 | 5 |

## 6. Faults in the prices
No repair. A daily move beyond 10% that is undone the next day and that relatives do not show is listed. **The result with them decides,** because such a fault is known only a day later; the result without them stands beside it.
