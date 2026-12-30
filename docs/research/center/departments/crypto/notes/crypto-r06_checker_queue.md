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

## Results (30 December 2026, after the head's "run"; no reading and no code changed after the first figure)
All 126 coin-days, 69,552 orders, none left out, none fell out. (a) to (d) hold in this code too (b: 99.8 / 99.8; d: shift 0 fits
99.7 of 100 by count, the next 93.3). ETH quotes of 23 February 2024 (15.6 million rows step back): sorted stably by
`transaction_time`, published order kept within a millisecond. One process, 54 s, **peak memory 6.8 GB** (over the 6 GB asked for;
not read in pieces, the run had finished). Full output: `$QUANTDESK_STORE/nl_results/center/crypto/patient_check/report.txt`.

**THE figure (F2, cautious queue, USD 1,000): 4.50 bp a trade, range 4.04 to 4.96. The gate (at most 4.3) is missed.**

| | theta | figure bp | range 5 to 95% | plain difference |
|---|---|---|---|---|
| USD 1,000, cautious (headline) | +0.101 (-0.016 to +0.204) | 4.50 | 4.04 to 4.96 | 4.51 |
| USD 5,000, cautious | +0.139 (+0.028 to +0.234) | 4.58 | 4.11 to 5.04 | 4.59 |
| USD 1,000, kinder bound | -0.001 | 4.30 | | 4.30 |
| USD 5,000, kinder bound | +0.065 | 4.43 | | 4.43 |
| touched at the true best price | -0.709 | (bars 4.297 and 6.301) | | |
| traded one step beyond | +0.495 | | | |
| F5 (1,000, cautious) | +0.114 | not asked | | |

The queue stands at 0.67 of the way from "touched" to "one step beyond". Ranking's own orders: kind 4.297, strict 6.301 (at most 8.7: met).

| Third (bar) | 1,000: figure; own theta | 5,000: figure; own theta |
|---|---|---|
| small (6.8) | 4.99; -0.002 | 5.07; +0.034 |
| middle (3.6) | **4.66**; +0.123 | **4.75**; +0.159 |
| large (4.1) | 3.87; +0.186 | 3.92; +0.230 |

Two of three thirds are met at both sizes; the whole is not.

| Transfer (share the queue fills of the orders in doubt) | group against rest | dearer by bp, range | |
|---|---|---|---|
| 00:30 to 02:30 (n 186; 1,771) | 0.358 against 0.306 | -0.13 (-0.45 to +0.11) | carries over |
| wanted side (n 973; 984) | 0.328 against 0.294 | -0.09 (-0.19 to +0.02) | carries over |

Line H3: headline judged, the dearest is the headline. **Running away** (orders in doubt, thirds by the run to the hour's end, mean run
+22, +60, +167 bp): filled 0.318, 0.282, 0.331.
**2024** (bar 4.5, shown only): by the price-step mix 4.98 (plain 4.98); with theta of January to March 2024 (+0.069) 4.96 (plain 4.95).
USD 5,000: 5.05 and 5.01. All over the bar. Coarse steps theta +0.113, fine +0.025. Cover 66 of 100 (spread 88, step 82, turnover 86 alone): **not shown for 2024**.

**Shares:** takes on arrival 14.3%; in doubt 2.81% (1,957); never filled 3.3%; filled in part 0.13%.
**H2:** the offer reached our price before trades had filled us, and before any trade beyond, in 43.1% of all orders; in 99.1% of these a
trade beyond came later in the hour, so H2 changes nothing there. It alone can matter in 0.40% (277 orders, no trade beyond all
hour): 106 bp each, **at most 0.42 bp on the mean of the drawn orders** (counted from the stored rows; no other run). H2 is not "a
little cheaper": it is about as large as the distance to the gate.

### Attribution only (decides nothing)
| Reading taken the other way | theta 1,000 | figure |
|---|---|---|
| 4: a taking order pays our own price (not the other side's; 1.27 bp on 14% of orders) | +0.188 | 4.67 |
| 9: H1 off, cautious | +0.099 | 4.49 |
| 9: H1 off, kinder bound | -0.085 | 4.13 |
| 15: F5 moved at any difference | F5 theta +0.114, unchanged: no order differs (whenever the shown bid lies below ours we are filled already) | |

### Three orders in doubt by lot, followed from the reduced rows on a millisecond grid (own second implementation)
| Order | on arrival | trades at our price | cancelled ahead | outcome | by hand; program |
|---|---|---|---|---|---|
| FTMUSDT 9 Dec 2023 00:10, buy, 1.34 bp under the middle; our order 6% of the queue | level not shown (bid above us) | 2, 1% of the queue | 23% | 76% left ahead; price ran 287 bp away; cost 291.5 bp | 0.000; 0.000 |
| MASKUSDT 27 Dec 2023 05:40, buy, 1.43 bp under; our order 84% of the queue | shown | 3, 199% | 0% | whole after 25 s; cost 0.57 bp (missed: 138) | 1.000; 1.000 |
| HOOKUSDT 15 Jun 2023 06:20, sale, 5.27 bp over; our order 18% of the queue | shown | 5, 102% | 5% | in part after 30 s; cost 45.1 bp (filled -3.3, missed 73.5) | 0.370; 0.370 |

The same second implementation on 1,000 orders in doubt by lot: the same fill in 1,000. It checks the program, not the readings.
Source: the raw zips are deleted, so no value was checked against the archive here; only the bars (test a) are a second look.
