---
id: cr_delisting_short
title: "Coins that Binance has announced it will take off its spot market: do their perpetuals fall more than those of similar coins? 2025 and 2026"
team: "research center, department crypto, round crypto-r01 (approved by the head as a test on 28 Dec 2026)"
published_evidence:
  - "Coinsight, Exchange announcement study, getcoinsight.com (vendor of announcement data, excerpt, opened by the lead): 99 coins in 26 notices, August 2022 to December 2026, median -16.3% after 24 hours and -34.8% after seven days; no costs, no funding, no matched coins; largely the SAME events as this test"
role: alpha
universe: "coins whose spot delisting Binance announced, with a Binance USD-margined perpetual that is still traded at entry; per event five matched perpetuals"
dataset: "ext/crypto_archive: Binance USD-margined perpetuals (hourly and 5-minute bars, funding, days of the positioning files); coin_delistings (notice days, collected by hand)"
dev_start: 2022-08-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "five similar coins on the same days"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "5% of the money short in the coin and 5% long in its five matched coins, at most 20% a side a notice"
lag: 1
ppy: 365
max_tier: B
unit: window
falsified_if:
  - "AGAINST if the mean net lead over the notices is zero or below"
  - "SMALL COINS FELL, not the notice, if the short alone or against Bitcoin passes p 0.05 and the lead does not"
  - "NOT SHOWN unless the lead passes a one-sided p of 0.05 over the notices, stays above zero at 10 bp and twice the spread, without the largest notice and without the three best coins"
---
# cr_delisting_short: one read of 2025 and 2026

**Status: NOT TO BE FROZEN in this form (lead, 28 December 2026).** The skeptic showed that the question as put cannot be decided by this read, nor by the months to come in useful time; see the box. Kept as the record of the draft. No price of an event of 2025 or 2026 was opened by the department.

> **Why.** Coins that lose more than 30% in two days WITHOUT any notice go on trailing their five nearest coins by 5.4% in four days (2022 to 2024, 66 coin-days without five collapses, error 1.9; with them 9.3%). Seven of the 12 known events had fallen that much, and their matches 21 points less. So the lead below would show the fall, not the notice; its fair yardstick is
> the lead after equally deep falls, not zero. Against that yardstick the vendor's figure leaves about 10% if it holds in full, about 2% if half of it does (gross, 3.9 days). The error is 4.4 to 4.5% (18 notices, deviation 21 to 27%, error of the yardstick 1.5 to 1.9% included): **seen at 80% power 11%; a true 10% is found in about 70 of 100 cases, 5% in 27, 2% in 11.**
> New notices come at about nine a year; to see 5% with them alone takes about ten years if the yardstick were known exactly, twenty and more with its error.
> Open besides, if the head wants the read all the same: the December 2026 batch (HEI, MOVR) is missing from the list; one ordered list of verdicts and a name other than CONFIRMED; the definitions of "traded", settlement, spread and funding in the skeptic's points 4 to 6 ([note](../../center/departments/crypto/notes/crypto-r01_skeptic_plan.md)).

**Plainly.** When Binance says that it will stop trading a coin, holders there have to sell or move it. Does the coin go on falling from the second day on, more than coins like it, and does anything remain after funding, spreads and squeezes?

**To stand at the top of the result page:** (a) The idea comes from a vendor's study of largely the same notices. That the coins fell is therefore known; what is not known is whether they fell more than coins like them, in the window that can be traded, after all costs. Even a pass is no
unseen evidence for the direction, and new notices have to confirm it. (b) The perpetual is mostly closed four to seven days after the notice, so the position lives 3.9 days on average, not six.

## 1. What is new, and what was seen

Nearest: `co26` (listed, never tested for want of notice dates), `co14` (new listings), young perpetuals sold short (0.31, `coin_neutral`). New: the event, its date, the matched coins.

**Not blind.** The prices of all perpetuals in 2025 and 2026 were read for trend and rankings; the mean coin lost 69% a year, hence the matched coins. The lead read two press headlines while looking for sources (falls on the day of a notice in August 2024 and June 2025, before any entry of this test) and the vendor's medians.
The collector of the dates passed on no price. Files whose names alone were read: which contracts had a positioning file on which day.

## 2. Events

List: every spot pair against USDT that ended in the archive (190). Notice days: `scripts/research/center/crypto/delisting_notices.csv`, SHA-256 (not taken, draft not frozen); events after the rules below: `delisting_events.csv`, SHA-256 (not taken), written by `delisting_events.py` from dates and file names. Both are closed.
Data sheet: [`coin_delistings.md`](../data/coin_delistings.md).

- In: `kind` = delisting; renamed, swapped and merged coins are out, as nobody has to leave. 24 pairs have no notice found; two of them had a perpetual in 2025 or 2026 (DAR, MKR; both known as swaps) and stay out as missing.
- **Entry** at 00:00 UTC of the notice day + 2, filled at the close of the hourly bar that ends at 01:00: at least 24 hours after the notice whatever its hour, and still after it if the day found is one too early.
- **Open contract.** The archive holds one positioning file a day for a living contract; the last one is the day of settlement. In are events whose contract has a file on the day of entry and lives at least one more day. At the read, the contract must also have traded in each of the six hours before entry and
  in the hour of the fill; otherwise out, and counted.
- **Exit** at 00:00 UTC six days after entry or, if earlier, at the last 00:00 UTC before the settlement, filled at 01:00. The settlement (09:00 UTC) was public by then: with the notice itself in most batches of 2026, else by a separate notice; where no such notice was found the event stays in and is shown apart as well.

