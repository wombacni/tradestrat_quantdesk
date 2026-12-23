# Learned models on price and volume in liquid stocks (23 Dec 2026)

Evidence note. No backtest, no performance number of the desk. Figures are quoted from the sources in section 5;
"my arithmetic" marks every number I derived. Closest knowledge-base entries: `idea_w4_13` (rejected for lack of a
survivor-free panel), `tech_momentum`, `trend_restart`, `eq_composite`, `resid_reversal_sp500`, `mom_rot_ndx100`,
`idea_b17`, `idea_w4_10`, `x_published_single_signals`. New here: a learned weighting of the radar's own metrics,
judged against the equal-weight composite of the same metrics, as rung 3 of the method ladder demands.

## 1. The evidence

**All US stocks, many features (Gu, Kelly, Xiu 2020; test 1987 to 2016, gross).** Value-weighted long-short
deciles: Sharpe 1.35 for the best network, 0.61 for a linear model on three signals (size, value, momentum).
Equal-weighted: 2.45, and 1.69 without the smallest stocks. Turnover 124% to 144% a month for trees and networks,
58% for the linear model. The most important inputs are price trend (momentum, industry momentum, short-term
reversal), then liquidity, then volatility. **The long side tells a different story:** the top decile,
value-weighted, has a Sharpe of 0.81 with the network and 0.79 with the three-signal linear model; the S&P 500 had
0.51. On the long side the network added almost nothing over the simple model.

