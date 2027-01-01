# events_flow-r12, second build (from the words alone)

Program: `scripts/research/center/events_flow/r12_second.py`. Written 1 January 2027 before any figure of it existed.

## Open readings, decided before the run
1. A position is a number of coins bought at the fill and left alone for 3 days (stake x (out / in - 1)). Other reading:
   stakes put back to their size every hour for nothing; printed beside the main build as "steady stakes".
2. Places (step 6) and n (step 7) are counted over the coins that have a score.
3. A ranking belongs to the quarter of its last hour; it is dropped if its fill would fall on or after the last bar of the quarter.
4. Quarters with at least one position count with all their days.
5. No bar at the fill: no order. No bar at the exit: sold at the next bar of the quarter, otherwise at the last price.
6. The 24 hours before t may reach into the quarter before, if that is a learning quarter too.
7. Funding: the position held through the bar pays its rate. Missing half-spread: the 99th percentile of all.
8. Twins: inside each third of usual trade (at `last`) a coin takes the links of the next coin in the order of the lots.
9. Settings stand in the program, not in `config/`, because only two files were allowed.

## The four looks, named before the run
1. Filled 6 hours after t instead of 1. 2. Every part at one single hour (00, 06, 12, 18 alone). 3. Thirds instead of fifths.
4. Another writing of steps 4 to 6: move less the plain mean, no sensitivity, no cut, standard scores instead of places.

## What came out (per cent of a fixed stake a year, 730 days, learning quarters only)
Look-ahead: the probe spoilt all prices after four moments; no score up to them changed.
Invented prices, 12 walks: before cost -0.7 (error 2.2), after -13.2 at a cost of 12.6; with an effect put in (strength 0.03), before cost 13.5.
A first try at strength 0.01 gave 4.5 on the same walks; the effect was made larger to stand clear of the error.

| book | before cost | cost | funding | after | at twice | ratio | t, weeks | largest loss | long | short | traded a day |
|---|---|---|---|---|---|---|---|---|---|---|---|
| the rule | 35.0 | 12.4 | -0.8 | 21.9 | 9.5 | 1.97 | 3.3 | 6.7 | 8.2 | 26.1 | 49% |
| own move turned round alone | 21.7 | 12.4 | -0.8 | 8.5 | -4.0 | 0.51 | 0.9 | 26.3 | 3.6 | 17.3 | 49% |
| 20 twins, mean | 13.9 | 12.5 | -0.8 | 0.6 | -11.9 | 0.05 | 0.1 | 20.4 | 0.1 | 13.0 | 50% |
| rule, steady stakes (other reading 1) | 33.2 | 12.3 | -0.6 | 20.3 | 8.0 | 2.02 | 3.3 | 6.2 | 9.3 | 23.2 | 49% |
| look 1: filled 6 h later | 29.2 | 12.2 | -0.6 | 16.4 | 4.1 | 1.51 | 2.6 | 8.2 | 4.7 | 24.0 | 49% |
| look 2: 00 UTC alone | 33.7 | 12.3 | -0.7 | 20.7 | 8.4 | 1.62 | 2.3 | 11.5 | 3.6 | 29.4 | 49% |
| look 2: 06 UTC alone | 39.6 | 12.3 | -1.0 | 26.3 | 14.0 | 2.21 | 3.6 | 6.7 | 12.0 | 26.6 | 50% |
| look 2: 12 UTC alone | 29.9 | 12.5 | -1.0 | 16.4 | 3.8 | 1.25 | 2.1 | 10.6 | 9.2 | 19.7 | 50% |
| look 2: 18 UTC alone | 36.9 | 12.3 | -0.5 | 24.1 | 11.8 | 1.75 | 2.6 | 11.1 | 7.9 | 28.5 | 50% |
| look 3: thirds | 23.6 | 10.5 | -0.5 | 12.6 | 2.2 | 1.52 | 3.0 | 5.0 | 5.1 | 18.0 | 42% |
| look 4: plain writing | 34.5 | 12.3 | -1.1 | 21.1 | 8.8 | 1.87 | 3.3 | 7.6 | 8.7 | 24.8 | 49% |

Long and short: counted by part, funding in, cost not in. Twins after cost: -6.2 to +12.4, spread (one width) 4.6; none reaches the rule.
Quarters of the rule (per cent of the stake, not a year): 2021Q1 11.6, 2021Q4 6.4, 2022Q1 6.8, 2022Q3 7.9, 2023Q2 -2.5, 2023Q3 1.3, 2024Q2 6.6, 2024Q3 5.7.
17 of 24 months above zero; without the two best months 14.8 a year; without the five best names (picked afterwards) 8.4.

## Beside the first build ("circle's rises less own, 1 day, held 3": 34.4, 12.9, -0.6, 20.9)
The scores are the same in all 2,752 rankings. What differs is the book:
- **Days.** The first build starts to count at the first ranking (8 February 2021): 692 days, here 730. On 692 days this build gives 37.0, 13.0, -0.8, 23.1.
- **After cost 23.1 against 20.9.** 1.7: coins are held still here, the first build puts stakes back to their size (here "steady", 21.4). 0.3 of the remaining 0.5: it closes a quarter at 19:00 of the last day, here at 24:00.
- **Largest loss** 6.7 by the hour, 6.0 at day ends, first build 5.6.
- **Long 17.6 and short 16.9 there.** It nets a coin that stands on both sides; its own book counted by part gives 12.5 and 22.0. Funding takes a further 4.2 from the long side and gives 3.3 to the short side. The short side carries more than its table shows.

Faults in the first build:
1. `r12_w4.py`, the line `s = b.scores(x, gap(lot=k))`: the eight twins are twins of "circle less own", not of "circle's rises less own" (`turn=rises` is missing). The true twins of the rule, made with its own program for 20 lots: mean -2.1, spread 4.7, highest 7.1. The rule stays far above them.
2. `r12_book.py`, `step = np.abs(np.diff(v, ...))`: stakes are put back to their size every 6 hours and this trade is not charged. To charge it costs 0.5 a year; holding still, which can be traded, earns more, so it did not flatter the rule.
3. `r12_book.py`, `p = bars.reindex(g + HOUR).ffill()`: 135 changes of a stake happen at a last price because the hour has no bar. This build places no such order (7 refused) and sells at the next bar.

Not checked: who is on the owners' map at all and whether the lists of contracts and exchange wallets were known then; anything outside the learning quarters.
The rule was the best of several books of the workshop; t 3.3 is not corrected for that.
