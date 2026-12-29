# crypto-r05

Started 29 December 2026. Lead: `rc-lead`. Stage: scouting. Question of the head: do coins that the crowd of small accounts holds long fall behind the others over the next week, by enough to pay after costs?

## What I change after the last feedback

- **A checker for the count that decides.** Round 4 stood on one program. Here the rank correlations of point 3 are recomputed with own code, from the raw files and not from the desk's panel.
- **Measure and line fixed before anything is counted** (next section, written 13:45 UTC on 29 December, before a holding of this set was opened by this department).
- **The line stands on what a rule holds** (lesson 55): the measure is compared in the form in which it would rank, not on its best day.
- **Nothing outside the approval.** Holdings, published ratios, funding, open interest and dollars traded are read; no price and no return, and no holding is joined to one.

## What the memory says

| Entry | What it says for this round |
|---|---|
| `crypto_map` B4 | accounts long: the more, the worse (-63 bp in 7 days); without the most extreme 1% of coin moves -7. "Not shown" |
| `crypto_models` | few accounts long and top traders against all: 19 bp a day between best and worst fifth on 2022 to 2024, the two strongest simple signals, before costs |
| `coin_neutral`, `ml_coin_week_rank_v2` | both are among the eight signals read in 2025 and 2026: 5.9% a year when held a week, Sharpe ratio 0.45 |
| `ma_gmx_against`, `ma_gmx_follow` | following or opposing accounts by their past gain is closed |
| `ca_money_of_winners` | rejected with it; its count says that the ten largest hold 60 to 64% of a coin's money |

Searches: accounts long; crowd; small accounts; retail; positioning; hyperliquid; top traders; open interest; leaderboard whales. No earlier card asks this question.

## The measure, fixed before the count

**Main form, `one vote`.** Every account has one vote a day. It is shared equally among the coins it holds (perpetuals on coins, not the markets with a colon). In a coin the vote counts in full from the coin's middle holding on, and in proportion below it.
Weight of account a in coin c = min(1, size / median size of all holders of c that day) / number of coins a holds. **Crowd = (weights long - weights short) / all weights**, mean of the three pictures of days d-2, d-1, d. The four addresses of the exchange's own vault are left out. High = the crowd is long = sell.

- *Why one vote:* the payer is a private buyer who chases a story. He holds a few coins. A program that holds a hundred would be counted a hundred times by heads.
- *Why the cap at the middle holding:* the ten largest hold 60% of the money and must not decide; forgotten crumbs and many tiny addresses of one person must not decide either. The middle is the coin's own, so no price is needed.
- *Why three days:* the two published ratios were used that way in every earlier test.

**Second form, `by heads`:** accounts long over accounts short, each counted once, crumbs too, logarithm, three days. It is the twin of Binance's published ratio and separates "another way of counting" from "another exchange". There is no third form.

**What I would drop it for, in this order:** fewer than 20 coins a day; two random halves of the accounts do not rank the coins alike (then it is noise); rank correlation above about 0.8 with a published ratio, funding or open interest; a crowd that hardly changes over months (then it is a bet on a few names and not on 64 weeks).

**Time.** Picture 00:00 UTC, file out by 02:00 at the latest, fill a full hour later as in the confirmed rule: **03:00 UTC**.

## Definitions of the count, for quant and checker alike

