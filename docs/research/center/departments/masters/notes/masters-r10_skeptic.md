# The skeptic on the bill of masters-r10 (1 January 2027)

Code: `scripts/research/center/masters/recheck_r10_bill.py`, months to December 2024, sums over all accounts, no curve.
**C** computed by me, **R** read, **M** memory, **J** my judgement. Sizes are points a year on all money, year 2024. Line: 4.0. The lead's middle: 3.1.

## What holds

- **C** Traders' gain by quarter: 0.71, -4.05, -4.70, -2.03, -7.14 million. Equal to the lead's to two decimals, from five-minute closes and coins held at the quarter's end instead of hourly bars. Volume equal.
- **C** Paid above Binance, same ten-second reading: 1.07, 6.90, 2.87, 2.21, 7.43. Equal. So no fault in the sums; the faults are in what they are taken to mean.
- **C** The arithmetic of the bill (3.1, and 0.7 with calm funding) comes out the same.

## Faults, worst first

1. **The bill cannot tell 3.1 from 4.** Published fees and pool size are search summaries and decide it (C): pool 300 gives 4.6, pool 420 gives 2.0; borrowing at 100% gives 4.2, at 50% 2.0. The miss is 0.9. *Settle:* see "The cheap way out".
2. **The price impact is booked as lost to the holder for ever.** Right for the day of the trade: the pool's value leaves the impact pot out. But R (the scout's copy of GMX's contract page): there is a setting, "rate at which the position impact pool is distributed to the market pool". The scout read the default, 0, not the rate of each market. M: Bitcoin, Ether and others had a rate above 0 in 2024. Half flowing back gives 4.9, all 6.7 (C). This leans **against** the holder. *Settle:* read the rate by market and date.
3. **The charge for total loss is taken on money that is not in the pool.** The charter says "a charge for total loss of 3% a year". Only two thirds can be robbed there. On the pool's money the charge is 2.0, and the middle becomes 4.1 (C): the word "dead" hangs on this reading. The third at Binance has a risk of its own, which nobody has priced. The head must say which he meant, not the lead after seeing 3.1.
4. **2024 paid for the short, not for the pool.** Funding of 2022 and 2023 takes 2.4 points: 0.7 instead of 3.1 (C). None of my draws reaches 4 in the middle with calm funding (table below); only the lead's reading with every input good does (8.1). This leans **for** the holder and is the best reason to stop.
5. **The ten-second reading of the impact is loose, and probably high by 0.5 to 0.9 bp** (C, 2024, lead 2.95 bp):
   - trades 5 to 9 seconds after the edge 5.7 bp, the other three groups 1.7 to 2.4; wider windows climb to 3.5 (20 s) and 4.0 (30 s). Traders run after the price, so an old price makes them look as if they paid more.
   - without a second price source: buys against sells of the same coin within two seconds 2.3 bp, within five 2.5 (error 0.16, but only 1% of the size, and large orders weigh little);
   - orders under 1,000 dollars, which move nothing, still "pay" 4.4 bp: part of the gap is price source and delay, not impact;
   - exact Binance trades on 16 coin-days: -1.1 bp, error 2.5. Decides nothing.
   At 2.4 bp the middle rises by about 0.7; at 2.0 bp it is 4.3. Orders over 1 million dollars pay 4.8 bp on 40% of the size, so do not go below 2.4 without better data.
6. **Borrowing fees: the middle is a little kind.** To explain the published fees, the larger side must have paid 38, 58, 40 and 43% a year in the four quarters (C, positions at market price). GMX's page today gives 34 to 41% at three quarters use (R). 58% in the second quarter is too much, so the published sum holds something else: liquidation fees, Avalanche (not in our volume), or both (J). At 50% kept the rate is 19 to 29%.
7. **The traders' result is one draw.** The luck of their net position in 2024 has an error of 5.1 million dollars, 0.9 points (C). The lead's finding that a hedge of the net position would have earned 4.4 million (hourly) or 11.1 million (daily) more is 0.9 and 2.2 of these errors, the better of two looks; right not to book it.
8. "Net position 1 to 3% of the pool" holds for 2024 (C: 5 to 12 million). In the fourth quarter of 2023 it was 9%.

## Counted twice or missing

- Nothing is counted twice. Open and closed profit is complete, because positions are marked at each quarter's end.
- Missing, for the holder: 63% of swap fees; liquidation fees if not in the published sum. Missing, against: Avalanche mixed into fees or pool size; losses to swaps at an old price (the -1 is assumed); traders' discounts through referral (M).
- The third held as margin earns nothing and is charged the bills: 1.7 points. Correct for the owner's rule of full payment.
- Two thirds and one third is right at the start. When coins double, the short loses all its margin and the pool must be sold to refill it: a cost, small, but it needs the exit open.
- The square root in GMX's benchmark does not touch this bill. It would touch a curve.
- Against the comparison that hurts, before any charge: pool 6.1, plain funding trade 0.8; calm 3.7 against -2.8. The pool wins both times.

## Total loss: 3 points

- Dollars lost and not paid back: Ostium 28 to 63% of its pool, Lighter 5%, GLP paid back. That is 0.6 to 1.1% of pool money a year over 59 pool-years. Drift is counted as an event but its years are not in the 59; with it and about 4 years more, and GLP as if not repaid (29%), 1.9 to 2.4%.
- Upper end: with 3 events the true rate may be 11 in 100 a year (one-sided 90%), about 4.5% of pool money.
- The list of dead pools is short on small ones, so the count is too kind. **3% of the money in the pool is fair and a little careful. 3 points on all the money is 4.5% of the pool: high.** To the end of 2024 no pool was lost, so the years 2023-24 can say nothing about this charge.

