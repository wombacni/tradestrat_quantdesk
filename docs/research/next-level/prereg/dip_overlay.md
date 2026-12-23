---
id: dip_overlay
title: Index held always, extra exposure on the days the reversal rule signals
team: "lead, on the owner's request of 23 Dec 2026; second version under amendment A13, parent meanrev_etf_opt_1540"
published_evidence:
  - "Baltussen, van Bekkum, Da 2019, Indexing and stock market serial dependence around the world, JFE 132, https://academicweb.nd.edu/~zda/Indexing.pdf"
  - "Baltussen, Da, Lammers, Martens 2021, Hedging demand and market intraday momentum, JFE 142, https://www3.nd.edu/~zda/intramom.pdf"
  - "Nagel 2012, Evaporating liquidity, RFS 25(7), https://www.nber.org/papers/w17653"
  - "Pagonidis 2014, The IBS effect, NAAIM, https://www.naaim.org/wp-content/uploads/2014/04/00V_Alexander_Pagonidis_The-IBS-Effect-Mean-Reversion-in-Equity-ETFs-1.pdf"
role: alpha
universe: [QQQ, SPY]
dataset: "data/store: 1-minute bars of SPY and QQQ (signal) and their daily adjusted closes (returns)"
dev_start: 2016-01-04
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication:
  - name: funds_next_day_1999_2015
    dataset: "ext/etf_daily: SPY and QQQ daily bars, next-day form"
    start: 1999-03-10
    end: 2015-12-31
    reason: "not unused: the reversal signal was read on these funds one day late from 2000 (meanrev_etf_opt, review team C), but never as extra exposure on a held index and never against constant leverage"
    lag: 1
  - name: indices_before_the_funds
    dataset: "ext/index_daily: ^GSPC and ^NDX price indices, daily bars, next-day form"
    start: 1972-01-03
    end: 1999-03-09
    reason: no reversal rule was run on index bars before 1999 in this project (the placebo planned for index_reversal_live was dropped, CLARIFICATIONS C6.12)
    lag: 1
benchmark: QQQ
factors: [QQQ, SPY]
headline: grid_average
grid: {overlay: [0.25, 0.5]}
costs: {bps: 2, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: QQQ at 100% of the account always; on top `overlay` of the account in each of SPY and QQQ whose reversal state is on, the extra at most 50%, so 1.0 to 1.5 times at the order
lag: 0
execution: intraday_1540
max_tier: B
conditions: [criteria_2_5_7_hold_on_the_difference_to_constant_leverage]
falsified_if:
  - the grid-average net return is not above that of constant leverage on QQQ at the same average exposure (mean daily difference not positive) in development against the exposure frozen there, or in the locked period against the frozen exposure or that period's own
  - over all sessions of both periods outside the calendar years 2020 and 2022 the difference to constant leverage at the frozen exposure is not positive (then the gain is the events of two years)
  - in the fund set of 1999 to 2015 the next-day form does not earn more than constant leverage at its own average exposure (then the idea rests on the 15:40 fill and on eleven years of data)
---
# dip_overlay: the index always, more of it after a weak afternoon

**Why this test.** The desk's best single rule, `meanrev_etf_opt_1540`, has a Sharpe of 0.80 but earned 3 to 4 points
a year, because the account sat in T-bills four days in five (`hunt_second_versions.md`, V1). One change under A13:
its positions are laid over a holding of QQQ instead of over T-bills; signal and settings are unchanged. The payer is
whoever must sell into a weak close: option hedgers, leveraged funds, index products (sources as read for the parent
and the hunt note, not reopened). Closest entries: the parent, `index_reversal_live`,
`x_reversal_alpha_ex_2020_2022`, `x_reversal_fill_timing`, `line_high_beta`; none compared exposure timed by the
signal with the same exposure held constantly.

**Prior.** The 15:40 result is largely implied by the parent's record (the book is QQQ plus the parent's positions
minus financing): 0.75 that it beats constant leverage in both periods, 0.30 that the gain survives without 2020 and
2022 (review: alpha 0.06% a year without them), 0.35 for the next-day form in 1999 to 2015, 0.05 for Tier B.

**Exact rule, 15:40 form (headline).**
- Each session t, for SPY and for QQQ, from the 1-minute bars complete at the cutoff (20 minutes before the scheduled
  close: 15:40 New York, 12:40 on early closes): H and L are the session's highest high and lowest low so far, P the
  close of the last bar. IBS = (P - L) / (H - L).
