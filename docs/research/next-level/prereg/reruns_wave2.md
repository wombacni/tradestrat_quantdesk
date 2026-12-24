---
id: reruns_wave2
title: "Reruns on better data, wave 2: two sector-relative records with the companies that disappeared, and the reused-ticker fault measured on two earnings books"
team: "lead (design by a test agent), on the owner's standing rule of 24 Dec 2026 and open point 11 (docs/WORKPLAN.md); protocol amendment A16"
published_evidence: []
role: alpha
universe: "as in each parent: S&P 500 members as of each date (sector_rel_resid_mom_d1, sector_rel_high_leaders_d1); US companies with a results release, trading USD 5M to 100M a day (earn_reaction_d1, pre_announce_d1)"
dataset: "the side reads below; nothing is developed here"
dev_start: 2017-01-04
dev_end: 2026-12-11
locked_start: 2026-12-14
locked_end: 2026-12-31
replication: []
benchmark: "SPY; the two earnings books also equal weight of their members at the book's exposure"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "as in each parent"
max_tier: C
side_reads:
  - {name: sector_rel_resid_mom_d1_old, start: 2017-02-02, end: 2026-12-11, dataset: "data/store daily stocks and meta/sp500_membership.csv, as the parent reads them [daily@705ab3f5]; sector labels meta/universe.csv [2d036751ff4ad7a4]; T-bill [rates@31550498]"}
  - {name: sector_rel_resid_mom_d1_new, start: 2017-02-02, end: 2026-12-11, dataset: "the old data of this rerun [daily@705ab3f5] [2d036751ff4ad7a4] [rates@31550498], plus ext/us_panel for members without a store price [us_panel@0d9b2563, built from alpaca_daily@57e2efb8; identity check against us_stocks_delisted@720612c3]; their sectors from the same panel's quarterly lists"}
  - {name: sector_rel_high_leaders_d1_old, start: 2017-01-04, end: 2026-12-11, dataset: "data/store daily stocks and meta/sp500_membership.csv, as the parent reads them [daily@705ab3f5]; sector labels meta/universe.csv [2d036751ff4ad7a4]; T-bill [rates@31550498]"}
  - {name: sector_rel_high_leaders_d1_new, start: 2017-01-04, end: 2026-12-11, dataset: "the old data of this rerun [daily@705ab3f5] [2d036751ff4ad7a4] [rates@31550498], plus ext/us_panel for members without a store price [us_panel@0d9b2563, built from alpaca_daily@57e2efb8; identity check against us_stocks_delisted@720612c3]; their sectors from the same panel's quarterly lists"}
  - {name: earn_reaction_d1_old, start: 2019-01-02, end: 2026-12-11, dataset: "data/store daily stocks [daily@705ab3f5]; ext/us_stocks_delisted [us_stocks_delisted@720612c3]; ext/sec_fundamentals ZipLime earnings-calendar [4cb9ecfb8caf87c3], security-master [75185af3f1dbe8d9], sec-8k-events [34284c2c8c151861]; T-bill [rates@31550498]"}
  - {name: earn_reaction_d1_split, start: 2019-01-02, end: 2026-12-11, dataset: "the old data of this rerun, reused tickers cut: data/store daily stocks [daily@705ab3f5]; ext/us_stocks_delisted [us_stocks_delisted@720612c3]; ext/sec_fundamentals ZipLime earnings-calendar [4cb9ecfb8caf87c3], security-master [75185af3f1dbe8d9], sec-8k-events [34284c2c8c151861]; T-bill [rates@31550498]"}
  - {name: earn_reaction_d1_new, start: 2019-01-02, end: 2026-12-11, dataset: "ext/us_panel for the companies it has [us_panel@0d9b2563, built from alpaca_daily@57e2efb8], else the old data: data/store daily stocks [daily@705ab3f5]; ext/us_stocks_delisted [us_stocks_delisted@720612c3]; ext/sec_fundamentals ZipLime earnings-calendar [4cb9ecfb8caf87c3], security-master [75185af3f1dbe8d9], sec-8k-events [34284c2c8c151861]; T-bill [rates@31550498]"}
  - {name: pre_announce_d1_old, start: 2019-01-02, end: 2026-10-30, dataset: "data/store daily stocks [daily@705ab3f5]; ext/us_stocks_delisted [us_stocks_delisted@720612c3]; ext/sec_fundamentals ZipLime earnings-calendar [4cb9ecfb8caf87c3], security-master [75185af3f1dbe8d9], sec-8k-events [34284c2c8c151861]; T-bill [rates@31550498]"}
  - {name: pre_announce_d1_split, start: 2019-01-02, end: 2026-10-30, dataset: "the old data of this rerun, reused tickers cut: data/store daily stocks [daily@705ab3f5]; ext/us_stocks_delisted [us_stocks_delisted@720612c3]; ext/sec_fundamentals ZipLime earnings-calendar [4cb9ecfb8caf87c3], security-master [75185af3f1dbe8d9], sec-8k-events [34284c2c8c151861]; T-bill [rates@31550498]"}
  - {name: pre_announce_d1_new, start: 2019-01-02, end: 2026-10-30, dataset: "ext/us_panel for the companies it has [us_panel@0d9b2563, built from alpaca_daily@57e2efb8], else the old data: data/store daily stocks [daily@705ab3f5]; ext/us_stocks_delisted [us_stocks_delisted@720612c3]; ext/sec_fundamentals ZipLime earnings-calendar [4cb9ecfb8caf87c3], security-master [75185af3f1dbe8d9], sec-8k-events [34284c2c8c151861]; T-bill [rates@31550498]"}
