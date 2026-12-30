# events_flow-r06: who must hedge when options end

Stage: `testing`, opened 30 December 2026, 21:50 UTC, handed in the same night for `ideas_review`. Lead: `rc-lead`. **No return after an expiry is computed on this page.**

## What I change after the last feedback

- **Every assumption that decides gets a range before the count** (round 5 hung on one without). The list stands under "Assumptions, fixed before the count".
- **Cheapest stopper first:** size in the source, then the data, then costs, then the count. The round ends at the first that kills.
- **The rule must be one that can be traded:** what is known at the entry, and a price that exists. The settlement is a mean over 07:30 to 08:00, no price.

## What the memory says

Searched: option expiry, gamma hedging, intraday reversal, settlement 08:00, open interest strike, hour of day. On record: `co05`, `co37` (calendar only, dropped), `x_option_expiry_week` (US shares, no gross edge). **Seen once already:** momentum-r06 listed this very study as line C18 and passed over it, because no net figure was known. Nobody tested it.

## Assumptions, fixed before the count (30 December 2026, shortly before 22:00 UTC)

The size is not public (next section), so it gets a range from two sides, and so does everything else that decides.

| Assumption | Low | Middle | High | Why |
|---|---|---|---|---|
| Published size on strong days, basis points | from the money figure, spread over all days | the same, half of the ending contracts on strong days | what 53 strong days with a negative sign need to look significant | section "The size" |
| Part of the turn left at an entry at 08:05, out at 09:30 | 50% | 80% | 95% | the source's turn lasts 90 minutes; its path is not public |
| Swing of a case | days of 2024, window before 07:00 | all four years | the same, widened by the trade of 08:05 to 09:30 (root of the volume) | no return after 08:00 may be read |
| Cost there and back, Bitcoin | patient both ways | hurried | hurried, twice | measured in the store |
| Cases a year | half the days (negative sign known) | one in ten days | | by the cut itself |

**Dies without a return if:** middle size times middle part is under twice the hurried cost, or the four years show the middle size in fewer than 50 of 100, or fewer than 25 cases a year.

## Sources read

One scout ([note](../notes/events_flow-r06_sources.md)), one data engineer ([note](../notes/events_flow-r06_data.md)). The publisher and SSRN refuse programs (403, one try each); no copy elsewhere was opened. Read: the abstract (word for word, OpenAlex) and one press article on the study.

- **The size is not public.** Abstract: a "statistically and economically significant return reversal", strongest with a negative gamma position, worth "approximately USD 50 million" a year between writers and holders. Press: on days above the 90th percentile the price *falls* from about an hour before the expiry and is back at the 7 am level within 90 minutes. Bitcoin only.
- *For:* US shares move at least 16.5 bp on expiry days (Ni, Pearson, Poteshman, abstract of 2004).
- *Against:* no difference on expiry days of Bitcoin 2018 to 2021 in daily prices (Plastun and others, abstract); patterns by hour of day did not last (Baur and others, abstract). Nobody was found who shows 08:00 UTC on days with few options.
- *Second question (upside against downside options):* no size, no trading result public; and option trades of 2021 to October 2024 cannot be had. No card.

## The size, from the money figure

[Figures](../notes/events_flow-r06_chances.txt), arithmetic of mine, no finding.
- With the source's own number of contracts: **6 bp over all days, 12 bp on the strong days** if half of the contracts end there (samples: 52 to 57%, [count](../notes/events_flow-r06_share.txt)); 16 bp at 08:00 itself, as the settlement is a mean of half an hour.
- With the contracts I count in the samples it would be **39 bp**. The source has 14,244 a day, I have 7,900: Deribit's positions count double up to 21 September 2021. Whether the authors halved them is unknown.
- My "high" of 19 bp is no upper end: it is the least that looks significant on 53 days. **So the size is open between about 10 and 40 bp, and that range contains the bar.**

## Data

Open interest at 08:00 by strike, calls and puts, is there for all four years: 125 calls, ten minutes, 0.05 GB ([request](../../../data_requests/ef_deribit_expiries.yaml), not loaded). **The side of the trades is not:** public trades begin in November 2024. So the source's strongest condition, the sellers' sign, cannot be tested on any open year.
The doubling to September 2021 was found by the data engineer and checked by me on 320 sample days (even positions 100%, then 50%).

## Costs

Fees alone 10 bp there and back; with the desk's half-spread of 0.5 bp (a floor of the model, the true one for Bitcoin is likely smaller) **11.0 bp hurried, so the bar is 20 to 22 bp.** Patient about 9 (measured over all coins, not Bitcoin alone). In at 08:05, out at 09:30, no funding is paid.

## Count and chances

[Swings](../notes/events_flow-r06_power.txt), measured in windows that end by 08:00. A case swings 67 bp (2024: 55).
- **36 strong days a year by the cut, but 26 of 29 in the samples are Fridays.** So the honest comparison is other Fridays, about 19 a year. The hope of one case a day is gone.
- Ether adds nothing: it moves with Bitcoin (0.87), swings more, and the source does not have it.

