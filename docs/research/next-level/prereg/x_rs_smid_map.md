---
id: x_rs_smid_map
title: "Third map: relative-strength onsets, levels and the three open hints on US small and mid caps with their dead companies"
team: "lead (design by a test agent), on the owner's orders of 24 Dec 2026; parents x_rs_onset_map and x_rs_filter_map (amendment A13)"
published_evidence:
  - "No new paper was opened for this plan. All entries were read for the two parents, as stated there"
  - "Hong, Lim, Stein 2000, Bad news travels slowly (abstract read): FOR smaller companies. Beyond the very smallest stocks momentum falls steeply with size"
  - "Novy-Marx 2012, Is momentum really momentum?, JFE 103 (abstract read): AGAINST. Momentum comes mainly from months 12 to 7; recent strength pays less"
  - "Moskowitz, Grinblatt 1999, JF 54 (abstract read): industry momentum accounts for much of stock momentum; speaks against requiring strength against the sector"
  - "Jegadeesh, Livnat 2006, Revenue surprises and stock returns (search summary read): FOR hint 1. Drift after large revenue surprises"
  - "Avramov, Cheng, Metzker 2023, Machine learning vs. economic restrictions (search summary read): AGAINST a tradable gain. The gains of learned rules sit in stocks that are hard to arbitrage"
