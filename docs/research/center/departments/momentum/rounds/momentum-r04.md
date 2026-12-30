# Round momentum-r04

30 December 2026. Stage: `testing` finished, handed in for `result_review`. The gate stayed closed. Direction of the head: strength that must be bought. Funds that promise L times one share's daily move must trade L x (L - 1) x size x move in that share before the close.
Years, by order of the head: design on days to 31 December 2024; 2025 and 2026 unread (only the number and names of funds are counted).

## What I change after the last feedback

- **The doubt of round 3 comes first:** the list of funds, the size of the funds and the volume at the close are each checked against a second source before anything rests on them.
- **Programs print statistics only.** No price table, no history of a security, no list of days with names and moves. Names of the shares the funds stand on are public and may stand here.
- **The effect must be large on the days that count.** The chance to see it is worked out for the contrast that would be tested, on separate days, at a true Sharpe ratio near what `models-r05` asks for.
- **A weak point goes before the word,** not after it.

## Searched

`leveraged`; `single-stock`; `closing auction`; `last half hour`; `rebalancing close`; `overshoot`; `gamma`; `swap dealers`. Nearest: `IN08`, `IN09`, `idea_w2_11`, `x_intraday_momentum_us`, `ca_forced_leverage_payback`, `N09` (untested: closing cross far from the last price), `ef_gap_auction`.

## Sources read

[Literature](../notes/momentum-r04_literature.md), [sizes of the funds](../notes/momentum-r04_sizes.md), [count](../notes/momentum-r04_count.md). Most papers in part only; Cheng and Madhavan, Bai and others, and Shum and others were not opened and are known through Lenkey's survey.
sec.gov, direxion.com and alphaarchitect.com refused and were left; GraniteShares, REX and Tradr ban programs. The SEC's own paper on single-share funds is therefore unread.

- **The push into the close is measured for index funds:** 44 bp for an order as large as the last half hour (Barbon and others, 2012 to 2019). For US single shares from their own funds nobody was found who measured it.
- **Against it:** the buyers of the funds cancel about half (Ivanov and Lenkey); earlier known orders move the price less (Brogger, through Lenkey); in Korea those ahead had done it by the opening (Zhao); our own IN09 made 4 bp before costs in 2016 to 2021, less in the later half, when the funds were larger.
- **The next day:** given back in index funds to 2019, not in US single shares (Zhao, t under 0.4).

## What the count says

1. The orders are real and large: over 10% of the last half hour on 188 days, all in 2024. They sit in COIN, TSLA, NVDA, MSTR.
2. The effect to expect is small beside them: about 4 bp before costs, against a cost of 2 to 4 and an error of 4.0.
3. The opposite trade and the late-forming order cannot be decided. So the condition that should tell "goes on" from "is given back" has no sample.
4. Two faults found on the way: today's fund names give the wrong multiple in 257 of 910 fund-months, and `net_flow` in the N-PORT file has the wrong sign for redemptions in 18% of its rows. **HO11 of the strategy search (stocks sold by funds with outflows) was built on that column.**

## Ideas and decisions

| Card | My order | Chance to see it, design days | My advice | Decision of the head |
|---|---|---|---|---|
| `mo_semis_close` | first in time | 97 in 100 at the source's size, 54 at half | run as the gate, open years | approved as the gate |
| `mo_forced_close` | first in worth | 26 at 4 bp, 64 at 8 | only if the gate opens | approved only behind the gate |
| `mo_late_order` | third | under 10 | reject | rejected |
| `mo_forced_close_payback` | last | under 10 | reject | rejected |

**High return? No, by my own expectation.** At 1 bp net the 491 cases of 2024 bring about 490 dollars a year on stakes of 10,000, at 5 bp about 2,450, with up to five stakes in use at once. Only the wider list of 2025 and 2026 could make more of it.

## Plan of the gate `mo_semis_close` (second version, after the skeptic; no figure in the direction of a signal seen)

Settings: `config/research/mo_semis_close.yaml`. Count, scatter and odds: [`gate_raw`](../notes/momentum-r04_gate_raw.txt), programs `r04_gate_count.py`, `r04_gate_rule.py`. The plan of `mo_forced_close` is not written; it gets its own attack if the gate opens.

**Claim.** On days when semiconductors have moved over 2% by 15:40, the order of SOXL and SOXS pushes their member shares further into the close: more than other shares with the same move, and more when the funds are larger.

