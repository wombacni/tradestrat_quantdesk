# cross_asset-r10: coins that share their owners

Stage: testing (gate only). Opened 1 January 2027. Lead: `rc-lead`, alone. No return and no price change of any coin was computed in this round; 2025 and 2026 stay closed.

## What I change after the last feedback

- **Made-up worlds before the look** (kept from round 9): the program of the map is tried first on invented people, with and without a map in them.
- **Fewer cuts.** Round 9 had 325 after a dead map. Here four lines, one run, a short list of figures beside them.
- "A good record of earlier years is weak evidence": the links must foretell the next month, not fit their own.

## Searches and sources

Memory: holders, owners, connected, spillover, network, wallets, fire sale, forced, reversal, contagion, co-movement, lead-lag, peer. Nothing asks for shared owners. Nearest: `ef_deposit_rank` (same data), `coin_neutral` and `ml_coin_week_rank` (coins against coins), `resid_reversal_sp500` (own past week; costs ate it).

| Source | Read | What it says | Sign for us |
|---|---|---|---|
| [Anton, Polk 2014](https://personal.lse.ac.uk/polk/research/ConnectedStocks.pdf), shares with common funds | tables and strategy | Shares whose linked shares fell earn more afterwards: 0.36% a month from the linked return alone (t 4.1), 0.76% with the own fall added (t 5.0), one month skipped, five held. Before costs | comes back |
| [Bian, Da, Lou, Zhou 2018](https://www.abfer.org/media/abfer-events-2018/annual-conference/investment-finance/21-2-P-ZhiDa.pdf), Chinese margin accounts, 2015 | slides in full | After a loss the accounts sell the rest; the sister falls 0.19% more the next day, only in falling markets; not to be told from zero after a week, the authors say gone in two weeks | goes on for about 2 days, then back |
| [Shams 2019](https://www.aeaweb.org/conference/2020/preliminary/paper/AA9ETEdA), coins on the same exchanges, 2017 to June 2018 | strategy and tables | Coins linked to winners go on winning: 0.71% next day (t 3.7), 2.14% over the week by the abstract. Past week, held a week: 0.25% a day, t 1.2. Before fees, hourly renewal | **goes on** |
| [Guo and others 2024](https://ideas.repec.org/a/eee/dyncon/v163y2024ics0165188924000551.html), Binance | abstract | Past returns of other coins foretell a coin; said to live after costs | not said there |
| [Seesaw effect, 2023](https://ideas.repec.org/a/eee/empfin/v74y2023ics0927539823000956.html) | abstract | Within the day large coins foretell others with the OPPOSITE sign | comes back, other horizon |
| "Cryptopeers", Berkeley | search summary only, site not reached | After a large move of one coin its peers move the other way; the wrong price is gone after weeks | not the same chain |

No source uses addresses that hold both coins. **After costs nobody of the first three says anything.**

**The sign, chosen now:** the push comes back. Reason: three of the sources that look at a push see its end; the loss is measured over seven days and we buy a day later, when two days of selling on are past. What speaks against it stands in the table: the only direct evidence on coins over a week points the other way, from a time of 2017 when exchanges were apart. That lowers the odds; it does not turn the sign.

## The card

[`ca_shared_owners`](../../../ideas/ca_shared_owners.yaml), the only one.

**My first odds, before any count: 1 in 20** that the rule would earn after cost and beat all three comparisons (the head: 1 in 10). Three hurdles: a map 1 in 2, a push that reaches prices on Binance through people seen on Ethereum 1 in 4, the right sign within the week 1 in 2, each hopeful.

## The map step: plan, written before any figure

**What a person is.** An address in the transfers of the window that is none of: an exchange wallet of the two lists; a deposit address (90% of what it sent of some coin went to exchanges); an address with 100 or more partners; the zero address; one of our contracts; a machine. Machine: more than 25 transfers on one day, or the same coin in and out within the same second, or more than 20 of our coins in the window. Dust (under a thousandth of the coin's middle transfer of that day) does not count. Only what the transfers show: nobody knows who stands behind an address.

**What a shared owner is.** A person who **got both** coins or **sent both** within the window. Who only gives A for B did not own both at once and makes no link. A person with k coins on a side gives each pair 1/(k-1).

**Which weeks can be compared.** Two windows must hold the same number of days with the same spacing and no common day.
- *Month to month:* the drawn weeks in order of time, cut into groups of four (eight days of transfers each, about a month), each against the next, if their middles lie at most 60 days apart. Weeks not loaded yet are missing by lot, not by choice.
- *Two months apart:* the 24 old blocks of four days in a row, each against the next.
- The two kinds are never mixed in one comparison: four days in a row show the same person more often.

**Coins.** Ethereum or several chains, perpetual with 10 million dollars a day (30-day middle) on at least half the days d of the window, no stable coin, at least 50 people with two or more coins in the window.

**Strength of a link** = log of shared owners over what the numbers of people alone would give (each coin and each person keeps his count, pairs by chance), plus one on both sides. From that a regression in each window takes out, as sum and as distance of the pair: number of people, usual trade, age of the perpetual; and whether both live only on Ethereum. What is left is the **map**.

**The line: "there is a map" if all four hold, on the month-to-month windows**

| | Line |
|---|---|
| 1 Coins | at least 25 coins on the map in four of five windows |
| 2 Steady | what is left of the links foretells the next month: mean rank correlation at least 0.20, above 95 of 100 shuffles of the coins' names, above zero in 2021-22 and in 2023-24 |
| 3 Of use | invented losses, the same for both months, drawn by lot for each coin: what the owners of each coin lost elsewhere by the map of one month and by that of the next, less what size and age alone would give, agree at 0.50 or better over the coins |
| 4 Not a few hands | links of one half of the people foretell next month's links of the OTHER half at least half as well as their own |

One missed: **no map**, and the round ends. Line 3 is the one that matters: below it more than half of any effect is lost before the first trade.

**Beside it, deciding nothing:** the old blocks; links pooled over three months; how many people come again; the same links read from deposit addresses; the money these people bring to exchanges over the coin's trade (old blocks only, from the saved table).

**Trial on invented people, before the run** (first 12 windows; the real people with their real number of coins, but which coins is drawn by lot by size; six circles of coins, a person takes coins of his circle the given number of times as often):

| Pull of the circle | none | 1.6 times | 2.7 times | 7 times | 20 times |
|---|---|---|---|---|---|
| Line 2, steady | 0.02 | 0.03 | 0.10 | 0.41 | 0.58 |
| Line 3, of use | 0.01 | 0.03 | 0.17 | 0.72 | 0.90 |
| Passes | no | no | no | yes | yes |

The program invents no map where there is none, and it sees only strong circles: at 2.7 times the two days a week are too thin. So "no map" will mean "none that these days can show".

**The weeks of the run:** those complete in the store when the run starts (the load goes on by lot); 33 groups of four. Run once.

## The map: figures

Run once, 1 January 2027, 08:31 UTC, on 132 of the 172 weeks (33 groups of four, 28 neighbours near enough to compare) and, beside them, the 24 old blocks. All figures: [notes](../notes/cross_asset-r10_map.txt).

**There is a map.** All four lines hold, by a wide margin.

| | Line | Month to month | Old blocks, two months apart |
|---|---|---|---|
| 1 | 25 coins in 80% of windows | 97% of windows; 21 to 112 coins, middle 55 | 100%; 32 to 79 |
| 2 | steady 0.20 | **0.60** (least of 28: 0.48; shuffled names 0.01; 0.62 in 2021-22, 0.58 in 2023-24) | 0.58 |
| 3 | of use 0.50 | **0.73** (least 0.55) | 0.69 |
| 4 | other half of the people at least half as good | **0.52 against 0.53** | 0.50 against 0.51 |

- **Coins a week:** 23 to 126 on Ethereum with a liquid perpetual, 50 to 90 in most months.
- **People:** 240,000 in a window of eight days; 8,100 to 46,000 of them move two or more of the coins, 2,300 to 14,500 three or more. Of the people with two or more only 11% are seen again a month later: the map is a habit of crowds, not a list of persons.
- **Size and age explain little of it:** before they are taken out the links agree at 0.65, after at 0.60.
- **It lasts:** 0.58 after three months, 0.53 after nine, 0.49 after a year and a half. So the rule does not need chain data of the same week: a map of the months before serves every week.
- **A single pair is thin** (middle pair 2 to 5 shared owners a month); the map is good because each coin has 50 others.

**My attack on it, after the run:**

| Doubt | Answer |
|---|---|
| A few senders hand out baskets of coins | 24 such senders a window, 10% of the receipts. Without them: 0.60 and 0.73, unchanged |
| Only one side (got, sent) makes it | each alone: 0.62 and 0.61 |
| It shows machines | deposit addresses, kept apart from the people, show the same links at 0.46 |
| It is a map of **themes**, not of owners | **Not answered, and likely.** The strongest links are Curve-Convex, Axie-Sandbox-Alice, the three AI coins that merged, Floki-Pepe-Turbo. People hold by theme, and coins of a theme also move together. Then "links by like price movement" would do the same without any address. This can only be settled with prices |
| The wallet lists know later names | true for what is left out before August 2022; the map after it is as good |

## What the map is worth for the rule

**The tilt is small.** When each coin swings by 1, what the owners of a coin lost elsewhere differs from what size alone gives by 0.15; between the highest and the lowest fifth by 0.38. A coin swings about 16% a week (worked back from the saved scatter of books by lot, no new price), so the owners of the two fifths stand about 6% apart. To pay 15 bp a week, 5% of that difference must come back in the week after; to be seen in one case of two, 19%.

**The money of these very people is too small.** Old blocks, saved table: outside deposits are 0.63% of the perpetual's trade of a day (middle), people with two or more coins bring 11% of the dollars, 0.04% of the trade in the middle coin. Ceiling of their push, all of it sold: **0.10% in the middle, 0.37% in the upper tenth, against a cost of 0.15%.** So the rule can only live if the people on the chain stand for a far larger crowd on the exchanges that holds the same coins. Plausible, not shown.

**Chance to see it** (about 200 weeks, March 2021 to December 2024, every week, not only the drawn ones; 11 coins a side; book swings 3.59% a week as in `events_flow-r10`; t above 1.645):

| Size | before cost a week | after 15 bp | money a year on the account | chance in 100 |
|---|---|---|---|---|
| Full: gain per swing as Anton and Polk had from the linked return alone (t 4.1 in 29 years, 0.77 a year) | 0.38% | 0.23% | 12% | **23** |
| Half | 0.19% | 0.04% | 2% | **7** |
| For 50 in 100 | 0.57% | 0.42% | 22% | 50 |

Before cost, as a question of whether the effect exists at all: 45 and 19 in 100. Largest loss to plan for (20,000 invented histories of bell-shaped weeks, fixed stake): 40% of the stake in the middle case at full size, 51% at half; one in ten 69% and 90%.

**My odds now: 1 in 15** (1 in 20 before; the map no longer weighs on them, the small money and the themes do).

## What I propose to the head

1. **A gate without any later return:** do people who lost on A bring more of B to the exchange? Deposits of each coin (freed of its own past week, trade and swing, as in `ef_deposit_rank`) on what its owners lost elsewhere in the week before, by the map of the months before; beside it the same with links by lot and with links by like price movement. About 220 days and 50 coins each: a strong test of the first half of the chain, for which everything lies here. It needs *past* price changes of the drawn weeks, so it waits for the look of `events_flow-r10` and for your word.
2. Line for it, to be fixed in the plan: the owners' loss raises the deposits (t above 2 over the days), above both comparisons. If not: the chain is broken at its first link, no return is read, the round closes.
3. Only if it holds: a plan for **one** look, sign as on the card, all weeks from March 2021 to December 2024, skeptic before it.
4. Not proposed: the other sign, a look at single themes, more days from the bucket.

**If the head wants to save the evening:** closing now is defensible too. The chance is 7 in 100 at half size, and the money of the people seen does not reach the cost.

## Limits

- Eight days of a month are seen. Who moved nothing in them is no owner here; a holder who sits still is missed.
- An address is not a person. Filters go by behaviour; what is a contract is not in the files.
- 40 weeks were not loaded at the run. They are missing by lot; the run is not repeated for them.
- Windows of partly loaded months reach over 21 to 67 days instead of a month.

## The gate: plan, written before any price (second version, after the skeptic)

The head's answer at the ideas gate (1 January 2027): the gate is approved, nothing beyond it. **Question: do people who lost on A bring more of B to the exchange?** No return *after* a deposit is read, whatever comes out.

**One row a day d and coin B.** Days: every drawn week loaded whole (one day d) and the two judged days of the old blocks. Coins: on the map, liquid perpetual on d-1, prices on all seven days before and on 60 days before those.

| Part | How it is read |
|---|---|
| Deposits, the thing explained | Dollars one-way senders brought to exchanges on d (as in `ef_deposit_rank`), at the price of the end of d-1, over the coin's usual trade to d-1, as a log; under 0.01% counts as 0.01%, so a coin without deposits stays in |
| Loss of a coin | Loss of the seven days d-7 to d-1 in per cent. **A gain counts as nothing.** Bian and others find the chain in losses only; this form decides, the one with gains is not computed |
| **Owners' loss** | The other coins' losses, weighted by shared owners less the weights size and age alone would give. Map of the last three windows that ended on d-8 or earlier |
| Price links, two at once | The same losses, weighted by like price movement (daily moves freed of the day, 180 days ending on d-8): all coins by the square of the kinship, and the five nearest |
| The coin itself | Its own past week, its own loss, swing of 30 days, usual trade, trade of the past week over usual, means of its last eight readings of deposits and of owners' loss (three at least): linked coins are alike in their level, and without this an old habit would pass for an effect |
| The day | taken out: only coins against coins of the same day count, so a fall of everything says nothing |

**One estimate with all of it at once**; the owners' slope is what is left beside the price links. It is then told as a size: how much more the fifth whose owners lost most brings than the fifth whose owners lost least.

**Overlap.** A map window that holds any day after d-8 is not used for d; the three before it are. So no transfer of the loss week or of d touches the map or the price links. Days before the first whole window (25 January 2021) fall out, and a coin's first three readings. The loss weeks of neighbouring drawn days touch but never overlap; the two days of an old block share six of seven days of loss.

**Who brings them.** Two groups, apart: (a) addresses that moved two or more coins in any window known by then; (b) **everybody else. (b) decides,** as the head said: the money of the people seen is too small, so a far larger crowd must do the same. (a) is shown beside it and opens nothing.

**Separate cases.** Up to 218 days and 50 coins a day look like 10,000 rows. They are not: errors are taken by calendar month (44 of them), since days and themes hang together within a month; and losses come in some months only. By the invented prices 30 months count. The run prints the true number.

**The lines. The gate opens only if all four hold:**

| | Line | Why |
|---|---|---|
| 1 | owners' slope beside everything else: t at least 2.3, by months | more loss, more deposits. 2.3 and not 2, because t scatters by 1.2 to 1.3 without any effect |
| 2 | above 95 of 100 maps by lot (1,000 draws: names of the coins exchanged within thirds of size, each wrong map lasting as long as the true one) | it is this map, not any |
| 3 | **a true 80% more from the highest fifth than from the lowest; the program must read 73%** | the size a push needs, below. 73% is what it reads in the middle case when 80% is true |
| 4 | at least 12 months that count | else it hangs on two or three crashes |

**The size a push needs.** Each side of the later book must be moved by its cost, 0.15%, so the two fifths by 0.30%. Push = swing x root of (deposits over trade), all deposits sold. In the old blocks a coin swings 5.8% a day and everybody's one-way deposits are 0.43% of the usual trade. If the extra deposits go on for the whole week, the highest fifth must bring **80%** more than the lowest; if for one day only, 4.7 times as much. The kinder reading is the line, and it is **needed, never enough**: a week of selling after d would mean that the rule buys into it. An open gate does not say that the push is large enough; a later plan would have to show how long the extra deposits last. A pass in lines 1 and 2 with a smaller size means: people sell linked coins, too weakly to trade. That ends the round like a miss.

**Trial on invented prices and deposits** ([program](../../../../../../scripts/research/center/cross_asset/r10_gate.py), [figures](../notes/cross_asset-r10_gate_trial.txt); real days, coins and map; scatter and floor of deposits as in the old blocks; coins of a theme alike in level, swing and busy days; 40 worlds each, line 2 on 20):

| Truth | Line 1 | Line 2 | Size read: 10th, middle, 90th | Lines 1 and 3 |
|---|---|---|---|---|
| nothing | 2 in 100 | 5 to 10 | -4%, 0%, 5% | 0 |
| owners, 80% | 100 | 100 | 65%, 73%, 80% | **48** |
| owners, 100% | 100 | 100 | 82%, 90%, 99% | **100** |
| people sell a coin because its THEME lost, 80% | 88 | 100 | 9%, 15%, 23% | 0 |
| the same, 300% | 100 | 100 | 28%, 40%, 52% | 2 |

**What the lines cannot do.** Lines 1 and 2 do not tell owners from themes: a sale because of the theme passes them nearly always. Only the size keeps that out. So if 1 and 2 hold alone, the words are "linked coins", not "shared owners". In the trial the owners keep 92 to 96% of their movement beside the price links; if the run shows more than 90% too, "beside the price links" carries little weight.

**"Everybody else" is not a crowd of owners.** In the old blocks 17% of the one-way dollars come from addresses on the growing list of many-coin people, 68% from addresses that show one coin only. In the middle case one sender brings 54% of this group's dollars. The run prints the number of senders beside the lines.

**Odds that it opens: under 1 in 50.** The two fifths stand about 3.3 points of loss apart (I had written 6% for gains and losses together; losses only is about half). 80% more deposits from 3.3 points means that 10 points lost elsewhere bring six times the deposits. And what is known points the other way: on the 48 old days coins that had RISEN in the past week got more deposits (rank correlation 0.14, t 5.5; `events_flow-r05_all_days.txt`).

**When.** Past prices of the drawn weeks are needed, so after the look of `events_flow-r10` and on the head's word. The program refuses before. It needs `deposits.parquet` of that round and the map's people made anew from the full load; the map's lines are not asked again. Run once, a minute or two. It prints the owners' figures only, no slope of the other parts. Tried end to end with an invented price table; four tests hold that nothing of d or later enters (`test_r10_gate.py`).

## The skeptic (on the plan)

[Seven findings](../notes/cross_asset-r10_skeptic.md): **stands with these limits.** No harmful look-ahead, no false opening in 420 worlds without effect.

| Finding | Done |
|---|---|
| 1 It can hardly open; a known figure points the other way | odds and figure on the page; the head decides whether to run |
| 2 80% needs a week of selling, into which the rule would buy | "needed, never enough" |
| 3 The program reads a true 80% as 66 to 73% | line stated as read: 73% |
| 4 The invented world was too easy, t scatters too much | world made harder, earlier owners' readings taken out, t 2.3 |
| 5 "Everybody else" speaks for themes | wording of a pass fixed, senders printed |
| 6 Dollars at the price of the end of d; list of d | both set back to d-1 |
| 7 Price links are a weak rival in the trial | words bound to the share the run prints |

## My advice after the skeptic

**Close without running it.** I proposed this gate. Worked out, it asks for a size nobody has reported, and its two likely answers (no link; a link too weak to trade) both end the round. What speaks for running it: two minutes, no closed year, no download, and a clean "no" to the chain's first link. It would change no decision.

## Feedback of the head

**Closed on 1 January 2027, before the gate ran.** I approved the gate and take it back: it was my wish to ask the chain's first link, and worked out it cannot change a decision.

- **Good:** lines before figures; invented people with and without a map; the lead attacked the own find (themes, little money) and advised against the own proposal. The map itself is the cleanest thing we have made from the chain: steady for a year and a half, the same with other people.
- **Weak:** the figure of round 5 that points the other way (0.14, t 5.5) lay in the files and came only with the skeptic. Known figures on the same data belong into the first report. The bill "how much must be pushed, by whom" could have stood before the map: it needs four saved numbers.
- **What it does not say:** that owners' losses never push a coin. We did not ask. We say that the people we see are too few to pay for it.
- **Where next:** not here. The map may serve one day to spread risk over coins with different owners; no round for that alone.

