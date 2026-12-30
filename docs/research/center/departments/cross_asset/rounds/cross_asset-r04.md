# Round cross_asset-r04: two prices for one thing

30 December 2026. Stage: `scouting`, handed in. **No return of a trading rule was computed.**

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
