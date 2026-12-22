---
id: trend_restart
title: Buying a long uptrend again after a correction, at the close above the last swing high
team: restart team
published_evidence:
  - "For the long trend only: Moskowitz, Ooi, Pedersen 2012, Time series momentum, JFE 104"
  - "Trend and correction states, US stocks: Goulding, Harvey, Mazzoleni, Momentum turning points, working paper Dec 2020 (JFE 2023)"
  - "Against breakouts: Sullivan, Timmermann, White 1999, JF; Park, Irwin, AgMAS report 2005-04"
  - "The pattern as a whole: no published test found, therefore alpha_t 3.0"
role: alpha
universe: 48 futures markets listed in the text (the markets of xa_trend without CH10 and OJ)
dataset: "ext/futures_proxies carver_multiple, 48 known markets"
dev_start: 1984-07-02
dev_end: 2012-12-31
locked_start: 2013-01-02
locked_end: 2024-03-28
warmup_days: 380
replication:
  - name: early_years
    dataset: "ext/futures_proxies carver_multiple, 20 markets before July 1984"
    start: 1972-01-03
    end: 1984-06-29
    reason: no test of this project has read a performance of these markets before July 1984 (xa_trend used the last months as warm-up of signals)
  - name: fresh_markets
    dataset: "ext/futures_proxies carver_multiple, 43 markets never loaded by a test"
    start: 2002-01-02
    end: 2024-03-28
    reason: no test of this project has loaded these markets; the years are not new
side_reads:
  - {name: funds, dataset: "ext/etf_daily, the 31 funds of xa_trend", start: 2008-01-02, end: 2026-12-18}
benchmark: the plain trend rule on the same markets with the same sizing
factors: [SPY, IEF]
headline: grid_average
grid: {high_window: [63, 126], depth: [5, 8], swing: [3, 5]}
costs: {ticks_per_side: 1, borrow_bps: 50, financing_spread: 0.025}
cash: zero
alpha_t: 3.0
conditions: [funds_positive]
sizing: every position gets the same expected volatility, 1% of NAV a year, long only
falsified_if:
  - pattern days not better than the other days of the same uptrends, in development or in the average of the two replication sets
  - net alpha against the plain trend rule not positive, in development or in the average of the two replication sets
  - pattern days not better than the median of 200 runs with a level drawn at random, in development
---
# trend_restart

**No return after a signal was computed before the freeze.** Counts and their method: `docs/research/restart/notes/D1_data_and_counts.md`. Literature: `docs/research/restart/notes/L1_literature.md`. Readings: `docs/research/restart/QUESTIONS.md` with the rulings S1 in `CLARIFICATIONS.md`.

**Prior.** The rule will probably earn a small positive return, because it is long in uptrends. That is the trend, not the pattern. What counts is the addition.

| Judgement before any run | Probability |
|---|---|
| Pattern days better than other trend days in development | 0.52 |
| The same in development **and** in the replication average | 0.30 |
| No falsifier met | 0.15 |
| Alpha t of 3 against the plain trend rule | 0.02 |
| **Tier B** | **0.03** |
| **Tier A** | **below 0.01** |
| One rule for all is at least as good as a choice per market (question 3) | 0.80 |

**Why it could work.** Investors react slowly, and stop orders sit above visible highs (Osler, currencies: a push after the break, but tiny and over within minutes to hours).
**Why it probably does not.** Breakout rules lost money in US futures from 1985 to 2003 (channel systems -6 to -8% a year, net). In S&P 500 futures the best of 7,846 rules has p = 0.90 after the search is counted. US stocks earned less after a correction month (6.5% a year) than after a month in full trend (9.5%), at higher risk, and 61% of
corrections were over after a month anyway: whoever simply stays long is already there. The pattern itself has not been tested in any study we found.

**Not blind.** `xa_trend` read trend rules on 46 of these futures from 2008 and on 19 from 1984 to 2006, a channel breakout among them. Known from it: these markets earned almost nothing from trend after mid-2013, so a weak locked period is expected. `xs_premia` read 12-month momentum on 35 of them from 1990. The main session looked at strong days in USO and
Brent on 22 December (registered, nothing distinguishable from zero). **The weight lies on the replication sets.**

## Exact rule

**Series.** C = level chained from same-contract returns (`roll_safe_returns`) on the market's own weekdays; a roll that cannot be linked counts as return 0. A roll can therefore never create a breakout, and levels are those of a chart adjusted by ratio, which a chart reader could have drawn at the time. They are not the quoted prices: a contract that
costs or earns roll yield shows other highs than the spot chart. Sessions = the market's own dates. Everything on day t uses closes through t. r = ln C(t)/C(t-1); v(t) = sample standard deviation of the last 63 r. Highs and lows of the day are not used, only closes. C is rounded to 10 significant digits, so that equal prices are equal after chaining.

