---
id: tech_energy_barbell
title: Technology and energy, 50/50, rebalanced once a year
team: lead, on the owner's request of 23 Dec 2026
published_evidence:
  - "Arnold, J., post on X, 27 March 2026 (as relayed by Benzinga/Yahoo): 50% XLK, 50% XLE, reset yearly, shown 2015 to 2026"
  - "Onlytraders, 14 April 2026: XLK/XLE yearly, Sept 2003 to April 2026, 11.25% a year against 8.86% for SPY"
  - "Booth, Fama 1992, Diversification returns and asset contributions, Financial Analysts Journal 48(3)"
  - "Cuthbertson, Hayley, Motson, Nitzsche 2016, What does rebalancing really achieve?, International Journal of Finance and Economics"
role: alpha
universe: the Select Sector SPDR funds XLK (technology) and XLE (energy); for comparison the seven other funds listed since December 1998 (XLB, XLF, XLI, XLP, XLU, XLV, XLY) and SPY
dataset: "ext/etf_daily, total return (dividends included)"
dev_start: 1998-12-22
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-18
replication:
  - name: french_12_industries_1926_1998
    dataset: "ext/french 12_industry_portfolios, value weighted, monthly: BusEq and Enrgy against the market (Mkt-RF plus RF)"
    start: 1926-07-31
    end: 1998-11-30
    reason: the 12-industry file was used by no test of the desk; these decades lie before the fund sample and before any version of the claim
    ppy: 12
    grid: {}
    costs: text
    lag: 0
benchmark: SPY
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {rebalance_month: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: 50% in each fund on the rebalancing day, no leverage, weights drift in between
max_tier: B
side_reads:
  - name: after_the_claim
    dataset: "ext/etf_daily, XLK, XLE, SPY"
    start: 2026-03-30
    end: 2026-12-18
    ppy: 252
    lag: 1
falsified_if:
  - the grid-average excess Sharpe of the pair is not above SPY's in the development period and in the locked period (paired difference not positive in both)
  - in the French set of 1926 to 1998 the pair's return minus the market's is not positive
  - the rank of a pair among the 36 pairs in development does not carry into the locked period (rank correlation of the pairs' Sharpe ratios not above zero); then picking a pair on its past record is hindsight and the rule is "falsified as a selection", whatever the pair itself earned
---
# tech_energy_barbell: two sectors, reset once a year

**Why this test.** The owner heard that a portfolio of half technology and half energy, reset once a year, beat the
market, and asked for it to be tested as an example of a simple strategy. The claim most likely goes back to a post
of 27 March 2026 (`docs/research/lines/high_return/notes/tech_energy_claim.md`). It is tested as stated, and beside it
the question every such claim raises: was the pair special, or picked after it had won?

**Prior.** 0.55 that the pair beat SPY in return over the whole fund sample; 0.20 that its alpha against SPY has t of
2 or more; 0.25 that pair ranks carry from one period to the next. Expected net Sharpe about 0.45, near SPY's.

**Mechanism claimed.** Technology and energy react in opposite ways to inflation and rates, so they are weakly
correlated; each has had its own long cycle; a yearly reset sells the winner and buys the loser. What theory gives:
a rebalanced mix compounds faster than the average of its parts by about half the difference between the parts'
average variance and the mix's variance (Booth and Fama). That gain is against the two parts, not against the
market. Most of any lead over SPY must come from the two sectors' own returns.

**Exact rule.**
- Instruments XLK and XLE. On the last session of the month before `rebalance_month` the target is 50% each; the
  order fills at the close of the next session (lag 1). No other trades; weights drift for twelve months. Dividends
  are reinvested through the total-return series.
- First fill: the second session after both funds have a price (December 1998); every cell starts at 50/50 on that
  day and then follows its own month.
- The owner's version is the cell `rebalance_month: 1` (reset at the turn of the year). The headline is the average
  of the twelve cells, so that the choice of month cannot flatter the result; the January cell is shown beside it.
- Costs 5 basis points a side on traded value, also at double cost. No leverage, no cash except rounding.

**Comparisons, each a registered row, development and locked period.**
1. SPY (the benchmark of criterion 3) and, shown only, QQQ from March 1999.
2. Equal weight of the nine sector funds, reset each January.
3. Every pair of the nine funds (36 pairs), 50/50, reset each January: the rank of technology and energy among them
   by Sharpe ratio and by compound return, in each period, and the rank correlation between the periods.
4. The pair never reset after the first day: the difference to the January cell is the gain from rebalancing. The
   Booth and Fama approximation is reported beside it.
5. A pair chosen from past data only: at each year end from 2003, the two funds with the lowest correlation of daily
   returns over the past 1,260 sessions, held 50/50 for the next year.

**Readings.** Excess Sharpe and compound return of the pair, SPY and the paired difference with a block-bootstrap
interval; alpha against SPY and against the six factors (Newey-West); largest loss and time under water; the spread
of the twelve cells; year table; the months from 30 March 2026 as a side read (nine months, shown, not judged).

**Replication, exact** (one read, after the freeze). French 12 industry portfolios, value-weighted monthly returns:
50% `BusEq` and 50% `Enrgy`, reset at each year end, against the market return (Mkt-RF plus RF), July 1926 to
November 1998. One series, no grid. Cost stated in the text: 5 basis points on the traded value at each reset. Also
reported from the same file, as rows of purpose robustness: the 66 pairs of the 12 industries with the pair's rank,
and the pair never reset. The definitions differ from the funds (`BusEq` is business equipment: computers, software
and electronic equipment; the funds follow S&P sector definitions, which changed in 2018).

**Data warnings.** Not blind: the funds' whole history is public, the claim was chosen on the years from 2015 or
2020, and the desk's sector tests have read these funds to 2026. XLK changed in September 2018, when Alphabet and
Meta moved to communication services. US-listed sector funds cannot be bought by EU retail clients; UCITS sector
funds on the S&P 500 sectors exist and are the live route.

**Power.** Tracking error of the pair against SPY about 12% a year (from the published volatilities 22.6% and 18.7%
and an assumed correlation of 0.85). The published lead of 2.4 points a year is an information ratio of 0.2: about
200 years to see it. The fund sample cannot decide the return claim; the French set adds 72 years. The questions the
sample can decide: the size of the rebalancing gain, the pair's rank among all pairs, and whether ranks persist.

**Trials.** 12 cells, 36 pairs, 3 comparison books and the French rows: at most 130 registry rows.

**If the first run disappoints** (owner's rule of 23 Dec 2026: an idea is not closed after one run): a second version
may change one thing at a time, for example resetting by bands instead of by date, a third leg (gold), or the
past-data pair rule as the main rule. Each version gets its own pre-registration with this one as parent.
