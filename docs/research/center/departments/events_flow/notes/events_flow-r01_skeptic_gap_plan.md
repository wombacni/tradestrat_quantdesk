# events_flow-r01: the skeptic on the plan `ef_gap_auction`

28 December 2026, before the freeze, no auction loaded. **C** = computed by me, **R** = read, **S** = suspected. My figures use stored opening prices to 2021, stand-ins without a gap, and made-up errors.
**My own slip:** listing the rows of the stored table `t1_ndx_cross.csv`, I also printed its column of medians, among them a signed move of gap stocks after the opening (fault 4). I pass no value on.

## The skeptic

### Must fix

**1. The plan's own expectation fails the plan's own condition.** Condition 2 wants the account above zero at twice the cost. Expected are 13.5 bp before cost; twice the floor is 14. At 100,000 dollars the plan's formula charges 9.2 bp a place on average (S&P 500 7.0, 400 9.2, 600 14.2), twice that is 18.4 (C).
Simulated with the plan's real order days, stand-in noise and a planted lead (1,500 draws, C); pass in percent:

| true net lead (at 7 bp cost) | 6 bp | p 0.05 | account 4% | account over 0 at twice the cost | 4 of 5 years | without 10 best days | **all** | all but twice the cost |
|---|---|---|---|---|---|---|---|---|
| 0 | 4 | 5 | 8 | 1 | 19 | 10 | **0** | 1 |
| 6.5 | 58 | 62 | 55 | 12 | 79 | 76 | **11** | 39 |
| 10 | 88 | 90 | 86 | 37 | 95 | 96 | **35** | 78 |
| 15 | 100 | 99 | 99 | 80 | 99 | 100 | **80** | 98 |

So "found in 56 of 100, 87 at 10" is condition 1 alone. The true figures are 11 and 35. A STOP would say almost nothing about the idea. *Settles it:* the head decides which risk he wants, and the plan states the chance of passing **all** conditions.

**2. The false-price control is blind where the danger is.** Only 14.5% of filled stock-days have a Nasdaq cross; 55% are NYSE, 15% have no known exchange (C). On the Nasdaq-100 it is nearly circular:
- `auctions_check.py` picks the condition code by agreement with the very cross that later judges it;
- repair 2 first removes every case more than 20 bp apart. The control must run **before** repair 2.

**3. On the NYSE a false print makes a gain by itself, and nothing in the plan would show it.** Fill condition and entry price are one number, so an error that passes the limit is also "bought cheaply". Made-up errors with mean zero, sizes from the data note (section 1, late NYSE days), on the plan's own orders (C):

| | wrong print on | false gain, day-mean |
|---|---|---|
| Nasdaq-100-sized errors, everywhere | all days | 3 bp |
| S&P 500, NYSE | 5% / 10% / 27% of order days | 5 / 9 / 23 bp |
| S&P 400 and 600, NYSE | 5% / 10% / 20% | 13 / 27 / 51 bp |

NYSE is about half of the fills, so 5% wrong prints there are worth roughly 4 bp in the main figure and 10% more than the whole hurdle of 6. How often the official NYSE print is wrong is unknown (S: rarely, if the code is right). Why the plan would not see it:
- Repair 3 compares the print with the range of minute bars that contain it. The known fault, a small first trade at 9:30 with the auction minutes later, **is** that bar, so it always passes.
- The NYSE reference in `auctions_check.py` is the vwap of a minute, which differs from the opening by -57 to 64 bp even on good days (data note). "Equal" and "within 5 bp" cannot pick a code there.
- "First part more than the whole" is only a sentence on the page, not a verdict.

*Settles it, before any return:* for NYSE names, the size of the official print against the volume of its own minute and against the largest print of 9:30 to 9:44, with the share of order days on which it is neither. *In the result:* the lead of NYSE cases whose official print is small, or not the largest, beside the rest; and the same limits on stocks without a gap, where any "gain" is print noise. A planted NYSE error belongs in section 8, which plants one only "where the second source is clean".

**4. "No return of an event was computed" and "none from the auction" are not true.** `t1_ndx_cross.csv` (written and printed by `data_open.py`) holds, for gap days **chosen by the cross**, the first minute's close less the cross: a signed return of the long leg inside the window the plan calls unseen, 1,373 cases at one ATR. The note `data` leaves that row out. *Changes:* the Nasdaq-100 part of the long leg is not blind.
*Settles it:* say so at the top of the plan, name who saw it, and whether 13.5 bp was set before or after.

### Should fix

**5. The cost inside the main claim is not defined.** 7.0 bp (10,000 dollars) or 9.3 (100,000, day-mean); with q per quarter instead of per place 7.3 (C). That is 2 bp of a hurdle of 6.

**6. The account is not the claim.** The claim is a lead over like stocks for all orders; the account takes the ten largest and is **not hedged**: net exposure 18% of the account on average, over 40% on one day in ten (C). Its yearly mean has an error of 4.5 points over these five years (C), so "at least 4%" is mostly luck at 6.5 bp (55 of 100).

**7. The yardstick on days when everything gaps.** On 54 of 1,214 filled days the list's median gap is over half an ATR the same way; they hold 41% of all fills (C). There, "gap under half an ATR" picks the odd stocks that resisted, and event stocks swing 1.3 times as much as like stocks of the same day (C), so part of a market rebound is booked as lead.
In the main figure these are 4% of the days: a rebound of 100 bp with a third left over moves it by about 1.5 bp. Fewer than 20 like stocks occur on only 8 list-days: harmless. *Settles it:* the main figure without these days, as a condition or beside the headline.

