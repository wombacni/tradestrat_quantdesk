---
id: state_switch
title: Five Nasdaq-100 momentum names above the 200-day average, the 15:40 reversal rule below it
team: "wave 3, on the owner's choice of 23 Dec 2026; second version under amendment A13, parent mom_rot_ndx100 with its trend_200 filter"
published_evidence:
  - "Daniel, Moskowitz 2016, Momentum crashes, JFE 122, https://www.nber.org/papers/w20439"
  - "Nagel 2012, Evaporating liquidity, RFS 25(7), https://www.nber.org/papers/w17653"
  - "Baltussen, van Bekkum, Da 2019, Indexing and stock market serial dependence around the world, JFE 132, https://academicweb.nd.edu/~zda/Indexing.pdf"
  - "Butt, Kolari, Sadaqat 2024, J. of Asset Management 25(5), SSRN 4342008 (abstract; long and short stocks, an analogy only)"
role: alpha
universe: "Nasdaq-100 members as of each date; SPY, QQQ"
dataset: "data/store: joined Nasdaq-100 panel (stock_join), daily adjusted closes of SPY and QQQ, 1-minute bars of both (signal)"
dev_start: 2016-01-04
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
warmup_days: 500
replication:
  - name: survivor_years_2008_2015
    dataset: "data/store joined Nasdaq-100 panel and ext/etf_daily SPY, QQQ; reversal in the next-day form"
    start: 2008-01-02
    end: 2015-12-31
    reason: "not unused: the momentum book and the reversal signal were both read on these years; the switch between them was not"
    lag: 1
  - name: published_winners_1972_2007
    dataset: "ext/french daily 10_portfolios_prior_12_2 (value-weighted top decile) and ext/index_daily ^GSPC"
    start: 1972-01-03
    end: 2007-12-31
    reason: "no trend switch was run on these series; the reversal signal was read on ^GSPC to March 1999 by dip_overlay, so only partly unused"
    lag: 0
    skips_month: true
