# crypto-r06

Started 30 December 2026. Lead: `rc-lead`. Stage: handed in, 30 December 2026. Question of the head: what does a patient (resting) order on Binance perpetuals really cost, and does the day-ahead ranking of `crypto_models` then earn at least twice its cost?

## What I change after the last feedback

- **Memory before plan.** The arithmetic of the day-old forecast was the useful piece of the last work on this ranking, so I began with everything already computed on it. That changed the question (next section).
- **The stopper comes first.** Rounds 3 to 5 loaded data and then found too few years. Here the cheapest look that can end the idea stands before any download.
- **Chances for the real form:** fully paid, at four costs, before anything is measured.

## What the memory says: the question is not new

**The charter calls `N28` "listed, never run". It was run**, on 27 December, and dropped: `CATALOGUE.md` line 185, `areas/crypto_other.md`, "Do waiting orders change the verdict? No", code `p4_execution.py`. The list of untested ground was never corrected.
It took this ranking's own orders (trees, 24 hours, 41,759 orders, 2022 to 2024) on **spot** coins, on 5-minute bars, at the **same fee** for waiting and taking.

| Order, then taker | Filled | Against taking at once, equal fees | My arithmetic: all in at the fees of perpetuals (2 and 5 bp) |
|---|---|---|---|
| best price, 30 minutes: traded through; touched | 88%; 94% | 4.7 worse; 0.6 worse | **8.9; 4.6 bp** |
| best price, 2 hours | 93%; 96% | 5.5 worse; 1.0 worse | **9.5; 4.9** |
| last close, 2 hours (partly no resting order) | 96%; 99% | 3.3 worse; 0.4 better | **7.1; 3.4** |
| *hurried, as charged in `ml_coin_day_rank`* | | | *6.8* |

*Assumption of the last column:* what orders lose on spot they lose on perpetuals. The half-spread is smaller there (1.8 against 2.9 bp), so there is less to save: up to 1 bp worse than shown.

**The bar in one figure.** Edge at 2024's strength 20.5 bp a day, 2.36 traded a day: "at least twice" means **at most 4.3 bp a trade, all in.** Only the kindest reading of one form gets there; the strict reading is dearer than hurrying.

**New against `N28`:** perpetuals with their fee gap of 3 bp; both sides of a neutral book, in which the market's own move while waiting largely cancels; the true best price instead of a stand-in; the queue; an order renewed at the new best price, which aims at the largest item (what ran away: 9 bp a trade spread over all).

Searches: patient; limit order; maker; resting; execution; bookDepth; adverse; fills; waiting; `ml_coin_day_rank`.

## Sources read