1. **High.** h = session of the highest close of the last L sessions, today included (of equal closes the latest). It counts only if C(h) was also the highest close of the L sessions ending at h. So the correction is at most L-1 sessions old.
2. **Long trend.** C(t) > C(t-252) and C(h) > C(h-252).
3. **Correction.** l = session of the lowest close from h to t. ln C(h)/C(l) >= k x v(h), and t-h >= 15.
4. **Momentum returns.** EMA5 > EMA20 of the closes at t (weight 2/(n+1), started at the first close). Chosen before any run because short-horizon momentum has some published support and a single strong day has none.
5. **Break.** C(t) > C(s), where s is the latest swing high after h (s > h) that is **confirmed** at t. Session s is a swing high if C(s) is at least as high as the m closes before it and higher than the m closes after it. It is known at the close of s+m, never earlier. s may lie before or after the low l (before it in about 40% of the signals). The condition is a state, not a crossing: the close may have been above C(s) for some days while another condition was missing.
6. **Signal** = first session t on which 1 to 5 hold together. Buy at the close of t+1. Each h gives at most one signal; a signal at a close t at which the market is held or already ordered is ignored and uses up its h.
7. **Exit**, signal at the close of t, fill at t+1, the first of: C(t) <= C(t-252); C(t) < C(l) with l as of the entry signal; 126 sessions held.
8. **Size.** Notional weight 0.01 / (v x sqrt(252)) with v at the signal, reset with the current v on the first session of each month. No leverage limit for futures (excess returns, fractional contracts), no class budgets.

Grid: L = 63, 126; k = 5, 8; m = 3, 5: eight cells as equal sub-accounts, the average is the headline. `config/research/trend_restart.yaml`, code of the signal `scripts/restart/pattern.py`.

**Where the numbers come from.** 252: the usual trend horizon. L: "3 to 6 months" of the brief. k: a random walk that has stayed below its high for 15 to 60 days stands on average 5 to 10 daily deviations below it, so 5 is an ordinary correction and even 8 is not rare. 126: half of the year for which momentum lasts in Moskowitz et al. The stop at the low is a risk rule; no evidence says it pays.
All were set before counting except one repair: the second sentence of step 1 was added after the first count, because without it one long decline was counted many times. A blind second version, written from steps 1 to 6 alone, gives the same 3,357 signals in twelve markets.

**Markets, development and locked.** Equity SP500 FTSE100 HANG DAX IBEX SGX; bonds US10 US20 GILT CAD10 BUND JGB; metals GOLD SILVER COPPER PLAT PALLAD; energy CRUDE_W GAS_US HEATOIL GASOILINE BRENT_W; agriculture CORN WHEAT SOYBEAN SOYMEAL SOYOIL SUGAR11 COCOA COTTON2 LIVECOW LEANHOG FEEDCOW OATIES RICE CANOLA; currencies AUD CAD CHF EUR GBP JPY MXP ZAR NZD NOK SEK DX.

## What is measured

- **Question 1, falsifier 1.** D = mean scaled return of the market-days on which the rule holds a position, minus the mean over all other market-days on which the trend was on (step 2, first half) two closes earlier. Scaled return on day d: r(d) / v(d-2). Every market-day counts once; per cell, then the mean of the eight cells. Gross. Interval: stationary block bootstrap
  over calendar days, mean block 60, 2,000 draws. The comparison is with trend days only: a comparison with all days would find the trend again.
- **Benchmark, falsifier 2.** Plain trend rule: long while C(t) > C(t-252), same lag, same sizing and monthly reset, same costs. Alpha = intercept of the net daily return of the headline on that of the benchmark, Newey-West. If the pattern carries no information, its book is a random part of the benchmark book and alpha is zero; the plain difference of the Sharpe ratios is shown but is unfair
  to the pattern, which holds fewer markets at a time.
- **Falsifiers use point values, intervals beside them.** "Average of the two replication sets" = equal mean of the two figures. C16 applies: any one met is Tier C.
- **Criterion 1** counts as met only for the long trend, hence the hurdle of 3.0 in criterion 3. **Criterion 6** needs a t of 1.5 for D **and** for the net return in the same set; the net return alone would only show the trend.
- **Criterion 8 and condition `funds_positive`.** Side read of the same rule on the 31 funds of `xa_trend`, whole shares, 100,000 USD, weight at most 10% per fund, gross at most 1 (new purchases scaled down together), 2 and 5 bp a side as in `xa_trend`, idle cash in T-bills. Net excess return and D must both be positive. These funds were read before, so they are no replication.

Costs: SpreadCost x 1 tick plus PerBlock per side from the Carver configuration, rolls included; everything also at double cost. For 1972 to 1984 today's costs are too low: that set is judged at **double** cost.

## Replication, exact