| | Fixed |
|---|---|
| Days | 2 January 2020 to 2021, no early closes, SOXX over 2% from its last close to 15:40: **148 days** (82 and 66), 37 of them from 20 February to 30 April 2020 |
| Shares | SOXL's own share lines in the last report **filed** before the day (first one filed 26 December 2019), with minute bars: 33 of 39, 28 a day |
| Order | (6 x SOXL + 12 x SOXS) x weight x SOXX's move, size and weight from that report; size carried by the fund's price, weights as reported; against the share's median dollars of 15:30 to 16:00 in the 20 days before. Median 22%, mean 26%; 15% in 2020, 33% in 2021. With the closing auction added to the half hour about 9% |
| Trade | direction of SOXX's move; in at the open of the 15:41 bar, out at the official close (the closing auction of the home exchange) |
| **Main figure** | members, equal weights, less 1.2 QQQ, in bp before costs; one figure a day, days equal |
| Size slope | how much more a share moves for a larger known order, after taking out the day, the share, and how thinly the share trades that day times the size of the move. What is left is the funds' size over time. Days weighted by how calm the 20 days before were |
| Matched difference | members less the three S&P 500 or Nasdaq-100 members of that day outside semiconductors with the nearest move to 15:40 (median gap 0.03 points) |

**Pass, all four:** (1) main figure at least 5 bp and over 1.65 errors, errors by day; (2) size slope over 1.65 errors; (3) matched difference above zero; (4) all three above zero without 20 February to 30 April 2020.
Anything else keeps the gate closed: `mo_forced_close` falls with it and no return of 2022 on is computed. Closed means "not as large as the source says", not "the mechanism is absent".

**Word of the head, 30 December 2026, before any figure in the direction of a signal:** second version taken; the size slope replaces my "larger ahead of smaller orders". Run once after the skeptic has seen the program.

**What the skeptic changed** ([note](../notes/momentum-r04_skeptic_plan.md); his verdict on the first version: run after changes)

| His point | Done |
|---|---|
| 1. The funds' size was in none of the conditions: within a day "larger order" only meant "thinner share" | the halves are out of the rule, the size slope is in. I rebuilt his slope with own code: error 2.0 bp, as he has it |
| 2. A drift of the whole sector would have opened the gate (34 of 100, with a lag of thin shares 77) | odds below, with three more false causes. His slope let one through in 44 of 100, a lag that grows with the move and with the thinness of the day; so that is taken out as well |
| 3. The spring of 2020 was checked for the main figure only | all three figures |
| 4. The settings file lacked two conditions | page and file say the same |
| 5. The usual half hour leaves out the auction | kept, as in the source (Barbon); both shares stated |
| 6. A closed gate read as "absent" | said above, card corrected |
| 7. Sizes carried by price are 0.3 to 1.6 times the true ones | kept, as ordered; it blurs the slope, so the odds below are on the good side |
| 8. The earlier years decide nothing | stays so: no condition rests on the halves any more, and the funds' size of those years is not in the store |

| Truth (20,000 draws of day signs) | First version | **This rule** opens, of 100 |
|---|---|---|
| nothing | 0 | 0 |
| order pushes 3.5 / 5 / 7 / 10 bp | 18 / 45 / 81 / 99 | 10 / 32 / **75** / 99 |
| the sector drifts 7 bp, no order | 34 | 5 |
| the same, thin half 3 bp more | 77 | 6 |
| drift and lag grow with the move, three such forms | not computed | 3 to 6 |
| sector 4 bp and order 4 bp | not computed | 48 |

**Described, decides nothing:** each year; rises and falls; larger against smaller orders on the same day; costs of 4 bp and 8 bp for both sides (judgement); without the five best days; the slope without weights and without the last term taken out; sizes with flows (rebuilt) instead of the filed ones; a week as the unit of the error; the members against software shares on the 71 days on which both groups moved over 2% the same way; the same rule from 2016 to August 2019 without the slope.

**Weak points, said beforehand**
- **I set the 5 bp after seeing the scatter** (error 2.1 bp), before any direction. The slope and its weights were also chosen by scatter and odds; six forms were compared. The hedge of 1.2 has the least scatter of six multiples in this same window.
- **The funds grew from 2020 to 2021.** Whatever else made semiconductors run harder into the close in 2021, and more so in thin shares, would look like the funds' size. The slope cannot tell these apart.
- **IN09 speaks against it** and was read on SMH in these years, one of four funds: 4.0 bp over one standard deviation, 2.1 bp over two, so less after larger moves, and a worse later half. These years are open, not unseen.
- **The earlier years are a weak placebo:** seen in IN09, weights of October 2019 carried back, fund size not in the store.
- **Trade in sector funds** may push the group without any leveraged fund. Nasdaq-100 members also get the orders of TQQQ and SQQQ, and QQQ holds semiconductors, so the hedge may take part of the push away.
- **Minute bars are held for companies that joined an index later.** 6 of 39 members have none. For 19 minutes in both directions the lean should be small; it is not measured.
- **SOXX is not SOXL's index in every month** (from memory). The day is chosen by SOXX, the shares by SOXL's own list.
- **5 bp is not a trade.** After 4 bp of cost about 1 is left. The gate asks whether the mechanism is there.

