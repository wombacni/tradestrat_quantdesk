---
id: reversal_open_funds
title: Next-day reversal in 24 equity funds, filled at the next open
team: "lead, on the owner's choice of 23 Dec 2026; second version under amendment A13, parents meanrev_etf_fresh and meanrev_etf_book"
published_evidence:
  - "Baltussen, van Bekkum, Da 2019, Indexing and stock market serial dependence around the world, JFE 132, https://academicweb.nd.edu/~zda/Indexing.pdf"
  - "Nagel 2012, Evaporating liquidity, RFS 25(7), https://www.nber.org/papers/w17653"
  - "Hameed, Kang, Viswanathan 2010, Stock market declines and liquidity, Journal of Finance 65(1)"
role: alpha
universe: [SPY, QQQ, IWM, DIA, MDY, IJR, RSP, VTI, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, EFA, EEM, EWJ, EWG, EWU, EWZ, FXI]
dataset: "ext/etf_daily: daily open, high, low, close and total-return adjusted prices"
dev_start: 2008-01-02
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-18
replication:
  - name: sectors_countries_1999_2007
    dataset: "ext/etf_daily: the nine sector funds and seven country funds, each from its first bar"
    start: 1999-01-04
    end: 2007-12-31
    reason: "no record or review ran these 16 funds before 2008; the eight broad funds were read at the next open from 2000 or 2003 (review team C) and are left out"
    lag: 1
benchmark: SPY
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {exit_above: [0.2, 0.5]}
costs:
  bps: {SPY: 2, QQQ: 2, IWM: 2, DIA: 2, MDY: 5, IJR: 5, RSP: 5, VTI: 5, XLK: 5, XLF: 5, XLE: 5, XLV: 5, XLI: 5, XLY: 5, XLP: 5, XLU: 5, XLB: 5, EFA: 5, EEM: 5, EWJ: 5, EWG: 5, EWU: 5, EWZ: 5, FXI: 5}
  borrow_bps: 50
  financing_spread: 0.025
cash: tbill
sizing: one eighth of the account a fund at entry, at most 12 positions and gross 1.5, lowest IBS first, no rebalancing while held
lag: 1
max_tier: B
falsified_if:
  - the grid-average mean daily net return is not above that of the same rule filled at the next close, in development or in the locked period
  - in the locked period the grid-average excess Sharpe is not above that of the equal weight of the 24 funds at the book's mean exposure
  - in the set of 1999 to 2007 the grid average does not earn more than the equal weight of those 16 funds at its mean exposure
---
# reversal_open_funds: buy the weak close at the next open

**Why this test.** The parents published Sharpe 0.73 and 0.59 on same-close fills; at the next close they give -0.00 and -0.02 (2008 to 2026). Review team C found that on held days of the 15:40 SPY and QQQ rule the session earned 15.8 bp against 2.9 on all days, overnight 6.6 against 5.4: a next-close fill misses that session. A next-open entry gave Sharpe 0.79 [0.00, 1.71] against 0.38 in 2016 to 2021 (exploratory, `x_reversal_next_open_entry`). Never run on the wide universe.

**The one change (A13):** the fill at the next session's open instead of the next close, for buys and sells. Also set by the lead's brief: the 24 funds (the parents' funds less bonds and metals, which lost, plus MDY, IJR, RSP, VTI) and the slot (parents: 1/22, or sized by volatility).

**Mechanism and prior.** Whoever must sell into a weak close pays for liquidity (indexing, hedgers; sources not reopened). Prior: 0.80 above the next-close form; 0.35 above the equal weight at the same exposure in the locked period; 0.05 Tier B with a clear margin. `dip_overlay` (same signal, Tier C) was ahead within chance, much of it from 2020.

**Exact rule.**
- Each session t, per fund, from the official bar: IBS = (close - low) / (high - low). No signal if high = low.
- Not held and IBS < 0.2: buy at the open of t+1.
- Held and IBS at a close (the entry day's included) is at or above `exit_above`: sell at the open of the next session. Cell 0.2 is the parents' exit; cell 0.5 the hunt note's.
- Size: one eighth of the account. At most 12 positions and gross 1.5; sells come first; lowest IBS is served first and the rest are refused. A refused fund is not ordered again until its signal has run its course (its exit condition met).
- Borrowed money pays T-bill plus 2.5%; idle cash earns the T-bill. Costs also doubled. Headline: average of the two cells.

**Data granularity.**
- *Decided:* daily high, low and close of t. In the store.
- *Filled:* the open of t+1. For a person this is a market-on-open order, placed after the close of t and before 9:28 New York time. The bench fills with `events.run_events`: one order per row, entry and exit "open" on adjusted bars.
- *Coverage (24 funds, no returns looked at):* every bar has an open. Opens equal to the previous close: 4% to 7% in 1998 to 2006, 2.6% in 2007, 0.7% to 3.3% from 2008. Opens at the day's high or low: 13% to 35% in 1998 to 2007, under 10% from 2008. So development starts 2 Jan 2008, also the parents' start; all 24 exist. In 2003 thirteen of the funds traded under USD 10m a day.
- *Assumptions.* The stored open (Yahoo) stands for the auction price; not verified. A stale open equals the signal close, which cannot be traded and would flatter; row 6 measures it. Phase B compares SPY and QQQ opens with the first minute bar from 2016. The bench sizes at the fill price; a person sets shares from the previous close, so weights differ by the overnight gap.

**Periods.** Development 2008 to 2021, locked 2022 to 18 Dec 2026, the parent family's holdout years. Not blind: next-close and same-close results were read to 2026, and the project ran next-open fills on an older four-fund form to 2026.

**Comparisons, registered rows.**
1. The same rule filled at the next close (the parents' form), same funds, slots and cells.
2. Equal weight of the 24 funds, reset monthly to the book's mean exposure in development (frozen) and, in the locked period, also to that period's own.
3. SPY, and SPY plus T-bills at the book's beta.
4. Slot 1/24, gross 1: what the larger slot does.
5. Sale at the close of the entry day: session only, no night.
6. Fills where the open equals the previous close moved to that day's close.
7. 1,000 random placements of each fund's holding runs, fixed seed.

**Readings.** Excess Sharpe and compound return with paired bootstrap differences to rows 1 to 3; alpha against SPY and the factors (Newey-West); net per trade by group (broad, sectors, countries); exposure, turnover, break-even cost; largest loss, worst day; also without 2020 and 2022.

**Replication** (one read, both cells): the 16 funds from 1999; statistic: Newey-West t of the daily difference to their equal weight at the same mean exposure. Its opens are worse: a gain counts for less.

**Data warnings.** The DAX replication of the parent's signal lost (-0.27). The book borrows on broad sell-off days. EWU and EWG trade wide at the open. EU retail clients cannot buy these US funds.

**Power.** Standard error of an annual Sharpe: about 0.27 on 14 years, 0.45 on the locked five. Expected 0.4 to 0.6 (team C's judgement for the family): the locked period cannot prove it; it can decide the falsifiers' signs.

**Trials.** Two cells, rows 1 to 6, the replication: at most 60 registry rows; deflated Sharpe on the line's trials (the parent family's 74 plus these).

**If the first run disappoints,** one change each: sale at the entry day's close as the rule; only the groups that pay, judged on later data; the book as an overlay on QQQ (`dip_overlay`).
