---
id: cr_new_perp_short
title: "Does a coin fall behind the others in the week after its first perpetual? A short from the second to the ninth day, 2021 to 2026"
team: "research center, department crypto, round crypto-r02 (approved by the head as a test on 29 Dec 2026)"
published_evidence:
  - "Coinsight (vendor), exchange announcement study, Aug 2022 to Dec 2026, excerpt read: median -9.3% in seven days after 1,157 notices of a perpetual, against no other coins, before costs"
  - "Own record, crypto_map K3 (docs/research/next-level/results/crypto_map/tests.csv and after_events.csv)"
role: alpha
universe: "first Binance USD-margined perpetual of a coin, by the frozen list scripts/research/center/crypto/newperp/names.csv, at least 10 million dollars traded on its first full day"
dataset: "ext/crypto_archive: Binance USD-margined perpetuals (hourly and 5-minute bars, funding, book within 1%)"
dev_start: 2021-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-11-30
replication: []
benchmark: "zero after costs; the ten most traded perpetuals of the month are held long against each case"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "each case the same stake, fully paid: one part short, one part long in ten coins; account of 25,000 dollars, 2,500 a leg, at most five cases at once"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "AGAINST if the mean net result of a case in 2025 and 2026 is zero or below"
  - "not CONFIRMED unless its one-sided p, clustered by week, is at most 0.05 (WORTH WATCHING up to 0.10 is no proof)"
---
# cr_new_perp_short: the week after the first perpetual

**Status.** Written 29 December 2026, before any mean, sign or share of this rule's result was computed for any year. Whether and at which commit it is frozen stands in `frozen.csv`. No price of 2025 or 2026 was opened for it.

**Plainly.** When a coin gets its first perpetual at Binance, people who think it too dear can bet against it for the first time, and early holders can hedge. Does the coin fall behind the most traded coins in the following week by more than all costs?

## 1. What is known, and what it is worth

| Own record, seven days, before costs, equal weight a case (`after_events.csv`) | Cases | Coin alone | Against the mean coin |
|---|---|---|---|
| First perpetual on a coin with 30 days of spot (spot prices) | 67 | **+0.8%** | -3.1% |
| New spot coin, after its first day | 303 | -4.5% | -5.5% |

By months instead of cases the first line is -3.9% against like coins (error 3.0; 2021 to 2024: -0.9, -6.5, -5.3, -12.7) and -0.6% against Bitcoin alone; the second -3.8% (error 2.9; -8.3, +5.3, -6.2, 0.0). None passed. **Two warnings:** the plain short of a known coin would have lost, and against Bitcoin little was left. Hence the hedge, and hence other coins and not Bitcoin.
Against the idea: the desk's daily book of young perpetuals (day 7 to 90, short) had a Sharpe ratio of 0.31; Daru Finance (832 perpetuals, excerpt) finds no effect of age.

**So 2021 to 2024 is not blind and chose the idea. It may stop the rule, never confirm it.** 2025 and 2026 have been read by other rules (`coin_neutral`, `coin_premia`), never for coins in their first 30 days; the fall of 10 October 2025 is known.

**Assumed size, before costs:** known coins 2.25% (between 3.9 against like coins and 0.6 against Bitcoin), new coins 5.5%; by the cases of development **3.9%**. K3 filled a day later than this rule; with its early fill, close to ours, both lines read -5.6 to -5.8% (`variants.csv`). Against that, the new coins of 2024 alone showed 0.0, and 155 of the judged names have no line on record.
Half of it, 1.95%, is the honest guess for a figure that was picked.

## 2. Which contracts

`names.csv`, made by `newperp/names.py` from names and first months only, sha256 of its source `cc452af7283fe1ff`. A contract is in when **all** hold: kept by the archive's own exclusion list of 25 December 2026, which was written before this idea existed; no index, basket or stable coin; no copy of an ended contract (`SETTLED`); the first perpetual under that name; no new name of a coin that had a perpetual before (list in the program, from memory; in doubt it is out).
In: 57, 22, 94, 125 names by first year 2021 to 2024, **230 in 2025 and 41 in 2026**.

- **Shares, funds and metals.** 266 perpetuals are out by that list. It drops every contract first seen since December 2025 that has no spot pair and is not on its hand-made list of coins. A few real coins are lost that way; no reader decides anything.
- **New coins under an old ticker** (LIT, PUMP, BOB) are lost; they are not added by hand.
- **Later knowledge** can only have touched the 54 names first seen since December 2025: 12 were saved by a spot pair that came later. Beside the read stands the figure for names first seen to November 2025, without a verdict.
- **The judged years are another crowd.** 154 of the 271 names of 2025 and 2026 never had a spot pair at Binance; in 2021 to 2024 it was 34 of 298. Only 11 were known on spot in an earlier month. **So the form "known coins only" cannot be judged there. The claim is carried by all new perpetuals;** known coins are shown apart in both steps, in the second without weight.

