# Skeptic on the result of ml_setting_persistence (models-r01)

28 Dec 2026. Read: result.json and the four tables, the frozen plan, chances.csv. Computed: from the saved monthly net series to 2021 (statistics only), scripts `result.py` and `pooled.py` in `<scratch folder>/models_skeptic2/`.
The checker was not read. D and F come out of the saved series as reported (-0.053, error 0.035; +0.018, error 0.046). Plan, config and code are unchanged since commit 29e4a936 (git diff empty), 33 register rows.

## The skeptic, worst first

**1. The verdict holds for a group held alone, not for all groups held together. LIMIT, must stand beside the verdict.** D is the mean of 14 differences of Sharpe ratios, each taken inside one unit. An owner who runs the rules on many groups gets the Sharpe ratio of the sum. There the lead of the average is gone (computed; every unit at volatility one, equal weights; bootstrap of three-year blocks):

| Book of units | Choice | Average | Difference | 5% to 95% | Mean D inside the units |
|---|---|---|---|---|---|
| all, 1941 to 2021 | 0.964 | 0.937 | **+0.027** | -0.060 to **+0.115** | -0.053 |
| all, 1985 to 2021 | 0.842 | 0.834 | +0.007 | -0.134 to +0.142 | -0.057 |
| all 14 there, 2010 to 2021 | 0.148 | 0.277 | -0.129 | -0.329 to +0.128 | -0.081 |
| relative strength | 0.782 | 0.726 | +0.056 | -0.039 to +0.155 | -0.022 |
| own trend | 0.849 | 0.918 | -0.069 | -0.159 to +0.018 | -0.071 |

Why: groups that choose hold different look-backs, so their books move together less (mean correlation since 2001: 0.16 against 0.25). Choosing gives up smoothing inside a group and gets some back between groups. For the joint book a gain of 0.05 is NOT ruled out, and neither is a loss.
The result file already shows a trace of it: largest loss of all units together 18.2% for the choice, **25.1% for the average**. The plan said beforehand that both would be shown; leaving the second figure out would hide the one place where the average does worse.
What it changes: "take the average" as a rule for the desk's whole book is not shown. It does not favour choosing either. To settle: state the limit; a test of the joint book would be a new question with its own plan. I pass this on as a limit, not as a better variant.

**2. The largest part of D comes from a few years.** Most negative contributions to D: 2003 -0.014, 2008 -0.012, 2013 and 2015 -0.009 each, 2021 -0.006. Without the three worst years D is -0.019 (upper end +0.033), without the five worst -0.002 (upper end +0.050, just at the limit). Cutting only bad years is one-sided and harsh, so this does not overturn the verdict, but the size "-0.05" is not to be quoted as an effect.
47 of 81 years are negative. The third of years with the most volatile markets: D -0.158 (-0.301 to -0.015); the other two thirds: -0.023 (-0.093 to +0.047).

**3. 1941 to 1962 says nothing.** Two units, 44 unit-years: +0.003, upper end 0.11. 66% of the unit-years lie after 1992. "Over 1941 to 2021" is true of the count, not of the weight. With every calendar year equal D is -0.034, upper end +0.027.

## 1. Does the verdict follow?
Yes, word for word (read and recomputed). Upper end of D +0.007 is below 0.05; lower end of D is not above 0, so verdict 1 is out; all five repetitions lie below 0.025 (the highest, without the one-month setting, -0.041); the Sharpe ratio of the average is 0.51, so no added words. The upper end is above 0, so "choosing is worse" may NOT be said, and the text does not say it.
- Margin: 0.043 at the upper end; the interval would have to be 2.96 errors wide instead of 1.73 to reach 0.05. The nearest repetition is 0.066 away from 0.025. At double cost: upper end +0.011, nearest repetition -0.027.
- The known fault: the worst miss of an upper end against the mean of the rule is 12.9% (chances.csv, one ranking for all, held fixed). That is what an error 1.53 times as large would give. Then the upper end is +0.039, still below 0.05. Read as a statement about the rule, "ruled out" carries a miss of up to 13%, not 5%, and with that reading the upper end is not near zero.
- In the table of chances a truth with D of 0.05 or more got verdict 2 in at most 6.7% of worlds.
- Bootstrap of calendar years, blocks of 1, 5 and 10: 95% point between 0.000 and +0.006, share above 0.05 at most 0.2%. **The attack on the verdict for single groups fails.**

