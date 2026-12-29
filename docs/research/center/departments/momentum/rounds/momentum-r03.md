# Round momentum-r03

29 December 2026. Stage: `testing` finished, handed in for `result_review`. Order of the head: first a panel from the bought prices that can be trusted, then the note of the rerun of the best three, then one card for smaller companies, counts only.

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

Plan [`best_stock_d1`](../../../../next-level/prereg/best_stock_d1.md), attacked by the skeptic ([note](../notes/momentum-r03_skeptic_plan.md)), repaired, frozen by the head (P5 judged by January 1999 to May 2001 alone). Counts before the run ([note](../notes/momentum-r03_count_rerun.md)):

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

### Result

**Flattered, and the rule loses "Passed" by P4.** Result page: [`best_stock_d1`](../../../../next-level/results/best_stock_d1/RESULT.md). Run once, after the head had read and released the code.

| Mean of the six starts, 5 bp | Rule, all companies | Rule, old data mended | SPY |
|---|---|---|---|
| June 2001 to 2014: a year; 10,000 became | **3.1%; 15,045** | 13.0%; 52,382 | 5.7%; 21,095 |
| June 2001 to 2021 | **8.8%; 56,954** | 15.3%; 187,379 | 8.7%; 55,568 |
| Sharpe ratio; largest loss, to 2021 | **0.39; -75%** | 0.58; -71% | 0.46; -55% |

- Difference to 2014 -9.9 points a year (-18.1 to -2.3). On the new prices, cut to the companies the old data had, nothing is lost (0.0): it is the missing companies.
- P2 met, **P4 missed** (Sharpe ratio 0.392 against 0.464), P5 met on 29 months, carried by 1999.
- Not shown: that the rule is worse than the fund (gap in the Sharpe ratio -0.35 to 0.19), and that missing companies cost 10 points in general (roughly 4, by many names).
- **I had expected 1 to 4 points** and wrote in the plan that "flattered" was nearly out of reach. The error of the difference was right (4.0 against the 4.2 planned); the size was not.

**The skeptic** ([note](../notes/momentum-r03_skeptic_result.md)): stands with limits. His first point reaches beyond this rule: the old store is a list of survivors, and rules on the extremes of a ranking before 2016 stand on it. I counted the shares again myself (99.6 and 11%, he 98.5 and 13%).
**The recomputation** ([note](../notes/momentum-r03_rerun_check.md)): agrees. Own code from the plan's text, figures written down first: 3.07 and 8.84% a year, all 849 picks alike.

**Slips.** The skeptic's programs printed about 90 picks by name with half-year returns into his own window, some companies more than once; the licence rule allows a single one where a check needs it. Nothing of it stands in a file, and his price caches are deleted. The checker kept daily series and picks in the session's scratch; I moved them to `ext/sharadar/results/best_stock_d1/check/`.
The plan's front matter names 4 January 1999 for a series that begins on the 5th, and says 1.0 point for the mended days (0.83 in this form).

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
| `mo_small_leaders` | do not test | rejected at the count, 29 December 2026 |

## What the next round should do

1. **First the inventory of what else stands on the survivor list,** by reading, not computing: every record on S&P 500 or Nasdaq-100 members with years before 2016, its first year, its share of missing members. `multi_premium` is Passed and holds up to a fifth `mom_div`: that one before the others.
2. **Then the standing rule** (retest on better data) for those that beat or narrowly trailed their benchmark, frozen as here, on the panel; the skeptic's note has the list. A judgement of "1 to 4 points" beside an old figure is no substitute.
3. **No other form of the best three** on these years: window, number and holding time were seen 100 times over. The rule is judged by the months to come.
4. New ground for a high return is not in single US shares picked by past strength alone: the few below the index cannot be decided with these data, the best three of the index brought the fund's money. The panel is worth more for questions with many cases a year.

## Feedback of the head

**29 December 2026, `useful_negative`.** The best three of the past half year were flattered by the companies that had no price: 3.1 instead of 13.0% a year from June 2001 to 2014, and only the index's money to 2021. The word Passed is taken back.

- **Good.** The panel before the rule, the plan before the figure, the old path repeated to the last day. The path cut to the old names is the piece that settles the cause: 13.0% again, so it is the missing companies and nothing else. The second person wrote his figures down first.
- **Said fairly.** "Worse than the fund" is not shown, and ten points are not the general size of the bias. Both stand in the text.
- **Slip.** The skeptic's programs printed picks by name into his window. By the licence that is an excerpt and no table, but it goes beyond our own rule: names only where a check needs them. The briefs of the next rounds say so.
- **My part.** I entered `best_stock` as Passed this morning with the weak point "many companies have no price, which flatters the early years" beside it. A weak point of that size belongs before the word, not after it.
- **Where next.** The survivor list lies under other records too. First an inventory by reading, `multi_premium` first (Passed, up to a fifth `mom_div`), then frozen reruns for those that led or narrowly trailed. No other form of the best three.