## 3. The case

- **First full day:** the first day from 00:00 to 24:00 UTC with a traded bar in each of its 24 hours, at most three days after the first bar. **At least 10 million dollars** traded on it. Known at 00:00 of the next day, the moment of decision.
- **Fill** at the close of the hour that ends at 01:00. **Exit** 168 hours later.
- **The other leg, "the ten":** the ten perpetuals with the largest median dollar volume of the 30 days that end at the decision (00:00; nothing of the week that is held), traded on each of the 30, at least 60 days with trades, the new coin itself left out; equal money, chosen at the decision, not changed. Contracts must be kept by the archive's exclusion list. It is sold at the exit of the short.
- **Forced closing.** The short is paid in full, so its margin is its stake. The exchange closes it when a 5-minute high, from the first bar after the fill on, reaches entry x (2 + f) / 1.05, with f the funding received (+) or paid (-) until then as a share of the stake (maintenance margin 5%; beside it the same with 10%). **The whole stake is then booked as lost, funding received before included.** The ten are sold at the close of the next 5-minute bar. If this and the exit fall into the same bar, the forced closing counts. Traded prices
  stand in for the exchange's mark price, which is harsh in a spike. No other stop.
  *Where 5% comes from:* no permitted page gives the table of margins. Excerpts of a search (binance.com itself was not opened) say that contracts listed in May and June 2025 and January 2026 started with up to 50 times leverage, that the mark price triggers, and that margin rises with size. The margin that keeps a position must be smaller than the one that opens it, so it is below 2% there for the smallest size and below 5% wherever 20 times is allowed. 5% is the cautious side of that.
- **Hole, pause, end,** for the short and for each of the ten. "Traded" means volume above zero. *Hole in the files:* an hour missing for Bitcoin or for three or more of the ten at once; the last price stands. *End:* no trade from some hour to the exit and none within five days after; closed at the last traded price of the archive with twice the half-spread, at the hour of that trade (the exchange settles at an index price that is not in the archive). *Pause or halt:* everything else; closed at the first traded price after it (section 10), funding paid until then; the ten are sold at that same hour. A jump beyond threefold after a pause of more than an hour is booked as it stands. Every case with one of these is listed.
- **Last decision 23 November 2026,** because the funding files end with that month. First decision of the read: 1 January 2025, 00:00.

## 4. Main form: hedged, and why

Fixed before any figure: **the result of a case = short leg + long leg, after all costs, as a share of the stake of one leg.** Reason: what is on record is a lag behind other coins; alone the known coins even rose. The hedge does not cut the scatter (29.6% a case against 30.5% without), it takes out the direction of the market.

**Mean, not median.** Each case has the same stake, so the mean is the money. The best a short can bring is +100%, the worst is -100% by the forced closing, costs and the other leg apart. The median and the share of cases won are printed beside it and decide nothing.
**Beside it, no verdict:** the short alone; against Bitcoin alone.

## 5. Is it possible?

| Measured on the development cases (`crypto-r02_plan_numbers.txt`) | |
|---|---|
| Dollars traded on the first full day, median | 135 million |
| Half-spread in the hour of the fill | mean 4.1 bp by the formula of section 10 (5.3 with absolute values, 95 of 100 below 10.5) |
| Buyers' orders within 1% of the price at the fill, 42 cases with a stored book | median 141,000 dollars, least 48,000 |
| Order of the account | 2,500 dollars; 250 in each of the ten |

**Costs:** 5 bp a side on both legs; half-spread of the short = mean of the twelve 5-minute bars that end at the fill or at the exit, floor 1 bp, 10 bp where it cannot be measured; 1 bp flat for each of the ten; impact on the short = 1% x order / (2 x dollars within 1% of the price), 48,000 dollars where no book is stored (everywhere in 2025 and 2026). Together about 0.38% a case. **Funding:** every payment of both legs at its own stamp, whatever the interval, rate x price at the stamp. No average is used, and nothing is rounded to an hour. A payment at the stamp of the fill is not charged, one at the stamp of the exit is. A case without a funding file counts with 0 and is listed; the figure without such cases stands beside it.

## 6. Order of the test

**Step 1, once: 2021 to 2024.** First the table of years and of the ten largest gains and losses, then the rest. **A pass here is no evidence:** these years chose the idea. They can only speak against it. D1 counts money, after all costs. D2 counts whether the week is special, before costs, since both sides pay alike. It goes on only if both hold:

| | Must be | Its cost: chance to survive it at the full size, at half, at no effect |
|---|---|---|
| D1 | mean net result above zero | 97, 80, 43 |
| D2 | mean above that of the **same coins four weeks later** (decision 28 days on, everything else alike; only coins with both), before costs | together with D1: 93, 71, 34; if half of the effect lasts to days 30 to 37: 77 at the full size |

