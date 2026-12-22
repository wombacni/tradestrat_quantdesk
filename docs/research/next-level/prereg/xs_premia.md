---
id: xs_premia
title: Market-neutral value, momentum and yield across 40 country, sector, bond and commodity ETFs
team: 1C proposal
published_evidence:
  - "Asness, Moskowitz, Pedersen 2013, Value and momentum everywhere, JF 68, https://w4.stern.nyu.edu/facdir/lpederse/papers/ValMomEverywhere.pdf"
  - "Ilmanen, Israel, Lee, Moskowitz, Thapar 2021, How do factor premia vary over time?, JOIM 19(4), https://www.aqr.com/-/media/AQR/Documents/Journal-Articles/JOIM_How-Do-Factor-Premia-Vary-Over-Time.pdf"
  - "Baltussen, Swinkels, van Vliet 2021, Global factor premiums, JFE 142"
role: alpha
universe: [SPY, EWJ, EWG, EWU, EWQ, EWL, EWI, EWP, EWN, EWD, EWA, EWC, EWH, EWS, EWY, EWT, EWZ, EWW, EZA, XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, IEF, TLT, TIP, LQD, HYG, EMB, BWX, GLD, SLV, DBB, DBE, DBA]
dataset: ext/etf_daily
dev_start: 2009-01-02
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-18
replication:
  - name: futures
    dataset: "ext/futures_proxies carver_multiple: equity indices, bonds, commodities, currencies with real carry contracts"
    start: 1990-01-02
    end: 2024-03-28
    reason: contract-level futures were never loaded in this project
benchmark: none (market neutral), alpha against SPY
factors: [mkt_rf, smb, hml, mom]
headline: grid_average
grid: {momentum: [m12, blend], vol: [sd_63, sd_252], signals: [with_yield, without_yield]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: 0.5 of NAV long and 0.5 short, equal risk per bucket; the unspent 0.5 in T-bills, short proceeds earn nothing
falsified_if:
  - futures replication with a net Sharpe at or below zero or t below 1.5
  - development grid average with a negative net mean
---
# xs_premia: classic premia, forty ETFs, market neutral

**Prior: 0.35 that a net effect is left; net Sharpe 0.15 (-0.2 to 0.45); at half a unit a side only 0.5 to 1% a year.** Rank 9. The academic case is the strongest and broadest of all ideas, the ETF form the weakest: a test of whether breadth survives our instruments.

**Mechanism.** Slow reaction (momentum), over-reaction over years and compensation for holding what is unloved (value), payment for crash and liquidity risk (yield). Value and momentum are negatively correlated, which gives most of the benefit.

**Evidence.**
- All asset classes, 1926-2020, gross: Sharpe before, during and after the original samples: value 0.38, 1.00, 0.42; momentum 0.71, 1.04, 0.78; carry 0.72, 1.11, 0.73. **Country indices after publication: value 0.07, momentum 0.55, carry 0.16** [F, Table 2 of Ilmanen et al.].
- Value plus momentum across everything: 0.44 in 2003-2023 and **0.21 in 2011-2023** [F, McBride, Sarno, Yuan 2026, http://wp.lancs.ac.uk/fofi2026/files/2026/03/FoFI-2026-117-Brandon-McBride.pdf].
- Bank products on such premia: median Sharpe 1.20 in the backtest, 0.31 live [f, Suhonen et al. 2017]. AQR Style Premia fund: 0.54 since 2013, with -41% from 2018 to 2020 [f].
- Same-calendar-month seasonality is left out: it does not survive a one-month lag [f] and is weak since 1981.

**Gate, one registered read before anything else:** `VAL^AA` and `MOM^AA` of `value_and_momentum_everywhere_factors_monthly` (`ext/aqr`, private use), half each, 2013-01 to 2018-12 (later months stay unread). A gross Sharpe below 0.2: stop here, Tier C. (Purpose `robustness`; it is not the replication.)

**Exact rule.** Buckets: 19 countries (SPY to EZA), 9 sectors, 7 bond funds, 5 commodity funds, in the order above. An ETF joins with 253 returns, its value signal with 1,282. Fill days and tranches as in `xa_trend`; data through F-1. TR = total-return price, P = split-adjusted price without distributions.
- Momentum `m12`: TR(F-22)/TR(F-253) - 1. `blend`: mean of the ranks of the returns from F-64, F-127 and F-253 to F-22.
- Value (countries, sectors): minus (P(F-22)/P(F-1282) - 1).
- Yield (countries, sectors, bonds): cash distributions with ex-date in the 252 sessions through F-1, without capital gains, over P(F-1). `without_yield` drops it.
- In a bucket of n: q = 2 (rank - 1)/(n - 1) - 1 per signal; z = mean of the available q; u = (z - k)/s with s = `sd_63` or `sd_252` and k such that u sums to 0 in the bucket. Scale the buckets to equal expected volatility (252-day covariance), then the book to a sum of |w| = 1.
- Shorts pay 50 bp, short proceeds earn nothing: the engine's rule. Hard-to-borrow funds are a live risk.

**Replication, exact.** Buckets: equity SP500, DAX, FTSE100, HANG, IBEX, SGX; bonds US10, BUND, GILT, JGB, CAD10, CH10; commodities GOLD, SILVER, COPPER, PLAT, PALLAD, CRUDE_W, GAS_US, HEATOIL, GASOILINE, CORN, WHEAT, SOYBEAN, SUGAR11, COCOA, COTTON2, LIVECOW, LEANHOG; currencies AUD, CAD, CHF, EUR, GBP, JPY, MXP.
Signals by bucket as in the ETF rule: equity momentum, value, yield; bonds momentum and yield; commodities and currencies momentum only. Momentum and value on chained returns; yield = (carry/price - 1) x 12 / (month of the price contract minus month of the carry contract, in months), mean of the available values of the last
63 sessions, none = signal missing. A bucket needs 3 markets. Carry and value for commodities and currencies are a separate, registered extension.
1990-2012 lies inside published samples.
**Correlation prior.** SPY 0, stock momentum 0.2 to 0.4, reversal 0.
**Power.** 34 years of futures detect 0.48 at 80% (two-sided), the ETF sample 0.66: the prior is far below both.

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
- The gate read (AQR factors to 2018-12) comes first and is registered. Below 0.2 gross Sharpe the work stops.
