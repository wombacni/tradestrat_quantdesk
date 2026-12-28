---
id: ml_setting_persistence
title: "Does choosing a rule's setting from past data pay, and does choosing it anew? Look-backs of two rules in 14 groups of markets, a measurement"
team: "research center, department models, round models-r01 (approved by the head as a test on 28 Dec 2026)"
published_evidence:
  - "Etienne, Ohana, Benhamou and others 2025, arXiv 2510.23150v2 (parts, opened by the lead): AGAINST and FOR. 23 futures 2013 to 2025, after costs: equal weights on five trend lengths 0.79, re-optimised 0.72, re-optimised only where past weights were stable 0.86; no test of the gap, authors sell such products"
  - "Levy, Lopes 2021, arXiv 2106.08420 (parts, opened by the lead): FOR. 56 futures 1980 to 2020, after costs: selecting look-backs 1.17 and 1.23, averaging them by probability 1.05 and 1.06; no equal-weight rival, no test"
  - "Vojtko, Padysak 2019, Quantpedia, How to Choose the Best Period for Indicators (article read): NEITHER. Best three of 13 look-backs re-chosen monthly 8.5% a year with a largest loss of 40%, all 13 held 7.8% and 35%; no costs, no test"
  - "Elliott 2011, Averaging and the optimal combination of forecasts, working paper (parts, scout): AGAINST where options are alike; the most to gain over the average is small when they move together"
role: alpha
universe: "14 units: relative strength and own trend on 49 US industries, 21 developed country markets, 153 US factors; own trend in six futures classes; relative strength in commodity futures and in currency futures"
dataset: "ext/french (49 industries daily, daily factors for the T-bill), ext/jkp (country markets and US factors, daily, capped value weights), ext/futures_proxies (carver_multiple, 49 markets)"
dev_start: 1926-07-01
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2025-12-31
replication: []
benchmark: "the average of all settings of the same rule on the same markets and days"
factors: []
headline: grid_average
grid: {lookback_months: [1, 3, 6, 9, 12, 18, 24]}
costs: {bps: 5}
cash: zero
sizing: "every setting of a unit at equal risk by its own past volatility; compared books at volatility one; units weighted by the length of their history"
lag: 1
max_tier: C
falsified_if:
  - "'choosing the setting from past data beats the average of all settings' is not supported unless verdict 1 is reached"
  - "'choosing beats the average by a gain worth having (0.05 Sharpe)' is refuted if verdict 2 is reached"
  - "'a fresh choice is worth more than an old one' (the case for re-estimating) is not supported unless the lower end of F is above zero"
---
# ml_setting_persistence: does choosing a rule's setting from past data pay?

**Status.** A measurement, no strategy. It opens no paper book, cannot reach a tier and proposes nothing to trade; the futures are material, not a futures book. Locked years are named because the form
needs them; **they are not read.** Written before any mean or Sharpe ratio of these books was seen by the department.

**The question.** The owner prefers rules that estimate their settings anew. The rival is simple: hold all settings at once, in equal parts. A choice beats that average only if it picks well enough to make up for the smoothing it gives up, since
seven settings together swing less than one. Measured for one setting, the look-back, in two rules, on 14 groups of markets.

Two questions, two measures. **D:** does the yearly choice beat the average? It decides what the desk should do. **F:** is a fresh choice worth more than one that is ten years old? It speaks to re-estimating as such.

**Said beforehand, and to stand at the top of the result page:** (a) if the true gain of choosing lies near zero or a little above, the likeliest outcome is "undecided" (the table in section 4 says where); (b) a choice from ten years of data cannot use rankings that change every five years or faster, so
"take the average" does not speak about quicker ways of adapting; (c) it speaks about an average over all groups and over 1941 to 2021, a single group may differ; it holds for these two rules only, and industries and factors make up nearly half of the unit-years.

**Not blind.** Trend was read on these industries (`ind_trend`), futures (`xa_trend`, `trend_restart`, `x_futures_eight_signals`) and countries (indices, `ind_trend`), always as one figure per rule or as an average. Nobody here
has compared choosing with averaging on them, except `trend_restart` for its own rule (48 futures, 1995 to 2012: -0.05 to -0.11). The lead's prior: verdict 2 with 0.60, undecided 0.32, verdict 1 with 0.08.

