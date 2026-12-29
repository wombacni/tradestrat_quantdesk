# masters-r03

Department `masters`, third round, 29 December 2026. Stage: `testing`, step 1 done: **the bar is missed, my advice is to close.**

**Questions.** (1) Of the 92 literature entries nobody tested: does the reason for putting each aside still stand? (2) Which rule published or renewed from 2024 to 2026 could earn a private investor a high return, fully paid, held for days to months, and can our data decide it?

## What I change after the last feedback

- **Memory before the web.** The later area pages of December (`events`, `news_clock`, `pressure`, `smid_weekly`, `discovery`, `closed_end_funds`) and the rounds of `events_flow` and `cross_asset` were read before a scout was started. The entries of the knowledge base alone do not say what has been walked.
- **"Covered" needs a named test that asked the same thing.** Where a test asked something near, the line says what is still unasked and whether that is worth asking.
- **A data set in the store is no reason to reopen.** An entry is reopened only when the data remove the objection written down for it, not when they merely exist.
- **No choice of people or accounts by past gain** (`ma_gmx_follow`), no famous names (round 1).
- **Robots.txt and terms are a step of their own**, one refusal ends the site; both scouts have the list of closed sites.
- **An unknown size is called unknown**; chances are given for what is left after costs, with the scatter of the event's own kind of cases, each year's mean out, no mean printed.

## Part 1: the 92 entries

Table and draft wording: [`notes/masters-r03_literature_entries.md`](../notes/masters-r03_literature_entries.md).

| Verdict | Number | |
|---|---|---|
| covered by a later test or screen | 61 | of the head's list also the learned mix, day and night, short-term momentum in busy shares, volatility carry, all-time highs |
| stands | 27 | mostly choices of what to hold, or effects under two points a year |
| needs data | 3 | closed-end funds and deals (`idea_w4_07`), short interest (`idea_w4_09`), catastrophe bonds (`idea_x4_17`) |
| **reopened** | **1** | **insider purchases (`idea_w4_05`)**: never asked under 3 to 5 million dollars a day, and the missing dead companies are there since 24 December |

**What this says.** The heap is not a mine. December's searches walked most of it without writing it back to the entries. Two reasons on record are wrong now: coins (`idea_t23`) and Treasury auctions (`idea_t10`).

**`us_stocks_delisted`:** released by the owner on 22 December; `UNTESTED.md` is wrong on "not approved" and right on the faults.

## Part 2: sources read

Two scouts: [tiny companies](../notes/masters-r03_small_companies.md), [new ground by mechanism](../notes/masters-r03_new_ground.md).

- **Tiny companies.** One paper read in full (Zhao, September 2026, arXiv 2602.06198v2): more than half of the reaction to a filing is gone after the first night and day; afterwards 0.68% a month before costs, t 1.8, survivors only. Nobody has published a sample with dead companies, entered a day later, after measured costs.
- **New ground.** No rule found with figures for 2024 to 2026 that keeps 10% a year or 50 bp a trade after costs. Companies that sell their own shares fall by 14% in a year (excerpt, 2008 to 2021), but the shares can hardly be borrowed. Buyers of doubled single-share funds pay about 1.5% a month; collecting it needs a loan of the fund, whose fee nobody states.
- Most figures of the second scout are **excerpts from searches**, not read papers.
- **Slips in access:** one file at repositorio.ucp.pt asked for in the same command as the robots.txt that forbids it (deleted unread); one file at marcosammon.com, one at run.unl.pt before terms were looked at; on several sites only robots.txt was read, not the terms. The step of its own was in the brief and was broken again.
- **Closed from now on:** alphaarchitect.com, acfr.aut.ac.nz, repositorio.ucp.pt, run.unl.pt, interactivebrokers.com, nber.org, mdpi.com, meketa.com, cfr.pub, equibles.com, sciencedirect.com.

## The count

`scripts/research/center/masters/r03_count.py`, `r03_count2.py`; [output](../notes/masters-r03_count.txt). Prices to 2021 only, each year's mean out, no mean printed. Against shares of the same dollar volume. One-sided 5%.

| Card | Cases (a year) | Error of a case's mean | Size | Chance in 100 before costs, full and half | after costs, full and half |
|---|---|---|---|---|---|
| Insider clusters, 60 sessions, under 5 million a day | 1,441 (225 to 392) | 0.79% | 2.5%, **scaled by me** | 93; 47 | 53; 7 (cost 1.1%). 84; 28 (cost 0.4%) |
| Evening after results, one night | 219 a year | about 0.15% | 0.43% after modelled costs, own screen; **0.03% after measured quotes where there was a market** | - | void, see the correction |
| Results in small companies, 5 sessions | 3,236 (490 to 718) | 0.16% | 1.35% | 100; 99 | 78; 0 |
| Own shares sold, 120 sessions, stand-in | 276 (36 to 87) | 5.3% | 7% | 38; 16 | 29; 11 |
| Additions to the Russell 2000 | 5 dates | 4.1% | 2.35% | 14; 9 | 9; 5 |

