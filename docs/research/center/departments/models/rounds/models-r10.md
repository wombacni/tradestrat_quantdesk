# models-r10: is our own door too narrow?

Stage: `scouting`, opened 31 December 2026, 20:00 UTC. Lead: `rc-lead`. **No return of any rule has been computed.** Closed for all twelve, also after a pass: US shares, funds and futures from 2022, coins from 2025.

## What I change after the last feedback

- Round 9 judged rules by arithmetic on saved figures. This round judges the judging: cards that never met a price get one look, chosen by lot and not by me.
- Rounds 5 to 9 stopped at the count. Here the count stops nobody; it only says beforehand what the twelve looks can show together.
- What was settled during the work in earlier rounds (which error, which yardstick, what a month without a trade means) is fixed below for all twelve alike.

**Searched:** `rejected ideas audit`, `false negatives gate power`, `good rules thrown away`, `lottery draw of ideas`, `near miss lottery`. Nearest: `bench_calibration` and `x_bar_power_simulation` (formulas, not ideas), `ml_small_occasions` (near misses that had met a price). A look at rejected ideas by lot: nothing.

## 1. The urn

60 of the 100 cards are in, 40 out: 30 for want of data on open years, 4 refuted by a return, 3 closed or dropped by the owner, 3 without a rule. Table with the reasons and the doubtful cases: [`models-r10_urn.md`](../notes/models-r10_urn.md); the file that counts: [`models-r10_urn.csv`](../notes/models-r10_urn.csv).

## 2. The draw

`scripts/research/center/models/r10_draw.py`. Seed: the id of the **first commit that holds `models-r10_urn.csv`**. Each card gets the SHA-256 of `<commit id>:<card id>`; the twelve smallest are drawn, the other 48 are reserves in this order. The program refuses to draw before the commit and reads the urn from the commit, not from the disk. It runs once; one commit, not amended.

A reserve steps in only when the data for a card turn out to be missing while its sheet is written, before any return; the card, the reason and the reserve are named here.

## 3. The scale, fixed before the draw

**How a look is measured, the same for all twelve.**
- One series: the gain after cost **in each calendar month** on a fixed, fully paid stake, a month without a trade counting as zero; for rules with one decision a year, the year. The first month is the first in which the rule could trade.
- **The figure tested is the lead.** For a book with as much long as short: over T-bills (each side half the money; interest missed on short sales and loan fee charged). For a book that is only long: over the index or list named on the card **at the same exposure to it** (alpha). *This closes a hole in the order: a worthless list of shares held for 23 years is above zero at 5% simply because shares rose.*
- Ratio = mean over scatter of these months, a year. t = mean over its error, months as cases (five-lag correction if positions run longer than a month).
- **Pass = t above the one-sided 5% point of Student's distribution, and the lead over the comparison that hurts above zero** (a point estimate, no proof). The second condition can only lower the number of passes, so the table below is the most that luck gives.
- Cost as measured, upper end of the measurement; double cost beside it, deciding nothing (handbook, rule 7).

**Relation of the looks.** They share years and markets. I give all twelve a common part with correlation 0.1 (0 and 0.3 beside it). With the market taken out of every lead, 0.1 is a cautious guess, not a measurement; the measured one is shown with the results.

**Chances in 100** (`r10_scale.py`, 200,000 made-up worlds, each card with its own open years; middle 12, a quarter under 5; [`output`](../notes/models-r10_scale.txt)). A single good card is seen in 70 of 100 cases at a true ratio of 0.7 and in 84 at 1.0.

| What the urn holds | Passes on average | 0 | 1 | 2 | 3 | 4 or more |
|---|---|---|---|---|---|---|
| nothing, looks unrelated | 0.6 | 54 | 34 | 10 | 2 | 0 |
| **nothing, relation 0.1** | **0.6** | **58** | **28** | **10** | **3** | **1** |
| nothing, relation 0.3 | 0.6 | 66 | 20 | 8 | 3 | 3 |
| nothing, all lose their costs (ratio -0.3) | 0.1 | 92 | 7 | 0 | 0 | 0 |
| nothing, but 3 in 10 ideas were found on these very years | 1.2 | 36 | 31 | 18 | 9 | 6 |
| 10 of 100 good at 0.7 | 1.4 | 24 | 36 | 25 | 11 | 5 |
| 20 of 100 good at 0.7 | 2.2 | 9 | 25 | 29 | 21 | 16 |
| 30 of 100 good at 0.7 | 2.9 | 4 | 14 | 24 | 26 | 33 |
| 10 of 100 good at 1.0 | 1.5 | 19 | 34 | 27 | 13 | 6 |
| 20 of 100 good at 1.0 | 2.5 | 6 | 19 | 28 | 24 | 22 |
| 30 of 100 good at 1.0 | 3.4 | 2 | 8 | 19 | 26 | 46 |