## 1. Units, books, timing

| Rule | Units |
|---|---|
| **RS**, relative strength: equal weight in the top third by return over the look-back, minus the equal weight of the group | industries, countries, factors, commodity futures, currency futures |
| **TS**, own trend: long after a rise over the look-back, short after a fall, each market at equal risk | industries, countries, factors, futures in farm goods, metals, energy, currencies, bonds, shares |

All lists, file names and constants: `config/research/ml_setting_persistence.yaml`, part of this plan.

- *Data.* French 49 industries, value weighted, daily from July 1926 (for TS minus the daily T-bill of the French factor file, last value carried). JKP country markets, daily from 1986, 21 developed countries without the US, only days with at least 20 stocks; emerging markets are left out because
  hyperinflation makes their dollar returns meaningless (Zimbabwe 2008). JKP US factors, daily from 1950. Futures: returns within one contract (`loaders_xasset.roll_safe_returns`), one contract a market; mini and micro contracts of the same market are left out.
  Countries and futures: rows on weekends dropped, daily returns cut at 25% either way.
- *Calendar of a unit.* Its rows are all dates on which any of its own members has a value (after the filter above; for futures: duplicate dates of a contract are dropped, the first kept). A member's price index carries its last value over missing days; it counts as present on a row if it had more than 5 returns in the 25 rows
  up to and including that row. **A look-back return exists only if the member is present at both ends**, on the row before this fill day and on the row before the fill day L months earlier; the count of members counts those that have one. A member that ends earns its carried index until the next fill day and is gone then.
