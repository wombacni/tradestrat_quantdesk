---
id: pairs_vecm
title: Cointegrated stock pairs with error correction, repaired version of a 2025 master's thesis
team: main session
published_evidence:
  - "Ye, Fledelius, Moerck 2025, Quantitative Trading Strategies: Momentum Trading & Pairs Trading, master's thesis, Copenhagen Business School"
  - "Gatev, Goetzmann, Rouwenhorst 2006, Pairs trading, RFS 19"
  - "Vidyamurthy 2004, Pairs Trading: Quantitative Methods and Analysis"
role: alpha
universe: S&P 500 members as of each date, pairs within one GICS sector, raw close above 5 USD, 60-session median dollar volume above 20M USD (raw prices)
dataset: data/store daily stocks and meta/sp500_membership.csv
dev_start: 2005-01-03
dev_end: 2016-12-30
locked_start: 2017-01-03
locked_end: 2026-12-11
replication:
  - name: etf_pairs
    dataset: "ext/etf_daily: 60 funds listed in the text"
    start: 2006-01-03
    end: 2026-12-18
    reason: these funds were never used in a cointegration rule of this kind; an older pairs study held a few curated funds, listed in the result
benchmark: none (long and short), alpha against SPY
factors: [mkt_rf, smb, hml, mom]
headline: grid_average
grid: {entry: [1.5, 2.0, 2.5], exit: [zero, half], stop: [none, four]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: six overlapping cohorts of one sixth, at most 20 pairs each, both legs in proportion one to beta, gross at most 1.0 of NAV
falsified_if:
  - development grid average with a net excess Sharpe at or below zero, or alpha t against SPY below 2
  - locked period at or below zero
  - ETF pairs at or below zero, net
---
# pairs_vecm

**Prior: 0.10 that a net effect of useful size is left in large US stocks; net excess Sharpe 0.0 (-0.4 to 0.4). Probability of passing the bar: 0.03.** Reasons: published profits of pairs trading fell long ago, costs are paid on four sides a trade, two pairs studies in this project
found nothing after costs (corrected Sharpe 0.03 and -0.89). It is tested because the owner asked for it and because the thesis's own test cannot answer the question.

**Not blind:** the S&P 500 store from 2004 to 2026 was read by the two earlier pairs studies with other rules. The locked period is a check; the weight lies on the ETF set.

**Exact rule**
- *Refresh day* R = first session of each month. F = R is the fill day, data through F-1. Formation window: the last 252 sessions through F-1. Eligible: member on F-1 (clean members, bad price ranges out, verified corrections of single days as in C5.1), 252 closes, filters above.
- For each pair in one sector (sector labels are today's: state it), log adjusted closes x, y in alphabetical order:
  1. ADF with constant, lags by BIC (at most 10): both p > 0.05.
  2. Lag order p of the VAR in levels by BIC, 1 to 10; Johansen and VECM use p - 1 lagged differences (the thesis used p).
  3. Johansen trace test, constant as in the thesis (`det_order=0`), 5%: rank exactly 1.
  4. VECM: spread s = x - beta y, normalised on x. Keep if beta is between 0.2 and 5, alpha_x < 0 or alpha_y > 0 is significant at 5% **in the correcting direction**, no alpha is significant in the wrong direction, and the speed of the spread kappa = beta alpha_y - alpha_x gives a half-life
     ln 2 / -ln(1 - kappa) between 2 and 63 sessions (kappa below 1).
  5. Rank the survivors by the trace statistic; take them from the top, each stock at most twice, at most 20 pairs. Ties by ticker.
- z(t) = (s(t) - mean) / sd with mean, sd and beta of the formation window, never updated.
- A cohort trades from F for six months: last fill at the close of the last session before the refresh day six months later, then everything is closed. Six cohorts run side by side, each on one sixth of NAV, reset to one sixth on its own start day.
- Entry: flat and |z(t-1)| > entry and |z(t-1)| < 4; z above: short x, long y; below: the reverse. Exit: `zero`: z(t-1) has crossed zero; `half`: |z(t-1)| < 0.5. `stop: four`: |z(t-1)| > 4 closes and blocks the pair until it has been below entry once. `none`: no stop, but no entry above 4 either.
- Size at entry: gross 1/20 of the cohort's capital per pair, split 1/(1+beta) in x and beta/(1+beta) in y; no resizing. Fewer than 20 pairs: the rest is cash.
- Signal through t-1, fill at the close of t. A stock without a close: position held, order waits; no price for 5 sessions: closed at the last price with -30% on a long and 0% on a short.
- Costs 5 bp a side on both legs, 50 bp a year borrow, no interest on short proceeds, idle cash at the T-bill as the bench defines it.

**Replication, exact.** Same rule, same grid, pairs only within a group; 5 bp a side; no membership, but 252 returns and 63-session median dollar volume above 5M USD (raw). Groups, chosen by economic closeness and without looking at prices:
broad US [SPY, VTI, RSP, QQQ, DIA, IWM, MDY, IJR, IJH, IWB]; developed markets [EFA, EWJ, EWG, EWU, EWQ, EWL, EWI, EWP, EWN, EWD, EWA, EWC, EWH, EWS]; emerging [EEM, VWO, EWZ, EWW, EWY, EWT, EZA, FXI]; energy and materials [XLE, OIH, XOP, XLB, XME, GDX];
financials and property [XLF, KBE, KRE, IYR, VNQ, KIE]; technology and health [XLK, SMH, SOXX, IGV, XLV, IBB, XBI, IHI]; consumer and industry [XLY, XRT, XHB, ITB, XLP, XLI, IYT, ITA].
Funds that hold the same index as another one in the group are left out (IVV, VOO, IYW and similar). Bias: funds closed since are missing.

**Reported extra, registered, never headline**
1. *Ladder from the thesis to ours*, 2015-01 to 2024-12 and January to April 2025, mean over their six thresholds: (a) as printed, their member list approximated by today's members; (b) plus correct sign; (c) plus both legs with beta; (d) plus members as of each date; (e) plus fill one day later; (f) plus costs; (g) plus exit at the mean instead of at the
   entry threshold. Compare (a) with their figures: 100 to 125% accumulated, 15 to 25% forced exits, Sharpe order.
   The ladder touches the locked years, so the reader runs it after the freeze, once.
2. Distance method of Gatev et al. on the same pairs universe (closest 20 pairs, entry 2, exit 0). 3. Number of pairs per month and share that stays cointegrated in the trading window. 4. Results with double cost and at 2 bp. 5. Year table, contribution of the ten best days, sector split.

**Falsification** as in the front matter. **Correlation prior.** SPY 0, momentum books -0.1 to -0.3, index reversal 0.1.
**Power.** Twelve years detect a Sharpe of about 0.8 with 80% power, 21 years of funds 0.6. **Implementation.** Up to 240 short and long lines; whole shares at 100,000 USD give about 830 USD a pair, which is too coarse for many stocks: criterion 8 will probably fail and is reported.

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Protocol of `docs/research/next-level/PROTOCOL.md` with amendments A1 to A11 applies unchanged; developer, re-implementer and reader are three agents; re-implementation before the read.
- Everything not settled here is asked before a result is seen. No threshold, window or universe is changed after the first run.
