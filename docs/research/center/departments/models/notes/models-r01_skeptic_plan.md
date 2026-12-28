# models-r01, the skeptic on the plan `ml_setting_persistence`

28 December 2026. Read: plan, card, round page, protocol, lessons, both planning scripts. **C** = computed by me, **R** = read, **S** = suspected. Only the demeaned series that `units()` returns, planted truths and
made-up prices were used; no mean, Sharpe ratio, sign or ranking of a real rule was printed. Shares below from 4,000 draws (standard error at most 0.008) unless stated. Limits as in the planning code, H = 0.0715 (rule Sharpe 0.3): Z 6.1, L5 11.3, U0 25.5, all times 1,000.

**Verdict: falls as written.** Fault 1 is fatal for verdicts 1 and 2. May be frozen only after faults 1 to 7 are repaired and the limits attacked once more.

## 1. FATAL: P measures how unequal the settings are, not what a choice gains. The 5% error rates hold only for the one shape that was planted

*What.* P is a variance and does not know whether one setting is bad or one is good. The gain is what the best setting has over the average. All seven truths draw smooth, symmetric, normal rankings (`r01_plan_power.py`, `Sim.truth`), so the "most cautious truth" is the most cautious of one shape.

*By hand.* One setting worse by 0.50 Sharpe, six equal: a perfect choice gains 0.50 / 7 = 0.071 over the mean setting, exactly break-even. P = 0.50 x 0.50 / 7 = 0.036, far above U0 = 0.0255. The plan says "choosing pays" where nothing is gained.

*C, spread set so that the true gain is the one named; after the family rule, which changes these rows by at most 0.01; the two cost rows are before it:*

| Shape of the true ranking | true gain | verdict 1 | verdict 2 | allowed error |
|---|---|---|---|---|
| planted by the plan (smooth, own) | 0.00 | 0.01 | 0.45 | verdict 1: 0.05 |
| one bad setting, any, another in each unit | 0.00 | **0.99** | 0.00 | verdict 1: 0.05 |
| 1 and 3 months bad | 0.00 | **0.49** | 0.03 | verdict 1: 0.05 |
| steady slope, long better than short | 0.00 | **0.29** | 0.12 | verdict 1: 0.05 |
| shape that costs of 5 bp alone give in the plan's own books | 0.00 | **0.84**, 0.62 after the one-month check | | verdict 1: 0.05 |
| the same plus a market drift | 0.00 | **0.41**, 0.40 after the check | | verdict 1: 0.05 |
| one good setting, 12 months or any | +0.047 | 0.00 | **0.56** | verdict 2: 0.05 |

At H 0.12 it is worse: one good setting at +0.045 gives verdict 2 in 0.90, 1 and 3 months bad at 0.00 give verdict 1 in 0.71. At the floor H 0.02 the slope gives verdict 1 in 0.21.
The bad shapes are the likely ones here: costs and drift make the fast settings worse, in every unit, every year (fault 4).

*What it changes.* A verdict 1 may mean "one setting is poor", a verdict 2 may hide a good one. Neither can be repaired in the text of the result.

*How to settle.* Either the shapes above enter the truths and the limits (then U0 must rise to 45 to 56 at H 0.07, above the mean of P at a smooth spread of 0.20, and L5 falls: "undecided" grows a lot), or the verdict rests on the gain itself.
For information, C: choice minus average, one-sided 5% against 0 and against 0.05, noise taken as known, 0.015 added for the hurdle:

| Truth | true gain | P: 1 / 2 | gain itself: 1 / 2 |
|---|---|---|---|
| no spread | -0.07 | 0.00 / 0.99 | 0.00 / 0.95 |
| constant 0.10, own | -0.02 | 0.00 / 0.67 | 0.02 / 0.55 |
| constant 0.15, own | +0.04 | 0.24 / 0.02 | 0.29 / 0.07 |
| constant 0.20, own | +0.11 | 0.98 / 0.00 | 0.81 / 0.00 |
| constant 0.20, one for all | +0.13 | 0.97 / 0.00 | 0.52 / 0.00 |
| new every 10 years 0.20, own | +0.02 | 0.09 / 0.09 | 0.12 / 0.22 |
| one bad, any | 0.00 | **0.99** / 0.00 | 0.06 / 0.42 |
| one good, any | +0.05 | 0.00 / **0.56** | 0.36 / 0.06 |

