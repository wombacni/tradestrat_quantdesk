---
id: xa_trend
title: Trend ensemble on 31 asset-class ETFs, long or cash
team: 1C proposal
published_evidence:
  - "Moskowitz, Ooi, Pedersen 2012, Time series momentum, JFE 104"
  - "Hurst, Ooi, Pedersen 2017, A century of evidence on trend-following investing, JPM 44(1), https://fairmodel.econ.yale.edu/ec439/hurst.pdf"
  - "Levine, Pedersen 2016, Which trend is your friend?, FAJ 72(3)"
role: diversifier
universe: [SPY, IWM, QQQ, EFA, EEM, EWJ, EWG, EWU, EWZ, VNQ, IEI, IEF, TLT, TIP, LQD, HYG, EMB, GLD, SLV, DBC, DBB, DBA, DBE, USO, UNG, UUP, FXE, FXY, FXB, FXA, FXF]
dataset: ext/etf_daily
dev_start: 2008-01-02
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-18
replication:
  - name: futures_before_etfs
    dataset: ext/futures_proxies carver_multiple, 19 markets listed in the text
    start: 1984-07-02
    end: 2006-12-29
    reason: contract-level futures were never loaded in this project; the period ends before the ETF sample starts
  - name: futures_many_markets
    dataset: ext/futures_proxies carver_multiple, 46 markets listed in the text
    start: 2008-01-02
    end: 2024-03-28
    reason: never loaded in this project