[Scout's note](../notes/crypto-r06_literature.md), mostly excerpts. **Nobody was found who measured the full cost of resting for minutes to hours and then taking, on coin perpetuals, nor a true forecast's effect on fills.**
- *Against:* live orders on Bitcoin's perpetual lose 0.8 bp within five seconds of the fill, the back of the queue more than the front; professionals cancel over 95% of their orders, we would not.
- *For:* without a forecast, replayed orders on two Tokyo shares saved 1 to 2 bp in five minutes; on the S&P 500 future nothing.
- *Fees* (exchanges' own help pages, read 30 December 2026, ordinary account): **Binance 0.02% resting, 0.05% taking** (page of 1 May 2026; 0.018 and 0.045 when paid in its coin). **Bitget 0.02% and 0.06%** (page of 20 August 2026). Binance's live fee table came back empty.
- One paper was struck out: the scout had read it from a mirror because SSRN refuses programs.

## Ideas and decisions

| Card | What | Lead's odds |
|---|---|---|
| [`cr_patient_orders`](../../../ideas/cr_patient_orders.yaml) | the measurement, with a stopper on bars that are already here | 1 in 12 that the gate is met |
| [`cr_patient_day_rank`](../../../ideas/cr_patient_day_rank.yaml) | the neutral book on it; only after the gate | 1 in 40 that unseen years confirm it |

## Count

- Coins with a perpetual a day: 83, 74, 136 (2022, 2023, 2024). Positions, both sides: 34, 30, 55. Orders a day at 00 UTC: 36, 34, 58; 46,934 in all. The three thirds by size are traded equally.
- **Money:** USD 1,000 a coin is a book of about USD 55,000 in 2024, USD 5,000 one of 275,000. The coins traded turn over USD 60 million a day (middle), 19 million (lowest tenth): such orders are small.
- **What the drawn days can show alone: too little.** `N28` on all 1,096 days knew the difference to taking to about ±0.7 bp a trade (its interval of -4.2 to -3.1 bp a day at 0.77 traded). The ranking's own orders on the drawn coins and days are about 2,900 (44 in 100 coins have an order, five hours a day): about **±2.7 bp**, against a bar of 4.3. More trades than 10 GB would be needed.
  So the trades measure **how an order is filled**, with both sides on the same coin and minute (drift cancels, precise). **What the forecast does to its own orders** needs all days, and those lie here as 5-minute bars.

## Chances

Fully paid (half long, half short), edge at 2024's strength, single stake, no leverage. Swing from the published interval of the spread. Output: [`crypto-r06_chances.txt`](../notes/crypto-r06_chances.txt).

| All in, bp a trade | Edge over cost | A year | Swing | Largest loss in three years: middle; 1 in 10 | Seen on 2022 to 2024 | Seen in 23 new months | the same at half the edge |
|---|---|---|---|---|---|---|---|
| 4 | 2.2 | 20% | 17% | 18%; 29% | 66 of 100 | **50** | 6 |
| 6 | 1.4 | 12% | 17% | 22%; 38% | 32 | **24** | 1 |
| 8 | 1.1 | 3% | 17% | 29%; 50% | 9 | 8 | 0 |
| 10 | 0.9 | -6% | 17% | 41%; 69% | 1 | 2 | 0 |

- **Half the way each day** (edge by arithmetic, not measured): 15, 11, 7, 3% a year, bar 5.6 bp a trade, seen in 23 months 43, 28, 16, 8 of 100.
- **To be seen in 80 of 100 cases, 23 months need 31% a year. Even free trading would give 37%.** So a pass of the gate would still leave a coin toss.
- *Not in the table:* the edge fell from 39 and 48 bp (2022, 2023) to 26 (2024) on spot, and a sister (`coin_neutral`, learned trees) lost in 2025 and 2026. Days are drawn as independent; real losses come in runs.

## Plan of the measurement (no figure of a cost has been seen)

**Step 0, the stopper: no download.** `N28` once more, on the 5-minute bars of all perpetuals (`um_5`, to 31 December 2024), for the ranking's own orders on both sides, all days, only the kind reading (a touch fills).
Best price = last close less the estimated half-spread; waits 30 minutes, 1, 2, 4 hours; left standing or renewed every five minutes; remainder at the market. **Stop if no form costs 4.8 bp a trade or less** (the bar of 4.3 and 0.5 for the stand-in price). If the kindest reading fails, no trade file can save it. *This looks at the ranking's own orders, so it needs the head's word.*

**Step 1, how orders are filled: single trades, no ranking.**
- **Draw** (number 20261230, [`crypto-r06_draw.csv`](../notes/crypto-r06_draw.csv)): two days a month 2022 to 2024, every weekday 10 or 11 times, six coins of each third by size: 72 days, 1,296 coin-days, 242 contracts. The two holes of 2022 are left out. The draw knows which coins could be ranked, not how.
- **Moments:** decisions at 00, 04, 08, 12, 16 UTC, order one hour later as in the published spread, active one second after that. (20 UTC would run into the next file.)
- **Sides:** a purchase and a sale at every moment. That is the mean over all lots, without the noise of drawing.
- **Best price rebuilt:** bid = last trade a seller forced, offer = last trade a buyer forced (side flag); if they cross, the newer stands and the other lies one price step away. Older than five minutes: marked, shown apart. Price step = smallest step seen that day. `bookDepth` cannot help: its narrowest band is 1%.
- **Test of it:** bookTicker (true best prices with quantities) exists from 16 May 2023 to 30 March 2024 (seen in the listing for one contract). On 126 of the coin-days both are loaded. Good enough if the middle is off by less than 0.3 bp on average, signed by the order's side, and the half-spread by less than 0.3 bp, in each third. Else only the days with quotes count.
- **Orders:** at the best price, one and two steps behind; 15 minutes, 1, 2, 4 hours; left standing, or renewed every five minutes. 24 cells. **Main form, fixed now: best price, one hour, left standing.** An order that would trade at once is set one step back.
- **Filled:** *strict* = a trade beyond the price. *Kind* = a trade at the price. *Queue* (days with quotes) = the quantity shown there at the start has traded, then ours of USD 1,000 or 5,000; those ahead who cancel are ignored, so it errs to the strict side. The place of *queue* between the two, by third, is carried to the other days.
- **All-in cost** against the middle price at the moment: fee, spread earned or paid, move after the fill (1 minute, 1 hour, end of the wait), move missed. Beside it a hurried order at the same moment. Fees of Binance and of Bitget.

**Step 2, the gate: the ranking's own orders.** Two forms only: the main form and the best cell of step 1. What the forecast adds comes from the bars of all days, the level of the fill from step 1; the drawn trades are the cross-check.

## Plan of step 0, fixed before any figure (30 December 2026)

Order of the head: step 0 alone, no skeptic before it, because it is the kindest reading and can only stop. Nobody has seen a fill or a cost on a perpetual. Years 2022 to 2024.

**Orders.** The ranking's own: trees, 24 hours, fitted monthly, 00 UTC, exactly as in `r02_speeds.py`: freed of volatility and beta, best fifth long, worst fifth short, equal weights, whole way every day. An order is the change of a coin's weight since the day before; its size is the weight of that order in every mean. Contract: the coin's perpetual of that day, for a coin that has left the ranking the one of the day before.
*Check of the program:* taken at the market these orders must again give 2.36 traded and 16.0 bp a day.

**Moment and prices.** 01:00 UTC. Five-minute bars of the contract. *Reference* = first trade after the moment (open of the bar 01:00 to 01:05), from which the published spread is measured too. *h* = half-spread of the hourly table at 00:00, missing = 20 bp, as in the published cost. Purchase: limit = last close before the bar x (1 - h); sale mirrored. If the bar opens beyond the limit already, the fill is at the open (kind).
**Kind reading (decides):** a bar whose low is at or below the limit fills it whole, for 2 bp. **Strict reading (beside, decides nothing):** low below the limit by the larger of one price step and 1 bp. **Remainder:** at the first trade after the wait, plus h and 5 bp. No bar with a trade in the last 24 hours, or no open within the hour: the order is left out in every form, and counted.
Cost = what is paid beyond the reference, signed by the side, plus the fee.

**The forms, all six:**

| | Limit | Wait | |
|---|---|---|---|
| F1 | best price (last close less h) | 30 minutes | left standing |
| F2 | the same | 1 hour | left standing |
| F3 | the same | 2 hours | left standing |
| F4 | the same | 4 hours | left standing |
| F5 | the same | 1 hour | renewed at every five-minute bar from the close before it |
| F6 | last close itself, inside the spread | 2 hours | left standing; `N28`'s cheapest, in part no resting order; in the list because a stopper must not leave out the kindest |

**Rule: step 0 passes if ANY of the six costs 4.8 bp a trade or less by the kind reading, all orders, all three years.** Point estimate; intervals (calendar months drawn again) are shown and decide nothing. Six looks decide, so the least of six is favoured by chance: right for a stopper, and to be remembered if it passes. Fees are Binance's without the discount for its own coin; the discount is arithmetic beside it and decides nothing.

**Beside it, no gates:**
1. *By the wish.* Four groups: **strong** (a position turned round, or opened from the outer half of a fifth, rank beyond 0.8 on the scale -1 to 1); **weak openings** (inner half); **closings** (to zero); **small adjustments** (less than a fifth of a position). Hurried and six forms for each, with its share of the trading. The best split, the cheapest way for each group, is **arithmetic with hindsight** and flattered by chance.
2. *Net position.* With F2, kind reading, before the remainder is taken: sum of the weights held, as a share of the capital of the fully paid book. On the ten days with the largest move of the mean coin between 01:00 and 02:00 UTC, and the largest of all days.
3. By year and by third of size; strict reading of all six.

**Count of looks:** 6 deciding, 6 strict, 28 by group, 42 by year and third, 1 on the net position. One row each block in `trials.csv`. Built by `rc-quant`; recomputed at the same time by `rc-checker` from this section alone.

**If it stops:** screen, draft entry, `cr_patient_day_rank` closed with it, nothing loaded. **If it passes:** back to the head, skeptic on step 1 before anything is loaded.

## Result of step 0 (30 December 2026)

**It passes by its rule: all six forms cost less than 4.8 bp a trade by the kind reading. By the strict reading none does.** 51,827 orders. Program and checker, written apart, agree on the six deciding figures to two decimals.
Tables [`crypto-r06_step0.txt`](../notes/crypto-r06_step0.txt), readings [`crypto-r06_step0_build.md`](../notes/crypto-r06_step0_build.md), recomputation [`crypto-r06_checker.md`](../notes/crypto-r06_checker.md).

| bp a trade, all in (hurried: 6.6) | F1, 30 min | F2, 1 h | F3, 2 h | F4, 4 h | F5, 1 h renewed | F6, last close |
|---|---|---|---|---|---|---|
| **Kind: a touch fills (decides)** | 3.4 | 3.3 | 3.3 | 3.4 | 3.2 | 2.2 |
| Strict: traded through; checker, quant | 5.9; 6.2 | 5.9; 6.2 | 6.0; 6.3 | 6.0; 6.3 | 5.7; 6.1 | 5.5; 5.1 |
| Filled, kind; strict | 97%; 94% | 98%; 95% | 98%; 96% | 99%; 97% | 100% | 100%; 98% |
| Kind in 2022, 2023, **2024** | 2.6, 3.3, **4.3** | 2.9, 3.2, **3.9** | 3.0, 3.2, **3.8** | 2.9, 3.5, **3.6** | 2.9, 3.0, **3.5** | 2.1, 2.0, **2.4** |

The two strict rows differ by one reading: an order that opens beyond its limit pays the open (checker) or the limit (quant). The plan was silent.

**What it means, and it is less than the word "passes":**
- **The saving is the fee.** With F2, 2.9 of the 3.3 bp saved are the lower fee; the price itself improves by 0.4.
- **The kind reading contains something that cannot happen.** 21% of the trading in F1 to F5 opens beyond its limit and is filled there for 2 bp. Such an order takes, or is refused. Charged as taking it adds about **1.0 bp** (the quant's arithmetic, no run): F1 to F5 then stand at 4.2 to 4.4, **on the gate of 4.3 before any queue is counted.**
  In F6 it is 30% (strictly beyond) to 70% (also exactly at the limit), 1.4 to 3.3 bp more.
- **Kind and strict differ by 2.2% of the orders** (F2): touched, never traded through. Each costs about 115 bp if it was not filled, because the price then ran away. The gate is met only if the truth lies in the lowest 35 to 39% of the way from kind to strict; at the cost and turnover of 2024, the year whose edge is used, in the lowest 22%. For F5 47 and 41%.
- **Edge over cost in 2024, F2:** 2.3 kind, about 1.8 with the taking orders charged, 1.4 strict.

**By the wish: a split has nothing to win.** Kind, F2: strong wishes 3.3 bp (35% of the trading), weak openings 3.4 (23%), closings 3.3 (42%), small adjustments 3.9 to 4.3 (0.5%); hurried 6.6 for each. The strong ones do not run away more than the weak ones, so "patient for the small, hurried for the strong" only adds fees.
The best split with hindsight is F6 for all, 2.2 bp: no split. By group only the kind reading was computed.

**Net position after one hour (F2, kind).** On the ten wildest days 0 on five, 2 to 9% of the capital on four, and **36% long on 27 January 2022**: the mean coin fell 4.2% in the hour, all 23 purchases were filled, 12 of 21 sales were not. At most 1.5% of the capital in that hour. It is the largest of all days. On the ten days the uneven part always stood on the wrong side. By the strict reading it was not computed; fewer fills probably make it larger.

**Left out:** 130 orders, 0.2% of the trading, 75 of them in the two holes of 2022. **My count of 46,934 was without 5,023 small adjustments;** all orders are 51,957.

**Checked by the lead:** both programs' readings, the one gap between them, 27 tests run again (green). No skeptic yet, by the head's order.

## What step 0 changes in step 1 (proposal, no trade seen; the gate stays)

**My step 1 was built wrong for the question that is left.** Everything now hangs on orders that are touched and not traded through. At the ranking's five hours the days with true quotes hold about **28** of them: no answer.
1. **Load only the 126 coin-days with quotes** (trades 0.3 GB, quotes 3.0 GB, instead of 6.6): 21 days, 85 contracts, May 2023 to March 2024.
2. **Place a purchase and a sale every five minutes** of those days instead of five times: about 70,000 orders, some 1,500 touched only, in overlapping hours. They answer one thing: what share of them does the queue fill, and does it differ when the price then runs away?
3. **An order that would trade at once** rests at the true best price instead, as the plan of step 1 already says.
4. That share is put on the ranking's own orders of all days. Forms: F2 (main) and F5.
5. *Weak:* ten months, one market phase, no 2022, and nobody's own fill. Those ahead who cancel are not seen.

## Plan of step 1, version 2 (30 December 2026, before any trade or quote file is loaded)

**Word of the head, 30 December 2026, before any trade or quote was loaded:** H1, H2 and H3 taken as proposed. Condition on H3: if the transfer to 01:00 is not shown, the dearest figure stands beside the headline in every sentence that names the gate, and a gate met only by the headline is called "met, transfer not shown"; the book then has to earn its bar at the dearest figure too. The gate of 4.3 bp is unchanged.

Word of the head: the small form; the gate stays as written before step 0. This plan replaces "Step 1" and "Step 2" further up. Known when it was written: all figures of step 0. Not known: any fill by the queue.
Version 2 takes in the [skeptic's attack](../notes/crypto-r06_skeptic_plan.md), which quotes the words of version 1 it replaced. **H1 to H3 touch the headline's rule or the figure that is judged: the head decides them, nothing is loaded before.**

**One question.** How does the cost of an order with a real place in the queue compare with the kind and the strict cost from bars? The answer is one number, **theta** = (queue - kind) / (strict - kind). It is measured on drawn days and put on the ranking's own orders of all days.
**Theta is taken as it comes and never cut; values below 0 are expected,** because the bars charge orders that take (a fifth) and the true best price does not: from about -0.9 (a touch fills) to +0.4 (one step through) on a made-up best price. For the same orders two more readings come from the trades: touched at the true best price, and traded one price step beyond it.
The place of the queue between THESE two is what is said about the queue; they decide nothing.

**Data.** The 126 coin-days with quotes of `crypto-r06_draw.csv` (21 days, 85 contracts, May 2023 to March 2024): bookTicker (best prices and the quantity shown there, every change) and aggTrades. The first 20 are the trial. Best prices need not be rebuilt any more.
*Trial, fixed limits:* (a) five-minute bars made of the trades equal those in the store (high, low) in 99 of 100 bars; (b) at least 90 of 100 trades forced by sellers, by quantity, print at the best bid shown just before or below it, in the middle coin-day, and the same for buyers; (c) no hole over 10 minutes in the quotes of more than one coin-day in ten. A coin-day that fails (a) or has such a hole falls out and is named. (b) is taken over the coin-days that pass (a) and (c); "just before" = a strictly earlier millisecond. If (b) fails, stop and report: then the quotes and the trades do not belong together.
(d) **Clock:** how many trades fit the quotes when these are shifted by -250, -100, 0, 100, 250 milliseconds; if another shift than 0 fits best by more than 2 points, stop and report.

**Orders.** At the start of every five-minute bar from 00:00 to 22:55 UTC, one purchase and one sale, USD 1,000 (headline) and 5,000. Two forms: **F2** (one hour, left standing): it alone is judged. **F5** (one hour, looked at every five minutes; moved only if the best price is another than ours, then to the back) is shown.
*Queue reading:* the order is sent for the best price shown at the moment and arrives one second later.
- If the other side has come to our price by then, it takes: that price, 5 bp.
- Otherwise it stands behind the whole quantity shown at our price on arrival. If our price is better than all others of our side, nobody is ahead. If the best bid is above our purchase on arrival (best offer below our sale), our level is not shown; everything shown when our price is the best again is ahead of us. If our level disappears later, those ahead are held; when it is shown again, they are the smaller of the held and the shown.
- **Headline, cautious:** those ahead shrink by trades at our price; besides, never are more ahead of us than are shown. (Whoever cancels stood behind us as long as that is possible.)
  **H1:** they are cut to the shown quantity only by the LARGEST quantity shown at our price within 250 milliseconds before and after; at equal times the trade comes first. *Else a trade that the quotes show before the trade file does is counted twice, which is too kind.* Makes the headline dearer or leaves it.
- **Second bound, kinder:** cancellations come from before and behind us in proportion.
- At our price only trades forced by the other side count (sellers for a purchase). Filled as soon as they have eaten those ahead and ours, in parts if need be. A trade beyond our price fills us whole.
- **H2:** if the best offer comes to or below our purchase after arrival (mirrored for the sale) without a trade in the file, we are filled at our price for 2 bp. *Then nobody else is left at our price and that seller would have met us.* Makes the headline a little cheaper; the share filled this way is shown.
- The rest takes the best price of the other side shown at the end of the hour, 5 bp, nothing else.
- First quote of the day if it comes within 10 seconds, else the moment is left out for both sides.
- Hidden orders and what happens within one millisecond are not seen; both make the truth dearer.
*Kind and strict for the same orders:* from the five-minute bars, exactly as in step 0, F2 and F5, with one change on the head's word: **an order whose bar opens beyond its limit takes: open, half-spread and 5 bp.** That holds in both readings, so the one open point between program and checker is gone. (Exactly at the limit is a touch.) In the final figure it drops out (0.05 bp).
Half-spread for these orders: the hourly table one full hour before the hour of the moment, as 00:00 for 01:00.
Cost is taken against the middle price at the moment, in the bars against the first trade. With a purchase and a sale at every moment the difference between the two references cancels.

**The figure.** Kind and strict of the ranking's own orders, all 51,827 of step 0, with the change above, then **cost = kind + theta x (strict - kind)**. Theta is the ratio of the sums over all calibration orders; all orders of a coin-day count alike, a coin-day that falls out leaves both sums. *Beside it:* the plain difference (queue - kind) added instead of the ratio.

**The gate, unchanged, F2, cautious queue, rounded to one decimal:**
1. at most **4.3 bp** a trade in the whole, for USD 1,000 and for 5,000; and in two of three thirds by size at most the bar of the third: 4.3 times its published spread over that of all coins (`models.csv`): large 4.1, middle 3.6, small 6.8. By third the common theta of that size of order is used, thetas by third are shown;
2. strict reading (with the change above) at most **8.7 bp** (*already met: 6.3, computed by the skeptic; it decides nothing any more*);
3. an order is at most 1% of what trades during the wait in nine of ten cases, over all three years, a turned position with its true size (*USD 5,000 stands on the edge: 91.9 to 92.7 of 100*);
4. largest single loss while an order rests at most 1% of the capital, largest loss of one wait from uneven fills at most 5%, by the strict reading.
The point estimate is judged, the range stands in the same line. If F5 alone met it, that is no pass; the head is told.

**Does theta carry over from any hour and any side to 01:00 UTC with a forecast?** Fixed now:
- **Hour:** moments between 00:30 and 02:30 UTC against all others.
- **Forecast:** the side the ranking of that day's 00 UTC wants (purchase for a coin in its upper half, sale in its lower) against the other side. Coins the ranking does not hold that day are left out of this test only.
- **Running away:** share the queue fills of the orders touched and not traded through, in three equal groups by how far the price ran by the end of the hour. This says why; theta already weighs each order by its cost.
- **H3, the line.** Tested is the share the queue fills among the orders touched and not traded through at the true best price, days drawn again; the difference is turned into bp with the cost of a missed order. **The transfer fails if it makes the figure dearer by more than 0.5 bp AND its range (5 to 95%) leaves out zero; then the dearest is judged.** Dearer by more than 0.5 with zero in the range: the headline is judged, and "transfer to 01:00 not shown" stands beside it.
  *Version 1 judged the dearest at 0.5 bp without asking for the range. In made-up worlds without any difference that line was crossed by noise in 6 to 38 of 100 and lost up to 9 of 100 honest passes. The new line is milder; a true 0.5 is not reliably seen by either.*

**What it says about 2024.** Theta by coarse and fine price step (step above or below 1 bp of the price), put together in the mix of the ranking's orders of 2024, on the kind and strict costs of 2024. Beside it theta of January to March 2024 alone. The bar for that is 4.5 (edge 20.5, 2.29 traded in 2024); it is shown, the gate is the one above.
*Cover:* share of the 2024 orders whose half-spread, price step and daily turnover all lie between the 5th and 95th percentile of the calibration coin-days. Under 80 of 100: "not shown for 2024" is written beside the figure; likely, since spread and step alone give 82. For small groups (hour, 2024, fine steps) the plain difference is shown first.

**Errors.** Overlapping orders are no cases. Days are drawn again (21), within them coin-days; for the ranking's own costs calendar months. Both together 5,000 times; range 5 to 95%. *Expected (skeptic, on made-up best prices):* about 0.3 bp either way, 0.5 in the harsher readings. **The gate turns where the queue fills about 26 to 32 of 100 orders in doubt;** near that it is a coin toss.

**Looks:** F2 and F5, two sizes, two bounds = 8 thetas; touched and one step beyond at the true best price; 2 transfer tests; 3 thirds; 3 groups of running away; 2 for 2024. One headline. Nothing is chosen after the figures.

**Who:** `rc-skeptic` on this plan; `rc-data` loads after his "run"; `rc-quant` builds, tests on made-up quotes first; `rc-checker` recomputes theta and the figure from this section alone.

### Trial, and what was settled before any figure (30 December 2026)

**All four limits hold on all 20 coin-days** ([data sheet](../../../../next-level/data/cr_binance_trades.md)): bars equal the store; 99.9 and 99.8% of sellers' and buyers' trades at or beyond the best price shown just before; longest hole 18 seconds; shift 0 fits best (71 against at most 57%).
*Looked at by the lead besides, no cost in it:* of the first trades of a sweep 97.5% print exactly at the best price shown just before; at shifts of 1 to 50 milliseconds nothing fits better. The rest of the 29% are large orders that eat several prices. Jumps over 1% between two trades (16 on 4 of 20 coin-days) lie in fast moves; in nearly all of them the quotes had followed a second later.

**Quant and checker wrote their readings before any figure; for the headline they agree.** Left as they are, to be seen in the comparison: H1 also for the kinder bound (checker) or not (quant); F5 moves only when the best price has passed ours (checker) or at any difference (quant).
**Settled by the lead:** H3 uses the full difference between the hour (the wanted side) and all others, as the words say; dearest = headline plus the larger of the two, never less. The bar of the small third stays 6.8 as written (4.3 unrounded; 6.7 with the rounded one).

**Condition 4 hangs on a reading, and its figures are known, since they need bars only.**
| "Largest single loss while an order rests", bar 1% of the capital | Largest | |
|---|---|---|
| the order until 02:00, filled or not (the quant's reading, written before he looked) | **1.62%** | **not met** |
| only as long as it is not filled | 0.41% | met |

The first is a purchase of 13 May 2022, filled at its limit, after which the coin fell 72% within the hour; an order at the market would have lost practically the same. **The harsher reading stands in the program, and I do not change it, having seen both.** The head decides which one he meant. The other half (one wait, bar 5%): 1.75%, met.
**Word of the head, 30 December 2026, AFTER both figures were known:** "An order rests until it is filled; after that it is the position that loses, with or without patience. So 0.41% counts and the condition is met." The program's own reading gives 1.62% and misses. Every sentence that names the gate carries this. It does not decide the cost figure.
**Also his word, before any cost figure:** where quant and checker read the plan differently on something that moves the headline, the dearer reading is the headline and the other stands beside it.
Condition 3: 100 of 100 cases at USD 1,000, 92.7 at 5,000, bar 90: met.

## The gate, before any figure

1. **Cost:** all-in cost of the ranking's own orders by the *queue* reading at most **4.3 bp a trade** (edge at 2024's strength at least twice the cost), in the whole and in two of three thirds, edge taken by third.
2. **Not only by kindness:** by the *strict* reading the edge still exceeds the cost (at most 8.7 bp).
3. **Money:** holds at USD 1,000 and 5,000 a coin; an order is at most 1% of what trades during the wait in nine of ten cases.
4. **While orders rest:** largest single loss at most 1% of the capital. **And the whole book:** in a fall the purchases are filled and the sales are not, so the neutral book stands long at the worst moment. Largest loss of any one wait from such uneven fills at most 5% of the capital.
5. **Bitget** is shown, not judged. Half the way each day (bar 5.6 bp) is a second, counted form, and its edge must be measured first.

Missed 1 or 2: closed, no book, 2025 and 2026 stay unread.

## Result of step 1 (30 December 2026)

**The figure: 4.5 bp a trade, all in (4.51; range 4.05 to 4.95). The gate was 4.3: NOT MET.** One hour at the best price, cautious queue, USD 1,000.
Condition 4 of the gate counts as met by the word of the head (0.41%), given after both figures were known; the program's own reading gives 1.62% and misses. It does not decide: condition 1 fails.

126 coin-days, 69,552 orders; put on the ranking's own 51,827. Quant 4.51, checker 4.50, own programs; the dearer stands. Tables [`crypto-r06_queue.txt`](../notes/crypto-r06_queue.txt), [`crypto-r06_checker_queue.md`](../notes/crypto-r06_checker_queue.md), [`crypto-r06_queue_build.md`](../notes/crypto-r06_queue_build.md).

| bp a trade, the ranking's own orders | USD 1,000 | USD 5,000 |
|---|---|---|
| **Queue, cautious (judged)** | **4.5** (4.1 to 5.0) | **4.6** (4.1 to 5.0) |
| Queue, kinder bound: quant; checker | 4.2; 4.3 | 4.3; 4.4 |
| Best price renewed every five minutes, cautious (no judge) | 4.5 (4.2 to 4.7) | 4.5 |
| A touch fills; one price step beyond needed (true best price) | 2.9; 5.3 | |
| From bars, with orders that take: kind; strict | 4.3; 6.3 | |
| *Hurried* | *6.6* | |

**The gate, one by one**

| Condition | Found | |
|---|---|---|
| 1. at most 4.3; two of three thirds | 4.5 and 4.6; large 3.9 (4.1), middle 4.7 (3.6), small 5.0 (6.8) | **not met** (the whole; two thirds hold) |
| 2. strict at most 8.7 | 6.3 | met |
| 3. at most 1% of the hour's trading in 90 of 100 | 100; 92.7 | met |
| 4. single loss while an order rests at most 1% | 0.41% by the word of the head, given after both figures were known; 1.62% by the program's own reading | met by his word; missed by the program's |
| 4. one wait at most 5% | 1.75% | met |

**The transfer to 01:00 UTC holds;** the headline is the dearest figure too. The hour makes it 0.13 bp cheaper (-0.44 to +0.09), the side the ranking wants 0.08 cheaper (-0.18 to +0.02).
**2024, shown only:** 5.0 bp (4.2 to 5.7) against a bar of 4.5; cover 66 (checker) or 75 (quant) of 100: **not shown for 2024.**

**What a patient order is, now measured**
- It saves **2.1 bp a trade, a third of the hurried cost.** 82% are filled resting, 14% take because the other side reached our price within the second of the way, 3% are never filled and cost about 100 bp each.
- **Of the orders in doubt (touched, not traded through) the queue fills 31 of 100,** as often when the price then ran far (33) as when it ran little (31). No sign that the queue leaves us standing exactly when it hurts; what costs is every miss.
- The forecast does not visibly make its own orders miss more.

**How firm is the no?** *Narrow, and by the point estimate, as fixed.* The range holds 4.3, and the kinder bound reaches it. What leans which way:
- *Dearer than shown:* hidden orders; H2 is not "a little": without it up to 0.3 (quant) or 0.4 bp more; an order that takes pays our own price and not the better one: 4.7; 2024 stands at 5.0.
- *Cheaper than shown:* the cautious queue is a bound; and the 14% that take. An order that is refused instead of taking and set again was not measured. It could save some tenths of a bp, perhaps enough for the gate. **It is a new variant thought of after the figure, so I did not run it.**

## The book at the measured cost (arithmetic, no return was looked at)

Fully paid, whole way each day, no leverage; swing 17%.

| Edge | Cost, bp | Edge over cost | A year | Return over swing | Largest loss in three years: middle; 1 in 10 | Seen in 23 new months |
|---|---|---|---|---|---|---|
| **strength of 2024** | **4.5** | **1.9** | **18%** | 1.1 | 19%; 31% | **43 of 100** |
| the same, ends of the range | 4.1; 5.0 | 2.1; 1.7 | 20%; 16% | 1.2; 0.9 | 18%; 20% (middle) | 49; 37 |
| **half of it** | **4.5** | **1.0** | **-1%** | 0.0 | 34%; 58% | **4 of 100** |
| the same, ends of the range | 4.1; 5.0 | 1.1; 0.9 | 1%; -3% | 0.1; -0.2 | 31%; 36% (middle) | 6; 3 |

18% looks good and stands on one thing: that the edge of 2024 is still there. On spot it had fallen by nearly half since 2023 (48 to 26 bp), and at half of it nothing is left. Two years could not tell the two apart.

## What the lead makes of it

- **Close both.** A hair below the gate would not have changed the case: a coin toss to see it, 2024 itself above its bar, no gain at half the edge.
- **Kept for every coin rule here:** hurried 6.6, patient for an hour about 4.5 bp a trade on perpetuals at USD 1,000 to 5,000 (Binance's fees, 85 contracts, May 2023 to March 2024). *Arithmetic only:* a rule that trades 0.33 a day on one long and one short dollar saves about one point a year, fully paid. No reason to touch a running depot.
- **No skeptic has attacked this result.** He attacked the plan; the head's order for a miss was to write up and close.

## What the next round should do

Nothing on this ranking. If the desk ever tests a coin rule that trades daily, charge 4.5 bp patient and 6.6 hurried from the start. The refused-and-set-again order is the one open variant, worth a look only if another rule hangs on half a basis point.

## Data

[`cr_binance_trades`](../../../data_requests/cr_binance_trades.yaml): only the drawn files, 1,296 of trades (3.5 GB) and 126 of best prices (3.0 GB), sizes from the public listing. One file does not exist (13 May 2022, a coin that had just collapsed); it is named, not replaced. 98 GB are free, about 78 stay by the tool. Raw files go once the reduced form agrees with them.
**Order of loading:** 20 coin-days with both kinds first; the rest only if the rebuilt best price passes its test. All before 1 January, noon UTC, or after the head's word.

**Word of the head, 30 December 2026:** step 0 approved, alone; trades only if it passes.

## Lead's advice before the figure (kept as it was)


*Before step 0:* approve step 0 alone, load only if it passes. **Word of the head, 30 December 2026:** so ordered.

**After step 0:** the rule says pass, my judgement says barely alive. Odds that the gate is met: 1 in 15 (before: 1 in 12). *Corrected after the skeptic's attack: about 1 in 3. My 1 in 15 counted the orders that take against the queue; the gate is nearer than step 0 made it look. Odds of a confirmed book: 1 in 12.* A pass would still be confirmed by 23 new months only half the time.
Two honest ways: (a) the small step 1 above, after the skeptic, for a number every coin rule here can use; (b) close both cards now on the arithmetic. **I would take (a),** because it is half the data and ends the question for all coin rules, not because I expect the book.

## Feedback of the head

**Verdict, 30 December 2026: useful negative.** 4.5 bp a trade against a gate of 4.3 fixed before any figure; the two programs agree to a hundredth. The gate is not moved.

- *Good:* the best measurement the center has made. The lead found that the question had been asked before and corrected charter and list; a stopper on data at hand came before the download; the skeptic's attack raised the odds of a yes and was taken all the same; two builders wrote their readings down before they opened a quote.
- *Weak:* one condition was worded so that it could be read two ways, and the head settled it after both figures were known; it changed nothing. Memory went over the rule twice.
- *What stands for every coin rule here:* a hurried trade on Binance perpetuals costs 6.6 bp all in, a patient one about 4.5. A true forecast does not visibly make its own orders miss.
- *What it means for the ranking:* at the strength of 2024 the book would make 18% a year, at half of it nothing. It fell from year to year. So the open question is the strength and not the cost, and only new days can answer it. 23 months are unread; one look would find a true gain of that size in 43 of 100 cases. The head does not spend them on that chance; the owner may think otherwise.
- *Where not:* another form of the order until a rule hangs on half a basis point.