falsified_if:
  - "for a sector-relative record: the new-data path is not at least 1.0 percentage point a year below the re-executed old path, or its excess Sharpe ratio is not at least 0.05 lower; then the claim that missing dead names flattered this record is falsified for the years and names tested"
  - "for pre_announce: cutting the reused tickers moves the one-year cell by more than 0.5 percentage points a year; then the statement of its result file (at most about 0.5 points) is falsified"
---
# reruns_wave2: two sector-relative records, and the reused-ticker fault measured

**Two questions.** (a) Did missing dead companies flatter `sector_rel_resid_mom` and `sector_rel_high_leaders`?
(b) What did the reused-ticker fault, found after the read of `pre_announce`, do to that record and to `earn_reaction`,
and what do both books earn on the checked panel? Nothing is tuned and no rule is new. Words, thresholds, bootstrap, panel
and identity check of index members are those of `reruns_wave1`; differences are listed at the end.

**Why (a) at all.** Both records trailed their benchmark clearly: excess Sharpe ratio 0.82 and 0.75 in 2013 to 2021
against about 1.00 for SPY. The standing rule asks for records that beat or narrowly trailed. They are rerun because the
work plan names them. The rerun can only tell whether the gap to SPY was flattered, not whether the rules are good.

**Why (b).** It is no performance rerun under the standing rule (both books failed clearly). It is the measurement that
open point 11 left over (`docs/WORKPLAN.md`, housekeeping of 24 Dec 2026).

**What this cannot do.** Every year has been read before, by these rules. It cannot raise a tier or open a paper book; it
can lower trust in a record (amendment A16). The locked period in the front matter lies after the data; nothing opens it.

**Prior.** "Flattered": 0.10 for each sector rule (over 100 names, so few added ones weigh little). `pre_announce`: 0.75
that the fault alone is at most 0.5 points a year in the one-year cell; `earn_reaction`: 0.90. The sign of C minus B is open.

**Closest earlier entries.** `reruns_wave1` (same method, four momentum records) and the four parents.

## The rules, unchanged

| Rerun | Rule, quoted from its source | Source |
|---|---|---|
| `sector_rel_resid_mom_d1` | "enter z >= theta, exit z < theta_exit; weight min(1/N, cap), rest cash"; z is the 12-1 month return less the sector median, over its tracking error; month end | `config/research/sector_relative.yaml` (b2); `scripts/research_sector_relative.py` |
| `sector_rel_high_leaders_d1` | "within each sector, the top q by relative nearness to the 52-week high, subject to nearness >= near_enter; kept while in the top 2q and nearness >= near_keep" | the same file (b1) |
| `earn_reaction_d1` | "z at or above their 90th percentile and V at or above their median"; "Buy at the close of day 1, sell at the close of day 1 + hold. 30 slots"; headline: average of holds 5, 20, 60 | `prereg/earn_reaction.md` |
| `pre_announce_d1` | "The expected announcers in the top fifth, highest C first (ties by ticker), at most 40", held one month; cells of one and four years of volume | `prereg/pre_announce.md` |

The parents' code is imported. Wraps: the class of the sector rules that reads the store takes a panel instead; the earnings
loader gets four reading functions replaced for path S only.

**Settings of the sector rules.** The record re-chose its settings each year to 2021 and froze them from 2022. B and C both use
the record's own choices, year by year (`folds.json` and `meta.json` of 22 Dec 2026): since 2017 one cell for the first rule,
two for the second. So C minus B holds the data and nothing else. Beside it: the choices the parent's walk-forward makes on each
panel, and, if one in the window differs on the new data, the path with those (`C_chosen_again`), without a reading word.

