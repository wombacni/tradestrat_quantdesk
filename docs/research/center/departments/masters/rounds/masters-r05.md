# masters-r05

Department `masters`, fifth round, 30 December 2026. Stage: `scouting`.

**In one paragraph.** The cost was too high, but it has not killed a good rule. For the band no gain is visible since its paper came out in May 2024: 1.9% a year *before* costs against 2.6% for the same funds held at equal exposure. That the gain is gone is not shown, 2.6 years are too short for that. Of 44 rows of other rules and screens on these four funds none gets a better verdict at the measured cost. The index over night with the band by day would be expected to trail the funds held. **My advice: close, no rerun, no download.**

**Question.** Rules on the largest index funds were judged at 1 bp a side within the day and 2 bp at the close. The desk's own quotes say about 0.2. What does a cost rule written before any figure make of all of them, and is there anything left to be paid for since the band was published?

## What I change after the last feedback

- **The story goes to the data first** (round 4). Here the story is the head's: "our cost assumption killed a good rule". It breaks if the gain *before* costs is gone since publication, so that is looked at before anything is built on it.
- **One rule for the cost, written before the figures it is used on**, and the same for rules that gain and rules that lose by it.
- What I had seen when I wrote it is said openly: the result page of `intraday_band` with its Sharpe ratios at 0, 1 and 2 bp and its break-even costs (1.9 and 2.6 bp). So the cost rule is not blind. It is built from quotes, prices and fee notices only.

## Searches of the memory

`research_center.py search` with: intraday band; half spread; overnight; reversal close SPY; last half hour; opening range; VWAP; minute SPY QQQ. Nearest: `intraday_band`, `x_cost_check`, `x_overnight_only`, `x_reversal_exit_variants`, `night_day`, `x_intraday_momentum_us`, `open_us_orb`, area intraday IN08, IN09, IN14, IN24, IN35, IN38.

## The cost rule, version 1 (30 December 2026, before any figure of a rule at a new cost)

A side, in bp of the traded value: **H + M + F**. Double: twice the whole sum.

