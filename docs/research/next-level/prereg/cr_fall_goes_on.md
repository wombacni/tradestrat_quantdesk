---
id: cr_fall_goes_on
title: "Do coins that fell deeply against the others go on trailing? A short in the fallen coin against five coins like it, 2020 to 2026"
team: "research center, department crypto, round crypto-r01 (approved by the head as a test on 28 Dec 2026)"
published_evidence: []
role: alpha
universe: "Binance USD-margined perpetuals, dead ones included, at least 1 million dollars a day before the fall"
dataset: "ext/crypto_archive: Binance USD-margined perpetuals (hourly and 5-minute bars, funding, book within 1%)"
dev_start: 2022-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-11-30
replication:
  - {name: first_check_2020_21, dataset: "ext/crypto_archive: Binance USD-margined perpetuals", start: 2020-04-01, end: 2021-12-31, reason: "no cut of deep falls read these years; crypto_map K2 read them on spot coins, coin_neutral read one-day and seven-day returns of 60 coins from 2021 on"}
benchmark: "zero after costs; beside it five similar coins on the same days"
factors: []
headline: grid_average
grid: {fall_days: [1, 2, 3], depth: [0.2, 0.3], hold_days: [2, 4, 6]}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "10% of a setting's money short in each case and 10% long in its five matched coins; 18 settings in equal parts; at most 3 new cases a day and 60% open in a setting"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "AGAINST if the mean net daily return of the average of the 18 settings is zero or below"
  - "NOT SHOWN unless its one-sided p is at most 0.05 and the five conditions of section 7 hold"
---
# cr_fall_goes_on: a deep fall goes on

**Status.** Written on 28 December 2026; whether and at which commit it is frozen stands in `frozen.csv`. No return of this rule has been computed for any year. No price of 2025 or 2026 was opened for it. **Conditions as before the leak:** the skeptic's later wording of two of them (best falls instead of best cases, any 60 minutes instead of full hours) was taken back on the head's order. Two rules came after the leak and stay: one claim instead of two, and what happens in a pause while a case is held (section 2), which can only make the result worse where it is unclear. **The leak:** a faulty script of the skeptic showed him how the mean of 2024 lies against the mean of 2022 to 2024 (no level). He told neither the direction nor the size to the lead; the 2024 condition of section 7 stands as it was written before.

**Plainly.** A coin loses a fifth or a third against the other coins within three days. Many people buy it with borrowed money, because it looks cheap. Does it go on lagging, so that a short in it against five similar coins earns money after all costs, stops and squeezes?

## 1. Where it comes from, and what was seen

Found by the desk's skeptic while he attacked another plan. **Seen, 2022 to 2024,** gross lead over five matched coins in four days, over all days on which a coin was down that far: falls above 18%: 4.7% (error 1.1), 3.5% (1.0) without five collapses; above 26%: 9.3% and 5.4%; 8 to 15%: nothing; falls above 10% in 2024: nothing. With a stop at 20%, the best of three tried on that cell, and the five sold with it: 8.2 and 4.8%.
Over all cuts then made, a best cell this good comes by chance in 1.2 of 100 cases, one like the deep cell without the collapses in 15. **So 2022 to 2024 is development and proves nothing.**

**Differences to what was seen,** on purpose: first day of a fall only; ordinary per cent; matched coins must not have fallen themselves (the seen matches had fallen a part of the way); three lengths and three holds; all costs. The seen figures are therefore no forecast of the main form.

**Published work** was seen in search results only: most of it finds that last day's losers among small coins do better. That speaks against the idea.

**Who pays:** buyers of the dip with borrowed money. During the fall the ratio of accounts long to short doubles against the median coin (up in 81% of 154 cases); in the four days after, open interest shrinks by 12% in the middle, in 78% of the cases.

## 2. Names

A coin is a **symbol and a life**: a hole of more than five days in the trades, or a jump beyond threefold after a pause (a new unit of the price), starts a new life. All tables (hourly, 5-minute, funding, book) are read by symbol and time stamp, never by a made-up name; a table `names.csv` lists symbol, life, first and last trade, and the reason for each new life. **A pause of more than one hour and up to five days while a case is held:** the short closes at the first price after it, also when a new life begins there. A gap of more than five days is the end of the contract (section 5); if the symbol comes back within 30 days, the result at that price is printed, but does not count. If that price is more than threefold away and the coin is on the desk's list of new units (`config/token_swaps.yaml`), it closes at the last price before; if it is not on the list, both are printed and the worse one counts. **The run stops** if the price at a fill differs
by more than 0.1% between the hourly and the 5-minute table. Every case found ends with an outcome or stands in a printed list with the reason. The checker makes, with own code, a list of the 30 largest rises within six days after a fall of 20%; each must be a case or have a reason.

