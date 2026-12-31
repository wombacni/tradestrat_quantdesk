# masters-r10: sit where the house sits

Opened 1 January 2027 on the head's direction (charter, "Round 10"). Step one only: the bill, no curve.

## What I change after the last feedback

- Round 9 rested on 50 rows from memory. Here every figure names its file or its source, and what is only a search summary or memory is marked so.
- Rules of a site are read before its first page. The scout broke this once (gauntlet.xyz, see "Conduct").
- The bar was fixed by the head before any figure: 4 points a year above bills after costs and after 3 points a year for total loss.

## Memory searched

`vault`, `pool`, `liquidity`, `counterparty`, `hedged`, `GMX`, `GLP`, `funding`, `carry`, `staking`, `lending`, `hack`, `stablecoin`, `market maker`, and others. No entry asks what the pool's holder earned. Nearest: `ma_gmx_follow` (same trades, the best traders followed, lost), `ma_gmx_against` (card, rejected: losers lose mostly fees), `coin_premia` (coin bought, perpetual sold: +4.8% a year above bills April 2021 to 2024, -1.8% in 2025 and 2026), `x_coin_venues` (funding between two exchanges).

## The risk first

The pool is a program on a chain. It can be robbed or stopped, and then the coins are gone while the short stays open. The rate below says about 3 in 100 pools a year lose a large part.

## The bill (version 2 of GMX; no curve computed)

Settings with the source of each: `config/research/ma_pool_house.yaml`. Code `r10_bill.py`, `r10_impact.py`, `r10_sum.py`. Output `notes/masters-r10_store.txt`, `notes/masters-r10_bill.txt`.
Of 25,000 dollars, fully paid: 16,667 in the pool, 8,333 as margin for a short of 8,333 (half the pool is coins).

| Year 2024, points a year | Bad | Middle | Good |
|---|---|---|---|
| Fees that reach the pool, of the pool | 8.8 | 11.9 | 16.2 |
| What the traders lose to the holder, of the pool | -1.7 | -0.4 | 6.0 |
| Pull of the changing mix, of the pool (assumed, not measured) | -1.0 | 0 | 0 |
| **Pool, on all the money** (two thirds of the sum) | 4.0 | 7.6 | 14.8 |
| Funding received on the short (Bitcoin and Ether, 12.5% on a third) | 4.2 | 4.2 | 4.2 |
| In and out, daily reset of the short | -1.0 | -0.5 | -0.3 |
| Bills given up | -5.2 | -5.2 | -5.2 |
| **Above bills** | 2.0 | 6.1 | 13.5 |
| **After 3 points for total loss** (line: 4) | **-1.0** | **3.1** | **10.5** |
| The same with the funding of 2022 and 2023 (5.3% a year) | -3.4 | 0.7 | 8.1 |

| Middle, by quarter, points | 2023 Q4 | 2024 Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|---|
| Fees, of the pool | 4.7 | 3.3 | 2.8 | 2.1 | 3.6 |
| Traders, of the pool | -1.5 | -0.8 | 0.5 | -0.1 | -0.1 |
| Funding, on all the money | 1.1 | 1.9 | 0.8 | 0.3 | 1.1 |
| After bills, costs and the loss charge | 1.1 | 1.4 | 0.8 | -0.4 | 1.3 |