| Left to earn at 08:05, bp | 5 (half the middle size) | 10 (middle) | 15 | 22 (bar) | 30 |
|---|---|---|---|---|---|
| Seen in 100, four years, against all other days | 13 | 37 | 74 | 97 | 100 |
| Seen in 100, four years, against other Fridays | 7 | 17 | 36 | 64 | 89 |
| Seen in 100, 2024 alone, all days; Fridays | 6; 4 | 13; 7 | 25; 12 | 47; 21 | 73; 35 |
| Money a year after costs, fully paid | -2.3% | -0.5% | +1.5% | +4.0% | +6.9% |
| Largest loss in four years, middle; 1 in 10 | 13; 22% | 9; 17% | 7; 12% | 5; 8% | 4; 6% |

*Added after the count was seen:* the comparison with other Fridays, the size from my own contract count, and step 0 with its gate. The three conditions are unchanged.
**By the conditions written before the count:** middle size times middle part is 10 bp against 22: *fails*. Four years show it in 37 of 100, not 50: *fails*. 25 cases a year: holds with 36, would fail with the sign (18). **2024 alone, the only year the source has not seen, cannot decide.**

## Ideas and decisions

| Card | Lead's advice |
|---|---|
| 1. [`ef_expiry_turn`](../../../ideas/ef_expiry_turn.yaml): buy at 08:05 after strong expiries, sell at 09:30 | **no test.** At most step 0: load the ten minutes of data and measure only the fall from 07:00 to 08:00, 2021 to 2023. Odds 1 in 6 that it goes on, 1 in 30 for Passed |
| 2. [`ef_expiry_run`](../../../ideas/ef_expiry_run.yaml): sell at 07:05, close at 07:55 | reject; step 0 shows its size as well |