"Trades" means volume above zero; the archive goes on printing bars for dead contracts.

## 3. The case

Every day at 00:00 UTC. **Who counts:** all contracts of the settings file with 60 days of trading in this life, a median traded value of at least 1 million dollars a day over the 30 days that end where the fall begins, and trades in each of the last six hours. **Median coin:** the median return over the same days of those who count. **Fall** over n days: (1 + own return) / (1 + return of the median coin) - 1.
**A case of a setting** (n, depth): the fall is at least that deep, and the coin had no case of the same n and depth on the five days before (a case, not a deep day). Bitcoin and Ether are never a case.

**Fill** at the close of the hourly bar that ends at 01:00. **Exit** at the same hour 2, 4 or 6 days later, or by the stop.

## 4. The matched coins

Five of those who count on that day, chosen at 00:00 from what is known then: not in a fall of more than 10% against the median coin over one, two or three days; no open case themselves; nearest by log median traded value and log deviation of daily returns (both over the 30 days that end where the fall begins), each divided by its deviation among the candidates. A coin may serve several cases. Equal money. Fewer than five
candidates: no case, and listed.

**Nothing is replaced while a case is open.** A matched coin that falls meanwhile stays and costs what it costs; one that stops trading is closed at its last price and its money lies idle.

## 5. The stop, forced closing, the end of a contract

- **Stop.** The short is closed when a 5-minute high is 20% or more above the entry price. Paid: the **higher** of that bar's high and the next bar's close, plus fee, half-spread of that moment and impact. If the coin jumps over the stop inside one bar or opens above it, that high is what is paid, however far it is. The five are sold at the next bar's close. The case is over; the earliest new one comes on the sixth day after it began.
- **Forced closing.** The short has its own margin of half its value. If the price paid at the stop would be 45% or more above entry, the whole margin is lost and no more (-50%).
- **The exchange closes winners by force** (automatic deleveraging) on days when everything falls within an hour. Shown as a **stress line** and a condition: whenever the mean of those who count falls 15% or more from one full hour to the next, every open short is closed at the earlier price, the five are held to the later one and sold there.
- **Contract taken off while held:** closed at its last traded price with twice the half-spread; the five are sold at that hour.

## 6. Money

18 settings, each with a eighteenth of the money and its own cases. A case: 10% of the setting's money short, 10% long in the five. At most three new cases a day in a setting, the largest median traded value first; at most 60% open. Fixed money positions, no rebalancing inside a case. Daily return = mean of the 18, marked at 01:00. Idle money earns nothing.

**Costs** on every fill of both legs: 5 bp, half-spread (larger of the median of the last 30 ended days and of the last 12 ended 5-minute bars), impact = 1% x order / (2 x dollars within 1% of the price on that side); where the archive has no book, 36,000 dollars, the least seen at such a fill. Funding at every stamp after the fill to the exit: rate x price at the stamp / entry price.
**Headline: an account of 100,000 dollars.** Orders follow from the average: a coin that is a case in all 18 settings gets 10,000 dollars. Beside it 10,000 dollars; 10 and 25 bp; twice the spread; twice the size as arithmetic.

**Which leg should earn.** After falls of 30% the short itself; after 20% rather the pair: the fallen coin does not take part when the others recover. So the money claim is about the pair. Shown apart: short leg, long leg, and the pair against Bitcoin instead of the five. If the short alone makes nothing, the page says: "the coins lag, they do not fall; the money needs the other leg, and weeks in which small coins recover", with the result in
rising and falling weeks of the mean coin. If only the short earns and the pair does not, the coins fell with their like, and the claim has failed.

## 7. Order and limits

**Step 1, after the freeze: 2022 to 2024 as a book, once.** It goes on only if **all** hold, for the main form at 100,000 dollars:

| | Must be |
|---|---|
| Net mean of the main form | above zero at a one-sided p of at most 0.10: at most a tenth of 10,000 draws of fortnights has a mean of zero or below (set by the head before the freeze) |
| Largest loss (sum of daily returns), at 10% of a setting's money a case | at most **50%**. It was 25% in the draft; changed on 28 December 2026, before the freeze and before any figure of the rule: the owner finds a limit of 30% too strict, the 50% was set by the head for all rules that seek a high return (handbook, section 5) |
| Without LUNA, FTT, SRM, ANC, RAY | above zero |
| Without the three best cases (a case: one coin on one day, all settings together) | above zero |
| **2024 alone** | above zero. This is the warning sign: falls above 10% had no lead there. The result says beside it that one member of the team knew a relative figure of 2024 before the freeze |
| Settings above zero | at least 12 of 18 |
| Stress line | above zero |

