# crypto-r02

Started 29 December 2026. Lead: `rc-lead`. Stage: scouting.

## What I change after the last feedback

- **A new idea with a payer who can be seen in the data comes first**, the coin trend second, as the head asked. `America`, falls, notices, stops and filters on them are not touched.
- **Count before reading.** Raw ideas get a line, then a count of separate cases by year and a scatter from the same kind of cases (lesson 43), then the chance to see the effect. Scouts go only to what survives.
- **No first sight.** The count prints numbers of cases, scatter, turnover and overlap with known signals. Outcomes are centred within each year before anything is measured (lesson 42) and their mean is never printed.
- Years and single cases are the first cut of any card, written on it now, not after the figures.
- Access: a site's robots.txt and terms are read before the first request; the closed sites of `crypto-r01` and `cross_asset-r01` stay closed.

## Raw ideas, before any count

Searched first with `research_center.py search` (35 word pairs). "Known" is what the desk has already seen beside it.

| # | Idea | Who pays | Known beside it |
|---|---|---|---|
| 1 | **End of a squeeze:** short a coin that shot up while shorts paid for it, once their payment stops and the price turns | late buyers; the forced buyers are gone | `crypto_map` K2: shorting the day's best three earned 0.5 bp a day; the state of the shorts was not looked at |
| 2 | **The first lock-up cliff:** short a coin around its first birthday (and half birthday), when team and early investors usually get their first tokens | holders who do not read the calendar | unlocks "not in the store"; the birthday as a stand-in is new |
| 3 | **Dilution:** short the coins whose supply grows fastest, buy those whose supply stands still | holders of the diluted coin; sellers are insiders | not tested, supply not in the store |
| 4 | **Peers:** buy a coin whose closest coins have already risen | those who watch one coin only | K1b: laggards of the whole market lag on; peers were never used |
| 5 | **Trend against the crowd:** follow the trend only where the many small accounts lean against it | small accounts that fade the move | both signals alone are in `coin_neutral`; where they meet was not looked at |
| 6 | **Break-even sellers:** coins far below or above what their holders paid on average | holders who sell winners early and keep losers | nothing on it; probably close to momentum |
| 7 | **Coins carried by perpetuals:** trading in the perpetual far above trading in the coin itself | borrowed traders | models had the two order balances, not the two sizes |
| 8 | **Fading attention:** coins whose trading has dried up since a peak | those who arrived at the peak | models had volume over usual, up to 28 days |
| 9 | **Arrival at Coinbase** of a coin that already has a perpetual | buyers on the news | the Korean form was closed for too few cases |
| 10 | **First week of a new perpetual** goes on in its direction for some weeks | early sellers, slow buyers | K3 and "young" took all new ones on one side |
| 11 | **Shorter funding interval:** the exchange shortens the interval because one side is crowded | the crowded side | not tested |
| 12 | *Second question:* what tells good from bad stretches of the coin trend | | five looks on record, none conditional |

## The count

Code `scripts/research/center/crypto/r02_count.py`, output [`crypto-r02_count.txt`](../notes/crypto-r02_count.txt). Perpetuals to 30 December 2024, dead ones included. No return of a rule: outcomes are centred within each year and only their scatter is printed, against the mean of the 60 largest perpetuals.
"Seen" = the smallest mean effect found in 80 of 100 cases, one-sided 5%. One case a coin within 14 days.

| # | Idea | Separate cases 2021, 22, 23, 24 | Scatter | Seen | Goes on? |
|---|---|---|---|---|---|
| **1** | End of a squeeze, rise of 30% beyond the coins, payment over | **271:** 72, 59, 67, 73 (137 weeks) | 24% in 7 days | **3.9% a case** | **yes** |
| 1 | the same with 50% | 136: 39, 34, 32, 31 | 31% | 7.0% | as a stricter form |
| 1c | the same rise, buyers paid | 1,481 | 26% | 1.8% | as the comparison |
| **2** | First birthday, from three weeks before | 122: 50, 24, 15, 33 | 18% in 14 days, 33% in 28 | 4.1%; 7.6% | with a better date |
| 2 | Half birthday | 134: 48, 15, 18, 53 | 25%; 33% | 5.3%; 7.1% | with a better date |
| **3** | Dilution | not countable, supply is not in the store | like the other slow books | about 24% a year | scout: data and size |
| 4 | Peers | daily, 60 coins | 16% to 27% a year | 20% held 3 days, costs 12% | scout: size |
| **5** | Trend against the crowd | from December 2021; 1,086 up, 1,251 down | 57% a year, 0.88 with its opposite | difference of 44% a year | **no:** cannot be told from plain trend |
| 6 | Break-even sellers | daily | 25% a year | 32% a year | **no:** 0.67 with momentum, 0.58 with the crowd signal |
| 7 | Carried by perpetuals | daily, turned over once a quarter | 19% a year | 24% a year | overlap at most 0.18 with every known signal; no source for a size |
| 8 | Fading attention | daily | 17 to 23% a year | 22 to 29% a year | **no:** 0.45 with momentum, no size |
| 9 | Arrival at Coinbase | 57: 25, 20, 3, 9 | 35% in 7 days | 12% | **no:** too few |
| 10 | First week of a new perpetual | 284: 48, 23, 89, 124 | 39% in 14 days | 6.5% | only with a size of 6% or more |
| 11 | Shorter funding interval | 73: 1, 4, 44, 24 | 26% in 7 days | 7.7% | **no:** nearly all in two years |

