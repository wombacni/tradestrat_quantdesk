---
id: reruns_wave1
title: "Reruns on better data, wave 1: four momentum records with the companies that disappeared"
team: "lead, on the owner's standing rule of 24 Dec 2026 (docs/WORKPLAN.md); protocol amendment A16"
published_evidence: []
role: alpha
universe: "as in each parent: Nasdaq-100 members (mom_rot_ndx100_d1, ndx_leaders_d1), S&P 500 members (mom_rot_sp500_d1, mom_div_d1), as of each date"
dataset: "the side reads below; nothing is developed here"
dev_start: 2016-08-01
dev_end: 2026-12-11
locked_start: 2026-12-14
locked_end: 2026-12-31
replication: []
benchmark: "QQQ for the two Nasdaq-100 books, SPY for the two S&P 500 books; mom_div_d1 also equal weight of its eligible names"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "as in each parent"
max_tier: C
side_reads:
  - {name: mom_rot_ndx100_d1_old, start: 2016-08-01, end: 2026-12-11, dataset: "data/store daily stocks and meta/ndx100_membership.csv, as mom_rot_ndx100 reads them [daily@705ab3f5]; T-bill [rates@31550498]"}
  - {name: mom_rot_ndx100_d1_new, start: 2016-08-01, end: 2026-12-11, dataset: "as mom_rot_ndx100_d1_old [daily@705ab3f5] [rates@31550498], plus ext/us_panel for members without a store price [us_panel@0d9b2563, built from alpaca_daily@57e2efb8; identity check against us_stocks_delisted@720612c3]"}
  - {name: mom_rot_sp500_d1_old, start: 2016-08-01, end: 2026-12-11, dataset: "data/store daily stocks and meta/sp500_membership.csv, as mom_rot_sp500 reads them [daily@705ab3f5]; T-bill [rates@31550498]"}
  - {name: mom_rot_sp500_d1_new, start: 2016-08-01, end: 2026-12-11, dataset: "as mom_rot_sp500_d1_old [daily@705ab3f5] [rates@31550498], plus ext/us_panel for members without a store price [us_panel@0d9b2563, built from alpaca_daily@57e2efb8; identity check against us_stocks_delisted@720612c3]"}
  - {name: mom_div_d1_old, start: 2017-02-02, end: 2026-12-11, dataset: "data/store daily stocks and meta/sp500_membership.csv, as mom_div reads them [daily@705ab3f5]; SPY and style funds [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: mom_div_d1_new, start: 2017-02-02, end: 2026-12-11, dataset: "as mom_div_d1_old [daily@705ab3f5] [etf_daily@64f37c8a] [rates@31550498], plus ext/us_panel for members without a store price [us_panel@0d9b2563, built from alpaca_daily@57e2efb8; identity check against us_stocks_delisted@720612c3]"}
  - {name: ndx_leaders_d1_old, start: 2018-02-02, end: 2026-12-11, dataset: "data/store daily stocks, meta/ndx100_membership.csv and ext/us_stocks_delisted, as ndx_leaders joins them [daily@705ab3f5] [us_stocks_delisted@720612c3]; QQQ [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: ndx_leaders_d1_new, start: 2018-02-02, end: 2026-12-11, dataset: "data/store daily stocks and meta/ndx100_membership.csv [daily@705ab3f5], ext/us_panel for members without a store price in place of the delisted set [us_panel@0d9b2563, built from alpaca_daily@57e2efb8; identity check against us_stocks_delisted@720612c3]; QQQ [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
falsified_if:
  - "for a record: the new-data path is not at least 1.0 percentage point a year below the re-executed old path, or its excess Sharpe ratio is not at least 0.05 lower; then the claim that missing dead names flattered this record is falsified for the years and names tested"
  - "for the group: the claim is falsified for at least three of the four records"
---
# reruns_wave1: the same four rules, with the companies that disappeared

**Question.** Four momentum records beat, or narrowly trailed, their benchmark on price files in which most companies
that were later bought or failed are missing. Did the gap flatter them? The owner's standing rule asks for the frozen
rules to be run again now that `ext/us_panel` holds those companies. Nothing is tuned and no rule is new.

**What this cannot do.** Every year used has been read before, by these rules. A rerun is not blind. It cannot raise a
tier or open a paper book; it can lower trust in a record (amendment A16). The front matter must name a locked period:
it lies after the data used, and this file does not open it.

**Prior.** That a record is "flattered" by the measure below: 0.35 for each five-name book, 0.25 for `mom_div`, 0.15 for
`ndx_leaders`. The last one already priced most dead members from another set. Missing companies were mostly bought out:
their prices jump on the offer and then stand still. A momentum rule may gain from the jump or sit in a dead price.
The sign is open.

**Closest earlier entries:** the four parents. No earlier test ran a rule of the desk with and without the missing
members on otherwise equal data.

## The four rules, unchanged

| Rerun | Rule, quoted from its source | Source |
|---|---|---|
| `mom_rot_ndx100_d1` | "6-1 month return: close[t-21] / close[t-126] - 1", "top_n: 5", "weighting: equal", "buffer: 1.0", "overlay: none", "monthly: last trading day of the month, at the close"; signal one session earlier (lag 1) | `config/paper.yaml`; frozen settings of the record in `history/snapshots/local-2026-12-14/mom_rot_ndx100/meta.json` |
| `mom_rot_sp500_d1` | the same, but "weighting: inv_vol, 1 / 63-day volatility (design answer, not in frozen_params)" | `config/paper.yaml`; `.../mom_rot_sp500/meta.json` |
| `mom_div_d1` | "On each, one of four name lists is renewed with data through F-1; the target is the sum of the four lists at 1/(4n) a name"; "keep a holding while its rank is within 2n"; six cells {raw, raw_plus_residual} x {30, 50, 100}; headline is their average | `prereg/mom_div.md` with C5, C11, C19; `config/research/mom_div.yaml` |
| `ndx_leaders_d1` | "Score = (z_126 + z_252) / 2"; "A held name stays while eligible and on the watch list, else it is sold; free places up to ten go to the best-ranked names"; headline is "the average of the two forms" | `prereg/ndx_leaders.md`; `config/research/ndx_leaders.yaml` |

The code is the parents' own and is imported. The only wrap: the research class of the two rotation books reads the
store itself, so its loading method is replaced by one that takes tables (`tests_reruns_wave1/rules.py`).

The published headline of the two rotation books re-chose its settings every year until 2021. This rerun tests the
frozen settings, the ones the paper account trades. Its old figure before 2022 is therefore the frozen settings' own
path, not the published headline.

## Window

The new data begin on 4 January 2016. A returned company can be ranked only once its whole look-back lies after that.

| Rerun | Closes needed | First signal | First fill | First return counted |
|---|---|---|---|---|
| the two rotation books | 127 | 28 July 2016 | 29 July 2016 | 1 August 2016 |
| `mom_div_d1` | 253 | 9 January 2017 (one list) | all four lists by 1 February 2017 | 2 February 2017 |
| `ndx_leaders_d1` | 505 | 31 January 2018 | 1 February 2018 | 2 February 2018 |

All end on 11 December 2026, the parents' last day. `mom_div` runs from January 2004 as its parent did, so its lists
carry earlier holdings into the window, the same ones on both paths. `ndx_leaders` starts both paths on 1 February 2018
with empty lists, because its old path held names of the delisted set that the new path does not use. In `mom_div` a
returned company has no 36-month residual before 2019; it takes the median, as the parent rules for short histories.

## Three paths

- **A, the record.** `mom_div` and `ndx_leaders`: the saved daily returns, cut to the window. Rotation books: the frozen
  settings through the old simulator with the price corrections and ticker map of the record (commit 4dd87b9),
  compared day by day with the published file from 2022 on, where it holds these settings.
- **B, the old data, executed again today**: the parent's loader, today's corrections, the bench engine. A stopped
  store series gets the parent's treatment (0% for the rotation books, -30% for the other two). B against A shows what
  code, engine and corrections changed. For `ndx_leaders` this comparison uses B0, which starts in 2013 like the parent.
- **C, the new data**: the same membership and the same store prices, plus a column from `us_panel` for each member
  without a store price. The series ends with its last trade; the next day a holder gets what the panel's table
  `by_reason_v1` says (what a deal paid; -55% for a failure). Beside it `flat_30` and `strict_v1`.

**The data effect is C minus B**, in the same engine on the same days.

## Which price, which company (fixed before the run)

*The store goes first.* A member day with a store price keeps it. Reasons: the store is what the records were made on,
so C minus B then holds only the added companies; it reaches back before 2016, so look-backs stay whole; and the two
sources agree on S&P 500 members (25 of 1.25 million days differ by more than 2%). The panel is asked only for a run of
at least 21 member sessions without a store price. Prices of the two sources are never joined into one series.
`ndx_leaders`: the panel replaces the delisted set, whose origin is doubtful and which has no delisting returns.

*Same company.* The membership files hold a symbol, no company name. A panel series is used if
1. it carries that symbol and is the only such series that covers the member days (at least 95% of them, or at most 10
   sessions missing), and
2. it stands under that symbol on at least 80% of the quarterly fund lists of those years, **or** its daily returns
   agree with the delisted set over at least 250 days, and
3. wherever the delisted set has 20 days or more, the returns agree: median difference at most 0.5 points and at least
   95% of days within 2 points.

The second route of condition 2 (agreement of returns in place of the fund lists) was added after the first count
of coverage, when two companies failed on the lists alone; no rule had been run and no return of a book seen.
Anything else is left out, listed and stays unpriced. Closes the panel marks as doubtful give no signal and no fill;
the last close stays.

*Counts on the real data, no rule run (24 Dec 2026).*

| | S&P 500 | Nasdaq-100 |
|---|---|---|
| Member days without a store price, 2016 to 11 Dec 2026 | 119,704 | 28,452 |
| Still without one after the check | 4,879 | 1,566 |
| Companies added | 118 | 30 (28 for `ndx_leaders`, which drops second share classes) |
| Confirmed by lists and returns / returns only / lists only (gaps) | 80 / 1 / 37 | 25 / 1 / 5 |

Left out, S&P 500: AABA, AGN, BHGE (to June 2017), INFO, MON and PSKY are not in the panel; ANDV is not confirmed.
Nasdaq-100: SHPG and VOD are not in the panel; LMCA and LMCK do not cover their months of 2016. No added company has the
returns of another member. Of the 28 added to `ndx_leaders`, 22 had a price from the delisted set before.

## What is reported

For A, B and C: return a year, excess Sharpe ratio, information ratio against the benchmark (the Sharpe ratio of the
daily difference), each ratio with a 95% interval, largest fall, turnover. `mom_div` also against equal weight of its
eligible names, on each path. For C minus B: the yearly difference of the mean net return and the difference of the
excess Sharpe ratios, with a 95% interval from 10,000 draws of whole calendar months, the same months for both paths.
Then: how many added companies were ever held, in how many spells and with what weight; how many of them had no price
at all in the old data; how many ended while held, by reason; C under the two other delisting tables.

## Reading, fixed now

| Word | C minus B |
|---|---|
| **flattered** | at least 1.0 percentage point a year lower **and** excess Sharpe ratio at least 0.05 lower |
| **better** | at least 1.0 point a year higher **and** excess Sharpe ratio at least 0.05 higher |
| **unchanged** | anything else |
| **not tested** | no added company was ever held |

*Why 1.0 point.* It is about a third of the lead that `ndx_leaders` shows over QQQ since 2019 (2.9 points a year), and
adds up to about a tenth of the final wealth over ten years. A smaller gap would not change what the desk says about a
record. The Sharpe condition keeps a mere change of risk from
counting.

*Two questions, two answers.* The word says what happened to this record: the same rule on fuller data earned that
much less. The interval says whether that is more than the luck of a few names. "Flattered" with an interval that
includes zero is written as "lower on the fuller data, within chance". With five names and about ten years only large
effects can lie beyond chance, so this will be the usual case.

*Claim under test: "missing dead names flattered the record".* Falsified for a record if the word is "unchanged" or
"better"; supported if it is "flattered" and the interval lies below zero; otherwise not shown. For the group:
falsified if it is falsified for three of the four. The four books overlap and are no independent votes.

*Drift first.* If B (B0) and A differ by more than 1.0 point a year, the cause is found and stated before C is read.

*The benchmark.* If B leads its benchmark and C does not, the result says so in its first sentence, whatever the word.
If the word depends on the delisting table, all three are named and the record is "open".

## Limits

- Ten years at most. The Nasdaq-100 record before August 2016, the S&P 500 record before that date, `mom_div` before
  February 2017 and `ndx_leaders` before February 2018 stay untested; there the share of missing members was larger.
- Some member days stay without a price (table above), most of them before 2020.
- For 37 and 5 gaps no second price source exists; symbol and fund lists carry the identity alone.
- Membership, T-bill, funds and the store's own prices are unchanged, their faults included.
- The delisting table is an assumption where no payment is on file, mostly before July 2020.
- The parents' other tests (comparison books, replication sets, whole shares) are not repeated.

**Trials.** Each rerun counts as one trial in its parent's line. Register rows: about 65 (cells, forms, delisting tables,
old path), all with purpose `robustness` under the id `reruns_wave1`, with the rerun's id as hypothesis. Cap 80.

**Code.** `scripts/nl/tests_reruns_wave1/`, `config/research/reruns_wave1.yaml`. The run stops if a data version differs, if the
code is not committed or if this file is not frozen.