- **Day d** = the picture of day d, 00:00 UTC. Everything of Binance is what was known at that moment (day that ended at 00:00).
- **Names.** Only perpetuals on coins (no colon in the name). `kX` at Hyperliquid = `1000X` at Binance; otherwise ticker + `USDT`, renamings and double tickers as in `scripts/research/center/models/r04_names.py`; list of pairs in the note, doubtful ones named. Not a coin: `not_a_coin` in `config/research/crypto_base.yaml`, gold tokens, stable coins, indices.
- **Liquid at Binance:** median dollars traded a day of the perpetual over the 30 days before d at least 10 million, at least 60 daily bars, traded on the day before d. Beside it: 5 million; and the coins the confirmed rule itself could rank (`nl_results/center/ml_coin_week_rank_v2/read/forecasts.npz`: `times`, `names`, `m`, `i` only, decision of 00:00 UTC).
- **Enough accounts:** effective votes, (sum of w)^2 / sum of w^2, at least 100. Beside it 50 and 200.
- **Set of day d** = both conditions, measure present on three pictures.
- **Compared with**, all at the same d: (a) log of accounts long over short, all accounts, `count_long_short_ratio`, mean of 3 days; (b) log of top traders' ratio by accounts (`count_toptrader_long_short_ratio`) less (a), mean of 3 days; (c) mean daily funding at Binance, 7 days; (d) the same, last day; (e) Hyperliquid's own rate in the picture; (f) log change of open interest in coins at Binance, 7 days; (g) log of open interest in dollars (`sum_open_interest_value`); (h) (g) less log of the 30-day median of dollars traded. (i) log ratio of the top traders by money (`sum_toptrader_long_short_ratio`).
- **Correlation** = Spearman between the coins of the set, day by day; reported as mean, middle, tenth and ninetieth percentile over days, by quarter, and again without the 5 largest coins. The line of 0.8 is put to the **middle of the absolute daily correlation of the main form**, and also to the figure cleaned of noise (divided by the root of the measure's own split-half reliability).

## The five answers

Code `r05_crowd.py`, `r05_power.py` (quant), `r05_check.py` (checker), `r05_age.py` (lead); output in `notes/crypto-r05_*`. No price and no return of 2025 or 2026 was opened, no holding joined to one.

**In short: the measure exists, is no noise and is new. What there is cannot decide it, and being new it also loses the only evidence that spoke for it.**

**1. Coins a day: enough.** 63 on the middle day, 45 on the worst (11 October 2025), never under 20; a fifth is 12 coins. By month 56 (August 2026) to 80 (October 2026). Of the coins the confirmed rule could rank 43, on the worst day 24. Coins without a market on Hyperliquid hold 3.8% of the dollars.

**2. What the crowd looks like**

| | One vote (main form) | By heads |
|---|---|---|
| Accounts in the middle coin | 1,491 (end of 2025) to 2,139 (end of 2026) | the same |
| Still there on the same side after 7 days; 28 days | 61 to 64%; 40 to 47% | 68 to 71%; 48 to 54% |
| Share of accounts with one coin; with more than 20 | 69%; 2% | 26%; **33 to 41%** |
| Crowd net long | on 96% of coin-days | 56% |
| Order of the coins after 7, 28, 91 days (rank correlation) | 0.82, 0.70, **0.58** | 0.66, 0.37, 0.26 |
| Spread between coins that is the coin's own fixed level | **56%** | 30% |
| Traded a day; cost a year (5 bp and 1.8 bp half-spread, an average to 2024) | 10.4%; 2.6% | 11.7%; 2.9% |
| Two random halves of the accounts rank alike | 0.88 (lowest day 0.78) | 0.98 |
| Order left when every group of like addresses counts once | 0.88; 0.74 at the end of 2025 | **0.69** |
| the same with addresses that opened and closed together over 28 days | 0.86 | **0.55** |

- **How small:** the middle holding is 0.0015% of a coin's open size; the smaller half of the accounts holds 0.2% of it.
- **Fleets of addresses exist.** Groups of 200 to 350 hold exactly the same coins on the same side. They are 4 to 5% of the votes, but in the most affected coin of a day 22 to 37%. One vote for each account weakens them, counting heads does not. One hand with different sizes and days cannot be seen, nor a hedge held elsewhere.
- The crowd turns slowly: cheap, but **21 coins hold half of all seats.** It is in good part a standing bet on certain names. I had fixed no number for "hardly changes over months"; at 0.58 I call it a weakness, not a stop.

**3. Is it new? Yes. The line of 0.8 is nowhere near.** Middle of the absolute daily rank correlation, main form; both programs give the same to two decimals:

| Accounts long (a) | Top traders less all (b) | Funding 7 days; last day (c, d) | Hyperliquid's funding (e) | Open interest: change, size, over volume (f, g, h) | Top traders by money (i) |
|---|---|---|---|---|---|
| 0.10 | 0.24 | 0.19; 0.14 | 0.16 | 0.10, 0.09, 0.10 | 0.25 |

Cleaned of noise 0.25 at most. All nine together explain 14%; what is left keeps its order (0.72 after a week). By heads at most 0.31. The two forms among themselves only 0.43 to 0.45. Highest figure of any single quarter: 0.36 for the main form, 0.41 by heads.
Nor is it a list of young or small coins: age -0.18, dollars traded 0.07; contracts under a year old are 14% of the highest fifth and 10% of all.

**But new cuts both ways:**
- **Binance's record does not carry over.** Its crowd and this crowd are hardly related, coin by coin (0.06). What was seen there before costs is no evidence for this measure.
- **One known signal leans against the thesis.** Where the one-vote crowd is long, Binance's *top traders* are longer than all accounts there (+0.24), and that used to be a good sign for a coin. Funding leans for it (+0.19). By heads all three known signals point the way of the thesis, but heads count programs and fleets.
- **Two honest ways of counting "the crowd" give two orders.** So the claim hangs on the definition. I keep the main form; to change it now would be choosing.

**4. The chance to see it.** Swing of like books on the 63 largest perpetuals, 2021 to 2024, scatter only: ranked by accounts long 19.9% a year, by top traders less all 16.4, in random order 15.8. Chances in 100, one-sided p of 0.05:

| True gain a year after costs | 22% | 15% | 7.5% | A worthless rule shows 15% or more |
|---|---|---|---|---|
| **Days there are, to 30 November 2026 (427)**, swing 19.9 | **32** | **20** | **11** | 21 |
| the same, swing of random orders 15.8 | 44 | 26 | 13 | 16 |
| with one more year | 49 to 65 | 29 to 40 | 14 to 17 | 14 to 8 |
| with two more years | 62 to 79 | 38 to 51 | 16 to 21 | 9 to 5 |
| one new year alone; two alone (swing 19.9) | 29; 46 | 18; 28 | 10; 13 | 23; 15 |

Even with the swing of the confirmed rule itself in 2022 to 2024 (14.6%) the days there are give 49, 30 and 14.
**A single read can decide one thing only:** whether a very large effect is there (37 to 46% a year is seen in 80 of 100 cases). A no would say almost nothing. By my odds below a yes comes in about 6 of 100 cases and is then right in about one of four. Days to come help slowly: even two more years find 7.5% in only one of five or six cases.

**5. What is spent.** *Known in 2025 and 2026:* the average coin fell 83% a year (days added up), shorts paid, new contracts fell most, 10 October 2025; the form of the book; Binance's ratios inside eight signals (5.9% a year, Sharpe ratio 0.45). A read is thus not blind for the form or for "the crowd" as an idea.
*Unknown:* everything about this order of the coins, since the known signals explain 14% of it. Also whether it is **last week's return in other words**: that needs prices and could not be asked. Writers say private buyers buy after rises, so I expect a good part of it to be just that.

## What has been written

[Scout's note](../notes/crypto-r05_literature.md). No source found that ranks perpetuals by the positions of small accounts over days to weeks, none with costs, none that takes out funding and past return (SSRN is closed to us, so this is no proof of absence).
Against: over 82 coins from 2018 to 2022 net buying of all traders was followed by *higher* returns (+1.61% a week before costs, own note of round 1). What private traders lose on Hyperliquid is measured at two hours and is mostly fees and forced closing, which nobody on the other side at Binance collects (excerpt). Several vendors have sold small against large accounts since about 2025.

## Card, odds, advice

| Card | Who pays | Chance now at 22, 15, 7.5% | My odds |
|---|---|---|---|
| [`cr_crowd_heads`](../../../ideas/cr_crowd_heads.yaml) | private buyers who chase a story with a loan | 32, 20, 11 of 100 | 1 in 12 that it earns 7.5% a year or more after costs |

No second card: I know no other payer in these data that could be seen in 14 months.

**My advice: no read now; reject, and leave the days unread.** The count did not kill the idea, the arithmetic does: under 50 of 100 even at the full size, no source for that size, and the evidence from Binance does not apply.
- *Nothing has to run meanwhile.* The pictures lie in Amazon's archive and could be loaded later in one go, if the table goes on (another one was cut short in September 2026) and the key is kept.
- *What would reopen it:* a source with a size for small accounts between coins; or the wish to freeze the rule now and judge it once at the end of 2028 on all days together (62 to 79, 38 to 51, 16 to 21 of 100).
- *Option, no more:* as one part of a mix it needs less gain of its own, because it is nearly unrelated to the eight signals. That could only be a NEW rule for days to come beside the running ranking, never a change of the frozen one. A lead over the running ranking would be even harder to see.

## Who checked what

- The checker recomputed point 3, coins a day and the split half from the raw files, without sight of the quant's code: same figures to two decimals. **Not recomputed:** groups of addresses, turnover, staying, the swing of the books. The chances I reckoned again from swing and days: same.
- *Readings of my text that both had to choose* stand in the notes; none moves a figure by more than 0.04. The swing was measured with a fill at 01:00 instead of 03:00 UTC; for scatter that does not matter.
- I took the names of the coins with most fleet votes out of the note: it is public, and a fleet may be one person.
- **Slip of the scout:** one help page of arXiv read before that host's robots.txt. nber.org and drops.dagstuhl.de refused and are closed from now on.

## What the next round should do

Not this. If the department goes on, it needs a question in which the effect is large or the cases are many; a weekly ranking between coins with 14 months of data has neither.

## Feedback of the head

**29 December 2026, `not_decidable`.** No read, `cr_crowd_heads` rejected, the days stay closed.

- **Good.** The measure was fixed on the page before the count, tried on two halves of the accounts and against fleets of addresses, and recomputed from the raw files. The finding against your own card stands first: what is new cannot lean on Binance's record. My arithmetic gives the same chances (33, 20 and 11 in 100).
- **What it teaches.** I sent you because Binance's ratios had been strong before costs. The count shows that the two crowds are hardly related (0.10 and 0.24). A signal's record belongs to its definition.
- **Weak.** Two ways of counting the same crowd agree at 0.43. That is a warning about the word "crowd" itself, and it should have been the first figure on the card.
- **Kept:** the program of the count. It can be run on longer data unchanged.
- **Where next:** nowhere on Hyperliquid's accounts before there are two more years. The department rests.
