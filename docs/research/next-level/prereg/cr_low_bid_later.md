---
id: cr_low_bid_later
title: "Is it paid to buy the coin market in a crash with small standing orders 15% under the price? The unchanged rule of crypto-r10 on 2025 and 2026"
team: "research center, department crypto, round crypto-r10"
published_evidence: []
role: alpha
universe: "USDT perpetuals of the Binance archive that are coins, ended ones included, with 5 million dollars in the 24 hours before the order; 25 drawn by lot each hour"
dataset: "ext/crypto_archive: Binance USD-margined perpetuals, five-minute bars from the raw files"
dev_start: 2021-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-11-30
replication: []
benchmark: "the contracts that could be drawn in the same hour and were not at their bid, bought at the close of the same bar and sold at the same time at the same cost; Bitcoin beside it"
factors: []
headline: grid_average
grid: {}
costs: {bps: 7.5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "25,000 dollars lying ready, 25 fixed stakes of 1,000, fully paid, nothing put back, no loan"
falsified_if:
  - "AGAINST if the mean per event or the dollars of the account after cost are zero or below"
  - "not CONFIRMED unless lines 1 to 6 hold, both lower ends lie above zero and at least six crowd events in at least four separate episodes lie in the period"
ppy: 365
lag: 1
max_tier: B
---
# cr_low_bid_later: the low bid on 2025 and 2026

**Status.** Written on 31 December 2026; whether and at which commit it is frozen stands in `frozen.csv`. No price, funding rate or count of 2025 or 2026 was opened for it. The six lines were written before the single trades of 2021 to 2024 were read; those left the rule alive the same evening. Afterwards the skeptic's harsher condition on CONFIRMED (four separate episodes) and the words on holes, coins, funding and the order of the read were added; nothing was made softer.

**Plainly.** In a crash within an hour the whole coin market tended to come back within four hours. Does somebody earn who leaves 25 small, fully paid orders 15% under the price and sells four hours later? The claim is "**paid for buying the coin market in a crash**", not "the thrown-away coin is too cheap": in 2023 and 2024 the coins that were not filled came back as much an event.

## 1. What is known

[Round page](../../center/departments/crypto/rounds/crypto-r10.md), 2021 and 2022 / 2023 and 2024, five-minute bars, after cost:

| | Resting bid | Bought at the next bar | The others, from the close of the fill bar |
|---|---|---|---|
| Mean per event | 4.30 / 3.25% | 3.48 / 1.62% | 2.2 / 2.0% before cost |
| Dollars a year | 8,060 / 8,760 | 8,280 / 6,730 | |
| Sharpe ratio above bills, middle of the lots | 2.12 / 1.91 | 2.12 / 1.43 | 1.57 / 1.18 (Bitcoin held -0.03 / 1.91) |

23 crash events in four years make 76 and 96% of the dollars. 2022 made nothing. Largest loss 42% of the starting money (19 May 2021).
**Not blind:** 2021 to 2024 were read. Of the later years everybody knows, the writer too, that 10 October 2025 was the largest day of forced closings so far and that many coins fell by half and more within minutes. What the rule made there is not known. Other coin rules of the desk have read these years (`locked_reads.csv`), never for this question.

## 2. The rule (headline), unchanged

Word for word the plan on the round page, frozen in ad835cc5, settings [`cr_low_bid.yaml`](../../../../config/research/cr_low_bid.yaml): bid 0.85 x the close of the bar that ended five minutes before the full hour, untouched for 60 minutes; fill = first bar with a low 0.5% under the bid, 100,000 dollars traded and no standstill, price paid the bid; sale at the first trade four hours after the end of that bar; cost 0.15%, 1% more in hours with over 50 fills in the market; an ended contract is a total loss; 25 places by lot, 2,000 lots; an event = fills within 24 hours; the figure = mean over the events each lot met.
Bids from 1 January 2025, 00:00, to the last whose sale lies before 1 December 2026. One period, no halves; the years are shown apart.

**When the price is already below the bid on arrival.** The order is a plain limit order, never "resting only": it is then filled at once by whoever offers, at the lower price of that moment. The rule books the bid all the same, so the shown result is the worse one, and the higher fee of a hurried order lies inside the 0.15%.
It was rare: the first price of the hour lay under the bid in 14 of 1,725 fills (10 hours, one fill a lot) and in 1 of 2,456 ([count](../../center/departments/crypto/notes/crypto-r10_arrival.txt)); without them 4.42 and 3.25% an event. In the single trades of 20 crowd hours the price stood below the bid on arrival in 3 of 195 fills, at most 3% below; all three were served within a minute.
The exchange may refuse a buying order too far above its own price (by its documents a factor that differs by contract, 1.15 as an example). One fill of the 4,181 lay beyond that, five beyond 5%, none after 2022. In 2025 and 2026 a day like 10 October may hold more. So it is printed beside the word: number and dollars of such fills, and everything without those whose first price of the hour lies more than 5% under the bid (refused, no fill). **If the word changes without them, the lower word counts.**

**Holes, ends, new units.** No bid without a traded bar five minutes before; no fill with a missing bar between reference and fill, or while the exchange stands still (two bars in a row without a Bitcoin trade): a hole cannot make a fall. *A hole or a halt at the sale:* sold at the first trade after it, however late; the place stays taken. A silence of more than five days ends the contract: total loss, and what trades later under the name is another contract. A contract whose price changes its unit is cut there in two, as if it had ended and begun again; a position held over the cut is a total loss.

**What is a coin.** In: every USDT perpetual of the archive that is not excluded in `ext/crypto_archive/plan/universe.csv` (store, sha256 `cc452af7283fe1ff...`, drawn on 25 December 2026 from names and first months alone, before this idea existed) and whose name is not under `identity.not_a_coin` in [`crypto_base.yaml`](../../../../config/research/crypto_base.yaml) (sha256 `b4114e565845fdbd...`). Out by it: metals, shares, indices, baskets, stable and state money, wrapped coins, and every contract first seen from December 2025 on that has neither a spot pair nor a place on the list of coins in `config/crypto_archive.yaml`. A few real coins are lost that way, and those of 2026 were chosen with later knowledge: a contract of that time is in if it had a spot pair on 25 December 2026 (65 of 666 names), so coins that failed early are more likely missing. The program refuses other lists. All names in and out are printed by the first step, without a price.

**Funding** paid and received is printed beside the figure for headline and form N: at each stamp while the coin is held, rate x last price before it. It is no part of a line: 42 dollars a year in 2023 and 2024.

## 3. The second look, a line of its own

**Form N:** the same lots and fills, bought not by a resting order but at the opening price of the bar *after* the fill bar; same sale, same cost. It was thought of after the figures of 2021 to 2024 were seen and counts as a second look: its best word is WORTH WATCHING, whatever its range; its lower ends are printed at 2.5% instead of 5% and are no hurdle. The headline's word never leans on it.

| Headline | Form N | What follows |
|---|---|---|
| holds | holds | The headline's word stands. The money does not hang on the queue |
| holds | fails | The money lies in the price inside the bar. No depot and no Passed before single trades of the crowd events *of 2025 and 2026* have been read by the rule of `cr_low_bid_trades` |
| fails | holds | The rule is not confirmed, in its own words. Form N may only be written down, frozen, and watched on days to come; no Passed, no depot |
| fails | fails | Closed. No other depth, time, crowd filter, stop or number of places is tried on these years |

"Holds" = lines 1 to 6 of section 5.

## 4. Yardstick

For each fill: the mean of all contracts that could be drawn in that hour and had not traded at their bid by the end of the fill bar, bought at the close of that bar, sold at the sale of the fill, same cost (also the extra 1%), same lots, same event weights; as an account the same stakes in dollars. At least five such contracts, else the stake lies idle and costs nothing. The same yardstick serves form N. *Where it is blind:* if nearly every contract is at its bid at once, nobody is left to compare with, and line 3 then holds with any gain. That was 3% of a lot's fills in 2021 and 2022 and none later; on 10 October 2025 it may be many. So the share of such fills is printed beside the word, and the comparison on the other fills alone; if the share is over a quarter, the page says that line 3 and P4 say little.
Beside it Bitcoin at the mean of high, low and close of the fill bar, as before, and Bitcoin held for the whole time.
**The claim stays "buying the market in a crash" also when the rule beats the others.** What it is ahead by is the lower price inside the bar and the deeper fall, that is, more of the same risk; both parts are printed.

## 5. Lines

| | Must hold | Chance in 100 if the size of 2021 to 2024 / half of it / nothing is left |
|---|---|---|
| 1 | mean per event at least 1% | 100 / 83 / 13 |
| 2 | above zero without the five best events | 99 / 75 / 11 |
| 3 | above the others, per event **and** in dollars | 99 / 99 / 99 (says nothing about the size: both were lowered together) |
| 4 | dollars above what 25,000 dollars earned in three-month bills | 100 / 94 / 30 |
| 5 | dollars above zero without the two best crowd events | 100 / 90 / 24 |
| 6 | largest loss under 50% of the 25,000, at five-minute closes, middle of the lots, whole cost booked at the purchase | not reckoned; 42% in May 2021 |
| | **lines 1 to 5 together** | **98 / 71 / 6** |

(Whole events of 2021 to 2024 drawn again, [numbers](../../center/departments/crypto/notes/crypto-r10_plan_numbers.txt); a quarter of the size left: 33. Form N: 88 / 48 / 4.) These chances take the later years for years like the earlier ones; a market that falls on like 2022 is not in them.

**Words,** first match counts. *Lower end* = 5% of the mean per event, and of the dollars, when events joined within seven days are drawn again 5,000 times.
- **AGAINST:** mean per event or dollars zero or below.
- **CONFIRMED:** lines 1 to 6 hold, both lower ends lie above zero, at least six crowd events (an hour with over 50 fills in the market), **and these in at least four episodes more than seven days apart**. The last condition is the skeptic's: eight crashes in two weeks are one storm, and drawing one episode again gives a range without width. Chance 93 / 50 / 2, reckoned with single events and without line 6 and the episodes; somewhat lower with them.
- **WORTH WATCHING:** lines 1 to 6 hold, the rest does not.
- **NOT SHOWN:** everything else. The line that failed is named.

**If the years hold only a few crashes.** By the rates of 2021 to 2024 one lot meets about 38 events in 23 months, 11 of them with a crowd hour; fewer than six in 4 of 100. The 23 crowd events of 2021 to 2024 lay in 18 episodes; so about 9 are expected, fewer than four in 3 of 100. With fewer than six, or fewer than four episodes, the best word is WORTH WATCHING, and the page says "too few crashes to judge" and what the money earned while it waited. With none the read has decided nothing and the years are spent all the same. Counting the hours before the read needs no price after a fill; it is done only on the head's order.

**10 October 2025** counts like any other day. Printed beside the word: everything without the fills of 10 and 11 October 2025. If the word changes, that stands in the first sentence, and the lower word is used for whatever follows. The same with refused orders (section 2). In both the lots are drawn again among what is left. *"Crowd" means less than before:* over 50 fills was a quarter of the 210 contracts of 2023 and 2024 and is a smaller part of a longer list; a lot's own fills stand beside each event. Order of the words from below: AGAINST, NOT SHOWN, WORTH WATCHING, CONFIRMED; form N is treated the same way.

## 6. Money and loss, shown

Dollars a year and in per cent of 25,000, by year, nine of ten lots; the table of all crowd events (date, fills, mean, dollars); without the best one, two, three.
**Largest loss in per cent of the starting money of 25,000,** at five-minute closes (line 6) and at the lows of the bars (every place at its low at once, harsher than life), and from the peak beside it; most places taken at once; what a single contract bought again and again cost (LUNA was filled 4.2 times a lot); worst lot.
Cost twice. The single trades of 2021 to 2024 give nothing to take off: the sale brought the opening price (mean gap +0.01% in crowds), and trades went through the price of all 195 crowd fills judged. For form N a purchase 5 seconds after the bar cost 0.12% more than the opening price; it is taken off beside the figure.

## 7. Passed

Only by A17 as it stands; no softer line. On the account of the middle lot, booked by day, above bills. **P2** Sharpe ratio above zero in both and in 2025 and 2026 at least half of the earlier: 2.01 for the whole of 2021 to 2024 (middle lot, lot k of the first half followed by lot k of the second), so at least 1.00. **P3** at least 0.75, and 0.5 at double cost. **P4** alpha above zero and a Sharpe ratio not below, against the others **and** against Bitcoin held, the harder of the two (2021 to 2024: rule 2.01, others 1.37, Bitcoin held 0.73; but in 2023 and 2024 the rule only drew level with Bitcoin held). **P5** no other exchange has been read: said as it is. **P6** recomputed blind, single trades without an open error, none of the refusing conditions met.
CONFIRMED does not make it Passed, and WORTH WATCHING can not. A depot needs the owner's yes.
*Weak points that stand beside any good word:* a few crashes a year; 2022; a paper loss of 42%; whether the exchange takes orders and sales in the rush (on 19 May 2021, 13:15 to 13:40, the published trades have a hole); money idle for weeks at an exchange.

## 8. Order of the read

1. Done on 31 December 2026: single trades of 2021 to 2024, [output](../../center/departments/crypto/notes/crypto-r10_trades.txt). They cannot show a refused or late order or an unsold coin.
2. The reader, `scripts/research/center/crypto/r10_later.py`, settings [`cr_low_bid_later.yaml`](../../../../config/research/cr_low_bid_later.yaml), takes the raw five-minute files. **Proof, done:** 2023 and 2024 again, 2,456 fills, all equal to the look, 3.26% an event (3.25), form N 1.66% (1.62), 6,720 dollars a year for it (6,733); [output](../../center/departments/crypto/notes/crypto-r10_later_proof.txt). It opens a file dated 2025 or later only if this page is frozen, page, settings, program and tests are byte for byte those of the frozen commit, and the read stands in `locked_reads.csv`.
3. Skeptic on plan and program; the head freezes and orders. **First step,** run by a reader who has no part in the round, names and dates only: contracts in and out; days with hourly bars but no five-minute bar; standstills; contract and date of every place where a price may be in a new unit (more than threefold after a pause of an hour, or a step of a power of ten); and every pause of a single contract of more than an hour. Neither size nor direction of any move is printed. It writes the checksums of its tables; nobody but the reader touches them, and the read refuses others.
4. The head looks these places up in public sources and fills [`cr_low_bid_cuts.yaml`](../../../../config/research/cr_low_bid_cuts.yaml): cuts, and names that slipped through as coins, judged by the name alone. The read refuses a cut at a place, or a name, that the first step did not print. He commits it. **It is the only thing that may change after the freeze,** and the read prints its hash.
5. **The read, once,** by the same reader. A second program of a checker compares fill by fill.
6. A fault that stops the program before a figure is printed may be mended, in `r10_later.py` and its tests alone. The head writes fault, change and commit of the mended program into `results/cr_low_bid_later/repair.yaml` and commits it; the program accepts that and prints it in its first line. Once a figure is printed it refuses. A fault found then is reported beside the result with both figures. Files in microseconds are turned; a file whose times do not lie in its month stops the program.

## 9. Not tested

Other exchanges, larger stakes, borrowed money, a pause of the exchange as such, forced deleveraging, the failure of the exchange, another use of the waiting money.
