# cross_asset-r09: where does merit last?

Opened 1 January 2027. Lead: `rc-lead`. Stage: `result_review`, map DEAD. **Everything down to "Results" was written before any merit was seen.** A map that tells the other departments where to dig, no strategy.
No rule from it becomes a card by its own height. US shares, funds, futures from 2022 and coins from 2025 stay closed; the program loads nothing after 2021.

## What I change after the last feedback

- **The chance to see is worked out before the look, for the map as a whole,** not only for one mean (round 8 did it for the mean). It changed the plan twice, see "Made-up worlds".
- **What cannot be claimed stands on the page beforehand,** with the figure at which the map is dead.
- **No new event, no new rule.** The rules are old and published; only the question about them is new here.

## What the memory and the literature say

Searched: persistence, factor momentum, decay, after publication, x_factor, ranking, merit, past winners, half-life, last year, forget.

| Nearest | What it asked | What is new here |
|---|---|---|
| forum, method 3 | the same question on saved tables: coins 0.3 from year to year, cells of US shares about 0 | long files, one list of rules on nine grounds, distances, a control, an error |
| `ml_setting_persistence` | does choosing one of seven look-backs beat holding all (no) | unlike rules, not neighbours of one rule |
| `ff_f1`, `ff_f2`, `ff_f3a/b` (dropped) | does a book pay that follows the factors of last month or year, 13 themes, 22 countries | no book; which ground, how long, and is it a level or something that moves |
| `x_factor_theme_quality`, `x_factor_themes_other` | is a theme still paid after publication | not the height of a theme but whether the order of rules stays |
| `x_rebuilt_books` | rank link 0.13 between two periods over 32 books | by ground |