One miss and the test ends as "stopped in development"; 2020 and 2021 stay closed. **The first lines of the result then say: a miss refutes the seen size of the effect, not half of it.**

**Step 2: April 2020 to December 2021, once.** About 45 cases of 20% in two days; it sees only a lead of 5%. It cannot prove, it can warn: net money more than one error below zero ends the test. Then report to the head.

**Step 3: 2025 and 2026, one read, on the head's written order.**
- **The claim: money.** Mean net daily return of the main form, one-sided, Newey-West with 14 lags. **SHOWN** if p is at most 0.05 and it stays above zero (1) at 10 bp and twice the spread, (2) without the three best cases, (3) without the best fortnight, (4) in the stress line, and (5) the largest loss is at most 50% (35% in the draft; set by the head on 28 December 2026 before the freeze and before any figure of the rule, for the reason named in step 1). **AGAINST** if zero or below. Else **NOT SHOWN**.
- **One claim, not two.** The money of the pair and the lead over matched coins are the same trades with other weights; a second verdict would say the first one twice. The lead of a fall before costs, the short leg alone and the pair against Bitcoin are shown with intervals and without a verdict.

**The first table of every result** has the money a year and the largest loss side by side.

**Always shown:** 90% interval by drawing fortnights; all 18 settings, the middle and the best; years; the worst ten cases with reason of exit; share of stops and of jumps over the stop; funding, mean and worst; cases and days a year; correlation with the coin trend and with Bitcoin; case table without prices.

## 8. What it can show

Expected from 2025 and 2026: 54, 113, 164 cases a year at 20% over one, two, three days and 19, 29, 39 at 30% (2025, from the number of contracts), so about 70 a year in the average setting. After costs and funding a case brings 2.7% if the seen lead holds and 0.9% if half does: **19% or 6% a year** on this size, twice that at twice the size. (The card said 35 and 12%: it counted the setting of 20% in two days alone.)
**Money and size, arithmetic and no second variant** (deviation 11% a year, made-up days with fat tails, three years; costs grow a little with size, which is left out):

| | Half of the seen lead left | Seen lead holds |
|---|---|---|
| Money a year at 10% of a setting's money a case | 6% | 19% |
| Largest loss in three years, middle; nine in ten below | 16%; 26% | 10%; 16% |
| Size a case at which that loss would be 25%, middle; nine in ten | 16%; 9.5% | 25%; 16% |
| Money a year at that size | 10%; 6% | 48%; 31% |

For a loss of 50% size and money are twice as large. Without any effect the largest loss at 10% would be 21% in the middle. The page repeats this with the real largest loss.

**Odds of passing**, from the final program on made-up markets with about the real number of coins (`falls/world.py`; 200 markets without an effect, 100 with each planted one):

| True effect | None: a case loses its costs, -0.7% | Half: +0.8 to 1.1% net a case | Full: +2.7% net a case |
|---|---|---|---|
| Step 1 passes, in 100 | 4 | 24 | 71 |
| The read alone says SHOWN | 1 | 23 | 79 |
| Both (product) | below 1 | 6 | 56 |
| Money a year, 2022 to 2024; 2025 and 2026 | -2%; -4% | 3%; 8% | 9%; 21% |
| Largest loss of the read, middle; nine in ten below | 21%; 35% | 12%; 21% | 8%; 13% |

At a true net gain of exactly zero, with the older limits, 10 of 100 passed step 1 and 5.5 the read. **The shares with an effect are probably too high for step 1:** the made-up markets swing 8% a year there, the skeptic measured about 11% on real centred outcomes; with 11% the limit on p alone lets the full effect through in about 54 of 100 cases.
With six crashes of the whole market and no effect: 1 of 50 passes step 1, none is SHOWN. **The limit on the largest loss changes nothing here:** the shares are the same at 25 and at 50%, because the limit on p fails first. The older years bring less money even with the full effect, because fewer coins were listed: about 32 cases a year and setting.

**So a real but halved effect would almost always end as "stopped" or NOT SHOWN.** 1,640 entries of 2020 to 2024 are only about 220 falls. Step 2 catches a true loss of 2.7% a case in roughly 36 of 100. If the read says NOT SHOWN, the rule stays written down and months to come go on.