So P's advantage in power is moderate where the average is right, larger where the choice is, and it is bought with the assumption about the shape. The lead turned the direct comparison down because it cannot show a gain above zero; against a margin of 0.05 that reason is much weaker.

## 2. MUST FIX: the one-month rule states something false

*What.* Verdict 1 with P of the six at or below its Z "counts as 2", and verdict 2 reads "0.05 or more above the average is ruled out". Nothing was ruled out: P was above U0. *C:* one month bad, true gain **+0.05**: P above U0 in 100%, P of the six above its Z in 6%, so 94% end as "ruled out" while it is true.
And if 1 and 3 months are both bad the check catches nothing (0.49 stays 0.49). Not above Z is also not proof of "nothing there". The path is missing from the table of chances. *Settle:* a separate verdict with its own words, and its chances in the table.

## 3. MUST FIX: the family rule cannot touch verdict 2 (head's condition 4)

*What.* Verdict 2 is withdrawn only if P without a family lies above U0, the limit for the *opposite* verdict. *C:* it withdrew **none** of 4,000 draws under any of six truths, although verdict 2 is not reached without one of the families in 0.05 (no spread), 0.35 (constant 0.10; verdict 2 itself 0.67) and 0.29 (10 years, one for all, 0.15; verdict 2 itself 0.59).
For verdict 1 the rule works when all spread sits in one family (industries 0.98 to 0.004, factors 1.00 to 0.003, futures 0.78 to 0.005 at a gain of 0.05). With an even spread of 0.15 verdict 1 stands in 0.23, but in 0.21 of all draws it is not reached without some family; the rule withdraws 0.008.
*Settle:* say what "hangs on" means, and show how often the rule bites. Otherwise condition 4 is met in name only.

## 4. MUST FIX: a lasting ranking is not a reason to re-estimate, and costs or drift make one without any skill

*What.* The question is "when does re-estimating pay?". A ranking that never changes gives verdict 1 in 0.96 to 1.00 from a spread of 0.20, and there one decision for good does as well. P cannot tell the two apart; the plan says so for one month only.
*C, random prices without any predictability through the plan's own `book()`, 220 worlds, 11 units:*

| World | mean P x 1,000 | mean Z | P > Z |
|---|---|---|---|
| no cost, no drift | 0.04 (se 0.36) | 8.7 | 0.06 |
| 5 bp | 2.8 | 8.8 | 0.18 |
| 5 bp, every market drifts up with Sharpe 0.4 in three groups | 10.8 | 8.8 | **0.58** |

In the last world own trend with a long look-back is simply long more often. "2a, the ranking lasts" would be printed in good part for being long, as in lesson 3. *Settle:* wording of 1 and 2a ("differs lastingly, whatever the cause; no evidence for choosing anew"), the measure before costs beside it, and for TS the share of time long per setting.

## 5. MUST FIX: the choice uses the closing price at which it trades

*R.* Section 1: signal through F-1, fill at the close of F. Section 3: the choice uses the year means of the last ten years. The December return runs to the close of the last trading day (`periods()`, `fill`), and the January position is filled at that same close. That is lag 0 for the choice, against the contract in `CLAUDE.md`.
Effect small (one day in ten years, S), but a stated rule broken in the one place that is new. The equal-risk scaling is correct (`shift(2)`). *Settle:* the choice sees returns only to F-1, or starts a month later.

## 6. MUST FIX: H is treated as known, and has no rule at its edges

