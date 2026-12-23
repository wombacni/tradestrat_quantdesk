---
id: turning_point_lev
title: Turning-point leverage on the index
team: lead, on the owner's request of 23 Dec 2026 (high-beta proposal P1)
published_evidence:
  - "Goulding, Harvey, Mazzoleni 2023, Momentum turning points, Journal of Financial Economics 149(3), 378-406. Definitions read in the working-paper version of 11 Dec 2020 (with A. Garg): https://benny.aeaweb.org/conference/2021/preliminary/paper/492Ds6fk, sections 1 and 2.1, appendix A; state figures as read by the panel's academic"
  - "Gayed, Bilello 2016, Leverage for the Long Run, https://cmtassociation.org/wp-content/uploads/2025/08/2016-gayed-bilello.pdf (source of the 200-day comparison rule)"
role: alpha
universe: SPY (headline) and QQQ (the same four cells, shown beside it), each alone against T-bills
dataset: "ext/etf_daily: SPY and QQQ, total return (adj_close)"
dev_start: 1994-02-01
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-18
replication:
  - name: us_market_1927_1968
    dataset: "ext/french f-f_research_data_factors_daily: Mkt-RF plus RF, cash RF"
    start: 1926-07-01
    end: 1968-12-31
    evaluate_from: 1927-06-01
    reason: no test of the desk loaded the daily market return before 1946; ind_trend used 1946 to 1968 only as the signal of a benchmark held at 1 times or less. Before the paper's main sample (1969 to 2018), inside its long sample from 1927
  - name: nasdaq_composite_1972_1999
    dataset: "ext/index_daily: ^IXIC, price index"
    start: 1971-02-05
    end: 1999-03-09
    evaluate_from: 1972-03-01
    reason: no test of the desk read an index before 1995; ends the day before QQQ's first price
  - name: nasdaq_100_1986_1999
    dataset: "ext/index_daily: ^NDX, price index"
    start: 1985-10-01
    end: 1999-03-09
    evaluate_from: 1986-10-01
    reason: as the Composite; overlaps it in time and is not independent of it
  - name: non_us_before_1995
    dataset: "ext/index_daily: ^N225, ^GSPTSE, ^FTSE, ^AORD, ^HSI, ^GDAXI, ^STI, local currency, US T-bill as cash"
    start: 1965-01-05
    end: 1994-12-30
    evaluate_from: 1966-02-01
    reason: ind_trend read the country indices from 1995 only; the years before were loaded by nobody
benchmark: SPY
factors: [mkt_rf]
headline: grid_average
grid: {form: [published, floor], scale: [1.0, 0.5]}
costs: {bps: 2, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "exposure to the one index = 1 + scale x (x - 1); x = 2 after a Bull month end, 1 after Correction and Rebound, and after Bear 0 (published) or 1 (floor). So 2/1/1/0 and 2/1/1/1 at scale 1.0, 1.5/1/1/0.5 and 1.5/1/1/1 at scale 0.5. The rest in T-bills; a debit pays T-bill plus 2.5% a year"
max_tier: B
side_reads:
  - name: us_market_1969_1992
    dataset: "ext/french f-f_research_data_factors_daily: Mkt-RF plus RF, 1969 to 1992"
    start: 1969-01-02
    end: 1992-12-31
    ppy: 252
    lag: 1
falsified_if:
  - "loss claim, falsified when neither of these holds on the ten replication series: (a) the four-cell average has a smaller mean of the worst 5% of months and a smaller largest drawdown than constant leverage at the same average exposure in at least six of the ten series and in the US market before 1969; (b) the sign test has a one-sided binomial p of 0.05 or less. If only one holds, the loss claim is reported as undecided"
  - "sign test, defined: on the 1-times path of a series an episode runs from a running high to the lowest close before that high is regained (or the period ends) and counts at a loss of 20% or more. The rule wins an episode if the four-cell average loses less from that high to that low than constant leverage at the same average exposure. Episodes of different replication series that overlap in time form one cluster, which votes by majority (a tie counts against the rule). The test is over the clusters"
  - "growth: compound growth of the four-cell average minus that of constant leverage at the same average exposure, after financing, has a 95% interval wholly below zero on SPY in development or on the US market before 1969. Then the rule is insurance at a stated price, not a strategy"
---
# turning_point_lev: more of the index after calm rising months, less after falling ones

**Why this test.** Proposal P1 of the high-beta line (`docs/research/lines/high_beta/PROPOSAL.md`, section 5): a
published rule for when to hold more than 1 times the index. Closest entries: `ind_trend` (return signs, never
above 1 times), `idea_w2_05` (volatility-managed market, not repeated), `x_core_leverage_drawdown`. New: exposure
above 1, two signs, a comparison at equal exposure.

**Prior.** 0.60 that the loss readings hold on the replication sets, 0.35 that the sign test passes, 0.80 that the
growth difference stays undecided. Net Sharpe of the headline about 0.5, near the index.

**Mechanism.** Published, US market 1969 to 2018: months after two nonnegative signals were the calmest (volatility
11.3% against 17% to 21%) with no lower return. Leverage in calm months costs less variance. That it also earns
more is a timing claim.

**Exact rule.** One instrument, on its own sessions. e(d) = daily total return minus daily T-bill return (the paper
signs excess returns; T-bill from DTB3, in the French set its RF). At the last close t of each calendar month: S12
= sum of e over the 252 sessions ending at t, S1 = over the 21 sessions ending at t. Bull: both at least 0.
Correction: S12 at least 0, S1 below. Rebound: the reverse. Bear: both below 0. Target exposure as under `sizing`.
Every month end writes a row, filled at the next session's close (lag 1; the paper holds from the month-end close);
exposure drifts in between. First decision: the first month end with 252 returns; every row of an instrument opens
at that first fill (SPY 1 Feb 1994, QQQ 3 Apr 2000). 2 basis points a side, also doubled. Headline: the average of
the four SPY cells. QQQ's four cells are robustness rows against QQQ, not averaged in (correlated funds, different
years). Only the scale 0.5 cells fit the agreed account limits.

