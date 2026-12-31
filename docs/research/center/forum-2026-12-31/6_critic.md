# 6. The critic: why this desk finds nothing

**In short.** On made-up data the rule book keeps about 15 of 100 truly good rules and none of 100 worthless ones. It avoids one mistake and does not count the other. But a softer rule book pays only on ground that holds something: on poor ground every rule book earns next to nothing. So the choice of ground comes before the choice of gate, and this desk has mostly dug one field, the US market.

## 1. What happens to a good rule here

Program: `critic_sim.py`. The chain: count (60 chances in 100 at half the stated size), one look (one-sided 5%, above zero at double cost), later years by A17 (ratio 0.75; 0.5 at double cost; half of the earlier one). Kind to the desk: half the stated size is taken as the truth. My guesses: a case costs 3% of its swing; how many ideas are true; 3 in 10 worthless ideas were found on the very years of the look.

**One rule, true Sharpe ratio after costs. Kept, of 100** (coins 4 + 1.9 years / minute bars 5 + 5 / daily shares 22 + 5):

| True ratio | 50 cases a year | 200 | 1,000 |
|---|---|---|---|
| 0.7 | 4 / 6 / 41 | 3 / 4 / 27 | 1 / 0 / 1 |
| 1.0 | 23 / 34 / 71 | 21 / 28 / 57 | 8 / 6 / 9 |
| nothing there | 0 | 0 | 0 |
| **100 ideas, five rule books** | **15 true, 7 of them good** | **5 true, 2 good** | **15 true, half die at once** |
| Desk today: good kept; points a year | 15%; 1.4 | 14%; 0.4 | 15%; 0.4 |
| Without the count | 22%; 2.0 | 22%; 0.5 | 22%; 0.5 |
| Without the count, later years only above zero | 51%; 4.6 | 50%; 1.1 | 51%; 0.6 |
| Small stakes, moved with all evidence | 94%; **5.3** | 94%; **1.5** | 73%; **1.2** |
| Small stakes, days to come only | 75%; 1.8 | 75%; 0.3 | 39%; 0.8 |

Points: above T-bills on the whole account, five years ahead, stakes of at most a tenth with 15% swing. "Good" is 0.7 or 1.0.

**What it says**
1. **The count looks at no evidence.** At a given yearly ratio, more cases do not help it; only years do. A true 0.7 needs 7.4 years. So on coins and minute bars one passes only when its source overstates. The larger loss comes later: the bar of 0.75 in two to five years turns away more good rules than the count does (22 kept against 51).
2. **Double cost kills the busy rules.** A true 1.0 with 1,000 cases passes the later years in 16 to 27 of 100 tries, with 50 cases in 64 to 71. Yet the third look at cycle 4 asks for "many cases". Double cost made sense while costs were assumed.
3. **Empty hands prove little.** From 100 ideas of a rich ground the desk would still find no good one in about 35 of 100 worlds.
4. **Against me:** the moving weights know my mix of true and false. On poor ground where worthless rules lose only 0.1 a year they earn -0.2 points a year and hold 22 of 100 worthless rules; the desk's chain earns +0.2. There the hard gates are right. It also gives each idea its own years, while real ideas share them.

The desk half knew: `x_bar_power_simulation` and `bench_calibration` found the older bar rejecting most true effects. A17 softened the end of the chain, but the count stands in front.

**The desk's own proof.** `ml_coin_week_rank`, first version: STOP, "the read stays closed". Its plan had computed that a true ratio of 1.0 clears that gate in 9 to 16 of 100 cases. The owner overruled it ("zu knapp an der Hürde"). The second version is the center's one confirmed find, and before the read CONFIRMED stood at 11 in 100.

**Gates that earned their keep**
- **Unread years.** `mo_results_auction_short`: +11.9% a year, then -18.1%. No softer book may drop this one. The count would have stopped the rule too (17 in 100 at half size), but blindly, as it stops good ones.
- **Blind recomputation, error hunts, lag 1, vanished companies** (`best_stock` lost its word by them). They cost no good rule.
- **The comparison that hurts**, and **measured costs**.

**Gates that did not:** the count as a veto; double cost where cost is measured; the head's estimate as a last word. Of 132 cards 100 were rejected, 30 tested, 2 wait. By a rough word count 46 rejections lean on chance or sample, 44 on cost or small money, 26 on an estimate or missing source (overlapping). I found no check of how good these estimates are.

## 2. The search is biased

Of 325 entries about 233 are US, 36 coins, 2 European shares (sorted by key words). Never entered as a ground of its own, by my searches of the knowledge base and the catalogue:

| By | Entered | Never, or only by reading |
|---|---|---|
| Market | US, large coins, futures to 2024 | single shares of India, Brazil, Korea, Poland, Taiwan; Japan only as survivors in a replication |
| Horizon | a day to some months | two to five years with few decisions (three entries) |
| Information | prices, dates, accounts, positions | **the content of text** read by a language model |
| Holder | somebody who forecasts or trades against a hurried seller | somebody **paid for supplying**: liquidity, loans, stand-by; and the buyer of rare large gains |

