# cross_asset-r10: coins that share their owners

Stage: ideas_review. Opened 1 January 2027. Lead: `rc-lead`, alone. No return and no price change of any coin was computed in this round; 2025 and 2026 stay closed.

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

## Feedback of the head

*(open)*