- *C:* the estimate of H has a standard error of 0.015. With the estimated H the errors at the edge are 0.08 instead of 0.044 for verdict 1 (new every 5 years) and 0.073 to 0.080 instead of 0.054 to 0.064 for verdict 2 (constant, one for all). Moderate, but "5%" is not true.
- *C, R:* `limits()` silently drops a truth that cannot reach the hurdle. New every 5 years reaches at most 0.128, new every 10 years (own) 0.245: the first leaves L5 from H 0.08 and U0 from H 0.13, the second leaves L5 at H 0.20. The "most cautious of seven" is then of six or five; the plan does not say so.
- *R:* no rule for H above 0.20. It needs a mean rule Sharpe near 0.85 (C), unlikely but not excluded.
- *C:* the table is shown only for H 0.07. At a rule Sharpe of 0.15 (H 0.036) "undecided" is 0.73 at a constant spread of 0.10; at the floor of 0.02 even *no* spread gives verdict 2 in only 0.82. Condition 2 asks for honesty about "undecided": show 0.02, 0.07 and 0.12.
- *R, C:* gain and P are in year means, H in Sharpe ratios. They agree only if every setting has a volatility of one. The planning code forces that with the full-sample deviation, the run does not. In made-up prices with changing volatility it was 1.24, which moves P by a factor of 1.5. The real figure is a second moment and may be looked at.

## 7. MUST FIX: a second person cannot rebuild it from the text

*R, plan against `r01_plan_power.py`.* Not in the text: futures cut at 25% too (line 94); weekend rows dropped (84, 96); countries need more than 2,500 days (85); a price counts as present with more than 5 returns in 25 rows (37); a unit starts only when **all seven** settings exist (`dropna`), while the text says "a setting"; top third = percentile rank above 2/3; ties; first year of each unit.
The futures list is "in the config", and there is no config. "The mean value at break-even" is the mean over seven truths in the code; the text does not say which. Is H computed again without a family? The code keeps it. How are limits between grid points of H and of the spread read off? Agreement within 0.001 on P cannot be asked for without these.

## 8. Minor

- *C:* "which no other candidate achieves" is false. Pairs 1 to 15 apart are as flat at break-even (10.7 to 13.7, ratio 1.28) as pairs 1 to 10 (12.8 to 16.7, ratio 1.30). 1 to 10 has more power (1.00 against 0.97), which is a sufficient reason.
- *R:* "ten candidates": the code holds nine. The 26% against 100% is right (C: 0.26 and 1.00) but no committed script prints it.
- *R:* the limits use seven truths, the table shows six (20 years, one for all, is missing).
- *S:* the verdict is an average over 1931 to 2021, and industries and factors hold 316 of 697 unit-years (C). It does not speak about today. One sentence.

## Attacks that failed

- **The sign-flip null is sound.** Random prices with fat tails and a common volatility that drifts by a factor of three and more, look-backs that overlap, no cost: mean P 0.04 (se 0.36), P > Z in 0.059 of 220 worlds (se 0.016). No mechanical agreement of neighbouring years, and demeaning in the simulation but not in the run does no visible harm.
- Interpolation of the limits: with H known and the plan's own truths, errors at the edge are 0.001 to 0.052 (verdict 1) and 0.002 to 0.064 (verdict 2). Good enough.
- Spread in a third of the units only: verdict 1 at gain zero 0.03 after the family rule. Holds at H 0.07; 0.05 at H 0.12.
- Cost of re-scaling to equal risk is charged to the average book but not to the single settings: 0.002 to 0.003 Sharpe. Does not matter.
- The table of chances reproduces to the figure (same code, same seeds, so this checks the copy, not the logic), and so does the near-equal P at break-even *over the seven truths* (12.8 to 16.7). Over other shapes it is 10.9 (one good, gain 0.05 *above* break-even) to 36 (one bad, at break-even).

## The head's six conditions

| Condition | Met? |
|---|---|
| 1. Sees decade-long rankings, chosen from power only | yes, but measures the wrong thing (fault 1) |
| 2. Decision table with honest chances | in part: one shape, one H, one-month path missing |
| 3. Break-even by a fixed rule | in part: edges, units (fault 6) |
| 4. Joint resampling; one family = undecided | resampling yes; family rule no for verdict 2 (fault 3) |
| 5. Long-only beside it, no verdict | yes |
| 6. Not only the one-month setting; futures as material | futures yes; the check states a falsehood (fault 2) |

