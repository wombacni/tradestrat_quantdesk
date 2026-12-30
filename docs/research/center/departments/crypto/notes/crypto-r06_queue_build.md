# crypto-r06, step 1: how the plan (version 2) was read and built

Quant, 30 December 2026. Program `scripts/research/center/crypto/r06_queue.py`, tests `tests/test_cr_patient_queue.py`.
**The readings were written before any quote or trade file was opened, and before any theta.** Words for a purchase; a sale is the mirror.

## Readings: the replay

1. **Clock:** `transaction_time` of quotes, `time` of trades, whole milliseconds, sorted by time, published order kept among equals. Of several quotes in one millisecond the last counts ("what happens within one millisecond is not seen"); all trades count.
2. **Shown at a time x:** the last quote at or before x. At equal times the trade comes before the quote.
3. **Start of the day:** no quote at 00:00:00.000 or before: the first quote within 10 s is the best price and the middle; the order is sent at that time, arrives a second later, and still ends at 01:00. No quote within 10 s: the moment is left out for both sides.
4. **The hour** runs from the moment, not from the arrival. Trades and quotes count if later than the arrival and earlier than the end. The remainder pays the offer shown at the end.
5. **Takes on arrival:** offer shown on arrival at or below our price: whole order, 5 bp, at the **offer shown** (a limit order gets the better price if the offer is already lower). Its quantity is not looked at.
6. **Size** in coins = dollars / our price, not rounded to lots.
7. **On arrival** the queue is the quantity in the last quote then, without the 250 ms of H1 (the plan gives H1 for cuts only). If a trade before the arrival is missing in that quote, the queue is too long; if a trade after it is already in it, too short.
8. **Shown at our price:** the bid quantity if the best bid is our price; 0 if the best bid is lower (we are alone); hidden if it is higher.
9. **H1:** at every millisecond s at which our price is the best (8: not hidden), those ahead are cut to the largest quantity shown at our price from s - 250 to s + 250, both ends in, what stood at s - 250 included, hidden stretches skipped. The cut counts for trades later than s. If the half second reaches beyond the end of the hour, no cut (dearer, and nothing after the wait is used).
10. **Hidden on arrival:** nobody can be counted until our price is the best again; then those ahead = quantity of that first quote (0 if the bid falls below us). Sellers' trades at our price before that move nothing. This sets the queue and is no cut, so without H1. **Hidden later:** held; trades at our price still eat them; "smaller of held and shown" on return is a cut, so with H1.
11. **Kinder bound:** at each new quote, shown before less trades since = S; if less than S is shown, those ahead shrink in the same proportion; more shown stands behind us. Hidden and back: smaller of held and shown at once. **No H1** here (the plan gives it to the cautious one), so a trade seen first in the quotes can count twice. It is a bound, never above the cautious queue.
12. **Beyond our price** any trade, whoever forced it, fills the rest. **H2** the same by a quote; only the part filled so counts as "filled this way".
13. **F5:** looks at 5, 10 ... 55 minutes. "Another than ours" = the best bid **shown** differs from our price, up or down, also when we stand alone above it (the file does not hold our order). The new order is sent at the look and arrives a second later; until then the old one stands. A part already filled stays filled; the new one may take on arrival (5).
14. **Touched:** any trade at or beyond our price during the wait. **One step beyond:** any trade beyond it (at least one step by nature). Orders that take, and remainders, as in the queue. F2 only. **In doubt** = rests, touched, not beyond.
15. **Cost** = side x (price / middle at the moment - 1) + fee, parts by quantity.

## Readings: bars and the figure

16. **Kind and strict** as step 0, but in both an order whose bar opens strictly beyond its limit takes: open, h, 5 bp. F2: asked at the first bar with a trade; F5: at every bar. The step is that of the 24 hours before the moment.
17. **h** of a calibration order: moment 01:00 to 01:55 the table at 00:00; 00:00 to 00:55 the table at 23:00. Missing: 20 bp.
18. **One set of orders:** what the queue or the bars leave out (no close in 24 hours, no open within the hour) leaves both sums of theta. Coin-days that fall out: `check.json` of the loader (limits a, c).
19. **Range:** 21 days with replacement, in each drawn day as many coin-days as it has, with replacement; the ranking's costs by calendar month; the same 5,000 draws for all lines.
20. **Hour test:** moments 00:30 to 02:30, both ends in, both sides, against all others. **Side test:** purchase if the coin's rank (freed of volatility and beta) is above 0, sale if below, the whole day.
21. **H3:** share filled = mean filled part (cautious, USD 1,000) of the orders in doubt. Bp = (share of the others - share of the group) x cost of a missed order. That is (one step beyond - touched) summed over all orders / orders, brought to the ranking by its (strict - kind) over that of the calibration orders. The full difference between the groups is used; against the mean of all orders the side test would move the figure half as much, which is printed. **Dearest** = headline plus the larger of the two, never below the headline.
22. **Running away:** side x (middle at the end / middle at the moment - 1), three equal groups.
23. **2024:** two classes (step at least 1 bp of the last close, or finer); cost = sum over the classes of share of the 2024 trading x (kind + theta x (strict - kind)) of that class. Plain difference first. Same definition of the step on both sides.
24. **Cover:** share of the 2024 trading; per calibration coin-day h at 00:00, step before 01:00, 30-day turnover (`volu`).
25. **Bars of the thirds** as the plan writes them: 4.1, 3.6, 6.8 (4.34 unrounded x `spread_large` and so on / `spread_estimate` of `models.csv`, monthly, M1, 24 h). Figures are rounded to one decimal before they meet a bar.
26. **Condition 3:** order in dollars = USD x change of weight / the larger of the weights before and after (a turned position about 2); traded value of the 12 bars from 01:00; cases = orders, each once; no trade at all = not met.
27. **Condition 4,** strict reading, share of the fully paid book (order weight / 2). *Single:* the largest loss of one order by 02:00: unfilled, what the price ran away; filled, its price against the last close of the hour. *One wait:* the larger of net position x mean coin's move (as step 0) and the sum over the unfilled orders of what each missed. An order that takes is filled at once.
28. **The book:** `r06_chances.py` with the measured cost, whole way, edge 20.5 and 10.25.

