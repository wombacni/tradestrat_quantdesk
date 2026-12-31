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
  - "not CONFIRMED unless lines 1 to 6 hold, both lower ends lie above zero and at least six crowd events lie in the period"
ppy: 365
lag: 1
max_tier: B
---
# cr_low_bid_later: the low bid on 2025 and 2026

**DRAFT, 31 December 2026, not frozen.** Written before the single trades of 2021 to 2024 were read and without opening any price or count of 2025 or 2026. The trades left the rule alive by their three lines the same evening; only their figures were filled in afterwards (sections 2, 6 and 8), no line was touched.

**Plainly.** In a crash within an hour the whole coin market tended to come back within four hours. Does somebody earn who leaves 25 small, fully paid orders 15% under the price and sells four hours later? The claim is "**paid for buying the coin market in a crash**", not "the thrown-away coin is too cheap": in 2023 and 2024 the coins that were not filled came back as much an event.

## 1. What is known

[Round page](../../center/departments/crypto/rounds/crypto-r10.md), 2021 and 2022 / 2023 and 2024, five-minute bars, after cost:

| | Resting bid | Bought at the next bar | The others, from the close of the fill bar |
|---|---|---|---|
| Mean per event | 4.30 / 3.25% | 3.48 / 1.62% | 2.2 / 2.0% before cost |
| Dollars a year | 8,060 / 8,760 | 8,280 / 6,730 | |
| Sharpe ratio above bills, middle of the lots | 2.12 / 1.91 | 2.12 / 1.43 | 1.54 / 1.18 (Bitcoin held -0.03 / 1.91) |

23 crash events in four years make 76 and 96% of the dollars. 2022 made nothing. Largest loss 42% of the starting money (19 May 2021).
**Not blind:** 2021 to 2024 were read. Of the later years everybody knows, the writer too, that 10 October 2025 was the largest day of forced closings so far and that many coins fell by half and more within minutes. What the rule made there is not known. Other coin rules of the desk have read these years (`locked_reads.csv`), never for this question.

## 2. The rule (headline), unchanged

Word for word the plan on the round page, frozen in ad835cc5, settings [`cr_low_bid.yaml`](../../../../config/research/cr_low_bid.yaml): bid 0.85 x the close of the bar that ended five minutes before the full hour, untouched for 60 minutes; fill = first bar with a low 0.5% under the bid, 100,000 dollars traded and no standstill, price paid the bid; sale at the first trade four hours after the end of that bar; cost 0.15%, 1% more in hours with over 50 fills in the market; an ended contract is a total loss; 25 places by lot, 2,000 lots; an event = fills within 24 hours; the figure = mean over the events each lot met.
Bids from 1 January 2025, 00:00, to the last whose sale lies before 1 December 2026. One period, no halves; the years are shown apart.

**When the price is already below the bid on arrival.** The order is a plain limit order, never "resting only": it is then filled at once by whoever offers, at the lower price of that moment. The rule books the bid all the same, so the shown result is the worse one, and the higher fee of a hurried order lies inside the 0.15%.
It was rare: the first price of the hour lay under the bid in 14 of 1,725 fills (10 hours, one fill a lot) and in 1 of 2,456 ([count](../../center/departments/crypto/notes/crypto-r10_arrival.txt)); without them 4.42 and 3.25% an event. In the single trades of 20 crowd hours the price stood below the bid on arrival in 3 of 195 fills, at most 3% below; all three were served within a minute.
The exchange may refuse a buying order too far above its own price (by its documents a factor that differs by contract, 1.15 as an example). One fill of the 4,181 lay beyond that, five beyond 5%, none after 2022. In 2025 and 2026 a day like 10 October may hold more. So it is printed beside the word: number and dollars of such fills, and everything without those whose first price of the hour lies more than 5% under the bid (refused, no fill). **If the word changes without them, the lower word counts.**

## 3. The second look, a line of its own

**Form N:** the same lots and fills, bought not by a resting order but at the opening price of the bar *after* the fill bar; same sale, same cost. It was thought of after the figures of 2021 to 2024 were seen and counts as a second look: its lower ends are taken at 2.5% instead of 5%, and its best word is WORTH WATCHING. The headline's word never leans on it.

| Headline | Form N | What follows |
|---|---|---|
| holds | holds | The headline's word stands. The money does not hang on the queue |
| holds | fails | The money lies in the price inside the bar. No depot and no Passed before single trades of the crowd events *of 2025 and 2026* have been read by the rule of `cr_low_bid_trades` |
| fails | holds | The rule is not confirmed, in its own words. Form N may only be written down, frozen, and watched on days to come; no Passed, no depot |
| fails | fails | Closed. No other depth, time, crowd filter, stop or number of places is tried on these years |

"Holds" = lines 1 to 6 of section 5.