role: alpha
universe: "members of the S&P MidCap 400 and SmallCap 600 lists that were public on the day (holdings of IJH and IJR), one share class per company, price at least 5 USD and median dollar volume of 63 sessions at least 5 million USD on data to the day before, a sector label from an earlier filing"
dataset: "ext/us_panel [us_panel@0d9b2563, built from alpaca_daily@57e2efb8 and daily@705ab3f5]; market line from IJH and IJR in the same panel; sector and company number from ext/us_smid_universe; sales from ext/sec_fundamentals (ZipLime company-fundamentals) [sec_fundamentals@f1dd57c7]"
dev_start: 2017-01-03
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication: []
benchmark: "a random eligible member on the same day (e1); members of the same 12-1 momentum fifth (e2); market line 40% IJH and 60% IJR"
factors: []
headline: grid_average
grid: {}
costs: {bps: 15, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "none: an event study, no book is built"
max_tier: C
falsified_if:
  - "the owner's central claim on this universe (stocks that have just begun to beat their sector and the market over three months go on to beat a random member over the next six): refuted if the wide 95% interval of test S4 ends below +1.0 point, or if S4 is contradicted. If S4 is neither refuted nor confirmed, the claim counts as not shown"
  - "the claim adds nothing to plain momentum: S4 is confirmed and S5 is not"
  - "the three hints of the earlier maps were chance: none of S1, S2 and S3 is confirmed"
  - "the onset does not help to find the later winners: after a three-month onset the share of later best-5% stocks is not above that of all stocks beyond the noise range, or the share of later worst-5% stocks is raised by as much"
  - "updating the settings adds nothing: neither yearly, quarterly nor monthly re-estimation beats the fixed value with an interval above zero, for any of the four settings"
---
# x_rs_smid_map: the same questions on smaller companies, with those that disappeared

**Status.** Exploratory line, no tier (C is the lowest the bench accepts). Part 1 is confirmatory in form: five tests, written
down before any return was computed. No return, spread or other outcome of a real price was computed for this plan; the counts below come
from lists, dates, filings and signal states.

**Question.** Two maps on S&P 500 members found nothing beyond momentum and volatility, and advised asking again on smaller
companies with their dead names, with the questions fixed first. That is this map. The owner's idea: find early the stocks that have
begun to beat both their sector and the market and whose relative line keeps rising; say how much and how long they go on; say whether
the settings must be estimated again, and how often. A low hit rate with few large winners is acceptable to him, so means decide, not hit rates.

**Closest entries.** `x_rs_onset_map`, `x_rs_filter_map` (same line), `sector_rel_resid_mom`, `mom_div`, `earn_reaction`. New: other
companies, prices for those that were bought or failed, and what a holder got at the end.

**Prior.** Confirmed: S1 0.10, S2 0.05, S3 0.10, S4 0.10, S5 0.05. The owner's claim refuted 0.35, contradicted 0.05. Updating beats the fixed value 0.05.

**Not blind.** The hints were picked with hindsight on S&P 500 stocks up to 2021, and this map uses 2017 to 2021, the same market years on other
companies. `earn_reaction` and others have read some of these small stocks. What nobody on the desk has read is the relative-strength
question on this universe, and any outcome of its dead names.

## 1. Universe, period, data

*Panel.* `quantdesk.us_panel.load(["sp400", "sp600"])`; closes are total-return levels for signals and returns, `price` and `dollar_volume` serve the
floor. The data begin on 4 January 2016, so a signal needing 252 sessions starts on 3 January 2017; onsets need 63 more and start in April 2017.

*Development:* signals from 3 January 2017, every outcome window ends by 31 December 2021. *Locked and unopened:* 3 January 2022 to 11 December 2026. The
loader refuses any later end before it opens a file. The run stops if the store no longer holds the three data versions of the front matter.

*Eligible on t:* on a list public by then; the more traded share class of its company; last price of t-1 at least USD 5 and median dollar
volume of the 63 sessions to t-1 at least USD 5 million; a dated sector label; at least 250 closes in the 253 sessions to t; the close of t not
marked `suspect`. **Why this floor:** the desk's cost check measured spreads of small stocks from USD 5 and USD 5 million upwards; below it no measured cost exists.
It uses t-1, so that a fall on t cannot take a stock out of that day's averages. A fill needs an unmarked close on t+1.

*When a series ends.* On the day after the last close the holder gets the table `by_reason_v1` of the panel (what a deal paid where known, 0 for
quiet or good-standing ends, -55% for distress, -30% unknown), then the market. Beside it `flat_30` and `strict_v1`.

*Market line.* Headline: 40% IJH and 60% IJR, reset daily (400 and 600 names). Second line: equal weight of the members tradable the day before.
The market enters the signals and f^M; in e1 and e2 it cancels, apart from money left after a series ended.

*Sector.* The label of the public list, built from the SIC code in the company's filings, counted only if a filing dated **before** the list states it.
Dead companies have labels because they filed while they lived: no label of today is used. Labels resting on a later filing (0.1 to 0.6% of rows a year)
count as none. Eleven sectors in use.

*Sales growth.* As in the second map: ZipLime `fundamentals_wide`, quarters, last value filed, counted from the session after the acceptance day
in New York; growth on the year of the latest quarter against that of the quarter before; latest quarter at most 200 days old.

*Coverage* (mean of month ends; "gone" = the series ends by 31 December 2021):

| Year | On a list, priced | One class | Above floor | with sector | with sales | Eligible | Gone, above floor | with sector | with sales |
|---|---|---|---|---|---|---|---|---|---|
| 2017 | 983 | 980 | 783 | 778 | 730 | 768 | 140 | 139 | 125 |
| 2018 | 978 | 975 | 804 | 799 | 750 | 794 | 113 | 111 | 102 |
| 2019 | 967 | 964 | 768 | 764 | 727 | 758 | 64 | 64 | 60 |
| 2020 | 960 | 958 | 770 | 767 | 731 | 767 | 37 | 36 | 34 |
| 2021 | 961 | 959 | 829 | 826 | 773 | 823 | 17 | 17 | 15 |

Sector labels reach 99% of the dead names, so they need no special handling. Smallest sector on any month end: 13 names. 250 series end by 2021. The
action feed gives reasons only from July 2020 (56 deals, 54 with a known payment); for most of the others the reason is read from the last prices: 105 quiet ends, 50 in good standing,
32 in distress, 7 unknown.

## 2. Lines, states, events

Exactly sections 2 and 3 of `x_rs_onset_map.md`, same code: line M against the market, line S against the other eligible stocks of the sector, state R (z
of at least 1 over L sessions on **both** lines), onset (true on t, false and computable on each of the 63 sessions before), 10-day slope of both lines above zero.
Fill at the close of t+1, a signal on closes to t.

## 3. Readings

f^M = holding return minus the market's. **e1** = f^M minus the mean over all eligible stocks of the day. **e2** = f^M minus the mean over the
other stocks of the same 12-1 momentum fifth. New: **e_vol**, against the same fifth of own volatility (residual deviation on the market line, 252
sessions), and **e2_vol**, against stocks of the same momentum fifth and the same volatility fifth. Unit of evidence: the calendar month, as before.

## 4. Part 1: five tests, fixed now

All over 126 sessions, all with the direction "above zero" and the threshold **+1.0 point in 126 sessions**.

| Test | What is measured | From |
|---|---|---|
| S1 | month end, state R true over 126 sessions: e2 of stocks whose sales growth is rising minus e2 of those whose growth is not | hint 1: +2.6 (0.9 to 4.2) |
| S2 | 21 sessions after a three-month onset: e2 of stocks whose 10-day slope of both lines is above zero minus e2 of the others | hint 2: +1.6 to 2018, +3.1 in 2019 to 2021 |
| S3 | month end, state R true over 126 sessions: e2 | hint 3: +0.5 to 2018, +2.1 in 2019 to 2021 |
| S4 | three-month onset: e1, against a random member the same day. **The owner's central claim** | first map: -0.4 |
| S5 | three-month onset: e2, against the same momentum fifth | first map: -0.4 |

*Why one point.* A round trip costs 0.30 to 0.40 points at the desk's rate, 0.60 to 0.80 at double. An advantage under one point in six months would
hardly survive real trading. *Why five and not eight:* each further test makes the others harder to pass, and five years carry few.

Expected events (signal states and calendars only):

| Test | Events | Months | "Yes" | Of companies gone by 2021 | Series ends inside the window |
|---|---|---|---|---|---|
| S1 | 4,313 (203 more without sales) | 54 | 2,529 | 439 | 171 |
| S2 | 2,628 | 51 | 1,141 | 271 | 75 |
| S3 | 4,516 | 54 | - | 469 | 188 |
| S4, S5 | 2,718 (41 more without a fill) | 51 | - | 285 | 69 |

## 5. Statistics of part 1

*Placebo runs, 2,000.* S1, S2: the second map's method. Events and returns stay, each event takes the answer of another stock of the same base and year. S3 to
S5: the first map's method. Each stock's events go to a random stock of its sector and year. Seed 20261226.

*p, one-sided, above zero.* The larger of (a) the share of placebo runs at or above the estimate and (b) the p of the month-block
bootstrap. An estimate not above zero has p = 1: the sign counts from zero. Reason for the larger one, found on made-up data before this was
written: random stocks do not move together as recent winners do, so (a) alone gave S5 9.3% small p-values where winners move strongly together.

*Family.* Benjamini-Hochberg at 10% over the five. *Interval.* "Wide" = estimate plus and minus 1.96 times the larger of the two error measures. The
bootstrap interval is shown beside it and is known to be too narrow.

*Verdicts.*
- **Confirmed:** passes Benjamini-Hochberg, estimate at least +1.0 point, still above zero without its best calendar year, and above zero against stocks of the
  same volatility (e_vol for S4, e2_vol for the others).
- **Contradicted:** below zero, and p in that direction at most 0.05. **Refuted:** the wide interval ends below +1.0 point. **Open:** the rest.

*Shown beside each test, no verdict:* the estimate in each volatility fifth; the share of events among the best **and** the worst 5% of the day; by
year; 63 and 252 sessions; `flat_30` and `strict_v1`; the equal-weight market line; no floor; events in the S&P 400 and in the S&P 600; marked falls counted at the
market's return.

**Noise check on made-up panels** (150 of each kind, 1,100 stocks, 2016 to 2021, unequal volatility, a crisis, series that end). Share of p below 0.05,
limit 8%: 2.4% in the usual panels, 4.3% where winners move strongly together (highest single test 6.0%); with the placebo p alone 3.5% and 6.1%. Panels with at least one false confirmation: 4% and 6%. The wide interval covered zero in 96% and 93%. "Contradicted" came out for S4 in 5% and 10% of panels without any effect: a verdict of that kind needs the by-year figures beside it. The run does not start above the limit.

## 6. Power, stated before the run

**Power is poor.** Five years give 54 signal months whose six-month windows overlap: about nine separate half-years. One of them is the crash of 2020.

Share of made-up panels in which a true effect of that size would have been confirmed (150 usual panels / 150 with strongly moving winners):

| Test | Error of the estimate, points | 1 point | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| S1 | 1.6 / 1.6 | 4 / 4% | 13 / 13% | 33 / 31% | 57 / 53% | 75 / 79% | 90 / 87% |
| S2 | 1.5 / 1.5 | 8 / 9% | 24 / 23% | 55 / 49% | 75 / 74% | 89 / 90% | 95 / 95% |
| S3 | 0.9 / 1.1 | 17 / 17% | 53 / 49% | 91 / 80% | 99 / 97% | 100% | 100% |
| S4 | 0.6 / 0.9 | 31 / 27% | 87 / 75% | 100 / 97% | 100 / 99% | 100% | 100% |
| S5 | 0.6 / 0.9 | 31 / 31% | 87 / 74% | 99 / 93% | 100 / 99% | 100% | 100% |

These figures come from made-up panels and are probably too kind: real winners move together in bursts. Scaling the intervals of the two earlier maps to 51 to 54
months gives errors (a judgement, not a measurement) of about 1.5 to 2.0 points for S1, 1.2 to 1.7 for S2, 0.9 to 1.2 for S3 and 0.6 to 0.9 for S4 and S5. An effect must be
about 2.9 errors to be found in 8 of 10 cases: **4.5 to 6 points for S1, 3.5 to 5 for S2, 2.5 to 3.5 for S3, 1.7 to 2.6 for S4 and S5, in six months.** The hints were 2.6, 1.6
to 3.1, and 0.5 to 2.1.

So: **if the hints are real and no larger than they looked, this map will most likely leave them open.** "Open" is no evidence against them and none for them. What the map can
do: find a large effect, or refute the owner's claim if the onset does nothing (S4 has the smallest error; with no true effect it is refuted in 34 and 24% of the made-up
panels, usual and strong). To *confirm* a true effect of exactly one point is impossible in more than half the cases, whatever the error.

