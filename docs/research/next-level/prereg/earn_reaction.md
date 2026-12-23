---
id: earn_reaction
title: "Earnings-reaction book: the strongest price reactions to earnings on heavy volume, bought a day later and held for weeks"
team: lead (design by a test agent), on the owner's request of 23 Dec 2026
published_evidence:
  - "Brandt, Kishore, Santa-Clara, Venkatachalam 2008, Earnings announcements are full of surprises, working paper; rule and figures read as summarised at https://quantpedia.com/strategies/post-earnings-announcement-effect/ (the paper itself was not reached)"
  - "Garfinkel, Sokobin 2006, Volume, opinion divergence, and returns: a study of post-earnings announcement drift, Journal of Accounting Research 44(1), https://www.biz.uiowa.edu/faculty/jgarfinkel/pubs/drift_JAR.pdf (definitions and table notes read)"
  - "Chan, Jegadeesh, Lakonishok 1996, Momentum strategies, Journal of Finance 51(5), through the signal documentation of Chen and Zimmermann 2022 (AnnouncementReturn, in ext/osap); paper not read"
  - "Against: Martineau 2022, Rest in peace post-earnings announcement drift, Critical Finance Review 11 (Tables 3 and 4 read): no drift outside the smallest stocks since 2006"
role: alpha
universe: US companies with a release in the earnings calendar, raw close of the session before the reaction day at least 5 USD, median traded dollar volume of the 60 sessions before it at least 5M and below 100M USD
dataset: "data/store daily stocks; ext/us_stocks_delisted (renamed and dead companies); ext/sec_fundamentals ZipLime earnings-calendar, sec-8k-events and security-master"
dev_start: 2012-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: osap_announcement_return
    dataset: "ext/osap daily_ctspredictordecile and daily_ctspredictordecilevw, signal AnnouncementReturn (EarningsSurprise and the monthly liquidity-screen tables beside it)"
    start: 1971-09-01
    end: 2025-12-31
    evaluate_from: 1993-01-04
    reason: no test of the desk has read this signal by name (team G's scan of 176 signals held it unnamed for 2005 to 2021); it is built on the complete US stock history with dead companies, which the desk's own prices lack before 2019
    ppy: 252
    grid: {weights: [equal, value]}
    costs: text
    cash: text
    lag: 1
benchmark: equal weight of the universe at the book's daily exposure, and SPY
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {hold: [5, 20, 60]}
costs: {bps: {SPY: 2, IWM: 2, "*": 15}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: 30 slots; an entry takes 1/30 of the account's value at the previous close and is not rebalanced while held; no leverage (an entry that would lift gross exposure above 100% is skipped); idle slots earn the T-bill rate
max_tier: B
falsified_if:
  - "locked period, all qualifying events: the mean return from the close of day 1 over the next 5, 20 and 60 sessions, minus the universe's equal-weight return over the same sessions, is positive at fewer than two of the three horizons"
  - "locked period: the book's mean daily net return at double cost (30 bp a side), grid average, is not above that of the equal-weight baseline at the same exposure"
  - "replication: in 2011-01 to 2025-12 the published top decile of the announcement return minus the mean of the ten deciles (average of the equal- and value-weighted cells, before cost) is not positive"
---
# earn_reaction: buy the strongest reactions to earnings, one day later

**Why this test.** The owner asked for trading strategies from papers. This is E1b of
`docs/research/lines/high_return/notes/hunt_events.md`. Its first form (`idea_hr_earnings_small`) was parked on
23 Dec because it needed a same-day earnings figure the desk does not have; under amendment A13 this form runs on
daily bars and the announcement time alone. Closest entries: `qm_episodic_pivot` (any 10% gap on three times the
volume, no calendar, so bids, offerings and trial results were in it; stop at the gap day's low, 10-day trail;
judged against T-bills: -0.21) and setup S4 of `swing_ndx100` / `swing_sp500` (index leaders, buy-stop above the
gap day's high; 140 and 466 trades). Different here: earnings days only, the move in the stock's own units ranked
against other announcers, no stop and no intraday order, a fixed hold, judged against the equal weight of the same
stocks. `idea_w4_01` (no drift in large caps) is why the band ends at USD 100M. The test sits beside the small-cap
line the owner closed on 22 Dec; he has now asked for strategy tests himself, and this universe starts at USD 5M a
day, not at micro-caps.

**Prior.** 0.45 that the per-event falsifier is passed; 0.25 that the book beats its baseline at double cost; 0.05
that its alpha has t of 2. Expected lead over the baseline 0 to 3 points a year; nearly all of the return is
exposure to mid-size stocks.

**Mechanism.** The move on heavy volume carries the whole release (sales, margins, guidance); holders who act
slowly, and funds that cannot buy a mid-size stock in a day, trade the same way for days to weeks. Against:
Martineau finds the reaction complete on day 0 outside the smallest stocks.

**Exact rule.**
- *Events.* Calendar rows with form `8-K`, a ticker, and session `after_close`, `pre_market` or `non_session`,
  whose accession is an item 2.02 row of the 8-K file; one event per CIK and day 0. **Day 0** is
  `first_tradeable_session`. Rows flagged `market_hours` are left out (4% to 9% from 2019, 10% to 20% before).
- *Company series.* (1) The store file named like the event's ticker, with a row on day 0; if the delisted set
  holds that symbol on day -1 and the raw closes differ by more than 2%, the event is dropped. (2) Otherwise the
  set under that symbol, with rows on days -1 and 0: total return from raw closes with the set's splits and
  dividends; a one-day rise above 80% without a split row counts as 0% (missed reverse splits), falls are kept.
  (3) A series that stops while held continues on another ticker of the same CIK (security-master spans) with a
  row in the store or the set within 5 sessions, bridged at the raw closes; otherwise it is a delisting. A
  missing close inside a hold carries the position.
- *Eligible on day 0:* raw close of day -1 at least USD 5; median of close times volume over sessions -60 to -1
  (store: adjusted close and volume; set: raw) at least USD 5M and below 100M; at least 100 returns in sessions
  -127 to -2.
- *Signal, known at the close of day 0.* Beta and residual standard deviation s from a regression (with intercept)
  of the stock's daily return on SPY's over sessions -127 to -2. z = (return of day 0 minus beta times SPY's) / s.
  V = volume of day 0 / median volume of sessions -54 to -5, on one split basis. Cut-offs from the eligible events
  whose day 0 lies in the 252 sessions before (at least 300): an event qualifies if z is at or above their 90th
  percentile and V at or above their median.
- *Trade.* Buy at the close of day 1, sell at the close of day 1 + `hold`. 30 slots; a company already held is not
  bought again; with more candidates than free slots the highest z goes first (ties by ticker); a slot freed at a
  close can be refilled at that close. No entries after the calendar ends (30 Sep 2026).
- *Delisting.* Closed on the session after the last price at the last close times (1 + R): R = 0 if the CIK filed
  an 8-K with item 2.01 or 5.01 within 30 days of the last price (a completed deal), otherwise -55% (Shumway and
  Warther 1999, as read in `earnings_events.md`). Shown beside it: every stop at 0%, every stop at -55%.
- *Costs.* 15 bp a side (the protocol's rate for smaller stocks), also at 30 bp; 5 bp shown. Spreads on the day
  after earnings were not measured.

**Where the values come from.** Brandt et al.: three-day window, top quintile of the previous quarter's
distribution, positions from the second day, 60 sessions, price at least USD 5. Garfinkel and Sokobin: control
window -54 to -5, high volume is above the median. Departures: one day instead of three, because the time of day
fixes day 0; the decile instead of the quintile, because 30 slots take at most 124 events a year at 60 sessions
and the top decile alone is about 600 (about 5,700 to 6,800 eligible events a year in 2019 to 2025, counted); a
trailing year instead of a quarter, because seasons differ; scaling by s is the desk's choice. The measured median
of V is 2.3 (2019 to 2026), the hunt note's "twice". Band: at USD 5M a slot of USD 3,300 is under 0.1% of a day's
volume and the desk's spread model gives about 14 bp a side; below it costs rise.

**Comparisons, each a registered row, both periods, every cell.**
1. The equal weight of the universe at the book's start-of-day exposure, the rest in T-bills (the decisive
   baseline): companies with a calendar release in the past 400 days that are eligible on the last session of a
   month, equal weight from that close, held one month; same series and delisting rules; no cost charged.
2. SPY and IWM, plain and at the book's exposure.
3. The rule without the volume condition.
4. The rule entered at the close of day 0: lag 0, a labelled upper bound that nobody can trade.
5. Per-event reading only: the band of USD 100M and more.

**Readings.** Per qualifying event (taken or not): mean return over 5, 20 and 60 sessions from the close of day 1,
minus the fully invested baseline's over the same sessions, t-statistic clustered by the week of day 0. Book:
compound return and excess Sharpe against the baseline with paired block-bootstrap intervals; alpha against the
baseline, SPY and the six factors; events a year, slots filled, turnover; cost at 5, 15 and 30 bp; share of the
result from the best ten events; stops per position; year table; a whole-share run at USD 100,000.

**Data granularity.**
- *Decided on:* the announcement time (the filing's acceptance time to the second, with the session flag), daily
  closes and daily volume. No open, high, low or intraday price enters the rule.
- *Filled as:* closing-auction orders placed by 15:50 New York time on day 1 and on the exit day. Daily closes
  suffice and the store holds them for the whole period. Nothing depends on the path inside day 0 or day 1: single
  stocks have no intraday bars, so the rule has no stop.
- *A wrong time flag.* The time is the filing's, not the press release's. The filing is public when it is
  accepted, so day 0 is never before the news; it can be late (a morning release filed after the close puts day 0
  one session after the real reaction). Then z is the second day's move: the event mostly fails the cut-off and
  is lost, or is bought a day later than intended. No later price can enter the signal; the bias is towards
  zero. Check reported: the share of events whose session -1 volume exceeds day 0's. No flag is missing.
- *In-session releases* (or morning releases filed in the session: the flag cannot tell) are left out.
- The times were not compared with SEC originals; the 8-K file is the same publisher's build and confirms the item
  code only.

**Periods and bias.** Development 2012 to 2018 (2011 events warm up the cut-offs), locked 2019 to 11 Dec 2026.
Not blind: the desk's stock tests read these years of prices (index members); the calendar and the set were read
by none. A price row exists for 51% (2012) to 86% (2018) of events, from companies alive in 2018 or today, and for
96% to 97% from 2019. Development therefore decides nothing (no parameter is chosen on it): it tests the code and
gives a flattered, labelled figure, which makes criterion 5 stricter. Survivors flatter book and baseline; the
difference less, with no certain sign (failures follow bad news, so the missing names would hurt the baseline
more; missing takeovers work the other way). A split inside 2019 to 2026 was rejected: it raises the smallest
detectable effect by 41%. The calendar holds only releases whose statement followed within 150 days. The set:
origin doubtful, a symbol is not a company, splits missing, no delisting returns; the record is statistics only.

**Replication, exact** (one read, after the freeze). Daily decile portfolios of `AnnouncementReturn` (return from
one day before to two days after the announcement; monthly sort): decile `10` minus the mean of deciles `01` to
`10`. Cell `equal`: `daily_ctspredictordecile` (the source's weighting, equal for this signal; the reader checks
it against `ports_decilesew` on 1971 to 1992 first); cell `value`: `daily_ctspredictordecilevw`; the average is
the headline. A sort is dated at a month end and its window runs two days past the announcement, so the first
three sessions of every month are set to zero: no return inside a sort is evaluated and every position is at
least one session old (lag 1; the monthly tables are lag 0). Cost stated: 1.2% a year. September 1971 to 1992 is
the paper's sample (shown); criterion 6 counts 1993 to 2025; 2011 to 2025 decides the third falsifier. Rows
beside it: `EarningsSurprise` the same way; both signals in the monthly quintiles without the smallest stocks
(`me_gt_nyse20pct`) and with price above USD 5. It shows whether the premium existed on the complete history and
survived; it cannot show this book's return, timing or costs.

**Power** (the earlier note's assumptions: 25% standard deviation of one event's 60-session excess return,
clustering halves the count, 2.84 standard errors). Locked period: about 600 top-decile events a year, about 400
with the volume condition (a guess), 3,100 in all: smallest detectable mean 1.8% per event (1.5% without the
volume condition). The older published sizes (2.97%, 1.39%) are near that edge; a true 1.35% is found with a
chance of about 55%. The book (tracking error about 9%): smallest detectable lead 9.2 points a year. So the
per-event mean can be decided at the older published sizes; the book's lead cannot.

**Trials.** At most 100 registry rows.

**If the first run disappoints** (A13, own id, one change): the score on the opening gap alone, bought at the
close of day 0 (tradable the same day; opens are reliable from 2008); a ranking model fitted on 2012 to 2018; the
quintile; the surprise figure once a live source exists. Left unread for a later set: item 2.02 filings of 2004 to
2011.
