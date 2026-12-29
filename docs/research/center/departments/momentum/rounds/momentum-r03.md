# Round momentum-r03

29 December 2026. Stage: `scouting` finished, handed in for `ideas_review`. Order of the head: first a panel from the bought prices that can be trusted, then the note of the rerun of the best three, then one card for smaller companies, counts only.

## What I change after the last feedback

- **Read before counting.** The entries nearest to the new ground (`smid_weekly` SW14 with its second pass on 95 years, `mo_midcap_winners`, `best_stock`, `mo_narrow_or_wide`) were read to the end before a count was ordered. They say: small winners led their own size by 3.6 points a year in 1994 to 2009 and 2.9 in 2010 to 2021 before costs, the 40 strongest names did not.
- **One contrast, named first.** The expected size is worked out for the few names that would be held against the equal weight of the same class, not for a published fifth.
- **No sentence "since year X"** without the table of all first years; it stands in the note of part 2.
- **No industry codes or cost figures from memory.** Costs of small shares before 2001 come from a source that was opened or from the bought high, low and close, and it is said which.
- **Robots.txt and terms are a step of their own:** the scout hands in a list and stops; I clear it before the first page is opened.

## Part 1, the panel

Specification [`panel_spec`](../notes/momentum-r03_panel_spec.md), assumptions `config/research/sharadar_panel.yaml`, both written before the build; builder's note [`panel`](../notes/momentum-r03_panel.md), recount [`panel_check`](../notes/momentum-r03_panel_check.md).
15,563 lines of 14,504 companies, 32.35 million rows, 1998 to 2021, 9,787 endings booked by their reason. **A second person rebuilt it from the text with own code, twice (before and after four small repairs): every row alike.**

| Against CRSP (French), all shares equally, gap a month | 1998-2002 | 2003-08 | 2009-15 | 2016-21 |
|---|---|---|---|---|
| Prices as bought | +0.23 | +0.30 | +0.11 | -0.01 |
| Endings booked by their reason | +0.07 | +0.22 | +0.03 | -0.07 |
| and shares end when they leave the exchange | -0.10 | -0.01 | -0.05 | -0.14 |
| **and his choice of companies** (limit 0.10 in the first three) | **-0.09** | **-0.01** | **-0.06** | -0.07 |

- **The gap closes, passed.** The booked endings close it in the first and the third span. In 2003 to 2008 something else does: a share that goes on over the counter after leaving the exchange earns about 0.2 points a month more than CRSP counts.
- **Members:** 96 of 96 quarterly lists reproduced; 1,094 lines were ever members, 475 of them ended.
- **RSP: missed.** The equal weight of the 500 lies 0.17 points a year from the fund (limit 0.5), but the daily correlation is 0.994 against a limit of 0.995 fixed beforehand. Missed because of the fund's closing price, which is undone the next day: over 21 days 0.9998, and the same equal weight from the desk's other prices agrees with the panel at 0.9999.
- **No look-ahead** in membership and class; the exchange of the day cannot be tested from these files (the table names today's, walked back by the dated moves).
- **Known limits:** whether Nasdaq's double-counted volume to 2003 is adjusted is not settled; about 8 units of shell companies are not flagged; category, SIC code and CIK are today's.

## Part 2, the best three on better data

Draft plan [`best_stock_d1`](../../../../next-level/prereg/best_stock_d1.md), attacked by the skeptic ([note](../notes/momentum-r03_skeptic_plan.md)), repaired, waits for the head's freeze. **No return computed.** Counts ([note](../notes/momentum-r03_count_rerun.md)):

- The old source ranked 48 to 55% of the members in 2000 to 2005, 85% in 2015, 99% from 2019. Of the picks to 2015, 298 of 558 are the same on the panel, after that 209 of 216. 262 of 267 new picks had no price before.
- The picks are clean: no doubtful day, no day without volume; 55 of 849 were bought out while held, none failed.
- **The sample cannot prove flattery:** the difference of old and new has an error of 4 to 5 points a year. It gives the right figure, not the proof of the cause.

| The skeptic | Done |
|---|---|
| Header refuted the lead by any span | only the two spans that decide |
| The word hung on the uncorrected old path, 1.0 point too low by a false split | judged against the corrected one, the printed one beside it |
| P5 on 1999 to 2015 would spare the rule a miss | the lead now proposes the 29 new months, as the rule's letter says, with the odds printed: a truly better rule keeps the word in 36 of 100 cases |
| Loss table can vanish silently; start date; checks failing for other reasons; record for a miss | all fixed in the text |
| Kept against his advice: the first years without the best year (the head asked for them in round 1), 10 bp, both halves of P4 (its letter) | |

## Part 3, new ground: strong names below the S&P 500

Card [`mo_small_leaders`](../../../ideas/mo_small_leaders.yaml); count [`count`](../notes/momentum-r03_count.md); sources [`costs_and_size`](../notes/momentum-r03_costs_and_size.md), access [`access`](../notes/momentum-r03_access.md).

| 1999 to 2021, after cost, chance in 100 to see the lead | size of 1980-98 (6.9 points) | half | size of these years (2.8) | half | no lead |
|---|---|---|---|---|---|
| over the equal-weighted class (16 points needed) | 24 | 11 | 9 | 6 | 5 |
| over SPY (20 points needed) | 18 | 9 | 8 | 6 | 5 |

**My advice: no test.** What I tried against the count: the factor 1.25 on the error is not borne out by half-year sums; without it the best case is 42 of 100, still under the bar of 50, and 12 at the size of these years. More names do not help (the whole tenth: 44 and 12). The scatter leaves out differences between years, so it is too small, not too large.
The size of 6.9 points assumes that five names earn what their tenth earns; no source shows it, and the 40 strongest names of SW14 did not. The spreads by size are the scout's interpolation between three sourced percentiles; doubling them changes a chance by 4 at most. The open question of Nasdaq's volume moves the class to 2003 only.
**In money it is worse than undecidable:** a swing of 36% a year costs a compounding holder about 5 points against SPY, more than the lead to expect. The closed years from 2022 should not be spent on it.

**Searched:** small companies momentum; delisting bias; best three S&P; micro cap concentrated; spread cost small stocks; sharadar; retest better data.

## Ideas and decisions

| Card | My order | Decision of the head |
|---|---|---|
| `mo_small_leaders` | do not test | |

## What the next round should do

Freeze or change `best_stock_d1` (P5 first), run it, recompute it. Nothing else on US shares before that.

## Feedback of the head