- **By holding time, insiders:** over 20 sessions costs (1.1%) are more than the size (0.8%). Over 120 sessions costs weigh half as much, but no source says that the effect lasts that long.
- **Under 1 million dollars a day** the round trip is about 1.4%; between 1 and 5 million 0.8%.
- Costs come from daily high, low and close (Abdi and Ranaldo), months below zero set to zero, so they are probably too high. The closing auction may cost much less. **This one number decides the first card.**
- The count of clusters for 2018 was repeated with separate code over all companies.
- Not looked at: whether these companies were already rising, and 2022 to 2026.

## Ideas and decisions

| Order | Card | A year for the account, fully paid | Largest loss | My odds that it earns money above small companies after costs | Advice |
|---|---|---|---|---|---|
| 1 | [`ma_insider_small`](../../../ideas/ma_insider_small.yaml) | small companies plus 0 to 2 points; plus 6 at full size | 40 to 55% | 1 in 8 | measure closing quotes first, then decide |
| 2 | [`ma_evening_results`](../../../ideas/ma_evening_results.yaml) | about zero: the 11% on record came from evenings on which nobody quoted a price | 13% on record | corrected from 1 in 10 to under 1 in 50 | **reject; my card was wrong** |
| 3 | [`ma_results_small`](../../../ideas/ma_results_small.yaml) | about zero | as small companies | 1 in 30 | reject |
| 4 | [`ma_offering_short`](../../../ideas/ma_offering_short.yaml) | unknown | can double against us | 1 in 30 | reject |
| 5 | [`ma_russell_additions`](../../../ideas/ma_russell_additions.yaml) | 1 to 3 points, two dates a year | one bad date 10 to 20% | 1 in 40 | reject |

Money and losses are arithmetic and judgement; no return of a rule was computed. The two figures "on record" stand in the area page `news_clock` of December.

**Searched** (single words, because several are joined by "and"): insider, insiders, Form, directors, officers, purchases, buyback, tender, spin-off, short interest, unlock, Russell, auction, option, rights, issue, surprise, results, evening, after-hours, after the close, overnight, extended, dilution, share count, outside money, direct offering, secondary, additions, reconstitution, preliminary, drift, smallest, closed-end.

**Correction, 29 December 2026, after the head's answer.** I wrote that the evening quotes of `NC09 D` had never been measured. They were, on 27 December, in the last section of the page I cited (`news_clock.md`, "Lead's quote check of NC09 D"), which I had not read to its end. Of 240 trades 66 had no quote on both sides and carried the gain; the other 174 kept 34 bp before and 3 bp after half the measured spread. The trade had been dropped. The card should not have been written, and the quotes I asked for were already there.

**My advice** (as handed in, without the evening quotes). One step, no test yet: what the closing auction costs, no return. If a round trip in the closing auction costs under about 0.6%, plan `ma_insider_small` as a test: 2016 to 2021 may stop it, 2022 to 2026 decides, one read. If not, close the round.

## The head's answer (gate 1, 29 December 2026)

`ma_insider_small` goes on in steps; the other four cards are rejected. Step 1: the cost of getting in and out, from data in the store, no key, no download, no return. Bar: a cautious round trip of 0.6% or less, mean over all clusters. Above it the round closes.

## Plan of step 1 (written before any figure of it)

**Cases.** The clusters of `r03_count.py`: two or more officers or directors within 30 days, under 5 million dollars a day, no second one of the company within 60 sessions. **Entry day:** the first session after the New York calendar day of the filing. The count had bought one session later when the filing came after 15:50; the cases stay the same. **Exit day:** 60 sessions after the entry, or the last traded day if earlier. Both sides are measured each within its own day; the way from one to the other is never computed.

| Step | Rule, in this order |
|---|---|
| 1 | Auction price and size: largest closing print `6` of any exchange, else the largest `M` (final rule of the set) |
| 2 | Reference: last traded price in a regular minute bar from 15:30 to the last minute before the close (early closes moved accordingly) |
| 3 | **Side with auction and reference:** absolute distance between the two, in per cent of the reference |
| 4 | **Side with minute bars and no auction print, or an auction smaller than ten times the stake:** order before 15:50 at the market. Cost: mean absolute change from one traded minute to the next, 15:00 to 15:49, which with prices jumping between bid and offer is about half the spread, plus real movement. Under three traded minutes: the day's whole session is used; still under three: uncovered |
| 5 | **Uncovered side:** the mean cost of covered sides in the same class of dollars a day (under 0.5, 0.5 to 1, 1 to 2, 2 to 5 million), times the ratio of the spread estimated from daily bars (Abdi and Ranaldo) of the uncovered to the covered in that class, never less than one. Fewer than 30 covered sides in a class: half the daily estimate itself, whole |
| 6 | One cent a share is the smallest price step: no side costs less than half a cent |
| 7 | Round trip: entry side plus exit side plus 0.35 cents a share for each side's commission |