Check scripts (not in the repository): `/private/tmp/claude-501/s/348917095205/scratchpad/models_skeptic/` (`shapes.py`, `last.py`, `hnoise.py`, `random_prices.py`, `direct.py`, `scalecost.py`, `split.py`).

# Second attack, on the rewritten plan (28 December 2026)

Read: the new body, the config, `r01_plan_gain.py` and its output. **C** = computed by me, **R** = read, **S** = suspected. Demeaned data, planted truths and made-up prices only. Two own tools: the lead's yearly simulation with other truths (2,000 worlds a row), and the plan rebuilt
from its text and run on random prices (14 units with the real numbers of members and roughly the real lengths, late joiners, fat tails, a common volatility that drifts, 1,000 worlds a row; whether real volatility behaves like that is an assumption). The final code does not exist yet, so nothing here checks it.

**Verdict: stands with these limits, once faults 1 to 6 are repaired.** The new measure is the right quantity and its error is nearly right. Not to be frozen as it is.

## 1. MUST FIX, worst: "choosing pays" appears when the rule loses money and the choice knows nothing

*What.* D contains the smoothing, and smoothing helps only a rule that earns. At equal risk the average of seven losing settings is levered up and loses *more* than one of them. Then D is above zero without any knowledge. The plan reads that as "picks well enough" and "choosing from past data beats the average".

*C, no true difference between the settings:*

| Rule Sharpe of every unit | true D | verdict 1 | verdict 1 and the choice shown better than the mean setting |
|---|---|---|---|
| -0.30 | +0.071 | **0.59** | 0.06 |
| -0.15 | +0.036 | **0.21** | 0.05 |
| 0 | 0.00 | 0.04 | 0.03 |
| +0.15 | -0.036 | 0.00 | 0.00 |

*C, random prices through the plan's construction:* no cost 0.04; 5 bp 0.13; 10 bp everywhere **0.40** (0.06 and 0.21 with the extra condition; at 10 bp avoiding the costly fast settings is real knowledge). Costs alone put the RS books at -0.14 and -0.29 Sharpe there. Real books with little or no gross return are likely among the 14.
*What it changes.* Verdict 1, and the comparison "at double cost", which moves D *up* for a reason that has nothing to do with choosing. The plan shows chances only for rule Sharpe 0.1, 0.3 and 0.5.
*Settle.* Make "choice minus mean single setting" (section 5, item 1, now without a verdict) part of the condition for verdict 1, state the level of the average beside D, and add levels of 0 and below to the table.

## 2. MUST FIX: the two sides are not at equal risk, and the difference is as large as half the margin

*What.* The choice is scaled once, the average twice. *C, random prices:* realised volatility of choice and average 1.14 and 1.22 in TS, 1.10 and 1.12 in RS. D is a difference of returns, so an average with a positive Sharpe ratio is paid for extra risk.
*C, world in which every market has its own lasting mean:* TS Sharpe ratios 0.356 (choice) and 0.361 (average), a difference of -0.005; the same books in the units of D: about -0.03. RS: -0.06 against about -0.09. So D leans by about 0.025 to 0.03 toward "take the average", with 0.05 as the margin and 0.025 as the middle.
"D as a plain difference of Sharpe ratios" stands in section 5 without a consequence. *Settle.* Volatility is a second moment: measure it for both books on the demeaned data before the freeze. If the gap is above about 2%, decide on the difference of Sharpe ratios (or on returns divided by realised volatility) and compute its error for that.

## 3. MUST FIX: E is not fit to be a second question

*What.* The clusters do not see that the one early choice is a single draw held for decades. *C:*

| World | true E | "shown" | allowed |
|---|---|---|---|
| random prices, 5 bp / 10 bp / with market drift | 0.00 / 0.00 / +0.01 | 0.08 / 0.08 / 0.11 | 0.05 |
| constant ranking, one for all, spread 0.20 / 0.30, truth held fixed | 0 on average over truths | lower end above its truth in 0.13 / 0.15, worst truth 0.17 / **0.23**; upper end below it in 0.16 / 0.21 | 0.05 |
| every market its own lasting mean | +0.04 | **0.27**; misses its mean in 0.14 and 0.22 | 0.05 |

