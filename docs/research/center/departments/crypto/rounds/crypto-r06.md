# crypto-r06

Started 30 December 2026. Lead: `rc-lead`. Stage: testing (step 0). Question of the head: what does a patient (resting) order on Binance perpetuals really cost, and does the day-ahead ranking of `crypto_models` then earn at least twice its cost?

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

## The gate, before any figure

1. **Cost:** all-in cost of the ranking's own orders by the *queue* reading at most **4.3 bp a trade** (edge at 2024's strength at least twice the cost), in the whole and in two of three thirds, edge taken by third.
2. **Not only by kindness:** by the *strict* reading the edge still exceeds the cost (at most 8.7 bp).
3. **Money:** holds at USD 1,000 and 5,000 a coin; an order is at most 1% of what trades during the wait in nine of ten cases.
4. **While orders rest:** largest single loss at most 1% of the capital. **And the whole book:** in a fall the purchases are filled and the sales are not, so the neutral book stands long at the worst moment. Largest loss of any one wait from such uneven fills at most 5% of the capital.
5. **Bitget** is shown, not judged. Half the way each day (bar 5.6 bp) is a second, counted form, and its edge must be measured first.

Missed 1 or 2: closed, no book, 2025 and 2026 stay unread.

## Data

[`cr_binance_trades`](../../../data_requests/cr_binance_trades.yaml): only the drawn files, 1,296 of trades (3.5 GB) and 126 of best prices (3.0 GB), sizes from the public listing. One file does not exist (13 May 2022, a coin that had just collapsed); it is named, not replaced. 98 GB are free, about 78 stay by the tool. Raw files go once the reduced form agrees with them.
**Order of loading:** 20 coin-days with both kinds first; the rest only if the rebuilt best price passes its test. All before 1 January, noon UTC, or after the head's word.

**Word of the head, 30 December 2026:** step 0 approved, alone; trades only if it passes.

## Lead's advice

**Approve step 0 alone, and load only if it passes.** It is free, light on the machine and uses 46,934 orders. If the head would rather save days before 1 January, trades and quotes can be loaded beside it.
I would not call this a likely way to a strategy: the known figures put the honest cost between 4.6 and 8.9 bp against a bar of 4.3, and even a pass is confirmed by 23 months only half the time.
