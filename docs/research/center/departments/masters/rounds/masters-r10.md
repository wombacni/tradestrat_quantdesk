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

## The head's answer (1 January 2027)

Part A approved, part B refused; the 3 points fall on all the money; the year 2024, middle reading, exact inputs, nothing else changed; under 4 dead, 4 or more the plan of one look. JLP: **not billed, the deciding line is unknown.**

## The bill with exact fees: 6.3, above the line

Loaded: fees by day and market, October 2023 to December 2024 ([data sheet](../../../../next-level/data/ma_pool_house.md)). Code `r10_load.py`, `r10_exact.py`; output `notes/masters-r10_exact.txt`.

| Middle, points | 2023 Q4 | 2024 Q1 | Q2 | Q3 | Q4 | **2024** | Before |
|---|---|---|---|---|---|---|---|
| Size of the pools, million dollars | 141 | 337 | 286 | 312 | 332 | 316 | 360 |
| Fees and pay-out of the impact pot, of the pool | 3.9 | 4.8 | 5.0 | 2.8 | 4.0 | **16.6** | 11.9 |
| Traders, of the pool | -1.3 | -0.8 | 0.6 | -0.1 | -0.1 | -0.4 | -0.4 |
| Pool, on all the money | 1.7 | 2.6 | 3.8 | 1.8 | 2.6 | 10.8 | 7.6 |
| Above bills after funding and costs | 1.4 | 3.1 | 3.2 | 0.8 | 2.3 | 9.3 | 6.1 |
| **After 3 points for total loss** | 0.7 | 2.3 | 2.4 | 0.0 | 1.5 | **6.3** | 3.1 |
| The same with the funding of 2022 and 2023 | 0.0 | 0.9 | 2.0 | 0.1 | 0.9 | 3.9 | 0.7 |

- **Why it rose:** the pools were smaller than the search summaries said, and the pot of price impact was paid out to them: 13.7 million dollars in 2024, 4.5 points of the pool. GMX's published program books that pay-out under these fees. The skeptic proved it from the sums: after all fees booked by trade, nothing is left on any day before 2 November 2023 or after 21 August 2024; between, a steady number of coins a day.
- **What hangs on the pot: without it the middle is 3.3, under the line; with calm funding about 1.** The pay-out ended on 21 August 2024. So 6.3 describes that year, not what a holder met after it.
- **Second source:** trading fees reported 39.4 million in 2024, our traded size times 0.06% gives 39.5.
- The bad and good readings are not repeated: they were spreads of the inputs that are now exact. What is left open is the price impact (error 0.7 points) and the mix (0 to -1, assumed).

**By the rule fixed before the figure: 6.3 is 4 or more, so the plan goes to the head.** Skeptic's recount with own code: 6.4.

## Plan of the one look (written before any price of a pool share was seen; needs the head's word)

**November 2023 to December 2024 were 14 months of a rising market with rich funding and say little about a calm year.** The pool is a program that can be robbed. For ten of the 14 months the pools also received a pay-out that has since ended. First odds, from the skeptic before the exact fees: 45 in 100 that 2023-24 shows 4 points or more, 5 in 100 that a calm year does.