**8. The desk's lag rule.** `lag: 0` stands in the header without the reason. A price seen at 9:27 for an order at 9:28 is honest, but `RESULTS.md` asks for the execution in `meta.json` and the lag-1 result beside it. The evening form is the lag-1 form, and the plan says it is not run.

**9. 10,000 dollars.** A quarter is 250 dollars: 4% of the orders buy no share and 85% of the money is placed (C). The 25,000-dollar rule for day trades is being phased out until October 2027 and nobody checked whether Alpaca has switched (R, note `fills`). How Alpaca reserves buying power for 40 short limits is not checked (S).

### Notes

- **"6 bp" and "p 0.05" are one hurdle** (1.645 x 3.6 = 5.9), not two.
- **3.6, 5.5 and 4.4 are right within the method.** Two faults nearly cancel: stand-ins are drawn one by one (the same names on a common day add 0.1 to 0.2), and the range ratios 1.6 and 1.44 count busy days twice (1.28 on the same list and day). I get 3.4 to 4.1 for both legs, so 48 to 61 of 100 at a net 6.5 (C). "2022 to 2026 has about the same error" names no source.
- The power script leaves out the turnover filter: 10% of its stock-days are under 5 million dollars (C).

### Attacks that failed

- **Look-ahead:** ATR, lists, limits, 9:27 price, Rule 201 and filing cut-off are known in time; orders are chosen before the opening is seen.
- **Fill in full:** an order better than the clearing price by a cent goes before those at the price; a small one need not be cut.
- **The factor 37.5:** the closing auction is 6 to 10 times the opening (data note, section 9); a square-root law gives 2.4 to 3.2 times the closing figure. Three is not kind to the idea.
- **7% a year:** the arithmetic holds at 7 bp; at 100,000 dollars it is about 5% (C).

### Two coders would differ: one answer each before the freeze

1. "Average over the four limits": one mean over the day's filled quarters, or four daily series averaged? A limit without a fill that day: left out or zero?
2. FALSE PRICE: "vanishes" (header) or "falls by more than 3 bp" (section 4)? Per leg or both?
3. "With and without repairs": which of the two is judged?
4. Listing exchange of that day or the latest? Where do "unknown", CBOE and OTC names count in condition 4?
5. Ten best days: by the lead of both legs, and also out of the account?
6. Like stocks: "no order sent" before or after the cap of ten? Are stocks with results among them?
7. The last pre-market trade: any age and size?
8. The calendar gives a session, not a time: how is "accepted by 9:20" applied?
9. A stock in two lists: which one, for yardstick and count?
10. Twice the cost: of the charged amount including floor and fee?
11. No closing auction: does the night's return enter the day of the entry?

**Verdict: stands with these limits.** The rule is honest and tradable as timed. It must not be frozen before faults 1 to 4 are settled: as written, a true edge of the expected size passes 11 times in 100, and a false NYSE print of a few percent of days could imitate it.

My scripts are not in the repository (scratch folder of the session: `sk.py`, `sk2.py`, `sk3.py`, `sk4.py`).

## Second look

28 December 2026, on section 4 and points 9 to 14 and 22, with the loaded auctions. Read: sizes, times, volumes, and prices of prints of the same auction. No price after the print's minute (C throughout; `sk5.py`, scratch folder).

**1. The rule does not choose in our favour.** Same exchange, different prices on one order day: Nasdaq 0 of 26,803 (4,180 days are sent as T and Q, same price), NYSE 18 of 44,421, median 20 bp apart. On order days too the print equals the Databento cross: **0 of 8,821 differ.** So the FALSE PRICE control on the Nasdaq-100 is already known to pass.

**2. My fault 3 did not come true, but the reading offered is not the proof.** Nasdaq is no ruler for the NYSE: 2.6% against 4.3% could hide a false 1%, because true auctions differ in size between the two. The condition also never tests a small print whose own minute is the largest. Two better tests:
- *The NYSE's own "official open" (code Q) from November 2020:* equal on **6,336 of 6,336** order days, among them all 127 that the rule calls unsound. The data sheet's "not independently confirmed" is too modest here. But Q carries the same time stamp as O, so it is the exchange's label, not a second source.
- *Print against the stock's own usual opening print:* under a quarter of it on **0.03%** of NYSE order days (Nasdaq 0.07%), and 0.02% also pass repair (i). By my earlier table that is worth under 0.1 bp.

Left open: a wrong price of normal size inside its minute's range, 2017 to October 2020. Nothing points to one; 1% of them would make about 0.8 bp.

**3. The bar.** "Not above the Nasdaq share" is a lower bar, chosen after the miss, and weak evidence. Honest wording: the 2% bar was missed and measured the wrong thing; the two tests above replace it. They too were chosen after the miss, but either could have failed.

**4. New, must fix: repair (i) looks past the entry.** It throws a case out when a **later** minute trades over four times the print. On all 2,305 unsound order days the largest minute comes after the print, at the median at 9:37; the day's volume is 1.9 (NYSE) and 2.4 times (Nasdaq) the usual, against 1.3 and 1.4 for sound days. 134 Nasdaq and 127 NYSE ones are proven true prints.
So the verdict would rest on cases sorted by what happened after the fill, probably without those where the move went on (S). About 3% go out: for every 100 bp they are worse than the rest, the lead gains about 3 bp, half the hurdle. The group "firmest" has the same fault (89% of the cases outside it have a larger minute later), so it flatters the lead and cannot serve as a control.
*Settles it:* the verdict on cases **with** the unsound ones in; without them only beside it.

**Small:** the status line still says the auctions are not loaded; `most_unsound_nyse: 0.02` still stands in the settings.

**Verdict: do not freeze until point 4 is changed. With that change, freeze:** I know of nothing else that stops it.
