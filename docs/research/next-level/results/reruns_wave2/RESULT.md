# Reruns on better data, wave 2: two sector rules with the dead names, and the reused-ticker fault on two earnings books

25 December 2026. Plan: `docs/research/next-level/prereg/reruns_wave2.md`, frozen before the first run.
Numbers: `result.json` in this folder.

## Answer

> **Note of 31 December 2026.** Cut at 2021 the same paths show `sector_rel_high_leaders` 1.4 points a year lower (-2.4 to -0.4). The years before 2017 were asked by [`reruns_wave3`](../reruns_wave3/RESULT.md).

**The two sector rules are open: they earn less on the fuller data, and how much depends on an assumption.** With
the main table of delisting payments (what a holder gets when a stock stops trading), `sector_rel_resid_mom` loses
0.6 points a year and `sector_rel_high_leaders` 1.0 points (0.96, just under the line). Both losses are beyond
chance, but below the size the plan calls "flattered". With the harshest table (-30% on every series that ends) both
reach that size, and `sector_rel_high_leaders` does so with a second table too. The plan says such a record is
**open**: here, between "unchanged" and "flattered". Both rules trailed the index fund SPY before and still do.

**The reused-ticker fault (a dead company's ticker taken over by another company, read as a mere gap) was small for
one earnings book and larger than stated for the other.** For `earn_reaction` it is 0.02 points a year. For
`pre_announce` it is 0.8 points a year in the headline cell, above the "at most about 0.5 points" in its result
file. The fault made the book look worse, not better. **Both earnings books still trail their benchmarks on every
path.** No tier or paper book changes (protocol amendment A16).

A rerun is not blind: every year used here had been read before.

## Terms

- **A** is the record as saved. **B** is the old data, run again today. **C** is the same rule on the new data.
- **S** (earnings books only) is B with each reused ticker cut where the first company ended. S minus B is the
  fault alone.
- **Excess Sharpe** is return above T-bills per unit of swing. **Information ratio** is the same measure for the
  difference to SPY.
- "Points" are differences in the average daily return, scaled to a year. They are not the gap between two compound
  returns.
- The three delisting tables are `by_reason_v1` (the main one: what a deal paid, a loss for a failure), `strict_v1`
  (doubtful cases at the worst) and `flat_30`.

## The two sector rules

| Rerun | Window | Return a year B / C | Excess Sharpe B / C | Information ratio B / C | C minus B, points a year [95% interval] | Sharpe difference | Reading by the plan's rules | `flat_30`: points, Sharpe | `strict_v1`: points, Sharpe |
|---|---|---|---|---|---|---|---|---|---|
| `sector_rel_resid_mom_d1` | 2 Feb 2017 to 11 Dec 2026 | 12.2% / 11.6% | 0.58 / 0.55 | -0.24 / -0.34 | -0.6 [-1.1, -0.0] | -0.03 | **open** (unchanged; flattered under `flat_30`) | -1.0 [-1.6, -0.4], -0.05 | -0.6 [-1.2, -0.1], -0.03 |
| `sector_rel_high_leaders_d1` | 4 Jan 2017 to 11 Dec 2026 | 10.8% / 9.8% | 0.60 / 0.54 | -0.39 / -0.50 | -1.0 [-1.6, -0.3] | -0.06 | **open** (unchanged; flattered under `flat_30` and `strict_v1`) | -1.9 [-2.7, -1.2], -0.13 | -1.1 [-1.8, -0.5], -0.07 |

SPY returned 13.9% a year. Both rules have a negative information ratio on every path, so both trail it.

The words were fixed before the run. "Flattered" needs at least 1.0 point a year lower **and** an excess Sharpe
ratio at least 0.05 lower. If the word depends on the delisting table, all three are named and the record is "open".

- `result.json` prints "unchanged" and "claim falsified" for both rules. That word uses the main table only. The
  plan's table rule corrects it to "open". The claim "missing dead names flattered the record" is **not shown**:
  neither falsified nor supported.
- `sector_rel_resid_mom_d1`: the upper end of the interval is just below zero (-0.008 points). Under `flat_30` it
  passes both lines narrowly (1.03 points and 0.055).
- `sector_rel_high_leaders_d1`: under the main table the Sharpe line is passed (-0.06) and the return line is not
  (0.96 points).
- `flat_30` is likely too harsh. In C, none of the ends of held added names is listed as a failure: they are
  deals, deal patterns or names in good standing.
- Return a year under `flat_30` and `strict_v1`: 11.1% and 11.5% for the first rule, 8.7% and 9.6% for the second.
- Largest fall B / C: -37.7% / -37.2% and -30.9% / -30.6%. Turnover is about 2.8 and 6.8 times a year.
- No drift: A and B agree (12.2% and 10.8% a year). No yearly choice of settings changes on either data set.

**Added companies.** C held 78 added names in the first rule (5.6% of name-days) and 86 in the second (6.4%). In
the first, 28 ended while held: 8 stock mergers, 8 deal patterns, 7 cash mergers, 5 in good standing. In the
second, 47 ended: 15 deal patterns, 13 cash mergers, 10 in good standing, 9 stock mergers.

## The two earnings books

Open point 11 asked what it does to `earn_reaction` and `pre_announce` that a reused ticker was read as a gap: the
position stayed frozen and later booked a false jump.

### Faulty positions

A position is faulty if the book was stuck in it, or opened it on doubtful prices. Counts are per cell and path.
Path S has none in any cell.

| Book, cell | Path | Positions | Frozen, other company | Wrong company |
|---|---|---|---|---|
| `earn_reaction`, hold 5 / 20 / 60 | B | 3,255 / 1,677 / 940 | 0 | 1 each: MDXG, from 3 May 2024 (5, 20, 60 sessions) |
| `earn_reaction`, hold 5 / 20 / 60 | C | 3,246 / 1,675 / 946 | 0 | the same |
| `pre_announce`, one-year | B | 3,368 | 3: DICE (Aug 2023 to Sep 2026), NANO (Oct 2019 to Oct 2026), PLT (May 2021 to Aug 2025); 3,624 sessions, -0.6 points a year | 2: CADE (Jan 2022), PRMW (Mar 2020); -0.1 points |
| `pre_announce`, one-year | C | 3,403 | 0 | 3: CADE, GCI (Feb 2020), PRMW; -0.2 points |
| `pre_announce`, four-year | B / C | 3,022 / 2,600 | 0 | 1: PRMW; -0.1 points |

"Wrong company" means the release's panel series has other returns than the old series. The kinds "frozen, same
company" and "past the last trade" are empty everywhere. The MDXG positions moved a headline by 0.02 points at most.
Points are what the positions booked from the first faulty day on. They are not the same as S minus B.

### Paths

The lead is the average daily return above the comparison, scaled to a year. "Equal weight" holds all member stocks
at the book's daily exposure.

| Book, cell | Path | Return a year | Excess Sharpe | Lead over SPY | Lead over equal weight |
|---|---|---|---|---|---|
| `earn_reaction`, average of holds 5, 20, 60; 2 Jan 2019 to 11 Dec 2026 | B | 1.9% | 0.01 | -13.4 | -3.5 |
| | S | 1.9% | 0.01 | -13.4 | -3.5 |
| | C | 2.8% | 0.06 | -12.7 | -3.0 |
| `pre_announce`, one-year cell (headline); 2 Jan 2019 to 30 Oct 2026 | B | 2.3% | 0.12 | -11.5 | -6.1 |
| | S | 3.2% | 0.15 | -10.7 | -5.5 |
| | C | 3.6% | 0.16 | -10.5 | -5.8 |
| `pre_announce`, average of both cells; 1 Apr 2020 to 30 Oct 2026 | B | 12.1% | 0.48 | -5.1 | -2.9 |
| | S | 12.6% | 0.50 | -4.6 | -2.6 |
| | C | 14.0% | 0.54 | -3.3 | -1.5 |

SPY returned 15.6%, 16.9% and 19.4% a year in the three windows. A equals B day by day in both books. The four-year
cell on its own is not reported in `result.json`.

| Book, cell | S minus B, points [95% interval] | C minus B, points [95% interval] | Sharpe difference C minus B | Reading |
|---|---|---|---|---|
| `earn_reaction`, average | +0.0 [-0.1, +0.1] | +0.8 [-0.6, +2.1] | +0.05 | **unchanged** (also under both other tables) |
| `pre_announce`, one-year (headline) | +0.8 [+0.2, +1.6] | +1.0 [-1.8, +3.6] | +0.04 | **unchanged** (also under both other tables; `flat_30`: -0.5) |
| `pre_announce`, average | +0.5 [+0.2, +1.0] | +1.8 [-0.2, +3.8] | +0.07 | open: better under `by_reason_v1` and `strict_v1`, unchanged under `flat_30` (+0.7); within chance |

C minus B in an earnings book mixes four things: the fault, another price source, another delisting rule and
another measure of dollar volume. The one-year figure is 0.97 points, just under the line, and its Sharpe
difference is under 0.05 as well.

The plan names the one-year cell as the headline of `pre_announce_d1` in its text. Its front matter says
`headline: grid_average` for the whole file. This document follows the text, which speaks of this book.

### The statement "at most about 0.5 points"

The result file of `pre_announce` says the fault was "roughly 0.5 points a year on the average at most". The plan
fixed the test on the one-year cell: falsified if cutting the tickers moves it by more than 0.5 points.
It moves it by 0.82 points, beyond chance. **The statement is falsified, and the record gets a note.** On the
average of both cells, from April 2020 only, the fault is 0.51 points, about the stated figure.

For `earn_reaction`, the sentence "not expected to change" the verdict needs no figure beside it beyond this one:
0.02 points a year.

### Conclusion

Neither book leads its equal weight on any path. `earn_reaction` trails both comparisons by a wide margin.
`pre_announce` trails clearly in the one-year cell; its average of both cells is closer (1.5 points behind equal
weight on C), and its interval against SPY includes zero. The fault was negligible for `earn_reaction` and real but
modest for `pre_announce`. It hid some return rather than adding any. Both books stay Tier C.

## Coverage and identity

**Sector rules (S&P 500).** Member days without a price, 2016 to 11 Dec 2026: 119,704 before, 4,879 after.
118 companies added. Of 131 gaps, 80 were confirmed by fund lists and returns, 1 by returns only, 37 by lists only;
6 are not in the panel, 1 was not on the lists of its time, 6 are short holes. Left out: AABA, AGN, ANDV, BHGE,
INFO, MON, PSKY. A sector exists on 113,623 of 114,822 added member days: 110 names on all days, 2 on some, 6 on
none; 11 were labelled by hand.

**Earnings books** (`earn_reaction` / `pre_announce`).

| | Count |
|---|---|
| Releases | 129,786 |
| On a panel series | 107,164 / 107,238 |
| Company not in the panel | 19,162 |
| Returns differ: releases (ticker and company pairs) | 416 / 342 (46 / 44) |
| Companies on a panel series | 5,207 / 5,282 |
| Gaps of over 20 sessions in the old series, of them the same company | 585 / 638, 53 / 61 |
| Tickers cut | 403 / 541 |
| Panel series that end, without a delisting entry | 1,909 / 1,941, none |
| Share of name-days held on a panel series, headline | 97% / 96% |

## Limits

- Ten years at most for the sector rules, under eight for the earnings books. For the sector rules, 2013 to 2016, a
  good part of the published window, stays untested.
- 15% of releases, mostly companies on none of the four indexes, keep the old series and may keep its faults.
- The volume of a panel series is put on one split basis from its own price steps (more than 15% in a day is a
  split). A large special dividend counts as a split.
- The delisting table is an assumption where no payment is on file. Factors, whole shares and the parents' other
  books were not repeated.
- The release calendar, SEC filings, membership, funds and T-bill are unchanged, their faults included.
- **Sector labels of added names come from another scheme.** On names that have both labels, the two agree on 84.9%
  of member days (counted in the plan, before the run). About one added company in seven sits in another sector than
  the parent would have given it. The sector rules compare stocks within a sector, so this touches them directly.
- The reading of both sector rules hinges on the delisting table. More data on what holders of ended series received
  would settle it.

## What follows

- No tier changes (A16). The two sector records keep their verdict (trail SPY) and now carry the note that the fuller
  data lowers them by 0.6 to 1.9 points a year.
- Open point 11 is measured and can be closed.
- A note goes to each parent's line in the knowledge base (`<parent>_d1`), counting as one trial each.
- Nothing changes in the paper books.