1. **What is held.** 25,000 dollars, two thirds in GMX's Bitcoin and Ether pools (coin and USDC), half each; one third as cash margin on Binance. Bought 1 November 2023, sold 31 December 2024.
2. **The short, by coin, each day, in two forms.** A: value of the share x 0.5, less the traders' net long in that pool x our part of the pool. B: value of the share x 0.5 only. State at midnight (UTC), traded at Binance's price at 1:00; the old short runs to 1:00 and the funding of 0:00 falls on it. Share price: last value at or before midnight. Whether a stamp means the start or the end of its day is shown first. Size of the pool: the day before.
3. **Both forms are computed. The lower one decides**, because the gain of A's daily hedge was seen in the bill (the skeptic: about 3 points).
4. **Coins in the pool are not exactly half.** Five points more or less move the result by about 3 points a year. The index does not serve the amounts by day. So the coin exposure left in each form is measured over the 14 months (daily result on the same day's move of Bitcoin and Ether) and taken out; **the lower figure, with or without it, decides.** The skeptic wants no look without the true amounts; the head chooses.
5. **The money between the two.** On the first of each month back to two thirds and one third, and the two pools to half each; also the next day if the margin at midnight is under half of the short.
6. **Costs.** 6 bp on every trade of the short; 0.12% on every purchase and sale of pool shares; both once and twice. Funding as Binance charged it. The margin earns nothing. Three-month bills on all the money are taken off. Yearly figure: sum of daily results on the money at the start of each month, by 14, times 12. A missing price takes the day before.
7. **Yardstick.** Above bills, after 3 points a year on all the money: **4 points a year or more at single costs.** Beside it, no gate: double costs; the result less the pot's pay-out; 22 August to December 2024 alone; the plain funding trade, same months and dollars; largest loss; the five calmest months by funding.
8. **What drops it:** under 4. Then dead, entry, closed. No second hedge, no other pools, no other months.
9. **What a pass may say:** "worth a test". It confirms the bill for the same months and is no second proof; what is new in it is the share of coins and the losses to swaps. It gives no reason to open closed years unless a calm year without the pot is argued for first.
10. **Error.** What swings is point 4 and the traders' position within the day. Not measured; stated with the look from daily figures.
11. **Before the look:** a made-up world in which the pool earns nothing must give nothing, one with 15% a year must give it back; changing tomorrow's data must move nothing today; the price of a share is checked against fees per dollar and fees per share from the other table.
12. **Data still needed:** the price of the two shares at midnight, 458 days each, same index (request, part C). Only first and last day were asked.

**Odds now (skeptic):** 4 or more in A 75 in 100, in the lower form 55; a calm year without the pot 5 to 10. From sums in the store he expects about 8 in A and 5 in B.

**My advice:** one evening, one megabyte, and it answers what nobody has published. But the bill already says what decides about money: without the pot and with calm funding the pool pays about 1 point over bills after the charge for theft. So even a pass leads to no depot by itself.

## Weak points of this work

- One year with high funding and rising coins.
- Losses to traders who swap coins at an old price are assumed (0 to 1 point), not measured. Swap fees are left out, in the holder's favour if added.
- The three readings were set after the store's sums were seen; the skeptic's odds use his own spreads.
- JLP came in after the scout's report, from five pages. It is not billed: the deciding line is unknown.
- Conduct: the scout read four pages of gauntlet.xyz before its terms; nothing rests on them. All new refusals are in `CLOSED_SITES.md`.
- Conduct, part A: my first query for dates also returned 12 rows of the kind `total`, which carry the time 0 and hold a market's fees from its start to today, so 2025 and 2026 are inside. They were printed once, not kept, not used. Every query since has a first second as well. The load was about 4 MB, not 1.

## Feedback of the head

**Verdict (1 January 2027): closed at the bill, the look is refused.** By my rule 6.3 passes, and so the plan came to me. Point 9 of that plan says it itself: a pass confirms the bill for the same months and opens nothing, because the pay-out that made half of it ended on 21 August 2024 and a calm year without it leaves about 1 point. A look whose outcome changes nothing is not taken. Part C is refused.
**My own fault:** the rule I fixed named the year and the reading, not whether its income still flows. From now on a bill counts only income that is still being paid on its last day; what has ended stands beside it.
**Good:** exact figures against borrowed ones, 39.4 against 39.5 million from two sides; the pot found and named by the lead against their own headline; the finding that the traders lost fees and not bets is new here and explains why following the best of them failed. **Weak:** rules of a site read after its pages, a first query without a first second. Both reported at once, neither used.
**Where next:** other seats of the house are open questions only where the income of a calm year can be read first-hand. JLP is not one of them: what its traders win beyond a hedge cannot be had.