**D2 is a weak gate:** a lag that lasts from day 2 to day 40 passes it in about half of the made-up worlds, because the scatter is large. It is the condition on the name of a find that keeps "on new perpetuals" from being written too easily (3 of 100 such worlds). If D2 fails, a lead of the first week over a later one is not seen, and nothing is read. The lead is taken over the cases that have both.
Printed without a gate, here and in step 2: known and new coins; mean without the three best cases; costs twice; fill a day later; **the mean split into price of the short, price of the ten, funding and costs; mean and p without the week that adds most, and without all cases open on 10 October 2025.**

**Step 2, once, on the head's written order: 1 January 2025 to 30 November 2026.** One claim: **the mean net result of a case is above zero.** t = mean / error, error clustered by week of decision (Monday to Sunday, UTC) with the factor G/(G-1), against t with G-1 degrees of freedom.
The verdict rests on **all** cases of the read, also those the account of section 8 has no room for. Four words, first match counts:
- **CONFIRMED:** mean above zero, one-sided p at most 0.05.
- **WORTH WATCHING:** mean above zero, p at most 0.10, and the mean still above zero without its three best cases. It is no proof and the page says so. It leads to one thing: the head puts the unchanged rule before the owner for a simulated book on listings from December 2026 on.
- **AGAINST:** mean zero or below.
- **NOT SHOWN:** the rest.
- **The name of a find** changes the wording, not the word. Two comparisons before costs: (1) the same coins four weeks later; (2) **old coins on a like day:** a day of a coin at least 60 days old, at most 45 days away, dollars of the day within a factor of two, move of the day within five points; the nearest = smallest sum of |log2 of the volume ratio| and |difference of the move| / 5 points, ties by date, then symbol; cases choose in order of decision, then symbol; each coin-day once; only days whose seven days end inside the period at hand. Entry, exit, forced
  closing and the ten as for a case.
  "On new perpetuals" may be written only if both mean leads are above zero with a one-sided p of at most 0.05 each, by week. Above zero without that: "a short on new perpetuals paid; whether that is more than a short on young coins (busy days) is not shown". Zero or below: "a short on young coins" or "on busy days".

## 6a. What is settled before anybody has seen a figure

- **Whether the read is ordered.** If both conditions of step 1 hold and the checker and the skeptic find no error in it, the head orders the read. If he does not, he gives a reason that does not lie in the figures of step 1.
- **After step 1 has been run, neither plan nor program is amended.** A change is a new plan.
- **If the program stops before a figure of the read has been printed,** only what stopped it may be mended, in `build.py` alone. The head writes fault, change and commit down (`crypto-r02_newperp_repair.md`, with the sha256 of the new file) before the next start, and the result says so. After a figure was printed nothing is changed; a fault found then is reported beside the result with both figures.
- **If the checker's own program gives another word,** the weaker word stands until the difference is explained.
- **What follows.** CONFIRMED: recomputation by the checker, then to the owner. WORTH WATCHING: as above. NOT SHOWN and AGAINST: closed; no other version is tried on these years.

## 7. What it can show