**The words, fixed now.**

| Passes | Word | What it says and does not say |
|---|---|---|
| 0 or 1 | **No sign that the door is too narrow** | 87 of 100 with nothing in the urn, 17 (0.7) or 10 (1.0) with 30 good ones of 100. So a third of good ideas is unlikely; **a tenth cannot be told from none** (60 of 100), a fifth hardly (34 or 25). |
| 2 or 3 | **Open, leaning to yes** | Four times as likely with 20 good of 100 as with none (50 against 12). Not enough to change the door; the next twelve reserves would decide it. |
| 4 or more | **The door is too narrow** | 1 of 100 by luck (3 if the looks hang together more than I think). Even with 30 good of 100 it comes in only 33 to 46 cases, so its absence is no proof. |

**The weak spot, and its rule.** The one thing that can fake a yes is an idea whose source found it on the same years (fifth line: 6 instead of 1 in 100). So each sheet names the years of the source. If at least four open years lie outside them, **only those are the look**; if not, the look is marked "years of the source". Of 4 or more passes at least two must be unmarked, of 2 or 3 at least one; otherwise the word one line higher in the table counts.

**The mean of the twelve ratios.** Headline: weighted with 1 / (1/years + 0.35²), so that a card with 150 years does not decide alone and one with half a year does not shake it (0.35: how far apart I take true ratios to lie). Its error by the same formula with relation 0.1; the plain mean and its error from the scatter of the twelve stand beside it. With nothing in the urn it lies at 0.00, error 0.12; with 20 good ones of 100 at 0.14 to 0.20; at 30 of 100 at 0.21 to 0.30. **It separates no better than the count:** above 0.20 is called above zero, anything between -0.20 and 0.20 says nothing alone. If the rejected cards lose their costs, as the desk believes, it lies near -0.3, and that would be seen.

## 4. The form of a look

One sheet a card, five lines, all twelve in one file `notes/models-r10_sheets.md`, committed before the first look:

1. **Rule:** the simplest faithful form, every step in order, lag 1, one setting. What the card left open is settled by its source, else by the desk's usual choice, never by a trial.
2. **Data and years:** files; the open years this rule has not read; years of the source; marked or not.
3. **Cost:** rate a trade, loan fee, missed interest, each with the desk's measurement it comes from.
4. **The comparison that hurts,** and which of the two kinds of lead is tested.
5. **Pass:** the common rule of section 3, and what would make this look void (fewer than 12 months with a trade, data fault).

Each look runs once. A fault of the program found afterwards may be mended, is said openly and counted as a further look; a poor result is no fault. One row a look in `trials.csv`.


## Word of the head on the urn (31 December 2026, before the draw)

- **The urn is taken as it stands: 60 in, 40 out.** I read all hundred rows. The four doubtful ones outside stay outside, the two step cards on futures stay in: the owner himself asked for that condition to be followed up. I would have been tempted to take out a dozen that look hopeless to me; that is exactly what must not happen.
- **Both additions are confirmed.** The 5% test stands on the lead, not on the plain gain, so that no long-only book passes because shares rose. Looks whose open years are the source's own are marked, and "too narrow" needs two unmarked passes.
- **The words stand:** 0 to 1 no sign, 2 to 3 open, 4 or more too narrow. After 0 or 1 I change nothing back in the handbook by that alone: a tenth of good ones cannot be told from none.
- This file and the urn go into one commit that is not amended. The lot follows from its number.

## Programs before the first look (31 December 2026, 21:40 UTC)