## Built and tried on made-up data only (30 December 2026; no real quote or trade opened)

- 34 tests. Each rule by hand for a purchase and the mirrored sale; a slow twin, millisecond by millisecond, agrees on 15,104 orders of random books (F2, F5, both sizes, both bounds). It is by the same author, so it tests the program, not the readings.
- The figures: on made-up orders theta 0, 0.5, 1 is found as planted; no difference between hours or sides is not reported, a planted one is; theta below 0 is not cut.
- The ranking's own orders with the change: kind 4.30, strict 6.30 (F2), as the skeptic's; F5 4.22 and 6.12. 51,827 orders; all orders that do not open beyond their limit equal step 0 exactly.
- Dress rehearsal of all commands on 126 made-up coin-days that have nothing to do with the real prices.
- Speed: a made-up day of 10 million quote rows 2.2 to 2.5 s, 1.5 GB; 30 million 6.3 s, 4.2 GB (one process only).

## Seen in the rehearsal, before any quote: condition 4 hangs on a reading

Conditions 3 and 4 need bars only, so they are known: 3 is met (USD 1,000 100.0, USD 5,000 92.7 of 100). **4 fails by reading 27 as written above: 1.62% on 13 May 2022,** a purchase filled at its limit, after which the coin fell by 72% within the hour. An order at the market would have lost the same.
If "while an order rests" means only orders not (yet) filled, the largest is 0.41% (met). One wait: 1.58 and 1.75% against 5 (met). The program judges by reading 27 and prints both; which one binds is the lead's word before "run".

**Word of the head, 30 December 2026, AFTER both figures were known:** an order rests until it is filled, so 0.41% counts and condition 4 is met. The program keeps its own judgement and prints both with that sentence (two printed lines added before the run; no reading and no computing changed).

## The run

**ETHUSDT 23 February 2024** is published out of time order. As reading 1: sorted by `transaction_time`, stable (published order among equals), then the last quote of each millisecond counts.

- Replay of 126 coin-days in one process, 60 s; 69,552 orders, none left out. Memory reached 7.9 GB on that ETH file, over the 6 GB allowed. Before any figure was computed the reading was changed to one column at a time: 2.8 GB, and four coin-days replayed again (that ETH day among them) came out identical to the last bit. No code was changed after the first figure.

## Checked after the run (tables: `crypto-r06_queue.txt`)

- **No day and no coin-day carries it:** without any one day 4.45 to 4.54, without any one coin-day 4.45 to 4.53. The largest single order moves the sum by less than 1% of (strict - kind).
- **400 real orders drawn by lot** (200 of all, 200 of those in doubt), F2 and F5, both sizes and bounds, 3,200 results, against a second plain way that looks at every millisecond of the hour from the published files: none differs (largest gap 1e-14). Same author, so the readings are not tested by it.
- **Ends of the orders** (F2, USD 1,000, cautious): 14.3% take on arrival, 82.3% are filled resting, 3.3% are not filled and cost about 100 bp each.
- **Taking on arrival is more common than the plan thought ("almost never"):** large coins 19.3%, middle 11.8, small 11.7. In one second the offer has come down to our price. Such an order costs 2.9 bp on average.
- **H2:** 39.9% of the orders are finished by a quote, mostly after a trade that took just what was shown. 99% of these saw a trade beyond their price later in the hour, so H2 matters only among the orders in doubt: 13 of the 31 points filled there, at most 0.3 bp of the figure. Without it the figure would be dearer.
- **In doubt:** 1,957 orders, 2.8%; the queue fills 31% of them, inside the skeptic's band (26 to 32) where the gate turns.
- Purchases 3.97, sales 4.54 bp on the drawn days.

**Attribution only, decides nothing.** Reading 5 the other way (an order that takes pays our price, not the better offer): 4.68 instead of 4.51; 7.7% of the orders had a better offer. Reading 21 the other way (against the mean of all orders): dearest stays 4.51, since hour and side make the figure cheaper either way (-0.12 and -0.04 instead of -0.13 and -0.08 bp).
