# Round cross_asset-r04: two prices for one thing

30 December 2026. Stage: `testing`. **No return of a trading rule was computed.**

## What I change after the last feedback

- **The number of cases comes before the story.** Each ground is counted first: how many, how traded, how long they live, how they end.
- **The bar of `models-r05` is asked of every card:** can a true Sharpe ratio after costs near 1.0 be expected, and from which measured parts?
- **Bounce first.** A gap between two last prices is taken for noise until days on which both lines traded well show it too.
- **A form without a short sale stands beside every form with one.**

## Searches in the desk's memory

`share classes dual class`, `preferred shares`, `SPAC trust`, `pairs`, `voting premium`, `baby bonds`, `tracking stock parity`, `same index two funds`, `spac`, `preferred`, `dual`, `class shares`, `closed-end`, `parity`, `relative value`. Found: single preferred shares were never read; SPACs were listed, never run (`ev32`, `idea_w4_07`).
**A correction to the direction: share classes were tested once.** `pairs_range`, test T8: 17 pairs, 2017 to 2021, ratio 0.81 before costs, 0.04 after.
Why the other pairs failed: ties found by statistics were chance (`pairs_vecm`), costs (`pairs_distance`), nothing came back even before costs (`pairs_range`, -0.24).

## Sources read

Two scouts: [`classes and SPACs`](../notes/cross_asset-r04_scout_classes_spacs.md), [`preferreds`](../notes/cross_asset-r04_scout_preferreds.md). **Most were read in part or as summaries; the original of Schultz and Shive did not open. No source gives a size for preferreds.** What decides stands on the cards.
Refused and closed from now on: seekingalpha.com, deepblue.lib.umich.edu, innovativeincomeinvestor.com, papers.ssrn.com, the Aalto repository; dash.harvard.edu answered "too many requests" and was left.
One request of a scout to conference.nber.org, part of a closed site, was stopped by the permission check; nothing was read, not tried again.

## The count

Scripts `r04_*.py` in `scripts/research/center/cross_asset/`; outputs [`classes`](../notes/cross_asset-r04_classes.txt), [`preferreds`](../notes/cross_asset-r04_preferreds.txt), [`SPACs`](../notes/cross_asset-r04_spacs.txt), [`dividends`](../notes/cross_asset-r04_dividends.txt), [`shape and chances`](../notes/cross_asset-r04_chances.txt), [`cases`](../notes/cross_asset-r04_cases.txt), [`neutral form`](../notes/cross_asset-r04_neutral.txt), [`stretched form`](../notes/cross_asset-r04_stretched.txt). One person's code, not recomputed.

| | Preferreds of one issuer | Share classes | SPACs |
|---|---|---|---|
| Usable from | 2015 (file begins 2014, ended series in it) | 1998 | 2020 |
| At a time | 40 to 63 issuers (2015 to 2018), 68 to 87 (2019 to 2021) | 14 to 25 pairs with 250,000 dollars a day | 223 in 2020, 799 in 2021 |
| Gap moves in a day, month, year | 0.6, 1.8, 3.4% | 1.6, 4.6, 11% (to 2009) | under trust by 1 to 2% (2021) |
| If it wandered freely, a year | 10% | 25% | - |
| Bounce | small part; pull stays with the middle of the day's range | large under 50,000 dollars a day | - |
| How it ends for good | call at 25 (seven of ten endings) | 76 lines ended alone, 7 by takeover, 64 without a reason on file | merger or redemption, mostly 2022 to 2024 |
| Buying and selling | 0.35% by an estimator (0.24 to 0.48) | not estimated; 0.2 to 0.4% assumed | not estimated |
| Short side | the sister hardly; the fund PFF, fee assumed at 1% | large ones yes, thin ones no | not needed |

**Found on the way: missing dividends.** 18% of the series-years of preferreds have no dividend on file, of series ended since 39% in 2015 and 8 to 12% from 2018, of living ones 0 to 3%. Such a line falls at each payment and climbs back: a false gap that closes. All figures on the gap leave these lines out, which leaves out more of the ended ones.

**What the gap says and what it does not.** The figures describe how the difference of two prices moves; no signal was followed by a return. But whoever knows that the gaps of 2015 to 2018 came back knows that a rule in those years will earn something before costs. **2015 to 2018 can therefore only drop the idea, not support it; only 2019 to 2021 speak for it.**

## The chances

From a made-up market with the measured shape. "Half" turns half of the pull into a change that stays. Judgements are marked (j).