Five programs, one common part: `scripts/research/center/models/r10_{common,shares,share_cases,coins,minutes,published,formulas}.py` with tests on made-up data (`test_r10_*.py`); shares, coins and minutes built by two quants, read by the lead. Counts of the dry runs: [`models-r10_counts.txt`](../notes/models-r10_counts.txt). No file is missing, so no reserve comes in. Every small reading stands at the head of its program. Those that matter:

- **`ca_home_market_closed`** counts its months from January 2017, not 2016: the threshold needs 250 sessions, and section 3 starts a series with the first month in which the rule could trade. The sheet's "2016 to 2021" named the data.
- **`ma_cheap_winners_fund`**: SPY is bought at each January fill and held for the year, as the book is; a daily constant dollar gave a false lead of 2 points on made-up data. Earnings a share are missing for 36 to 44% of the listed companies; rule and comparison both leave them out.
- **`ma_formulas_worldquant`**: the correlation of something that stands still in a full window is set to 0; else two of the hundred formulas would never speak.
- **`ca_short_ban`**: days with a distribution above 2% are left out, which the older program let pass.
- **`ca_korea_arrival`**: funding ends with the position; the older program went on charging three days after a stop.
- **`ef_deposit_rank`**: the labels of the exchange wallets were written from August 2022 on, so the earlier blocks know a little too much. Said beside the result.

**Fixed while the runs are under way, no result read:** the two cards the checker recomputes beside the passes are `numpy.random.default_rng(20261231).permutation(n)[:2]` of the n cards without a pass, in the order of the draw. For `ca_home_market_closed` t is also given with the twelve empty months of 2016 as zeros (order of the head; decides nothing).

## Results (31 December 2026; twelve looks, once each, none repeated)

**Two passes of twelve, both unmarked. Weighted mean of the ratios -0.17 (error 0.14 by the fixed formula), plain mean -0.05 (error from the scatter 0.41). The word fixed beforehand: "Open, leaning to yes".**
**The word hangs on one reading.** In `ca_home_market_closed` the fund is held against SPY and the SPY side pays no trading cost. My sheet names a cost for the fund only and card 3 calls the same leg a yardstick; the skeptic reads rules R2 and R6 the other way. With 1.3 bp a side t is 1.40: then it is **one pass, and the word is "No sign that the door is too narrow"**. The head decides; nothing was changed.

| Card | | Lead a year after cost | t (needs) | Second line | Largest fall, points of the fixed stake | |
|---|---|---|---|---|---|---|
| `ml_us_thin_shares` | | +2.3 points over IWM at its exposure | 1.05 (1.66) | above | 44 | no |
| `ef_deposit_rank` | | +7.6 on the account; 1.2% a block of days | 1.65 (1.71) | above | 6 | no |
| `ca_korea_arrival` | marked | +5.8 | 1.66 (1.68) | above | 7 | no |
| `ma_formulas_worldquant` | | -15.6 (+1.6 before trading cost) | -7.03 (1.67) | below | 73 | no |
| **`mo_industry_companies`** | | **+6.3 over SPY at its exposure** | **2.14 (1.65)** | above | 60 | **pass** |
| `ca_short_ban` | | -71.5, all places used every day | -4.32 (1.67) | below | 358 | no |
| `ma_offering_short` | marked | +0.5 | 0.60 (1.65) | above | 19 | no |
| `mo_gap_dial` | | +2.9 over the same share of winners | 1.61 (1.66) | above | 23 | no |
| `ma_cheap_winners_fund` | marked | -6.7 against SPY at its exposure | -0.87 (1.89) | above | 58 | no |
| `ma_sold_breakouts` | | -1.6 | -3.13 (1.65) | below | 10 | no |
| `ma_calm_profit_loan` | marked | +0.7 | 0.64 (1.66) | above | 97 | no |
| **`ca_home_market_closed`** | | **+0.7** | **1.79 (1.67)** | above | 2 | **pass** |

Figures: [`models-r10_looks.jsonl`](../notes/models-r10_looks.jsonl). The falls there are shares of the money at the top, gains included; the table gives them in points of the stake, which is what a holder feels (`r10_relation.py`). `ef_deposit_rank` stands in the file with 63% a year: that is the mean block times 52 weeks, not an account.