- State per fund: on if IBS < 0.15, off if IBS > 0.5, otherwise unchanged (also if H = L). Off at the start, and off
  on a day whose last bar before the cutoff starts more than 2 minutes before it (the parent's rule).
- Book: QQQ 100%, plus `overlay` (0.25 or 0.50) of the account in each fund whose state is on; with 0.50 and both on,
  25% each.
- Orders: on the first session and whenever a state changes, the whole book is set to target by market-on-close
  orders, filled at the official close of t. In between weights drift (1.5 times becomes 1.54 after a 5% fall).
- 2 basis points a side, also doubled; exposure above 1 pays the T-bill rate plus 2.5%. Headline: the cells' average.

**Next-day form (long-history check, not the headline).** The same states from the official daily high, low and close
of t-1; orders filled at the close of t (lag 1).

**Data granularity.**
- *Decided.* The 15:40 form needs each fund's high, low and last price at 15:40: 1-minute bars, in the store for SPY
  and QQQ from 4 Jan 2016 to 11 Dec 2026 only. The next-day form needs daily high, low and close: funds from 10 March
  1999 (QQQ's first bar), indices with real highs and lows from 1972 (S&P 500) and October 1985 (Nasdaq-100). The
  series added today under `ext/long_history` are monthly and cannot serve.
- *Filled.* Both forms: a close order placed by 15:50; the official close stands in for the auction (team C: 1.2 and
  1.7 bp from the last minute bar, no bias on entry days).
- *Where the data is coarser.* Before 2016 there is no 15:40 price. The 15:40 form is not run there and not imitated
  by a fill at the signal's own close, which manufactures an edge (lesson 1). The long history tests only the weaker
  form (parent: 0.41 against 0.80 in development), so it is biased against the overlay by an unknown amount: a gain
  there is strong evidence, a loss leaves the 15:40 form resting on eleven years.
- Bars are trades on all exchanges; the paper job reads the IEX feed at 15:38 (0.60 against 0.80 at 15:40), so the
  tested minute may flatter. Index highs and lows are not traded prices: direction unknown.

**Periods.** The parent's, not the default split at 2019: its settings were chosen with data to 2021. Not blind: its
locked years have been read four times.

**Comparisons, each a registered row, per cell and for the average.**
1. QQQ.
2. Constant leverage: QQQ set to L at every close, same costs and financing. L = the cell's mean start-of-day
   exposure in development, frozen there (decisive); in the locked period also that period's own mean; the cell's
   beta on QQQ in development; 1.5 (shown).
3. The parent (25% a fund while on, T-bills otherwise) and the same at 50% (25% each when both are on): the
   overlay's extra exposure alone. Invested one day in four, the parent cannot reach the overlay's total exposure of
   about 1.09 under the cap; row 2 matches the total.
4. The next-day form on the same days.
5. 1,000 random placements of each fund's on-runs (same number and lengths, per period, fixed seed): the overlay's
   rank by compound return.

**Readings.** Compound return and excess Sharpe with paired bootstrap differences to rows 1 and 2; alpha against QQQ;
each fund's mean return on days the overlay holds it against other days; share of days with the overlay on; largest
loss and worst day beside rows 1 and 2; all of it without 2020 and 2022. For the tier, criteria 2, 5 and 7 are read
on the daily difference to constant leverage at the frozen exposure (the registered condition): on the book's own
return QQQ's premium alone would pass them.

**Replication, exact** (next-day form, both cells, one read each). Statistic: Newey-West t of the mean daily
difference between the cells' average and the average of their constant-leverage twins, each at its cell's mean
exposure in the set (per segment in the index set).
- `funds_next_day_1999_2015`: signals from unadjusted bars, returns from adjusted closes. Decides falsifier 3; not
  unused, so it does not count for criterion 6.
- `indices_before_the_funds`, unused: two segments, each started afresh, differences joined. 3 Jan 1972 to 30 Sep
  1985: core ^GSPC, overlay in ^GSPC on its own state. 1 Oct 1985 to 9 March 1999: core ^NDX, overlay in ^GSPC and
  ^NDX. Not buyable, no dividends (slightly against the overlay in the second segment), 2 bp assumed. Index returns
  were positively autocorrelated before about 1999 (Baltussen et al.): no gain is expected, and one would mean the
  rule measures something older than its mechanism.

**Data warnings.** The parent's signal lost on DAX minute bars (-0.27): not re-read, and it counts against the idea.
Ten days carried the parent; the book is at 1.5 times exactly after falls. Xetra is closed at 15:40 New York: live
this needs a US-listed fund.

**Power.** Tracking error against constant leverage about 4% to 5% a year (from the parent's volatility and R squared);
the record's alpha less financing, 1 to 3 points, is an information ratio of 0.3 to 0.6: 22 to 87 years for 80%
power, and eleven years detect 0.85. The sample cannot decide the return claim. It can decide the falsifiers' signs,
the dependence on two years and the size of the losses.

**Trials.** Two cells, two forms, the comparison rows, two replication sets: at most 100 registry rows. Deflated
Sharpe on the line's trials (the parent's 72 plus these).

**If the first run disappoints.** One change per version, each pre-registered with this one as parent: the 24-fund
next-open rule (hunt V3) as the overlay, for more signal days; no extra exposure after a strong close; SPY and QQQ
half each as the core.