Whole weeks of real development cases, centred, drawn again, a true effect added; 265 cases expected in the read. **The judged crowd is nearly all new coins, so the read is drawn from the new coins of 2023 and 2024** (the skeptic's repair; from all cases it would be 55 and 20 instead of 46 and 18):

| True effect before costs | Net a case | Stopped in step 1 | **CONFIRMED** | WORTH WATCHING | NOT SHOWN | AGAINST |
|---|---|---|---|---|---|---|
| 3.9%, as on record | +3.5% | 7 | **42** | 12 | 33 | 6 |
| 1.95%, half | +1.6% | 29 | **13** | 7 | 32 | 18 |
| 0.38%, just the costs | 0 | 60 | **2** | 2 | 16 | 20 |
| 3.9%, later coins scatter 1.25 times as far | +3.5% | 7 | **32** | 13 | 37 | 11 |

(`crypto-r02_words.txt`; the skeptic's own program gives 43 and 13.) The read alone calls a rule that just earns its costs CONFIRMED in 6 of 100 and WORTH WATCHING in 5. If half of the effect lasts to days 30 to 37, step 1 stops about 16 more at the full size. NOT SHOWN says little.
**The finished program on made-up markets** (30% scatter, 282 and 265 cases, 100 to 200 worlds; error 3 to 5): stopped, CONFIRMED, WORTH WATCHING are 11, 41, 9 at the full size, 43, 10, 5 at half, 72, 2, 0 at just the costs. More is stopped than the table says, because a forced closing books the whole stake: about 0.3% a case there (3 of 100 cases), not in the 0.38%. The real share was not looked at.
**Under the 50 of 100 of the handbook (section 4, point 5). The head's reason to go on, 29 December 2026:** the size would be what the owner looks for (26% a year at full size, 12% at half); the data lie complete in the store and nothing new is needed; nobody has read these cases; and new perpetuals keep coming, so an answer in between can be settled by the same frozen rule on days to come.
*The lead adds:* that will take years. A net effect of 3.5% needs about 550 cases for 80 chances in 100, 285 more than the read has, and the list holds only 41 names of 2026.
The second idea of the round (`cr_climax_short`) is not tested, so there is no second chance for a false find.

**Money, arithmetic only:** 2,500 dollars a leg and 74 cases a year (2021 to 2024) at 3.5% are 26% of the account a year, at half size 12%; in 2025 with about 225 names two to three times the cases, but only five at once. Swing about 30% a year, largest loss to expect 40 to 50%.

## 8. The account, shown

25,000 dollars; 2,500 short and 2,500 long a case; at most five cases at once, on the same day the larger first-day volume first; a case is taken while fewer than five are open, else it is skipped and counted. The stake never changes: gains and losses are kept apart and not staked, and the page says how much would have had to be paid in to keep five places fully paid. The account holds only a part of the judged cases; its figure is not the claim, the money table rests on the cases taken alone. By the names five places miss about 52 of 230 cases in 2025 (46 to 59 if days are dealt at random inside a month, more in bunches) and one in 2026; in development 23 of 284 by an earlier list. Marked every hour. Money a year and largest loss stand side by side in the first table, by year. Beside it: twice the stake with a loan, forced closing at (1.5 + f) / 1.05 of the entry price; the maintenance margin at 10%; 10 bp and twice the spread; the hour in which the mean coin falls 15% or more, with every open short closed at the price before it and the long leg at the price after it (the exchange closes winners by force).

## 9. Not tested

Other exchanges, orders above 2,500 dollars, failure of the exchange, contracts of other kinds, any other day of entry or length of holding.

## 10. Rules for the programmer

The checker read the plan before the freeze and listed 42 places that can be read in two ways ([note](../../center/departments/crypto/notes/crypto-r02_newperp_readings.md)). These are the answers and go before the text above; where they are silent, the column "I take" of his table holds.

- **Before costs** (D2, both comparisons) means price **and funding** of both legs; fee, half-spread and impact are left out.
- **No trade in an hour** = its row is missing or its volume is zero. First it is asked whether it is a hole (Bitcoin, or three or more of the ten, without a trade): the last price stands. Any other such hour of the short is a pause or the end; of one of the ten, that coin alone is closed. A pause closes at the close of the first traded hour. **If that price lies at or beyond the forced-closing level, it is a forced closing:** the stake is gone and no more.
- **Half-spread of a bar** = half of (average price paid by takers who buy less average price got by takers who sell) over the close, as in `crypto_base/costs.py`, `bar_gap`; bars with one side only are left out; mean of the signed values of the twelve, then the floor.
- **Funding stamps** count as the whole hour in which they lie (the files run up to 50 ms late). Rate x close of that hour / entry price. Short: a positive rate is received.
- **Costs** on the notional at that fill. A forced closing: price of the short -100%, its funding 0, entry costs on top, no exit cost; the ten pay theirs.
- **Comparison 1:** new ten at the new decision; the volume rule is not asked again; mean of the differences by case, clustered by the week of the case. A comparison whose seven days end outside the period is left out.
- **Comparison 2:** 60 days with trades; 24 traded hours that day; move = close over the close of the day before; 45 days on either side of the case's first full day; contracts kept by the exclusion list, no index, stable coin or `SETTLED` copy, Bitcoin and Ether allowed; that day stands for the first full day; the old coin is not among its own ten. No match: left out of this lead and listed.
- **Fill a day later:** entry and exit both move a day, the same ten. **Week that adds most:** by its sum. **Known coin:** first spot month before the first month of the perpetual.
- **Periods.** Development: decision from 1 January 2021, exit at the latest 31 December 2024, 24:00. Read: decision from 1 January 2025. Decisions of 25 to 31 December 2024 fall in neither and are lost.
- **Account:** exits before entries; a forced closing frees its place at once; largest loss from the highest point of 25,000 plus all gains and losses, as a share of that point; a loan doubles both legs in five places, without interest; the long leg is not closed by force there, which helps the rule, in a shown line only.
- **Costs twice** = fee, half-spread and impact doubled; "10 bp and twice the spread" leaves the impact.
- **Comparison 2** is shown in step 1 without a gate.
- **Hour of the crash:** all listed contracts that traded in both hours, close over close, every such hour, in the account only.

Settings: `config/research/cr_new_perp_short.yaml`. Code: `scripts/research/center/crypto/newperp/`. Before the freeze it runs on made-up markets only: no effect; a planted lag; coins that treble; a contract that ends; a pause; funding every hour.