| | Stretched, against PFF | Always the cheapest, no short sale | Share classes |
|---|---|---|---|
| A year after usual costs | +1.1 to +6.7% a busy stake | +0.6 to +2.5% over holding all | +0.7 to +3.3% over holding both |
| The same at half | -0.6 to -1.5% | -0.4 to +0.1% | -0.8 to +0.5% |
| Hard costs (0.6%) | -0.5 to +4.4% | +0.1 to +1.6% | not computed |
| Expected ratio after costs (j) | 0.3 to 1.0 | 0.5 to 1.5 of the lead; the whole book like PFF | 0.2 to 0.5 |
| Chance in 100 to see it (j) | 35 | 45 | 40 |
| Chance in 100 for Passed (j) | 10 | 5 | 5 to 8 |
| Largest loss (j) | 8 to 12% | like PFF: 34% in 2020, 64% in 2008 | 15 to 20% |

**The bar is missed by the likely case.** The swing is as small as hoped, but so is the money: what comes back in a month is about as large as two or three spreads. The busiest series, the ones that can be traded best, show the weakest pull.

## Ideas and decisions

1. `ca_pref_stretched`: the only form that hedges itself and could reach a ratio near 1.
2. `ca_pref_cheap_sister`: the most decidable claim, small money. **Same screen as 1, not a second one.**
3. `ca_class_pairs`: few pairs, wild gaps, read once and eaten by costs. Advice: only if 1 and 2 are dropped.
4. `ca_spac_trust`: advice reject.

A fourth ground was not found: funds on one index differ by nothing a private person can trade (judgement, not counted). Small bonds (31 to 46 issuers with two or more lines, 2015 to 2020) are no idea of their own but a second set of data for the first two.

## Draft of the plan's main points for the best card (not a plan, nothing frozen)

1. **Data first, no return:** find missing dividends by the regular fall of the price, tried on series whose dividends are on file; what cannot be repaired leaves by a rule known at the time, and how many ended series leave with it is stated.
2. **Cost gate:** a second estimate of the spread. Above 0.5% to buy and sell: closed, no return looked at.
3. **List:** preferreds of one issuer, 10 to 35 dollars, 100,000 dollars a day over the last 63 sessions, dividends steady so far, no change of coupon, at least two.
4. **Signal to t-1, filled at the close of t.** Gap against the sisters less its mean of 126 days. Because the last price of a fallen line is often the bid, the entry also pays half a spread more in the hard case.
5. **Three variants, no more:** (a) always the cheapest, change at 2%; (b) stretched by 2.5%, fixed stake, against PFF; (c) as b, only with volume in the one line alone and the price not fallen from above 25. (c) has only some 73 cases to 2018 before the second condition: it can describe, hardly decide.
6. **Yardsticks:** all series of the same issuers in equal parts; T-bills for b and c; the same rule on a series drawn by lot.
7. **Dropped if,** in 2015 to 2018: (a) not above zero at 0.6% a change, or carried by its three best issuers, or gone with the middle of the day's range as price.
8. **Then one run on 2019 to 2021,** claim on (a), one-sided 5%, March 2020 shown apart. 2022 on closed. Beside it the small bonds, same rule.

## What the next round should do

If the head wants only what can end as Passed, the honest answer is to close here: 10 in 100 at best. If one cheap screen is worth it, it is the one above, and it stops at step 2 or 7 without touching 2019.

## Decision of the head on the cards

30 December 2026: cards 1 and 2 approved as one screen, headline is (a), the lead over the sisters; cards 3 and 4 rejected. 2015 to 2018 can only drop the idea; 2019 to 2021 is read once, on the head's order.

## The gates before the plan

No return of a rule was computed in any of them.

1. **Dividends** ([`repair`](../notes/cross_asset-r04_repair.txt), [`list`](../notes/cross_asset-r04_list.txt)). Pattern of month and day found from the price's falls. Tried on 516 lines with the file's dividends hidden: at the bar used, 244 lines qualify, month and day are right in 99 of 100, the very day in 81, within a day in 91; 7 of 100 are invented. The size is right in the middle, a quarter of the lines is off by more than 10 to 14%. Error left in a line's value 0.4% (nine in ten under 0.8%), without repair 1.5%.
   92 of 127 lines without any dividend were repaired. *Late by a day:* price falls a day before the file's date in 1.5 of 100 cases, a day after in 1.3: no fault, nothing moved. *Skipped:* 294 quarters, in 221 the price fell all the same and the usual amount is put in; the same look finds a fall in 31 of 100 quarters' middles, so a fifth of the holes may be real and about twenty of the 221 invented (estimate). *Changed coupon:* leaves the list from the day it is seen.
   **Living and ended lines now stay alike** (2015: 90 and 86% of line-days, 2021: 88 and 87%). Before the repair 59% of the ended ones stayed in 2015.
