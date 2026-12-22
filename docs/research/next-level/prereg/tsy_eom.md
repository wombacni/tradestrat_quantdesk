---
id: tsy_eom
title: Long Treasury duration over the last sessions of each month
team: 1C proposal
published_evidence:
  - "Hartley, Schwarz 2019, Predictable End-of-Month Treasury Returns, Wharton working paper, https://www.kristaschwarz.com/EOM.pdf"
  - "Soebhag, Verwijmeren, Martinetti 2026, Buying Duration, SSRN 7601879 (secondary summary only)"
role: diversifier
universe: [IEF, TLT]
dataset: ext/etf_daily
dev_start: 2002-08-01
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-18
replication:
  - name: non_us_bond_futures
    dataset: "ext/futures_proxies carver_multiple: GILT, CAD10, JGB, CH10"
    start: 1984-04-02
    end: 2024-03-28
    reason: never loaded in this project; a preprint of 2026 plots month-end patterns for gilts, Canada and Japan, so only the frozen rule is new
  - name: us_note_futures_before_the_paper
    dataset: "ext/futures_proxies carver_multiple: US10, US20"
    start: 1979-07-02
    end: 1989-12-29
    reason: before the sample of the paper (1990 to 2018) and never loaded in this project
benchmark: IEF held at the same average exposure
factors: []
headline: grid_average
grid: {k: [2, 3, 4, 5], etf: [IEF, TLT]}
costs: {bps: {IEF: 5, TLT: 2}, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: IEF cells 1.00 of NAV, TLT cells 0.50 of NAV during the window, zero otherwise
falsified_if:
  - mean monthly window return, pooled over the markets of the first set, has a t below 1.5 or the wrong sign
  - locked-period mean window return in excess of the T-bill is zero or negative net of costs
  - per ETF, the mean daily return in the window (average over k) is not above the mean of the other sessions
mix: {rule: inverse_vol}
---
# tsy_eom: month-end Treasury window

**Prior: 0.65 that the effect is real and net positive; net Sharpe 0.40 (0.1 to 0.7).** Rank 1.

**Mechanism.** Bond indices add new long bonds and drop short ones at the month-end pricing. Index funds and benchmarked insurers buy
that duration on the last days, whatever the price, to avoid tracking error. They pay a small concession and accept it. The paper shows
insurers' net purchases concentrated on that date and in the bonds that enter the index [F, section 5 as summarised in the introduction].

**Evidence.**
- 10-year zero coupon, last 3 days: +0.25% a month, standard error 0.05; all other days together 0.07 (0.13), 1990-2018 [F, Table 1].
  Annualised Sharpe 0.88 (2-year 1.10, 5-year 1.04) for t = 3, 0.75 to 0.87 for t = 2, 4, 5 at 10 years; other days 0.09 to 0.19 [F, Table 3].
  Positive in every five-year window; no structural break found [F, Table 4 and text]. Before trading costs; the authors put the
  bond spread at 2 to 3 bp and say costs barely matter at 10 years [F].
- After publication: personal repository, IEF, last 3 sessions, 2 bp a side, 2019-01 to 2026-11: net Sharpe 0.73 (0.10 to 1.36), 0.53 at
  double cost, 2026 -0.60, against -0.23 for holding IEF [D, page read by the lead:
  https://bichengwang.github.io/quant-research/research/new-strategies/]. At 5 bp a side about 0.45 (worker's arithmetic).
- US and German futures 2003-2024: the last trading day alone carries 47% of the average monthly return, and the peak moved when the US index
  snapshot time moved in 2021 [S]. Best support for the mechanism.
- Outside the US: a 2026 preprint (https://arxiv.org/abs/2611.15657 [f], not reviewed) plots futures by day of month: a rise at month-end in Canada and gilts, **none in Japan**. The Canadian index is rebalanced daily and the gilt index adds bonds at
  issue, so the local mechanism is weaker there. The replication is therefore neither blind nor ideal; expect less than in the US.
- Against: no peer-reviewed version; 1962-2005 McConnell and Xu found a last-day effect (t 3.3) but no consistent turn-of-month pattern
  in bonds [f]; the size is small, about 1 to 2% a year unlevered; the trade is public.

**Not blind.** The 2019-2026 result for IEF is public and was read. The locked period is a check on arithmetic and costs, not a test.
The test is the replication set.

**Exact rule.** For each month m and cell (k, etf): buy at the close of session tau(m)-k, sell at the close of session tau(m). The position earns
exactly k daily returns, tau-k+1 to tau. Weight at entry 1.00 (IEF) or 0.50 (TLT; fixed from the ratio of durations, about 8 to 16, so that both
legs carry similar rate risk), no rebalancing inside the window. Otherwise T-bills. No signal data are needed, so there is no lag question. Never move the
window after seeing results; the T+1 change of 2024 is not used.

**Costs.** 24 sides a year per cell. Protocol base case: TLT 2 bp, IEF 5 bp ("other ETFs"). IEF quotes about one cent on about 95 USD, so 2 bp
is reported as a labelled sensitivity, never as the headline.

**Tests.** (1) Net grid average, Sharpe with interval. (2) Difference per session, window minus other sessions, same ETF, Newey-West on daily returns
with a window dummy. (3) The alpha of protocol criterion 3 is against IEF at a constant weight equal to the mean exposure of the grid average; SPY excess is reported next to it. (4) Paired improvement when mixed with SPY and with the current books. (5) Correlation with
`stockbond_flow`, whose calendar leg trades the same days: report both alone and together, count them as related trials.

**Replication, exact.** Futures returns of the same contract (already excess returns). k = 2, 3, 4, 5 averaged, one market = one series, each scaled
to 10% volatility (weight 0.10 / (`sd_252` x sqrt(252)) through tau-k-1, no cap), entering after 252 returns, a market-month with a gap above 5 calendar days in the window skipped, dates and `tau` of each market's own file. Series per month = equal average over
the markets available; statistic = its mean with Newey-West t. First data: GILT 1983-03, CAD10 1993-05, JGB and CH10 2001-12. German Bund, BTP, OAT
are reported apart, because a paper already covers Bund futures from 2003. The futures price is the last intraday sample of the day, not the settlement: state it.
Secondary, if team 1B can fetch it: Fed GSW zero-coupon curve 1961-1989 (https://www.federalreserve.gov/data/nominal-yield-curve.htm).

**Falsification.** See front matter. If only the US shows it, the claim falls back to Tier B at most.
**Correlation prior.** SPY about 0 to -0.1, momentum 0, index reversal 0.
**Power.** At a true Sharpe of 0.4 the 24 years of ETF data give a t of about 2; 80% power needs about 49 years. The replication markets are needed.
**Implementation.** Two orders a month. Whole shares: 100,000 USD buys about 1,050 IEF or 550 TLT. The capital is free on 80 to 90% of sessions and can serve another sleeve.

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
