# ml_setting_persistence: take the average of all settings, inside a group of markets

**Picking a rule's look-back each year from the last ten years did not beat holding all seven look-backs at once. On average over 14 groups of markets, a gain worth having (0.05 Sharpe) is ruled out. Whether a fresh choice beats an old one stays open.**

A measurement, no strategy. Two rules (relative strength, own trend), choices from 1941 to 2021, after costs, traded a day after the signal. Nothing after 2021 was read.

## Read this first

1. If the true gain of choosing lies near zero or a little above, "undecided" was the likeliest outcome. It came out clearer than that.
2. A choice from ten years of data cannot use rankings that change every five years or faster. "Take the average" does not speak about quicker ways of adapting.
3. It is an average over all groups and all years; a single group may differ. It holds for these two rules only, and industries and factors make up nearly half of the unit-years.
4. The second question (is a fresh choice worth more than an old one?) hides a ranking that changes only once. "Not shown" does not mean "no".
5. **It speaks about each group held alone.** If all 14 groups are held together, the lead of the average is gone (below, "Limits").

## The verdict

| Question | Measure | Estimate and interval | Second version, own code | Verdict |
|---|---|---|---|---|
| Does the yearly choice beat the average? | D | **-0.053** (-0.113 to +0.007) | -0.041 (-0.098 to +0.016) | **2: take the average.** Upper end below 0.05 |
| Is a fresh choice worth more than one ten years old? | F | +0.018 (-0.061 to +0.097) | +0.036 (-0.021 to +0.092) | not shown |
| Does the choice know anything? (condition only) | K | +0.050 (-0.005 to +0.104) | +0.058 (+0.007 to +0.110) | |

Figures are differences of Sharpe ratios. In money, at a yearly swing of 10%: choosing cost about 0.5 points a year (from 1.1 lost to 0.1 won).

- **It hangs on no part.** Without industries, countries, factors, futures or the one-month setting D lies between -0.064 and -0.041; the verdict needed all five below 0.025.
- **At double cost** the same: D -0.043 (-0.098 to +0.011).
- **Why.** The choice does not pick badly. It came out about 0.05 better than a typical single setting, at the edge of chance. But seven settings together swing less than one, and that was worth 0.10. The choice won back half of what it gave up.
- "Choosing is worse than averaging" is **not** shown: the interval reaches above zero.

## What it means for rules that estimate their settings anew

- **For the look-back of such a rule in one group of markets:** hold all sensible settings in equal parts instead of picking the best of the past ten years. That is simpler, and on average over the groups it gave up nothing worth having.
- **It says nothing against estimating anew as such.** A fresh choice may still be worth up to 0.10 Sharpe more than an old one, about one point a year at a swing of 10%. Tested was one setting, one way of choosing, once a year. Volatility estimates, weights between rules, learned models and faster ways were not touched.
- **It is no case for fixing one setting for good either.** The fixed 12 months did not beat the average (-0.028, -0.105 to +0.050; own trend, years outside the study that made it known).
- Wrong conclusions would be: "adaptive settings are refuted", "old settings are as good as fresh ones", "the average is the safer book".

## Limits

- **All groups together: open.** The skeptic put the 14 groups into one book, after the result was known and outside the plan: the choice has a Sharpe ratio of 0.96, the average 0.94, a difference of **+0.03 (-0.06 to +0.12)**. Groups that choose hold different look-backs and move together less. A gain worth having is not ruled out there, nor is a loss.
- **The average had the larger loss** in that joint book: 25% against 18% for the choice, both at a swing of 10%.
- **A few years carry the size.** Without the three worst of 81 years D is -0.02, without the five worst about zero, and then the upper end is at the limit. So "-0.05" is no effect to be quoted; the verdict rests on the upper end.
- The years to 1962 decide nothing (two groups). Two thirds of the unit-years lie after 1992.
- **The 5% at each end is too kind.** It speaks about the picks that were made. Read as a statement about the rule, up to 13% may lie above the upper end if all groups share one ranking. The skeptic's widened upper end is +0.04, still below 0.05.
- **Did choosing pay anywhere?** In the first version the lower end is above zero in none of 33 cells (groups, families, periods, decades and the like). The best, commodity relative strength, does not survive the second version (+0.093, then +0.024).
- Industries, countries and factors are published portfolios that nobody can buy; costs there are a convention. Not blind: trend had been read on most of these markets, always as one figure or an average.

## The second version, and a difference that is ours to explain

An independent checker rebuilt everything from the plan and the config alone. **The verdicts agree, the figures miss the plan's tolerance** (D by 0.011, allowed 0.01; F by 0.018; the error of F by 0.013, allowed 0.005).

The one cause: 7,250 Sunday rows in the futures file, mostly from 2009 on. The plan says that weekend rows are dropped, not whether before or after returns are computed. Our code computed returns first and so lost the moves from Friday to Sunday evening. The checker dropped the prices first and kept them.
**Ruling of the head, 28 December 2026:** the text allows both readings, so neither is a fault, no corrected run is opened, both figures stand and the verdict is the same in both. The head recomputed D of the first version from the stored series with own lines: -0.0526, error 0.0347, 557 unit-years.
With our order his code gives our figures (60 lines, to 0.00002). By the plan's rule for two readings of the text both results are published, and as the verdicts are equal the verdict stands. In substance **his order is the better one**, since a holder earns those moves. Figures of single futures groups should not be quoted: relative strength in currencies turns from -0.29 to +0.37 on 12 years.

## Described, without a verdict

| Item | First version | Second version |
|---|---|---|
| Smoothing: average minus typical single setting | +0.102 (+0.073 to +0.131) | +0.099 (+0.070 to +0.129) |
| Choice shrunk towards the average, minus average | +0.005 (-0.012 to +0.022) | |
| Choice from all past years, minus average | -0.058 (-0.111 to -0.004) | |
| Yearly choice minus one early choice kept | -0.022 (-0.074 to +0.031), interval too narrow | |
| Long-only books (top third minus T-bill), choice minus average | -0.046 (-0.081 to -0.011) | -0.028 (-0.061 to +0.005) |
| Long-only, smoothing | +0.053 | +0.053 |

- The long-only line also hangs on where the T-bill is taken off: only where returns contain it (as here), or in all groups, which takes it off twice in most; then the sign turns (+0.05). No conclusion for long-only books should rest on it.
- Smoothing is arithmetic for a rule that earns (Sharpe ratio of the average here 0.51 per group). For a rule that earns nothing it vanishes.
- Do rankings last? Before costs, at no distance beyond chance. After costs a little: the fast settings cost more, every year.
- The choice changed at about 3 of 10 dates. Largest single month: own trend in currencies, January 1999, when Brazil gave up its peg. A real event; without it D is -0.059.

## How it was tested

Plan frozen on 28 December 2026 at commit 29e4a936, before any mean of these books was seen; one run; 33 rows in the register. Chances of each verdict on made-up truths stand in the plan.
A skeptic attacked the plan twice: the first main measure fell, because it said "choosing pays" where nothing was gained. A fresh skeptic then compared code and text and found a call that would have broken the run. The skeptic's look at the result adds 54 described checks; none is a better variant.

Files: `result.json`, `figures.csv`, `units.csv`, `agreement.csv`, `years.csv`. Code: `scripts/research/center/models/persistence/` (first version), `scripts/research/center/models/check/` (second). Notes: `docs/research/center/departments/models/notes/models-r01_skeptic_plan.md`, `models-r01_skeptic_result.md`, `models-r01_checker.md`. Monthly series stay in the local store.
