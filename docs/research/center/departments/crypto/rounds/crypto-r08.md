# crypto-r08

Started 31 December 2026, 01:29 UTC. Lead: `rc-lead`. Stage: scouting, with step 1 allowed. Question of the head: can the prices at which borrowed positions are closed by force be estimated from open interest, and does a move into or through such a band earn anything after costs?

## What I change after the last feedback

- **The cheapest stopper first.** Rounds 6 and 7 ended on a cost and on a price that could not be rebuilt. Here the first question is whether the map sees anything, on open interest and hurried trades, before any return.
- **One reading of every condition**, in numbers, written before the figure.
- **The rival explanation gets its own map.** The same machine is fed without open interest. If that map does as well, ours is a drawing.

## What the memory says

Searches with my own words: forced closing; open interest; liquidation; stop loss cluster; deleveraging; margin call; level breakout support; crossing; price level; cost basis; underwater; disposition; overhang; cascade; climax; selling pressure; stops; round number. Then grep over plans and results.

**A correction to the charter: half of "burnt" was asked before.** `crypto_map` has the pair of tests B3L, "forced closing": an hour of hurried selling (four usual hours down, five times the volume, 55% sold by takers) with open interest down 5% or more, against the same hour with open interest down less than 1%.

| B3L, to 2024 (open interest of all coins from December 2021) | What came back, more than after the same fall without closings | Error | Cases (with; without) |
|---|---|---|---|
| 4 hours, perpetuals | **0.1 bp** | 8 | 9,580; 1,704 |
| 24 hours, spot | **20 bp** (p 0.14; 2024: -50) | 19 | 2,405; 2,956 |

So a real drop of open interest alone brought nothing back in four hours, and the error was small enough to have shown 27 bp. What is new is only the **band**: whether those who left were the ones who had to. That lowers the odds of "burnt". Not asked before: where the positions were opened, and the move *into* a band ("fuel").

## Sources read

- Forced sellers use high leverage: 58 and 60 times on average (longs, shorts), and 3.5% and 1.9% of the open contracts a day are closed by force (Cheng and others 2021, BitMEX, arXiv 2102.04591; abstract, figures of the text from a search summary).
- Binance, August 2021: maintenance margin 1% for the tier of 21 to 50 times, 2.5% for 11 to 20, 5% for 6 to 10; the tier goes by the size of the position, not by the leverage chosen; Bitcoin and Ether 0.4% in the smallest tier (search summaries only; the site is closed to us).
- Glassnode's bands come from Hyperliquid's true positions; no figure on what the price does there (page read). Vendors' maps estimate from open interest with assumed leverage; nobody was found who checked one against real closings.
- Seven cascades of Bitcoin (arXiv 2607.27070, read through a reader): uses the same Binance files, has no levels and no return afterwards.

## Quality of the open interest

Program `scripts/research/center/crypto/r08_quality.py` (all 226,202 files to 31 December 2024; nothing later opened), output [`crypto-r08_quality.txt`](../notes/crypto-r08_quality.txt).

- **The history is a year shorter than the charter says.** Only Bitcoin goes back to September 2020. **Every other coin begins on 1 December 2021 or later** (137 on that day). So the looks with returns have 2022 for the first and 2023, 2024 for the confirming one.
- **Time stamp: the end of the five minutes.** 200 drawn coin-days: the taker ratio in a row equals that of the bar that *ended* at the stamp (distance 0.000; the bars before and after 0.44 to 0.60), in every year. The price inside (value over coins) lies 0.5 to 2.4 bp from the close at the stamp, 8 to 19 bp from the next ones. *When it was published live is not known;* the desk's tables use it five minutes later.
- **Holes are few:** 96 to 99.8% of coin-days are full, a hole over an hour in 0.02 to 0.13%. Between files 98 holes with 4,997 missing days, mostly 2024. Empty values on 0.3 to 2% of coin-days. A false jump and back on 1 day in 10,000; steps over 30% on 0.2%, the largest at the end of a contract.
- **Vanished coins are in:** 45 of 392 contracts end before December 2024, LUNA, BZRX and BTT among them.
- **How fast it renews:** its rises within a day add up to 27% of the open contracts in 2022, 19% in 2023, 16% in 2024 (middle coin).
- **Prices in the store:** five-minute and hourly bars of 365 perpetuals, to 31 December 2024. No download is needed.

## The map, in formulas (written before it was run)

For each perpetual, steps of five minutes. `N(t)` open contracts in coins, never in dollars. Two books, longs and shorts; each always adds up to `N`, because every contract has both.