## Window

| Rerun | Look-back | First signal that can hold a new company | First fill | First return counted | Last |
|---|---|---|---|---|---|
| `sector_rel_high_leaders_d1` | 252 closes | 30 Dec 2016 | 3 Jan 2017 | 4 Jan 2017 | 11 Dec 2026 |
| `sector_rel_resid_mom_d1` | 253 closes | 31 Jan 2017 | 1 Feb 2017 | 2 Feb 2017 | 11 Dec 2026 |
| `earn_reaction_d1` | 252 sessions of events, each with 127 closes | (the locked window) | | 2 Jan 2019 | 11 Dec 2026 |
| `pre_announce_d1`, one-year cell | 12 months of volume ending four months back | (the locked window) | | 2 Jan 2019 | 30 Oct 2026 |
| `pre_announce_d1`, average of both cells | 48 months of volume | 30 Mar 2020 | 31 Mar 2020 | 1 Apr 2020 | 30 Oct 2026 |

The sector rules run from 2000 on both paths and carry earlier holdings into the window. New companies count as sector peers
from spring 2016, once 40 days of volume exist, so signals of old names can differ from then on.

The earnings books keep their parents' locked windows. Before 2019 the old data hold survivors only and would mix two effects.
**The one-year cell is the headline of `pre_announce_d1`**: the fault was found there, and the four-year cell needs volume from
before 2016 until March 2020. The average of both cells is read from April 2020.

## Paths

- **A, the record**: committed daily file (sector rules); saved locked daily paths (earnings books).
- **B, the old data, executed again today**: the parents' loaders, the bench engine. A store series that stops pays 0% in the
  sector rules, as in the record; the parents' own rule in the earnings books (0% after a completed deal, else -55%).
- **S, earnings books only: B with every reused ticker cut** where the first company ended. The later company becomes a series
  of its own; the parents' loader then treats the first one as any series that stops. **S minus B is the fault alone.**
- **C, the new data.** Sector rules: B plus a column of `us_panel` for each member without a store price. Earnings books: the same
  releases, but the panel's series wherever it has the company, living ones included, else the old series, faults included.
  Delisting of panel series: `by_reason_v1`; beside it `flat_30` and `strict_v1`.

**The data effect is C minus B.** In the earnings books it holds four things at once: the fault, another price source, another
delisting rule, and dollar volume as traded (the parents' store part used adjusted close times volume, which later dividends shrink).

## Sectors of the added companies (fixed before the run)

- A store name keeps its label of today from `meta/universe.csv`, on both paths. So nothing about the old names changes.
- An added company takes the SIC sector of the latest public quarterly list of the panel's universe (ZipLime industry
  classification), counted only if a filing dated by then states it, from the session after the list was public.
- That scheme is carried over to the parent's: Technology to Information Technology, Consumer Cyclical to Consumer Discretionary,
  Consumer Defensive to Consumer Staples, Telecom & Media to Communication, the others by name. Shell companies, funds: none.
- Eleven companies without such a label that still traded at the first signal are set by hand from their business (config,
  `by_hand`). Two of them, First Republic and Signature Bank, failed in 2023: leaving them out would have favoured C.
- Whoever has no sector stays out, as in the parent.

*Counts (24 Dec 2026, no rule run).* 118 companies added, the same as in wave 1; member days without a price fall from 119,704 to
4,879. 112 have a sector on some or all member days (113,623 of 114,822 days), 11 of them by hand. Six have none: ADT, CAM, GMCR,
PCL, POM and SNDK, all gone by autumn 2016, before the first signal. **On 586 S&P 500 names that have both labels, the carried-over sector equals the
parent's on 84.9% of member days**: about one added company in seven sits in another sector than the parent would have given it.

## Which panel series belongs to a release (fixed before the run)

A release has a CIK and a ticker. A candidate is a panel series whose prices span day 0. It is used if

1. the quarterly lists give it the release's CIK **and** it carries the release's ticker, it is the only such series, and its
   returns agree with the old series of that ticker wherever both have 20 days while the company reported under it (first to last
   release plus 60 days; tolerances of wave 1: median difference 0.5 points, 95% of days within 2 points); **or**
2. only the CIK or only the ticker fits, it is the only such series, and the returns agree over at least 250 days.

Else the release keeps the old data. The comparison was first made over the panel series' whole life; this counted 78 pairs as
different, NANO among them, because the old ticker was another company later. It was limited to the reporting span after that
count, before any order or return was computed. Closes the panel marks as doubtful give no signal and no fill.