## 7. Part 2: description, no verdicts

Nothing in this part "holds" or is "confirmed". An estimate is marked "beyond noise" if it lies further from zero than 1.96 times the larger of its two error
measures (200 placebo runs, month blocks). On made-up panels without any effect this happened for 5 to 6% of the cells, 6 to 7% of the contrasts and 5 to 7% of the winner shares (20 panels of each kind); the page prints these shares beside the counts.

1. **The first map's cells:** all 79 entry cells and the momentum rows at 21 to 252 sessions, with e1, e2, e_vol, e2_vol; the 22 contrasts (rising line,
   acceleration). The owner's sentence is filled in for 1, 3, 6 and 12 months.
2. **Exits:** the 56 exit cells. A series that ends is sold on the day after its last close, so a failure counts. Cost per trade by size:
   15 bp a side, 20 below USD 15 million a day, both also doubled (`cost_check.md`, proposal; measured median 3 to 6 bp a side at the close).
3. **Durations:** Kaplan-Meier tables overall, per sector and per year, beside episodes started at random; how often shuffled sector names differ as much.
4. **Winners:** backward, the best 5% of each calendar year 2017 to 2021 (stocks that ended inside the year included): when did each pattern first show, how much
   of the run was left. Forward: of the stocks with the pattern, the share among the later best 5% and worst 5% by 252-session relative return, beside all
   stocks, the same volatility fifth and the same momentum fifth.