**Rows in the log:** one for each figure of the pass rule, one for each described line.
### Written before the run (after the skeptic's second attack, [note](../notes/momentum-r04_skeptic_program.md): release, no pass condition changed)

Program `scripts/research/center/momentum/r04_gate_run.py` ([quant's note](../notes/momentum-r04_quant.md), 22 tests, `tests/test_mo_semis_close.py`), sha256 `bbfd462e35d932218b414c8a7698d7f5c5b8aa56c1619c485af0f1eff7534850`; settings `94553d812fef2ae4ddd7057745affcae57289d7ec82d5b0b36a616d835b88a72`; case table `8adff1a70abd3a11`. The program was not yet committed when the run was made (only the head commits); the sums stand for it.

- **If it opens:** the push grew with the funds' size *or with time*; the test cannot separate the two. 70% of what the slope uses is thinness times the calendar, 63% lies in 2021. Without any push by the funds the gate opens in 12 of 100 if thin shares ran 3 bp further only in 2021, in 21 to 51 if that lag grew evenly over the two years.
- **A false cause not named so far:** thin shares follow the sector more in calm markets: 34 of 100 in the extreme form.
- **If it stays closed:** where the push follows the funds' rebuilt size and not the one carried by price, the gate opens in 51 of 100 at 7 bp, not in 75. About an even chance to miss an effect as large as the source's.
- **For the slope 1.65 errors mean 6 in 100 by chance, not 5;** 1.79 would be 5. A t between the two is said in the first line of the result.
- **Reading the described lines:** without the five best days chance alone gives -2.3 bp; the slope of 2020 has an error of 6.5 bp and shows nothing; the errors by week rest on about 75 weeks; the line against software has no hedge; costs are only taken off, no second test.
- **2016 to August 2019** has an error of 1.3 bp. A main figure there as large as in 2020 and 2021 speaks for plain momentum and not for the funds.
- **Choices of the program:** the slope without weights and without the last term are two lines; flows of November and December 2021 stand in a report filed in 2022 and are not read; numbers missing in the settings file stand in the block `PLAN`; in 2016 to 2019, 42 pool rows with another share under the label are left out (added after the plan, described line only).

## Result: the gate stays closed

Run once on 30 December 2026 ([print](../notes/momentum-r04_gate_result.txt)). In bp, in the direction of SOXX's move, before costs.

| | All 148 days | t | Without 20 Feb to 30 Apr 2020 | t | Condition |
|---|---|---|---|---|---|
| **Main figure** | **+9.0** | 4.5 | +9.4 | 5.4 | met |
| **Size slope** | **-0.1** (error 2.3) | 0.0 | -0.4 | -0.1 | **not met** |
| Matched difference | +11.5 | 4.1 | +9.6 | 4.6 | met |

**Semiconductor shares did run on into the close on such days, by more than any chance explains. That the funds pushed them is not shown:** the same share did not run further when the funds were larger. So `mo_forced_close` falls, and no return of 2022 on was computed.

- **My first rule would have opened the gate.** Main figure, both differences and the days without the spring were all above their lines (larger less smaller orders +3.8, t 2.9). The skeptic's point is what closed it.
- **How sure is the no?** A push of 7 bp in step with the known sizes lies 3 errors away. If the push followed the rebuilt sizes the slope would have shown 4.7, 2 errors away. With the rebuilt sizes themselves it is -1.1 (error 2.8).
- **What the slope cannot see:** a push that lifts all members of a day alike, through baskets of the index. It goes into the day's effect. The rise from +1.0 bp in 2016 to August 2019 (t 0.8) to +9.0 would fit that, and just as well anything else that changed after 2019. Written down beforehand: the test cannot separate the funds from time.
- **In money:** as a trade, after 4 bp of cost, +7.5% of a stake in two years (2.8 and 4.6), about 370 dollars a year on 10,000, largest fall 1.5%, worst day 0.6%. At 8 bp 1.5% in two years, 2020 below zero. Costs are my judgement, the hedge needs a short sale of QQQ of 1.2 stakes, and 2016 to 2019 made nothing before costs. No candidate.

### The recomputation
[Checker](../notes/momentum-r04_checker.md), own code from the plan, figures written down first: **agrees with gaps**, the same four answers. Main 9.11, slope -0.13, matched 11.36.
- **A small fault in the program:** BRK-B and BF-B were missing from the pool of matched shares (another spelling in the daily file). 11.52 should read 11.35. No condition moves; the program is left as it ran.
- **The plan left open** whether weights are shares of the fund's assets or of its share lines. The other reading gives a slope of -1.3, the gate closed as well.
- Not carried by a few shares (7.4 without the five best) nor by stale prices (8.1 with a later entry and the last bar as exit).

### How IN09 fits
IN09 found 4 bp and a poor Sharpe ratio, this run 9 bp. The [steps between them](../notes/momentum-r04_in09_steps.txt), computed after the run, decide nothing (error in brackets):

| Step | 2016 to Aug 2019 | 2020 to 2021 |
|---|---|---|
| IN09 as it was: four funds, 15:30 to 15:55, no hedge | +3.6 (1.1) | +5.5 (2.6) |
| the same, SMH alone | +2.4 (1.7) | +9.5 (3.7) |
| SOXX over 2% at 15:40, SOXX itself, 15:41 to the close | +4.8 (2.7) | +7.6 (7.6) |
| the same, less 1.2 QQQ | -1.9 (1.3) | +2.0 (1.8) |
| member shares instead of the fund, 15:41 to 15:55 | -0.3 (1.0) | +3.4 (2.1) |
| member shares, 15:55 to the official close | +1.3 (0.9) | +5.7 (1.7) |
| the gate: the last two together | +1.0 (1.3) | +9.0 (2.0) |

- **They do not contradict each other.** IN09 mixed semiconductors with three funds that did less, sold at 15:55 **before the closing auction**, and had no hedge, so its error was larger.
- **Two thirds of the 9 bp fall between 15:55 and the auction,** where IN09 no longer held anything.
- **The fund that holds the same shares did not follow:** SOXX less QQQ +2.0 (t 1.1), its members by index weight +7.4 (t 4.0). At the close the shares stood about 5 bp further than the fund. I cannot explain it from these data. It would fit orders in the shares' own auctions, and it is no trade: the gap is about what trading the basket costs.
- **Correction.** I wrote that IN09 did worse in its later half "when the funds were larger". Its Sharpe ratio was lower; in basis points 2020 and 2021 were not weaker. That argument against the cards was wrong.

### What would reopen it
1. **A change of the order without a change of time.** On 31 March 2020 Direxion cut several funds (gold miners, energy, others) from three to two times: the order for each dollar fell from 6 to 2 overnight ([earlier note](../../cross_asset/notes/cross_asset-r01_forced_leverage.md), from search summaries). Open years, not counted; the crisis of that month speaks against it.
2. **True daily sizes** of the funds from a source that allows programs.
Not: other lines, other hours or other sectors on these same days, and not the strong main figure alone.

**Looks counted:** 51 rows for `mo_semis_close` in `trials.csv` (20 of the run, 20 steps from IN09, 11 checks).

## Slips

- My first count file held a median price for each share. Taken out before anything was handed in; the printout had been in my window.
- The scout saw today's price of one fund (MSTX) on its issuer's page; not used.
- The gate at 5 bp was set after its scatter was known, before any direction was.
- My first count for the plan joined the matched shares to the wrong rows (tables in different order). Seen because they took away no scatter; repaired, with a check in the program. No direction had been shown.
- The pool of matched shares lacked BRK-B and BF-B; found by the checker, not by the quant, the skeptic or me.

## What the next round should do
1. Leave the leveraged funds alone unless one of the two reopeners is at hand. The first can be counted in a day.
2. No more trades of the last half hour in funds or large shares: with IN08, IN09, IS05 and this one the gross figures are 0 to 9 bp against costs of 2 to 8.
3. What was worth most: the skeptic before the run, and odds computed for false causes, not only for the true one.

## Feedback of the head

**Verdict, 30 December 2026: useful negative.** The figures were read in the result file, the hashes of program and settings are those written before the run.

- *Good:* an open-year gate before closed years, a placebo inside the rule, and a lead who took the skeptic's hardest point although his first version would have said yes. Without it the desk would have opened 2025 and 2026 for a drift that has nothing to do with the funds. The lead also corrected his own argument from `IN09`.
- *Weak:* the programs were not handed over for a commit before the run; hashes stand in for it. Next time the program is committed first.
- *What stands:* chip shares ran on by 9 bp from 15:41 to the closing auction in 2020 and 2021, two thirds of it in the last five minutes and the auction. After costs about 370 dollars a year on 10,000: no trade.
- *Where next:* nothing in the last half hour of US shares and funds: four looks (`IN08`, `IN09`, `IS05`, this one) gave the same small figure. The department rests.
- *Where not:* other lines, hours or sectors on the same days.
