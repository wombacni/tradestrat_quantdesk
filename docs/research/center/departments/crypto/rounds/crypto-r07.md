# crypto-r07

Started 30 December 2026. Lead: `rc-lead`. Stage: closed. Question of the head: does a daily or shorter ranking of coins, from forecasts already stored, earn at least twice its cost when it trades only coins that have a contract with a free resting order (Binance perpetuals settled in USDC)?

## What I change after the last feedback

- **One reading of every condition, fixed before the figure.** Round 6 had a condition that could be read two ways. Here the judged figure, the two stop rules and what happens when readings disagree stand below in numbers.
- **The strength is the question, not the cost** (feedback of round 6). So the edge is judged at the strength of 2024 and not at the mean of three years.
- **Cheapest stopper first:** fee pages, then published figures, then counts without a return, then one look.

## The fee

Read by the lead on 30 December 2026 on Binance's own pages (robots.txt allows them), through a reader that quotes the page.

| When | Resting (maker), ordinary account | Taking | Source |
|---|---|---|---|
| 3 April to 3 July 2024 | **0** | 0.017% | [notice of 22 March 2024](https://www.binance.com/en-IN/support/announcement/detail/fc7732cf48cd49cf95e53aa479ed4deb) |
| July 2024 to 9 December 2025 | **not found**; a later notice says that a discount "previously set to end on 2025-12-10" went on, and the fee page names one of 11 September 2025 | not found | [fee page](https://www.binance.com/en/support/faq/detail/360033544231) |
| 10 December 2025 "until further notice" (set on 30 March 2026; before that two prolongations of about a month each) | **0** | 0.04% (0.036% paid in its coin) | [notice of 10 December 2025](https://www.binance.com/en/support/announcement/detail/03180947641b414ebcb9a6c407fe80e2) |

- **For whom:** all users "eligible" in their country, every contract settled in USDC, no volume needed.
- **It can end any day:** "amend or cancel this announcement at any time", without notice. Then the usual fee applies: 0.02 and 0.05% on Binance's general fee page as read in round 6.
- **Runs today?** Nothing found that ends it; the page has no change after March 2026. Not proven: the live fee table was empty for a program in round 6 and was not asked again.
- **A warning in the same notices:** market makers with a contract got 0.008% paid *to* them for every resting order (2024). They stand ahead of us in the queue.

## What is known before any look

- **Searches:** USDC, maker, promotion, rebate, horizon, hourly, intraday, spread, largest. USDC, promotion and rebate: nothing on this. Nearest: `cr_patient_day_rank`, `ml_coin_day_rank`, `crypto_models`.
- **The shorter horizon falls by published figures, no look spent.** The stored forecasts have 4 hours, 24 hours, 7 days. At 4 hours the trees' spread on perpetuals is 6.3 bp (`models.csv`, `spread_on_perpetuals`, monthly fits). A full turn of such a book trades about 2.4 each time, 6 bp at 2.5 bp a trade. Edge over cost is about 1 over the three years, and 2024 had less than half the three-year strength (4.5 against 9.9 on spot). *Assumption: it trades per decision as much as the daily one (long-only books: 0.79 against 0.77).* **So there is one look, not three.**
- **Large coins are not the weak part, on spot:** the 24-hour spread in the largest third is 35.6 bp against 37.7 in all (`models.csv`).
- **Counts, no return of the ranking** ([`crypto-r07_counts.txt`](../notes/crypto-r07_counts.txt)): 35 coins, 7 a side, 2.44 traded a day, so 6.1 bp a day of cost and **12.2 needed for twice**. The least traded of the 35 turns over USD 87 to 128 million a day (middle day of each year). Of the true 35 most traded perpetuals 34, 34 and 32 have a forecast (2022, 2023, 2024); the others are mostly too new.
- **The swing with 7 a side:** 20% a year for a fully paid book of random fifths (17% was computed for all coins). Three years know the edge to about 12 bp either way, one year to 22. **A single year says next to nothing.**

| Edge before costs, bp a day | A year, fully paid, at 2.5 bp | Seen in 23 new months |
|---|---|---|
| 30.0, published for all coins | 44% | 91 of 100 |
| 20.5, the same at 2024's strength | 26% | 57 |
| 10.2, half of that | 8% | 13 |
| **19.1, the bar for half of the cases** | 24% | 50 |

## Plan of the look (written before any return of the ranking on these coins was seen)

**One look, one form.** Program `scripts/research/center/crypto/r07_edge.py`; settings are those of the published ranking, nothing is chosen.

- **Coins, each day:** the 35 perpetuals with the largest median daily volume of the 30 days before 00:00 UTC, among coins with a stored forecast. Settled in USDT, because the USDC contracts begin in 2024.
- **Ranking:** trees, 24 hours, fitted monthly, 00:00 UTC, freed of volatility and beta as in round 6, now among the 35. Best fifth (7) long, worst fifth (7) short, equal stakes, renewed every day, fully paid, half on each side, no loan.
- **Held** from the first price after 01:00 UTC to the first price after 01:00 of the next day, on the contract. Funding paid or received counts into the edge. 1 January 2022 to 30 December 2024.
- **Units as in round 6:** edge = return of the long side less that of the short side, bp a day, before trading costs. The fully paid book earns half of it.
- **Cost:** 2.5 bp a trade = the 4.5 measured in round 6 less the maker fee of 2. *Assumed, not measured:* that the queue at a free price is no worse.

**The judged figure:** the mean of the three years times 0.684, the strength of 2024 (25.8 of 37.7 bp on spot, all coins, as in round 6). The mean of 2024 on 35 coins alone is shown; its error is too large to judge by.

**Stop, if either holds:**
1. judged edge under **twice the cost** (2 x 2.5 x what is traded, about 12.2 bp);
2. the net gain at the judged edge would be seen in 23 new months in **fewer than 50 of 100** cases (one-sided 5%, swing of this book; about 19 bp).

If the three-year mean passes and the judged figure does not, it is a stop, and both are stated.
**And no step 3 if it hangs on 2022:** the edge of 2023 and 2024 together, unadjusted, must also be at least twice the cost.

**Shown, decides nothing:** years; price and funding apart; long and short side; largest loss (middle case and 1 in 10 of drawn histories, and as it ran); double cost; half the edge; best month and best 1% of days; 2024 on the coins that had a USDC contract the month before (hindsight).
**What flatters:** the models' form was chosen with a view of 2022 to 2024; these years have been read many times.
**Check of the program first:** on all coins with a perpetual it must come near the published 30.0 bp, a figure already known.
**Count:** one deciding look, one beside it (USDC coins). A pass is recomputed by `rc-checker`.

## Result of the look (30 December 2026)

**No stop rule fires: 24.0 bp a day at the strength of 2024 against 12.2 needed, and a gain that 23 new months would show in 64 of 100 cases (needed 50).** Recomputed by `rc-checker` with own code: 24.5 bp and 66 of 100.
**But 2024 itself was weaker than the figure that is judged:** 14.7 bp on these coins (checker 17.5). At that strength the first rule still holds (2.4 times the cost), the second does not: 25 of 100.
Tables: [`crypto-r07_edge.txt`](../notes/crypto-r07_edge.txt), [`crypto-r07_checker.md`](../notes/crypto-r07_checker.md).

| bp a day before costs | Price | Funding | Edge | One error | Edge over cost at 2.5 bp |
|---|---|---|---|---|---|
| **2022 to 2024** | 34.2 | 0.9 | **35.0** (range 21 to 49) | 7.1 | 5.7 |
| 2022 | 50.1 | -1.0 | 49.1 | 12.2 | 8.2 |
| 2023 | 36.8 | 4.5 | 41.4 | 12.1 | 6.6 |
| **2024** | 15.6 | -1.0 | **14.7** | 12.8 | 2.4 |
| 2023 and 2024 | 26.2 | 1.8 | 28.0 | 8.8 | 4.6 |

**In money,** fully paid, half long and half short, no loan, single stake, swing 22.6% a year. Largest loss is that of drawn three-year histories (middle; 1 in 10).

| Edge before costs | At 2.5 bp a trade | Largest loss | Seen in 23 months | At 5 bp |
|---|---|---|---|---|
| judged, 24.0 | **33% a year** | **23%; 35%** | 64 of 100 | 21% |
| 2024 alone, 14.7 | 16% | not drawn | 25 | 5% |
| half of the judged, 12.0 | 11% | 33%; 55% | 16 | 0% |
| three-year mean, 35.0 (as it ran) | 53% | 17% as it ran | 94 | 42% |

- **Not only small coins, not only 2022.** The 35 largest carry the ranking (35.0) at least as well as all coins (30.1 with the same program, published 30.0). 2023 was nearly as good as 2022. **The fall from year to year is there too: 49, 41, 15.**
- **Both sides earn:** the best fifth beats the mean of the 35 by 13.9 bp, the worst trails it by 21.2.
- **Not a few days alone:** the best 1% of the days bring 8.3 of the 35.0 bp, the best month 3.5.
- **Coins that had a USDC contract the month before** (hindsight, 244 days from May 2024, 25 coins, 5 a side): 18.2 bp, one error 16.1; the 35 on the same days 13.9. No sign against, nothing shown.
- **The shorter horizon** was dropped before the look by published figures (above).

## The recomputation

Both programs pass all three conditions. The checker's first run missed the center's aim for agreement (daily correlation 0.986, aim 0.99); with the program's two input choices the weights are equal on all 1,095 days. Causes:
1. **Beta of young coins.** The stored table divides by the market's variance of all 60 days also when a coin has only 30 to 59. The checker is right that this is no proper slope. It moves the whole by 0.4 bp. *His note says that the builder of the table is not in the repository; it is (`scripts/research/center/models/r02_arithmetic.py`), and I read this in it.*
2. **Coins without beta** (43 coin-days): kept with the middle rank here, left out by him. The plan was silent. 0.4 bp on the whole, 1.4 in 2024.
3. One day with a hole in the archive (0.07 bp): the program is right.

His checks: tomorrow's forecast by mistake 68 bp, random rankings -1; no look ahead found. **He did not recompute** the drawn largest losses and the USDC coins.

## What the lead makes of it

- **The find is the pool, more than the fee.** Round 6 measured 3.9 bp a trade for the large third on USDT contracts, with their fee. At 3.9 bp this ranking on 35 large coins would still earn 2.5 times its cost at the judged strength: 26% a year, seen in 49 of 100. *Arithmetic after the figure; the large third of round 6 is roughly, not exactly, these coins.* So the free order is worth at most some 6 points a year, and if the promotion ends the rule does not die at once.
- **The weak point is unchanged: the strength.** The judged figure takes the fade measured on all spot coins (0.684). On these 35 coins 2024 stood at 0.42 of the mean. The difference is within the error, but the lower one would fail the second rule.
- **What flatters:** years read many times, model chosen with a view of them. A sister rule (`coin_neutral`, learned trees) lost in 2025 and 2026.
- **No skeptic has attacked this result;** the order named scout, quant and checker only. He should before any freeze.
- **Odds:** cost gate below met, 1 in 2; a confirmed result on unseen months, 1 in 5.

## Step 3: how the fill would be measured (plan and request, nothing loaded)

Request [`cr_usdc_trades`](../../../data_requests/cr_usdc_trades.yaml): 1.3 GB, drawn by lot ([`crypto-r07_draw.csv`](../notes/crypto-r07_draw.csv), names of days and files; sizes by month in [`crypto-r07_sizes.csv`](../notes/crypto-r07_sizes.csv)).

**A limit found in the listing: the queue cannot be seen.** Best prices with quantities (bookTicker) end on 30 March 2024; the free order began on 3 April. On the free contracts there are only trades. So the reading of round 6 with a place in the queue is not possible, and **the strict reading decides:** a resting order is filled only when a trade goes beyond its price. That is what a long queue at a free price would leave us, or less than it.

- **Data:** all trades of the USDC contracts on 36 drawn days, 10 April to December 2024, 913 coin-days, 0.9 GB; 12 of the days lie in the window whose fee of 0 is proven.
- **Best price rebuilt from the last trades** by the side that forced them, as in the first plan of round 6. These contracts trade less, so it can be old. *Test first:* 20 drawn coin-days of January to March 2024 with true best prices (0.4 GB). The middle must be off by less than 0.3 bp on average by the order's side, and half the spread by less than 0.3; if not, stop.
- **Orders:** a purchase and a sale every five minutes, one hour at the best price, USD 1,000; the rest at the market for 4 bp. An order that would trade at once pays 4 bp. Cost against the middle price at the moment. By size of coin; the hour 00:30 to 02:30 UTC and the side the ranking wants beside it.
- **Gate, fixed now: at most 3.8 bp a trade all in, strict.** That is where the net gain at the judged edge is still seen in 50 of 100 cases (twice the cost would allow 4.9). *Expected:* the strict reading was 5.3 bp on USDT contracts (true best price); less 2 bp fee about 3.3, plus whatever the thinner market costs.
- **Precision expected:** about 0.3 bp either way (round 6: 0.45 on 126 coin-days and 21 days).
- **Also to be loaded, tiny:** funding of the USDC contracts 2024, because it is not that of USDT.
- **Not answered by it:** the queue in 2025 and 2026, when the fee of 0 was better known.

## What the next round should do

1. If the head approves: load, test the rebuilt price, measure, gate at 3.8.
2. If it passes: skeptic on the look and on a full plan. The honest judge is 23 unread months, and they need forecasts fitted month by month through 2025 and 2026, which do not exist yet. Fix the pool (35 most traded, or the coins with a USDC contract at the time) before.
3. If it fails: the same ranking on the 35 with USDT contracts at 3.9 bp is a separate question for the head; it stands at 49 of 100, just under the line.

## The head's answer (gate 1, 30 December 2026, evening)

**Approved: the measurement of the fill, behind the gate of 3.8 bp, and a skeptic on the look at the same time.** The program run again gives the same output; the checker's own code agrees. I had expected the edge to sit in small coins; it does not.
What decides from here is not the three-year figure. **The edge of these coins fell to 14.7 bp in 2024, and that is the best single guess for the years after it.** The skeptic shall attack just this, and answer three questions the page leaves open:

1. **Is it a second strategy or the week ranking again?** The day-by-day link of the two fully paid books on 2022 to 2024 (the stored series of the week book is read, none of its files is touched), and what the day ranking adds beside it. The rank link is 0.41 (`models-r07`).
2. **How strong must it be in 2025 and 2026 to be told from nothing, and how likely is that,** taking the fade year by year and the sister rule that lost (`coin_neutral`) into account?
3. **Could he trade it?** 14 positions renewed every day, one hour of resting orders: what a day missed or an order filled a few hours late costs.

If the gate is passed and the skeptic leaves the look standing, the next step is a full plan, with pool, fits month by month, costs and stop rules frozen before a price of 2025 is seen.

## Plan of the measurement (30 December 2026, 21 UTC, before any trade or quote of a USDC contract was opened)

It fills in "Step 3" above. Where a word could be read two ways, the dearer reading is taken. **One figure decides.**

**Orders.** At the start of every five-minute bar from 00:00 to 22:55 UTC, one purchase and one sale at the rebuilt best price, sent at that moment, arriving one second later, resting until one hour after the moment, never moved.

**Rebuilt best price at a time:** bid = price of the last trade of that day a seller forced (`is_buyer_maker` true), offer = price of the last trade a buyer forced, both up to and including that millisecond. If bid is not below offer, the newer of the two stands and the other lies one price step away from it (at equal times the later row is the newer). Price step = smallest difference between two different prices of that contract that day. Middle = mean of both.

**Would trade at once:** a purchase whose price is at or above the rebuilt offer at its arrival, a sale mirrored. It pays its own price (not the better one) and 4 bp.
**Filled resting, strict:** the first trade after the arrival and up to the end of the hour whose price is beyond ours (below a purchase, above a sale), whoever forced it. Whole order, our price, fee 0. A trade at our price does not fill.
**Remainder:** at the end of the hour at the rebuilt best price of the other side then, plus 4 bp.
**Cost** = paid beyond the middle at the moment, signed by the side, as a share of that middle, plus the fee.

**Old prices.** A moment is *fresh* if both last trades are at most five minutes old. Moments without a trade on both sides so far that day are left out of everything. Two figures: fresh moments only; all moments. **The dearer of the two goes on.** The share that is not fresh is shown.

**Weights.** Mean over all orders of a coin-day (both sides, only moments that have both), then every coin-day counts alike.

**Interval.** The 36 days drawn again, within a drawn day its coin-days drawn again, 5,000 times, 5 to 95%. It stands beside the figure and decides nothing.

**The test of the rebuilt price, 20 coin-days of January to March 2024, first.** At the same 276 moments, rebuilt against the true best prices shown at that millisecond (bookTicker, last row), fresh moments, mean of each coin-day, coin-days alike:
1. *middle:* rebuilt less true, bp, with its sign. (Signed by the order's side, as "Step 3" says, it is zero by construction when a purchase and a sale stand at every moment; so the plain sign is taken.) Stop at 0.3 or more either way.
2. *half the spread:* rebuilt less true. Stop at 0.3 or more either way.
All moments, the size of the error without sign and thirds are shown.
3. *Added, only against us:* the strict cost of the same orders on these coin-days once with rebuilt and once with true best prices (true price for the order, the middle, the check on arrival and the remainder; the fills from the trades in both). If the true ones are dearer, the difference is **added** to the figure; if cheaper, nothing is taken off.

**The judged figure = the dearer of fresh and all, plus that addition. Gate: at most 3.80 bp, not rounded.**
Quotes that end before the hour is over or a coin-day whose trades do not reach the hour: use what is there, count it.

**Shown, decides nothing:** the parts (fee, price of the filled, run away, taken at once); share filled, taken, missed; a touch fills; thirds of the coin-days by the value traded that day; moments 00:30 to 02:30 UTC against the others; the side the ranking of that day's 00 UTC wants (upper half purchase, lower sale) against the other; days to 3 July against later ones; USD 1,000 and 5,000 as a share of what trades in the hour. By the strict reading the size of the order does not change its fill.
**Funding beside it:** funding of the USDC contract less that of the USDT contract of the same coin, 2024, bp a day, mean and by coin; and on the positions of the ranking that have one (from May 2024), what it changes a day.

**Looks:** 3 of the test, 2 costs (fresh, all), 1 touch, 3 thirds, 2 hours, 2 sides, 2 periods, 1 funding = 16. One decides. No other wait, price or form.
**Who:** lead loads; `rc-quant` builds (tests on made-up trades first); `rc-checker` recomputes from this section alone; differences on the figure: the dearer counts.

## Result of the measurement (30 December 2026): stopped at its test

**The rebuilt best price failed. Half the spread came out 0.70 bp too wide, the limit was 0.3. So the 913 files were not loaded and there is no figure for the gate: neither met nor missed.** Two programs, written apart, agree to the last digit shown.
Tables [`crypto-r07_fill_test.txt`](../notes/crypto-r07_fill_test.txt), readings [`crypto-r07_fill_build.md`](../notes/crypto-r07_fill_build.md), recomputation [`crypto-r07_fill_checker.md`](../notes/crypto-r07_fill_checker.md).

| 20 coin-days, 8 January to 26 March 2024, bp | Found | One error | Limit | |
|---|---|---|---|---|
| Middle, rebuilt less true | -0.12 | 0.04 | 0.3 | holds |
| **Half the spread, rebuilt less true** (true 0.72, rebuilt 1.42) | **+0.70** | 0.07 | 0.3 | **stop** |
| Strict cost of the same orders: rebuilt; true | 3.00; 2.98 | 0.18 (difference) | shown | no addition |

- **It is no accident of a few days:** too wide on all 20. The two smaller coins, 1000PEPE and WLD, are among the worst (1.5 and 1.4). *Likely reason, not tested:* after a move one of the two last trades is old news, and the gap between them stays too wide.
- **The equal cost does not lift the stop.** The parts differ: 6% of the orders take at once by the rebuilt price, 13% by the true one; run away 3.9 against 3.0 bp. Two errors cancel here, and nobody knows whether they cancel on thinner coins or later months.
- **What the 3.0 bp is not:** the cost for this rule. 18 of the 20 coin-days are six large coins (Bitcoin, Ether, Solana, XRP, Dogecoin, BNB), all before the free order began. One error is 0.33.
- **Not computed, because the measurement stopped:** hours, side the ranking wants, periods, funding of the USDC contracts. The funding file is loaded and unread; 0.26 GB lie in the store.
- *Fault of mine:* the data sheet was written after the first use and not before, as section 6 of the handbook asks. The checks of the loader (checksum, read back, order of time, missing numbers) had run before.

## The skeptic

[`crypto-r07_skeptic.md`](../notes/crypto-r07_skeptic.md). **Verdict: "the look stands with limits, as a description of 2022 to 2024 ... As a forecast it is weaker than the page says. I expect about 15 bp a day in 2025 and 2026, not 24, and one chance in three that 23 months show it."** No error found, no hidden bet. I recomputed his link and the late orders with my own code: equal to within 0.3 bp.

1. **A second strategy?** Yes over three years, not shown for 2024. Daily link with the confirmed week book 0.16, on its worst days near zero.

| % a year, one error | 2022 to 2024 | 2024 alone |
|---|---|---|
| Day book beside the week book | 47.7 ± 13.1 | 13.6 ± 23.7 |
| Week book beside the day book | 13.0 ± 6.9 | 7.8 ± 11.7 |

2. **How strong, how likely?** At 2.5 bp a trade the true edge must be **20.8 bp** to be seen in half of the cases (my plan said 19, with a smaller swing), at 3.8 bp 24.0. He signs **33 of 100**; his starting views give 7 to 89. 0.684 is defensible for the end of 2024 (shrinkage gives 25 bp), but holds no discount for the years after: 14.7 is the better guess there.
3. **Could he trade it?** A missed day costs 0.06% of the money. **Late orders cost the strategy.**

| All orders late by | Edge, bp a day | 2024 | 2024 a year at 2.5 bp |
|---|---|---|---|
| on time, 01:00 UTC | 35.0 | 14.7 | 16% |
| 3 hours | 29.2 | 5.8 | -1% |
| 6 hours | 26.1 | 3.2 | -5% |
| 12 hours | 21.7 | 0.0 | -11% |

- **His points that change the decision:** (a) at 14.7 bp the first rule (twice the cost) allows only **3.0 bp a trade**, not 3.8; (b) by the week ranking's result page only 49 coins a day had a forecast in 2026 and 34 in its third quarter, so a pool of 35 may not exist: count first; (c) a purchase and a sale at every moment hide what the ranking loses while its own orders rest, up to about 0.8 bp a trade (suspected).
- **Limits he adds:** three coins (TRB, SOL, WAVES) bring 12 of the 35 bp; at 14.7 bp the largest loss is 30% in the middle case and **49% in 1 of 10**.

## What the lead makes of it now

**No full plan and no read of the 23 months now.** Reasons, by weight:
1. **The case for cheap trading is not shown,** and the bar is lower than I set it. If 2024 is the guess, 3.0 bp is the most a trade may cost. The only strict figure we have, on six of the largest coins, stands at 3.0.
2. **The read would probably not decide.** One chance in three, and a miss would close nothing: at 14.7 bp a true gain stays unseen in 75 of 100 cases.
3. **2024 needs orders on the minute.** Three hours late and that year's gain is gone.
4. I accept the skeptic's correction: 24.0 was the wrong figure to judge the future by. The look passed its rules; the rules were kind.

*My odds:* a confirmed result from the 23 months 3 in 10; confirmed **and** cheap enough to trade 1 in 6 (before: 1 in 5).

**What could still be done, only on the head's word and as a new, counted measurement** (I have seen the 20 coin-days, so it is not blind): the strict cost at the TRUE best prices of USDC contracts, which exist from January to 30 March 2024. It needs no rebuilt price, but these are 13 contracts and three months before the free order. It would not answer what a queue at a free price does. I advise against it.
**What would change my mind:** forecasts written down day by day from now on for the 35 coins, without money, as a by-product of a depot that runs anyway; or a source of best prices for the time of the free order.

## What the next round should do

Nothing on this ranking until one of the two exists. This replaces the section of the same name further up. For any coin rule that wants the free order: cost on USDC contracts is **unknown**, and trades alone cannot give it.

## Feedback of the head (30 December 2026)

**Verdict: closed as not decidable. The find is real for 2022 to 2024 and new: the day ranking works on the 35 most traded coins, and it is not the week ranking again (daily link 0.16). It is not a strategy: it faded every year and nobody knows what trading it costs.**

- **2025 and 2026 stay unread.** The rule was fixed before the look: 23 months must show the gain in half of the cases. I had called 14.7 bp the best guess for the years ahead; there it is 25 of 100 at 2.5 bp a trade, 15 at 3.8 (recomputed). A rule that passes only at the kinder of two figures has not passed.
- **Waiting costs nothing.** The archive does not change, so forecasts fitted month by month can be made later from the same files. At 24 bp, 16 months decide in half of the cases, at 14.7 it takes 67. So the question comes back by itself with more months, or never.
- **Good:** the test of the rebuilt price stood before the load and stopped it, although the cost it gave looked fine (3.00 against a gate of 3.8). The lead said why that figure must not be used. The program and the checker agree to the last digit.
- **Weak:** my own gate of 3.8 belonged to 24 bp and not to 14.7; the skeptic saw it. The data sheet came after the first use.
- **For all departments:** a daily coin rule earns by the minute. Three hours late cost 2.4 bp a trade, as much as the trade itself. Every plan of a daily coin rule states what late orders cost.
- **Where next:** nothing on this ranking until best prices from the time of the free order exist, or many more months.

**Owner's decision, 30 December 2026 (by Telegram, 22:41): the day-ahead coin ranking is dropped.** 2025 and 2026 are not read for it, and nobody takes it up again without the owner's word, also not when more months or better cost data exist.
