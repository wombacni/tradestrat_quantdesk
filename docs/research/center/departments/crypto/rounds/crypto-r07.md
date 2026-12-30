# crypto-r07

Started 30 December 2026. Lead: `rc-lead`. Stage: testing; measurement of the fill approved on 30 December 2026. Question of the head: does a daily or shorter ranking of coins, from forecasts already stored, earn at least twice its cost when it trades only coins that have a contract with a free resting order (Binance perpetuals settled in USDC)?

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
