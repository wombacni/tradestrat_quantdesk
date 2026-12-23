---
id: ndx_gold_mix
title: Nasdaq-100 and gold, reset once a year, plain and at 1.3 times
team: lead (design by a test agent), on the owner's request of 23 Dec 2026
published_evidence:
  - "Booth, Fama 1992, Diversification returns and asset contributions, Financial Analysts Journal 48(3) (excerpt only)"
  - "PortfoliosLab, 50/50 NASDAQ GOLD: QQQ and gold, reset yearly, 17.27% a year over the ten years to October 2025; another table on the same page says 15.92% (excerpt only)"
  - "Portfolio Charts, 12 April 2022, Unexpected returns: Shannon's demon and the rebalancing bonus: US stocks and gold 50/50, 1970 to 2021, real 6.3% a year against 6.7% for stocks (excerpt only)"
  - "Return Stacked, Golden opportunities: enhancing traditional portfolios with a gold futures stack: gold 7.35% a year, US stocks 9.47%, August 1971 to December 2024, correlation near zero (excerpt only)"
  - "AquaVis, 1 April 2026, The pillars of power portfolio: XLK, XLE, GLD in thirds, 1,000 dollars from January 2005 to about 17,700 against 7,800 for SPY, gross, no drawdown given (page digest)"
  - "Cuthbertson, Hayley, Motson, Nitzsche 2016, What does rebalancing really achieve?, International Journal of Finance and Economics (excerpt only)"
role: alpha
universe: QQQ (Nasdaq-100) and GLD (gold); for comparison SPY, TLT, XLK, XLE and T-bills
dataset: "ext/etf_daily, total return (dividends included)"
dev_start: 2004-11-18
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-18
replication:
  - name: nasdaq_gold_1971_2004
    dataset: "ext/index_daily ^IXIC (to October 1985) and ^NDX (from November 1985), price indices; gold: ext/long_history Frankfurt fixing in dollars to December 1998, then ext/futures_proxies GOLD plus T-bill; month ends"
    start: 1971-08-31
    end: 2004-10-31
    reason: no test or record of the desk has used the Nasdaq indices before 1999; gold before the fund was read once, as futures in rb_core's replication (1979 to 2004), never with the Nasdaq
    ppy: 12
    costs: {bps: 2, borrow_bps: 50, financing_spread: 0.025}
  - name: market_gold_1971_2004
    dataset: "ext/french monthly market return (Mkt-RF plus RF); gold as in nasdaq_gold_1971_2004; month ends"
    start: 1971-08-31
    end: 2004-10-31
    reason: a fixed 50/50 of the broad market and gold was never run; weaker as unused data, because rb_core read the French market with gold and Treasury futures for 1979 to 2004 in another rule
    ppy: 12
    costs: {bps: 2, borrow_bps: 50, financing_spread: 0.025}
