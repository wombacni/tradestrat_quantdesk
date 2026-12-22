---
id: stockbond_flow
title: Trading ahead of 60/40 rebalancing flows, stocks against Treasuries
team: 1C proposal
published_evidence:
  - "Harvey, Mazzoleni, Melone 2025/2026, The Unintended Consequences of Rebalancing, NBER WP 33554, https://www.edhec.edu/sites/default/files/2026-03/Scientific%20paper.%20ssrn-5122748.pdf"
role: alpha
universe: [SPY, IEF, TLT]
dataset: ext/etf_daily
dev_start: 2002-08-01
dev_end: 2023-03-17
locked_start: 2023-03-20
locked_end: 2026-12-18
replication:
  - name: uk
    dataset: "ext/futures_proxies FTSE100 and GILT, own UK 60/40, notional 60/40 weights"
    start: 1985-06-03
    end: 2024-03-28
    reason: never loaded in this project, no published test with local signals was found
  - name: germany_and_japan
    dataset: "ext/futures_proxies DAX and BUND; TOPIX and JGB; own local 60/40"
    start: 2006-12-01
    end: 2024-03-28
    reason: these futures were never loaded in this project (DAX minute bars were used for another rule)
benchmark: none (long-short), alpha against SPY and IEF excess returns
factors: [SPY, IEF, rev5]
headline: grid_average
grid: {leg: [threshold, calendar, both], bond: [IEF, TLT]}
costs: {bps: {SPY: 2, TLT: 2, IEF: 5}, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: signal in the paper's units, stock position capped at 1.0 of NAV and bond position at 1.0
falsified_if:
  - pooled replication Sharpe at or below zero or t below 1.5
  - grid average net Sharpe at lag 1 has an interval that includes zero in development
  - alpha t below 2 against SPY, IEF and rev5 (a plain 5-day stock-against-bond reversal)
---
# stockbond_flow: stock and bond rebalancing pressure

**Prior: 0.75 that the price pressure existed in 1997-2023, 0.35 that a net lag-1 version earns money from now on; net Sharpe 0.15 (-0.2 to 0.6).** Rank 7. Expect a failure; it is worth
one cheap test because the payer is clear and the correlation to our books is low.

**Mechanism.** Pension and target-date funds hold fixed weights and trade by rule, after a drift or at month-end. After stocks beat bonds they must sell stocks and buy bonds. They pay because their mandate
says so.

**Evidence.**
- S&P 500 against 10-year note futures, 1997-09 to 2023-03: 10.2% a year, volatility 9.2%, Sharpe 1.11, skewness 5.2; "remains close to 1" after costs, without a table; 0.90 without 2008-09 to 2009-03 and March 2020
  [F, Table 6, page 39]. With VIX above its median 16.5% a year, below 3.9% [F].
- **No effect 1961-1997**: threshold coefficient -0.016 (0.058) against -0.37 (0.11) later [F, Table 4]. Fits the growth of rule-based funds, or a lucky sample.
- Personal repository, SPY and IEF, 2 bp a side, same-close fill: net 0.74 to 2023-03, **0.11 from 2023-03 to 2026-11 (-0.83 to 0.98)**; one session late -0.19 and 0.06 [D, page read by the lead]. That "late" test also moves the calendar
  window, which our lag 1 does not.
- Discussant Kent Daniel asks for a multiple-testing correction of the calendar window [f, https://kentdaniel.net/discuss/2025/HMM.pdf].

**Not blind.** The locked period's public result (about zero) was read. It cannot confirm anything.

**Exact rule** (paper, section 4 and appendix B, equations B.1 and B.2; as printed).
- R_s, R_b = daily total returns of SPY and the bond ETF. drift(w) = w(1+R_s) / (w(1+R_s) + (1-w)(1+R_b)).
- Threshold, for each d in {0, 0.1, ..., 2.5%}: start w = 0.6. On day t: Sig_d(t) = drift(w(t-1)) - 0.6. Then w(t) = 0.6 if |w(t-1) - 0.6| >= d, else drift(w(t-1)). Thr(t) = mean over the 26 values of d. (The printed formula lacks the
  absolute value; the text uses it. For d = 0 the signal is the one-day relative return.)
- Calendar: Cal(t) = drift(w(t-1)) - 0.6. Then w(t) = 0.6 if t-1 is the last session of a month, else drift(w(t-1)).
- **Fill at the close of F, data through F-1**, position earns the session F+1:
  - threshold leg A(F) = -Thr(F-1) / 0.015;
  - calendar leg B(F): if F is one of the last 5 sessions of the month (tau-4 to tau): sign(-Cal(F-1)); if F is the first session of the month: sign(Cal(F-4)), as in the paper and already older than F-1; otherwise 0.
    This is the decision-day reading of the paper (its weight at t earns t+1). The other reading (dates of the returns) is **not** run.
  - `threshold`: w = A; `calendar`: w = B; `both`: w = (A + B) / 2.
- A and B are first clipped to [-1, 1]. Recursions start with w = 0.6 on 2002-07-30, separately for each bond ETF. sign(0) = 0. Position: SPY = w, IEF = -w; or TLT = -0.5 w (duration ratio). Order both legs together when the target of SPY differs from its drifted weight by more than 0.05 or when the target is 0.
- Gross at most 2: allowed overnight in a margin account. A debit appears only when long exposure exceeds 1, so normally none.

**Benchmark and tests.** Net Sharpe, alpha against SPY and IEF excess returns, then adding rev5(t) = -sign(sum of SPY minus IEF returns over t-6 to t-2) x (R_SPY - R_IEF)(t), to see whether anything is left beyond short-term reversal. Year table and result
without 2008-09 to 2009-03 and 2020-03. Lag 0 may be shown as a labelled upper bound; no 15:40 test is possible, because the bond ETFs have no minute data.

**Replication, exact.** Local stock and local bond future, same formulas on dates common to both files, bond leg equal notional, three `leg` cells. Multiplier 0.10 / (sqrt(252) x `sd_252` of stock minus bond return). The set `germany_and_japan` is the equal average of the countries available (Japan from 2011-04, TOPIX starts in 2010-03).
**Mechanism placebo** (add it as a third replication entry if wanted): SP500 and US10 futures 1983-09 to 1997-08. The mechanism predicts **no** effect there. A profit in it means plain reversal, not rebalancing.

**Correlation prior.** SPY 0 to 0.1, index reversal 0.2 to 0.5, momentum about 0, `tsy_eom` positive at month-end.
**Costs.** Turnover may reach 30 to 80 a year: 1 to 3% a year. This is what will most likely kill it.

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
- The locked period has a known public result of about zero. It counts as failed if it is at or below zero; it can never count as support.
