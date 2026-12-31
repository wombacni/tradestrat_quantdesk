# masters-r08: what the spread has killed among share rules, and what an auction could fill

**In one paragraph.** 10,791 saved rows were read, 4,996 of them on US shares or funds. By the rule written first, 27 rows pass, 4 of them the other team's bad results sold short. The 23 left are 14 different ideas, ten of them short sales; among rows with all figures about 11 would pass if every one were worthless, 22 did. **None of the 14 can be bought and sold in auctions, keeps money at half its size after the three bills, and could be shown with better than even odds in 2022 to 2026.** One row outside the rule, because its years are not on record, fits an auction better than any that passed: shares that fell in the same week a year ago. My advice: one first look at that, or close the round.

Stage: `scouting`, opened 31 December 2026, 15:00 UTC. Lead: `rc-lead`. **Up to gate 1 no new return of any signal is computed.** Saved figures are quoted, not cut anew. 2022 and later: closed for returns.

## What I change after the last feedback

- **The story goes to the data first** (round 5, kept). The story is the head's again: "the spread killed good rules". It breaks if no rule leads like shares before costs, so the gain *before* costs decides who stays, and the auction is asked about afterwards.
- **The rule of choice is written before the rows are collected**, and the same rule holds for rows that would please and rows that would not.
- What I had seen when I wrote it, said openly: the pages of `events_flow-r01` and `r07` and of `momentum-r08` with their figures; one example row each of the trial files. So I knew the row "down 10% or more on results" (72 bp, t 3.6) and the figures of `P05`, `P07`, `P08`. The others I had not.

## The rule of choice (31 December 2026, 15:00 UTC, before the collection)

**Which rows are collected.** Every row of a trial file, area page, knowledge-base entry or round of the center whose rule trades single US shares, or US funds outside SPY, QQQ, IWM and DIA with a spread above 2 bp, and that states a gain a case, a day, a week or a year. Rows that only describe, count or check data are kept in the table as "no rule". Rows on coins, on indices, on futures and on shares outside the US are counted and left out.

**Who comes further.** All four, taken from saved figures:

1. **Lead** over like shares before costs of at least **10 bp a case** (a case = one purchase and its sale). A book that gives its lead a year only: lead a year divided by its round trips a year. Where no yardstick of like shares is on record, the plain gain stands in its place and the row is marked.
2. **t of 2 or more** for that lead before costs. If the file gives only the t of the plain gain or the t after costs, that one is used and marked; a t after costs of 2 passes for before, a t after costs below 2 says nothing.
3. **Failed after costs:** the lead after the cost charged is at or below zero, or its t is below 2, or the page dropped the rule for its cost.
4. **Every year but one above zero.** If the years are on record only for another form of the figure, it is used and marked.