In the last world the standard deviation of E is 0.088, the stated error 0.043. *R:* the plan says "up to 17%"; its own output has **22%** (slope 0.18, one good 0.18). The text says "never alone", yet E stands in `falsified_if` and changes the wording of verdict 1.
*Settle.* Demote it to section 5, without "shown", take it out of `falsified_if`, and let verdict 1 always read "that it must be repeated is not tested". Or replace the single first choice by the mean over many starting years and prove the 5%.

## 4. MUST FIX: "a gain worth having is ruled out" is true only for the average over all groups

*C.* A constant spread in the countries only: the gain inside the two country units is **+0.25** Sharpe, and verdict 2 is still given in 0.75 of worlds (with factors only, +0.24 inside, 0.36). The leave-out rule cannot see this: it finds what *carries* a result, not what a result *hides*. *Settle.* Words: "on average over these groups, weighted by years; a single group may differ", with D by family beside it.

## 5. MUST FIX: the 5% is stated for the wrong target

*R, C.* "Each end misses in 0.9 to 6.7%" reproduces from the output, but the truth there (`world()`, `true`) is the gain of the choices *that happened to be made*, not of the rule. With the truth held fixed and measured against the rule's mean gain, 10 truths a row:

| Truth | D misses, low / high | worst truth |
|---|---|---|
| constant, own, 0.10 to 0.30 | 0.06 / 0.06 | 0.08 / 0.09 |
| constant, one for all, 0.10 / 0.15 / 0.30 | 0.07, 0.08, 0.09 / 0.07, 0.09, 0.10 | 0.11 / 0.12 |
| new every 10 years, one for all | 0.02 to 0.05 / 0.03 to 0.06 | 0.07 / 0.08 |

Near a gain of 0.05 with one ranking for all, a false "below 0.05" comes in about 0.09 before the leave-out rule. Tolerable if said: "5 to 10%, depending on how alike the groups are". No new multiplier is needed for that, a true sentence is.

## 6. MUST FIX: what a second person still cannot read from text and config

I rebuilt it and had to guess at each of these.

1. **First choice.** History starts with the first *whole* year, and the 120 months end in November. January of year 1 to November of year 10 is 119 months, so the first choice falls in December of year 11, unless months before the first whole year may be used. This moves the start of all 14 units by a year; "1941 to 2021" fits only one reading.
2. **Row calendar.** "Dates on which any member has a value": of the unit, of the class, or of all futures? The planning code uses all 49 markets. It moves fill days.
3. **Drifted weights:** w x (1 + r), as in the code, or divided by the growth of the book?
4. **Month of a cost:** the code books the cost at a fill into the month that follows. Not said.
5. **"Ended one month before the fill"** for volatilities: is the return that ends at the *previous* fill day the last one in? Yes in the code.
6. **A member missing at the fill:** carried index, return zero, still in the count of members? When does it leave (the 25-row rule on which row, fill day or the day before)?
7. **Volatility for equal risk of the average:** of the mean of the seven scaled gross returns, I assume.
8. **Without the one-month setting:** is the first year of the unit kept? Is E repeated too (section 6, Counts, says so)?
9. **Shrunk choice:** the ten "years" are blocks of twelve months ending in November? Variances divided by n or n - 1?
10. **Choice made once** in the leave-outs and the entry cost at the first choice: is the start from zero positions charged, and does it fall into the first year?
11. Duplicate dates in the futures file are dropped in the code, not in the text.

## 7. Minor

- *R:* "this is about one month, decide it once" would be printed whenever the one-month leave-out fails, also when a verdict 2 is withdrawn. "Undecided" does not support an instruction. Say "hangs on the one-month setting" and stop.
- *R:* "If the agreement does not fall with distance, the ranking is constant and one decision would do" draws a conclusion from not seeing something, with no power given.
- *C:* "If both conditions hold" cannot happen: it needs a stated error below 0.0145, and it is 0.034 to 0.040.
- *R:* "Undecided" is also the likeliest outcome from about -0.01 and up to about +0.07 in the plan's own table, not only between 0 and 0.05.
- *R:* the title still speaks of "the lasting ranking". 1.73 and 0.025 were set with the simulations in view; the plan says so for 0.05 only.