**Not tested:** other exchanges, orders above 10,000 dollars a coin, failure of the exchange, patient orders.

Settings: `config/research/cr_fall_goes_on.yaml`. Code: `scripts/research/center/crypto/falls/`. Before the freeze it runs on made-up markets only: no effect; a planted lag; a market fall that hits wild coins harder without any lag; jumps over the stop; a contract that ends while held.

## 9. Rules for the programmer

The checker read the plan before the freeze and wrote down where it could be read in two ways ([his list](../../center/departments/crypto/notes/crypto-r01_fall_readings.md)). These are the answers; where his list and this section are silent, his column "I take" holds. They go before the text above.

**Data.** One builder, `falls/build.py`, makes the tables of every step from the raw files, 2020 to 2026, keyed by symbol and life; for 2020 to 2024 its closes at 00:00 and 01:00 must equal the desk's tables. Contracts: the list of `universe.csv` with its exclusions as it stands at the freeze, the hand-kept rule for perpetuals first listed from December 2025 included. A jump beyond threefold
between two hourly bars that both traded is a move and is booked; after a pause of more than one hour it starts a new life. All such jumps are printed. The archive keeps the last hours of some ended contracts under `...SETTLED`: copies are dropped, and what is left is joined to the contract that ended at most one hour before. The monthly funding files end in November 2026: **the last day of decision is 23 November 2026, the last mark 30 November 2026.** No other source is used for funding.

**Who counts.** For each length n apart. 60 days with trades up to the decision. The 30 days run from day d-n-29 to d-n, a day without trades counts as 0. Trades in the last six hours, and in the hour that ends where the fall begins (this shuts out the days after the archive's holes of February and April 2022). An hour in which Bitcoin did not trade either is no hour. Bitcoin and Ether count for the median coin, are never a case and never a matched coin.
A case that could not be traded (cap, fewer than five candidates, no fill bar) still opens its five quiet days.

**Matched coins.** Chosen among those who count for the setting's n. "Not fallen" is measured against the median coin of each length. "No open case": of any length and depth, open for the setting's own hold, stops and caps ignored. Deviation: logarithm of the standard deviation of plain daily returns, at least 20 of them. No fill bar: the next nearest. A matched coin's contract that ends is closed at its last price; a mere hole is not an end.

**Order inside a bar.** Stress (stress line only), then stop, then time exit; the end of a contract last. Bars watched for the stop: from the one that ends at 01:05 to the one that ends at the exit. Entry price: the close at 01:00, before costs. Next bar without trades: the next one that has them. Stop price is always the higher of the two. A 5-minute hole hides a stop: the hourly high is used there.
Half-spread of the moment: the last whole hour's value, the hour of the fill left out. Forced closing replaces the price result by -50%; funding and entry costs come on top, exit costs do not. End of a contract: twice the half-spread on the short only.

**Stress.** Mean coin: equal parts of those who count that day for n = 1, from one hourly close to the next. **Every** open short is then closed at the earlier close, whether it wins or loses, and pays the usual costs; the five are sold at the later close.

**Money.** 60% open means six cases (short money). Places are free after the exits of 01:00; a stop frees a place. Money of a case: 10% of the setting's starting money, always the same. Costs on the notional at the fill, on the day of the fill. Orders of all settings in one coin, side and moment are added before the impact. The book: the last minute before the fill, buyers' side for a sale, sellers' side for a purchase; it exists for drawn coins
of 2023 and 2024 only, **elsewhere, also in 2025 and 2026, 36,000 dollars, the least seen at a fill.** Funding in (fill, exit], price = hourly close. The daily return belongs to the day of decision; days without a case count as zero; always divided by 18.

**Tests.** Interval: moving blocks of 14 days, circular, 5th and 95th percentile. Newey-West: Bartlett, normal distribution. "10 bp and twice the spread" at once. "Above zero" in a condition means the mean. A **case** in "three best cases" is one coin on one day of decision, all settings together, by net money of the pair. The lead is shown by fall: all entries of one coin, in all settings, that follow each other by less than nine days. "Best fortnight": the best 14 days in a row, set to zero. "Without the five collapses": as the shorted coin, both lives of LUNA; caps are not
run again. "2024 alone": by day of decision, as the daily return is dated. Step 2: one error = Newey-West error of the mean. A setting without a case counts as not above zero. Largest loss: from the highest point of the running sum, zero at the start.