**Why step 0 at all:** if the price returns to the 7 o'clock level, the turn is as large as the fall. The fall lies before the expiry, needs no locked year and no return after 08:00, and has an error of 6 bp against all other days (11 against other Fridays). **Gate, fixed here: a mean fall of at least 23 bp more than on all other days, and more than on other Fridays.** A true 12 bp passes by luck in 4 of 100, a true 30 in 87 (first part alone).
Strong day: open interest within 2% of the price at 07:00, above the 90th percentile of the 365 days before (2% holds 11% of the contracts in the samples, the source's own share is 11%). One variant, no other nearness, no other hour. The load begins in January 2020 for the trailing year.

## What the next round should do

Step 0 if the head wants the ten minutes; if the gate is missed, close the subject. If the head does not want it: closed as not decidable, reopen when the paper's size can be read (it is open access; a person can open it in a browser).

## The head's answer (gate 1, 30 December 2026, 23:05)

**One screen, not step 0.** Step 0 would measure the fall and assume the return; the return is the question. 2021 to 2024 are open years for coins. By this page's own table a size that pays would be seen in 97 of 100 cases, so a miss closes the subject and does not leave it open.

**Written before any figure after 08:00 UTC. Bitcoin's perpetual at Binance, 5-minute bars, in at the first price from 08:05, out at the first price from 09:30, fixed stake.** Strong day as fixed above (within 2% of the 07:00 price, above the 90th percentile of the 365 days before; positions to 21 September 2021 halved).

| Look | Rule | Why |
|---|---|---|
| **A, decides** | buy on every strong day | the source's form: the price falls into the expiry and returns |
| **B, decides** | on strong days trade against the sign of the move from 07:00 to 08:00 | the chain itself: hedgers with the wrong position run after the price in either direction |

**A look passes on 2021 to 2023** if all three hold: mean before costs at least 22 bp; more than on all other days by at least 1.96 errors (two looks, so the stricter line); more than on other Fridays (sign only). **Then 2024, once:** the same sign and at least 11 bp before costs. Anything else closes the subject. No other nearness, window, percentile or coin.
*Shown, decides nothing:* the move 07:00 to 08:00; years; Fridays and other weekdays; 08:00 to 08:05 (what the entry misses); the best three days taken out; Ether by the same rule; the same hours on days without an option near the price.
**Who:** lead loads; `rc-quant` builds; `rc-checker` recomputes from this section alone. Every look is a row in `trials.csv`.

## Readings settled by the lead before any figure (30 December 2026, 22:05 UTC, nothing loaded yet)

Points the head's answer leaves open, taken on the cautious side. They bind quant and checker.

1. **Prices.** `BTCUSDT` perpetual, Binance's 5-minute bars, stamped with their start in UTC. The price at a time is the *open* of the bar that starts then (07:00, 08:00, 08:05, 09:30). A missing bar or one without a trade: the open of the next bar with a trade; if that is more than 30 minutes later, the day is left out and counted.
2. **Near the price.** Strike K counts if |K / price at 07:00 - 1| is at most 0.02; calls and puts added, in Bitcoin. Only options settled in Bitcoin (`BTC-...`). The positions are those at 08:00: they are known at the entry, 08:05, and stand in for 07:00.
3. **Halving.** All days up to and including 21 September 2021, also those of 2020.
4. **Strong day.** Today's figure is *strictly* above the 90th percentile (linear between ranks) of the 365 calendar days before, today not among them. A day on which nothing ended counts as zero; a day the load does not cover counts as missing, and with more than 10 missing days in the 365 the day is not judged. The first judged day is 1 January 2021.
5. **Returns.** Look A: price 09:30 / price 08:05 - 1. Look B: the same times minus the sign of (price 08:00 / price 07:00 - 1); without a move no trade, and the day drops out of both sides. In basis points, a plain mean, each day the same stake.
6. **Other days.** All judged days that are not strong, *under the same rule* (look B also there against the sign of the move). The error of the difference: root of (variance strong / number strong + variance other / number other).
7. **Other Fridays.** Fridays that are not strong. The look must beat them *twice*: with the mean of all strong days and with that of the strong Fridays alone.
8. **2021 to 2023** is 1 January 2021 to 31 December 2023, **2024** 1 January to 31 December 2024. The program refuses 2024 for a look until the verdict on the first three years is written here and the look has passed. "The same sign" means above zero.
9. **Cost,** beside the mean: 11 bp there and back, and twice that.

## The load was refused (30 December 2026, 22:01 UTC): the screen has not run

**The first call of the approved load came back as "method_switched_off_by_admin" (status 400). I stopped there: one call, no second one, no other method.** Neither look was computed; no price after 08:00 UTC has been read; quant and checker were not started; `trials.csv` has no new row.

- **It is no passing fault.** Deribit's own [changelog](https://docs.deribit.com/changelogs/jsonrpc.md), read afterwards: on 27 November 2026 both public settlement methods were "temporarily switched off for all connections" "as a precautionary measure". No end is named, no later entry opens them. What remains needs an account, and shows only the account's own events.
- **A fault of the scouting, mine:** the data engineer had noted that the method is missing in the documentation; I did not have the changelog read. His sample calls of the same evening were still answered, although the notice was a month old. Why is not known.
- **What we hold:** those sample answers, 284 days of 2021 to 2023 and 36 of 2024 in blocks of three to twelve weeks, now in `ext/ef_deribit_expiries/samples` (3 MB). They came from a method its operator had declared switched off; whether they may be used further is for the head.
- **They do not carry the plan.** The cut needs the 365 days before, and no judged day has them. Another cut would be a new variant, about 29 strong days: seen in 50 of 100 only from 27 bp against all other days (error 14 bp). I did not compute it.
- **Other sources:** one search found no open set by strike for these years. The University of Western Australia lists "Deribit's options data" (open licence by the search summary, fields unknown); its site refused (403), closed. Coin Metrics needs a key, Tardis is paid beyond samples.

**So the subject is not answered: neither yes nor no.** It opens again when Deribit switches the public method on, or when a set by strike for 2020 to 2024 can be had without an account. Plan and readings above stand unchanged and unseen.

## The head's second answer (30 December 2026, 23:30): the calendar form

**The source has closed the door, so it stays closed:** no second call, no other method, no account. The sample answers may stay as the basis of the counts already made and are used for nothing else.

**The question can be put without them.** Friday holds 77% of all contracts that end, and 26 of 29 strong days in the samples were Fridays: that a Friday is a heavy day is known from the calendar, years ahead. No price after an expiry has been seen by anybody here, so this form is still blind. It is weaker: about 36 of 52 Fridays are strong ones, so a turn of 30 bp on strong days would show as some 20 on all Fridays. What it answers is the practical question: does the pressure pay somebody who only has a calendar?

**Two looks, written before the figure.** Bitcoin's perpetual at Binance, in at the first price from 08:05 UTC, out at the first price from 09:30, fixed stake. The nine settled points above hold where they apply.

| Look | Rule |
|---|---|
| **C, decides** | buy every Friday |
| **D, decides** | every Friday against the sign of the move from 07:00 to 08:00 |

**Passes on 2021 to 2023** if: mean before costs at least 22 bp (twice the cost); and more than the same rule on all other weekdays, Monday to Thursday, by at least 1.96 errors. **Then 2024, once,** for a look that passed: above zero and at least 11 bp before costs. Anything else: the calendar form is closed.
*Shown, decides nothing:* the move 07:00 to 08:00; last Friday of the month against the other Fridays; years; Saturdays and Sundays; the best three days taken out; Ether by the same rule.
*Chance, by arithmetic before the look:* 156 Fridays with a swing of 67 bp have an error of 5.4 bp. A true 22 bp reaches the bar in 50 of 100 cases, a true 30 in 93; with no effect at all it is reached by luck in fewer than 1 of 1,000.
**A miss closes the calendar form only.** The source's own condition stays unanswered until data by strike are free.