## Attacks that failed

- **The interval of D on random prices.** No cost: misses 0.049 and 0.050, sd 0.042 against a stated 0.040. With costs or drift 0.055 to 0.074. 1.73 with two lags is adequate, through overlapping look-backs, drifting volatility and units that join late.
- **Rule levels.** Different between units (sd 0.5): 0.051 and 0.048. Falling from 1.0 to -0.4 over the sample: 0.035 and 0.045. Jumping by decade: 0.007 and 0.013, too wide, never too narrow.
- **The leave-out rule for verdict 1** does its work: all spread in the futures, verdict 1 before the rule 0.60, after it 0.02; industries 0.19 and 0.00 to 0.01. It also withdraws verdict 2 (factors only 0.54 to 0.35). Price: at an even spread of 0.15 verdict 1 falls from 0.36 to 0.29.
- **Skipped month and lag:** the choice no longer uses its own fill price. Costs of re-scaling are charged on both sides.
- The table of chances and the count of 70 truths agree with the output file.

## Of the first attack

Faults 1 (shape), 3 (family rule), 5 (closing price) and 6 (hurdle) are repaired. Fault 2 is repaired but for a sentence (7 above). Fault 4 is answered by E, which does not hold (3 above). Fault 7 is mostly repaired, the rest is in 6 above.

Scripts: `gain2.py`, `real2.py` in the same scratch folder as above.

# Last look before the freeze (fresh skeptic)

28 Dec 2026. Earlier notes in this file were not read before the end. Demeaned and made-up data only.

**How I would build it, written from plan and config before opening the code.** Union calendar per unit, carried index, present = more than 5 returns in 25 rows, all judged at the row before the last row of the month. Choice for year y: sum of net months December y-11 to
November y-1, held from the fill of December y-1 to that of December y. Average = mean of the seven positions, own turnover on the netted weights. Old choice of y = choice of y-10. D and K over the years with a choice, F over the years with both, each with its own volatility.
Choices the text leaves open and I would have had to make: does the average enter from cash on the first day of D, or run on from before? The same for the single settings in K and for the choice in F. Must a member be present at the start of the look-back, or only have a carried price there?
What is a missing month of a unit worth (zero, or left out)? What is "the last 120" if a month in between is empty?

Scripts: `/private/tmp/claude-501/s/348917095205/scratchpad/models_skeptic2/` (`own.py`, `compare.py`, `rebuild.py`, `presence.py`, `ftest.py`, `ftest2.py`, `pricesF.py`, `reg.py`). Computed unless marked "read" or "suspected".

## Findings, worst first

**A. The one real run stops before its result. MUST FIX before the freeze.** `run.py`, `register()`, calls `data_version.current(...)` for `french`, `jkp` and `futures_proxies`. None of the three is in `config/datasets.yaml` (`quantdesk/data_version.py` line 67 raises KeyError).
Checked: `register()` called unpatched on the made-up result of `constant_020`: `KeyError: 'french is not in datasets.yaml'`. On `--real` this comes after everything is computed and before a figure is printed, saved or registered. So nothing leaks and a second start is not blocked, but the
run "once" would be a crash, and a repair in `run.py` after the freeze needs an amendment. The dress rehearsal could not see it: `test_dress_rehearsal_of_the_real_run` replaces `data_version.current` by a stub (lesson 23 of the knowledge base).
To settle: enter the three datasets, record their versions (read: `quantdesk/data_version.py` says a test fails when a code in the register was never recorded), then call the unpatched `register()` once on a made-up result with QUANTDESK_NL_ROOT set to a scratch folder. `current()` also writes a checksum cache into the store.