benchmark: QQQ
factors: [QQQ]
headline: grid_average
grid: {confirm_closes: [1, 2]}
costs: {bps: {stocks: 5, SPY: 2, QQQ: 2}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "above the average: five names at 20% each; below: 50% of the account in each of SPY and QQQ whose reversal state is on, the rest in T-bills; never above 1"
lag: 0
execution: intraday_1540
alpha_t: 3.0
max_tier: B
falsified_if:
  - "locked period, double cost: the grid-average compound return is not above that of the same books with T-bills below the average (the reversal adds nothing to the plain filter)"
  - "locked period: the grid-average largest loss is not smaller than that of the momentum book alone"
  - "locked period: the grid-average excess Sharpe is not above that of the momentum book alone"
---
# state_switch: leaders in an uptrend, dip buying below it

**Why this test.** `mom_rot_ndx100` with its 200-day filter lost much less in 2008 (-21% against -52%) but its
information ratio fell from 0.68 to 0.21 (records, same-close fills), because it sat in cash through rebounds.
Parent: that filtered book. **One change:** below the average it holds the frozen rule of `meanrev_etf_opt_1540`
instead of T-bills. Closest: those two, `risk_layer`, `dip_overlay`, `ndx_leaders`,
`idea_hb_state_momentum`.

**Mechanism.** Momentum crashes in rebounds; reversal pays for buying from forced sellers, most when volatility is
high. The combination is the desk's own, hence alpha t 3.0.

**Prior.** Judgement from records: 0.7 that it beats the T-bill filter from 2019 (`dip_overlay`: days
with the signal on earned 21 against 1 bp on QQQ since 2022, but much of the gain was 2020 and 2022); 0.75 a smaller
largest loss than the unfiltered book; 0.4 a higher Sharpe; 0.25 a higher return (in `ndx_leaders` the five-name book
earned 37.7% a year from 2019, loss -45%); 0.05 Tier B.

**Exact rule.**
- *State.* QQQ is above on close d if the adjusted close exceeds the mean of the last 200 closes including it. The
  state (ON or OFF) takes the other value once `confirm_closes` (1 or 2) closes in a row, ending at d, are on the
  other side. It starts as the side of the first close of 2015 (survivor set: 2007). The state from closes through d
  is traded at the close of t = d+1.
- *ON book.* The parent: at each month's last session, on closes through the session before, rank the members with
  closes at d-21 and d-126 by P(d-21)/P(d-126) - 1 and take the best five (ties by ticker; first class only of a
  company, as in `ndx_leaders`). Set to 20% each at the close; weights drift. This list runs in every state.
- *OFF book.* For SPY and QQQ, from the 1-minute bars complete 20 minutes before the close: IBS = (last - low) /
  (high - low). On below 0.15, off above 0.5, else unchanged; off on the first session and on a day whose last bar
  starts more than 2 minutes early. The states run every day. Each fund that is on holds 50%.
- *Orders.* Market-on-close. On a state change everything held is sold and the other book bought at the same close
  (ON: the latest five-name list). In OFF the book is reset to target whenever a fund's state changes.
- Missing price: hold. A held stock series that ends: -30% (0% beside it). 5 bp a side on stocks, 2 bp on funds,
  both also doubled.

**Next-day form (check).** Reversal states from the official bar of t-1, filled at the close of t; all else equal.

**Data granularity.**
- *Decided:* daily closes (state, ranking); for the OFF book high, low and last price at 15:40 (12:40 early closes).
- *Filled:* close orders in by 15:50 New York; the official close stands for the auction.
- *In the store:* minute bars from 4 Jan 2016: the whole main test, not 2008.
- *Coarser.* Before 2016 only the next-day form: it misses the session in which the parent's gain mostly sits
  (review team C), so it is biased against the switch. The published set holds a broad value-weighted decile, not
  five names: milder swings, gross of costs (take 1% a year and 5 bp a side per switch); it is sorted at d-1 close
  but skips the latest month (A5). ^GSPC has no dividends (against the OFF book, slightly).

**Comparisons, each a registered row, both periods, per cell.**
1. QQQ.
2. The momentum book alone, never filtered (part one).
3. The reversal book alone, every day (part two).
4. Momentum in ON, T-bills in OFF: the parent, the plain trend filter.
5. QQQ in ON, the reversal book in OFF: does stock picking matter?
6. Plain forms at equal exposure: row 2 held at the switch's mean exposure with T-bills (frozen from development;
   own-period beside it), and QQQ with T-bills at the switch's beta.
7. The next-day form.

**Readings.** Return, excess Sharpe, largest loss, turnover; paired bootstrap differences to rows 2, 4 and 6; alpha
against QQQ; share of sessions OFF and invested in OFF, number of switches, OFF-day returns by year; everything also
without 2020 and 2022. No extra 25% QQQ in ON (a second change).

**Replication** (one read each, both cells, main difference to row 4). `survivor_years_2008_2015`: levels too high
(survivors), counts neither for nor against beyond its sign. `published_winners_1972_2007`: state and OFF book on
^GSPC alone, ON the published decile. Before about 1999 index returns trended: expect a weak OFF book.
Neither set counts for criterion 6.

**Data warnings.** Members and prices are near complete only from 2019; development is flattered and judged neither
way. The delisted set is doubtful. Not blind: every part's years have been read; only the switch is new.

**Power.** Rows differ from the filter only on OFF sessions with a fund on, perhaps one session in twenty
(judgement): the return difference cannot be decided. The falsifiers' signs and the loss figures can.

**Trials.** Two cells, two forms, the rows, two sets: cap 80. Deflated Sharpe on the line's trials (parents 36 and
72, plus these).

**If the first run disappoints** (one change each, this file as parent): four momentum tranches (hunt V4); the
24-fund reversal in OFF; a monthly state.
