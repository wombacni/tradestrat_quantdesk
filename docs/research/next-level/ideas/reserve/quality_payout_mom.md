---
id: quality_payout_mom
title: Profitability, net payout and momentum among large stocks, long only
team: 1C proposal
published_evidence:
  - "Ball, Gerakos, Linnainmaa, Nikolaev 2016, Accruals, cash flows, and operating profitability, JFE 121"
  - "Pontiff, Woodgate 2008, Share issuance and cross-sectional returns, JF"
  - "Blitz, van Vliet 2018, The conservative formula, JPM 44(7)"
role: diversifier
universe: 500 to 1,000 largest US stocks
dataset: "stage 1: ext/jkp portfolios__usa_all_factors_monthly_vw_cap; stage 2: SEC company facts plus data/store"
dev_start: 2006-01-31
dev_end: 2018-12-31
locked_start: 2019-01-31
locked_end: 2025-12-31
replication:
  - name: big_stocks_outside_us
    dataset: "ext/french 25 or 6 size x operating profitability and size x momentum portfolios, developed ex US regions, if on file; otherwise ext/jkp country factors cop_at, eqnpo_12m, ret_12_1"
    start: 2006-01-31
    end: 2025-12-31
    reason: never used in this project
benchmark: capped value-weighted US market of the same source
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {blend: [profit, profit_payout, profit_payout_mom], horizon: [monthly, quarterly]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: equal weight of the top tercile portfolios, long only, measured against the market
falsified_if:
  - stage 1 active return of the grid average below 1% a year or t below 1.5 in 2006-2018
  - long-short factors outside the US with a pooled t below 1.5
mix: {rule: trailing inverse volatility with SPY}
---
> Reserve since 22 Dec: replaced by the broader `shortlist/eq_composite.md`, of which it is a three-signal special case. Do not run both.

# quality_payout_mom: slow fundamentals composite

**Prior: 0.30 that a net active return exists in large caps; active Sharpe 0.08 to 0.10.** Rank 10. **Conditional proposal: stage 1 costs an hour on published portfolios; stage 2 (weeks of SEC data work) only if stage 1 passes.**

**Mechanism.** Investors underprice boring profitable firms, and managers issue shares when they are dear and buy when cheap. Payers: buyers of growth stories.

**Evidence.**
- From 2006, largest 90% of market value, monthly: cash-based profitability 0.66% long-short, 0.40% long side minus market; net external financing 0.48 and 0.15; mean of all 170 signals 0.08 and -0.04, median t 0.45.
  **After the authors' correction for luck every long side is zero** [F, Table 2, https://arxiv.org/pdf/2607.06502].
- Conservative formula, 40 stocks: 11.4% against 7.2% in 2000-2022, Sharpe 0.78 against 0.43, but the lead was made in 2000-2002: 2003-2022 10.5% against 10.0%, 2017-2022 11.1% against 11.3% a year
  [F, Tables 3 and 4; compounding by the lead, https://www.theglobeandmail.com/files/editorial/Investing/Formula-investing-paper.pdf].
- Buyback returns fell strongly after 2002 (Fu, Huang 2016 [A]). Quality and shareholder-yield ETFs did not beat the index over ten years [S].

**Exact rule, stage 1.** Monthly excess returns of tercile portfolios of the JKP file (`usa`): `cop_at`, `eqnpo_12m`, `ret_12_1`, the tercile the paper would buy (check the sign in `factor_details.xlsx`; portfolios are not signed). `profit` = first; `profit_payout` = mean of the first two;
`profit_payout_mom` = mean of three. Active return = blend minus `usa_mkt_monthly_vw_cap`. Costs: assumed one-way turnover 100% a year (30% for profitability and payout, 300% for momentum) times 10 bp. `quarterly`: the blend is reset to equal
weights every third month instead of monthly. These terciles include small stocks: an upper bound for our universe.
**Stage 2** needs its own pre-registration (point-in-time SEC values by acceptance time, share counts, delistings). Survivorship is severe with today's price store and would flatter it.
**Correlation prior.** SPY 0.9 long only; active part: momentum 0.3, reversal 0.
**Power.** Active Sharpe 0.1 is invisible in any sample we can get. Pass or fail will be decided by effect size and the non-US set.