## 4. Yardstick

For each fill: the mean of all contracts that could be drawn in that hour and had not traded at their bid by the end of the fill bar, bought at the close of that bar, sold at the sale of the fill, same cost (also the extra 1%), same lots, same event weights; as an account the same stakes in dollars. At least five such contracts, else the stake lies idle.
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
| 6 | largest loss under 50% of the 25,000, at five-minute closes | not reckoned; 42% in May 2021 |
| | **lines 1 to 5 together** | **98 / 71 / 6** |

(Whole events of 2021 to 2024 drawn again, [numbers](../../center/departments/crypto/notes/crypto-r10_plan_numbers.txt); a quarter of the size left: 33. Form N: 88 / 48 / 4.) These chances take the later years for years like the earlier ones; a market that falls on like 2022 is not in them.

**Words,** first match counts. *Lower end* = 5% of the mean per event, and of the dollars, when events joined within seven days are drawn again 5,000 times.
- **AGAINST:** mean per event or dollars zero or below.
- **CONFIRMED:** lines 1 to 6 hold, both lower ends lie above zero, at least six crowd events (an hour with over 50 fills). Chance 93 / 50 / 2, reckoned with single events and without line 6; lower with joined ones.
- **WORTH WATCHING:** lines 1 to 6 hold, the rest does not.
- **NOT SHOWN:** everything else. The line that failed is named.

**If the years hold only a few crashes.** By the rates of 2021 to 2024 one lot meets about 38 events in 23 months, 11 of them with a crowd hour; fewer than six in 4 of 100. With fewer than six the best word is WORTH WATCHING, and the page says "too few crashes to judge" and what the money earned while it waited. With none the read has decided nothing and the years are spent all the same. Counting the hours before the read needs no price after a fill; it is done only on the head's order.

**10 October 2025** counts like any other day. Printed beside the word: everything without the fills of 10 and 11 October 2025. If the word changes, that stands in the first sentence, and the lower word is used for whatever follows.

## 6. Money and loss, shown

Dollars a year and in per cent of 25,000, by year, nine of ten lots; the table of all crowd events (date, fills, mean, dollars); without the best one, two, three.
**Largest loss in per cent of the starting money of 25,000,** at five-minute closes (line 6) and at the lows of the bars (every place at its low at once, harsher than life), and from the peak beside it; most places taken at once; what a single contract bought again and again cost (LUNA was filled 4.2 times a lot); worst lot.
Cost twice. The single trades of 2021 to 2024 give nothing to take off: the sale brought the opening price (mean gap +0.01% in crowds), and trades went through the price of all 195 crowd fills judged. For form N a purchase 5 seconds after the bar cost 0.12% more than the opening price; it is taken off beside the figure.

## 7. Passed

Only by A17 as it stands; no softer line. On the account of the middle lot, booked by day, above bills. **P2** Sharpe ratio above zero in both and in 2025 and 2026 at least half of the earlier (2.12 and 1.91; the whole of 2021 to 2024 is reckoned in the run). **P3** at least 0.75, and 0.5 at double cost. **P4** alpha above zero and a Sharpe ratio not below, against the others **and** against Bitcoin held, the harder of the two (in 2023 and 2024 the rule only drew level with Bitcoin held). **P5** no other exchange has been read: said as it is. **P6** recomputed blind, single trades without an open error, none of the refusing conditions met.
CONFIRMED does not make it Passed, and WORTH WATCHING can not. A depot needs the owner's yes.
*Weak points that stand beside any good word:* a few crashes a year; 2022; a paper loss of 42%; whether the exchange takes orders and sales in the rush (on 19 May 2021, 13:15 to 13:40, the published trades have a hole); money idle for weeks at an exchange.

## 8. Order of the read

1. Done on 31 December 2026: single trades of 2021 to 2024, [output](../../center/departments/crypto/notes/crypto-r10_trades.txt). They cannot show a refused or late order or an unsold coin.
2. The reader for 2025 and 2026: the tables of the desk end in 2024 and their builder refuses later files. A program of its own takes the raw files (as `r10_check.py` did) and must first give 2023 and 2024 again: 2,456 fills, all equal, 3.25% within the noise of the lot. Coins by the archive's exclusion list of 25 December 2026. **A coin with a new unit:** a first run lists jumps beyond threefold over a pause (contract and date, no result); they are looked up and cut before the read. The spot split is left out.
3. Skeptic on plan and program; the head freezes and orders; one run by a checker who has not seen the results; a second program compares fill by fill.
4. A fault that stops the program before a figure is printed may be mended; the head writes it down. Afterwards nothing changes; both figures are reported.

## 9. Not tested

Other exchanges, larger stakes, borrowed money, a pause of the exchange as such, forced deleveraging, the failure of the exchange, another use of the waiting money.