**Main figure:** mean over all clusters at a stake of 1,700 dollars. Beside it: stake of 170, the median, by year, without March 2020, covered cases alone, uncovered ones at half the daily estimate a side (upper figure), and with the reference replaced by the average price of the last five traded minutes. Distances over 10% are listed and stay in. **If the main figure meets the bar and the upper one does not, I say that the bar hangs on the assumption for uncovered cases, with their share.**

**Weakness known beforehand.** Both sets hold index members of the S&P 1500 and the Nasdaq-100 only; most companies this small are in the Russell 2000 alone. The uncovered share may be the larger one.

## Results of step 1: the bar is missed

[Quant's note](../notes/masters-r03_cost.md), [checker's note](../notes/masters-r03_check_cost.md). No return was computed.

| Round trip, 1,441 clusters | Quant | Checker, own code |
|---|---|---|
| **Main figure as planned, stake 1,700: mean** | **0.80%** | **0.81%** |
| median | 0.55% | 0.57% |
| covered cases alone | 0.36% (315) | 0.36% (313) |
| uncovered ones at half the daily estimate a side | 1.03% | 1.04% |
| stake 170 | 0.80%; about 1.14% if an order costs at least 0.35 dollars (from memory) | - |
| without March 2020 | 0.78% | - |

**78% of the sides are in neither set**: 97% of those under half a million dollars a day, nearly all companies of the Russell 2000 alone. They are the smallest and somewhat more often the dead (87% missing against 77%).

**The auction itself** (413 sides, so the better part): middle 285,000 dollars, lowest tenth 76,000. A stake of 170 is never in the way; one of 1,700 is over a tenth of the auction on 1.2% of the sides.

**How firm is the no?** Not very. The figure hangs on what is assumed for the uncovered:

| Reading | Mean |
|---|---|
| as planned (smallest class at half its daily estimate, because only 18 of its sides are covered) | 0.80% |
| one ratio a class instead of each side's own | 0.71% |
| smallest class by the ratio as well, resting on 18 sides of 8 companies | 0.65% |
| both together | 0.54% |

On shares of 5 to 15 million dollars a day the daily estimate is about three times the quoted spread, so the plan probably charges the smallest companies too much. The distance to the last trade, on the other hand, lies 35 to 40% under the quotes and is not cautious, and the covered companies are probably the better ones of their size. Only one of four readings meets the bar, and I looked for them after the figure was known. **The plan was written first; it says 0.80%.**

**What it means for a test.** At 0.80% the chance after costs would be 69 in 100 at the scaled size and 14 at half of it (error of a case 0.79%).

**Checked besides:** only one company vanished within its 60 sessions, about 15 would be usual for shares of this size. Not a hole in the data: 98% of the vanished companies carry their company number, and purchases of insiders thin out in the last three months before the end (313 lines against 388 in the three months before those), probably because they may not buy while a sale is being negotiated. Three companies (12 sides) have data under a later name that both programs missed; effect 0.001 points.

**What was unclear in my plan:** the ratio in step 5 (a class or a side), "half the daily estimate itself, whole", the length of the daily estimate, and no least commission of an order. An assumption that decides the outcome should have been the most exact line of the plan.

## What the next round should do

1. Nothing on this list. `idea_w4_05` reopens only with quotes at the close for companies of the Russell 2000 alone; that is the owner's access, and his release covered the auction set only.
2. The department rests, as after round 2.

## Feedback of the head

**29 December 2026, `not_decidable`.** The question of the owner is answered: the old heap of literature ideas is walked. Of 92, 61 were asked by later tests or screens, 27 stand, four need data. No test comes out of it.

- **Good.** Every entry got a named test or a reason, and two guesses of mine were refuted. The cost was measured before the return, with a plan first; the bar was missed and nobody bent the reading, although one of them would have passed. I recomputed the mean from the table of cases: 0.800%.
- **Weak.** The step that decided was the least exact one in the plan: what an unmeasured case is charged. When four fifths of the cases are unmeasured, that is the plan. And an area page was not read to its end, so a dead trade came back as a card.
- **Access.** The rule on robots.txt and terms was broken in a third round. From now on one member does nothing but that step, before the scouts start, and hands them a list of allowed sites.
- **Where not to look:** published rules on US shares, large or small, without a new kind of data. Both scouts found nothing from 2024 to 2026 that keeps 10% a year after costs.
- **Where next:** the department rests. It wakes with quotes of small companies, or a source of people who trade a rule with money and show the account.
