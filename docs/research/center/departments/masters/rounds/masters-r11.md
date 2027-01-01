# masters-r11: which kinds of strategy have beaten their plain substitute with real money

Opened 1 January 2027 on the head's direction (charter, "Round 11"). Stage: `result_review`. **Result: no kind passes.** Everything above "Result" was written before any lead was seen. Prices end on 31 December 2021, cut in the loader.

## What I change after the last feedback

- A pass must open something. So the plan says beforehand what follows from each outcome, and the chance that 2022 to 2026 can judge a find stands beside it.
- Ask of every income whether it still flows: a kind that leads is asked first who pays today, before any plan is frozen.
- Rules of a site are read before its pages (robeco.com: robots.txt read first, the folder is open).

## What is known already

**In our memory.** Searches: `fund alpha`, `luck`, `launch`, `covered call`, `merger fund`, `thematic`, `smart beta`, `equal weight`, `min vol`, `buyback`. No entry asks the question. Nearest:
- `x_buy_write_funds`: two funds that sell calls trailed the index at equal risk by 2.8 and 3.8 points a year to 2021. **So one of the kinds is partly known.**
- `ma_cheap_winners_fund`: two funds on a written stock formula made what the S&P 500 made over 22 and 29 years.
- `models-r08`: the files of the funds (faults, splits, endings) are good enough; young special funds as shorts are not payable.

**In the literature** (same country, mostly the same funds):

| Source, how much read | Years | Result |
|---|---|---|
| Blitz and Vidojevic 2021, Journal of Alternative Investments, robeco.com, read to the results by kind | 2004-2017, 918 US share funds, 276 closed | All: -0.75 points a year at equal market risk. By name, against six factors: small -0.5, value -0.6, momentum -0.7, quality -0.8; low swing +1.9 from 2011, not beyond chance. Borrowed and inverse -6.0. Of 23 groups 19 below zero |
| Huang, Song, Xiang, The Smart Beta Mirage, search summary only | about 13 years before and 6 after listing | +2.8 points a year on paper before the listing, -0.4 after |
| Ben-David and others 2023, as quoted in `models-r08` | 2000-2019 | Special funds -5.9 points a year in their first five years |
| Huang, Nair, Schwarz 2026, Active ETFs as Attention Assets, university page, read in part | to 2023 | Funds run by managers trail even the usual managed funds; the good ones do not stay good |
| Crane and Crotty 2018, search summary only | | Index funds show as much "skill" as managers in such tests: **what the yardstick leaves out looks like skill** |

*For a lead:* only low swing, and that on 2011 to 2017. *What is new here:* 2018 to 2021, both halves of a life, a substitute one could have held, and about two dozen kinds nobody in these papers looked at.

## The plan (written before any lead, repaired after the skeptic)

**1. Universe.** All lines of the fund table listed by 31 December 2021: funds and notes, closed ones too (4,257). A fund counts from the week after it had trades on 15 of its last 21 sessions and 50,000 dollars a day on average; the middle fund gets there 31 days after launch. It leaves when fewer than 6 of its last 63 sessions had trades (*added after the run, as programmed:* and returns only by the entry test), or when it closes: last price less 0.5% (assumed). Why this rule: dead lines without one trade showed "gains" of 9,900% and back. Return with all pay-outs, weekly. 1,030 jumps of more than 10% that were gone the next day on a calm day are faults and mended, in both directions alike. Start: January 2004; before that there are hardly any.

