# cross_asset-r03 step B: cost of a round trip, checker's recomputation

Code: `scripts/research/center/cross_asset/check_cost.py`. From the round page's plan and the data
sheet alone; the quant's files were opened after my figures were saved. Costs and counts only.

## My readings (written before computing; shortened afterwards, content unchanged)
(1) Contracts: `hl:xyz` `us_share` of the market list, doubtful kinds too. (2) Age: Sunday 18:00
less the first stored bar, 14 days or more; bars of Friday 22:00 and Sunday 16:00 with a trade; 50
trades from Saturday 00:00 to Sunday 18:00. (3) Windows half open; neighbours inside only. (4)
Orders: `crossed` rows without a forced mark, by (coin, oid, time), price weighted by size; gap as
share of the order's price. (5) Reference: other side's orders under 1,000 dollars strictly before
and after, 300 s each, same millisecond averaged; second reading needs only the one before. (6)
Small cost: half the mean of buy and sell gap, five of each, floor 0. (7) Stake: band [stake/2,
2 x stake], five in all; line: plain mean; second: sides with equal weight; max(mean - small,
small). (8) Measured = both; percentiles over measured windows of the same kind, all weekends,
contracts of the list; 75th of stake less small, 90th of stake cost, at least 0.25%. (9) Share: both
windows, per stake and reading; above a third the 0.50% figure decides; it replaces cost, not fee.
(10) Fee: median rate of crossing rows, (fee - builder fee)/(px x sz), below 0.03% -> 0.009%;
"Not measured: 0.090%" taken literally: every window unmeasured as in (8) pays 0.090%. (11) Cost
Sunday + opening + two fees; mean by weekend, then over weekends.

## My figures, saved before the quant's files were opened (29 December 2026)
464 contract-weekends, floor of 50; per cent a round trip.
| Stake Line Last before Decides Not measured (line / last) Without the 0.50% charge |
|---|---|---|---|---|---|
| 2,500 0.5131 0.5132 **0.513, above 0.5** 39.4% / 37.4% 0.257 / 0.266 |
| 1,000 0.4627 0.2513 0.463 34.6% / 31.4% 0.246 / 0.251 |
With reading 10 turned (0.009% for an unmeasured window whose orders show the cheap mode):
2,500 gives 0.451 / 0.455, **below 0.5**.
Mean by weekend, per cent (contracts 8 15 20 21 23 35 40 51 56 63 65 67, the quant's too; 464
with the floor, 467 without):
| Sunday 12-07 01-11 02-08 03-29 04-19 05-31 06-14 07-12 08-02 09-06 10-04 11-29 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mine 2,500 (last before) .481 .640 .592 .519 .388 .506 .423 .539 .449 .549 .603 .469 |
| mine 1,000 (line) .461 .612 .517 .570 .305 .444 .343 .492 .381 .477 .533 .418 |
| quant 2,500 (before) .420 .617 .543 .466 .349 .462 .381 .484 .424 .527 .557 .431 |
Beside it (2,500, line / last before): dearer fee 0.606 / 0.610; last six 0.499 / 0.505; without
the floor 0.518 / 0.518; thirds by trades, few to many, 0.84 0.53 0.19 / 0.83 0.53 0.21.

## Checks by hand
- Hours: 2026-01-12, 09:30 New York = 14:30 UTC, window from 16:00; 2026-06-15 = 13:30, from
  14:00. All twelve agree. Bars' trades and contracts equal the crossing rows of the fills in all
  934 listed contract-windows. Builder fee never above the fee; fees in USDC.
- SNDK, opening 08-03 (busy): 42,862 crossing rows, 30,991 orders, 7,348 / 13,998 small with a
  reference, 4,912 at size; a side 0.011 (line), 0.023 (last before), fee 0.009.
- ORCL, Sunday 07-12 (thin): 89 rows, 70 orders, 16 / 19 small, 15 at size; 0.011 and 0.027.
- IBM, opening 10-05 (unmeasured): 158 rows, 126 orders, 51 / 40 small, 1 at size: small plus 75th
  percentile, 0.008 / 0.052; my fee 0.090 although its orders paid the cheap rate.

## Comparison (quant's files opened after the figures above)
Quant: 0.470 / **0.472, not above 0.5**. Mine: 0.513 / 0.513, above. Gap 0.041: **not agreed as
read**. Switching my code to the quant's choices one at a time (`--reconcile`):
| Step, cumulative Line Last before Who |
|---|---|---|---|
| my readings 0.513 0.513 |
| fee told by the trades also where the cost is unmeasured 0.451 0.455 plan unclear; quant's meaning is the better |
| cheap mode by the highest rate, orders >= 100 dollars 0.454 0.458 quant departs from the text |
| stake band needs a buyer and a seller 0.470 0.472 quant adds a condition |
| side weights, percentile pool, same millisecond 0.470 0.472 no matter |
At the end all 928 window rows agree: state, orders, cost, fee; weekend correlation 1.0000. No
fault of calculation. Own readings against the quant's file: 15 states differ, 18 / 15 windows off
by over 0.05 in cost (one-sided bands), 344 / 322 in cost plus fee (the 0.081 of the fee).
- **Fee.** "Not measured: 0.090%" sits in the fee paragraph. The quant: no order to tell the rate.
  I read the plan's defined term (unmeasured cost). Economically the quant is right: a rate that
  was seen is not unmeasured. But the sentence carries both, and **the side of 0.5 hangs on it
  alone**: with mine the quant's measure gives 0.532; with the quant's, my measure gives 0.455.
- **Highest rate:** the plan says middle rate. Worth 0.003; no change of side.
- **Buyer and seller in the band:** plan says "at least five". Fair for the second reading
  (equal weights), not written for the line. Worth 0.016; no change of side.
- The quant's "Beside it" rows are without the 0.50 charge (1,000 dollars 0.19 / 0.20); in the
  deciding form 0.418 / 0.413 (quant, part 3), mine 0.463 as read, 0.407 with the quant's fee.

## Doubts about the plan
- The figure is mostly penalty: of 0.47, measured cost 0.03 to 0.05, fee 0.03, the rest charges;
  with the plan's own charge and no 0.50 it is 0.20 to 0.27. Sunday is about 63% unmeasured.
- Margin 0.03 to the limit, error over twelve weekends 0.025; 4 to 5 weekends lie above 0.5 (quant).
- The one-third rule is a cliff: at 1,000 dollars my line reading (34.6%) is charged, 0.463, and
  the second (31.4%) is not, 0.251.
- Not said: sides in the stake band, rows or orders for the middle rate, pool of the percentiles,
  to which hour the 14 days count. Only the first two move the figure.