5. **Must the settings be estimated again?** Four settings: threshold of z (0.5, 1, 1.5, 2), frame (21, 63, 126, 252), slope window (10, 21, 63, 126), exit
   (fall of 1, 2, 3 units). At each update date (year, quarter or month end) the value with the best mean over all **complete** windows is taken and used for the signals until the next
   date; an outcome window that is still open at the date is not used. Compared with the fixed value (1.0; 63; 10; 2), with the average of all values and with the best value in hindsight,
   on the same months: signals from January 2019 to 1 July 2021, for the exit from January to December 2020 only. About thirty and twelve months: a hint at best.

## 8. Falsifiers

As in the front matter. The first one is the owner's central claim and stands on S4 alone. The fourth and fifth rest on part 2 and are read as description.

*What follows.* S4 and S5 confirmed: a strategy may be pre-registered for the owner's decision, long only, with one locked read. Only a hint confirmed: that hint alone, as its own
plan. Nothing confirmed and S4 refuted: the advice is to close the onset idea for US stocks. Nothing confirmed and S4 open: the advice is that five years cannot
decide it; the locked years should not be spent on it without a further reason.

## 9. Differences from the two earlier maps

- *Eligibility* 250 closes in 253 sessions instead of 380 in 385, because the data begin in 2016. The exponential averages start with the data instead of 379 sessions back.
- *No halves:* five years do not carry two. The guard against one lucky stretch is "without its best year". *No split rule R2, no hole rule R1:* the panel has its own decisions.
- *Dead names* pay their delisting return; before, a series that ended simply moved into SPY. In exit studies the sale is one day after the last close.
- *Ages* (block G) count from July 2017: before, every old spell would look young.
- *p-values:* one-sided and the larger of two, see section 5. *Not run again:* the 17 filters, the minute-bar filters and the learned models.
- The first map's drift test and its test whether good cells stay good have fixed years to 2018 and are left out; durations by year and point 5 of section 7 stand in.

