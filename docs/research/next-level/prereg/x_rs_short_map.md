---
id: x_rs_short_map
title: "Fourth map: relative strength over one to four weeks on US small and mid caps, read from minute bars: which line leads, and how the lead was earned"
team: "lead (design and code by the lead), on the owner's orders of 24 Dec 2026; parent x_rs_smid_map (amendment A13)"
published_evidence:
  - "No paper was opened for this plan; the entries are from the lead's memory of the literature and are marked so. None was verified here"
  - "Jegadeesh 1990; Lehmann 1990 (from memory): AGAINST a plain lead. Returns of one week to one month reverse, most in illiquid stocks"
  - "Moskowitz, Grinblatt 1999, JF 54 (abstract read for the parents): FOR the sector line. Industry returns of one month continue"
  - "Medhat, Schmeling 2022, Short-term momentum, RFS (from memory; the desk could not open it, idea_b17): FOR block 'traded'. One-month winners with the highest turnover continue, the others reverse"
  - "Da, Gurun, Warachka 2014, Frog in the pan, RFS (from memory): FOR block 'steady'. Momentum is stronger where the return came in many small steps; shown for 12 months, not for weeks"
  - "Lou, Polk, Skouras 2019, A tug of war, JFE (from memory): for block 'session'. Momentum profits accrue overnight, the session part reverses; sign open here"
  - "Avramov, Cheng, Metzker 2023 (search summary read for the parents): AGAINST a tradable gain. Gains sit in stocks that are costly to trade"