**B. The text leaves open who has a look-back return. MUST FIX, one sentence.** `books.monthly` sets the price to NaN where the member is not present, and `raw_weights` divides two such prices: a member must be present at BOTH ends of the look-back. The text demands presence "for the signal" at the row before the fill and otherwise says that the
index carries its last value; my first reading was presence at the recent end only. Months whose gross return differs on random prices with the real gaps: RS industries 61, RS countries 151, RS factors 71, RS commodities 175, TS industries 37, TS countries 139, TS factors 49, other units 0.
Effect in 16 random-price worlds: D moves by 0.002 on average and 0.006 at most, F by 0.003 and 0.010; F passed the agreement limit of 0.01 in 1 of 16. A second version written from the text can therefore fail section 6 for no fault. To settle: say "present at the row before both fill days".

**C. Text and code, minor.**
1. History "from the first month in which all seven settings have a return": the code starts after the LAST month without one (`build`). No unit has such a gap, so no figure changes.
2. Where the average, the single settings and the yearly choice come from: "entry is from cash" does not say when. Code: average and singles run on from the start of the history, the choice enters at the start of D, the old choice at the start of F while the yearly choice runs on. Average entering at the start of D instead: D moves by less than 0.0001.
3. "Last 36 returns, at least 24, in which it was present": the code takes the last 36 months and asks for 24 filled ones, not the last 36 filled ones. Read.
4. Section 3 says "a fresh choice is worth more" in 6 to 7% of random-price worlds; `prices.csv` has 5.2 to 6.4%.
5. F rests on 417 unit-years from 1951 on, 57% of them industries and factors; the text gives share and years for D only.
6. `--series` is checked only after the result is saved; a wrong folder loses the series and the run cannot be repeated. Read.
7. Section 5: no difference found by reading. 33 register rows, as counted in the text. The table of chances, the misses and "at most 5.6%" agree with `chances.csv`.

## Point 1, the books
Own build of all 14 units from daily prices by section 1, on random prices with the real calendars and gaps: same first month in every unit, largest difference of a weight 1.5e-13, of a monthly gross return 7e-15 (with the reading of B that the code takes). Timing of choice, cost and volatility is as written.

## Point 2, the measure
Own version from the text, written before `measure.py` was opened, same monthly books, seed 1, cost once:

| Case | | own | repository | difference | error own | error repository | difference |
|---|---|---|---|---|---|---|---|
| constant_020 | D | 0.119728 | 0.119728 | below 1e-15 | 0.032448 | 0.032448 | below 1e-12 |
| | F | 0.013255 | 0.013255 | below 1e-15 | 0.039966 | 0.039966 | below 1e-12 |
| | K | 0.179963 | 0.179963 | below 1e-15 | 0.031490 | 0.031490 | below 1e-12 |
| ten_years_030 | D | 0.115448 | 0.115448 | below 1e-15 | 0.036265 | 0.036265 | below 1e-12 |
| | F | 0.206741 | 0.206741 | below 1e-15 | 0.041929 | 0.041929 | below 1e-12 |
| | K | 0.176303 | 0.176303 | below 1e-15 | 0.033916 | 0.033916 | below 1e-12 |

D without industries / countries / factors / futures / one-month setting: 0.1151, 0.1232, 0.1204, 0.1189, 0.1018 and 0.1123, 0.1098, 0.1097, 0.1365, 0.1033, both versions alike to 1e-15. F without each part, everything at double cost and all picks agree too. Turnover of choice and average from the weights: largest difference 1e-13. **The attack fails.**

## Point 3, F
Planted worlds, 1,000 each; standard error of the mean 0.001 to 0.0016.