**With economic restrictions (Avramov, Cheng, Metzker 2023; the author's lecture slides, 1987 to 2017).** Without
micro-caps and value-weighted, the same network's long-short Sharpe is 0.64 (0.94 with all stocks; market 0.53).
Its six-factor alpha falls from 0.92% to 0.31% a month. Turnover is 87% a month. Break-even cost falls from 0.94%
to 0.36% per unit of turnover. The slides call the alpha insignificant after excluding micro-caps or distressed
firms, and say the signals stay profitable on the long side and after 2001.

**Net of costs, published signals only, after 2005 (Azevedo, Hoegner, Velikov; working paper; 2005 to 2021,
value-weighted long-short).** Average over nine models: 1.80% a month in the usual backtest, 0.77% net after the
three corrections, a cut of 57%. Elastic net: 0.64% a month net, Sharpe 0.59. Plain linear: 0.22%, t 0.6. The
authors write that most of the nine do not beat the market's Sharpe in those years (market 0.86% a month). The best
model (a recurrent network, net Sharpe 0.84) was picked after the fact, and its top inputs are the earnings
announcement return and analyst coverage, not price and volume. In the largest fifth of stocks its long-short
return is 0.66% a month gross.

**Horizon and size.** Blitz, Hanauer, Hoogteijling, Howard (2023, abstract): models trained on next-month returns
are net of costs "close to zero" after 2004; 3- to 12-month targets and a buy-and-hold rule keep a net return.
Cakici, Fieberg, Metko, Zaremba (2023, summary with quotes): in big firms, yearly forecasts, 2001 to 2020, alphas
of -3.66% to -0.36% a year, none significant. Jensen, Kelly, Malamud, Pedersen (2022; stocks above the NYSE median,
1,204 at the end of 2020; 1981 to 2020): the usual two-step method gives negative returns after costs for a large
investor; after costs, value and quality carry the model and short-term reversal does not.

**Price and volume only.** Jiang, Kelly, Xiu (2023): a network on chart images, trained once on 1993 to 2000,
tested 2001 to 2019. All stocks, weekly: Sharpe 7.2 equal-weighted, 1.4 to 1.7 value-weighted, turnover about 700%
a month. Monthly: 2.4 equal-weighted at 175% turnover. Quarterly: 1.3 at 59%. **Largest 500 stocks, weekly only
(Table IV):** Sharpe 0.8 to 1.3; the top decile earns 14% to 17% a year against 7% to 11% for the middle deciles,
gross. In the same table the hand-made rules are dead in large stocks: weekly reversal -0.30, monthly reversal
-0.11, the Han-Zhou-Zhu trend factor 0.22, momentum 0.19. That matches the desk's own records. The network's
forecasts correlate -26% to -34% with the weekly reversal variable: it is in good part a better weekly reversal. Murray, Xia, Xiao
(2024, abstract only): a learned function of past returns predicts returns and is "strong among the largest 500
stocks". Daily models on S&P 500 members (Krauss, Do, Huck 2017; Fischer, Krauss 2018; abstracts): about 0.45% a day
before costs in 1992 to 2015, declining; from 2010 the excess returns "seem to have been arbitraged away".

**Complexity.** Kelly, Malamud, Zhou (2024) claim that thousands of parameters on 12 months of data time the
market. Nagel (2025, read in part) shows the method mechanically becomes volatility-timed momentum and learns
nothing from the data; fed artificial returns with reversal it builds the same strategy and does poorly. Buncic and
Cartea, Jin, Shi (2025) reach related conclusions (as described by Nagel).

## 2. The case against

1. **In large stocks, after 2004, net, long-only, on price and volume alone, I found no published positive figure.**
   Every strong number fails at least one of the five conditions. The gains sit in small stocks, in the short leg,
   in the first week, or in inputs the desk does not have.
2. **Costs and timing.** My arithmetic on Jiang's large-stock table: about 82% of each leg is replaced weekly; at the
   desk's 5 basis points a side that is 4.3 points a year, 8.5 at double cost, against a gross edge of the long leg
   of 5 to 9 points. The signal needs the close of day t. The desk's lag-1 rule took most of such edges before
   (`resid_reversal_sp500`: -0.49 at lag 1).
3. **Survivorship is worse for a learner than for a rule.** The store holds 247 of 483 S&P members in 2000 and 445
   of 505 in 2018 (complete only from 2018 with the delisted set). A learner sees that stocks far below their high
   later rose, because those that did not are missing. It will learn to buy deep falls.
4. **Sample.** The store has about 122,000 member-months since 2000 (88,000 since 2010; my count from
   `high_beta/notes/data_access.md`). But stocks move together: a verdict rests on months, about 108 since 2018,
   not on stock-months.
5. **Trials.** Features, targets, penalties and retraining dates are all trials (Arnott, Harvey, Markowitz 2019:
   out of sample "is not really out of sample"; Harvey, Liu, Zhu 2016: t above 3.0). The desk has about 5,000.
6. **The desk's records agree** (lesson 5, `eq_composite` -0.20, `tech_momentum`).

## 3. Candidates

Common to all: long-only, no loan, single US stocks (buyable from Germany, tradable in the Alpaca paper account),
monthly, lag 1, costs 5 basis points a side and double. Round one's limits need no change. The return engine, if
any: slow reaction to price trend and the low-volatility effect; the payers are investors who trade late or chase
volatile stocks. In large stocks this is weak.

**Effect size to expect (my arithmetic).** Avramov's 0.31% a month, half to the long leg (assumption), is 1.9% a
year gross. Long-leg turnover of 30% to 45% a month costs 0.4% to 0.5% a year at base and twice that at double.
With Cakici's zero for big firms as the other anchor: **0% to 1.5% a year net, centre 1%.** A 30-name equal-weight
book has about 7% tracking error (assumption), so the information ratio is about **0.15, at best 0.3**. Years for
80% power: (2.8 / 0.15)² ≈ 350; at 0.3, 87. Volatility and worst loss are the market's: beta near 1.1, so about
-55% to -60% by arithmetic on 2007 to 2009; the desk's stock books lost 45% and 65%.

**L1. Sign-constrained ridge on the radar's metrics.**
- *Features (15, all on the dashboard):* own move over 5, 21, 63, 252 sessions in residual-volatility units,
  12-1 return, relative volume, volatility ratio and percentile, distance to the 50- and 200-day averages, position
  in the 52-week range, drawdown, downside deviation, 21-session dollar volume, beta. Ranked each month.
- *Model:* ridge on the rank of the next 63-session return within the universe. **Each coefficient's sign is fixed
  in advance from the literature**, so the model can only choose how much weight each metric gets. This is the
  defence against point 3: it cannot learn to buy deep falls. Penalty from a grid of five, chosen inside each
  training window by walk-forward with a 3-month purge. Refit each January, expanding window.
- *Book:* 30 names; buy in the best 30, sell when out of the best 90.
- *Must beat:* the equal-weight composite of the same 15 ranks with the same signs and the same book rule; plain
  12-1 momentum with 30 names; SPY at the same beta.
- *Data:* train on S&P 500 members 2000 to 2017 (survivor-biased, stated). Judge on 2018 to 2026 with the delisted
  set, where membership is complete (no delisting returns; symbols not identity-checked). Replication:
  `ext/intl_stocks`, survivors only. Not blind. About 8 trial rows.
- *What the sample can decide:* turnover and cost; how much of the forecast is plain momentum; whether weights are
  stable across refits; the monthly rank correlation of forecast and outcome over all 500 names. If that is 0.03
  with a monthly spread of 0.10 (assumptions), 108 months give t about 3; at 0.02, t about 2. *Cannot decide:* the
  return difference of the 30-name book.
- *Falsifiers:* rank correlation on 2018 to 2026 not above zero (t below 2); or not above the composite's; or the
  net return difference to the composite has an interval below zero at double cost; or nothing left after removing
  12-1 momentum; or the sign differs abroad.

**L2. Learned tilt inside the leaders board (P2).**
The board's rule picks the names. L1's frozen forecast only tilts the ten weights between 5% and 15%. It uses the
readings P2 shows but does not score. No return claim; one more arm in open point 1. It can decide: turnover, risk
and whether the tilt changes the share of return from the top five names. It cannot decide the mean: a tilt carries
about 2% to 3% active risk (my estimate). Falsifier: higher turnover or drawdown with a return difference whose
interval is below zero. It meets the owner's wish for multi-time-frame monitoring at the smallest cost in trials.

**L3. Boosted trees with monotonic constraints, 1,000 most liquid US stocks.**
Same features, same signs enforced as monotonic constraints, depth at most 3. Runs only if L1 beats the composite,
and must beat L1. The 1,000-stock universe is what the net-of-cost literature uses, but the store's 6,149 price
files are today's survivors. So L3 waits for Bloomberg. Expected gain over L1 on the long side: near zero (Gu,
Kelly, Xiu: 0.81 against 0.79).