2. **Cost** ([`cost`](../notes/cross_asset-r04_cost2.txt)). A change costs one spread: 0.34% in the middle (Abdi and Ranaldo), 0.46% (Roll, too high, it counts quick true moves), 0.11% (Corwin and Schultz, too low). Lines of 100,000 to 300,000 dollars a day 0.48 to 0.73%, larger ones 0.26 to 0.34%. **Under 0.5%, but not for the small half.** Days without trade 0.05%, under 20,000 dollars 0.7%: a stake of 1,000 to 5,000 dollars is small.
3. **Recount** by `rc-checker` with own code ([`note`](../notes/cross_asset-r04_checker.md)): list, gap and pull reproduced. The pull stays without wrong prints, without the ten wildest issuers and in lines over 300,000 dollars a day (there weaker). **He found a fault:** the repaired table had lost the file's dividends of 218 short or small lines, by a filter that looks at the whole life. Mended, all figures here are new; the pull is the same.

## Plan of the screen

Written before any figure of the rule. Code by `rc-quant`, settings in `config/research/ca_pref_sisters.yaml`.

**List.** Definitions 1 to 5 of [`spec`](../notes/cross_asset-r04_spec.md), dividend table R as mended. Issuer usable with two lines on the list. All known at the close of the signal day.

**Cheapness.** For two sisters i and j: difference of their values (total return) less its mean over the last 126 shared sessions, 60 at least. Pairwise, so that a sister who comes or goes moves nothing.

**(a) Headline: always the cheapest.** For each issuer one line. Begin with the cheapest. Change to line b when the held one stands more than 2% above b **on two sessions running, both lines traded on both**. Signal to the close of t-1, filled at the close of t. A held line that leaves the list is changed on the next close. One equal, fully paid stake an issuer.
*Yardstick:* all lines of the same issuers on the list, equal parts set at each month's start and held, same costs. **Claim: the lead, book less yardstick, mean over the issuers.**

**(b) Stretched.** Buy a line that stands 2.5% under the mean of its sisters by the same measure, two sessions running; stake a twentieth, at most twenty, one an issuer; out at a third of the gap, after 40 sessions or off the list. PFF sold short for the same sum, fee 1% a year, no interest on its money. The rest in T-bills. Yardstick: T-bills.
**(c)** as b, only if dollars of the last five sessions are 1.5 times the line's middle and under that in the sisters, and no close of the last 21 sessions stood above 25 dollars plus one dividend. Describes only.

**Costs.** Half a spread a side: 0.17% above 300,000 dollars a day, 0.25% under it. Twice that beside it. **Hard fill:** the worse of the close of t and the middle of the next day's range, no spread on top.

**Endings.** A line that ends after a last price of 24 to 26 dollars is paid at that price; under 15 dollars 30% is taken off, else the last price; the same in book and yardstick.

**What drops it, on 2015 to 2018, by (a) alone:**
1. lead under 0.5 points a year at the headline cost, or not above zero at the hard fill;
2. not above zero without the three issuers that gave most;
3. not above zero when signal and fill both take the middle of the day's range;
4. not above zero with lines whose dividends are all on file;
5. not above the 95th of 100 books that change on the same days as often, to a sister drawn by lot.

**Then, on the head's order only, one run on 2019 to 2021:** lead above zero one-sided at 5% (months drawn in blocks), also without February to May 2020 above zero, and above zero at the hard fill. Second set of data beside it: the small bonds, same rule.

**Shown beside, deciding nothing:** by year; by reason of the change; lines within 60 sessions of their end; price above and under 25; size of line; coupon; share of changes on thin days; (b) and (c); return and largest loss of the whole book, PFF, 60/40 of SPY and IEF, SPY.

**Chances of (a),** made-up markets with the measured shape ([`output`](../notes/cross_asset-r04_plan_power.txt)); the hard fill stands in as 0.7% a change, the gates 2 to 5 are not in it:

| The pull is | Changes a year | Lead at 0.4%; 0.7%, points a year | Passes 2015 to 2018 | Then seen in 2019 to 2021 |
|---|---|---|---|---|
| as measured on all lines | 2.5 | +2.3; +1.6 | 100 in 100 | 100 |
| as in the busiest lines | 2.0 | +0.9; +0.3 | 92 | 58 |
| half of the first | 2.3 | +0.2; -0.5 | 0 | 0 |
| half of the second | 1.8 | -0.1; -0.6 | 5 | 0 |

**What (a) is worth to the owner, in one line:** at the likely lead of half a point to a point and a half a year, 50 to 150 dollars on 10,000, on top of a book of preferreds that made 2.2% a year in 2015 to 2018 and 10.2% in 2019 to 2021, while a plain mix of 60% SPY and 40% IEF made 5.2 and 17.9%: **a better way to hold preferreds, not a reason to hold them.**