1. **Crossed:** all longs whose closing price lies at or above the bar's low are taken out (`W`); shorts likewise with the high.
2. **New or gone:** if `N(t)` is above what is left, the difference is opened at the bar's price `P = (high + low + close) / 3`. If it is below, everything left shrinks in proportion, because nobody knows who left. A band that was crossed without a fall in open interest is thus handed to new holders at today's price.
3. **Closing price** of a long opened at P with leverage L: `P (1 - 1/L) / (1 - m)`; of a short: `P (1 + 1/L) / (1 + m)`.
4. **Load** of a stretch of price: contracts whose closing price lies in it, over `N`.

| Setting | Value | Reason |
|---|---|---|
| Leverage | a quarter each at 5, 10, 20, 50 | the round steps of the slider; no split is published for Binance; equal because nothing speaks for another; over 50 is gone within minutes; under 5 lies 20% and more away. Closing at about -19, -9, -4, -1% |
| Maintenance margin m | 1%; Bitcoin and Ether 0.5% | the smallest tier: private accounts are the ones closed by force |
| Decay | none added | the rises of open interest within the day already renew the book; that rate is measured, not chosen |
| Steps of price | 0.25% | a quarter of the nearest distance |
| Start | everything open on the first day is "unknown" and has no band; a coin counts once under 25% is unknown | the entry is not known |

**Neighbours, checked for robustness and counted:** (a) leverage 10 and 25 only; (b) half of the book renewed every day on top; (c) m = 2.5%. No other setting is tried.

**Two maps without open interest,** same machine, same leverage: `N` constant, and a share of the book renewed in each bar at that bar's price. *Even:* the same share in every bar. *By volume:* in proportion to the dollars traded. The share is the coin's mean rate of the 30 days before. These are the "old price levels" that a chart shows. Only what our map knows beyond them comes from open interest.

## Plan of step 1: does the map see forced closings? (written before any figure)

- **Reads:** open interest, taker purchases and volume, and prices up to the end of the hour in which the band is crossed. **No return after the hour.** The head allowed 2021 and 2022; there is open interest for all coins only from 1 December 2021, so it is December 2021 to December 2022 (changed before any figure of the step existed). *First half* = to 30 June 2022, *second half* = from 1 July.
- **Time stamp:** a row is the state at the end of its five minutes (checked below), so open interest at stamp t goes with the bar that ended at t.
- **Case:** a full hour of an eligible coin (the universe of `crypto_map`: 30 days old, USD 5 million a day) whose low lies at least one usual hour (`usual_hour` of `crypto_map`: typical size of an hourly return, 30 days) below its start. Not used: hours with a hole (fewer than 11 of 12 bars, or open interest without a change in more than 6 of 12 steps), 24 hours after a hole, both holes of 2022, outages.
- **Load crossed, B:** the load between the hour's low and its starting price, from the map as it stood at the start.
- **Measured in the same hour:** fall of open interest, % of its start; share of the volume sold in a hurry less the share bought.
- **A. Equal pairs.** Thick = top tenth of B among the cases of the same month. Each gets up to three controls with B below that month's median, from the same quarter, third by size and six hours of the day, another day, nearest in: move to the low, move to the close, past 24 hours, past 7 days, usual hour, how far the low lies below the lowest price of the last 24 hours and 7 days (0 if it does not), change of open interest in 24 hours and 7 days, renewal rate, last funding, and **the load of both maps without open interest**. Every measure is turned into a normal score; a thick hour without a control within 0.6 (root mean square) is dropped and counted. How alike the pairs are is shown.
- **B. All cases in one equation:** fall of open interest on B, both loads without open interest, all of the above in fifths (move to low by move to close crossed), month by size, hour of day. Errors by day over all coins.

Changes of open interest in an hour are cut at 20%. Neighbours a and c are judged against maps without open interest that have *their* leverage or margin. All figures of settings stand in `config/research/cr_forced_map.yaml`.

**Mended on made-up outcomes, before any real one was read** (open interest and orders replaced by noise that knows only the maps without open interest; the true loads were used):
- Our load and those of the two maps without open interest rank the hours almost alike (0.92 and 0.93). So "thick" by the load itself found controls for 6 in 100 cases, and unlike ones. *Now:* thick = top tenth, control = lower half of the month's **extra load**: what our map shows beyond a straight line on both other maps. That is exactly what open interest adds. 94 in 100 find controls.
- The first two versions of the method reported an effect where none was. Now what is still unlike in a pair is taken out by a line fitted on the controls, and the equation holds every measure as a line, its square and in fifths. Made-up: no effect gives t of -0.6 to 0.9, a planted 3 contracts in 100 gives t of 2.4 to 4.0 in the pairs and 9 in the equation. The noise was calmer than the real figures, so this shows that the method is not crooked, not how much it can see.