**Comparisons, registered rows, per fund and period.**
1. The index at 1 times.
2. Constant leverage: the same monthly fills at k, the cell's mean start-of-day exposure.
3. The same at b, the slope of the cell's daily excess return on the index's. k and b are measured per fund and
   cell in development, rounded to 0.01 and frozen for the locked period; the mismatch there is reported.
4. The 200-day rule: at month end 2 (scale 0.5: 1.5) if the level is above the mean of its last 200 closes, else 1.
5. Each cell at T-bill plus 1.0% (roughly what a UCITS fund with twice the daily move embeds): the base path
   plus 1.5%/252 a day on the debit. A cost scenario, no evidence.

**Readings.** The protocol's statistics on the headline. Against comparison 2: worst day, worst calendar month,
mean of the worst 5% of months, largest drawdown. Index volatility and mean by state. Regression beta, average
exposure, state changes a year. Compound growth difference, split into mean and variance drag, with paired
block-bootstrap intervals. The sign test of the front matter; fund episodes are listed, not tested.

**Replication, exact** (one read each; same rule, costs and financing; k measured within each series; no b rows).
The four sets of the front matter, ten series. Non-US: one index per country, its earliest, with at least 1,500
closes before 1995, each from its own first fill. The US market 1969 to 1992 is a side read (inside the paper's
sample). Not used: the Shiller series from 1871: monthly averages of daily closes, serially correlated by
construction.

**Data granularity.** Decided on daily closes with dividends and the daily T-bill (the paper needs month-end values
only). Filled by a close order on the month's first session, placed before 15:50 New York time from a signal known
since the previous close. The store holds this for every fund day; no open, high, low or intraday price is used.
Coarser than a real account: index sets are closing levels nobody could buy; the worst day is close to close; no
forced sale between resets, although a margin account at 2 times is called after a fall of about 29% within a month
(30% maintenance), which flatters the 2-times rows.

**Data warnings.** Not blind: development is the published sample and the desk has read the US years to 2026. Price
indices (all but ^GDAXI) lack dividends: levels understated in proportion to exposure, fewer positive signs, paired
differences hardly moved. US T-bill as non-US cash is an approximation. Before mid-1952 US stocks traded six days a
week: 252 sessions are about ten months, the spread about 2.9% a year. Not in the test: German tax on each exit,
fund fees.

**Power.** Growth: 30 to 41 years at the published size, 125 to 160 at half (panel arithmetic); SPY development has
25, the US set 42. "Undecided" is a registered outcome. Sign test: 12 clusters need 10 wins (power 0.56 if the rule
truly wins four episodes in five), 20 need 15 (0.80).

**Trials.** At most 200 registry rows: 19 per fund and period, 11 per replication or side series.

**If the first run disappoints.** One change per version, this one as parent: calendar-month lookbacks as
published; a weekly decision; the paper's state-dependent blend; the 2-times fund's daily path as instrument.