role: alpha
universe: "members of the S&P MidCap 400 and SmallCap 600 lists public on the day (holdings of IJH and IJR), one share class per company, last price at least 5 USD and median dollar volume of 63 sessions at least 2 million USD on data to the day before, a dated sector label. Minute bars are no condition of eligibility, only of the minute blocks and the 15:30 form"
dataset: "ext/us_panel [us_panel@0d9b2563, built from alpaca_daily@57e2efb8 and daily@705ab3f5]; 1-minute bars ext/alpaca_minutes (Alpaca, all US exchanges, regular session) [alpaca_minutes@9d5da84d]; sector and company number from ext/us_smid_universe; earnings dates from ext/sec_fundamentals [sec_fundamentals@f1dd57c7]"
dev_start: 2017-01-03
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication: []
benchmark: "a random eligible member of the same liquidity third on the same day (e1); the other members of the same fifth of the stock's own return over the same window (e2: beyond plain short-term reversal or momentum)"
factors: []
headline: grid_average
grid: {}
costs: {bps: 8, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "none in part 1 (event study); part 3 builds equal-weight books of the cells that pass, to state turnover and the result after costs"
max_tier: C
falsified_if:
  - "the owner's claim at short horizons (a stock that leads its sector, in a sector that leads the market, goes on leading over the next one to four weeks): falsified if no cell of family A2 passes, or if the family's average is below zero with a wide interval below zero"
  - "how the lead was earned matters: falsified if no cell of family B passes the false-discovery control"
  - "minute bars add something to daily bars: falsified if no minute-only block (steady by half-hours, into the close, morning, late volume) passes while its daily twin does not, and the 15:30 entry is not better than the headline entry in one test: the average difference over all cells of family A2, month-block interval above zero"
  - "a passing cell is tradable: falsified for a cell if its book in part 3 does not beat, after costs at the measured spreads and each with a wide interval above zero, both the equal weight of all eligible stocks and the equal weight of its stocks' own liquidity thirds"
  - "updating the settings adds something: falsified if the average over the three update frequencies of updated minus fixed, for family A2, has no interval above zero"
---
# x_rs_short_map: one to four weeks, small and mid caps, minute bars

**Status.** Exploratory line, no tier (C is the lowest the bench accepts). Written by the lead before any return of this map was computed.
The concept the owner read is `docs/research/lines/high_return/notes/10_rs_rework.md`; he chose to start directly with the form built on
minute bars (24 Dec 2026).

**Question.** Three maps asked what follows over three to twelve months once a stock beats its sector and the market, and found nothing
beyond momentum and volatility. They could not tell two things apart that the literature says behave in opposite ways over weeks: the
sector's lead over the market (said to continue) and the stock's lead over its sector (said to reverse, unless it came with heavy trading,
with news, or in many small steps). This map separates the two lines, measures *how* the stock's lead was earned from half-hour bars, and
asks what follows over 5, 10 and 21 sessions. A low hit rate with few large winners is acceptable to the owner: means decide, and the
share of the gain that comes from the best tenth of events is shown.

**Why short horizons.** Five development years hold about nine separate half-years and about 250 separate weeks. The parents had no
power; this map has some (section 6).

**Closest entries.** `x_rs_smid_map` (parent, same universe and years, horizons 63 to 252), `short_term_mix` (four short-term signals on
S&P 500 members: no part had a rank correlation), `sector_rel_reversal_conditioned`, `earn_reaction`, `night_day`, `idea_b17` (never
tested). New: these companies with their dead names, the two lines kept apart, measures from minute bars, entry at 15:30.

**Prior.** At least one cell of family A2 passes: 0.15. At least one block of family B passes: 0.30. A minute-only block passes where its
daily twin does not: 0.10. At least one passing cell survives its costs in part 3: 0.10. Updating beats fixed: 0.05.

**Not blind.** The parent read these companies and years at 63, 126 and 252 sessions (S3 +1.1 and S4 +0.6 points at 63 sessions, both
within noise). No outcome under 63 sessions, and nothing from minute bars, has been read for this universe.

## 1. Universe, period, data

*Daily panel, sector, eligibility, ends of series:* as the parent (`x_rs_smid_map.md`, section 1) with three changes. The floor is USD 5
and **USD 2 million** median dollar volume (the owner wants the less liquid names in; every result is given by liquidity third, and the
lowest third is below what the cost check measured, which part 3 prices with the wider figure). A stock needs 63 closes in the 64
sessions to t (not 250 in 253). Minute bars are not needed to be eligible.

*Development:* signals from 3 January 2017, every outcome window ends by 31 December 2021. *Locked and unopened:* 3 January 2022 to 11
December 2026; the loader refuses a later end before it opens a daily or a minute file.

*Minute bars.* `quantdesk.minute_store.read_bars(source="alpaca", session="regular", adjusted=False)`. Only returns **inside** a session
are taken from them, so no split or dividend can enter; everything across the night comes from the daily panel. Each session is cut into
13 half-hours from 09:30. The price at the end of a half-hour is the close of the last minute bar at or before it in that session (a
half-hour without a trade keeps the earlier price: return 0). The session's first price is the open of its first minute bar. A session
counts as *covered* for a stock if it has bars in at least 7 of the 13 half-hours; a window counts if at least 80% of its sessions are
covered. Coverage is a condition only for the minute blocks and the 15:30 form (which needs that day's bars): a
stock without it stays eligible, in families A and in the daily blocks. Coverage is reported by liquidity third and year before any
outcome is read. If fewer than 60% of the eligible stock-days of the
lowest third are covered, that third is reported as "minute blocks not measurable" and takes no part in family B's minute cells.

*The minute archive is being extended* for the companies it lacks (about 1,580 of 1,788). Its version code does not exist yet. Before the
run an amendment writes the code into the config and into this file's dataset line; nothing else may change with it.

*Counted before any outcome was read (25 December 2026, with the complete minute archive):* about 900 eligible stocks a day; half-hour
bars on 98.5% to 100% of eligible stock-days in every liquidity third and year, so the lowest third is measurable; 3 of 1,361 series
have no minute file. One of the 252 event days, 12 August 2019, has only 95 eligible stocks, because the panel marks most closes of
that day as doubtful (a known fault of the vendor's closes on five days). It stays an event day with the few stocks it has; the run
stops only if more than three event days have fewer than a third of the usual number of eligible stocks.

*Liquidity thirds:* by median dollar volume of the 63 sessions to t-1, among the eligible of the day.

## 2. The two lines

For a stock i on day t, over the last L sessions (L = 5, 10, 21, 42), all on total-return closes:

- **X/S**, the stock against its sector: the stock's return minus the equal-weight return of the other eligible stocks of its sector
  (at least 8 of them).
- **S/M**, the sector against the market: that sector return minus the equal-weight return of all eligible stocks.

*Leader:* X/S in the top fifth of the eligible stocks of the day. *Strong sector:* S/M in the top third of the sectors of the day.
*Laggard* and *weak sector:* the bottom fifth and third (measured as mirrors, see family A).

## 3. How the lead was earned (blocks)

Each block is measured over the same L sessions, on data to the close of t, and turned into "yes" (top third among the day's leaders) and
"no" (bottom third among the day's leaders). Blocks marked M need minute bars.

| Block | Measure | Expected sign of yes minus no |
|---|---|---|
| steady_d | share of the L sessions on which the stock's return was above its sector's | + |
| steady_h (M) | the same share over the half-hours of the L sessions | + |
| one_jump | largest single session's part of the L-session lead (yes = top third = jumpy) | - |
| traded | mean dollar volume of the L sessions over the mean of the 63 before them | + |
| session (M) | lead earned from first price to close, summed over the L sessions, minus the lead earned from close to next first price | open (two-sided) |
| close_30 (M) | lead earned in the last half-hour of each session, summed over L | + |
| morning_30 (M) | lead earned in the first half-hour of each session, summed over L | open (two-sided) |
| late_volume (M) | share of the stock's volume traded in the last hour over L, against its own share in the 63 sessions before | + |
| news | an earnings release (8-K item 2.02, amendments included; not the 10-Q or 10-K) whose first tradable session lies inside the L sessions: yes or no | + |
| strong_sector | the stock's sector is a strong sector over the same L | + |

Two-sided blocks are tested in both directions and count twice in the family.

*What the news block holds.* The store's earnings calendar (`ZipLime__earnings-calendar`, table `earnings`): 262,402 releases, first
tradable sessions to 2026, all from forms 8-K (260,217), 8-K/A (2,183) and 8-K12B (2). It holds only releases that could be paired with
a statement filed up to 150 days later, so a release without one is missing and counts as "no". For the companies of the two lists,
2017 to 2021: 24,763 releases of 1,324 of 1,408 companies.

## 4. Entry, outcome, readings

*Headline entry:* signal on data to the close of t, bought at the close of t+1, the desk's rule. *Outcome:* total return from that close
over H = 5, 10, 21 sessions, minus the equal-weight return of all eligible stocks of day t over the same sessions (f). A series that ends
inside the window pays its delisting return and then the market. **e1** = f minus the mean f of the eligible stocks of the same liquidity
third. **e2** = f minus the mean f of the other stocks of the same fifth of own L-session return on day t. Events are taken on every
fifth session (the same sessions for all cells), so windows of 5 sessions do not overlap.

*Level at 15:30:* the total-return close of t times the traded price at 15:30 over the traded close of t, so that no move after 15:30,
the closing auction included, is in the signal. On an early close the last half-hour before that close takes its place. Without a traded
close, or with a ratio outside 0.5 to 2, the stock has no 15:30 signal that day.

*Entry forms, measured beside the headline, never chosen:* (E1) signal with half-hour prices to 15:30 of t in place of the close of t,
bought at the close of t (the desk's rule allows a price seen before 15:40); (E2) signal at the close of t, bought at the first price of
t+1; (E3) bought at the 10:00 price of t+1. Each is priced in part 3 with the spread measured at that time of day.

## 5. Families and cells (all fixed here)

| Family | Cells | Count |
|---|---|---|
| **A1** the stock's line alone | leaders, e1, for L = 5, 10, 21, 42 and H = 5, 10, 21; two-sided | 12 |
| **A2** both lines (the owner's claim) | leaders in a strong sector, e1 and e2, same L and H; one-sided above zero | 24 |
| **A3** the sector's line alone | all eligible stocks of strong sectors minus those of weak sectors, same L and H; one-sided above zero | 12 |
| **B** blocks | among leaders: e2 of "yes" minus e2 of "no", for the 10 blocks (12 with the two-sided ones), L = 10, 21 and H = 5, 10, 21 | 72 |
| **C** pairs | among leaders, L = 21, H = 10: both blocks "yes" minus both "no", for the 15 pairs of steady_h, traded, session, close_30, news, strong_sector | 15 |

In a pair, "yes" for session means that the lead was earned in the session rather than overnight.

135 tests. *Mirrors,* described and not tested: every cell for laggards and weak sectors. *By liquidity third, by year, by index list,
inside volatility fifths,* and the share of events among the best and the worst 5% of the day: shown for every cell, no verdict.

## 6. Statistics

*Unit:* the calendar month of the signal. *Estimate:* mean over months of the monthly mean of the events.

*p-value:* the larger of (a) a placebo p from 2,000 runs, in which each event keeps its day and takes a random eligible stock of the same
liquidity third (families A) or the "yes"/"no" marks are dealt again among the leaders of the day (B, C), and (b) the p of a bootstrap
over blocks of three months. One-sided cells with an estimate on the wrong side have p = 1. Seed 20261227. Where the picks of a day cluster (strong sectors, family
A3, volatile stocks) the placebo deals single stocks and is too lenient; there the bootstrap p is the binding one.

*Family control:* Benjamini-Hochberg at 10% over all 135. *Wide interval:* estimate plus and minus 1.96 times the larger of the two error
measures.

*Verdicts.* **Passes:** inside the false-discovery set, same sign without its best calendar year, same sign in at least two of the three
liquidity thirds, and same sign against stocks of the same volatility fifth. **Open:** the rest, a
one-sided cell on the wrong side included. A passing cell of A1 (two-sided) carries its direction: "continues" above zero, "reverses"
below. A threshold in points is not set, because costs differ by third: part 3 decides
whether a passing cell pays.

*Noise check before the real run,* on 60 made-up panels of 800 stocks, with 2,000 placebo runs and 2,000 bootstrap draws as in the
real run, with unequal volatility, a crisis and series that end, and
half-hour returns drawn without any link to later returns: the share of p below 0.05 over all cells must not exceed 8%, and at most 15%
of panels may have a cell that passes. If it fails, the run does not start and the plan is amended.

*Power,* stated from further made-up panels, 10 for each planted effect, before the run and written into the result: the planted lead per week at which a cell of family A2
and a cell of family B passes in 80% of panels.

## 7. Part 2, description (no verdicts)

- *After X, on average Y more:* for leaders by L and by the age of the lead (sessions in a row in the top fifth: 1 to 5, 6 to 10, 11 to
  21, 22 and more), the mean and the
  quartiles of the further lead over 5 to 42 sessions, overall and per sector.
- *Exits,* for leaders at L = 21: fixed 5, 10, 21 sessions; the 5-session X/S falls below its own 10-day mean; the X/S line gives back
  more than k = 1, 2, 3 times its median absolute daily move (of the 63 sessions to the signal) from its high. A signal exit that has not
  come after 42 sessions sells then. Shown: mean result, sessions held, and what each exit leaves
  against holding 21 sessions.
- *Entry forms* E1 to E3 for the families A1 and A2: the difference to the headline entry with a month-block interval.
  One test counts for the falsifier: the average over all A2 cells of E1 minus the headline.
- *Few large winners:* share of each family's total gain that comes from its best tenth of events; the loss side beside it.
- *Delisting tables:* family A2 and every passing cell also under `flat_30` and `strict_v1`.

## 8. Part 3, what would be tradable (only for cells that pass)

For each passing cell an equal-weight book: the cell's stocks of each event day, held H sessions, in H/5 overlapping slices, long only,
lag as the entry form says, through the bench engine. At H = 21 the book has four slices of five sessions (20 sessions held). A passing
cell of A1 that reverses is held through its mirror, the day's laggards, and named so. Costs a side at the 75th percentile of the spreads the desk measured for small
stocks (`docs/research/notes/cost_check.md`): 8 bp at the close and at 15:40, 25 bp at 10:00, 50 bp at the first price; lowest
liquidity third twice these figures (not measured, an assumption); double costs beside. Reported: return, excess Sharpe ratio and
turnover of the book, of the equal weight of all eligible stocks and of the equal weight of its stocks' own liquidity thirds (weighted as
the book), and the differences with a wide interval, before and after costs. A cell *survives* if both differences after costs have an
interval above zero.
Nothing of part 3 is a strategy record: every year is development data.

*Updating the settings.* For family A2 and for the best block of family B by rank in the past only: L and H chosen again yearly,
quarterly and monthly on all months before, against L = 21, H = 10 fixed, from January 2019; the difference to fixed with a month-block
interval, and how often the choice changed. These rows are description. One test counts for the falsifier: updated minus fixed, averaged
over the three frequencies and both readings of family A2.

## 9. What follows, fixed now

- Nothing passes: the line is closed for these horizons too; the locked years stay unopened.
- Cells pass but none survives part 3: reported as "pattern without a tradable gain"; no locked read.
- A cell passes and survives part 3: the lead proposes to the owner **one** pre-registered rule built from that cell alone, with one read
  of the locked years 2022 to 2026. The owner decides.

## 10. Limits

- Five years, one of them 2020. Short horizons help the count of periods, not the count of market states.
- The less liquid third trades at spreads the desk has not measured; its costs are an assumption.
- Minute bars of thin stocks have empty half-hours; "steady" is then partly a measure of how often a stock trades. Shown by third.
- The companies that disappeared before July 2020 have delisting reasons inferred from their last prices.
- 135 tests on data the parent has partly read. The false-discovery control covers this map's cells, not the line's earlier ones.
- The bench engine takes one cost per stock: a stock that changes its liquidity third pays the average, weighted by its targets.
- Equal values of a block are ordered by the column of the stock. e1 leaves the stock itself out of the mean of its third.
- Sector labels come from SIC codes; small sectors (fewer than 9 eligible stocks) give no X/S.

**Trials.** One map; counts as one trial of the line `high_return`, with its 135 cells named. Register rows: one per cell and part,
cap 400, purpose `dev`.

**Code.** `scripts/nl/tests_x_rs_short_map/`, `config/research/rs_short.yaml`.