## Odds

All inputs loose at once (spreads are mine, J; 20,000 draws, C). In brackets 10 to 90 in 100.

| | Charge 3.0 | 4 or more | Charge 2.0 | 4 or more |
|---|---|---|---|---|
| 2024, impact never flows back | 3.3 (2.1 to 4.6) | 25% | 4.3 | 63% |
| 2024, 0 to 60% flows back | 4.3 (2.9 to 5.7) | 60% | 5.3 | 89% |
| 2023Q4 to 2024Q4, never | 3.2 (2.0 to 4.4) | 19% | 4.2 | 56% |
| 2023Q4 to 2024Q4, 0 to 60% | 4.2 (2.8 to 5.5) | 56% | 5.2 | 87% |
| 2024, calm funding, never | 0.9 | 0% | 1.9 | 2% |
| 2024, calm funding, 0 to 60% | 1.9 | 3% | 2.9 | 16% |

## The cheap way out

GMX's index names `CollectedMarketFeesInfo` with fees per dollar of pool value (`cumulativeFeeUsdPerPoolValue`), by market and time (R, the scout's schema). Two readings by market, cut at December 2024, replace pool size **and** borrowing fees, without a price of a pool share and without a curve. The rate of the impact pot is one more setting. Neither is in the store; nothing in the store narrows the pool size. It was not checked that the index holds these rows back to 2023.

## Word

**Cannot be said at this stage** for 2024: the miss of 0.9 is smaller than the error of the inputs, and fault 3 alone turns it. For a year with normal funding the bill says no at almost every reading. Odds that an exact look at 2023-24 shows 4 points or more: **45 in 100** with the charge on all money, 70 with the charge on the pool's money; that a year with calm funding would: about 5.

**Stands with these limits:** the sums are right; "3.1, so dead" is not shown, "3.1, so nearly alive" even less.

Looks: 17 one-at-a-time rows and 12 rows of draws, all checks. No row is a variant to take over.

## JLP (second attack; `recheck_r10_bill.py jlp`)

Word: **"alive" flatters. Say "open: the deciding line is not measured".**

1. **The 57 points speak against it.** C, basket guessed (45% SOL, 10% ETH, 10% BTC): with traders net long 20 to 35% of the pool, direction explains only a part; they took a further 9 to 34% of the pool in seven months. The headroom is 13.8% a **year**. Net long 45% would explain nearly all. More than half of SOL's rise fell in 2023, so no proof for 2024.
2. **The quoted rises do not fit.** C: SOL +193%, BTC +83%, ETH +76%. 182 and 174 look like end levels.
3. **One word decides:** traders' "net profit" of 3.7 million, January to August. Before fees: alive. After fees: they took 140 million or more: dead.
4. **Fees are tilted low, against the pool.** 136.8 / 0.75 = 182.4 million, so the "183 million by October" is probably the sum to **August**: 34%, not 27.5%.
5. **Lagged hedge** (C, moves assumed): a net position moving 3 to 10% of the pool a day leaves 2.5 to 8% risk a year and costs 0.7 to 2.2%. Each 0.1 of correlation with the same day's price costs 5 to 16%. Costs of 1.5 are low; 2 to 3.5 is fairer (J).
6. Traders 3.7 bp better than the oracle eat the headroom (pool traded 380 times a year).

Odds of 4 or more in 2024: **50 in 100** (J).

## Exact fees and plan (third task; `recheck_r10_bill.py exact`)

**6.3 stands** (C: 6.4; sizes and fees equal). Calm funding 4.0.

**The rest is the pot, not a double count** (C). Take off `totalPositionFeeUsdForPool` (it holds borrowing) and swap fees: **0.00 dollars on each of the 164 days outside 2 November 2023 to 21 August 2024**. Between, a steady number of coins a day in steps (Bitcoin about 0.47, Ether about 7), no link to borrowing, trading or swap fees (-0.04, -0.20, -0.24). Deposit fees are not in it. It is 13.7 million, not 11.5: **without the pot 3.4, not 3.8; calm 1.0.** It stopped on 21 August 2024: 6.3 describes the past.

### Plan, worst first (J unless marked)

1. **The main form was picked after its gain was seen** (`r10_store.txt`). C, 14 months, Bitcoin / Ether pool: the holder gains 1.8 / 1.6% a year from traders unhedged, 6.2 / 7.7 beyond the hedge. About 3 points. *Point 5:* "Both forms are computed. The lower one decides."
2. **"x 0.5" is an assumption.** 5 points of coins move the result by about 3 points a year. *Point 2:* "coins in the pool by the chain's amounts at the last change before midnight, times price, over pool value of the day before; if they cannot be had, no look."
3. **The answer is mostly known.** From sums in the store I expect about 8 (main) and 5 (variant). New: coin share, swap losses. *Point 8:* "A pass confirms the bill for the same months; it is no second proof."
4. **The pot.** *Point 6:* "Reported beside it: the result less the pot's pay-out, and 22 August to December 2024 alone."
5. **Timing.** *Point 2:* "Share price: last value at or before 0:00 UTC; whether a row's stamp is the start or the end of its day is shown first. The old short runs to 1:00, funding of 0:00 falls on it."
6. **Open choices.** *Point 6:* "Yearly figure = sum of daily results on the money at the start of each month / 14 x 12; bills: 3-month; calmest third = 5 months; the two pools are set back to half each on the first; a missing price takes the day before." *Point 3:* "margin measured at midnight."

**Odds of 4 or more:** main form 75, lower form 55. A calm year without the pot: 5 to 10.