| | Announced delistings | No Binance contract | Contract ended before entry | **In** | Notices | Days held: 2, 4, 5, 6 |
|---|---|---|---|---|---|---|
| to 2024 | 50 | 33 | 5 | 12 | 7 | 0, 0, 3, 9 |
| **2025 and 2026** | 88 | 28 | 5 | **55** | **18** | 13, 31, 3, 8 |

Binance's contract is the rule (owner's standing word). Bybit's perpetuals after 2024 are not in the store and its terms are unread: no Bybit group.

## 3. Matched coins

Candidates at entry: all USD-margined perpetuals against USDT except Bitcoin and Ether, with 60 daily bars, a median traded value of at least 1 million dollars a day in the 30 days to the notice day, traded in each of the six hours before entry, and without any row in the notice table (of any kind) whose notice
day lies in the 90 days to the entry. A notice that comes later does not remove a coin: it was not known.

Three features: log median traded value (30 days to 00:00 of the notice day), log return from 00:00 of the notice day to entry, log deviation of daily returns (30 days to 00:00 of the notice day). Each is divided by its deviation over the candidates and the event coin of that day; the **five nearest** by Euclidean distance, equal weights. A coin may
serve several events. A control that stops trading is closed at its last price.

**Known weakness.** Few coins fall as much as one that is being thrown out. Among coins without a notice that had lost more than 10% in two days, the nearest five had fallen 7 points less (2022 to 2024). The read shows the distance of every feature, and the lead for the half of the events with the better match by two-day return.

## 4. Return of an event

Money positions are fixed at entry. Short leg: minus (exit price / entry price - 1) + funding received or paid, each stamp from fill to exit: rate x price at the stamp / entry price. Long leg: mean over the five of (exit / entry - 1) less funding. **Net lead = both legs less costs:** 5 bp and the measured half-spread at entry and exit of each
leg (settings file; 20 bp where there is no estimate).

**Forced closing is in the headline.** The short stands on an isolated margin of half its value. If the high of any 5-minute bar from the fill to the exit is 45% above the entry price, the whole margin is lost (-50% for that leg, funding to then) and the matched coins are sold at the close of that hour.

## 5. The claim and its verdicts

Unit: the notice. Its value is the mean net lead of its coins; the headline is the mean of the 18 notices, tested one-sided with a t test on the notices (17 degrees of freedom), with a 95% interval from 10,000 draws of whole notices.

- **CONFIRMED** (for these years): p at most 0.05, and above zero at 10 bp with twice the spread, without the notice with the largest value, and without the three coins with the largest value.
- **AGAINST:** zero or below.
- **SMALL COINS FELL:** not confirmed, while the short alone or against Bitcoin, net, passes p 0.05.
- **NOT SHOWN:** everything else.

**Beside it, always shown:** the short alone; against Bitcoin; before costs; funding on the short (mean, most, share of events above 2%); at 5, 10, 25 bp and spread once and twice; without forced closing; the largest rise inside the window for each event and how many passed 20, 45 and 100%; by calendar month (14 of them drawn as wholes);
2025 and 2026; days held; better and worse matched half; events with and without a settlement notice found; median beside mean; each notice in one table without prices.

**Money.** One account, nothing else in it, idle money earns nothing: 5% of the money short in each coin, the same long in its five matched coins, scaled down so that one notice takes at most 20% a side. Stated: gain a year over 1 January 2025 to 24 December 2026, largest loss on hourly marks, worst notice, without the ten best days; the same at twice the
size as arithmetic.

## 6. What the read can decide

Spread of outcomes from 812 coin-days without a notice (coins that had just fallen, 2022 to 2024, returns centred, `delisting_power.py`): 12% over two days, 16% over four, 17% over six; a dying coin may be wilder, so also 1.5 times that. Correlation inside a notice taken as 0.2 (measured near zero).

| | Error of the mean | Seen at 80% power | Power if the true net lead is 3, 5, 7, 10, 13% |
|---|---|---|---|
| As measured | 2.7% | 6.9% | 29, 57, 81, 98, 100 in 100 |
| 1.5 times | 4.0% | 10.4% | 18, 33, 52, 78, 93 in 100 |

**Expected.** The vendor's two medians put about -22% between hour 24 and day 7 (they come from different sets of coins). Spread evenly, the 3.9 days held catch about -15%; half of it, my planning figure, is -7.5%. Matched coins and funding take perhaps 2 points more: **5.5% net.** The read finds that in 62 or 37 of 100 cases, and the full
vendor's figure (13%) in 100 or 93. So: **it decides whether the vendor's finding survives matching and costs in full, and is about a coin toss if half of it is left.** NOT SHOWN will not refute a lead below 7 to 10%.

## 7. After the read

Whatever the verdict, the same rule goes on unchanged on notices from 2027 on (about nine a year, 28 coins); a figure on them is opened once, when 18 further notices have passed. Nothing is recommended to the owner on this read alone.

**The 12 events to 2024** serve the code path and the spread of outcomes; they are no evidence and choose nothing. Before that, the code runs on made-up events: none, a planted fall, a falling market without an effect of the notice (the lead must find nothing), a squeeze.

Settings: `config/research/cr_delisting_short.yaml`. Code: `scripts/research/center/crypto/delisting/`. Reader: an `rc-checker` who had no part in it. **Not tested:** orders larger than a few thousand dollars, higher margin demanded or new positions barred by Binance before settlement, failure of the exchange.