| Age does not matter | mean F | lower end above 0 |
|---|---|---|
| no spread, level 0.3 | -0.0002 | 5.4% |
| constant ranking 0.30, own / one for all / held fixed | +0.003 / +0.002 / +0.001 | 5.2 / 6.6 / 4.1% |
| the same, level 0.9 to 0.2 in 1985 / -0.1 to 0.9 / +1.0 and -0.4 by decade | +0.001 / +0.003 / +0.002 | 6.2 / 6.0 / 6.1% |
| no spread, level +1.0 and -0.4 by decade | -0.0025 | 3.5% |
| constant 0.30, risk doubles every second decade | -0.002 | 3.9% |
| only cost ranks the settings, cost once / five times | -0.002 / +0.004 | 6.1 / 7.0% |
| spread 0.30 that ends in 1985 | +0.002 | 6.3% |
| constant 0.30, noise halves / doubles in 1985 / falls slowly | **+0.016** / -0.008 / +0.011 | **9.4** / 2.5 / 7.3% |
| settings' own volatility 0.7 to 1.6, level rises / falls in 1985 / changes by decade | +0.013 / +0.015 / -0.036 | 4.8 / 8.4 / 0.1% |

Random prices, 220 worlds each, error of the mean 0.003: constant drift +0.004 (5.0%), drift by decade -0.007 (1.4%), drift ending in 1985 -0.008 (3.6%), volatility by decade -0.007 (3.2%), with drift +0.001 (5.0%).
Two channels can lift F without age: noisier early data, and settings of unlike volatility under a changing level. Neither exists here in that size: noise between settings before 1985 against later is 0.84 to 1.04 (I planted 2), the volatilities of the settings of a unit lie within 9% of each other (I planted a factor of 2.3). Second moments only.
**F is what it claims; the attack fails.**
What F hides (minor, one sentence for the result page): a ranking that changes once. One break in 1990 at a spread of 0.30: mean F +0.07, shown in 42%; one break in 1970: +0.04, 20%. New every 10 or 20 years: 92 and 95%; every 5 years 47%. "Not shown" is no evidence against a single lasting change.

## Point 4, the gate (by reading)
No call in the folder reaches undemeaned books before the freeze: `run.py --real` meets `require_go` first, `books_of(None)` and `real_units(frozen=True)` meet it again; made-up cases put a random sign on every year or use random prices; `shape_of_data` returns calendars, volatility and correlations; the tests replace `_load` by made-up prices
and freeze in a temporary folder; exceptions name months and units, no returns; saved files hold planted worlds only. Three ways around it, all deliberate, none likely by accident:
1. `books.build_units(books._load(cfg), cfg)` typed by hand.
2. A blind unit still carries the real weights: next month's drifted holdings minus this month's position, summed, is the undemeaned return. No code does this. The docstring "is removed before the function returns" promises more than it keeps.
3. QUANTDESK_NL_ROOT set to a folder in which someone has frozen a copy of the plan: `require_frozen` reads plan and freeze there, the code check looks here. `rehearse.py` sets that variable only for a plan that is frozen already.
**The gate holds against accident.**

## Verdict
**Stands with these limits:** design, measure and gate hold. A and B are repairs of minutes and change no figure of the plan.

Former last line: do not freeze, because the real run would stop with a KeyError in `register()` (french, jkp and futures_proxies are missing in `config/datasets.yaml`) and the text does not say that a member must be present at both ends of the look-back

## Repairs checked
Checked on the working copy (plan hash e552023dd0ae, uncommitted): only the repairs, no real mean built, `--real` never called.
- **A is repaired.** Computed: the unpatched `register()` on a made-up result (random prices with drift) with the hashes of the five real files and QUANTDESK_NL_ROOT in the scratch folder wrote 33 rows, counted as 33 trials. Nothing is written into the store. JSON, tables and the 14 series files were written from the same result with numpy errors raised. The 17 tests pass.
- **Lines only the real run reaches (read).** `books_of(None)` builds both sets through the gate; `long_share` is walked by the random-price cases (9 entries); `res["frozen"]` takes columns that `frozen.csv` has; `res["files"]` is set before `register`; `--series` is now looked at before anything is computed. No fault found.
- **B and the other sentences agree with the code:** presence at both ends, 36 months with 24 filled ones, entries from cash, start of the history, 5 to 6%, 417 and 557 unit-years, what F hides.
- Minor, no obstacle: the "one corrected run" of section 6 is refused by `stop_if_done` as the code stands (result and register rows exist). The amendment must then name that line too. The first run is not touched by it.
- The freeze must name the commit that holds these repairs; `require_go` refuses otherwise.

freeze
