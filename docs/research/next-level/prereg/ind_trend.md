---
id: ind_trend
title: Trend on 48 industries, long or cash, five rules averaged
team: 1C proposal
published_evidence:
  - "Zarattini, Antonacci 2024/2025, A Century of Profitable Industry Trends, SSRN 4857230, https://concretumgroup.com/wp-content/uploads/2026/02/A-Century-of-Profitable-Industry-Trends.pdf"
  - "Moskowitz, Grinblatt 1999, Do industries explain momentum?, JF 54"
role: diversifier
universe: 48 value-weighted US industries (published portfolios); tradable form is a list of sector and industry ETFs
dataset: "ext/french 48_industry_portfolios_daily, value weighted"
dev_start: 2000-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-10-30
replication:
  - name: country_indices
    dataset: "ext/index_daily: 24 non-US country indices listed in the text"
    start: 1995-01-03
    end: 2026-12-18
    reason: non-US index histories were never used in this project; no published test of this rule on them was found
  - name: us_1946_1999
    dataset: "ext/french 48_industry_portfolios_daily"
    start: 1946-01-02
    end: 1999-12-31
    reason: decades never used in this project (inside the sample of the paper, but with a one-day later fill)
benchmark: the same sizing with the signal always on
factors: [mkt_rf]
headline: grid_average
grid: {rule: [channel_20_40, channel_40_80, channel_80_160, return_signs, average_200], sizing: [inverse_vol, equal]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: 1/N of the available industries or inverse volatility, gross at most 1
falsified_if:
  - excess Sharpe not above the always-on benchmark in development and in the country set
  - excess Sharpe not above the same rule driven by the market return alone (then the industries add nothing)
mix: {rule: inverse_vol}
---
# ind_trend: long or cash, industry by industry

**Prior: 0.45 that it beats always-on holding at equal sizing, 0.25 that it beats the same rule on the market alone; net Sharpe 0.40 (0.15 to 0.65), gain +0.05.** Rank 6. Broad (48 series, but only about 3 independent bets by the worker's estimate), price only, no survivorship problem, a hundred years of data.
Overlaps `xa_trend`; it does not get a budget of its own in `multi_premium`.

**Mechanism.** News and flows reach industries slowly. Long or cash also earns the equity premium with less of it in long declines.

**Evidence.**
- 48 industries 1926-2024: 18.2% a year, volatility 12.6%, "Sharpe" 1.39 with leverage up to 2; equal weight without timing 0.70, with timing 1.26 [F, Table 4]. **No costs, filled at the signal's own close (worker's reading), and the ratio does not subtract cash** (9.7% at 17.1% volatility is shown as 0.63).
- With ETFs 2005 to March 2024: 7.7% a year against 10.0% for SPY, ratio 0.61 against 0.59, drawdown 24% against 55%, beta 0.4 [F, Table 7]. Much of that is lower exposure.
- Hobby replication: filled one day later 16.7% against 18.3%, with 0.10% cost 13.5% a year [D, https://github.com/codermaniac5643/QuantForge].
- Daily index returns were positively autocorrelated before 1999 and negatively after [f, Baltussen et al. 2019]: a same-close breakout profited from that. Therefore development starts in 2000 and the fill is one day later.
- Our own sector **ranking** failed; this rule never ranks.

**Exact rule.** Price P = chained total return. All states through F-1, evaluated each session.
- `channel_n_m`: upper(t) = min(max of last n closes, EMA_n + 2.8 x mean absolute daily change over n); lower(t) = max(min of last m closes, EMA_m - 2.8 x mean absolute change over m), changes and EMA in price units, EMA span n or m. Enter when P(t) >= upper(t-1). Stop at entry = lower(t);
  stop(t+1) = max(stop(t), lower(t)); leave when P(t) <= stop(t). (n, m) = (20, 40) as published, (40, 80), (80, 160).
- `return_signs`: mean over L = 21, 63, 126, 252 of 1{return over L above the T-bill return over L}. `average_200`: 1{P > mean of last 200 closes}.
- `inverse_vol`: w_i = s_i x (1/`sd_63`,i) / sum over all available industries of (1/`sd_63`). `equal`: w_i = s_i / N. N = available industries (260 returns). The rest is cash. No leverage.
- Orders: industry i triggers when its state changes or |target - drifted weight| > 0.2 x target. A day with a trigger writes a row: triggered industries at target, all others at their self-computed drifted weight; if the row sums to more than 1, scale it to 1.
- EMA with `adjust=False`. No channel state before n and m closes exist. Cash and the T-bill hurdle: French daily `rf` of the ff3 table in all French runs (DTB3 starts only in 1954); market = `mkt_rf + rf` of the same table. Country set: US T-bill.
- Benchmarks: B1 s = 1. B2 every industry gets the state of the same rule run on the market (`mkt_rf + rf`). Both reported next to each other.

**Replication, exact.** Countries as the "industries": ^GDAXI, ^FTSE, ^FCHI, ^IBEX, FTSEMIB.MI, ^AEX, ^BFX, ^ATX, ^SSMI, ^N225, ^HSI, 000001.SS, ^AXJO, ^GSPTSE, ^BVSP, ^MXX, ^KS11, ^TWII, ^BSESN, ^STI, ^JKSE, ^KLSE, ^TA125.TA, XU100.IS (one per country, first date before 2000, chosen by date only), returns in local currency, N = countries with 260 returns, each on SPY sessions with the last known close. Price indices lack dividends,
which flatters a timed rule against holding: add 0.025/252 to every daily return of the price indices (not ^GDAXI and ^BVSP, which are total return) before chaining, state it. B2 there = state of the equal-weight country basket.
**Tradable check after a pass** (separate registration): XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, IYR, KBE, KRE, KIE, XBI, XHB, XME, XOP, XRT, ITA, IYT, IBB, SOXX, GDX, IGV, IHI, OIH, each from its 260th return and with a 63-day median dollar volume of 5M USD.
**Correlation prior.** SPY 0.5 to 0.65, `xa_trend` 0.6, stock momentum 0.3.
**Costs.** Turnover 5 to 15 a year (guess): 0.3 to 0.8% a year.

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
