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

## Plan of the screen, second version (after the skeptic)

Written before any figure of the rule. Code by `rc-quant`, settings in `config/research/ca_pref_sisters.yaml`. **All looks are rows of `trials.csv`.**

**List.** Definitions 1 to 5 of [`spec`](../notes/cross_asset-r04_spec.md), dividend table R as mended. **Drawn up once a month,** at the last close but one of the month, in force from the first session of the next, for book and yardstick alike. To come on a line needs 100,000 dollars a day, to stay 50,000. Inside the month a line leaves only when it ends, misses its dividend (100 days) or changes it. An issuer needs two lines; left with one, the book keeps that one to the next list.

**Cheapness.** For two sisters: difference of their values (total return) less its mean over the last 126 shared sessions, 60 at least; sessions before the line came on the list count. A line's cheapness is the mean of its gaps to all sisters on the list.

**(a) Headline: always the cheapest.** One line an issuer. Begin with the cheapest. Change to the line with the largest gap when the held one stands more than 2% above it on two sessions running. Signal to the close of t-1, filled at the close of t. A line that must leave is changed on the next close into the cheapest.
*Stakes* are equal and fully paid, set at the month's first session and left alone until the next, in book and yardstick. Money of an ended line waits without interest for the next list. *Yardstick:* all lines of the same issuers on the same list, equal parts. Every trade in both, forced ones too, pays the same costs.
**Claim: the lead, book less yardstick, mean over the issuers.** What it cannot say: the store knows no call date, no kind of coupon, no rank; a gap that changed for good looks like one that returns.

**(b) Stretched.** Buy a line that stands 2.5% under the mean of its sisters, two sessions running; stake a twentieth, at most twenty, one an issuer; out at a third of the gap, after 40 sessions or off the list. PFF sold short for the same sum, fee 1% a year (assumed), no interest on its money, the rest in T-bills. Yardstick: T-bills.
**(c)** as b, only if the dollars of the last five sessions are 1.5 times the line's middle and under that in the sisters, and no close of the last 21 sessions stood above 25 dollars plus one dividend. b and c describe, they decide nothing.

**Costs.** Half a spread a side: 0.17% for lines above 300,000 dollars a day, 0.25% under it: 0.40% a change on the likely mix. **Hard fill:** the worse of the close of t and the middle of the next day's range (a dividend of that day put back), **and half a spread on top:** 0.75% a change.

**Endings.** After a last price of 24 to 26 dollars the line is paid at that price; under 15 dollars 30% is taken off; else the last price. The same in both.

**What drops it, on 2015 to 2018, by (a) alone. Any one is enough:**
1. the lead is under 0.5 points a year at the headline cost, **or not above zero at the hard fill**;
2. not above zero without the three issuers that gave most;
3. not above zero when signal and fill both take the middle of the day's range;
4. not above zero when only lines are listed, from the start, whose dividends are all on file (no found ones, no filled holes).

**Then, on the head's order only, one run on 2019 to 2021.** Shown if the lead is above zero one-sided at 5% (months drawn in blocks of three, 10,000 times). Dropped if it is not above zero at the hard fill, or not above zero without February to May 2020. Beside it the small bonds, same rule.

**Shown beside, deciding nothing:** by year; November 2016; forced and free changes; changes older than 126 sessions; lines within 90 sessions of their end; above and under 25 dollars; size; coupon; thin days; 100 books that change on days moved by 21 to 126 sessions to a line drawn by lot, the held one included; return and largest loss of the whole book, PFF, 60/40 of SPY and IEF, SPY.

**Recomputed** by `rc-checker` from this text before anything is judged.

**Word of the head, 30 December 2026, before any return was computed:** plan taken as it stands, the stricter hard fill included. Run once on 2015 to 2018.

### What the skeptic changed

[`Attack`](../notes/cross_asset-r04_skeptic_plan.md), verdict "run after changes". He listed 484 changes for 2015 to 2018 without looking at what followed.

