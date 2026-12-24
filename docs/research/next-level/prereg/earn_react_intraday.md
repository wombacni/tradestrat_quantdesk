---
id: earn_react_intraday
title: "Earnings-reaction events entered inside the following session instead of at its close"
team: "wave 4, on the owner's order of 23 Dec 2026; second version of earn_reaction (amendment A13)"
published_evidence:
  - "As in the parent earn_reaction (Brandt et al. 2008; Garfinkel, Sokobin 2006; against: Martineau 2022). None of them tests the time of day of the entry"
role: alpha
universe: "the events the parent's rule bought (any hold) with day 0 from 2018-05-01, parent universe (USD 5M to 100M traded a day)"
dataset: "Databento 1-minute Nasdaq (XNAS.ITCH) bars of day 0 and day 1 of each event (ext/databento/raw/earn_events); 1-minute SPY bars through quantdesk/minute_store.py; data/store and ext/us_stocks_delisted raw daily closes for the identity check"
dev_start: 2018-05-01
dev_end: 2022-12-30
locked_start: 2023-01-03
locked_end: 2026-10-02
replication: []
benchmark: SPY
factors: []
headline: grid_average
grid: {entry_time: ["09:35", "10:00", "12:00", "15:40"]}
costs: {bps: 15, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "per event, one unit each; books, shown only, keep the parent's trades and sizes"
lag: 1
max_tier: B
falsified_if:
  - "locked period: the mean market-adjusted return before cost from the fill to the close of day 1, grid average, is not above zero"
  - "locked period, the deciding reading: the mean paired difference in net return per event, grid average at base cost minus the parent's fill, is not above zero"
  - "locked period: the grid-average market-adjusted return before cost is above zero in fewer than two of the four calendar years"
---
# earn_react_intraday: buy during the day after the reaction, not at its close

**Hypothesis.** Qualifying events keep rising during the session after the reaction day, so an earlier entry is cheaper
than the parent's closing-auction fill, after the wider intraday spread.

**The one change against `earn_reaction`.** The time of the entry on day 1. Events, signal and exit stay.

**Why not inside day 0.** The parent's signal uses day 0's closing return and whole volume, and bars were bought only for
events that passed it. A purchase at 9:35 of day 0 would pick stocks known to close strongly: look-ahead. Day 0 entry
would need a new signal and bars for every release. For an after-close release, day 0 is the next session and day 1 the
one after.

**Prior.** 0.45 that the price rises from the fill to the close before cost; that the deciding difference is
positive, 0.15; that its interval also excludes zero, 0.05. The parent's result points to little: entering at the close
of day 0 instead of day 1 earned +0.05% against +0.02% over 60 sessions since 2019, so the whole night and day between
were worth about 3 bp.

## Costs, first

Per side. No quotes exist: these are assumptions. Spreads are widest at the open and narrow during the day, more so just
after news; these stocks trade under USD 100M a day.

| Entry on day 1 | 09:35 | 10:00 | 12:00 | 15:40 | parent (closing auction) |
|---|---|---|---|---|---|
| Base, bp | 30 | 20 | 15 | 15 | 15 |
| Double (second headline), bp | 60 | 40 | 30 | 30 | 30 |

Morning rates are raised by judgement above the parent's 15 bp. The exit cancels in the difference. Registered reading: the **break-even entry cost** of each time.

## Data granularity

**Decided on:** daily data through the close of day 0 (the parent's rule). Nothing of day 1 enters, so every entry is
tradable (lag 1). **Filled at:** the close of the minute bar stamped with the entry time (early close: 15:40 becomes
12:40). No cross prices were bought. **Announcement time:** the parent has the SEC filing's acceptance time, not the
press release's: of the 3,540 events 2,099 are flagged after close and 1,441 before the open; a late filing puts day 0
one session late (the parent's caveat).

Nasdaq prints only (also for NYSE names), raw prices.

- **Missing bar:** the next regular bar with a print; none before the last regular minute, the event enters at the
  parent's fill (difference zero, cost included). An event with no regular bar on day 1 is dropped. Both counted, with
  the delay in minutes.
- **Close of day 1:** the close of the last regular bar, for both fills. Both prices are of one session, so no split can
  lie between them.
- **Identity and splits:** for days 0 and 1, k = last bar close / raw daily close of the parent's series. The event is
  dropped if k of day 0 is not within 2% of 1 or of a split ratio, or k of day 1 differs from it by over 2% without a
  split recorded that night. This also guards against reused tickers (the parent's stock-series fault). Drops counted.

## Exact rule

Events: distinct (company, day 0) among the parent's taken trades in its three hold books (`cells_trades`, development
files to 2018, locked files from 2019). For each entry time T: buy at the close of bar T of day 1, sell as the parent.

Per event: d(T) = (close1 / P(T) - 1) - (c(T) - 15 bp), with close1 the last bar's close; minus the same SPY return
from bar T to the close (market-adjusted). **Deciding reading:** the mean over locked events of the average of d over
the four times, with a 95% interval from a bootstrap of whole weeks. The raw, unadjusted figure is shown beside it.
No event is added or dropped because it could be filled earlier.

## Periods

Development 1 May 2018 to 30 Dec 2022: 1,908 events. Read once: 2023 to the calendar's end (30 Sep 2026): 1,632 events.
Nothing is chosen in development. **Not blind, Tier B at most:** the parent's locked years are spent; only the day-1
minute path is new. 2018 holds survivors only.

**Replication:** none: bars cover only these events, and funds have no earnings.

## Comparisons (registered rows, both periods)

1. The parent's fill on the same events (zero by construction, net return shown).
2. Each entry time, at base and double cost.
3. SPY over the same minutes.
4. After-close and before-open releases apart; price of day 1 by time (the path).
5. The parent's books, same trades, entry price moved (shown only; uses cash of exits later that day).

## Power

Assumed standard deviation of d about 2% an event, weekly clustering halving 1,632 to about 800: smallest detectable
mean about 20 bp at 80% power (about 30 bp at 09:35, under 10 bp at 15:40). A drift of a few bp cannot be told from
zero; the test can reject a large one.

**Trials.** At most 30 rows; the deflated Sharpe counts the parent's rows too. **A later version** would change one
thing: a day-0 signal known at 15:40, with bars bought for all releases.
