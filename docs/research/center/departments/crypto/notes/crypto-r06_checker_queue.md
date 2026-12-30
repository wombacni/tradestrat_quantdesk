# crypto-r06 step 1: recomputation of the queue by the checker (30 December 2026)

Own code `scripts/research/center/crypto/r06_check_queue.py`, from "Plan of step 1, version 2" (bars: "Plan of step 0",
with the one change). The quant's files and the skeptic's scratch folder were not opened.

## Readings, written before any reduced trade or quote file was opened

"Buy" below; a sale is the mirror (prices negated).

| # | Sentence of the plan that can be taken two ways | My choice (the other reading) |
|---|---|---|
| 1 | "best price shown at the moment" | last quote with transaction_time <= the moment (strictly before; event_time) |
| 2 | "first quote of the day if it comes within 10 seconds" | moment = 10,000 ms inclusive; arrival = that quote + 1 s; the hour still ends at moment + 1 h (arrival + 1 h) |
| 3 | state on arrival | last quote with time <= arrival |
| 4 | "it takes: that price" | the other side's price shown on arrival, what an exchange gives (our own limit price); the other is run beside for attribution |
| 5 | USD 1,000 in coins | USD / limit price of the first placing; after a part fill the rest stays in coins |
| 6 | which trades count | time after arrival and up to the end, both to the millisecond (arrival itself excluded) |
| 7 | "a trade beyond our price fills us whole" | any trade below our purchase, forced by either side (only sellers') |
| 8 | "quantity shown at our price" | best bid = ours: its quantity; best bid below ours: 0; best bid above: not shown |
| 9 | H1, "within 250 ms before and after" | at EVERY instant, those ahead are at most the largest quantity shown at our price by any quote state in force during [instant - 250, instant + 250] (only at quote changes) |
| 10 | does H1 hold for the kinder bound | yes, the same window |
| 11 | "cancellations from before and behind us in proportion" | a level size L: trades reduce L and those ahead; L is kept between the smallest and largest quantity shown in the window; a fall of L is a cancellation (ahead x new/old), a rise joins behind |
| 12 | level not shown on arrival: "everything shown when our price is the best again" | quantity of the first quote state with best bid <= ours (largest within 250 ms); trades up to that millisecond do not count |
| 13 | H2 "without a trade in the file" | the offer at or below our purchase in any quote after arrival fills the rest; counted as "by H2" only if trades had not filled us whole by then |
| 14 | "shown at the end of the hour" | last quote with time <= end |
| 15 | F5 "moved only if the best price is another than ours" | looks at 5, 10 ... 55 minutes; moved only if the shown best bid is ABOVE ours (with our order in the book the best bid is ours when the file shows one below); the old order rests until the new one arrives (moved at any difference) |
| 16 | touched / one step beyond | any trade at or below our price / strictly below; no H2; taking orders as in the queue |
| 17 | "sums over all calibration orders" | every order with a queue cost AND a bar cost, weight 1; left out in one is left out in all |
| 18 | strict reading of an order whose bar opens beyond | takes at once, no margin needed |
| 19 | "hourly table one full hour before the hour of the moment" | step 0's convention: index day x 24 + hour - 2 (00:00 for 01:00) |
| 20 | half-spread of thirds in the gate | the figures of the plan, 4.1 / 3.6 / 6.8 (see doubts) |
| 21 | "moments between 00:30 and 02:30" | both ends included (25 moments) |
| 22 | wanted side | score rank above 0: purchase, below 0: sale; coins without a score that day, or exactly 0, left out of this test |
| 23 | H3 "turned into bp with the cost of a missed order" | (share filled elsewhere - share filled in the group) x share of orders in doubt x mean extra cost of a missed one, both over all calibration orders, USD 1,000, cautious |
| 24 | "then the dearest is judged" | headline + the largest of 0, the hour's and the side's difference |
| 25 | "how far the price ran" | side x (middle at the end / our price - 1); three groups of equal number |
| 26 | price step above or below 1 bp | step of step 0 (smallest gap of the 24 hours of bars before the moment) for calibration and ranking orders alike (the day's quotes) |
| 27 | cover: the calibration coin-days' percentiles | one value a coin-day (mean h, median step, dollar volume of the day); 2024 orders by number |
| 28 | hole over 10 minutes | gap between rows of the reduced file (changes only), day ends included |
| 29 | "days drawn again, within them coin-days" | 21 days with replacement, in each drawn day its coin-days with replacement; calendar months of the ranking apart; 5,000 draws |

## Doubts about the plan
- The bar of the small third: `models.csv` (monthly M1, 24 h) gives spread_estimate 37.70 and small 58.88, so 4.3 x 58.88 / 37.70 = 6.7,
  not 6.8. The stated 4.1 / 3.6 / 6.8 come out with the divisor 37.2 (the column net of Bitcoin).

## State before "run" (30 December 2026)
No reduced trade or quote file opened. Made-up books worked out by hand: all agree; the window logic equals a millisecond-by-millisecond
one on 400 random books. The bar part gives step 0 again (F2 3.32 / 5.91, F5 3.15 / 5.68; with the change 4.30 / 6.30, as the plan's skeptic had).
`run` and `report` went through once on made-up files in the scratch folder (their figures mean nothing and are not kept).

Then: `run` (resumable; coin-day results in `$QUANTDESK_STORE/nl_results/center/crypto/patient_check/`), then `report`.
Not built, not asked: conditions 3 (order against the hour's trading) and 4 (loss while orders rest) of the gate.
