---
id: ef_gap_auction
title: "Limit orders in the opening auction against an overnight move without results, closed in the closing auction"
team: "research center, department events_flow, round events_flow-r01"
published_evidence:
  - "Della Corte, Kosowski, Wang, Market Closure and Short-Term Reversal, working paper Nov 2015 (cicfconf.org, excerpt; tables 4, 5, 7 read by the lead): S&P 500, 2011 to 2014, long and short, before costs: signal at 9:25, filled at 9:30, 0.31% a day; signal at 9:30, filled at 9:31, 0.11%"
  - "Berkman, Koch, Tuttle, Zhang 2012, Paying Attention, JFQA 47 (abstract)"
role: alpha
universe: "members of the day of the S&P 500, Nasdaq-100, S&P 400 and S&P 600, dead companies in, last close from 5 dollars, median turnover from 5 million dollars"
dataset: "ext/alpaca_auctions (official opening and closing auctions); ext/alpaca_minutes (pre-market and 9:31 prices); ext/alpaca_daily, ext/us_panel; ext/databento crosses (second source); ext/sec_fundamentals (results)"
dev_start: 2017-02-01
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-24
replication: []
benchmark: "like stocks without a gap on the same day, from auction to auction; SPY beside it"
factors: []
headline: grid_average
grid: {rung_atr: [0.75, 1.0, 1.25, 1.5]}
costs: {bps: 3.5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "ten places a side of a tenth of the account, a quarter of a place at each of four limits"
lag: 0
ppy: 252
max_tier: B
unit: day
falsified_if:
  - "AGAINST if the net lead of both legs over like stocks is zero or below in development"
  - "STOP without a read unless the net lead passes a one-sided p of 0.05 and the other conditions of section 5 hold"
  - "FALSE PRICE if the lead of both legs on Nasdaq-100 names falls by more than 3 bp when the independent source's opening price is used"
---
# ef_gap_auction: the other side of the opening auction

**Status: DRAFT, second form after the skeptic's attack, 28 December 2026, not frozen.** The auction prices are not loaded yet.

**Plainly.** Some people must sell at the open after a bad night, others must buy after a good one. They want the open, not the price. We offer to take the other side at a price fixed beforehand, inside the opening auction, where nobody pays a spread, and leave in the closing auction of the same day. Does that pay after costs?

**To stand at the top of the result page:**

- (a) **Not blind.** The desk has seen many figures of these years from 9:31 and 10:01 on. And one table of the data check (`t1_ndx_cross.csv` in the store) holds the first minute's close less the cross for Nasdaq-100 names that opened far under their last close: a signed first-minute return of the long leg, about 1,373 cases at one ATR. It should not have been computed. The data engineer
  and the skeptic saw it; the note leaves it out. The lead has not opened it; the expected 13.5 bp comes from the paper and was written before he knew of the table.
- (b) A program at 9:27 recognises only about half of the gaps; the test uses these alone.
- (c) The cost of an order in the opening auction is an assumption; no history can measure it.

## 1. What is new, and what was seen

Nearest: `NC01`, `IS02`, `IS04`, `IN07`, `P05` (all bought or sold at 9:31, 9:36 or 10:01 with market orders; nothing after cost), `night_day` (auction to auction, chosen by momentum). New: the order takes part in the auction.
`NC01` from 10:01 to the close of the same day, over like stocks: rises without a filing that held +8 bp, rises that had turned -2, falls between -2 and +3. So **after 10:01 nothing is left for either leg; the whole claim lives between the auction and 10:01.** The 48 bp that `NC01` lost on rises came on the two days after and say nothing for the short leg.

## 2. The order, step by step

**The evening before (D-1, after the close).** Known: last official close, ATR (mean true range of the 14 sessions to D-1, in percent of the last close), lists, ex-days.

1. In are members of the day; last close from 5 dollars; median turnover of 20 sessions from 5 million dollars.
2. Out: ex-day of a split, spin-off, special dividend or new share on D; sessions whose ATR window holds a listed false day of the panel (note `data`, section 5) or a split without repair; early-close days. An ordinary dividend with ex-day D is taken off the last close.
3. Four limits a side: last close times (1 - k x ATR) for a purchase, (1 + k x ATR) for a short sale, k = 0.75, 1, 1.25, 1.5; rounded to the cent away from the last close.
4. Short side out where Rule 201 is in force on D: the stock traded 10% or more under its previous close during D-1.

**In the morning.** 5. At 9:27:00 the last pre-market trade (minute bars that ended by 9:27) is compared with the last close. An order goes out for a stock only if that price is at least 0.75 x 0.75 ATR away: below, the four purchases; above, the four short sales. No pre-market trade: no order. Over 40% away: no order.
6. No order if results are known: 8-K item 2.02 or the earnings calendar's release, accepted between 16:00 of D-1 and 9:20 of D. Results filed later that day stay in and are shown apart.
7. **When there are too many:** ranked by distance in ATR, largest first, at most ten stocks a side. **Why not decided the evening before, as the head asked:** one limit one ATR away fills on about 0.7% of all stock-days a side. Forty orders sent blind would fill once in four days; 1,500 stocks times a tenth of the account cannot be reserved. The price at 9:27 is seen
   before the auction, the order is in before the 9:28 cut-off, and nothing of the opening is used.
   **The desk's lag rule:** the lag-1 form is every order of steps 1 to 4, decided the evening before for all stocks of the lists. No account can place it, but it can be computed honestly, and it stands beside the main figure under that name (one more counted look, no verdict from it).
8. Size: a tenth of the account a stock, a quarter of it at each limit, whole shares rounded down (no fraction may enter an auction). Buying power needed: ten places a side = twice the account, the ordinary margin; none is held overnight. Not checked: how the broker reserves buying power for four limits a stock, and whether its rule on day trades below 25,000 dollars has gone.

**The auction.** 9. A limit is filled if the official opening price of the listing exchange is better than the limit by at least one cent; price = the official opening. **A print exactly at the limit is no fill** (others stand before us). The hour of the auction does not matter: a stock opened late at 9:47 fills then.
   No opening auction by 15:30, or none at all: no fill. A halt before the opening: the order waits for the opening auction; a reopening auction after a halt is not used.
10. **Exit:** market-on-close order right after the fill; price = official closing auction. No closing auction that day: the next official auction or, if none comes, the panel's last payment; counted.

**Median day:** 10 orders to buy and 16 to sell would be wanted, 38% to 43% are filled at the first limit or deeper; with ten a side about 2.2 full places are used long and 2.4 short ([counts](../../center/departments/events_flow/notes/events_flow-r01_power_plan.txt), from the store's opening prices).

## 3. Costs

There is no spread, but **our order moves the price**. What is known: a closing-auction order of 1% of a day's turnover moves small NYSE stocks 7.4 and small Nasdaq stocks 12.5 bp (Goyal, Jegadeesh, Wu 2026, 2012 to 2021, read in part); opening auctions move more, no figure seen.

- **Charged per filled case, in the claim and in the account:** the larger of 7 bp and 1 bp of fees + 37.5 x root(q) + 12.5 x root(q); q = the **whole place** in percent of the median daily turnover. The 37.5 is three times the closing figure and **my assumption** (the opening auction is six to ten times smaller; a square-root law gives 2.4 to 3.2).
- **The place of the claim is 2,500 dollars, an account of 25,000.** That gives 7.3 bp as a mean of days. At 100,000 dollars (place 10,000) it is about 9 bp, in the S&P 600 14 to 30; at 10,000 dollars the floor. All three are shown; the claim is judged at 25,000. "How much money can this carry" is an answer of the test, not a condition.
- **Twice the cost** = twice the charged amount, floor and fee included. Shown beside every main figure. It is no condition for the read, because my own expectation (13.5 before cost) does not reach it (14.6): if the test ends between once and twice, the page says **"does not survive twice the assumed cost"**, and by protocol section 6 no tier above C is possible.
- **The figure to look at is the cost at which the lead is zero.** Real fills can only be measured with real orders; the simulated account cannot do it.
- Borrowing: no fee assumed; unproven, as no history of borrowable stocks exists. Shown apart: S&P 500, Nasdaq-100 and 400 with a price from 10 dollars.
- Shown: the result without cases in which the place is over 5% of the official opening volume (known only afterwards: a description, never a rule).

## 4. False prices

**Why this is the main danger.** Fill condition and entry price are the same number. A print that is wrong by chance passes the limit more often when it errs in our favour and is then "bought cheaply". With made-up errors of the size seen on late NYSE openings the skeptic finds: 5% wrong prints on NYSE order days make 5 bp (S&P 500) and 13 bp (400, 600) out of nothing, about 4 bp in the main figure.

**The official opening** is chosen by what its code means, not by which code fits best: the print of the **listing exchange of that day** with the condition "market center official open" (Q); if the exchange sent none, its "opening print" (O); two of a kind: the larger. (Meaning of the codes from memory; to be confirmed in the service's public list of conditions before the load is read.)

**Three checks before any return; their figures are written here at the freeze:**

1. **Nasdaq-100, days without a gap only** (opening within half an ATR): the rule above gives the Databento cross on at least 99% of days, within half a bp. The gap days are kept for the control below and not looked at here.
2. **NYSE and all others: is the print an auction?** For every order day: size of the official print against the volume of its own minute and against the largest minute from 9:30 to 9:44. **Sound** = at least half of its own minute's volume, or at least a quarter of the largest minute. Everything else is **unsound** (the known fault, a small early trade, is unsound by this rule).
3. The share of unsound prints among order days, by exchange and list. **If it is over 2% on the NYSE, the plan is not frozen for NYSE names** until the cause is known.

**Repairs, in this order, each counted:** (i) unsound prints out; (ii) official opening more than 10 bp outside the low-high range of the minute bars from one minute before to one minute after its time stamp: out; (iii) overnight step of raw prices and panel more than 3 points apart: out; (iv) official close and raw daily close more than 1% apart: out.
**The verdict is given on the repaired cases;** without repairs beside it. Every case over 40% either way is looked at by hand before any return is computed.

**Controls after the run:**

- **Independent price.** On Nasdaq-100 names from May 2018, **before any repair**, the whole test runs twice on the same orders: official opening, and Databento cross for fill and price. If the net lead of both legs is more than 3 bp lower with the cross: **FALSE PRICE.** This covers only 14.5% of the filled stock-days; it says nothing about the NYSE.
- **NYSE by soundness.** Lead of the unsound cases beside the sound ones; lead of NYSE cases whose official print is itself the largest of the first 15 minutes beside the rest. If the lead before cost on NYSE names stands only outside that firmest group, i.e. is zero or below inside it: **FALSE PRICE** for the NYSE, and the main claim is judged as failed.
- **Pessimistic price:** fill only if official opening and the average price of the auction's minute are both better than the limit, at the worse of the two. A lower bound, about 8 to 14 bp too dear by the data note; shown, no condition.
- **What the next minute takes back.** Every result is split: official opening to the open of the second minute bar after it, and from there to the close.

## 5. The claim

- **Order, case, day.** Each limit is an order; each filled order one case with equal weight. **Return of a leg on a day** = mean over all its filled orders, all four limits together, signed so that a gain is positive, from official opening to official close. A limit without a fill adds nothing. All orders of steps 5 and 6 count, before the cut to ten a side: this is the test of the mechanism.
- **Lead:** less the same-signed return of like stocks: same list and day, no order wanted (before the cut to ten), no results since the last close, official opening within half an ATR of the last close; their return in units of their own ATR, times the case's ATR. Fewer than 20 of them: all stocks of the list without an order.
- **Both legs:** the mean of the legs that had a fill that day. **Each day counts once.** Net of the cost of section 3. Error: Newey-West, five lags, on the daily series. No separate choice of a limit: each of the four is shown as its own series.

**MAIN CLAIM: the net lead of both legs is above zero.** Beside it each leg with the same figures and a verdict of its own (above zero at p 0.05 / not shown / zero or below). A leg that fails is not cut out afterwards: a test of the other leg alone would be a new, counted variant.

**Verdicts in development, first that applies:** FALSE PRICE (section 4) / AGAINST (net lead zero or below) / STOP (any condition missed) / WORTH A READ.

**Conditions for asking for the read, all of them:**

1. net lead of both legs above zero at a one-sided p of 0.05 (about 6 bp);
2. above zero without 2020, and without the ten days with the highest lead of both legs;
3. **above zero without the days on which the whole list gaps** (median opening gap of the case's list over half an ATR in the direction of the order: 4% of the days, 40% of the fills); there the like stocks are odd ones and part of a market rebound can pass for a lead;
4. above zero before cost on NYSE and on Nasdaq names, each alone (listing exchange of the day; others and unknown count in the main figure only);
5. the account of 25,000 dollars above zero after cost.

**What the sample can show.** Errors from stand-in stocks: both legs 3.6 bp (3.4 to 4.1 by the skeptic's three ways), long 5.5, short 4.4. Chance of passing **all five** conditions, simulated with the plan's own order days and planted leads ([output](../../center/departments/events_flow/notes/events_flow-r01_power_joint.txt)):

| true lead before cost, bp | 0 | 7.5 (cost only) | 10 | **13.5 (my expectation)** | 17 | 22 |
|---|---|---|---|---|---|---|
| passes all, of 100 | 0 | 5 | 19 | **56** | 88 | 99 |
| account of 25,000 dollars, a year | -8% | 0% | 3% | 7% | 11% | 16% |

So **a STOP does not refute the idea at the size I expect; it refutes about 20 bp and more.** The yearly mean of the unhedged account has an error of 4.5 points over these five years: its figure is a description, only its sign is a condition.

**If the head orders the read** (2022-01-03 to 2026-12-24, once, by an `rc-checker`): CONFIRMED if the net lead passes p 0.05, no FALSE PRICE, and the account ends above zero; AGAINST at zero or below; else NOT SHOWN. Its error is assumed to be that of development; it is counted from pre-market and opening data of those years before the read, without returns. Tier B at most: no replication set exists.

## 6. Money

Account of 25,000 dollars (10,000 and 100,000 beside it), ten places a side, step 7, **not hedged**: the net exposure is 18% of the account on average and over 40% on one day in ten. Shown: return a year, volatility, largest loss, worst single day with its number of positions, days without an order and without a fill, times the account is turned, share of the money lost to
whole shares (at 10,000 dollars about 85% is placed), each year; at base and twice the cost; before cost; SPY and its open-to-close return beside it. Beside it, chosen from never: twenty orders a side with the same size of a place; the same account with SPY sold or bought against the net exposure at the opening.

**Expected, corrected downwards.** Gate 1 said 15% a year. That counted every gap, also those nobody could have seen at 9:27. With ten orders a side the account is turned 56 times long and 60 times short: **about 7% a year**, volatility 8% to 12%, largest loss 10% to 15%; about 5% at 100,000 dollars; if there is no edge, 8% a year is lost.

## 7. Shown always, chosen from never

All years (how many above zero); without 2020; without the ten best days; March 2020 alone; each limit; by list, exchange, limit, weekday; results filed after 9:20; filing other than results since the last close or none; orders by the price at 9:20 instead of 9:27; age of the last pre-market trade; days on which the list itself moved more than one ATR against ordinary days; both legs on the same day against one alone;
filled against unfilled orders (what got away); share of orders that could not be sent for lack of places; gaps nobody could see at 9:27, as counts only.

## 8. Before the run

Code on made-up auctions first (`scripts/research/center/events_flow/gap_*.py`): no effect (must find nothing), a planted return of 10 bp, false openings with mean zero planted on 5% of NYSE order days (the soundness check must find them, and the lead of the repaired cases must be zero), a planted false opening on Nasdaq names (must come out as FALSE PRICE), a market that falls all day after gaps (the lead must find nothing), a dividend, a split, a late opening, a missing auction, a print at the limit, more than ten
orders. Look-ahead: all data after 9:27 replaced by noise must leave every order unchanged. Then the three checks of section 4 on the loaded auctions, their figures written here; the head reads the plan and freezes it; only then the auctions are joined with prices.

Settings: `config/research/ef_gap_auction.yaml`. **Not tested:** real fills, partial fills, refusal of an order by the broker, the time between 9:27:00 and 9:28:00 for a program, stocks outside the lists.

## 9. Answers to the questions of the skeptic (two coders must read alike)

1. Average over the limits: one mean over the day's filled orders (section 5). 2. FALSE PRICE: more than 3 bp lower, both legs together. 3. Judged: the repaired cases. 4. Listing exchange of the day, from the auctions themselves (the exchange that sent the official opening), else the security master. 5. Ten best days: by the net lead of both legs; for the
lead only, not for the account. 6. Like stocks: before the cut to ten; stocks with results are not among them. 7. Last pre-market trade: any age and size since 4:00 of that morning; age shown. 8. Results: 8-K item 2.02 by its acceptance time up to 9:20; a calendar entry "before the open" without such a filing counts as known (the date is announced ahead). 9. A stock in two lists: the larger list
(S&P 500 and Nasdaq-100 before 400 before 600). 10. Twice the cost: of the whole charged amount. 11. No closing auction: the return to the exit, also over the night, enters the day of the entry.

Attack: [skeptic's note](../../center/departments/events_flow/notes/events_flow-r01_skeptic_gap_plan.md). Not taken over: a hedge in the main account (it would double the orders of a small account; shown beside it).