benchmark: QQQ
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {rebalance_month: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]}
costs: {bps: {QQQ: 2, GLD: 2, SPY: 2, TLT: 2, XLK: 5, XLE: 5}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "primary claim: 50% in each fund on the reset day, no leverage; 1.3 version (second registered family, same twelve months): 65% in each fund, 30% borrowed at the T-bill rate plus 2.5%; weights and the loan drift between resets"
max_tier: B
falsified_if:
  - the average of the twelve 1.0 cells does not have a higher excess Sharpe than QQQ in the development period or in the locked period (the paired difference must be positive in both)
  - in nasdaq_gold_1971_2004 the same paired difference, mix against the Nasdaq series, is not positive
  - in nasdaq_gold_1971_2004 the compound return of the reset mix after costs (average of the twelve 1.0 cells) is not above that of the same mix never reset; then the reset added nothing and the rule is "falsified as a rebalancing claim", whatever the mix earned
  - the largest peak-to-trough loss (daily closes, net) of the average of the twelve 1.3 cells is larger than QQQ's largest loss in the development period or in the locked period; then the 1.3 version is falsified as a way to carry Nasdaq-like risk with a smaller loss
---
# ndx_gold_mix: a growth index and gold, reset once a year

**Why this test.** Strategy S2 of `docs/research/lines/high_return/notes/hunt_simple_mixes.md`, on the owner's
request for simple strategies; sister of `tech_energy_barbell`, built the same way. Closest earlier entry:
`rb_core` (gold in an inverse-volatility mix; no Nasdaq-100, no leverage). The published figures stand in the
front matter as found; none was checked.

**Prior.** 0.25 that the plain mix beat QQQ in return over the fund years; 0.60 that its Sharpe ratio was higher
in both periods; 0.70 that the 1.3 version's largest loss was smaller than QQQ's in both.

**Mechanism claimed.** Gold moves almost independently of growth stocks. A reset mix of two volatile, weakly
correlated assets compounds faster than the average of its parts, by about var(A - B)/8 a year (Booth and Fama);
leverage on the mix should lose less than the same risk in the Nasdaq-100 alone. Nobody pays a premium for holding
gold: a lead over QQQ is expected in risk, not in return.

**Exact rule.**
- QQQ and GLD, total return. On the last session of the month before `rebalance_month` the target is 50% each
  (1.3 version: 65% each, 30% borrowed at the T-bill rate plus 2.5%); the order fills at the next session's close
  (lag 1). No other trade, no band (the monthly long sets could not execute one); weights drift.
- First fill 19 November 2004, the second session with both funds, at target; each cell then follows its month.
- Registered: twelve reset months by two exposures. Primary headline: the average of the twelve 1.0 cells (the
  front-matter grid; an average across exposures would be neither rule). Second headline: the average of the
  twelve 1.3 cells, registered as robustness rows. January cells shown beside.
- Costs: 2 basis points a side for QQQ, GLD, SPY, TLT; 5 for XLK, XLE; also doubled.

**Comparisons, each a registered row, both periods.**
1. QQQ (benchmark), SPY, GLD.
2. QQQ and T-bills at the mix's volatility: weight k = volatility of the exposure's headline path over QQQ's
   (daily, development period), reset each January, frozen for the locked period; k above 1 borrows as above.
3. The plain mix never reset.
4. 60% SPY, 40% TLT, reset each January.
5. XLK, XLE, GLD in thirds, reset each January.
6. Read, not rerun: `tech_energy_barbell` and `rb_core`, stored paths on the common dates.

**Readings.** Excess Sharpe and compound return; paired differences to QQQ and SPY with block-bootstrap intervals;
alpha against QQQ, SPY and the six factors, GLD's excess return beside it; largest loss, time under water, loss
over the dates of QQQ's largest drawdown, highest exposure of the 1.3 version; correlation of monthly QQQ and GLD
returns by five-calendar-year window; January cell minus never-reset; mix minus the average of its parts with the
Booth and Fama approximation (not a falsifier: before costs and over whole reset years a reset mix cannot
compound below that average); range over the twelve months; year table.

**Replication, exact** (one read each; monthly steps, same engine, cells and financing, 2 basis points a side;
T-bill = French monthly RF; comparisons 1 to 3 on each set's own series, k from its own years).
- `nasdaq_gold_1971_2004`: month-end closes of `^IXIC` to October 1985, of `^NDX` from November 1985 (its first
  full month). Gold: last Frankfurt fixing of each month in dollars (`load_gold_daily`, ends December 1998), then
  the same-contract gold futures return plus the T-bill return (`futures_proxies` GOLD). Start 31 August 1971: on
  15 August the United States ended the conversion of dollars into gold. First fill at the second month end. Also
  read from January 1975, when US residents could hold gold, and by sub-period: to 1979, 1980 to 2001, 2002 to 2004.
- `market_gold_1971_2004`: the same with the French market return (all US stocks, dividends included).
- For the reader: the 1970s hold gold's one-time repricing after the peg ended, which flatters the mix; 1980 to
  2001 hold gold's twenty-year fall, the mix's worst case; the Nasdaq fall of 2000 to 2002 is inside. Nobody could
  buy these series at these prices: history, not a tradable record.

**Data granularity.** Decided from the calendar alone; targets are constants. Filled by a close order placed by
15:50 New York time. Dividend-adjusted daily closes of all six funds cover the fund period; no open, high, low or
intraday price is needed. Losses on closes understate intraday troughs, for mix and QQQ alike. Long sets:
Frankfurt fixed gold hours before the Nasdaq close, so they run on month ends only; a reset fills at the last
value before the reset month; month-end losses understate daily ones. The gold series is not the London fixing
(licensed) and is spliced to futures; the reader first checks its month ends against the World Bank monthly
average, which is no price for returns (averaging smooths and would flatter the mix). No dividends on the Nasdaq
series: slightly in the mix's favour in the Sharpe comparison. No holding cost on gold (GLD charges 0.40% a year,
from memory): flatters the mix by about 0.2 points a year.

**Data warnings.** Not blind: `rb_core` and the ETF records read GLD and QQQ to 2026; GLD's life is mostly one
rise of gold. EU retail clients use UCITS funds and Xetra-Gold; the 1.3 version needs a margin loan.

**Power.** Assumed, not measured: volatilities 22% and 17%, correlation 0.05. Then the mix tracks QQQ with an
error near 14% a year and the reset gain is about 0.9 points. Sharpe differences below about 0.5 (development) and
0.6 (locked) are not detectable; a return gap of 2 points needs about 360 years. The sample cannot decide the
return claim. It can decide the reset gain, the losses of 2008 and 2022 against QQQ's, and the spread over months.

**Trials.** 24 cells and at most 12 comparison rows in each of four reads: at most 150 registry rows.

**If the first run disappoints** (owner's rule of 23 Dec 2026): one change per version, each with its own
pre-registration and this one as parent: a band reset, a third leg (long Treasuries, or comparison 5 as the rule),
weights by inverse 12-month volatility, or exposure 1.5.