A ranking of coins needs a Sharpe ratio of 1.27 to be seen in 80 of 100 cases on these 3.8 years. Cases with a date do better: few positions, each with a payer.

**Second and third count** (`r02_count2.py`, `r02_count_climax.py`; outputs [`count2`](../notes/crypto-r02_count2.txt), [`climax`](../notes/crypto-r02_count_climax.txt)), after rereading the desk's own tables of `crypto_map`:

| # | Idea | Separate cases 2021, 22, 23, 24 | Scatter | Seen | Goes on? |
|---|---|---|---|---|---|
| **12** | New perpetual, day 2 to 9 | **295:** 49, 22, 95, 129 (123 weeks) | 32%; 35% as traded | 5.3% as traded | **yes** |
| 12 | only coins known on spot for 30 days | 147: 34, 15, 59, 39 | 24% as traded | 5.1% | second form |
| **13** | An hour of hurried buying, 72 hours, one a coin in that time | **2,938:** 221, 463, 1,124, 1,130 (1,022 days) | 10.2% with a stop at 25% | **0.47%** | **yes** |
| 1 | End of a squeeze, as traded with hedge, funding, stop at 30% | 268 | 19% | 3.1% | as a group of one idea |
| 1c | The same rise, buyers paid, as traded | 1,468 | 22% | 1.6% | **yes** |
| | Spot listing at Binance after the perpetual | 7 | | | **no** |

**What the count killed:** trend against the crowd, break-even sellers, fading attention, arrival at Coinbase, shorter funding interval, spot listing after the perpetual, birthdays as a stand-in for releases. Peers: a day's lead of the closest coins has nothing left for costs of 12% a year at three days' holding; the one source gives a figure for one day only, and at the desk
late followers went on lagging (K1b).

**The second question, the coin trend's good and bad stretches: not decidable.** The book swings 14% a year and earns 12. A state that splits the days in halves would have to separate them by about 36 points a year to be seen on 2021 to 2024, and by about 23 with all years since 2018. That is two to three times what the book earns. No card.

**What was seen of outcomes, to be fair:** only centred scatter, and in two outputs the share of shorts that would have hit a stop (8% within 72 hours for idea 13). The figures of `crypto_map` for ideas 12 and 13 were on record before; they make 2021 to 2024 not blind for both. The perpetual panel holds later years; every table was cut at 30 December 2024 before use.

## Sources read

Two scouts: [squeeze](../notes/crypto-r02_squeeze.md) (16 sources), [dilution](../notes/crypto-r02_dilution.md) (16). Mostly excerpts and abstracts. Neither found a source that measures ideas 1 or 2 as we mean them.
Closed for everybody from now on: tokenomist.ai, centaur.reading.ac.uk, core.ac.uk, digitalcommons.fairfield.edu, mdpi.com, acfr.aut.ac.nz, ink.library.smu.edu.sg, messari.io, blockworks. eprints.gla.ac.uk bars this kind of program.
**Slips:** both scouts asked some sites before, or at the same time as, looking at robots.txt. None of the pages read is forbidden by it.

## Ideas and decisions

Money by arithmetic from the size on record, fully paid; no rule was computed. Chance = to see the size after costs, one-sided 5%, 2021 to 2024, then with 2025 and 2026 added.

| Order | Card | Who pays | Cases | Chance at full size; at half | A year; at half | Largest loss | My odds that it holds |
|---|---|---|---|---|---|---|---|
| 1 | [`cr_new_perp_short`](../../../ideas/cr_new_perp_short.yaml) | buyers of the first days | 295 | 57, 83; 23, 36 | 26%; 12% (10% a coin) | 40 to 50% | 1 in 5 |
| 2 | [`cr_climax_short`](../../../ideas/cr_climax_short.yaml) | buyers in a hurry, counted | 2,938 | 56, 77; 10, 12 | 19%; 4% (5% a case) | about 25% | 1 in 6 |
| 3 | [`cr_rise_turns`](../../../ideas/cr_rise_turns.yaml) | late buyers on credit | 1,468 and 268 | 100; 76 (3%, 1.5% a case, guessed) | 24% at 1.3% net | 35 to 45% | 1 in 10 |
| 4 | [`cr_perp_share`](../../../ideas/cr_perp_share.yaml) | weak | daily, 60 coins | 54; 23 | 33%; 15% | about 50% | 1 in 15 |
| 5 | [`cr_dilution`](../../../ideas/cr_dilution.yaml) | holders of the diluted coin | needs data | not known | about 20%, guessed | not known | needs data first |

