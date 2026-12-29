# models-r04: the confirmed coin rule on coins that Binance does not have

Stage: `scouting`. Opened on 29 December 2026. **Counts only: no return and no performance figure of any rule on any coin of another exchange has been computed or looked at.**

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
- **The figures of 2026 are at most.** Our list of Binance lacks 241 contracts first seen since December 2025. Two of Bitget's four names above 0.5 million (O and CT) stand there under the same ticker; then Bitget's count is 0, 0, 1 and 2 at 5, 2, 1 and 0.5 million.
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
| Never ranked, and not among the 60 of `coin_neutral` | 88 to 116 | 140 to 190 | 83 to 135 |

So the repetition on other coins that this round looked for lies at the same exchange, with all eight signals and no download. **It runs against the head's fixed point** that Binance's 2022 to 2026 is not asked again; whether coins never ranked are "spent" is his decision. No return of them was looked at. This count is the lead's own and not recomputed.

## Ideas and decisions

1. `ml_coin_week_rank_elsewhere`: **the lead advises to reject it, too few coins.** Odds of a meaningful yes below 5 in 100.
2. `ml_coin_week_rank_unranked`: only if the head lifts his fixed point for coins the rule never ranked. Yes 20, not shown 50, against 30 of 100. The eight signals alone made 5.9% a year in the parent's read; at 7.5% the chance to see it is about 24 to 28 in 100.

*Not proposed:* the same coins with another exchange's prices. `coin_exchanges.md` shows Bybit and Binance 0.2 bp apart in the mean for Bitcoin; it would test the data, which nobody doubts.

## The recomputation

`rc-checker`, own code, before he opened our figures (`notes/models-r04_checker.md`): **the counts agree**, apart from one day at 2 million, once age and size run on through a renamed contract. In his own first reading 100 days instead of 120 have 20 coins at 1 million. He demanded the word "stored source" and found the 241 contracts missing in our list.

## What the next round should do

Nothing on other exchanges, unless a list of all contracts of a large exchange, ended ones included, becomes free to use. For the depot: its choice cannot be widened with coins from elsewhere.

## Feedback of the head
