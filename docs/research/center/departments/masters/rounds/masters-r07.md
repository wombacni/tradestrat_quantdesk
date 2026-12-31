# masters-r07

Department `masters`, seventh round, 31 December 2026. Stage: hand-in of `scouting` (gate 1). **No return of any rule was computed.**

**Question (the owner's).** Do trends in futures pay where the price step is large, for a private person with a small account, fully paid? To be decided on something the source did not use.

**In short.** The published gain is real on its own data, but most of it separates commodities and bonds from shares and currencies. A small account could hold it: 62 to 80 in 100 of the ratio are left between 25,000 and 200,000 dollars, worth 3 to 4% a year above T-bills if the source is right and 1 to 1.5% if it is half right. **Nothing the source did not use can decide it with 60 chances in 100 at half the size** (best honest count: 35). By the order's own rule the round stops here. At the full size one look could decide it (78 in 100).

## What I change after the last feedback

- **Read after writing, before starting anybody.** The checker got a full text of the count, and the page was read again after it was written.
- **The error is measured on the very book** a look would use, before chances are promised.
- **Chances were recounted by a checker before the hand-in,** not after the look. He found two faults of mine (below).

## What the source really shows

Kurth, Eisler, Rej, Bouchaud, [arXiv 2607.01550](https://arxiv.org/abs/2607.01550), version 1 of 2 July 2026, read in full; figures marked (p) are read off its pictures by me.

| | |
|---|---|
| Measure | price step over a day's swing, monthly average; each month the upper half of 101 futures is "large". Known beforehand |
| Rule | fast less slow average (5 and 20 to 50 and 200 days), each market the same swing, long and short, filled a day later |
| Years | data 1995 to 2025 by the text; the curves end in the middle of 2024 (p) |
| After 2009, same stake by swing | large 1.05, 1.05, 1.03, 1.13; small -0.08, 0.03, 0.10, 0.20 (p) |
| After 2009, stakes by trading volume | large 0.56 to 0.71; small -0.16 to 0.13 (p). This half of the figure is seldom quoted |
| Costs | none stated |
| Chosen after the fact | the break at 2009; step as the last of several explanations (size of the industry, electronic trading, order flow, volume, class) |
| Interest | two of four authors work for a house that sells trend funds |

**Three things the summary does not say (all p).**
1. **The class carries most of it.** Split inside each class, large less small after 2009 is about 40 in 100 of the headline gap. Commodities show it clearly. Share indices with the larger steps earned about nothing, currencies next to nothing, and in bonds the smaller steps did as well or better.
2. **It is uneven in time.** The large half made 160 to 240 points a year in 2015 to 2019 against an average of 450 to 530. For the slowest speed nearly half of the gain since 2009 fell into 2022 to 2024.
3. **On our open years, 2010 to 2021, its own size is smaller:** ratio about 1.1, 1.0, 0.8, 0.8 by speed.

**Was one market's step over time asked?** In part. Days of each market were split into calm and wild ones: calm days pay more. But they did so before 2009 too and in both halves, so this is an old finding about calm markets and no proof of the step. Changes of the step itself (by the exchange, or by the price) were not asked; the paper leaves "markets where tick-size regimes have shifted" to later work.

**Critics and replications:** none found in three searches (search summaries). A house's study of 2019 on over a hundred futures, 2000 to 2019, is said to see no faster decay of trends in recent years; summary only, the paper lies on a closed site.

## The bill of the small account

[Output](../notes/masters-r07_count.txt), `r07_small_account.py`. Every market is given the source's edge; whole contracts worth what they were at the end of 2021; days of 2010 to 2021; costs with twice the spread for small contracts, fees and changes of contract. The number of markets is the best one for each account.

**Small contracts among the 35 large-step markets:** corn, wheat, soybeans, meal, oil (a tenth, since 24 February 2025); Australian and Canadian dollar (a tenth); Nikkei (May 2023); Ultra 10-year and Ultra bond (a tenth, March 2024); Bund (a quarter, planned for September 2025); JGB. Small by nature: milling wheat, sugar, TOPIX mini, Singapore, peso (16,000 to 25,000 dollars). **None found:** hogs, cattle, Kansas wheat, New Zealand dollar, gas oil, most bonds. Sizes of the new contracts come from search summaries of the exchanges' pages; the pages were not opened.

**Without bonds (headline),** 19 markets, ratio 0.84 after costs if parts of contracts could be held:

| Account, dollars | Ratio left | of 100 | A year above T-bills, fully paid | at half the size | Largest loss, middle and 1 in 10 | On margin at 10% swing: a year, half, loss |
|---|---|---|---|---|---|---|
| 10,000 | 0.37 | 44 | 2.4% | 0.8% | 15%, 23% | 5.4%, 2.2%, 22 to 32% |
| 25,000 | 0.52 | 62 | 3.1% | 1.1% | 12%, 19% | 6.1%, 2.5%, 20 to 29% |
| 100,000 | 0.61 | 72 | 3.9% | 1.5% | 12%, 19% | 6.2%, 2.6%, 18 to 27% |
| 200,000 | 0.67 | 80 | 3.2% | 1.3% | 9%, 14% | 6.8%, 3.0%, 18 to 26% |

**With bonds** 38, 52, 57 and 67 in 100 are left, and at 200,000 dollars, where bonds fit in, the gain falls to 1.0% a year, because bonds hardly move.

- **The 6.7% of my last card was too kind.** It let the money in the market average the whole account; fully paid means never more than the account, so on average 55 to 70 in 100 are at work.
- **The simple alternative:** by the desk's own evidence a trend fund gives perhaps 2 to 3% a year above cash after its fee of 0.75%, without any work. Fully paid, the full size is at best a point or so more, half the size is less.
- **Flattering:** the best number of markets is picked on the same days; one edge for all; the grain contracts are 22 months old; losses are those of a made-up normal walk.

## What new evidence can decide

`r07_count.py`, `r07_count2.py`, recounted by the checker. Chance in 100, one-sided at 5 in 100, 2010 to 2021. The stop rule asks for 60 in the column "Half".

| Asked on | Used by the source? | Error | Full size | Half | After costs, full and half |
|---|---|---|---|---|---|
| 20 markets with a large step outside its 101 | no, but 4 are its markets under another name | 2.44 | 87 | 40 | 85; 36 |
| **16 that are truly others** | no | 2.71 | **81** | **35** | 78; 31 |
| New markets, large less small | no | 2.52 | 82 | 35 | |
| 29, with dearer markets let in | no | 1.95 | 97 | 54 | 95; 45 |
| 45, everything with a price | no | 1.75 | 99 | 62 | 68; 7 |
| A market's own step against its price, 112 markets | no | | 22 to 27 | 11 to 13 | |
| Only changes of the step by exchanges, 20 in 18 markets | no | | 31 | 14 | |
| Inside each class, new markets | no | | 76 | 32 | |
| Inside each class, all markets | yes, appendix F | | 100 | 83 | |
| Rebuild on its own markets | yes | 2.00 | 94 | 48 | |
| New markets, 2022 to March 2024 (closed) | no | | 47 | 19 | |
| Second file, July 2024 to September 2025 (closed) | after its curves | | 31 | 14 | |

Size of 6.79 and errors are gains a year in a market's own swings. The 45 pass 60 only before costs, and there late prices of milk, butter and coal look like trends.

**What was read before for trend:** `ext/futures_proxies` by `xa_trend` and `xs_premia` (to March 2024), `x_futures_eight_signals` (57 markets to 2021) and the search of 27 December (`ff_t2`: 108 markets to 2021, monthly trend, middle ratio 0.85 over random lists). Six of the 16 were in these. The split by step was never made.
**What `ext/futures_ext` is worth here:** little. 40 markets, 37 of them the source's own, no licence, no second source after March 2024, 1.2 years beyond the source's curves.

## Ideas and decisions

| Order | Card | Money | Chance, full and half | My odds | Advice |
|---|---|---|---|---|---|
| 1 | [`ma_futures_trend_step`](../../../ideas/ma_futures_trend_step.yaml) | 3 to 4% a year above T-bills, 1 to 1.5% at half, loss 9 to 19% | 78; 31 after costs | 1 in 6 true at full size in the new markets, 1 in 30 that it serves this owner better than a fund | **stop by the rule.** If the head wants the owner to have an answer from data: the one look below, and nothing after it |
| 2 | [`ma_step_trial_shares`](../../../ideas/ma_step_trial_shares.yaml) | none, tests the reason only | nearly all; nearly all | 1 in 8 that the gap shows | not now: no rule comes of it and a "no" would not bind futures |
| 3 | [`ma_futures_own_step`](../../../ideas/ma_futures_own_step.yaml) | none, tests the reason only | 27; 13 | | reject, the step moves too little |

**The case for the look:** only the full size would be worth holding for this owner, half of it earns less than a fund. So the chance at half size matters less for him than for science. That is an argument for the head to weigh; I do not move the gate.
**Against it:** ten of the 16 are share indices, the class in which the source itself saw nothing, and the years are known.

**Searched:** futures trend, tick size, micro contract, price step, whole contracts, large tick, tick pilot, nickel, small account futures, trend futures 52.

## Plan of the one look (written before any figure of a return; runs only if the head approves)

1. **Markets, fixed:** EU-BANKS, EU-DIV30, EU-DJ-OIL, EU-DJ-TELECOM, EU-DJ-UTIL, EU-OIL, EURCHF, INR, JP-REALESTATE, MUMMY, RUR, US-PROPERTY, US-STAPLES, V2X, VIX, ZAR. The step is taken as the middle one of 2010 to 2021 against the swing of the same years: that uses the whole sample, but no return.
2. **Years:** 1 January 2010 to 31 December 2021, rows after it filtered at reading. A market counts in a year with prices on more than half of the weekdays.
3. **Rule:** `signal()` and `books()` of `r07_count.py`: speeds 5, 10, 20, 50 averaged, cut at 2, stake by swing, signal through the close of t-1, filled at the close of t, on each market's own days. All markets of the year the same stake.
4. **Costs:** half the quoted spread of the file on every trade and twice at each change of contract; once and twice. The rouble has a spread of zero in the file: it is charged the middle spread of the other fifteen.
5. **Bar:** gain after costs above 1.645 errors, the error measured on this book with each year's mean out (now 2.71), before the look. In ratio about 0.47. The source's size would be about 0.72 before costs.
6. **Three words, fixed now.** *Seen:* above the bar, **and** still above zero without the share indices, **and** more than the 21 new markets with a small step earn under the same rule. *Not at the full size:* gain after costs more than 1.645 errors below the source's size (ratio under about 0.22). *Not decided:* anything between. If the truth is zero the second word comes in 78 of 100 cases, if the full size is true the first condition is met in 78.
7. **Shown beside:** the 20 with the four repeats, the four speeds, years, largest loss, fully paid money. No variant, no other list, no closed year.
8. **What follows.** *Seen:* a plan for the owner's own markets with a small account, frozen by the head, before any closed year. *Else:* the line closes again and the owner is told so.
**Loss to expect** in the form he would hold, fully paid without bonds: 9 to 12%, in one of ten cases 14 to 19%. On margin at 10% swing 18 to 20%, up to 29%.
**Order:** skeptic on this plan, then quant with tests on made-up data, then the look, once; then the checker.

## The recount

[Checker](../notes/masters-r07_check.md), own code before he saw mine. **Two faults of mine:** the calendar of all markets had weekend rows, so twelve years counted as 14.9 and every chance came out too high; and the lag was counted in rows of that calendar, so that after holidays and weekends it shrank to none on 17 in 100 days. The second would have been a look ahead in a run with returns. Both are mended; his 85 and 38 for the 20 markets stand against my 87 and 40 now, his 50, 73, 82, 87 in 100 for whole contracts before costs against 44, 62, 72, 80 after costs. He also found that four of the new markets repeat old ones.
**Not recounted after the mend:** the table's rows on the own step, inside classes, and the trial in shares.

## Weak points of my work

- The size inside the classes, by years and with stakes by volume is read off pictures, good to a few in 100 of the axis.
- Steps of 18 markets were set by hand where the file holds middles of quotes.
- The source's edge is carried over as gain per market. Carried as a ratio of the new book it would give higher chances (checker: 98 and 57), before costs, with the four repeats. That is the nearest any count comes to the gate.
- 77 of the source's 101 markets were matched by hand; ten or so are not in our file.
- Letting dearer markets in was tried to see whether the gate can be met; it cannot after costs.

## What the next round should do

Nothing here before the head's answer. After a stop: the department rests.

## Feedback of the head (31 December 2026, gate 1)

**Verdict: stopped at the count, as the order said. No return was computed.** I checked the tables against `masters-r07_count.txt`; they agree.

- **Why no look, although the owner is curious.** The bar of 60 in 100 at half the size was written before the count and stays. The lead's own remark weighs more than the bar: ten of the 16 new markets are share indices, and there the source itself saw next to nothing. A no on them would not refute the source, a yes would come from the other six. The look could not give the owner the answer he asked for.
- **And the money.** 3 to 4% a year above T-bills if everything in the paper is true, 1 to 1.5% at half: a trend fund does about that without work.
- **Good:** the paper was read to its end, and the three things the summary does not say (class carries most of the gap, stakes by volume halve the ratio, small steps in bonds did as well) are worth more than another backtest. The checker was asked before the hand-in and found two real faults, one of them a look ahead in waiting.
- **Weak:** figures read off pictures carry the argument about classes; my own 6.7% a year, passed on to the owner this afternoon, came from the card of round 6 and was too high.
- **Where next:** nowhere here. The line closes again; the department rests.