**2. Kinds, by name alone.** `r11_kinds.py`: word rules in a fixed order, the most special word first; names of houses are not used. I saw words, counts and some 270 names, the skeptic 58, no price. 29 kinds are judged: those with three living funds for at least five years. Counted and not judged: plain funds (country, sector, size, bonds, currency, raw materials: they are the yardstick's side), **borrowed money and inverse** (a product that resets daily, not a strategy; its loss is known, and a three-fold fund in a long rise beats three times the index by the path alone), futures trend (4 years), new listings (1 year), high swing (1 year), volatility sold (error of 12 points a year, and too skewed for a coin), 147 lines that no word sorts.
*Weak point:* only the last name of a fund is known; a fund that changed its rule is sorted by the later one. About 14 of 100 names sit in the wrong kind (6 of 44 in the skeptic's sample); that blurs kinds and is left as it is.

**3. Yardstick, the same rule for all.** The mix of plain funds that moved most like the fund over its **past** 104 weeks (at least 26), renewed every 13 weeks. The fit looks at swings only; the average is taken out of both sides, so no lead enters. No weight below zero except the US market itself; the rest lies in T-bills or is borrowed at their rate. So a fund with half the market's risk is compared with half the market, and one with 1.3 times the risk with 1.3 times: borrowed risk is no lead. For its first 26 weeks the swings of these same weeks are fitted on the narrow menu, averages out: no lead enters, but it is a yardstick for judging and no mix one could have known then. **Here I depart from the order's "known beforehand":** the mix from the name alone was wrong by up to 7.8 points a year on made-up funds with half the market's risk.
Two menus, and **the worse of the two counts:**
- *narrow:* US large, US small, developed abroad, emerging, government bonds.
- *wide:* these and nine US sectors, real estate, long bonds, company bonds, high yield, inflation bonds, municipal and emerging bonds, gold, raw materials. This is the guard against "technology in disguise".
Four plain kinds (bonds, country, sector, size) run through the same machine as a control. What they lead by on average, if anything, is taken off every kind's lead over the same weeks; above 1.5 points nothing passes, the yardstick is faulty then. (The skeptic wanted 0.5; that alarm would sound by chance in 21 of 100 cases, and the deduction already does the work.)

**4. A kind** is the plain average, week by week, of the leads of all its living funds. It counts once. Its life begins with the third fund and is cut in two halves of equal length.

**5. What luck gives.** Every real lead loses its own average, then whole blocks of four weeks are turned over by a coin, the same coin for all funds (4,000 draws). Dates, scatter, lives and the links between funds stay; nobody has a lead.

| 29 kinds judged together, nobody with a lead | Middle draw | One draw in ten |
|---|---|---|
| Best kind, lead in units of its own error | 1.45 | 2.23 |
| Best kind, points a year | 2.1 | |
| Scatter of the kinds, in units of error | 0.87 | 1.06 |
| Link between first and second half (rank) | 0 | 0.27 |
| Some kind ahead by 2 points and by 1 in each half | 36 of 100 draws | |
| Some kind passes the whole rule of point 7 | **1 of 100 draws** | |

So "two points ahead, and in both halves" alone is what coin tossers show every third time. The line used is 2.5 and not 2.23, because real blocks are more skewed than a coin (skeptic: 2.4 to 2.5).

**6. The breaking question, one run.** Is the best kind beyond 2.5 errors? No: **stop.** Beside it, as description that decides nothing: is the scatter of kinds beyond 1.06, the link of the halves beyond 0.27, and what do the kinds lose?

**7. A kind passes** when, on the worse of both menus and after the deduction of point 3, it leads by 2.5 errors, by 2 points a year over its life, by 1 in each half, by 1 without its best four weeks, and by 1 on funds above a million dollars a day. The head's "2 points in both halves" is the harder reading: it would often drop a kind that truly leads by 3. At most two kinds go on, by size in errors. The program of this step (`r11_luck.py`, `verdict`) is written and tried on made-up kinds: planted leads of 4 points are found in 64 of 100 cases, of 3 in 39 (all 29 kinds, the badly measured ones too), a kind without a lead passes in 1 of 100 draws, also when everybody is flattered by a point.

**8. What follows from a pass, and nothing before it:** who pays and does he still pay; the same kind without the three funds that lead most; the fund held or the rule built at home; a frozen plan for 2022 to 2026 only if those years show half of the lead seen in at least 50 of 100 cases.

**Looks:** one run, one variant. Rows in `trials.csv`.

## The counts

1,969 funds in 29 kinds, 527 of them closed, 9,639 fund years. Full table: `notes/masters-r11_counts.txt`.

| | Error of a yearly lead | Smallest lead it can show (8 of 10) |
|---|---|---|
| Best measured (several factors, growth, currency carry, equal stakes, hedge fund copies, managers, mixes, low swing, high dividend, value, quality, momentum) | 0.8 to 1.0 | 2.6 to 3.4 |
| Middle kind | 1.1 | **3.6** |
| Trend filters, currency-protected, insiders and gurus, merger, buyback | 1.3 to 1.5 | 4.2 to 5.1 |
| Options sold, good conscience, themes, active bonds | 1.6 to 2.4 | 5.4 to 7.9 |
| High income, raw materials | 3.5 to 3.6 | 12 |

- **The middle kind passes in 13 of 100 cases when it truly leads by 2 points a year, in 44 at 3, in 80 at 4.** (Without the last two conditions of point 7, which cost a little more.)
- **Years 2022 to 2026 as judge:** a true lead of 2 points is beyond chance there in 28 of 100 cases, of 4 points in 68. By point 8 a kind must therefore show about 6 points for its years to be opened, or the head lowers that bar: A17 asks of the later years only a lead above zero and a good ratio, not proof.
- **If the truth is as the papers say** (average -0.75, kinds 1 point apart): some kind passes in 9 of 100 cases, and the truth of those that pass is 1.4 points, not what they show. If kinds are 1.5 points apart: 38 of 100, truth 2.2.
- The yardstick leaves little market in the leads, 0.03 or less for most kinds on the narrow menu. Trend filters keep -0.05 to -0.11, options sold up to -0.09: part of what they are.

## Advice before the gate

Take the one run. It costs seconds, touches no closed year, and answers a question no entry has. **But a yes is unlikely and could hardly be proven:** my odds that a kind passes are 1 in 10, that it also leads in 2022 to 2026 about 1 in 20.

## Ideas and decisions

`ma_fund_kinds`, proposed. One card only: further ones would name kinds, and no kind has been looked at.

## The skeptic on the plan

`notes/masters-r11_skeptic_plan.md`. Stands with limits; he saw no lead either. Eight faults. Mended: the kind "bought with a floor" was more than half currency-protected funds; the first half year had the wrong amount of market; US kinds are flattered by about half a point (deduction); line 2.5; volatility sold not judged; a pass must hold without its best four weeks and on well traded funds; scatter and link are description only; the last step is written and tried. Not taken over: his alarm at 0.5, see point 3. His attacks on look-ahead, pay-outs, halves, menus and block length failed. Nobody has checked my repairs; he has not seen the last program.

## The head's word before the run (1 January 2027, 11:50 German time, no lead seen)

1. **The one run: yes.** `r11_luck.py real APPROVED`, once, as committed.
2. **1 point in each half** instead of my 2: accepted. My reading passes luck less often only because it also drops kinds that truly lead by 3; the 2.5 errors do that work.
3. **Yardstick of the first 26 weeks** from the swings of these weeks: accepted, averages are out. It is a yardstick for judging; say so wherever a figure is quoted.
4. **2022 to 2026** open only as point 8 says. I do not lower the bar: for closed years the count decides. A kind that passes with less than that is "found, not judged" and goes to the owner in these words.
5. If none passes: closed. The table by kind is then the result, with the smallest lead each kind could have shown beside it, so that "nothing seen" is not read as "nothing there".

## Result (1 January 2027, one run as committed in 536bf7fc)

**No kind passes. The best one leads by 0.3 of its own error; 2.5 were needed. Stopped by point 6, no further cut.** Output: `notes/masters-r11_result.txt`.

Points a year over the plain mix with the same swings, closed funds to their last day, 2004 to 2021. The yardstick of a fund's first 26 weeks is fitted on the swings of these same weeks. Order: the worse of the two menus. The last column says how large a lead would have had to be to be seen in 8 of 10 cases: **"nothing seen" is not "nothing there".**

| Kind | Narrow menu | its halves | Wide menu | its halves | Error | Could be seen from |
|---|---|---|---|---|---|---|
| buyback | +0.5 | +0.8 / +0.2 | +1.1 | +0.8 / +1.5 | 1.5 | 5.1 |
| low swing | +0.1 | +1.8 / -1.6 | +0.5 | +1.4 / -0.4 | 1.0 | 3.2 |
| shares protected against the currency | +0.6 | +1.2 / -0.0 | -0.1 | +0.5 / -0.8 | 1.4 | 4.6 |
| equal stakes | +0.1 | +1.1 / -0.8 | -0.4 | -0.6 / -0.3 | 0.9 | 3.0 |
| value | -0.5 | +0.2 / -1.2 | -0.2 | -0.2 / -0.1 | 1.0 | 3.3 |
| followed insiders, gurus and spin-offs | -0.2 | +0.0 / -0.4 | -0.5 | -0.6 / -0.5 | 1.3 | 4.4 |
| growth | +0.7 | -0.2 / +1.5 | -0.6 | -1.5 / +0.4 | 0.8 | 2.8 |
| themes of technology | +1.1 | -2.8 / +4.9 | -0.8 | -3.4 / +1.8 | 1.8 | 6.0 |
| dividend growers | -1.0 | -1.2 / -0.9 | -0.8 | -1.3 / -0.2 | 1.1 | 3.6 |
| high dividend | -0.9 | +0.2 / -2.0 | -1.2 | -1.4 / -1.0 | 1.0 | 3.4 |
| quality and moat | +0.0 | -0.4 / +0.5 | -1.2 | -2.7 / +0.2 | 1.0 | 3.4 |
| weighted by size of business | -1.2 | -0.8 / -1.6 | -0.8 | -1.2 / -0.4 | 1.1 | 3.6 |
| momentum | +0.1 | -0.4 / +0.5 | -1.3 | -2.0 / -0.6 | 1.0 | 3.4 |
| currency carry and baskets | -0.6 | -1.2 / +0.0 | -1.4 | -2.5 / -0.3 | 0.9 | 2.9 |
| picked by a manager | +0.2 | +1.0 / -0.5 | -1.4 | -1.3 / -1.5 | 0.9 | 3.1 |
| merger | -1.7 | -2.9 / -0.4 | -1.4 | -3.5 / +0.7 | 1.3 | 4.4 |
| fixed mixes and equal risk | -1.7 | -1.4 / -2.0 | -1.4 | -1.8 / -1.0 | 0.9 | 3.2 |
| several factors at once, scored by computer | -1.0 | -1.3 / -0.7 | -1.8 | -3.0 / -0.6 | 0.8 | 2.6 |
| bonds picked by a rule or a manager | -2.2 | -3.6 / -0.7 | +0.1 | -0.1 / +0.3 | 2.0 | 6.7 |
| raw material futures, smarter roll | -2.6 | -4.1 / -1.1 | -1.1 | -1.2 / -0.9 | 3.6 | 12.0 |
| bought with a floor | -2.2 | -3.1 / -1.3 | -2.8 | -4.5 / -1.2 | 1.2 | 4.2 |
| trend filter and rotation | -1.6 | -1.4 / -1.8 | -2.9 | -3.3 / -2.4 | 1.3 | 4.2 |
| both sides of shares | -1.9 | -0.5 / -3.2 | -3.1 | -3.4 / -2.8 | 1.0 | 3.5 |
| good conscience | -1.2 | -3.6 / +1.2 | -3.2 | -7.0 / +0.6 | 1.7 | 5.6 |
| hedge fund copies and mixes of alternatives | -2.7 | -2.0 / -3.5 | -3.2 | -2.5 / -3.9 | 0.9 | 3.1 |
| options sold for income | -2.1 | -1.6 / -2.6 | -3.4 | -3.8 / -3.0 | 1.6 | 5.4 |
| themes of nature and new energy | -3.2 | -7.7 / +1.2 | -4.8 | -11.3 / +1.6 | 2.4 | 7.9 |
| themes of people and habits | -3.4 | -3.1 / -3.8 | -5.2 | -6.6 / -3.9 | 2.4 | 7.9 |
| high income outside shares | -6.0 | -3.0 / -9.1 | -3.8 | -2.6 / -5.0 | 3.5 | 11.8 |
| *Control: average of four plain kinds* | -0.3 | | -0.6 | | | |

**What it says**
- **On average the special funds trailed:** the 29 kinds by 1.2 points a year on the narrow menu and 1.6 on the wide one, the plain kinds by 0.3 and 0.6. Nine kinds were ahead on the narrow menu, three on the wide one, one (buyback, 8 funds, 8 years) in both halves on both, by less than its error.
- **No kind stands out from the others by more than luck** (description, decides nothing): scatter 1.04 where luck reaches 1.06 in one draw of ten; rank link of the halves 0.14, line 0.27.
- **A lead of 2 points is not only unseen but unlikely for 25 of 29 kinds** (worse menu, plus 1.645 errors, one kind at a time). It stays open for buyback, currency-protected shares, technology themes and raw material futures.
- **Technology in disguise is real:** themes of technology +1.1 on the narrow menu, -0.8 once sector funds are allowed; the same for growth, momentum, quality and managers.
- Money and largest loss are not given: this compares kinds with their substitutes and is no rule one could hold.

**Against the papers**

| On record | Here |
|---|---|
| All US share funds -0.75 a year, 2004 to 2017 (Blitz, Vidojevic) | same sign, same size or a little worse, now to 2021 and with all kinds |
| Low swing +1.9 from 2011 to 2017, the only hope | +1.8 and +1.4 in the first half of its life (from 2011), -1.6 and -0.4 in the second: **gone** |
| Small, value, momentum, quality -0.5 to -0.8 | value -0.5 and -0.2, momentum +0.1 and -1.3, quality 0.0 and -1.2: no contradiction |
| Two funds that sell calls -2.8 and -3.8 (`x_buy_write_funds`) | the whole kind -2.1 and -3.4 |
| Special funds -5.9 in their first five years (Ben-David) | not asked by age; themes of nature and of habits -3.2 to -5.2, technology far less |

## The recomputation

`rc-checker`, own code from a written specification, three kinds without knowing our figures (`notes/masters-r11_recheck.md`, `recheck_r11_kinds.py`). **Low swing and hedge fund copies agreed at once** (within 0.1 over the whole life, 0.25 in halves). **Momentum did not:** he had +1.0 and -0.4 a year, we +0.1 and -1.3. Cause: our specification did not say when a fund that had stopped trading may return. He let one thin fund back at once, the program asks for the entry test again. With that and two smaller readings his figures are ours to 0.02. No reading passes.
*What this shows:* **one thin fund can move a kind by nearly a point a year.** The verdict does not hang on it (the best kind is at 0.3 errors; counting only funds above a million dollars a day, two kinds are above zero on the worse menu: currency-protected shares by 2.2 points, error not computed, which trail by 0.1 with all funds, and quality by 0.01), but single rows of the table should not be quoted to the decimal. The other 26 kinds were not recounted, and the skeptic has not seen the result, because nothing passed.

## What the next round should do

- Nothing more with these funds. Another cut would be picking from a table that is now known.
- For every later card: that a kind of strategy exists as a fund is no argument for it; the prior is about a point a year behind the plain mix. An idea needs a named payer, not a famous family.

## Feedback of the head

**Closed on 1 January 2027: no kind passes, and it is not close.** The best of 29 kinds stands at 0.3 of its error where 2.5 were asked.

- **Good:** the luck of the whole table worked out before the table (my own first wording would have let luck through in 36 of 100 draws); the wide menu, which shows technology in disguise; "nothing seen" kept apart from "nothing there" in every row; the blind recount that disagreed, and was run to its cause.
- **Weak:** a rule the program had and the page had not (when a fund may return) moved one kind by nearly a point. What the checker gets must be drawn from the program, not from memory.
- **What it is worth:** a fact for every later card. Strategies sold as funds trailed their plain substitute by one to two points a year; our own paper results for momentum, low swing, trend filters or quality have to explain why they should do better than those who ran them with money.
- **What it does not say:** that a small investor cannot do what a fund cannot. Funds are large, pay fees and may not hold 25 small coins or a week-long short. Ideas that live on being small are not judged by this table.
- **Where next:** not with these funds. 2022 to 2026 stays unread for this question.