Same code, same grid, same sizing.
- **early_years** (20 markets; from 1972-01-03): SILVER PLAT PALLAD HEATOIL CORN WHEAT SOYMEAL SOYOIL SUGAR11 COCOA COTTON2 LIVECOW LEANHOG FEEDCOW OATIES CANOLA CAD CHF GBP JPY. GOLD, US20 and US10 are left out because other tests read them, SP500 because it starts in September 1982. Mostly farm goods in a decade of inflation. Locked-limit days cannot be recognised in the file: a fill on them is an
  illusion, named as a limit.
- **fresh_markets** (43; from 2002-01-02, when enough of them have a year and a half of history): NASDAQ FTSE250 AEX MSCIEAFA NIKKEI KOSPI FTSECHINAA SMI RUSSELL US-ENERGY US-FINANCE US-HEALTH US-MATERIAL US-STAPLES US-UTILS US-REALESTATE EU-UTILS EU-TRAVEL EU-DJ-TELECOM EU-REALESTATE EU-AUTO; US2 US30 SHATZ BTP BTP3 BONO KR3 HIGHYIELD; MILLWHEAT REDWHEAT COFFEE ROBUSTA IRON;
  BRE GBPEUR YENEUR EURCHF PLN INR CLP CNH RUR (to 2022-02-18). Chosen by a rule without returns: at least eight years, at most 6% of days without a price change, a round trip of at most half a daily standard deviation, weekly correlation of at most 0.85 with every known market and every one chosen before. **Half of them are share indices, and the years are the same as in
  the locked period. It is a second look at the same history through other markets, not a new history.**

## Registered extras (all eight cells averaged, never headline, all count as trials)

| | Change | Question |
|---|---|---|
| X1 | step 4 is a day with r > 1.4 usual days (EWMA 0.94 through the day before) within the last 10 sessions | the owner's strong day |
| X2 | step 5 off: buy when the average crosses in a valid correction | the trigger alone |
| X3 | step 4 off: buy on the break | the break alone |
| X4 | steps 4 and 5 off: buy the valid correction | plain dip buying |
| X5 | the level in step 5 is C(l) x (C(h)/C(l))^u, u uniform in (0, 1), drawn once per h; 200 runs, seed 20261222 | placebo, falsifier 3 |
| X6 | on the first session of each year from 1995 choose the cell with the highest mean scaled return per day held over all cases closed by then: (a) one for all markets, (b) one per asset class, (c) one per market, with class or common choice while fewer than 10 closed cases exist | question 3 |
| X7 | the mirror image, short, against the days of the same downtrends | does it work downwards? |
| X8 | exit only after 60 sessions | is it the entry or the exit? |

**Question 3 is answered** by the paired difference of the net Sharpe ratio of (a), (b), (c) and the plain grid average, 1995 to 2012, intervals shown. **Oil** (question 4): the cases of CRUDE_W, BRENT_W and USO with date and outcome, called an illustration.

## Power, from counts and correlations only

| | Development | Locked | Early years | Fresh markets | Funds |
|---|---|---|---|---|---|
| Cases (mean of the cells) | 984 | 377 | 143 | 534 | 531 |
| Worth so many independent ones | 464 | 201 | 91 | 252 | 165 |
| Smallest difference D seen with 80% power, daily standard deviations a day | 0.016 | 0.023 | 0.036 | 0.020 | 0.024 |
| Power if pattern days earn 1.5 times a normal trend day | 0.44 | 0.23 | 0.12 | 0.28 | 0.21 |
| Power if they earn 2 times as much | 0.95 | 0.69 | 0.35 | 0.79 | 0.64 |
| Smallest Sharpe or information ratio seen with 80% power | 0.52 | 0.84 | 0.79 | 0.59 | 0.64 |

A normal trend day is assumed at 0.02 daily standard deviations (a Sharpe of about 0.3 per market); 60 days held per case are assumed, not looked at. **Reading: the test finds a doubling of the trend's return. An improvement by half is more likely missed than found.** Alpha with a t of 3 needs an information ratio of about 0.56.

**What cannot be learned.**
- *Question 2.* The parts hardly separate: 97% of the breaks also get the average cross, on the same day in 66% and within three days in 87%; a strong day is present in 93% of the cases that signal. X1, X3 and the headline buy nearly the same things a few days apart.
- *Question 3.* A market has a median of 22 cases in 28 years, 12 by 2003. To tell apart two settings that differ by half of a normal trend return takes about 1,300 cases in one market. A choice per market is a choice of luck. X6 can show that it hurts, not that it helps.

## Order of work and early stop (ruling S1)

1. **Development, first step:** the eight cells, the benchmark, the placebo (X5), the owner's strong day (X1) and the adaptation to single markets (X6). X1 and X6 run in any case, because they answer the owner's own questions; they never decide the tier.
2. **If falsifier 1, 2 or 3 is met in development, the work ends there: Tier C.** The locked period, both replication sets and the fund side read stay **unread**, because they are the last futures data no test has used. The result says that it was stopped early and what was not looked at.
3. Otherwise the remaining extras (X2, X3, X4, X7, X8) in development, then one read of everything else by the reader.