benchmark: the same weights with the trend signal always on (static risk-balanced mix)
factors: []
headline: grid_average
grid: {rule: [return_sign, moving_average, breakout], speed: [fast, slow], universe: [broad31, core12]}
costs: {bps: {SPY: 2, IWM: 2, QQQ: 2, TLT: 2, GLD: 2, EFA: 5, EEM: 5, EWJ: 5, EWG: 5, EWU: 5, EWZ: 5, VNQ: 5, IEI: 5, IEF: 5, TIP: 5, LQD: 5, HYG: 5, EMB: 5, SLV: 5, DBC: 5, DBB: 5, DBA: 5, DBE: 5, USO: 5, UNG: 5, UUP: 5, FXE: 5, FXY: 5, FXB: 5, FXA: 5, FXF: 5}, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: risk-balanced over four asset classes, gross at most 1, unused weight in T-bills
falsified_if:
  - excess Sharpe not above that of the static mix in the futures sets, equal average of the two differences
  - no positive paired improvement of the SPY and T-bill mix in development and in the first futures set
  - fewer than 9 of 12 cells positive net
mix: {rule: inverse_vol}
---
# xa_trend: broad cross-asset trend

**Prior: 0.55 that it beats the static mix of the same assets over the long run (gain +0.05 Sharpe, -0.15 to +0.25); net Sharpe 0.40 (0.15 to 0.65); smaller drawdowns 0.8.** Rank 2. A diversifier, not alpha.

**Mechanism.** Slow reaction and herding by investors, and trading by central banks and hedgers who do not seek profit. A long-or-cash book mostly removes exposure in long declines of one asset class.

**Evidence.**
- 67 futures markets, long and short, 1880-2016: Sharpe 0.76 after costs and 2/20 fees, 0.61 in the 2000s, 0.41 in 2010-2016, correlation to US equities -0.01 [F, Exhibit 1]. 20% of it added to 60/40: Sharpe 0.39 to 0.55, drawdown -62% to -50% [F, Exhibit 7].
  The authors sell such funds.
- 11 ETFs, 2007-04 to 2026-10, net 5 bp, long only, blend of 3, 6 and 12 months: Sharpe 0.58, drawdown -20%. Equal weight 0.46 and -32% (difference p = 0.48), **60/40 0.61**, SPY 0.53 [F, https://github.com/fxhhfx/tsmom-etf-paper, preprint by one author].
- Speeds between 2 and 10 months give nearly the same result; moving averages and return signs are the same information in other weights [f, Lemperiere et al. 2014, https://arxiv.org/abs/1404.3274; Levine, Pedersen]. So average them, do not choose.
- More markets help up to about 20, then little [f]. The core12 cells answer that question here.
- Against: weak predictability asset by asset (Huang et al. 2020, JFE [A]); part of the effect is volatility scaling (Kim, Tse, Wald 2016 [A]); trend funds were flat for years after 2010 and lost heavily to April 2025 [S].

**Not blind.** A public result for a similar universe through October 2026 was read.

**Exact rule.**
- Fill days: sessions 1, 6, 11, 16 of each month, one tranche (a quarter of the target) each, data through F-1; book target = mean of the four latest tranche targets. The first fill day with 8 available ETFs sets all four.
- Available: at least 253 returns through F-1. core12 = SPY, EFA, EEM, VNQ, IEF, TLT, TIP, LQD, HYG, GLD, DBC, UUP.
- State s of an ETF for a lookback L, on total-return prices P at F-1:
  - `return_sign`: 1 if P(F-1)/P(F-1-L) - 1 exceeds the compounded T-bill return over the same L sessions, else 0;
  - `moving_average`: 1 if P(F-1) > mean of the last L closes, else 0;
  - `breakout`: becomes 1 on a day whose close is the highest of the last L, becomes 0 on a day whose close is the lowest of the last L/2 (rounded down), otherwise unchanged; starts at 0; no change before L (or L/2) closes exist; run on every session.
- `fast`: s = mean of the states for L = 21 and 63. `slow`: mean for L = 126 and 252.
- Classes: equity (SPY to VNQ), rates and credit (IEI to EMB), commodities (GLD to UNG), currencies (UUP to FXF). Inside a class b_i = (1/v_i)/sum(1/v), v = square root of the exponentially weighted mean of squared daily returns, centre of mass 60 days, `adjust=True`.
  Class basket = always-long b-weighted daily return with today's b; class budget B_c proportional to 1/`sd_252` of that basket, budgets sum to 1. Target w_i = B_c * b_i * s_i. The rest is cash.
- Benchmark: s = 1 everywhere, same dates and costs, per universe, then averaged. A Sharpe ratio does not depend on scale, so no volatility matching is needed.

**Replication, exact.** Same code on futures (T-bill not subtracted in `return_sign`), long or flat, only the 6 cells of rule x speed.
Set 1 (start when 8 markets are available): equity SP500, FTSE100, HANG; bond US10, US20, GILT, CAD10; metal GOLD, SILVER, COPPER; energy CRUDE_W, GAS_US; agriculture CORN, SOYBEAN, WHEAT, SUGAR11, LIVECOW; currency JPY, GBP.
Set 2: DAX, FTSE100, HANG, IBEX, SGX; BUND, GILT, JGB, CAD10, CH10; SILVER, COPPER, PLAT, PALLAD; CRUDE_W, GAS_US, HEATOIL, GASOILINE, BRENT_W; CORN, WHEAT, SOYBEAN, SOYMEAL, SOYOIL, SUGAR11, COCOA, COTTON2, LIVECOW, LEANHOG, FEEDCOW, OATIES, RICE, OJ, CANOLA; AUD, CAD, CHF, EUR, GBP, JPY,
MXP, ZAR, NZD, NOK, SEK, DX (a name that is not in the file is dropped and listed). Four classes in both sets as in the ETF rule: equity; bonds; commodities = all metals, energy and agriculture; currencies. Budgets as above. Set 1 overlaps published trend samples: new for this project, not for the literature.

**Reported extra, registered, never headline:** long-short version; 60/40 and SPY/T-bill as further benchmarks.
**Correlation prior.** SPY 0.3 to 0.6, stock momentum 0.3, index reversal 0.
**Power.** The standard error of the Sharpe difference is about 0.12 to 0.2. A true gain of 0.05 to 0.1 stays invisible. "Not significant" is the expected outcome and no proof of zero.
**Implementation.** Up to 31 positions, whole shares; four trade days a month; turnover 3 to 8 a year (guess). Volatility will be low (about 4 to 6%, guess) because nothing is levered. DBE, DBB, FXB and FXF trade little: check fills.

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