- **Measured in the store:** 75.3 billion dollars traded August 2023 to December 2024. At the prices they got, the traders together lost 17.3 million. They paid about 20 million more than Binance asked (2.7 bp). So at fair prices they were about even: they lose fees and price impact, not bets. The impact goes to a separate pot, not to the holder (bad and middle reading); the good reading gives it all to him.
- **Not measured:** size of the pool (284 million on 6 January 2024, 422 at the year's end) and the borrowing fees. Both come from search summaries, and they decide the verdict: size alone moves the middle from 2.0 to 4.6.
- **Not billed:** GLP, the older pool. No first-hand figure for its size and fees by year; closed since July 2025.

**A second pool, JLP of Jupiter on Solana, 2024, rough:** fees 17, 27, 51% of the pool a year; after everything 0.3, 13.5, 33.5 points above bills. **One line is missing: what traders win beyond a daily hedge of their net position.** Up to 13.8% of the pool would leave the middle at the line. Against it: JLP stayed 57 points behind its own coins from 14 November 2023 to 16 June 2024 (Chaos Labs, 7 July 2024, read; the coins' rises quoted there for Bitcoin and Ether do not agree with our prices, so the 57 is weak too). The skeptic adds: the middle fees are probably too low (34% instead of 27), the costs too low, and a published gain of the traders of 3.7 million (January to August 2024) means alive if it is before fees and dead if it is after.

## The price of total loss

| | To end of 2024 | To end of 2026 |
|---|---|---|
| Pool-years, core of 8 pools / wider list of 16 to 17 | 15 / 30 | 28 / 59 |
| Pools that lost a quarter or more in one event | 0 | 2 to 3 |
| Rate a year | 0 (at most 10 in 100, 95% sure, 30 years) | 3 to 5 in 100 (range about 0.4 to 14) |

GLP, July 2025: 42 million taken, about 44 million handed back a month later. Ostium, July 2026: 24 million of 38 to 63 million, open. Drift, April 2026: more than half, not in the 59 years. Smaller: Lighter October 2025 (5 to 10%), HLP 2025 (1 to 2%). Start dates and sizes are mostly from memory, and small dead pools are missing, so the rate is too kind. What was not paid back comes to roughly 1 to 2 points a year of the pool: 3 points are fair, on all the money rather high.

## The comparison that hurts

Bills plus the plain funding trade, same dollars (12,500 in coin, 12,500 margin): 0.8 points above bills in 2024, -2.8 in a calm year. On record `coin_premia`: 4.8 a year in development (April 2021 to 2024), -1.8 in 2025 and 2026. The pool is ahead of it by 5 to 6.5 points before the charge for total loss, 2 to 3.5 after it (middle reading).

## The skeptic

[`masters-r10_skeptic.md`](../notes/masters-r10_skeptic.md). Own code, same sums. "The sums are right; `3.1, so dead` is not shown." The miss of 0.9 is smaller than the error of the two borrowed inputs. Leaning against the holder: the pot of price impact may be paid out to the pool in part (half: 4.9); the charge falls on all the money, though only two thirds sit in the pool (on that part: 4.1). Leaning for him: the funding of 2024. Odds that an exact look at 2023-24 shows 4 or more: 45 in 100; in a year with calm funding 5. JLP: "alive" flatters it, 50 in 100, costs rather 2 to 3.5 than 1.5.

## Verdict at the bill's stage

**Neither dead nor alive.** By the letter of the line the middle reading of GMX misses it (3.1 against 4), but two inputs from second hand decide that. With calm funding it fails at all but the best reading. For JLP the deciding line is unknown. No curve was computed.

## Proposed next step (needs the head's word)

1. **The exact fees, no curve:** [request, part A](../../../data_requests/ma_pool_house.yaml), about 1 MB: fees per dollar of the pool by market, and the pay-out of the impact pot, to December 2024. Then this bill once more, inputs replaced, nothing else changed.
2. **Rule for it, fixed now:** 2024, middle reading, 3 points on **all** the money as the charter says. Under 4: dead, entry, closed. 4 or more: the plan below goes to the skeptic and the head.
3. **JLP:** part B gives weekly figures without the traders' net position, so no lagged hedge can be built from it. I would leave it unless a source for that position turns up.

**Sketch of the one look, if it comes to that:** Bitcoin and Ether pools of GMX, half each, two thirds of the money; short on Binance equal to the coins in the pool less the traders' net long, both as of midnight, reset one hour later each day; fee and spread 6 bp, once and twice; one entry, one exit; November 2023 to December 2024 (14 months). Yardstick: bills plus 4 after the charge; the plain funding trade beside it. Error: not measured, my guess 2 to 3 points a year, so a true 6 above the line would be seen and a true 1 would not. Unread and closed: 2025 and 2026.

## Weak points of this work

- One year with high funding and rising coins.
- Losses to traders who swap coins at an old price are assumed (0 to 1 point), not measured. Swap fees are left out, in the holder's favour if added.
- The three readings were set after the store's sums were seen; the skeptic's odds use his own spreads.
- JLP came in after the scout's report and was billed by the lead from five pages.
- Conduct: the scout read four pages of gauntlet.xyz before its terms; nothing rests on them. All new refusals are in `CLOSED_SITES.md`.