**The two passes.**
- **`mo_industry_companies`:** 15.3% a year on a fixed stake against 9.7% for SPY, slope 0.92. Holds without 1999, without 2009 and without 2020 (t 1.90, 2.02, 1.73), not without all three (1.25). 9.3 points in 1999 to 2009, 3.6 in 2010 to 2021 (t 1.13), 2.6 from 2011 (0.79). The desk had already seen a neighbour on these years (`mo_narrow_or_wide`, ranking without the last month), so the mark is right by its letter and kind in substance.
- **`ca_home_market_closed`:** 0.7 points a year on the account, 316 cases, 11.6 bp a case against -1.8 on ordinary days. With the twelve empty months of 2016 as zeros t is 1.79 as well, the verdict does not turn on them. At 5 to 8 bp a side t 0.73, at double cost 1.14. 41 cases are days on which the US market was shut too. Too small to hold in any case.

**Near misses.** Three cards miss by 0.02 to 0.06. The line was fixed, so they are no passes, and they are no firmer than that: the deposits have t 0.89 if the fifth is rounded to the nearest instead of down, the dial takes 81% of its lead from 2021, Korea has 1.16 without 2021.

**Relation of the looks, measured** ([table](../notes/models-r10_relation.txt)): 25 pairs with three common years, mean 0.04, largest 0.30; the two passes 0.07. The assumed 0.1 was not too low.

## The recomputation

Two checkers, blind, own code; both passes and the two cards of the lot (`ef_deposit_rank`, `ma_cheap_winners_fund`). **All four verdicts the same.** Industry 6.9 against 6.3 points (SPY held for the month instead of by the day: mine is the harder yardstick), t 2.35 against 2.14. Home market 0.80 against 0.73 (three days with more signals than places, another draw), t 1.92 against 1.79. Cheap winners the same to the second figure. Deposits: with the same rounding the same series. Notes: [`shares`](../notes/models-r10_check_shares.md), [`events`](../notes/models-r10_check_events.md).
One fault found and left as it is, without effect on a verdict: `share_figures` lets one kind of wrong share count through (139 rows, none among the 50 bought in any year).

## The skeptic

[Note](../notes/models-r10_skeptic_lot.md): **stands with these limits.** His first point is the SPY side above. The weighted mean says nothing. Taken together: luck alone gives none or one in 86 of 100 lots and two or more in 14; this lot does not show that the door is too narrow and cannot show that it is not, because a tenth of good ideas in the urn would look the same.

## What the next round should do

1. **Rule on the SPY side**, and with it on the word. I would take the stricter reading: a hedge that is part of a book has to be paid for, and the sheet should have said so.
2. **The twelve reserves are the honest next step only if the word stays "open"**; they are drawn, the programs' common part is there, and a second lot would cost another evening. With one pass I would leave it.
3. **`mo_industry_companies`** is worth a plan of its own only if somebody can say why it should work after 2010; its later years earned 3.6 points with t 1.1.
4. For the next set of sheets: say for every hedge leg whether it pays, how a fifth is rounded, how a lot is drawn, and in what a fall is measured.

## Feedback of the head

**Ruling on the SPY side (31 December 2026, after the results were seen): it pays.** Rules R2 and R6 of the sheets take the trading cost off every leg that is traded, 1.3 bp a side for an index fund; card 3 exempts its market leg by name, card 12 does not. The program left the cost out, and I missed it when I read the program before the runs. By R12 that is a fault, mended openly and counted as a further look; the checker had already computed it: lead 0.57 points a year, t 1.40. So it is **one pass of twelve, and the word is "No sign that the door is too narrow"**. The ruling came late, and it goes against the pass, not for it.

**What follows for the door:** nothing is changed back in the handbook by this alone, as said before the draw: a tenth of good ideas in the urn would look the same. The twelve reserves stay in the drawer. Rule 7 (the count ranks, it does not kill) stands on its own reason.
**`mo_industry_companies`:** passed as computed, recomputed blind, and it is no strategy for today: 9.3 points a year over the index to 2009, 3.6 since, 2.6 from 2011. Five years from 2022 could not tell 3 points a year from none, so no closed year is spent on it. It comes back only with a reason why it should work after 2010.
**Good:** sheets before programs, programs before returns, two cards beside the passes by lot, and a lead who asks for the ruling that costs them the better headline. **Weak:** cost of the hedge, rounding of a fifth and the measure of a fall were left open in the sheets; from now on every sheet says for each leg whether it pays.
