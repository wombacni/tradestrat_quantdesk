---
id: pre_announce
title: "Pre-announcement book: stocks expected to report earnings in the coming month whose trading bunches in their reporting months, held for that month"
team: lead (design by a test agent), on the owner's request of 23 Dec 2026
published_evidence:
  - "Frazzini, Lamont 2007, The earnings announcement premium and trading volume, NBER w13090, draft of 6 Dec 2006, https://pages.stern.nyu.edu/~afrazzin/pdf/The%20earnings%20announcement%20premium%20and%20trading%20volume%20-%20Frazzini%20and%20Lamont.pdf (whole text and Tables I to VIII read)"
  - "Barber, De George, Lehavy, Trueman, The earnings announcement premium around the globe, draft of June 2011 (JFE 2013), https://en-coller.tau.ac.il/sites/nihul_en.tau.ac.il/files/media_server/Recanati/management/seminars/account/barber.pdf (sections I, II and IV, Tables IV, V and IX read)"
  - "Savor, Wilson, Earnings announcements and systematic risk, draft of Dec 2011 (JF 2016), https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Draft20111215p_edited.pdf (sections II to IV read: dates, Table I text, the expected-date algorithm)"
  - "Against: Gutierrez, Pfiffer 2024, The earnings announcement premium across an earnings season, draft of 31 Aug 2024, https://rogutierrez.net/files/Earnings-AnnPrem_Aug2024.pdf (sections 1 to 1.3, Tables 1 and 2 read): 2009 to 2022 only the first half of each quarter's reporters earn a premium"
  - "Against: Heitz, Narayanamoorthy, Zekhnini 2020, The disappearing earnings announcement premium, working paper (search excerpt of the abstract only; the page refused)"
role: alpha
universe: US companies with a release in the earnings calendar, raw close at least 5 USD, median traded dollar volume of the past 60 sessions at least 5M and below 100M USD, exactly four releases in the past 365 days
dataset: "data/store daily stocks; ext/us_stocks_delisted (renamed and dead companies); ext/sec_fundamentals ZipLime earnings-calendar, sec-8k-events and security-master"
dev_start: 2012-07-02
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-10-30
replication:
  - name: large_band_2019_2026
    dataset: "the same sources; companies with a median traded dollar volume of 100M USD and more"
    start: 2019-01-02
    end: 2026-10-30
    reason: other stocks, not other years. No test of the desk formed a portfolio on expected reporting months; earn_reaction read this band's returns after releases, per event only. It is the population of idea_w4_02 and the size class where the paper found the largest premium
    costs: {bps: {SPY: 2, IWM: 2, "*": 5}, borrow_bps: 50, financing_spread: 0.025}