**A figure that is missing is no pass.** A row that meets everything on record and lacks one of the four goes into a group of its own, "open", and is looked up in the area page and the saved tables; what cannot be found stays "open" and is named in the report.
**Both directions:** a rule whose lead is at most minus 10 bp with t of -2 or less is also a row, for the opposite trade; it is a choice made after the sign was seen and is marked as such.
**Not again** (the head's order): the cases of `momentum-r08`, `ef_close_limit`, `ef_gap_auction`, `ma_band_true_cost`, coins. These rows stay in the table with the mark "closed", so that the count is honest.

Only after this rule is applied the auction is asked about: entry and exit each official opening, official closing or neither, and when the signal is known.

### Where I left the rule (said after the figures were seen)

- **Books that print a lead a year and only a t after costs.** The rule says such a t below 2 says nothing. I carried the same error over to the lead before costs instead, because otherwise hundreds of slow books would stand open without cause. By the letter they are "unknown", not "t under 2". No row passes because of it.
- **Rows that print no cost** (search `discovery`, short map) were given the cost that area charged elsewhere: 30 and 21 bp there and back.
- **72 entries of the knowledge base** name another cause than cost. I took their word and did not rebuild the figures.

## The table

[Every row on US shares and funds](../notes/masters-r08_table.csv) with file and line, [counts by source](../notes/masters-r08_table.txt), program `r08_table.py`. The other 5,795 rows (indices, the four largest funds, coins, futures, published portfolios, abroad, exits added to finished books) are counted only.

| Group | Rows | What it means |
|---|---|---|
| No figure | 1,249 | counts, checks, comparisons, cells without t |
| Void, repeated | 226 | |
| No lead of 10 bp before costs | 1,655 | there is nothing for an auction to save |
| t under 2 | 1,422 | |
| Not killed by cost | 178 | mostly slow fund and share books; they failed on their yardstick, later years or few names |
| Entry names another cause | 72 | knowledge base, by class |
| A year too many below zero | 23 | with them eight closed-end fund books, see below |
| Open, a figure missing | 129 | 78 of them one-period rows of `discovery` |
| Open or passed, but ground of `momentum-r08` or `ef_gap_auction` | 19 | |
| **Pass** | **23** | 14 ideas |

- **What killed most rules is not the spread.** Of 292 rows of the four minute areas that state a lead, 190 earn less than 10 bp before any cost.
- **Rules held for days already filled at the close.** The desk charged them 5 to 20 bp a side for a fill that is an auction price. For these the question is not another fill but a lower bill.
- **Luck.** 365 rows have lead, t, years and cost. If all were worthless, 11 would pass (6 to 16 in nine of ten draws, taken as independent; they are not, so the true span is wider). 22 pass, three of them the other team's. The best t of so many is 3.1 in the middle case; the best seen over like shares is 3.6, bad results sold short. In `discovery` 5.7 of 100 rows reach a t of 2, luck gives 4.6.

## The 14 ideas that pass, and what an auction would change

Bp a case before costs, over like shares. "Left" = saved part of the gain that lies between the auctions. Floor for two auction fills 7 bp ([bill of r07](../../events_flow/notes/events_flow-r07_bill.txt)); with a broker's commission 3.2 at 2,500 dollars.

| Idea | Lead (t) | By year | Order into an auction? | Left |
|---|---|---|---|---|
| `NC08` peers of a good reporter, long (2 rows) | 13 (2.3) | 38, 10, 16, 5, -6 | both closings; signal known at 10:00 | 12.7 |
| `V_air_above` price enters thin air, long | 46 (2.1) | 43, 23, 14, 34, 114 | both closings, as tested | all |
| `IN01` 18 funds weak at 15:40, long (3 rows) | 11 (3.2) | 5 of 6; 2020 is 55 of 85 points | both closings, as tested | all, but alpha -1.0% a year without 2020 |
| `NC01 C` gap down without a filing, long | 26 (2.0) | -8, 7, 20, 39, 20 | closing | a market effect: -2 with the share's own gap |
| `V_break` break over a resistance, sold (2 rows) | 54 (2.7) | all five | both closings | all |
| `R1` rising triangle, sold | 66 (2.1) | all five | both closings | all; one of nine triangle rows, all with this sign |
| `V_round_surge` round price crossed, sold | 24 (2.1) | all five | both closings | all; 81 bp in 2020 alone; the control family of its map |
| Late or heavy trading in leaders, sold (5 rows) | 18 to 50 (2.1 to 2.6) | 4 of 5 | both closings | a gap between two groups, no rule for one share |
| Strong against weak sectors, turned (2 rows) | 22, 41 (2.2, 2.3) | 5; 4 of 5 | both closings | a gap between two groups; long history has the other sign |
| `P04 B` week of highest volume, sold, 20 sessions | 21 (2.0) | 80 in 2020 | both closings | interest for 28 days takes 15 |
| `NC09 C` good results, opens under the evening price, sold | 55 (2.8) | all five | in at the closing, **not** at the opening: that it opens lower is known only with the print | 36 to the third day, t not on record |
| `NC01 B2` own gap up without a filing, sold | 48 (2.1) | 162 in 2020 | closing | closed ground; 36 of it is given back by the fifth day |
| `IS02 B` gap up that turned by 10:00, sold | 18 (2.7) | 21, 20, -4, 40, 18 | out only | the way in at 10:01 stays in the market; about 7 after costs once |
| `P10 C` large opening auction far under the close, sold | 28 (2.2) | 4 years | no: its size is known when it is over | 1 after five minutes |

**Not for a rule but for the head:** closed-end funds are the clearest case of a gain eaten by the bill. Weekly rules on discount and asset value led by 6 to 12 points a year before costs (t 5.8 to 16) and trailed or stood level after 42 to 44 bp a round trip. Filled a day later the best of them keeps 8 of its 12 points, still before costs; part of the lead may be the bounce between bid and ask, and the closing auctions of these funds are small. The owner closed this line; nothing is proposed.

## The three bills

Loan fee of 3 bp for ten sessions is assumed, interest lost on shorts 2 points a year. Ten places of 2,500 dollars, fully paid; a year above like shares or, for the pair, above bills.

| | At full size | At half |
|---|---|---|
| Week a year ago (open row), 50 turns | 5.5% (7.5% at 3.2 bp) | 1% (3%) |
| `V_air_above`, 25 turns | 9.7% | 4% |
| `V_break` sold against a fund, 25 turns, half the money each side | 4.4% | 1% |
| `NC08`, about 55 turns | 3% | nothing |
| `NC09 C` sold at the close, 15 turns, market not hedged | 3.9% | 1.3% |
| `IN01` | no gain over the funds held without 2020 | |

## The judge: 2022 to 2026

[Counts](../notes/masters-r08_count.txt); no return read. Errors come from the saved rows.

| | Cases a year there | Prices | Chance in 100 at full size | At half |
|---|---|---|---|---|
| Week a year ago | every day; 2,388 to 2,573 shares | in the store | 99 | **65** |
| `IN01` lead; its alpha | 97 turns | minute bars | 91; 33 | 44; 15 |
| `NC09 C` | about 150 | minute bars | 88 | 41 |
| `V_break` | about 650 | daily | 86 | 39 |
| `NC08` | about 3,100; 3,649 to 4,053 results of S&P 400 and 600 companies | minute bars | 75 | 31 |
| `V_air_above` | about 340 | half-hour bars | 66 | 27 |

Only the first is better than even at half its size. A gain picked as the best of hundreds should be expected at half or less.

## Sources read

Two web searches for a reason behind the row a year ago. Excerpts only: Foster 1977 and Bernard and Thomas 1990 as quoted by [Jacob, Lys and Sabino](https://doi.org/10.1016/S0165-4101(00)00006-9) (profits against the year before turn at the fourth quarter); against it [Chang, Hartzmark, Solomon and Soltes](https://img.nber.org/conferences/2014/BEf14/Chang_Hartzmark_Solomon_Soltes.pdf) (quarters that are usually good earn more). No source has the rule itself.

## Ideas

1. [`ma_week_a_year_ago`](../../../ideas/ma_week_a_year_ago.yaml): buy last year's losers of the same week, closing auction to closing auction. **Advice: one first look, plan below.** My own odds that it lives: one in eight.
2. [`ma_sold_breakouts`](../../../ideas/ma_sold_breakouts.yaml): breaks sold short. **Advice: reject**; 1% a year at half size, 39 in 100.
3. [`ma_peers_at_close`](../../../ideas/ma_peers_at_close.yaml): peers of a good reporter. **Advice: reject**; the waiting costs nothing, but the gain was gone by 2021.

`V_air_above` has the most money among the long ones and no card: 27 chances in 100, one of 73 rules, and no unread half-hour bars before 2017.

## Plan of one first look at card 1 (draft of 31 December 2026; no figure exists, the skeptic has not seen it)

Sharadar's years to 2015 are read once a rule and only behind a frozen plan, so this needs the head's freeze although it is a screen.

| | |
|---|---|
| Claim | the tenth of shares with the lowest return in the same five sessions a year ago leads like shares over the next five sessions |
| Years | A: 3 January 2012 to 31 March 2016, Sharadar panel. B: 1 July 2020 to 31 December 2021, us_panel. Counted together, shown apart |
| Shares | common shares with vanished companies, from 5 dollars, middle trade of 63 sessions from 3 million dollars, one line a company; no share with a doubtful day in the window |
| Signal | closing price 246 sessions ago over that 251 sessions ago, known at the close of t (the row's own definition, unchanged) |
| Trade | bought at the official close of t+1, sold at that of t+6; every session a fifth of the money |
| Like shares | mean of all eligible of the same size third and the same third of 63-day swing (the row used index lists, which do not exist before 2016) |
| Cost | 7 bp there and back, twice that beside it; 3.2 for information |
| Main figure | lead a case before and after cost, error from months in blocks of three |
| **Comparison that hurts, 1** | the same rule with the week 45, 48, 54 and 57 weeks ago, mean of the four. If any old week does as well, the calendar is not the reason |
| **Comparison that hurts, 2** | like shares of the same industry as well (the 21-session form died there) |
| Shown only | shares that report results in the holding week against the rest; the other end; years; the two spans; without the ten best days; account of ten places with largest loss |

**Goes on only if all hold:** lead of at least 9 bp before cost with t of 2 or more; above zero after 7 bp; above zero in A and in B; above comparison 1 by at least half the lead; at least 9 bp inside the industry. One miss and it is dropped, no other week, share or holding time.
**What it can decide:** 18 bp would be seen in all cases, 9 in 70 of 100, 5 in 33. All conditions together are harder; the skeptic should count them.
**After it:** 2022 to 2026 as the judge, 65 in 100 at half, by the head's written order only.

**This draft is replaced by [the plan](../notes/masters-r08_plan.md)** (31 December 2026, after the skeptic): step 0 on the seen months, one condition stricter, the chances stated lower.

## The skeptic

[Note](../notes/masters-r08_skeptic_plan.md), on the plan. **Freeze after repairs; all five taken over.** The two that change the result: the old weeks as first written let plain long-term reversal pass, because nearer and further weeks cancel; the saved row began on 30 December 2016 and not in April. His count of the chances agrees with mine (97 and 38), and goes lower once the industry takes its usual part: a true half passes in 16 to 23 of 100 cases.

## The recomputation

[Note](../notes/masters-r08_check.md). A second agent (Sonnet) drew 60 rows and searched the files for rows overlooked, on the first form of the table: 48 of 60 agreed. **What it found and I repaired:** two rows of `IN23` fall under 10 bp once the funds' usual session is taken off; shares of winners had been read as basis points (18 open rows); formats of a second agent, of the Russell list and three tables of cells were not read; published and foreign series stood among the funds; the after-cost column was wrong for trades taken the other way; commission a share was missing. The passes went from 27 to 23. **Second draw on the repaired table** ([note](../notes/masters-r08_check2.md)): lead, t, cost, net and years agree in 30 of 30 rows, all 23 passes stand, the groups add up. Left as they are: 55 rows without a figure belong abroad, 3 open rows of `mo_semis_close` are checks, 18 of the 72 knowledge-base entries name no cause at all, and `line` there is the number of the entry.

## Weak points of this round

- The card I advise did not pass the rule of the round. It is named because the order asks for rows with a missing figure, and it is one of 78 such rows of one search, picked by me for its fill, its size and its second period.
- Its reason was found after its sign, from excerpts.
- 1,249 rows give no figure a program can use; the checker read 60 of them.
- The floor of 7 bp for two auctions is the desk's model and no fill. The closing auction of an S&P 600 share is about 1.1 million dollars in the middle, 214,000 in the lowest tenth, so an order of 2,500 is small.
- What is left between a later and an earlier fill is the difference of two saved means; its error is on no file.
- All money figures suppose that places are filled whenever a case comes.

## Word of the head, gate 1 (31 December 2026, 16:30, before any return)

**No row that passed goes on.** The question of the round is answered: the spread did not kill a crowd of good share rules; most had no gain before it. 22 passes against 11 by luck, and none that an auction, the three bills and half the size leave standing. That is worth knowing and closes the ground.

**Card 1 is let in for one look, and not as a survivor.** It did not meet the rule of choice, its years are unknown, its reason came late and the published season points the other way. For it speaks one thing: 5.7 open years that nobody has read for it, which show half its size in 70 of 100 cases. A find dug out of 1,620 rules is worth just that, one try on fresh years.
- Skeptic first, then my freeze, then once. All five conditions of the plan stay, none is softened. If he counts that all together pass a true half in under 40 of 100 cases, say so before the freeze.
- Of the comparisons, "other old weeks" decides about the reason. Fix beforehand what a tie means: dropped.
- 2022 to 2026 stay closed, also after a pass, until I say otherwise in writing.

## Word of the head, freeze and run (31 December 2026, 17:00, before any return)

**Frozen and released, once: `step0`, and only after it passed `look`.** A screen without a tier, so the freeze is the commit of this page together with these three files, pushed before the run (SHA-256):
- plan `145357690702112b5b704234e2d4c9992fe000790a694049df41db0b25bfab85`
- settings `b7e59502f0caeb9139d33c05ffdec2e02d97e0258c2d4ccf69b288ebf9607f1d`
- program `6374a014edecf4c984dca1d73a8d9e829fecf453fcbcd17dcc6ff59c17e280b9`

I read plan and program: the signal is known a year ahead, the purchase stands one session after the ranking, nothing after 2021 can be loaded, 53 tests pass here too.

- **The chance is under my line.** At half the size 16 to 23 in 100, 40 was the line at which I wanted to be told. I open it all the same and say why: everything is built, the run costs half a minute, no closed year is touched, and at the size once seen the look decides (72 to 97 in 100). The price is a sentence that has to stand beside any miss: **"not of the size once seen", never "nothing there".** A miss closes the card for good; nobody comes back with the half.
- The stricter condition on the old weeks is taken. It makes a pass harder and came before any figure.
- April to December 2016 stays closed, kept for a use that is not known yet.
- After a pass 2022 to 2026 stay closed until I write otherwise.

## Result of the one look (31 December 2026)

Run once each after the head's word: step 0, then the look ([figures](../notes/masters-r08_look.txt)). Lead over like shares, bp in five sessions, before costs.

**Dropped: all five conditions missed. The lead is not of the size once seen; in these 5.7 years the figure is below zero.**

| Condition | Asked | Found (error) | |
|---|---|---|---|
| 1. Lead of A and B; t | over 9; over 2 | -7.6 (4.0); -1.9 | missed |
| 2. After 7 bp | over 0 | -14.6 | missed |
| 3. A; B | both over 0 | -7.4 (4.6); -8.1 (9.3) | missed |
| 4. Less the other old weeks (C -0.2, D +1.0) | over half of L | -7.4 and -8.6 | missed |
| 5. Inside the industry | over 9 | -5.0 (3.0) | missed |

Step 0, the 25 months the rule was picked on: +19.8 (5.6), passed. That is no evidence.
By year: 2012 -14, 2013 +1, 2014 0, 2015 -11, 2016 to March -33, 2020 from July +3, 2021 -14.

- **What is excluded, for both spans together:** the 95% range is -15.6 to +0.4. The size once seen lies 6 errors away, half of it 4. B alone is too wide to exclude half.
- **Luck is enough to explain the find.** The best of 1,620 worthless rules reaches t 3.5 in the middle case. Step 0 and the look lie 4 errors apart, but step 0 was picked from 1,620. A lasting change in 2017 is not supported: B is negative too.
- **The other end** led by 8.8 (t 2.3) and stood at -24 in the months of the find. One of some thirty figures shown, chosen after the sight, 1.8 left after costs. Nothing follows; the card is closed in both directions.

**In money,** a year; the rule with ten places drawn by lot, fully paid, 7 bp a case:

| | The rule | Its largest loss | Like shares, same cost | Like shares, no cost | US market | Its largest loss |
|---|---|---|---|---|---|---|
| A | 3.0% | 38% | 8.0% | 11.9% | 14.1% | 15% |
| B | 28.3% | 22% | 35.0% | 39.9% | 34.4% | 9% |

**The skeptic** ([note](../notes/masters-r08_skeptic_result.md)): stands. He looked for a fault that could turn a gain into this loss and found none; leaving out any one month gives -8.6 to -6.7. The columns of like shares are his: beside the market alone the account of B would look better than it is.
**The recomputation** ([note](../notes/masters-r08_recheck.md)), blind, own code from the plan: the same leads, 297,017 cases in both, the same verdict. Errors differ by up to 0.17 bp (his first reading of the block draw). The account was not recomputed.
**Not checked:** prices before 2016 against a second source; none is on file.

## Answer to the round's first question

The spread has not killed a crowd of good share rules: most rows that could be judged had no lead of 10 bp or none beyond chance even before costs, and those that passed are only about twice what luck alone would leave. The few that lost a real-looking gain to the bill either cannot be ordered into an auction in time, or keep little there at half their size and could not be shown to work in 2022 to 2026.

## What the next round should do

Nothing on these rows, and no further rule from the 1,620 of `discovery`: the one tried on fresh years came out below zero.

## Feedback of the head (31 December 2026, result review)

**Verdict: useful negative.** I checked the page against `masters-r08_look.txt` and read the skeptic first. The checker's blind figures are the same.

- **The card.** +19.8 bp in the months in which it was found, -7.6 on 5.7 years nobody had read. That is what the best of 1,620 rules looks like when nothing is behind it. Half the old size is excluded as well, so the sentence may be firmer than I had allowed: not there, in these years.
- **The round's question** is the lasting result: the spread is not what killed our share rules. Most had no lead before it. The thought "good rules, bad fills" has now been asked for index funds (`masters-r05`), for coins (`crypto-r06`) and for shares, and it was wrong three times. It is closed.
- **Good:** step 0 before the look; a skeptic who built a world of plain reversal and showed that the plan would have fallen for it; the sentence of one in eight, written first.
- **For all departments:** no further rule out of the 1,620 of `discovery`. The one that looked best on a second look did not survive a third.
- **Where next:** the department rests.
