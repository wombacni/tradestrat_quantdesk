# slope_rank: Stocks on the Move on S&P 500 stocks

**Verdict: Tier C by its own falsifier (by the nine criteria alone it would be B).** Since 2019 the published weekly rule earned less than SPY with T-bills at the same stock share. No part of the system is shown to earn its place.

**Rule.** Each week, S&P 500 members are ranked by the annualised slope of a regression on 90 closes times R-squared. Buys come from the top fifth only while the S&P 500 is above its 200-day average; each gets 0.1% of the account at risk per 20-day average range. A holding is sold when it leaves the top fifth, closes below its 100-day average or leaves the index; sizes are reset every second week. Signal on the day before, filled at the next close, 5 basis points a side.

**Expected.** Less return than SPY, smaller falls.

**Results** (net; Sharpe over T-bills; return is compound a year; loss is the largest fall).

| | Development 2002-2018 | 2019 to 11 Dec 2026 |
|---|---|---|
| The rule | 0.56, 8.7%, -21% | 0.53, 11.1%, -20% |
| SPY | 0.37, 6.7%, -55% | 0.70, 15.6%, -34% |
| SPY and T-bills at 77% | 0.37, 5.7%, -45% | 0.70, 12.9%, -26% |
| Equal weights, same names | 0.61, 9.9%, -21% | 0.57, 12.4%, -21% |
| No index filter | 0.40, 6.8%, -40% | 0.43, 9.7%, -32% |
| Plain 12-1 momentum | 0.53, 9.1%, -25% | 0.44, 11.1%, -35% |

Development does not count (survivors only before 2011). Costs: turnover about 11 times a year, 0.55% a year. In the locked period the rule held 23 names and 85% in stocks on average.

**Falsifiers (locked period, double cost).**
1. Return minus SPY at the frozen exposure: -1.8 points a year (-9.0 to 6.2). **Fired.**
2. Sharpe not above plain 12-1: 0.50 against 0.42. Not fired.

**Which part earns its place** (locked, headline minus the row, return a year at base cost).
- *Range sizing:* none. -1.5 points against equal weights (-3.8 to 0.6); in development -1.2, interval excluding zero.
- *Index filter:* the only part with a visible use. +0.8 points (-3.0 to 4.9), Sharpe +0.11 (-0.11 to 0.31), largest loss 20% against 32%. Within chance.
- *Regression score:* -1.6 points against plain momentum (-11.5 to 7.5) with a higher Sharpe (+0.10, -0.35 to 0.55). Within chance.

Range sizing also puts much money in stocks pinned by a takeover offer: Cerner reached 29% of the account in 2022.

**The plain momentum row in development** once held 3 names at up to 33% each (3 of 783 weeks, March 2016 and before), because its name count is fixed at the month's first decision while the rule bought more later. As registered, but not like for like then. Locked: at most 13%.

**Replication.**
- Five foreign indices 2008 to 2026 (survivors, can only falsify): Sharpe 0.45; index basket at the same exposure 0.53, plain momentum 0.47, equal weights 0.46.
- 49 US industries 1927 to 1999 (not tradable, an adaptation): 0.82 against 0.48 for the market at the same exposure; equal weights 0.76, plain 0.79, no filter 0.84. It passes criterion 6.

**Criteria.** Failed: 3 (alpha t 1.92 against SPY, needed 3.0) and 4 (deflated Sharpe 0.91, needed 0.95). Not shown: 9. Confirmatory p 0.027 (development).

**Not shown.** That the rule is worse than SPY: every locked difference is within chance. The book itself was not read; several details are our readings. The delisted-stock set is of doubtful origin and a takeover ending is charged 30% (with 0% the Sharpe is 0.55). Not blind: momentum on these members had been read before. Only development was recomputed independently.

**One second version, if the owner asks:** equal weights in place of range sizing (one change). Better in both stock periods and without the takeover weights; worse on industries, SPY still ahead; not blind.

**Before the reads** the reader fixed one technical fault: comparison, index and foreign registry rows lacked the grid keys, which would have stopped all three runs after the read was recorded (commit 8b62e79). Rule unchanged.