**Universe.** S&P 500 members are the only set with membership as of each date. The wider store adds breadth and
bias together. Five countries serve as replication, not as training data.

## 4. Ranking

1. **L2**: cheapest, bounded, serves the board the owner liked; honest as a measurement.
2. **L1**: the one real test of "does learning beat equal weights on our own metrics". Worth running once, with the
   expectation stated: the published long-side gain of learning over a simple model is about zero.
3. **L3**: drop first. No data, and nothing published says trees help on the long side in large stocks.

Not proposed: chart-image networks, daily or weekly models, high-complexity regressions.

## 5. Sources and read depth

| Source | Read |
|---|---|
| Gu, Kelly, Xiu 2020, RFS. https://academic.oup.com/rfs/article/33/5/2223/5758276 | Tables 7, 8 and text through a text reader; Table A.10 only as cited in the text |
| Avramov, Cheng, Metzker 2023, Management Science. Author's slides: https://faculty.runi.ac.il/davramov/machine_learning.pdf | Slides 149 to 176 read; the paper itself not opened (SSRN refused) |
| Azevedo, Hoegner, Velikov, working paper. https://www.aeaweb.org/conference/2025/program/paper/TihddefB | Abstract, introduction, Tables 1, 2, appendix on size |
| Jiang, Kelly, Xiu 2023, JF. https://economics.yale.edu/sites/default/files/2023-11/The%20Journal%20of%20Finance%20-%202023%20-%20JIANG%20-%20Re%25E2%2580%2590%20Imag%20in%20ing%20Price%20Trends_0.pdf | Tables I, II, IV and sections III.C to IV.A; internet appendix not read |
| Jensen, Kelly, Malamud, Pedersen 2022, SFI paper 22-63. http://www.aeaweb.org/conference/2024/program/paper/SYTF3aaz | Abstract, introduction, section 5.2 in part |
| Nagel 2025, BFI WP 2025-104. https://bfi.uchicago.edu/wp-content/uploads/2025/08/BFI_WP_2025-104.pdf | Abstract, introduction, conclusion of section on sample size |
| Arnott, Harvey, Markowitz 2019, JFDS. https://people.duke.edu/~charvey/Research/Published_Papers/P138_A_backtesting_protocol.pdf | Categories 4 and 6 |
| Blitz, Hanauer, Hoogteijling, Howard 2023, JFDS. https://www.robeco.com/en-uk/insights/2023/07/the-term-structure-of-machine-learning-alpha | Abstract and the firm's summary only |
| Cakici, Fieberg, Metko, Zaremba 2023, JFDS. https://quantpedia.com/?p=30159 | Third-party summary with quotes |
| Murray, Xia, Xiao 2024, JFE. https://ideas.repec.org/a/eee/jfinec/v153y2024ics0304405x2400014x.html | Abstract |
| Fischer, Krauss 2018; Krauss, Do, Huck 2017, EJOR. https://ideas.repec.org/a/eee/ejores/v270y2018i2p654-669.html , https://ideas.repec.org/a/eee/ejores/v259y2017i2p689-702.html | Abstracts |
| Harvey, Liu, Zhu 2016, RFS; Leippold, Wang, Zhou 2022, JFE (China: liquidity first, large stocks predictable at long horizons); Neely, Rapach, Tu, Zhou 2014, Management Science (technical indicators for the index). https://ideas.repec.org | Abstracts |
| Chen, Pelger, Zhu 2024. https://arxiv.org/abs/1904.00745 | Abstract; no figure for large stocks or costs |

**Could not verify:** the published tables of Avramov et al. (slides only); any figure in Blitz et al. and in both
Cakici papers; Murray et al. on costs and after 2010; Jiang et al. for the largest 500 at monthly or quarterly
horizon and net of costs (internet appendix); Buncic and Cartea et al. (known only through Nagel); Han, Zhou, Zhu
after publication (only Jiang's benchmark column); Cakici et al. on 46 countries and on anomalies and market
returns (search excerpts only, not used); López de Prado's book on purged cross-validation (not opened);
any published rank correlation for price signals in large stocks, so the 0.02 to 0.03 and the 7% tracking error are
assumptions; the task's count of 6,600 tickers (I counted 6,149 files).