benchmark: equal weight of the universe band at the book's daily exposure, and SPY
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {conc_years: [1, 4]}
costs: {bps: {SPY: 2, IWM: 2, "*": 15}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: at each month's last close at most 40 names at 1/40 of the account each, held without rebalancing to the next month's last close; no leverage; the rest in T-bills
max_tier: B
falsified_if:
  - "locked period: the pooled mean of the monthly return of expected announcers minus the same month's mean of the non-announcers, over all regular band members, is not positive"
  - "locked period: the book's mean daily net return at 15 bp a side, grid average, is not above that of the equal-weight baseline at the same exposure"
  - "locked period: the same pooled difference inside the top fifth by volume concentration (mean of the two cells) is not above the difference over all regular members (then the volume condition adds nothing)"
  - "replication: in the band of 100M USD and more, 2019 to 2026, the pooled difference over all regular members is not positive"
---
# pre_announce: hold the stocks that are due to report, where trading bunches around reports

**Why this test.** The owner asked for strategies from papers; this is E2 of
`docs/research/lines/high_return/notes/hunt_events.md`. `earn_reaction`, finished today on the same data, bought
after the news and found 0.88% per event on survivor prices (2012 to 2018) and 0.02% on near-complete prices (from
2019). This rule buys before the news and needs no reaction. Closest entries: `earn_reaction`; `idea_w4_02`
(rejected on the literature: 0.11% in the announcement week, t 1.39, large early reporters 2009 to 2022, Gutierrez
and Pfiffer, Table 1); `same_month_stocks` (the return seasonal the paper controls for). **What mid-sized stocks
and a volume condition change:** for firms below the NYSE median the same paper gives 0.43% (t 2.9) for the first
half of each quarter's reporters and -0.13% for the second half (Tables 1 and 2); Frazzini and Lamont's top fifth
by volume concentration earned 2.5 times the average premium (153 against 61 basis points a month); a monthly hold
trades once per report. Not changed: the average small reporter still earns less than a round trip costs (0.30%),
and Frazzini and Lamont found the premium no larger in small stocks (Table V: 0.02% to 0.41% a month in the five
smaller size tenths, 0.55% to 0.75% in the five larger).

**Published figures** (value-weighted, excess over T-bills, % a month, 1973 to 2004). Expected announcers 0.94,
non-announcers 0.33, all 0.53; difference 0.61 (t 5.3); by decade 0.40, 0.52, 0.92. Top fifth by concentration:
announcers 1.92, non-announcers 0.39, difference 1.53 (t 6.3); bottom fifth 1.13, 0.74, 0.39 (t 1.8). By day:
0.25% in sessions -10 to -2, 0.21% in -1 to +1, 0.30% in +2 to +10. Barber et al.: US, annual reports, 1991 to
2010: 1.65 against 0.89; in 46 countries concentration mattered in 2001 to 2010 (1.10 a month, top against bottom
fifth) and not in 1992 to 2000. Savor and Wilson: 0.39% a week equal-weighted and 0.23% value-weighted on actual
dates, 1974 to 2009; four-factor alpha 0.32% in 1998 to 2009. Nothing read covers years after 2022.

**Prior.** 0.55 that falsifier 1 is passed, 0.45 falsifier 3, 0.20 falsifier 2, 0.04 an alpha t of 2. Expected
difference 0.1% to 0.2% a month; the book 0 to 2 points a year behind its baseline after cost.

**Mechanism.** Individuals buy what is in the news and seldom sell short, so a scheduled report lifts the price
most where reports draw the most trading (the paper). Competing: pay for the risk of early reports that inform
about the whole market (Savor and Wilson; Gutierrez and Pfiffer), which predicts nothing for late reporters.

**Exact rule.** m = a calendar month, L = the last session of month m-1, D = the session before L, L' = the last
session of m.
- *Releases.* Calendar rows of form `8-K` with a CIK whose accession is an item 2.02 row of the 8-K file, every
  session flag; one per CIK and day 0. **Day 0** is `first_tradeable_session`; only the day is used.
- *Members at D.* `members` of `earn_reaction` unchanged: companies with a release in the 400 days to D, on the
  ticker of the latest one; series, identity check, continuation and delisting as its frozen text and code; raw
  close of D at least USD 5; median of close times volume over the 60 sessions to D (at least 30) at least USD 5M
  and below 100M; at least 100 returns in the 126 sessions to D-1.
- *Regular:* a member with exactly four releases whose day 0 lies in the 365 days to D.
- *Expected announcer for m:* a regular member with a release whose day 0 plus 364 days lies in month m, and no
  release with day 0 in the 30 days to D. Every other regular member is a **non-announcer**.
- *Volume concentration C.* V(k) = the share volume of the member's own series (no continuation) summed over
  calendar month k, on one split basis; a month counts with at least 15 sessions. Window: the W months that end
  with month m-4 (the paper's lag of three months). C exists if every window month counts and exactly W/3 of them
  hold a day 0 of the company; C = V summed over those months / V summed over the window. Cell `conc_years: 1`: W
  = 12. Cell `4`: W = 48 for m from July 2015 (the paper's 16 of 48); before that 36 from July 2014, 24 from July
  2013, else 12, because the calendar is complete only from spring 2011.
- *Top fifth:* C at or above the 80th percentile of C among all regular members with a C at D.
- *Book.* The expected announcers in the top fifth, highest C first (ties by ticker), at most 40. Target 1/40 of
  the account each, dated D, filled at the close of L (lag 1), not rebalanced, sold at the close of L', where the
  next list is filled. The rest earns the T-bill rate. An order without a close on L is skipped; a missing close
  while held carries the position. Last decision 29 Sep 2026.
- *Costs.* 15 bp a side; 5 and 30 bp beside. Delisting as in `earn_reaction` (0% after a completed deal, else
  -55%), with all at 0% and all at -55% beside.

**Where the values come from.** Frazzini and Lamont: last year's month; exactly four announcements in the prior
year; no expected announcer after a release in the month before; 16 of 48 months lagged three; fifths of all
stocks, then announcers within; a calendar-month hold. Savor and Wilson: plus 52 weeks. Barber et al.: one year
of volume; 15 sessions a month. Departures: equal weights and 40 names (the brief; no market values as of date);
the fiscal-quarter label is not used (it is wrong in places); the band is `earn_reaction`'s: at USD 5M a slot of
USD 2,500 is under 0.1% of a day's volume and the desk's spread model gives about 14 bp; above 100M the stocks
are those of `idea_w4_02` and form the replication set.

**Comparisons, each a registered row, both periods, both cells.**
1. The equal weight of all members at D, held from L to L', at the book's start-of-day exposure, rest in T-bills,
   no cost (the decisive baseline).
2. SPY and IWM, plain and at the book's exposure.
3. All expected announcers, equal weight, same engine and costs, scaled to the book's target exposure.
4. The control: as many non-announcers of the top fifth as the book holds names, highest C first, same engine.

**Readings.** A stock-month's return runs from the close of L to the close of L'. (a) Pooled over all regular
members: each expected announcer's return minus the mean of that month's non-announcers; mean, t clustered by
month; the monthly difference of means beside it. (b) The same inside the top and the bottom fifth, per cell.
(c) Book: compound return, excess Sharpe, paired block-bootstrap intervals against the baseline at 5, 15 and
30 bp; alpha against the baseline, SPY and six factors; names held, turnover, largest loss, year table, share of
the best ten names, a whole-share run at USD 100,000. (d) Share of expected announcers, and of book names, with
a release in month m. (e) Description in hindsight: for book names that reported in m, the return to the close
of day -2, over days -1 to +1, and after; the share of top-fifth names whose releases fall in March, June,
September and December.

**Data granularity.**
- *Decided on:* the day of past releases, and daily closes and volumes through D. No time of day, open, high, low
  or intraday price. *Filled as:* closing-auction orders placed by 15:50 New York time on the last session of the
  month. The store holds daily closes and volume for the whole period. No lag-0 row: nothing in the signal
  moves within a day.
- *Month or window.* The paper holds the calendar month, so the rule does. A window (buy ten sessions before the
  expected date, sell the session after the actual release) could be traded on daily data: the entry needs only
  the expected date, and the release is public before the exit. It is not a cell: it is a second rule with
  choices the paper does not give (offset, time limit, slots), it saves no trade, and it drops the days after the
  release. Reading (e) shows where the return sits.
- *Early or late.* A release in the 30 days before D removes the company (8% of forecasts, of which 43% would
  have hit). A release earlier than that or after month m leaves a holding without a report: 13% of the rest.
  Measured on dates only, all companies, 2010 to 2026: the forecast hits the month in 76% of cases, 79% with the
  30-day rule, 87% with exactly four releases as well (the paper: 93%; the hunt note's 82% is not this sample).
  Misses pull the result towards zero. A delay made public inside the month is in the return, as in an account.
  Dates that companies confirm weeks ahead are not in the data.
- *The calendar* holds only releases whose statement followed within 150 days, and thins from August 2026 (fewer
  companies count as regular). Dates a year old were known. For a release less than 150 days before D the row can
  depend on a statement filed after D; the release itself was public, so the hindsight is only that releases never
  followed by a statement are missing. Reported: item 2.02 filings of members in the 150 days to D without a row.

**Periods and bias.** A month belongs to the period that holds it: development July 2012 to December 2018 (78
months), locked January 2019 to October 2026 (94). Not blind: `earn_reaction` read these prices and this calendar
in both periods. Before 2019 prices exist for companies alive in 2018 or today (51% of releases in 2012, 86% in
2018; 96% from 2019). **Development therefore counts neither for nor against**; no parameter is chosen on it. It
flatters book and baseline. The difference is biased upwards too, less than for a rule that buys after news:
companies that stopped trading are missing in all their months, and their reporting months were probably their
worst. The regular rule removes many of them in any data.

**Long history: none.** The 331 rows of the OSAP signal documentation hold no portfolio sorted on expected
announcers or on reporting-month volume. Closest, none of them this rule: `AnnouncementReturn` (the realised
reaction; read by `earn_reaction`), `EarnSupBig` (large peers' surprises), the `MomSeason` sorts (the seasonal
the paper controls for; read by `same_month_stocks`), `DivSeason` (months with a predicted dividend, the nearest
in construction). The paper's sample is CRSP and Compustat, which the desk lacks. Results filings from August
2004 could give expected dates from 2005; not registered: prices cover under half of those companies, survivors
only, and the filings carry no ticker of the day. Left unread for a set with complete prices.

**Replication, exact** (one read, another agent). The rule unchanged on members with a median dollar volume of
USD 100M and more, own fifths, 5 bp a side (10 beside), January 2019 to October 2026. Criterion 6 counts reading
(a): same sign, clustered t of at least 1.5. Same years as the locked period, so not independent in time.

**Data warnings.** The delisted set: origin doubtful, a symbol is not a company, splits missing, no delisting
returns. Set series exist only for tickers with a release outside trading hours (the loader's rule). The paper's
measure favours companies that report in March, June, September and December: 5% of companies, 18% of the top
fifth (one window, 2022 to 2025, 1,525 store tickers). Part of it is market-wide: the median stock trades 1.09,
1.01 and 0.97 of its yearly mean in March, June and December, 0.85 to 0.95 in other months. With that taken out
the share is 14% and the two measures have a rank correlation of 0.96, so the paper's measure is kept. Counted
on store tickers, 2019 to 2026: 1,050 to 1,400 members, 680 to 930 regular, 2,700 to 3,500 expected-announcer
months a year (the hunt note's 4,800 to 6,900 was before the paper's two conditions), 470 to 590 of them in the
top fifth (one year) and 280 to 375 (four years); the book holds 33 and 28 names on average, fewer than 40 in
half and in five sixths of the months.

**Power** (assumed: 13% standard deviation of a stock-month, clustering raises the standard error by half, 2.84
standard errors). Reading (a), about 24,000 stock-months: smallest detectable difference 0.35% a month; top
fifth, 2,200 to 4,600 by cell: about 1.0%. Book, tracking error about 7%: 7 points a year. So the old published
sizes (0.61, 1.53) can be decided, the 2009 to 2022 average of about 0.1% per report (0.43 early, -0.13 late)
cannot, and the book's lead only at the full published size.

**Trials.** At most 80 registry rows.

**If the first run disappoints** (A13, own id, one change): early reporters only, the first half of each
quarter's season (Gutierrez and Pfiffer); the window hold described above; the paper's sort on a stock's own
past reporting-month returns (Table VI: 1.37 against 0.44); the band of USD 100M and more if only the replication
shows a difference.