| Fault | Now |
|---|---|
| **The hard fill was milder than the headline:** 0.33% a change against 0.40 (own count 0.35, [`output`](../notes/cross_asset-r04_monthly.txt)) | half a spread on top: 0.75%. Stricter than the head's wording |
| **Issuers flicker on and off the list:** middle stretch 20 sessions, worth 0.1 to 0.5 points a year | list once a month, lower floor to stay: middle stretch 17 months; 59 to 71 issuers in 2015 to 2018, 77 to 93 in 2019 to 2021 |
| The comparison with books drawn by lot was partly the rule itself, and dropped nothing | struck as a drop line, shown in a better form |
| Equal stakes each day add about 0.1 points for nothing | stakes set monthly |
| Lasting reasons cannot be seen in the store | said under the claim |
| Worth to the owner reckoned on a sum that cannot hold it | below |
| Seven sentences could be read in two ways | settled above |

**His answers to the head's four questions.** *Wrong prints:* no; with the middle of the range the gap still stands over 1.5% on both sessions in 81 of 100 changes. The second session does the work, "both lines traded" none, so it is gone from the rule. But the gap is young: the rule buys what fell in the last week.
*Lasting reasons:* bought is the lower coupon in 49, the higher in 46 of 100; what lies behind it, call date and kind of coupon, cannot be seen. *Calls:* no fall shows before a line's end; 43 held lines ended on the list, 40 near 25, none under 15; so the lead is not paid by calls. *Thin days:* the thinner line traded under 20,000 dollars on 1.2 of 100 fill days, under 50,000 on 3.7: a stake of 1,000 is no problem, 5,000 rarely one.

### The chances of (a)

Made-up markets with the measured shape after the dividends were mended ([`output`](../notes/cross_asset-r04_plan_power.txt)). Drop lines 2 to 4 and forced trades are not in it, so the true figures are lower.

| The pull is | Lead at 0.40%; 0.75%, points a year | Passes drop line 1 | Then seen in 2019 to 2021 |
|---|---|---|---|
| as measured on all lines | +2.2; +1.3 | 100 in 100 | 100 |
| as in the busiest lines | +0.9; +0.2 | 73 | 57 |
| half of the first | +0.1; -0.7 | 3 | 0 |
| half of the second | -0.1; -0.7 | 2 | 0 |

By judgement: 45 in 100 that it passes 2015 to 2018, 30 that 2019 to 2021 then show it, 3 to 5 for Passed.

**What (a) is worth to the owner, in one line:** with 60 stakes of 1,000 dollars a lead of half a point to a point and a half is 300 to 900 dollars a year on 60,000, before some 250 orders; **on 10,000 dollars it is not for him, the orders eat it.** It sits on a book of preferreds that made 2.2% a year in 2015 to 2018 and 10.2% in 2019 to 2021 (PFF), while a plain mix of 60% SPY and 40% IEF made 5.2 and 17.9%: a better way to hold preferreds, not a reason to hold them.

## Results: 2015 to 2018, one run

30 December 2026, on the head's "go". Every input cut at 31 December 2018. Output [`screen`](../notes/cross_asset-r04_screen.txt), readings and trials on made-up lines [`quant`](../notes/cross_asset-r04_quant.md). Three rows in `trials.csv`, four more for looks of the skeptic and the checker.

**No drop line fires. The hard fill passes by 0.15 points with an error of 0.56, and that is luck, not support.**

| Lead of (a) over all sisters, points a year | Figure | Recomputed | |
|---|---|---|---|
| 1. headline cost (0.41% a change) | **+1.50**, error 0.63 | +1.50 | needs 0.5 |
| 1. hard fill (1.10% a change) | **+0.15**, error 0.56 | +0.13 | needs above zero |
| 2. without the three best issuers | +1.20 | +1.19 | |
| 3. middle of the day's range | +1.22 | +1.22 | |
| 4. dividends all on file | +1.84 | +1.82 | |
| Before costs; at twice the spread | +2.29; +0.72 | +2.28; - | shown beside |

By year +1.48, +1.78, +1.74, +1.02; at the hard fill 0.00, -0.26, +1.11, -0.23. Best of 100 books by lot +0.19.