- *Fill day* = last row of a calendar month. Holding period m = from the fill close of month m-1 to the fill close of month m. **Look-back L** = index at the row before the fill day, divided by the index at the row before the fill day L months earlier, minus 1: signal through F-1, fill at the close of F.
- *RS book.* Members with a look-back return, at least 6. Top third = percentile rank (ties averaged) above 2/3. Weight = 1 / number in the top third, minus 1 / number of members.
- *TS book.* Sign of the look-back return divided by the member's volatility, divided by the number of members with a weight. Volatility = standard deviation (n - 1) of the member's returns over the last 36 holding periods, counting only those in which it was present on both fill days, at least 24 of them; the last one ends at the *previous* fill day.
- *Equal risk.* The weights of a setting's book are divided by the yearly volatility (standard deviation x root of 12) of that book's own gross returns over the last 36 holding periods, at least 24, the last one ending at the previous fill day.
- *Costs.* On the equal-risk weights. Turnover = sum of |new weight - old weight x (1 + the member's return over the holding period)|, not divided by the growth of the book. 5 bp per unit of turnover, currency and bond futures 2 bp. A trade at the fill of month m-1 is charged to holding period m. Entry is from cash: the average and the single settings run on from the start of the unit's history, the yearly choice enters at the start of D, the old choice at the start of F.
  Changes of setting and of risk size are charged the same way. All is repeated at double cost, with the choices made anew. Published portfolios cannot be bought; there the cost is a convention that charges fast settings.
- *History of a unit:* from the first month from which on all seven settings have an equal-risk return without a gap, to 2021. Comparisons use whole calendar years only.

## 2. The compared books

1. **Average:** the mean of the seven equal-risk positions, netted.
2. **Yearly choice:** at the last fill day of each year, the setting with the highest sum of net equal-risk monthly returns over 120 holding periods. The 120 end at the fill day *before* (end of November), so the choice sees nothing of the close at which it trades. They may begin before the first whole calendar year.
   A tie goes to the shorter look-back. First choice when 120 such months exist.
3. **Old choice:** the same rule with 120 holding periods that end ten years earlier: in each year the setting that the yearly choice picked ten years before.

**Volatility one.** Before two books are compared, each one's net return is divided, unit by unit, by its own yearly volatility (standard deviation, n - 1, x root of 12) over exactly the months compared. The scaling by past volatility leaves books at 1.0 to 1.3 instead of 1, and not alike; without this step the riskier side would be paid for its risk. So every difference below is a difference of Sharpe ratios.

## 3. The two measures

**D** = 12 x mean, over all unit-months from the first full year of the choice on, of (net return of the yearly choice - net return of the average), both at volatility one. 0.05 means half a point a year on a book with a volatility of 10%. Each unit counts by its years.

**F** = the same for yearly choice minus old choice, over the unit-years in which both exist. Both look at ten years of data and change equally often; only their age differs. If the ranking of the settings never changes, F is zero on average however large the differences are. If rankings change every ten or twenty years, F is above zero.

**K** = the same for yearly choice minus the mean of the seven single settings (each at volatility one): does the choice know anything?

*Error.* All units of a calendar year form one cluster, because they are not independent. With x(u, m) the monthly difference and e(y) = sum over the unit-months of year y of (12 x x(u, m) - D): variance = [sum of e(y)^2 + 2 x (2/3 x sum of e(y) e(y-1) + 1/3 x sum of e(y) e(y-2))] / (number of unit-months)^2.
Interval = D plus and minus 1.73 standard errors: about 5% may lie outside at either end. All units run to 2021. A negative variance is set to zero. The volatilities used for scaling are taken as known.

*Why this and not a measure of persistence.* The first draft judged by the agreement of rankings between years. The skeptic showed that such a measure sees how unequal the settings are, not what a choice gains: one poor setting made it say "choosing pays" in 99% of worlds where nothing was gained.
D is the quantity the decision needs. It assumes no shape of the ranking, contains its own break-even (the smoothing given up, the cost of switching) and sees rankings that change every ten or twenty years as far as the choice can use them.

*How good the error is.* Final code, 83 planted truths of 1,500 worlds (five shapes of the ranking; constant or new every 20, 10, 5 years; own ranking per unit or one for all; spread in one family only; rule Sharpe -0.30 to 0.50; four truths held fixed). Measured against the gain of the choices that happened to be made, each end of D misses in 0.5 to 6.8%,
of F in 0.9 to 6.7%. Measured against the mean gain of the *rule*, with the truth held fixed and one ranking for all, an end of D misses in up to 14% and of K in up to 15%: there a constant ranking makes the same choice right or wrong in all units for decades. **So the interval of D speaks about the picks that were made; read as a statement about the rule, "5%" means 5 to 14%, depending on how alike the groups are.** With a true gain of zero or less verdict 1 comes in at most 5.6% of worlds. F keeps 4 to 6% there too, because two choices of equal length of data are compared.
On random prices through the whole construction (220 worlds or more in each of four forms: with and without cost, with and without a common rise of all markets) verdict 1 comes in 2 to 5% and "a fresh choice is worth more" in 5 to 6%. K alone is no sign of skill: if all markets rise together, its lower end is above zero in 30%, because long look-backs are long more often. It is a condition, never a finding.

## 4. Verdicts

| | Condition | Reading |
|---|---|---|
| **1. Choosing pays** | lower end of D above 0 **and** lower end of K above 0 | choosing from past data beats the average, and because it picks well |
| **2. Take the average** | upper end of D below 0.05 | on average over these groups and years a gain worth having is ruled out; if the upper end is also below 0: choosing is worse |
| **3. Undecided** | neither, or withdrawn | |

The condition on K is there because averaging helps only a rule that earns. If a rule loses, the average of its settings has a *worse* Sharpe ratio than one of them, and D is above zero although the choice knows nothing (found by the skeptic). The Sharpe ratio of the average stands beside D; if it is not above zero, the verdict carries the words
"the rules themselves earned nothing after costs". If D is shown above zero and K is not, the page says "D is above zero, but not because the choice picks well", and this comes before verdict 2: verdict 3. If both 1 and 2 are met, the reading is "better, but by less than is worth having", and it counts as 2.

**Nothing may hang on one part.** D is computed five more times: without industries, without countries, without factors, without futures, and without the one-month setting (six settings, their own choice and average, the same months as with seven; one month may differ for reasons that have nothing to do with choosing: reversal, stale prices).
Verdict 1 stands only if all five estimates of D are above 0.025, verdict 2 only if all five are below 0.025, the middle between "nothing" and "worth having". Otherwise the verdict is "undecided, hangs on ...", and the part is named. If it hangs on the one-month setting, the page
says "hangs on the one-month setting" and stops there. This finds what carries a result, not what an average hides; D by family stands beside the verdict.

**The second question, own verdict:** "a fresh choice is worth more" if the lower end of F is above zero; "not shown" otherwise. It changes no word of verdict 1 or 2. Together they read, for example: "Take the average. If one chooses at all, choose anew." F is also given without each of the five parts; if any of them is not above zero, "shown, but hangs on ...".

**Why 0.05.** Half a point a year at a volatility of 10%. Averaging is simple and cannot be tuned, so a choice has to offer that much. The margin, the middle of 0.025 and the factor of 1.73 were set with the simulations in view: against the strict question (above or below zero) nearly everything within 0.06 of zero would stay open.

**Chance of each verdict in per cent, choosing pays / average / undecided** (final code, rule Sharpe 0.3, 1,500 worlds a cell; `scripts/research/center/models/persistence/chances.csv`):

| Spread between settings | constant, own | constant, one for all | new every 20 years, own | new every 10 years, own | new every 10 years, one for all | new every 5 years, own |
|---|---|---|---|---|---|---|
| 0.00 | 0 / 96 / 4 | 0 / 97 / 3 |  |  |  |  |
| 0.05 | 0 / 92 / 8 | 0 / 90 / 10 | 0 / 94 / 6 | 0 / 95 / 5 | 0 / 94 / 6 | 0 / 96 / 4 |
| 0.10 | 1 / 64 / 35 | 3 / 55 / 42 | 0 / 78 / 22 | 0 / 88 / 12 | 0 / 83 / 17 | 0 / 93 / 7 |
| 0.15 | 19 / 15 / 67 | 27 / 14 / 60 | 5 / 37 / 58 | 0 / 71 / 29 | 1 / 57 / 42 | 0 / 88 / 12 |
| 0.20 | 75 / 0 / 25 | 71 / 1 / 28 | 35 / 5 / 60 | 5 / 35 / 60 | 8 / 26 / 66 | 0 / 78 / 22 |
| 0.30 | 100 / 0 / 0 | 96 / 0 / 4 | 99 / 0 / 1 | 65 / 1 / 34 | 44 / 2 / 53 | 4 / 39 / 58 |
| *true D at 0.10, 0.20, 0.30* | -0.03, +0.10, +0.24 | -0.02, +0.12, +0.27 | -0.04, +0.05, +0.16 | -0.06, +0.00, +0.08 | -0.05, +0.01, +0.09 | -0.07, -0.04, -0.00 |
| *F shown, %, same* | 4, 5, 5 | 5, 5, 5 | 16, 65, 94 | 14, 56, 94 | 13, 47, 72 | 9, 24, 48 |
| *true F, same* | +0.00, +0.00, +0.00 | +0.00, +0.00, +0.00 | +0.03, +0.09, +0.16 | +0.03, +0.09, +0.16 | +0.03, +0.09, +0.18 | +0.01, +0.04, +0.08 |

The same by what the rule itself earns:

| Sharpe ratio of the rule | -0.30 | -0.15 | 0 | 0.10 | 0.30 | 0.50 |
|---|---|---|---|---|---|---|
| constant, own, spread 0.00 | 5 / 2 / 93 | 4 / 21 / 75 | 1 / 55 / 43 | 0 / 75 / 25 | 0 / 96 / 4 | 0 / 100 / 0 |
| constant, own, spread 0.10 | 55 / 0 / 45 | 49 / 1 / 50 | 28 / 8 / 64 | 11 / 22 / 67 | 1 / 64 / 35 | 0 / 92 / 8 |
| constant, own, spread 0.20 | 100 / 0 / 0 | 100 / 0 / 0 | 98 / 0 / 2 | 97 / 0 / 3 | 75 / 0 / 25 | 32 / 6 / 62 |

**Said beforehand.** "Undecided" is the likeliest outcome where the true D lies between about -0.01 and +0.07. A gain of 0.10 is found in about three of four cases, a gain near zero is called "average" in about one of three. The spread at which choosing breaks even is about 0.12 for a ranking that never changes, 0.15 to 0.20 for one that lasts ten or twenty
years. If the rules earn little or nothing, choosing has less to beat and "average" is harder to reach. For F: a ranking that lasts ten or twenty years is seen in about half to two thirds of cases at a spread of 0.20 and in 7 to 9 of 10 at 0.30; "not shown" at a spread of 0.10 says nothing. **F hides a ranking that changes only once:** one break in 1990 at a spread of 0.30 is seen in 42% of worlds, one in 1970 in 20%. F rests on 417 unit-years from 1951 on, D on 557 from 1941 on.

## 5. Beside it, without a verdict

1. Average minus the mean single setting (smoothing) and shrunk choice minus average, with the same kind of interval.
   *Shrunk choice:* position = W x choice + (1 - W) x average; W = max(0, 1 - noise / seen), from the same 120 months cut into ten years: seen = variance between the seven settings of their ten-year mean; noise = mean over settings of the variance over the ten years of (year sum minus the mean of the settings), divided by 10. The ten years are blocks of twelve holding periods ending in November; variances with n - 1.
2. The same difference D for a choice from *all* past months, and the yearly choice minus a choice *made once*, at the first date, and kept (no verdict: its interval is too narrow, because the one early choice is a single draw held for decades).
3. *Does the ranking last?* Agreement of two years = sum over settings of the product of their deviations from the mean of the settings, divided by 6. Mean over pairs 1 to 5, 6 to 10, 11 to 20, over 20 years apart, by the years of a unit, after and **before costs**, with the 90% band from random signs of calendar years common to all units.
   The reading is only "the settings differ lastingly" or not; costs or a rising market can cause it (long look-backs are long more often), so the share of time long is shown for each TS setting. 
4. How often the choice changes, its turnover beside that of the average, everything at double cost, D by unit, D by period (to 1962, 1963 to 1992, 1993 to 2021; volatility one within the period, so the periods do not add up exactly to D), the realised volatility of both books.
5. RS units as **long-only** books (top third minus T-bill): D and the smoothing. The settings move much more together there.
6. Fixed 12 months minus average, TS units only, in the months of D outside 1985 to 2009, the sample of Moskowitz, Ooi and Pedersen 2012 (read by the desk, `docs/research/restart/notes/L1_literature.md`). For RS it is left out: the study that made 12 months known could not be opened.
7. Money: D in points a year at a volatility of 10%, and the largest loss of the choice and of the average, all units together at equal risk.

No best setting is named, and no single futures book is shown except as one line of the unit table.

## 6. Order of work

1. Code, look-ahead probe (prices after a day changed: weights up to that day must not move), small cases counted by hand. 2. The final path on made-up data, from the series to the finished report: no spread; constant spread 0.20; new ranking every ten years 0.30; random prices through the book construction, with and without cost and drift; rules that earn nothing or lose;
each path of section 4 is walked once, also the one in which nothing is found. 3. The table of chances from the final code. 4. Skeptic, repair, commit, **freeze by the head**. 5. The run on real data, once. The code refuses it unless this file is frozen with its present content. 6. Skeptic on the result, second version from this text
and the config alone. Agreement needed: D and F within 0.01, their errors within 0.005, the same verdict. If they differ, the cause is found and named before anything is published.
**If the figures differ by more than that and the fault is in the code of the first version** (it does not do what this text says): the wrong result stays in the register, marked as wrong and with the cause; one corrected run is allowed, opened by the head with a dated amendment that names the changed lines; nothing else in this plan may change with it,
and the result page shows both figures. If the fault is in the second version, that one is corrected and the first result stands. If the text allows both readings, neither is a fault: both figures are published, and if their verdicts differ the verdict is "undecided". A second corrected run is not allowed.

**Counts.** One test with one primary measure (D) and one second question (F). Rows in the register: D and F with their five repetitions and K at both costs, and one for each block of section 5. The lead's looks before the plan: power on demeaned data, listed in `scripts/research/center/models/trials.csv`.
The first power figures of the round (idea card, 18 units) counted some futures markets twice through their mini and micro contracts and kept countries with hyperinflation; the figures here do not.
