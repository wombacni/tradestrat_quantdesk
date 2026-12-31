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

## Results

None yet.

## Feedback of the head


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