| 2015 to 2018 | A year | Largest loss | Ratio over T-bills | 10,000 dollars became |
|---|---|---|---|---|
| **(a), the whole book** | 4.19% | -13.7% | 0.64 | 11,782 |
| All sisters | 2.65% | -13.1% | 0.36 | 11,100 |
| (a) at the hard fill | 2.35% | -14.2% | 0.31 | 10,973 |
| PFF | 2.16% | -9.7% | 0.28 | 10,890 |
| 60% SPY, 40% IEF | 5.12% | -10.6% | 0.59 | 12,205 |
| SPY | 7.15% | -19.3% | 0.51 | 13,172 |
| **(b), neutral, against PFF** | **-1.78%** | -11.8% | **-0.54** | 9,307 |
| (b) at the hard fill | -9.87% | -34.8% | -2.37 | 6,605 |
| **(c), neutral, only after volume in the one line** | **+1.78%** | -2.3% | **0.42** | 10,731 |
| (c) at the hard fill | -0.15% | -2.9% | -0.40 | 9,940 |

**The neutral forms are no find.** (b): 722 cases, +0.64% each before costs, -0.19% after. (c): 166 cases, +0.62% after costs with an error of 0.39 by months; 2016 made it, without its five best cases +0.15%. The fund's side was charged 0.17%, more than it costs; at 0.02% (arithmetic, not planned) (b) makes 0.93 and (c) 2.42% a year, T-bills made 0.82%.

## The skeptic on the result

[`Note`](../notes/cross_asset-r04_skeptic_result.md): **stands with limits.** He used the quant's engine.
- **A sentence of the quant was wrong and is corrected in his note:** the next day does not run away from a late buyer by 0.37%. That is the mean of the rises alone; the true move is 0.1% a change. With a signal a day older the lead is still +1.20.
- The hard fill is a fine on how much a line swings, dearest on wild days. In 2019 to 2021 it would judge the spring of 2020 as much as the idea.
- *Attacked in vain:* favourable readings, the side of the spread (0.2 points), falling issuers, hidden market risk, the repair, reading ahead.

## The recomputation

[`Note`](../notes/cross_asset-r04_checker_result.md): own code from the plan, months linked 0.999 with the quant's. His first figure at the hard fill was -0.64: he had charged a second half spread. The plan's "0.75% a change" speaks for the quant's reading, and he says so. **But the sign of that line hangs on the reading.** No reading ahead in the trades; the repaired dividends use the whole life of a line, which must be mended before 2019 is opened.

## What the next round should do

Decision of the head: the one run on 2019 to 2021, or close.
- *For:* a clean lead, recomputed, that no attack broke.
- *Against:* the skeptic reckons 25 to 30 in 100 that all three conditions are met. A miss would most likely come from the hard fill in spring 2020 and refute nothing. A pass would give about 950 dollars a year on 63,000, for some 1,000 orders, on a book that earns less than a plain mix. The neutral form the owner looks for is not in it.
- **The lead's advice: do not read, close as "not decidable for want of real bid and ask prices".** The years stay unread for a day on which quotes are there.

## Feedback of the head

**Verdict, 30 December 2026: not decidable.** The yearly returns of all books were computed again from the saved series and agree. 2019 to 2021 are not read.

- *Good:* the lead corrected my direction with a test I had missed, repaired the dividends before he looked at a return, said what he had already seen, and advised against his own find. The best-prepared screen of the center so far.
- *Weak:* the plan reckoned the hard fill at 0.75% a change and it came to 1.10; a sentence about it could be read in two ways, and on it hangs the sign. PFF's own cost was forgotten.
- *What stands:* a swap into the cheapest sister gained 1.5 points a year before the question of the fill, in every one of four years. It is a better way to hold preferred shares, and no strategy for the owner: the neutral forms earned less than T-bills or hung on five cases.
- *Where next:* things tied by nature and not by contract, traded where the spread is a tick: linked futures. That goes to `masters`.
- *Where not:* another threshold or list for the sisters without bid and ask prices.