## 2. What carries it
- Units: 10 of 14 negative. Leaving out any one, D is at most -0.045 (without bond futures) and the upper end at most +0.020. Lowest: relative strength in currencies -0.293, on 12 years only. Every unit equal: -0.074.
- Families: all four negative, countries most (-0.157, error 0.140). Own trend -0.071 (-0.136 to -0.005), relative strength -0.022 (-0.107 to +0.063).
- Decades: 1941 to 1950 +0.079 and 1991 to 2000 +0.038 positive, six negative, 2001 to 2010 most (-0.144). Without that decade D is -0.024, upper end +0.036.
- Cost: hardly matters (-0.053 and -0.043).
- **Did choosing pay anywhere?** I looked at 33 cells at single cost: 14 units, 4 families, 3 periods, 8 decades, 2 rules, 2 kinds of years. In none is the lower end above zero; one or two would be expected by chance alone if nothing were there. The best, commodity relative strength at +0.093 (-0.068 to +0.255), is what the best of 14 noisy units looks like. Nobody may name it as the place where choosing works.

## 3. Smoothing or bad picking?
D = K minus smoothing, exactly: -0.053 = +0.050 - 0.102. The choice does not pick badly. It did somewhat better than the mean setting (K +0.050, -0.005 to +0.104), which is not shown at single cost and shown at double cost (+0.010 to +0.110), where avoiding expensive settings is enough. What it gained is about half of what it gave up. The verdict's text says no more than that.
Wrong would be: "past data say nothing about the settings", "the choice picks no better than chance", "averaging finds better settings". Smoothing is arithmetic for a rule that earns (Sharpe ratio 0.51 here); for a rule that earns nothing it vanishes.

## 4. The fresh choice (F)
F +0.018, interval -0.061 to +0.097: a fresh choice may be worth up to 0.10 Sharpe, **one point a year at a volatility of 10%**, or cost 0.6 points. That is twice the gain the plan calls worth having. By the table a ranking that lasts ten or twenty years at a spread of 0.20 (true F 0.09) lies inside the interval; one at 0.30 (0.16) lies outside it. A single lasting change is mostly not seen.
May be said: "In these two rules a yearly choice among seven look-backs from ten years of data did not beat holding all seven in a group. Whether a new choice beats an old one stays open."
Sentences that would be wrong:
- "Estimating settings anew does not help" or "old settings are as good as fresh ones". Not shown is not shown to be zero.
- "Adaptive parameters are refuted." Tested were one parameter, one way of choosing, once a year, from ten years. Faster ways, volatility estimates, weights between rules and models are not touched.
- "Settings should be fixed once." The single early choice also trails the average (-0.031, upper end +0.012), and choice against once is open (-0.022, -0.074 to +0.031).
- "The average beats choosing." The upper end of D is above zero.
- "The average is the better book for all groups together, or the safer one." See finding 1.
Holding all settings is itself a rule that needs no estimate; it does not contradict estimating other things anew.

## 5. The blocks of section 5
- Agree: double cost (-0.043); long-only -0.046 (-0.081 to -0.011); all past -0.058 (-0.111 to -0.004); shrunk choice +0.005 (-0.012 to +0.022), that is, no gain; fixed 12 months -0.028 (-0.105 to +0.050). The two upper ends below zero belong to blocks without a verdict and may not be used to say "worse".
- Agreement by distance: after costs 6 to 10 years apart "the settings differ lastingly" (0.0125 against a band to 0.0116). Before costs no distance passes, at double cost three do. So it is the cost of the fast settings, as the plan warned. One of four just above a 90% band is chance level. Not a contradiction.
- Against: the largest loss (finding 1).
- Odd data: own trend in currency futures, **January 1999, 12.8 standard deviations** of its month (average -3.6 at a yearly volatility of one). Looked up in the futures file: the Brazilian real, daily moves of -9.7, -4.2, -4.9, -6.9 and more after its peg was given up. Real, not a data fault; its size comes from weighting a pegged currency by its small past volatility. Without that month D is -0.059, without the unit -0.058. No other month needs a look: the next are October 2008 in industries (9 to 10) and June 1988 and February 2008 in farm goods (7).
  All months cut at 4 standard deviations: D -0.063 (-0.125 to -0.001). Relative strength in currencies loses after costs in both books (-0.19 and -0.48); 12 years, no weight in the result.

## 6. My checks, all described only, to be counted
Differences with an interval: old choice, choice made once minus average, choice minus average in the months of F (3); own trend, relative strength (2); each unit left out (14); 1, 3 and 5 worst years left out (3); decades alone (8) and left out (8); years equal, units equal (2); volatile and other years (2); bootstrap with three block lengths (3);
both books scaled by their past volatility instead of the realised one (1: -0.101, -0.182 to -0.021); months cut (1); joint books (6, five in the table, the sixth is futures alone: +0.019, -0.127 to +0.167); January 1999 left out (1). **54 in all.** Without interval: largest losses by unit and by period, correlations between units, extreme months, one look at raw currency returns of June 1998 to January 1999.
None of them is a better variant and none may be quoted as one.

stands with limits: it speaks about each group held alone (for all groups held together the average's lead is gone, +0.027 for the choice with -0.060 to +0.115, and the average had the larger loss, 25% against 18%); "a gain worth having is ruled out" may be said, "choosing is worse" may not; F leaves up to 0.10 Sharpe open and says nothing against estimating anew