**It sees something only if all four hold:**
1. in the pairs open interest falls by at least a fifth more than in the controls, t of 3 by day, above zero in both halves;
2. in the equation B has t of 3, above zero in both halves;
3. in the pairs the hurried sellers' surplus is larger, t of 2;
4. with each of the three neighbours the difference of (1) keeps its sign with t of 2.

If 1, 2 or 4 fails: **stop, the map is a drawing.** If only 3 fails: positions go but not in a hurry; then "fuel" falls, because it needs hurried orders.
**Beside it, decides nothing for the falls:** the mirror for rises (bands of shorts). It must pass by itself before a claim on rises is made. *What the step cannot tell:* a forced closing from a stop order that lies at the same distance.

## Result of step 1: the map is a drawing. Stop

Output [`crypto-r08_see.txt`](../notes/crypto-r08_see.txt); program `r08_see.py`. 429,066 falling hours of 159 coins on 389 days, December 2021 to December 2022.

**In words: where our map saw much more forced selling than the price history alone explains, no more positions disappeared and fewer hurried sellers came than in equal hours without it.** What the map draws is where the price has been. Open interest adds nothing.

| Falls | Thick band | Equal hours without | More, after what is unlike | t | Halves | Condition |
|---|---|---|---|---|---|---|
| estimated forced closings crossed, % of open contracts | 7.7 | 5.1 | | | | |
| **1.** open interest gone in the hour, % | 0.46 | 0.41 | **-0.04** (needed +0.08) | -1.4 | -0.10, +0.01 | **missed** |
| **2.** equation: gone for each 100 contracts of load | | | **-1.3** | -0.8 | -4.3, +4.1 | **missed** |
| **3.** surplus of hurried sellers, % of volume | 7.2 | 8.1 | **-0.35** | -3.5 | -0.33, -0.37 | **missed** |

| **4.** Neighbours, open interest gone | More | t | Equation, t |
|---|---|---|---|
| a, leverage 10 and 25 | +0.21 | 6.4 | 3.8 (first half 0.9) |
| b, half the book renewed a day | +0.32 | 9.3 | 3.4 (first half 0.7) |
| c, margin 2.5% | +0.02 | 0.5 | 0.8 |

Needed in all three: **missed** by c. **Rises** (bands of shorts): all four missed; open interest gone -0.35 (t -7.0), hurried buyers 0.00.

- **Two neighbours look alive, and I do not follow them.** In neither do hurried sellers appear (t -0.8 and 1.1), and the equation holds only in the second half. b is explained by the look below: it came from the extra renewal, that is from recent prices, not from open interest. a is not explained; to take it now would be choosing the setting after the figure, on a sign that a rule could not use.
- **How sure is the no?** Of 100 contracts the map calls forced, -1.3 went (error 1.7) beyond what the price history explains. More than about 2 are excluded for this map; 5 would have given t 3. (Setting a says 4.)
- **Why it fails, most likely:** 0.92 and 0.93 rank correlation with maps that know no open interest; and it lets 23% of all open contracts be crossed by the price on a mean day, against 3.5% closed by force at BitMEX. So most of what it calls a band is not there: people put in more margin, close before, or never had that leverage. Net changes in five minutes also hide who came and who went.
- **What it does not say:** that forced closings do not exist or do not move prices. It says they cannot be located from the open interest of all accounts together.
- **Checked:** the fast map against a plain list of positions on made-up prices and on five real coins (first twelve days, correlation 0.996 to 0.999, [`crypto-r08_slow.txt`](../notes/crypto-r08_slow.txt)); the method on made-up outcomes, before; no look ahead (test). Not recomputed by a second agent: nothing is claimed.

### Added after the figures were seen: one look to explain, it decides nothing

Neighbour b (half of the book renewed every day) differs from the two maps without open interest in *two* things: open interest and the extra renewal. So its difference may come from recent prices alone. One counted look: neighbour b against maps without open interest that are renewed just as fast. The verdict above stands whatever it shows.