**What is published** (search summaries and abstracts, not read in full):
- [Gupta and Kelly 2019](https://www.aqr.com/Insights/Research/Working-Paper/Factor-Momentum-Everywhere) (they sell factor funds): 65 share factors "can be reliably timed" by their own recent past, in the US and abroad; [a review](https://alphaarchitect.com/2019/06/is-factor-momentum-really-everywhere/) names 59 of 65 with a positive link from month to month. So for shares some link is to be expected.
- [Ilmanen and others 2021](https://www.aqr.com/insights/research/journal-article/how-do-factor-premia-vary-over-time-a-century-of-evidence): four factors in six kinds of assets over a century: premia vary, 30% smaller out of sample, timing them earns little that would survive costs.
- [Jacobs and Müller 2020](https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:1:p:213-230): 241 anomalies, 39 markets: a reliable decline after publication only in the US.

What they leave open: the same list of simple rules put to shares, industries, countries, currencies, goods and coins with one measure, after cost, and split into "always so" and "moves".

## Plan (one look)

**Grounds and years.** All 1991 to 2021; first half to 2005, second from 2006.

| Ground | Source | Members |
|---|---|---|
| shares US, Japan, Europe (4 countries), Canada and Australia, Asia (Hong Kong, Korea, Taiwan, India, Malaysia, Singapore, Thailand) | `ext/jkp`, published monthly returns, best less worst third | countries with 100 companies or more since the early 1990s; a ground is the mean of its countries |
| industries US | `ext/french`, 49 industries, own build | 49 |
| country markets | `ext/jkp` market returns, own build | 21 |
| currencies | `ext/fx_rates` with the gap of policy rates (`ext/bis_policy_rates`), own build; pegs out (swing under 3% a year) | 16, the Danish crown standing for the mark to 1998 |
| goods futures | `ext/futures_proxies`, own build; measured only, the owner has closed trend and carry there | 28 |
| *beside:* funds US with the closed ones | `ext/sharadar`, from USD 5 million a day, no leveraged ones; from 2006 on, so not in the judgement | up to some hundreds |
| *beside:* coins | saved cells of `crypto_map` by year, 2021 to 2024, before costs; other rules | |

**Rules: 23, all from prices alone, one setting each, sign as published, the same list everywhere** (names of `ext/jkp`, in `config/research/ca_merit_map.yaml`), in six families that count once each:
strength (5), last month's losers (1), long losers (3), calm (7: low swing, low beta, small largest days), lopsided returns (4), same month of earlier years (3). *Beside, shares only:* the 13 published themes with accounts, before cost.
Not in it: carry, trend against cash, value by accounts: they cannot be built on each ground.

**Own build:** prices to the last but one session of the month; best third held, worst third sold at the close of the last session; held a month; members by the inverse of their swing; at least nine members. The published share returns know and fill at the same close (no lag): an upper bound, above all for last month's losers.

**Merit of a rule in a year:** its monthly return less the part that comes from the ground's own market (slope from the 36 months before), in units of its own swing (same 36 months), added up to a yearly Sharpe ratio. Uses no month after that year. At least 10 months.
**After cost:** what is really traded times today's cost for the whole past (basis points a side: US shares 10, Japan, Europe, Canada and Australia 15, Asia 30, industries 5, countries 8, currencies 2, goods 5, funds 5) and a yearly bill for loan fees and rolls (shares, goods, funds 1 point; industries, countries 0.5).
For shares the trading of each rule was counted on 3,158 US shares a month, July 2016 to 2021, memberships only ([figures](../notes/cross_asset-r09_turnover.csv)), and charged to all countries. Assumptions, not measurements: the cost of shares outside the US, and that thirds there turn over as in the US.

**The link:** order of the rules in one year against the order in a later one, families counting once (0 = no relation, 1 = same order). Headline: mean over distances of one to five years. Each distance to fifteen years is shown.

**Errors and controls**

| Question | How |
|---|---|
| Does anything last? | each year's whole table keeps or changes its sign by lot, 2,000 times; "yes" at 1 in 100 or less (ten grounds are asked) |
| Is it a level that never changes, or does it move? | years in random order, 2,000 times: a level survives that, a fading merit does not; "it fades" when the link at one and two years beats 95 in 100 of them. Only then is a half-life given |
| Error of a link | draws of blocks of five years **and** of families |
| Do grounds differ? | the same draws for all nine, so that shared years do not count nine times |
| Is it only the family (the trap)? | the same with the mean of the family in that year taken off |
| Can it be collected? | the third of the rules with the best five years behind it, after cost: how did it do in the next year, by itself and against all rules? "Yes" when both are above zero by two errors. Beside it: all rules with a past above zero |

**Dead if** (a) the grounds differ by less than chance explains (more than 10 in 100), or (b) the order of the nine grounds in the first half does not foretell the second (rank link under 0.5). Then no direction is drawn from the *order* of the grounds; the line for each ground still stands as a description.

**What the head gets:** a line for each ground; and two directions only if the map lives, for grounds where something lasts *and* can be collected, highest first. If it lives but nothing can be collected, I say so and name none.

## Made-up worlds (no price read)

[Figures](../notes/cross_asset-r09_worlds.txt), `r09_worlds.py`. Merit with a yearly noise of one; the true merits of the rules are spread by "size" (0.4 = true Sharpe ratios mostly between -0.4 and 0.4).

| One ground, 31 years (one country / four) | Link | "Something lasts" said in 100 | "It fades" said in 100 |
|---|---|---|---|
| (a) nothing lasts | 0.00 | 0 / 2 | 5 / 5 |
| (b) level only, size 0.25 | 0.05 | 28 / 56 | 8 / 5 |
| (b) level only, size 0.4 | 0.12 | 78 / 92 | 8 / 4 |
| (b) level only, size 0.6 | 0.24 | 98 / 100 | 8 / 4 |
| (c) half gone after two years, size 0.4 | 0.05 | 30 / 50 | 40 / 68 |
| (c) half gone after two years, size 0.6 | 0.10 | 62 / 86 | 80 / 98 |

| The map | Alive in 100 |
|---|---|
| nothing lasts anywhere | 0 |
| all grounds alike, level 0.4 / moving 0.4 | 2 / 0 |
| five grounds 0.6, four nothing: level / moving | 99 / 32 |
| five grounds 0.6, four 0.25: level / moving | 86 / 9 |
| two grounds 0.9, seven 0.25: level / moving | 72 / 32 |

- **It sees** lasting levels, and grounds that differ in them. A link of 0.12 looks small and is much: it means true Sharpe ratios spread by 0.4.
- **It does not see** small merit that moves, nor a map of grounds that differ only in moving merit: there a "dead" says little (it lives in 9 to 32 of 100 cases).
- **"Can be collected"** is said falsely in 2 to 3 of 100 cases and found in 20 to 76 of 100 at size 0.4, by cost and number of countries.
- **Changed by the trial:** with an error from years alone, nine grounds of the same kind "differed" in 81 of 100 worlds, because every ground draws its own luck for six families. Now families are drawn too. The bar for "differ" went from 5 to 10 in 100, since 5 found too little and 10 is wrong in 2 to 3 of 100.

## Known before the look

- **The list is a list of winners.** Every rule was published because it earned, mostly on US shares to 2002, some to 2016. US shares before that flatter "it lasts". Hence the halves, the family taken off, and the other grounds.
- Six families are few. The map speaks of these rules; that it holds for a new kind of rule is a hope, not a result.
- Shares of five grounds are cousins, and industries are US shares again.
- The 13 themes in 22 countries and US industries to 2021 have been read on this desk (`ff_f2`, `ind_trend`); nothing here is blind. Funds from 2006 to 2021 with the closed ones are read for these 23 rules by this look.
- Today's cost on the past is a statement about today, not about 1995.

## Counted and tried so far

- Which rules can be judged where: 18 or more of 23 in 1991 for nearly all grounds (Korea 14, Thailand 10, India from 1992), all 23 from 2006 (`r09_map.py count`, no merit printed).
- The whole program ran once on noise in the cells that exist (`r09_map.py dry`): grounds differ 91 in 100, halves -0.33, dead as it should be.
- 14 tests on made-up data (`test_r09_merit.py`): a planted merit is found and an absent one is not; level and moving merit told apart with the half-life back; a level of the family vanishes when the family is taken off; twins of a rule change nothing; weights see nothing after the last but one session; a year's merit does not change when later years do; a book checked by hand.
- Two attempts at counting the trading were stopped or shortened for memory (9 GB), no figure came of them.

## Results

Run once on commit `02adc95b`, 1 January 2027. [All figures](../notes/cross_asset-r09_result.json), [US shares since 2006](../notes/cross_asset-r09_us_since_2006.json).

**The map is dead by both rules fixed beforehand, so it gives no direction.** The grounds differ by no more than chance explains (26 in 100, at most 10 allowed), and the order of the first half does not foretell the second (rank link 0.30, 0.5 needed).
**What that does not say:** where grounds differ only in merit that moves, a map like this one lives in 9 to 32 of 100 cases, and if the links seen here were exactly true it would live in 36 of 100 (skeptic). "Dead" means that we could not tell the grounds apart, not that they are alike and not that nothing lasts.

**How to read a link** (made-up worlds): if merit is a level that stays, a link of 0.05 means true yearly Sharpe ratios spread by about 0.25 between the rules, 0.12 by 0.4, 0.24 by 0.6, 0.40 by 0.9. If merit halves in two years, 0.05 means 0.4, 0.10 means 0.6, 0.16 means 0.9.
So 0.12 is not nothing. Nor is it a gift: the order of one year explains between one and two hundredths of the order of a later one.

### Ground by ground, 1991 to 2021

| Ground | Does a good past mean anything? Link, error; chance if nothing lasts | True spread if a level | Level or moving? | Best third by the past, next year, after the plan's cost (Sharpe ratio, error); against all rules |
|---|---|---|---|---|
| US shares | not shown: 0.07 (0.05); 2.2 in 100 | 0.3 | cannot be said | 0.37 (0.13); +0.44: above zero |
| Japan | no sign: 0.01 (0.04); 39 | under 0.1 | nothing to split | -0.23 (0.11); +0.03: no |
| Europe | **yes: 0.13 (0.04); under 0.1** | 0.4 | mostly a level (0.09 after 6 to 15 years), with something extra that is gone in about a year | 0.21 (0.09); +0.39: above zero |
| Canada, Australia | **yes: 0.07 (0.04); 0.4** | 0.3 | a level, no sign of fading | 0.27 (0.13); +0.41: above zero, barely |
| Asia | **yes: 0.07 (0.03); under 0.1** | 0.3 | a level, no sign of fading | -0.06 (0.06); +0.47: no, the cost eats it |
| US industries | **yes: 0.14 (0.06); under 0.1** | 0.4 | a level, no sign of fading | 0.27 (0.10); +0.33: above zero |
| Countries | not shown: 0.04 (0.04); 11 | 0.2 | cannot be said | -0.14 (0.17); +0.18: no |
| Currencies | not shown: 0.05 (0.04); 5 | 0.25 | cannot be said | 0.15 (0.11); +0.11: no |
| Goods futures | no sign: 0.01 (0.04); 34 (repaired: 0.02) | under 0.15 | nothing to split | -0.03 (0.09); +0.12: no |
| *beside:* US funds, from 2006 | yes: 0.15 (0.08); 0.5 | 0.45 | cannot be said, too few years | 0.08 (0.27); +0.33: no |

**"Above zero" is not "can be collected".** The plan's rule for "yes" is met on four grounds, but it does not hold as a statement about money (skeptic):
- **My plan left a bill out.** It charged one point a year for the short side. The handbook (section 4, point 6) also asks for the interest a small account does not get on short sales, about two points. With them US shares are at 0.13, Europe 0.01, Canada and Australia 0.06, none two errors above zero. At double cost industries fall to 0.12.
- **The past was not needed.** On the three share grounds the eight rules that trade least earned as much without any look at the past (0.36, 0.22, 0.38).
- What the best third holds is mostly strength and calm, and 77 to 83 of 100 rules stay from year to year.
- The error stated comes from years alone. With the families drawn too it is 0.20 to 0.27, and no ground is two errors above zero.
- **So: nowhere is it shown that following the best past can be collected.**

**The trap.** With the family's mean of the year taken off, 0.08 (0.03) is left in Europe and 0.10 (0.05) on US shares; 0.07 (0.06) on industries, 0.03 (0.02) in Asia, 0.01 in Canada and Australia, where only families differ. After cost the links are higher (US 0.15, Asia 0.20) because the bill is the same every year. That is the trap itself, not skill.
Without last month's losers, a rule that nearly always loses there, industries fall from 0.14 to 0.08 and Asia from 0.07 to 0.04 (skeptic).

**Longer files:** US shares 1931 to 2021 0.07 (0.04), industries 0.17 (0.08), both beyond chance. The next year is linked at 0.19 and 0.25, the years 6 to 15 at 0.06 and 0.18: a small part is gone after one year, the rest is a level. For US shares these years include those in which the rules were found.
**Themes with accounts,** before cost: links 0.05 (Japan) to 0.12 (Europe), the same picture.
**Coins,** saved cells 2021 to 2024, before cost: 0.61 at one, two and three years. **Not to be set beside the others:** other rules, another unit, and with four years no chance under 12 in 100 is possible; it came out at 12.

### US shares since 2006 alone (asked by the head before the look)

| | 23 price rules | 13 themes with accounts, before cost |
|---|---|---|
| Does a good past mean anything? | not shown: 0.11 (error 0.09), 1.8 in 100, bar 1 in 100. Leaving out one year moves it between 0.8 and 8.6 | not shown: 0.09 (0.08), 4.6 in 100 |
| True spread if a level | 0.4 | 0.35 |
| Level or moving? | cannot be said (near 0.09, far 0.12) | cannot be said (0.13, 0.10) |
| Best third by the past, next year | 0.38 (error 0.22) after the plan's cost: 1.7 errors, before the interest on the short side. Not shown | 0.56 (0.14) before cost; all themes 0.36 |

**Sixteen years cannot decide it:** a lasting spread of 0.4 would be seen in 49 of 100 cases, one that halves in two years in 11 ([worlds](../notes/cross_asset-r09_worlds_16_years.txt)). The owner's doubt is neither confirmed nor refuted. It is also the second half of the map's own figure, no second witness.

## The skeptic

[Note](../notes/cross_asset-r09_skeptic.md), about 325 figures cut after the look, none may become a rule. **"Stands with these limits."**
- *Does the list of published winners alone make the map?* **Not the link:** it stays after the years the authors used (Europe 0.11, industries 0.12, Canada and Australia 0.07, Asia 0.06; US shares 0.05, chance 11 in 100). **The height of merit, yes in part:** US shares 0.78 a year inside the authors' years, 0.35 after; industries 0.61 and 0.09.
- The link measures how far rules lie apart, not whether merit lasts. Where nearly all rules earned, as on US shares, it is low for that reason: with the families' signs drawn by lot it is 0.19 there instead of 0.07.
- The order of the grounds hangs on the measure. Nobody may say "merit lasts longest on X".

## The recomputation

[Note](../notes/cross_asset-r09_checker.md), own code, two grounds drawn by lot, before the lead's figures were opened.
- **Europe agrees:** link 0.126 against 0.127, after cost 0.189 against 0.190, all cells of merit at 1.000.
- **Goods futures do not agree cell by cell (0.90): a fault of mine.** `r09_build.goods` drops weekend rows and days with fewer than five markets, and the returns of those days are lost instead of being carried to the next session: 5,041 market-days, 2.3%. Repaired, the link is 0.02 instead of 0.01, still nothing.
  Counted afterwards, no merit computed: countries lose 774 of 181,610 member-days in the same way (0.4%, one country 5.6%), currencies 3. Countries were not repaired.
- With the checker's goods in place of mine the halves' link is 0.22 instead of 0.30 and the grounds lie no further apart: still dead. The program was not mended or run again; the one look stands as it was made.
- No look ahead in signals or merit.

## What the next round should do

- **No direction comes from this map,** by its own rule, and I name none in its place.
- What a department may take from it: a good record of earlier years is weak evidence on every ground asked. Where it does carry over, it is mostly a level (a known premium, or a rule that always loses), not something a faster learner would catch: in 1991 to 2021 only Europe showed fading.
- Not again: the same map with other measures or rules on these years. It would need grounds with many more unlike rules (six families were too few), not more years.
- If the build is used again: repair the lost returns first, with a test that a member's growth over all rows is kept.

## Feedback of the head

**Verdict (1 January 2027): no map, closed.** Opened by me: chance of the spread 0.26 (0.10 allowed), halves 0.30 (0.5 needed). The forum's claim "merit lasts in coins and hardly in US shares" is not carried by long files either way, and the forum's decision is corrected there.
**Good:** made-up worlds changed the plan before the look, not after; the sentence on what "dead" does not say stood on the page beforehand; the lead found the missing interest on short sales in their own plan and let it take the money away again. **Weak:** 325 cuts by the skeptic after a dead map were more than the question needed.
**On the fault:** `r09_build.py` is not mended now; the head of the file says what is wrong. Repair it with the test you name before anybody builds on it. The look is not repeated.
**What I take from it for all departments:** a good record of earlier years is weak evidence everywhere we asked. That fits what the low bids taught on the same night. So the weight moves from finding a better past to buying cheap evidence from days to come.