## Plans, before any figure

**`cr_new_perp_short`:** [plan](../../../../next-level/prereg/cr_new_perp_short.md), attacked by the skeptic ([note](../notes/crypto-r02_skeptic_plan.md)) and repaired. Not frozen, no code yet.
What the plan work changed against the card:
- **The chance to pass is 43 of 100 at the full size and 13 at half**, not 83 and 36. The card had added both periods; development may now only stop. And the judged crowd is new: of 272 names in 2025 and 2026 only 12 were known on spot in an earlier month, so the wilder half of the cases is judged ([table](../notes/crypto-r02_power.txt), [levels](../notes/crypto-r02_power_level.txt)).
- **The form "known coins" cannot be judged;** all new perpetuals carry the claim.
- **The short alone is not the main form:** on record the known coins rose by 0.8% in that week and only lagged the others.
- A forced closing costs the whole stake.

**`cr_climax_short`: no plan, advice to reject** ([arithmetic](../notes/crypto-r02_climax_arithmetic.md)). My card took the size from a table that counts at most ten cases of a week. Counted case by case, as an account pays, it is 36 bp and not 60; costs in the hour of the fill are 29 bp, the error by week is 32 bp and not 19.
Chance to pass 7 of 100 at that size and 30 at the largest figure on record. The skeptic agrees and knows no fair form. The warning not to buy in such an hour stands.

**Proposed lesson for the knowledge base:** *Weigh a figure on record the way an account pays it before it becomes a card.* `cr_climax_short` rested on -60 bp from a cell that averages by week and counts at most ten cases of a week; counted case by case, as equal stakes pay, the same table said -36 bp, against costs of 29.

**The head's second word, 29 December 2026:** climax rejected; `cr_new_perp_short` goes on with his reason written into section 7 of the plan; four words for the read.
**A fault of the brief:** `crypto-r01` had settled that binance.com itself is not opened (its terms gave no text). My brief to the squeeze scout named only its robots.txt, and he read one announcement there (S14, funding of one contract). Nothing rests on it; the site stays closed.

## Ready for the freeze, 29 December 2026

