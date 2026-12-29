# models-r04: the confirmed coin rule on coins that Binance does not have

Stage: `result_review`, handed in 29 December 2026. Opened on 29 December 2026. **Up to the section "Results" no return of a rule on these coins has been computed or looked at.**

## What I change after the last feedback

1. **No shared file is touched** (the depot's lock caught one last time). New code lies in files of its own, `scripts/research/center/models/r04_*.py`.
2. **Rehearse against the real server first:** whether an exchange serves contracts that ended is asked with names of ended contracts, not read from its documentation.
3. **A table of chances names the plan it belongs to.**
4. Count before method: if the number of coins falls below the rule's own floor of 20 a day, the round ends there.

## Searches in the desk's memory

Bybit perpetual, Hyperliquid, coins other exchange, Bitget, second exchange ranking coins, new listings short, perpetuals without spot, coins never ranked, small perpetuals ranking, new perpetual. No earlier test ranked coins that Binance lacks. Near: `coin_premia`, `cr_two_venues`, `cr_new_perp_short`.

## The count

**Too few coins.** The rule needs 20 a day. Contracts at least 30 days old, dollars a day as the middle of 30 days, ended contracts included unless said otherwise.

| Coins a day without a perpetual at Binance | At 5 million: middle, most | At 1 million: middle, most | Days with 20, at 5 and at 1 million |
|---|---|---|---|
| Hyperliquid, May 2023 to 2024 | 0, 1 | 0, 2 | none, none |
| Hyperliquid, 100 Mondays of 2025 and 2026 | 1, 3 | 1, 5 | none, none |
| Bitget, 27 December 2026 (one day, living contracts) | 1 | 2 | none, none |
| HTX, 29 December 2026 (one day) | 0 | 0 | none, none |
| Bybit, 2021 to 2024 (only names Binance also listed) | 1, 12 | 8, 26 | none, 7% |
| All stored sources together, 2021 to 2024 | 3, 18 | 10, 28 | none, 8%, all from July 2024 |

- **Why:** nearly every coin with volume has a perpetual at Binance. Hyperliquid has 112 to 188 living contracts, but only 4 to 15 of them without one.
- **The figures of 2026 are at most.** Our list of Binance lacks 241 contracts first seen since December 2025: perpetuals without a spot pair, nearly all on shares, which `config/crypto_archive.yaml` leaves out on purpose; the depot reads the exchange's list anew at every run. Two of Bitget's four names above 0.5 million (O and CT) stand there under the same ticker; then Bitget's count is 0, 0, 1 and 2 at 5, 2, 1 and 0.5 million.
- **Bybit is no way out.** Its file was asked only for names Binance had listed by the end of 2024, so a coin stands in it because Binance took it later or dropped it. At 1 million 73% of the days belong to coins that came to Binance later. Its true number is higher and unknown; no new request is allowed there.
- **Not known:** Bitget's past years and whether it serves ended contracts. `api.bitget.com/robots.txt` answered 403 and nothing more was asked. Bitget's own count of today came from the desk account's cache of 28 December: the 160 most traded of its whole list, down to 0.04 million a day.

## The head's five questions

1. **Source.** Only Hyperliquid serves ended contracts under terms we may use, and it is empty of such coins. HTX refused 28 of 30 ended names. OKX, dYdX and Kraken's futures need the owner; the others are closed or gone (`notes/models-r04_sources.md`). **Signals:** Hyperliquid has five of eight (funding, momentum, volatility, largest day, open interest); account ratios and the buyers' side exist only at Binance. The learned models cannot be built: their inputs are Binance's spot and positioning.
2. **Independence.** No coin in common with the depot by construction. The changes of these coins less the day's mean are not linked with each other (to 2024). Five coins are no breadth all the same.
3. **Costs.** Half-spread at Hyperliquid at 1 million a day: 8.1 bp without Binance (178 coin-days), 1.6 bp for coins on both; fee 4.5 bp. Had there been a test, an unmeasured half-spread would be charged 20 bp, as in the parent.
4. **Chances** (one-sided p of 0.05; 5 in 100 is chance alone), book of the rule's form with 20 such coins, swing about 43% a year:

| True return a year | 22% | 15% | 7.5% |
|---|---|---|---|
| All stored sources, their 120 days | 9 | 8 | 6 |
| 20 coins, two years | 18 | 12 | 8 |
| 20 coins, five years | 30 | 19 | 10 |

   **The sample cannot tell 7.5 from 0.** That would take about 200 years with 20 such coins. For Hyperliquid alone the rule would stand empty on every day.
5. **Unseen years.** Of these coins no price of 2025 or 2026 was ever opened here, only funding and dollars of 100 Mondays. It does not help: there is nothing to rank.

## What the count showed instead

The confirmed rule ranks only coins that trade enough on Binance *spot*. Most perpetuals at Binance do not. Middle day of a quarter, perpetual at least 5 million dollars a day and 60 days old:

| | 2024 | 2025 | 2026 |
|---|---|---|---|
| Ranked by the rule | 99 to 140 | 88 to 144 | 34 to 55 |
| Not ranked **that day**, and not among the 60 of `coin_neutral` | 88 to 116 | 140 to 190 | 83 to 135 |

**Correction (skeptic, 29 December):** I first called these "coins the rule never ranked". That was wrong. They were not ranked *on that day*: 68% of the coin-days of 2025 and 2026 belong to coins the rule ranked on other days of these years, only 9% (about 12 coins a day) to coins never on either list. New are the coin-weeks, not the coins.

So what can still be asked lies at the same exchange, with all eight signals and no download. **It runs against the head's fixed point** that Binance's 2022 to 2026 is not asked again; whether days on which the rule left a coin out are "spent" is his decision. No return of them was looked at. The count was recomputed later (below).

## Ideas and decisions

1. `ml_coin_week_rank_elsewhere`: **the lead advises to reject it, too few coins.** Odds of a meaningful yes below 5 in 100.
2. `ml_coin_week_rank_unranked`: only if the head lifts his fixed point for coins the rule never ranked. Yes 20, not shown 50, against 30 of 100. The eight signals alone made 5.9% a year in the parent's read; at 7.5% the chance to see it is about 24 to 28 in 100.

*Not proposed:* the same coins with another exchange's prices. `coin_exchanges.md` shows Bybit and Binance 0.2 bp apart in the mean for Bitcoin; it would test the data, which nobody doubts.

**Decisions of the head, 29 December 2026:** `ml_coin_week_rank_elsewhere` rejected, too few coins. `ml_coin_week_rank_unranked` approved as a pre-registered test in two steps; the fixed point is lifted "for coins the rule never ranked" (his words rest on my wrong wording, see the correction above; his rule for the list, "not ranked by the parent at that decision", is what is built).

## The plan of the test

[`prereg/ml_coin_week_rank_unranked.md`](../../../../next-level/prereg/ml_coin_week_rank_unranked.md), settings `config/research/ml_coin_week_rank_unranked.yaml`. The inputs were counted first, without a price (`r04_unranked_data.py`): half-spread, funding, open interest and account ratio are there; the top traders' ratio is missing in most of 2022.
**Chance to pass everything** at a true 7.5, 15 and 22% a year: 15 to 25, 48 to 74 and 80 to 96 of 100, by the swing of the read (8 to 12%). At 15% and the likeliest swing of 10% it is 60; at 12% it is just under one half. A rule without any effect passes step 1 in 37 of 100 cases.

**The skeptic** (`notes/models-r04_skeptic_plan.md`): "freeze after these lines, and only once the head has seen fault 1". Nine faults, all worked in: the wording above; A17 closed (a variant, never Passed); the regression on the parent's books cannot show how much is the old yes; the depot's expectation moves by a formula, not by a word; step 1 is noisier than I had put it. Second look: "do not freeze yet", because a repeated step 1 could have opened the read after a STOPPED. Mended with a test, as were a wrong cost figure and four sentences. **He has not seen these last repairs.**
**The checker's readings** (`notes/models-r04_checker_readings.md`): 20 sentences with two readings; the plan answers each that can change the result. He recounted the list: my first table had counted one day too few of the seven.
**The program** (`notes/models-r04_quant_build.md`): gives the parent's published known part of 2022 to 2024 (30.6258% a year) exactly. On 200 empty made-up markets a p of 0.05 came in 6 (10 expected); a planted 15.5% a year was found as 15.5% before costs. 49 tests.

## The recomputation of the count

`rc-checker`, own code, before he opened our figures (`notes/models-r04_checker.md`): **the counts agree**, apart from one day at 2 million, once age and size run on through a renamed contract. In his own first reading 100 days instead of 120 have 20 coins at 1 million. He demanded the word "stored source" and found the 241 contracts missing in our list.

## Results

**`ml_coin_week_rank_unranked`: STOPPED after step 1** ([result page](../../../../next-level/results/ml_coin_week_rank_unranked/RESULT.md)). -9.0% a year after costs in 2022 to 2024, largest loss 42.2%, fully paid; -0.5% without 2022. The plan asked for more than zero in both. -4.2% before costs. The shorts lost. The read is not made.
The eight signals made about 15% a year in the same years on the coins the rule did rank. A repetition on other coin-days, the only one we could make, failed.

**The skeptic** attacked the plan, not the result (not asked for after a stop). **The recomputation of step 1:** same coins at all 492,652 places, daily correlation 0.9999999, same word (`notes/models-r04_checker_step1.md`).

**Found on the way, and it concerns the running depot:** the rule opens nothing with fewer than **25** coins, not 20 as our plans say. The frozen function also asks for five in each fifth, and the depot picks with the same function (`quantdesk/coin_rank/decide.py`). Only 31 to 35 coins qualified lately. The plan of the looks calls a look undecidable when fewer than 20 coins stand at a tenth of the decisions; it is frozen and does not know the 25.

## Lessons

- *A count by day is not a count by name.* "Never ranked" was read off a daily table; counting names would have shown it in a minute. The skeptic did.
- *Read the test output before saying "green".* I told the skeptic so too early and had to take it back.
- *Ask the function, not the sentence.* The floor of 25 stood in the code through four plans.

## What the next round should do

1. **No further look for the rule on more coins**, neither at other exchanges nor on the days left out, unless a list of all contracts of a large exchange, ended ones included, becomes free to use.
2. **For the depot:** its choice is not widened. By the plan we expect about 6.5% a year of it instead of 7.5%. The number of coins against 25 should stand beside it.
3. January: the fit of 1 January 2027 runs by itself; the program of the look is still to be written (`models-r03`).

## Feedback of the head

**29 December 2026, `useful_negative`.** STOPPED, as the frozen plan says: -9.0% a year in 2022 to 2024, largest loss 42.2%, -0.5% without 2022. No unread year was touched. The confirmed rule cannot be widened, neither with coins of other exchanges nor with the days it leaves out.

- **Good.** The team corrected the sentence my approval rested on, before the freeze and at the top of the plan. What a yes, a no and a stop would mean for the depot stood there beforehand, so nobody can argue about it now. The second person agreed at every one of 492,652 places.
- **The most useful find is beside the question:** the rule needs 25 coins and not 20. I tried the frozen function at its edge: 24 coins give nothing, 25 give five a side (`least_group: 5`). The plan of the looks is amended before its first judged day, the depot's page and its description on the site say it, and the count belongs beside the depot.
- **What I take from the result.** The same eight signals made about 15% a year on the coins the rule ranked and lost on the days it did not, in the same three years. Either they need coins with real trade on the spot market, or their record on just those coins flatters them, because they were found there. The second reading is the one that costs us something: the depot's fair expectation goes to about 6.5% a year.
- **My part in it.** I approved "coins the rule never ranked" on a count by day without asking for a count by name.
- **Where not to look:** any other cut of this list, 2024 alone, new contracts alone, one side alone.
- **Where next:** the department keeps the January fit and the program of the first look, which has to stand before 31 December 2027. No round on coins before that.