## 10. Data granularity and warnings

*Decided on* daily closes to t, lists and filings public by t. *Filled* at the close of t+1 by a close order placed by 15:50 New York time. Nothing depends on an intraday path.

- **March 2020.** 3,627 of the marked member-days lie in 2020 and 872 in 2019. On a marked day nothing is signalled or filled. Most of the large marked falls were real.
- **Lists before September 2019 are reconstructed** and count from the quarter end itself; later ones from the filing, about 60 days late. Quarter ends only.
- Good standing and quiet ends pay 0 by assumption. A renamed company can end one series and start another: its event then earns the market from that day.
- The floor removes about a fifth of the members, the smallest and least traded: nothing here speaks for them. The floor is in dollars of the day.
- Sales data are a third-party build of SEC filings, not checked against originals; banks often report no revenue line (5 to 7% of eligible stocks have no value).
- Statistics only may be published; no series and no name of a single stock.

**Trials.** 5 tests, 135 described cells, 12 updating forms: 152 register rows. With the parents (231 cells, 697 tests) they count in any later strategy of this line. One run; a rerun after a bug is
marked in the register.

## 11. For whoever runs it

Code `scripts/nl/tests_x_rs_smid_map/`, constants `config/research/rs_smid.yaml`. `run_map.py --check` (made-up panel, whole run), `--stage coverage` (counts), `--stage calibrate` (stored under
`data/store/nl_results/x_rs_smid_map/`), then, after the freeze, `--stage run`. Part 1 is written to disk before part 2 starts. Create the results folder only together with its knowledge-base entry.