| Part | What | Standing |
|---|---|---|
| **H**, half the quoted spread | cents by fund, part of the day and period (table), divided by the fund's price that day | measured 2018 to 2026 (54 days, five clock times, the *mean*, not the median); 2016 and 2017 and all years before take the 2018-20 cents: **assumed** |
| **M**, the move between signal and fill, and the size of the order | once more H, at least 0.1 bp | **assumed**. The store has neither quote sizes nor fills |
| **F**, seller's fees | SEC fee by date of sale; FINRA's fee a share | sourced |
| Commission | none in the base (as at the desk's paper broker); beside it a row for a broker that takes 0.35 cents a share, at least 0.35 dollars an order | sourced from a search excerpt only |

Half spread in cents, mean (`scripts/research/center/masters/r05_quotes.py`):

| | to 11:00: 2018-20 | 2021-23 | 2024-26 | after 11:00: 2018-20 | 2021-23 | 2024-26 |
|---|---|---|---|---|---|---|
| SPY | 0.64 | 0.97 | 1.10 | 0.57 | 0.69 | 0.78 |
| QQQ | 0.61 | 1.08 | 1.76 | 0.55 | 0.75 | 0.77 |
| IWM | 0.72 | 1.10 | 1.04 | 0.53 | 0.61 | 0.57 |
| DIA | 1.47 | 2.06 | 2.92 | 1.07 | 1.23 | 1.17 |

SEC fee, dollars a million sold: 18.40 to 15 Feb 2016; 21.80; 23.10 from 4 Jul 2017; 13.00 from 22 May 2018; 20.70 from 16 Apr 2019; 22.10 from 18 Feb 2020; 5.10 from 25 Feb 2021; 22.90 from 14 May 2022; 8.00 from 27 Feb 2023; 27.80 from 22 May 2024; 0 from 14 May 2025; 20.60 from 4 Apr 2026 (FINRA notices of 20 Jan 2016, 9 Jun 2017, 7 May 2018, 3 Feb 2020, 21 Apr 2022, 14 Feb 2023, 1 May 2024; the others from search excerpts of SEC orders). FINRA's fee is 0.000166 to 0.000195 dollars a share, under 0.02 bp: charged at 0.000195 throughout.

**Does the half spread come on top of a fill at the next minute's open?** Yes, in full. The first trade of a minute stands on the bid or on the ask by chance, so on average it is the middle; a buyer pays half a spread more. A rule that buys after a rise finds buyers' trades more often than not, so a part may already be in the price: no credit is given. A rule that buys after a fall has the opposite fault (the last price stands on the bid, the bounce flatters it), so there the full charge is needed.
**Auctions.** An order in the opening or closing auction pays no spread, but moves the price and is filled at a price not known when it is sent. No measurement for these funds in the store: the same H + M as in the market at 9:35 and 15:50 is charged. **Assumed.**

### Version 2, after the skeptic (same day, before the list below)

Version 1 stays above as it was written. Changed or added:

- **It is a new estimate made after the result was known, not the repair of a mistake.** `cost_check.md` had the same quotes and said "big index funds, intraday: keep 1" and "lower figures would not by themselves reopen a past result". The registration of the band already had cheaper rows (0.5 bp; a price by the share). On years already read the new cost raises no tier and gives no "Passed".
- **M is a guess, and it decides.** It mixes the size of the order (near nothing for 10,000 to 100,000 dollars: assumed) with the seconds between signal and fill, which nobody here has measured. Every figure of the band is shown at M = 0, H, 0.5 and 1 bp; no word rests on M.
- **10:00 gets its own cell** (cents, 2018-20, 2021-23, 2024-26): SPY 0.75, 1.19, 1.56; QQQ 0.67, 1.25, 2.42; IWM 0.78, 1.28, 1.28; DIA 1.69, 2.53, 4.11. For the band it adds about 0.02 bp a side; the figures below still use the joint morning cell.
- **Before 2016 nothing is measured**, neither spread nor fee. The list shows such windows for orientation; what counts there is the column without any cost.
- **Commission by size of the account** (0.35 cents a share, at least 0.35 dollars): 0.49 bp a side at 10,000 dollars, 0.21 at 25,000, 0.06 to 0.16 from 100,000. With it the base of a small account doubles.

What the rule gives, a side in bp, trades at the close: SPY 0.65 in 2016, 0.36 in 2021, 0.29 in 2026; QQQ 1.10, 0.47, 0.31; IWM 1.03, 0.59, 0.50; DIA 1.31, 0.76, 0.54. **In 2016 QQQ costs as much as the old 1 bp**: a cent weighs more on 105 dollars.

## The fade of the band

Arithmetic on the saved series, before costs (`r05_fade.py`, [output](../notes/masters-r05_fade.txt)). It reproduces the record (0.59, 0.83, -0.24 at 1 bp; 1.28, 1.36 before cost). A first run took the T-bill off twice and is void.

| | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Gain before cost, % a year | 2.8 | 3.6 | 9.7 | 5.4 | 2.6 | 12.7 | 14.3 | 15.6 | 7.1 | 3.6 | 0.1 |
| Ratio | 0.49 | 1.49 | 1.40 | 1.22 | 0.60 | 3.12 | 1.92 | 2.53 | 1.47 | 0.56 | 0.03 |

| | To April 2024 | Since May 2024 |
|---|---|---|
| Gain before cost, % a year | 8.7 | 1.9 (-4.1 to 8.4) |
| Ratio | 1.62 | 0.35 (-0.9 to 1.4) |
| Less the funds held at equal exposure | +5.5 (t 2.9) | -0.7 (-6.6 to 5.7) |
| Cost a side at which nothing is left | 2.7 bp | 0.6 bp |

- **Break or noise?** If the true ratio were 1.2, a stretch this poor comes in 5 of 100 cases, at 1.0 in 10. The drop is 1.27 with an error of 0.71. With a free choice of the date, shuffled days show as large a drop in 3 to 40 of 100 cases, depending on how days are kept together and how near the ends a cut may lie (the skeptic's 41 is the upper end, my checks give 3 to 28 with days kept in blocks). So a break is suggested, not shown.
- **The other reading fits as well:** a modest rule with three great years. 2016 to 2020 had 0.98, no better than the funds held (1.02).
- 9 April 2025 brought 5.4% in one day, more than all days since May 2024 together (4.9%). With a low ratio that is common and proves nothing by itself.
- The paper's own form, which also sells short, still had 1.01 before cost since May 2024 (t 1.6), 0.26 without its five best days. QQQ alone had 0.71, SPY -0.22. Both are choices after the fact and no way out.

**The band at the new cost, by arithmetic on the saved trades of each day** (ratio; `r05_band_margin.py`, [output](../notes/masters-r05_band_margin.txt); the list below uses a straight line and differs by 0.01):

| M | 2016-21 | 2022-26 | Since May 2024 |
|---|---|---|---|
| none | 1.02 | 1.23 | 0.21 |
| H (the rule) | 0.84 | 1.13 | 0.12 |
| 0.5 bp | 0.68 | 0.96 | -0.08 |
| 1 bp | 0.34 | 0.70 | -0.38 |
| *SPY held; both funds held* | *1.00; 1.11* | *0.39 (both)* | *0.67 (both)* |

By A17 the later years would pass P3 at the new cost. P4 asks for no less than SPY in 2016 to 2021 as well, and that is met only with no margin at all.

## The list

Every record and screen found that trades only SPY, QQQ, IWM, DIA, [with all figures](../notes/masters-r05_list.txt) (`r05_list.py`): before cost, at the old cost, at double, at the new one, at twice the new one, the funds held. Carried over in a straight line between the figures on record; no rule was run. "Charged more than twice the new cost" holds at the close for SPY and IWM throughout, for QQQ and DIA since 2017 and 2018; for 1 bp within the day it holds since 2022 or so (new cost 0.45), not before (0.64). They are listed all the same.

| Rule | Years | Charged, bp | Turnover a year | Before cost | Old | Double | New | Twice new | Held |
|---|---|---|---|---|---|---|---|---|---|
| `intraday_band` | 2016-21 | 1 | 331 | 1.27 | 0.59 | -0.09 | 0.83 | 0.40 | 1.12 |
| the same | 2022-26 | 1 | 322 | 1.36 | 0.83 | 0.30 | 1.12 | 0.89 | 0.38 |
| `index_reversal_live` | 2016-21 | 2 | not kept | 0.86 | 0.75 | 0.64 | 0.83 | 0.79 | 1.05 |
| the same | 2022-26 | 2 | not kept | 0.68 | 0.59 | 0.50 | 0.66 | 0.64 | 0.38 |
| `meanrev_etf_opt_1540` | 2016-21 | 2 | not kept | 0.90 | 0.80 | 0.71 | 0.87 | 0.84 | 1.05 |
| `meanrev_etf_opt` | 2011-21 | 2, IWM 4 | not kept | 0.92 | 0.78 | 0.65 | 0.87 | 0.81 | 0.86 |
| `meanrev_index_etf` | 2008-26 | 2, IWM 4 | not kept | 0.50 | 0.30 | 0.11 | 0.42 | 0.34 | 0.55 |
| `vix_term_regime` (0.01 from 2022) | 2010-21 | 5 | not kept | 1.04 | 0.93 | 0.81 | 1.03 | 1.01 | 0.88 |
| `vix_vrp_spy`, `vix_spike_spy` | 2005-21 | 5 | not kept | 0.41, 0.07 | 0.39, 0.06 | 0.38, 0.04 | 0.41, 0.07 | same | 0.57, 0.56 |
| Night only, SPY, QQQ, IWM, DIA | 2010-21 | 2 | 504 | 0.86, 1.13, 1.07, 0.86 | -0.06, 0.30, 0.30, -0.05 | below | 0.53, 0.59, 0.59, 0.15 | 0.20, 0.06, 0.12, -0.57 | 0.88, 1.04, 0.62, 0.80 |
| IN22 night, day left out after an up one, QQQ, SPY | 2010-21 | 2 | 270 | 1.44, 1.07 | 1.11, 0.70 | 0.78, 0.33 | 1.23, 0.94 | 1.01, 0.80 | 1.04, 0.88 |
| IN24, the session in fear (the reversal signal) | 2010-21 | 2 | 48 | 1.08 | 1.01 | 0.94 | 1.04 | 1.01 | 0.98 |
| IN14 gap followed to the close | 2016-21 | 1 | 127 | 0.84 | 0.66 | 0.48 | 0.69 | 0.55 | 0.98 |
| IN34 from 12:30, best of three clock times | 2016-21 | 1 | 31 | 0.82 | 0.69 | 0.56 | 0.71 | 0.61 | 0.98 |
| IN08 trend day | 2016-21 | 1 | 109 | 0.56 | 0.30 | 0.04 | 0.39 | 0.23 | 1.10 |
| IN16 midday fade (three), IN21 out after a break (three) | 2016-21 | 1 | 31 to 140 | -0.62 to 0.34 | -0.79 to 0.19 | lower | -0.73 to 0.24 | lower | 0.98 to 1.10 |

Trend, steady-swing, credit, ratio and put/call rules at the close (EA02, EA03, EA24, EA34, EA66, BG01, BG07) trade 6 to 18 times a year: the cost moves them by 0.01 to 0.07.

**Not in the table, because no figure at two costs is on record:**
- *Dead before cost:* last half hour (`x_intraday_momentum_us`: -0.6 to 1.7 bp a trade, a round trip costs about 1.3), turn of the month, weekdays, expiry week, jobs and price days (difference to other days t -1.0 to 1.0), holidays (ev39), pay day (ev53), VIX settlement and expiry (ev37), IN04, IN10, IN17 to IN19, IN31.
- *Fed days:* about 8 a year, cost is no question there.
- *`open_us_orb`* (QQQ, charged by the share): -0.06 without any cost. *`dip_overlay`:* its lead of 2.0 and 3.2 points a year becomes at most 2.6 and 3.9 without any cost, both within chance. *`turning_point_lev`:* monthly. *IN02, IN11, IN26, IN28:* held funds with few sales or resting on IN24; turnover not kept.
- *Not four funds only, left out:* `meanrev_etf_book`, `reversal_open_funds`, IN01 on 18 funds, IN42 needs sector funds only as a signal (0.66 for 2010 to 2021, two dozen signals a year).
I searched knowledge base, area pages and logs by the names of the funds; a screen that names them nowhere would be missed.

**What it says.** Only three rows pass the funds held at the new cost and not at the old: `meanrev_etf_opt` by 0.01 and the two SPY forms of IN22 by 0.06 and 0.07, which the same share of sessions left out by chance does as well (0.96 and 0.94, free of cost). No verdict changes. Even without any cost the reversal rules of 2016 to 2021 stay below the funds held: they failed on market share, not on cost. What the cost did kill is the night alone; at the new cost it still trails SPY, QQQ and DIA and is level with IWM.

## Further years

[Data request](../../../data_requests/ma_index_minutes_2012_2015.yaml), nothing loaded. HistData.com has minute quotes of both indices from 2010: bid only, no volume, no named origin, hours of those years unknown, terms silent. Dukascopy, the source of the desk's DAX set, has both from about September 2011, but its site's terms forbid programs and building a data base without written consent. No free trade volume was found, so the average price of the day would need equal weights. **I would not load either:** the band has no gain left to confirm.

## Ideas

| Card | In one line | My advice |
|---|---|---|
| `ma_band_true_cost` | the frozen band at the measured cost; about 0.6% a year over T-bills since May 2024 | reject: the arithmetic above is the answer |
| `ma_night_and_band` | index by night, band by day; expected 4 to 6% a year behind the funds held | reject: the band must beat the whole session plus about 3.5 to 5% of cost |

## The skeptic

[Note](../notes/masters-r05_skeptic.md). Cost rule: stands with repairs (done above). Figures of the fade: stand, recomputed. My first reading, "gone since publication", was **refuted as worded** and is replaced by "no gain visible, a break not shown". He did not see the list, the two cards or the table by margin computed after him. One of his figures I corrected: 41 in 100 for a free date is the upper end of a range.

## What the next round should do

Nothing on these four funds. If a later rule on them hangs on less than 1 bp, measure first what the seconds between signal and fill cost; the quotes alone do not say it.

## Feedback of the head

**Verdict, 30 December 2026: useful negative.** The idea was the head's, and it is broken as asked.

- *Good:* the fade was looked at first and by its own figures; the list holds 47 rows and none was left out; the skeptic was allowed to say that the new cost is a second estimate after the result and no repair. The lead took back his own first word ("gone") when it said more than the figures.
- *Weak:* one condition of A17 hangs on a margin for the seconds between signal and fill that nobody has measured. It is said on the page.
- *What stands:* the band made 8.7% a year before costs to April 2024 and 1.9% since, below the funds held at the same exposure. 47 judgements on the four big funds stay as they are, at any honest cost. The owner's running books are not touched by it.
- *Where next:* the department rests.
- *Where not:* the four largest funds within the day; the form with short sales is no way out.