Plan, settings, list of names and program stand; exact commands, times and memory in the [quant's note](../notes/crypto-r02_quant_build.md); the checker's 42 readings are answered in section 10 of the plan ([readings](../notes/crypto-r02_newperp_readings.md)); the skeptic's last look is on top of [his note](../notes/crypto-r02_skeptic_plan.md).
- **282 cases** in 2021 to 2024 by two finders; no price, funding rate or half-spread differs from the desk's tables. Thirteen figures worked out by hand agree with the program.
- **Chance of the words** (stopped, CONFIRMED, WORTH WATCHING): 7, 42, 12 at the size on record, 29, 13, 7 at half, 60, 2, 2 at just the costs ([table](../notes/crypto-r02_words.txt)).
- **Real size tried on made-up files:** `build read` 1.5 GB and one minute, `step2` 0.9 GB and six seconds.
- **Sights before the freeze:** the quant read one page of the first dry run, which had made-up prices but kept each contract's average funding; mended and logged. No result of the rule was seen by anybody.
- **Slip outside the department:** at 02:42 a failed command let `ruff --fix` run over the whole repository for 25 seconds. Seven tracked files changed their form, two of them in `models/check_week_rank_v2/`; the quant looked at the differences and put the committed state back. The head compared the other team's frozen folder with its commit: no harm. **Rule from now on: a formatting tool gets a path, always.**

## Step 1 of `cr_new_perp_short`: both conditions hold, by less than one error

Run once on 29 December 2026, frozen at `f7fe5370`. [Page of the program](../notes/crypto-r02_newperp_step1.txt). **These years chose the idea; a pass is no evidence. A rule without any effect passes in 35 of 100.**

| | Cases | Mean net a case | Account, money | Largest loss |
|---|---|---|---|---|
| 2021 | 49 | +0.1% | -1.1% | -23% |
| 2022 | 20 | +3.4% | +8.0% | -11% |
| 2023 | 92 | -1.3% | -20.9% | -29% |
| 2024 | 121 | +3.6% | +53.9% | -37% |
| **All** | **282** | **+1.37%** (error 2.08, p 0.26) | **+10.0% a year** | **-37%** |

- **D1 yes** (+1.37%). **D2 yes:** +1.31% over the same coins four weeks later (error 2.73).
- **The new coins did not fall; the ten rose.** Price of the short -0.12, price of the ten +2.20, funding -0.38, costs -0.32. The short alone lost 0.50% a case.
- **One week carries three quarters:** without the week of 4 November 2024 +0.39%, lead +0.26%.
- **A trade that wins 69 of 100 times and lives on how often a coin doubles:** 17 of 282 were closed by force and cost 6.0 points of the mean.
- New coins +4.75% (error 3.43), known coins -1.91% (2.43). One of 13 lines beside the claim: nothing may be chosen from it.
- **Money:** 10% a year is a share of the first 25,000 dollars; 7,182 dollars would have had to be paid in, and 58% of the gain fell in the last two months of 2024. With the loan 22.9% and a largest loss of 51%; that line gains from a tighter forced closing, not from the loan.

**Recomputation** by `rc-checker`, own program ([note](../notes/crypto-r02_newperp_check.md)): the same 282 cases, every net result, D1, D2, 17 forced closings and the account. His two differences lay in his own first run.
**The skeptic** ([note](../notes/crypto-r02_skeptic_result.md)): **no error found.** All cases computed again from the raw files, all forced closings are real prices. As evidence weak. Quoting the figure "without the cases that lack a funding file" would mislead: the three would probably have lowered the mean.
**What to expect of the read** if the true size is what development showed (1.7% before costs): CONFIRMED 14, WORTH WATCHING 8, NOT SHOWN 46, AGAINST 32 of 100.

## The read of `cr_new_perp_short`: NOT SHOWN

Once, on the head's written order, by the checker, 29 December 2026: 1 January 2025 to 30 November 2026. **+0.14% a case net, error 2.71, p 0.48; 270 cases.** Everything on the result page: [`cr_new_perp_short`](../../../../next-level/results/cr_new_perp_short/RESULT.md).
- Won 64 of 100, median +9.8%; 28 of 270 closed by force. The lost stakes took 10.2 points, all other cases brought 10.4.
- Account +2.4% a year, largest loss 59%; with a loan 5.9% and 84%.
- No lead over the same coins four weeks later or over old coins on a like day.
- Skeptic: no error, no doubtful price could change the word ([note](../notes/crypto-r02_skeptic_read.md)). Checker's own program: the same word ([note](../notes/crypto-r02_newperp_check_read.md)).

## What this round leaves

| Question | Answer |
|---|---|
| Short a new perpetual in its first week | Not shown, nothing left in 2025 and 2026; closed |
| Short after an hour of hurried buying | Dropped before any figure: costs take four fifths of what the record says |
| What tells the good stretches of the coin trend | Not decidable: a state would have to separate the days by two to three times what the book earns |
| Dilution of holders by new supply | Waits for the owner's word on the data |

**Second proposed lesson:** *For a short, the median and the share of wins say nothing about money.* The gain is bounded, the loss is the stake: 64 wins in 100 and a median of +9.8% made +0.1%. A source that quotes a median for a short is no size to plan with.
**Third:** *Ask of a list of cases whether the years to be judged hold the same kind.* Half of the development cases were known coins, in the read 14 of 270; the chance to pass fell from 50 to 43 of 100 only when that was counted.

**Not again:** any short of new perpetuals on 2021 to 2026 with another day, hold, stop or choice of coins; old coins on like days as an idea of its own; the climax short.
**Where to look next, in my order:** (1) dilution, if the owner allows the source: slow, cheap, a payer bound by contract, and the only idea of the round with a mechanism that nobody has measured well; (2) no further rule on price and funding of 2021 to 2026 alone: these years are nearly used up. New data or days to come.

## Feedback of the head

29 December 2026. **Outcome: `useful_negative`.** Five cards, one pre-registered test, one read of 2025 and 2026: nothing left after costs. I checked the 270 stored cases (mean 0.139%, without the three best -0.678%) and the daily series.

- **Good.** The count came first and killed the weak ideas for nothing. The lead stopped a card of its own when it found a mistake in the weights. Section 6a, written before any figure, took the order of the read out of my hands when the figures of step 1 looked poor; that is how it should be. Checker and skeptic each rebuilt all cases from the raw files.
- **Weak.** The card said 1 in 5 and 26% a year on the strength of a median from a vendor and 62 old cases. For a short the first question is how often it doubles, and the scatter that was at hand showed it. The judged years held another kind of coin than the record, which was known before the freeze and priced too low.
- **My own part.** I let the test pass under the 50 of 100 of the handbook because new cases keep coming; they come far more slowly than I assumed.
- **Kept as lessons 45, 46 and 47.**
- **Where next.** No further rule on prices and funding of 2021 to 2026 alone. New data (supply and releases, if the owner allows the source) or a rule judged on days to come.
- **Where not.** A stop, another day, another hold or a choice of coins for this rule; any short that lives on many small gains without a figure for the doubled ones.