**Shown** ([`crypto-r08_see_explain.txt`](../notes/crypto-r08_see_explain.txt)): the difference of +0.32 turns into **-0.08** (t -2.8), hurried sellers -0.49 (t -5.7), equation t 0.4. Neighbour b saw recent prices.

## Count without a return: definitions (written before counting)

Asked for by the head; made although step 1 has stopped the map, so that the card says what a look with returns could have shown. December 2021 to December 2022.
- **Fuel** (short): a coin fell at least two usual hours in four hours, and the load within two usual hours below the price is in the top tenth of all eligible coin-hours of the 30 days before.
- **Burnt** (long): in one hour the price fell at least a usual hour and crossed a load in the top tenth of such hours of the 30 days before, and open interest fell by at least half of that load.
- Both: first case of a coin in 24 hours; trade one hour later; held 4 or 24 hours; result less the mean of all eligible coins. Only the scatter is printed, after the mean was taken off; the mean itself is not shown. Error by day over all coins, with three controls a case (a third more variance).

**Counted** ([`crypto-r08_count.txt`](../notes/crypto-r08_count.txt)). Chances of 100 at a one-sided 5%; net = after 13.2 bp in and out.

| | Cases in 2022 | Days with one | A day, middle; largest | Scatter of a case; error, one year | Seen gross at 30, 20, 15 bp, one year | Net above zero, one year; three years like 2022 |
|---|---|---|---|---|---|---|
| Fuel, 4 h | 16,274 | 385 of 396 | 35; 137 | 158; 1.3 bp | 100, 100, 100 | 100, 100, 38; 100, 100, 75 |
| Fuel, 24 h | same | same | same | 411; 3.0 | 100, 100, 100 | 100, 73, 15; 100, 99, 27 |
| Burnt, 4 h | 1,610 | 288 | 3; 35 | 229; 6.4 | 100, 93, 76 | 84, 28, 9; 100, 58, 12 |
| Burnt, 24 h | same | same | same | 613; 23 | 37, 22, 16 | 18, 9, 6; 35, 13, 7 |

So the head's arithmetic was right that the store could decide it, with far more cases than thought. 2023 and 2024 were not counted: the stop came first. "Fuel" as defined is no rare event, 35 coins a day; with a stake for each it would be a book, not a bet on single cases.

## Ideas and decisions

| Card | What | Lead's advice |
|---|---|---|
| [`cr_forced_map`](../../../ideas/cr_forced_map.yaml) | both claims, fuel and burnt, on the estimated map | **reject; no look at returns.** Step 1 was written to stop it and did |

## Plan of the looks with returns

**None is handed in.** The charter and the plan stop here. What it would have been, for the record: fuel sold short at 1 hour's delay, 4 hours held; burnt bought, 24 hours; each against three equal hours; dropped under 27 bp gross or if ten days carry half. Even before step 1 "burnt" stood badly (B3L: 0 bp in 4 hours, 20 in 24).

## What the next round should do

1. **Nothing further with estimated bands from open interest**, on this or any exchange that states only the sum: other leverage, decay or margin is the same drawing. Reopen only with positions account by account (true closing prices).
2. **Correct the desk's memory on open interest:** all coins but Bitcoin begin on 1 December 2021. Every record that says "open interest from 2020 or 2021" (`crypto_map` B3L, B4, D, O5; `coin_neutral`; the inputs of `crypto_models`) had it for three years, not four. No result falls by it, as far as I see; the data sheet should say it.
3. The five-minute stamp is the state at the END of the five minutes (now measured), useful for any later use.

## Feedback of the head

31 December 2026. **Verdict: agreed, stopped at step 1; closed as a useful no.** I read the tables behind the page and counted the first files of open interest by coin myself: 677 contracts, only Bitcoin before December 2021.

- **Good.** The rival explanation got its own map, and that decided the round: 0.92 rank correlation with a map that knows no open interest. The method was tried on made-up outcomes first and mended there. A neighbour setting with t 9.3 was not grabbed but explained. Half a wrong assumption of mine ("never asked") was found in the memory: `crypto_map` B3L.
- **Weak.** Nobody recomputed it, and neighbour a (leverage 10 and 25) stays unexplained. For a measurement that claims nothing both are bearable; whoever takes the map up again begins there.
- **My own part.** I gave the span of the data from a sheet and not from the files; the history was a year shorter. From now on the first count of a round is the first day of each series.
- **Not next:** bands from summed open interest with other settings, here or at another exchange. Positions by account exist only for Hyperliquid, without the collateral that fixes the closing price, and only in locked months. No request for them now: B3L found nothing coming back after real closings.