And one habit: one mechanism, one team, one round, one verdict: the dearest way to draw a lot.

## 3. What the finds have in common

- **They are mixtures or crowds of small bets.**
- **Two of the coin finds came after maps, not from a single idea.** `crypto_map` (154 price tests, one narrow pass) and `crypto_models` (learned rankings, verdict "no proposal") lie before the coin trend and the week ranking. What changed was the **holding**: seven days instead of daily; 5.6 of the 10.4 points between it and the failed `coin_neutral` book are lower costs.
- **The ground was young.** Coins gave three of the five Passed entries.
- A faster search: a new ground, all simple rules at once, several holding times, the mixture as the one claim.

## Method 1: tickets instead of verdicts

1. Every rule that is free of errors and whose expected gain is three times its measured cost gets a frozen ticket and a small simulated stake. Stakes move each month by all evidence, unread and coming days counting full, the years that chose the rule a quarter. **The one claim tested is the whole book**.
2. *Nearest:* `models-r09` (near misses held together, -0.8 points), `ml_signal_crowd` (0.73 before costs, nothing after), `learned_weights_v2`, `x_paper_stop_rules` (a sequential test of one book leaves 41 to 65% undecided after ten years). *New:* the cost rule stands at the door, grounds are mixed, stakes shrink instead of rules being judged, and the book is judged. A book like the rich case (ratio 1.4) is seen in three years in about 80 of 100 cases, a single rule of 0.7 in about 33.
3. *25,000 dollars:* 5.3 points are 1,300 dollars a year, poor ground 360. Honest: 300 to 650. Largest loss perhaps 8 to 10% (guess). That is no high return; stakes in coins would about double both.
4. **Evening test:** which world do we live in? Take the figures already in `registry.csv` (1,399 locked rows, 50 candidates), one headline row a candidate, less its yardstick, and fit the share of true rules and their size. No new return. If the fit puts under 5 in 100 at 0.7 or more, the ticket book is dead on our present grounds.
5. *Against it:* `models-r09` is a fair warning, and in the poor world the book loses.

## Method 2: the ground first, then the rule

1. Before any idea, ask how rich a ground is: run some 30 simple, frozen rules together at two or three holding times and look at the **whole spread of results against chance**, never at the best. If more rules work than luck allows, go in and hold the mixture; if not, leave. Money may be left where few programs look.
2. *Nearest:* `crypto_map`, `masters-r08` and the search of 300 ideas: all on known ground, and they picked winners. *New:* the ground is the claim, tested on half the names and years and confirmed on the other half. Chen, Lopez-Lira and Zimmermann ([arXiv 2212.10317](https://arxiv.org/abs/2212.10317), abstract and search summary) mined 29,000 ratios: what passed kept about half its strength, as much as published ideas.
3. *25,000 dollars:* unknown, and I will not invent a source. If a mixture reaches a ratio of 0.8 at 15% swing: 12% a year, half of it 6%, 1,500 dollars; largest loss 25 to 30%.
4. **Evening test:** Brazil. The exchange offers yearly files of all traded shares [since 1986](https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/). Terms first. Then count, without a return: shares traded daily by year, whether vanished names are inside (likely, since the files list each day's trades; unconfirmed), and trading costs. Dead if fewer than 100 shares trade enough, or a round trip costs over 0.6%.
5. *Against it:* prices there are not adjusted for dividends or splits, interest is high, short sales are hard, and one Brazilian study says costs eat much of momentum (search summary).

## Method 3: test the judges

1. Nobody measures how many good ideas the desk throws away. Slip made-up cases with a known answer among the real ones, and score every estimate ("24 in 100", "1 in 30") against what came.
2. *Nearest:* `bench_calibration` and `x_bar_power_simulation` tested formulas. *New:* it tests people and agents, the head's estimate included.
3. *Money:* only through the others. If the kept share of good ideas rose from 15 to 50 of 100 on rich ground, the table says 3 points a year, 800 dollars; on poor ground 0.7 points.
4. **Evening test:** 20 made-up hand-ins (six good, two of each number of cases) with count, costs and yearly results, judged by a head who knows that plants exist but not which. If he keeps four of six and at most one worthless one, my complaint is wrong. Plants never enter the knowledge base.
5. *Against it:* made-up cases lack the smell of real ones, and it costs evenings.

## First step for tomorrow

The fit of Method 1, point 4. It needs no new data or return, and it decides between the other two: rich ground, change the gates; poor ground, keep them and move.

**Three sentences for the handbook, whatever comes:** the count ranks ideas and no longer kills them; where cost is measured, the upper end of the measurement replaces double cost; unread years stay sacred.