*Counts, releases from 2 January 2019 (earn_reaction_d1 / pre_announce_d1, whose loader starts in 2010).*

| | Releases | |
|---|---|---|
| All | 129,786 | |
| On a panel series | 107,164 / 107,238 | 83% |
| Company not in the panel | 19,162 | 15% |
| Returns differ (46 / 44 pairs; mostly a store file of another company under the ticker) | 416 / 342 | 0.3% |
| Other reasons (no ticker, two series fit, not confirmed, other times) | 3,044 | 2% |
| **Releases that pass the parents' price, size and history floors, old data** | 46,005 | |
| The same on the new data, and how many of them on a panel series | 46,445 / 46,474; 43,996 / 44,025 | 95% |

*Reused tickers.* A gap of more than 20 sessions inside an old series is a cut, unless the same CIK reports under the ticker
on both sides. From 2019 the old data hold 585 / 638 such gaps; 53 / 61 are the same company. 403 / 541 tickers are cut. NANO, PLT
and DICE are among them.

## What is reported

As in wave 1 for every path: return a year, excess Sharpe ratio, information ratio against SPY, largest fall, turnover; for each
difference the points a year and the Sharpe difference with a 95% interval from 10,000 draws of whole months. Earnings books also:
lead over the equal weight of the members at the book's exposure (B, S, C). **Positions**, per cell and path, each in the first kind that fits:

| Kind | Meaning |
|---|---|
| frozen, other company | six or more sessions without a price while held, then the ticker comes back as another company |
| frozen, same company | the same hole, same company: a missing stretch of data |
| wrong company | opened on a release whose panel series has other returns than the old series (verdict "returns differ") |
| past the last trade | the panel's series of the company has ended, the old one goes on (a rename shows here too and is no fault) |

For each kind: how many, which, how many sessions, and what they booked from the first faulty day on, in points a year.

## Reading, fixed now

| Word (C minus B) | |
|---|---|
| **flattered** | at least 1.0 percentage point a year lower **and** excess Sharpe ratio at least 0.05 lower |
| **better** | at least 1.0 point a year higher **and** excess Sharpe ratio at least 0.05 higher |
| **unchanged** | anything else |
| **not tested** | no panel series was ever held |

- *Sector rules.* "Missing dead names flattered the record" is falsified if the word is "unchanged" or "better", supported if it is
  "flattered" and the interval lies below zero, else not shown.
- *Fault.* The result file of `pre_announce` says "roughly 0.5 points a year on the average at most". For the one-year cell the
  limit used here is the same 0.5 points: if S minus B is larger in size, the statement is falsified and the record gets a note.
  For `earn_reaction` the same limit decides whether its sentence "not expected to change" the verdict needs a figure beside it.
- *Verdicts.* Both earnings books failed on falsifiers fixed in advance. If on C a book leads its equal weight by any amount, the
  result says so in its first sentence; the tier stays C.
- *Drift first.* If B and A differ by more than 1.0 point a year, the cause is found and stated before C is read.
- If the word depends on the delisting table, all three are named and the record is "open".

## Where this differs from wave 1

1. A sector label is needed for each added company; it comes from another scheme than the old names' (15% mismatch).
2. The earnings books take the panel for living companies too, not only for missing ones, because the task is the panel's series
   handling, not the missing names. The store therefore does not go first there.
3. Identity uses the CIK, which the index membership files do not have.
4. A path S and a count of faulty positions are new.
5. Four files that belong to no versioned dataset are pinned by their SHA-256 (`pinned_files`).

## Limits

- Ten years at most for (a), under eight for (b). For the sector rules, 2013 to 2016, a good part of the published window, stays untested.
- 15% of releases, mostly companies on none of the four indexes, keep the old series and may keep its faults; the count shows them.
- The volume of a panel series is put on one split basis from its own price steps (more than 15% in a day is a split); a large
  special dividend counts as a split.
- The delisting table is an assumption where no payment is on file. Factors, whole shares and the parents' other books are not repeated.
- The release calendar, SEC filings, membership, funds and T-bill are unchanged, their faults included.

**Trials.** Each rerun counts as one trial in its parent's line. Register rows: about 55 (cells, delisting tables, old and split
paths, equal weights), all with purpose `robustness` under the id `reruns_wave2`, with the rerun's id as hypothesis. Cap 90.

**Code.** `scripts/nl/tests_reruns_wave2/`, `config/research/reruns_wave2.yaml`. The run stops if a data version or a pinned file
differs, if the code is not committed or if this file is not frozen.
