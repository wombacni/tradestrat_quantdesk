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
grid: {}
costs: {bps: 3.5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "ten places a side of a tenth of the account, a quarter of a place at each of four limits"
lag: 0
ppy: 252
max_tier: B
falsified_if:
  - "AGAINST if the net lead of both legs over like stocks is zero or below in development"
  - "STOP without a read unless the net lead passes a one-sided p of 0.05 and the other conditions of section 5 hold"
  - "FALSE PRICE if the lead of both legs on Nasdaq-100 names falls by more than 3 bp when the independent source's opening price is used"
---
# ef_gap_auction: the other side of the opening auction

**Status: third form, 28 December 2026; whether and at which commit it is frozen stands in `frozen.csv`.** After two attacks of the skeptic, the readings of checker and quant, and the check of the loaded auctions. Not joined with any later price.

**Plainly.** Some people must sell at the open after a bad night, others must buy after a good one. They want the open, not the price. We offer to take the other side at a price fixed beforehand, inside the opening auction, where nobody pays a spread, and leave in the closing auction of the same day. Does that pay after costs?

**To stand at the top of the result page:**

- (a) **Not blind.** The desk has seen many figures of these years from 9:31 and 10:01 on. And one table of the data check (`t1_ndx_cross.csv` in the store) holds the first minute's close less the cross for Nasdaq-100 names that opened far under their last close: a signed first-minute return of the long leg, about 1,373 cases at one ATR. It should not have been computed. The data engineer
  and the skeptic saw it; the note leaves it out. The lead has not opened it; the expected 13.5 bp comes from the paper and was written before he knew of the table.
  A second slip: while building the program the quant counted the volumes of the first minutes after 9:30 on real order days; no price and no return. A third, noticed late: the note `data` compares the average price of the first minutes with the opening on gap days ("8 to 14 bp too dear", quoted in section 4). That is a hint at the first minute of the long leg, and the lead had read it before he wrote down his expectation.
- (b) A program at 9:27 recognises only about half of the gaps; the test uses these alone.
- (c) The cost of an order in the opening auction is an assumption; no history can measure it.

## 1. What is new, and what was seen

Nearest: `NC01`, `IS02`, `IS04`, `IN07`, `P05` (all bought or sold at 9:31, 9:36 or 10:01 with market orders; nothing after cost), `night_day` (auction to auction, chosen by momentum). New: the order takes part in the auction.
`NC01` from 10:01 to the close of the same day, over like stocks: rises without a filing that held +8 bp, rises that had turned -2, falls between -2 and +3. So **after 10:01 nothing is left for either leg; the whole claim lives between the auction and 10:01.** The 48 bp that `NC01` lost on rises came on the two days after and say nothing for the short leg.

## 2. The order, step by step

**The evening before (D-1, after the close).** Known: last official close, ATR (mean true range of the 14 sessions to D-1, in percent of the last close), lists, ex-days.

1. In are members of the day; last close from 5 dollars; median turnover of 20 sessions from 5 million dollars; **ATR from 1% of the last close** (a company with an agreed takeover hardly moves: a tiny step would count as a large gap there). This takes out 1.2% of the stock-days and 1.7% of the order days.
2. Out: ex-day of a split, spin-off, special dividend or new share on D; sessions whose ATR window holds a listed false day of the panel (note `data`, section 5) or a split without repair; early-close days. An ordinary dividend with ex-day D is taken off the last close.
3. Four limits a side: last close times (1 - k x ATR) for a purchase, (1 + k x ATR) for a short sale, k = 0.75, 1, 1.25, 1.5; rounded to the cent away from the last close.
4. Short side out where Rule 201 is in force on D: the stock traded 10% or more under its previous close during D-1.

**In the morning.** 5. At 9:27:00 the last pre-market trade (minute bars that ended by 9:27) is compared with the last close. An order goes out for a stock only if that price is at least 0.75 x 0.75 ATR away: below, the four purchases; above, the four short sales. No pre-market trade: no order. Over 40% away: no order.
6. No order if results are known: 8-K item 2.02 or the earnings calendar's release, accepted between 16:00 of D-1 and 9:20 of D. Results filed later that day stay in and are shown apart.
7. **When there are too many:** ranked by distance in ATR, largest first, at most ten stocks a side. **Why not decided the evening before, as the head asked:** one limit one ATR away fills on about 0.7% of all stock-days a side. Forty orders sent blind would fill once in four days; 1,500 stocks times a tenth of the account cannot be reserved. The price at 9:27 is seen
   before the auction, the order is in before the 9:28 cut-off, and nothing of the opening is used.
   **The desk's lag rule:** the lag-1 form is every order of steps 1 to 4, decided the evening before for all stocks of the lists. No account can place it, but it can be computed honestly, and it stands beside the main figure under that name (one more counted look, no verdict from it).
8. Size: a tenth of the account a stock, a quarter of it at each limit, whole shares rounded down (no fraction may enter an auction). Buying power needed: ten places a side = twice the account, the ordinary margin; none is held overnight. Not known: how the broker counts four unfilled limits a stock against the buying power; it rejects orders that would put the account into a margin deficit.

**The auction.** 9. A limit is filled if the official opening price of the listing exchange is better than the limit by at least one cent; price = the official opening. **A print exactly at the limit is no fill** (others stand before us). The hour of the auction does not matter: a stock opened late at 9:47 fills then.
   No opening auction by 15:30, or none at all: no fill. A halt before the opening: the order waits for the opening auction; a reopening auction after a halt is not used.
10. **Exit:** market-on-close order right after the fill; price = official closing auction. No closing auction that day: the next official auction or, if none comes, the panel's last payment; counted.

**Median day:** 10 orders to buy and 16 to sell would be wanted, 38% to 43% are filled at the first limit or deeper; with ten a side about 2.2 full places are used long and 2.4 short ([counts](../../center/departments/events_flow/notes/events_flow-r01_power_plan.txt), from the store's opening prices).

## 3. Costs

There is no spread, but **our order moves the price**. What is known: a closing-auction order of 1% of a day's turnover moves small NYSE stocks 7.4 and small Nasdaq stocks 12.5 bp (Goyal, Jegadeesh, Wu 2026, 2012 to 2021, read in part); opening auctions move more, no figure seen.

- **Charged per filled case, in the claim and in the account:** the larger of 7 bp and 1 bp of fees + 37.5 x root(q) + 12.5 x root(q); q = the **whole place** in percent of the median daily turnover. The 37.5 is three times the closing figure and **my assumption** (the opening auction is six to ten times smaller; a square-root law gives 2.4 to 3.2).
- **The place of the claim is 2,500 dollars, an account of 25,000.** That gives 7.3 bp as a mean of days. At 100,000 dollars (place 10,000) it is about 9 bp, in the S&P 600 14 to 30; at 10,000 dollars the floor. All three are shown; the claim is judged at 25,000. "How much money can this carry" is an answer of the test, not a condition.
- **Day trades below 25,000 dollars.** Every filled order here is a day trade. The old American rule allowed an account under 25,000 dollars three of them in five business days: the account of 10,000 dollars, with about 34 filled stocks a week in the ten places a side, could not have run this rule at all. FINRA has replaced that rule by an intraday margin from 4 June 2026, with time for
  brokers until 20 October 2027 ([notice 26-10](https://www.finra.org/rules-guidance/notices/26-10)); Alpaca says that it switched on 4 June 2026 and lowered the minimum for four times intraday buying power from 25,000 to 2,000 dollars ([its page](https://alpaca.markets/blog/finra-retires-the-pdt-rule-introducing-alpacas-new-intraday-margin-framework/), both read 28 December 2026 through a summarising tool).
  **So the figures at 10,000 dollars for 2017 to 2021 are arithmetic: possible under today's rules, forbidden then.** Another broker may still apply the old rule until October 2027.
- **Twice the cost** = twice the charged amount, floor and fee included. Shown beside every main figure. It is no condition for the read, because my own expectation (13.5 before cost) does not reach it (14.6): if the test ends between once and twice, the page says **"does not survive twice the assumed cost"**, and by protocol section 6 no tier above C is possible.
- **The figure to look at is the cost at which the lead is zero.** Real fills can only be measured with real orders; the simulated account cannot do it.
- Borrowing: no fee assumed; unproven, as no history of borrowable stocks exists. Shown apart: S&P 500, Nasdaq-100 and 400 with a price from 10 dollars.
- Shown: the result without cases in which the place is over 5% of the official opening volume (known only afterwards: a description, never a rule).

## 4. False prices

**Why this is the main danger.** Fill condition and entry price are the same number. A print that is wrong by chance passes the limit more often when it errs in our favour and is then "bought cheaply". With made-up errors of the size seen on late NYSE openings the skeptic finds: 5% wrong prints on NYSE order days make 5 bp (S&P 500) and 13 bp (400, 600) out of nothing, about 4 bp in the main figure.

**The official opening = the largest print of the day with the code O ("market center opening trade"), sent by any exchange; if there is none, with the code Q ("market center official open").** The exchange that sent it is the listing exchange of the day. Meaning of the codes read in the public lists ([data sheet](../data/alpaca_auctions.md)).
Why O and not Q first, as the first forms said: Q is sent by the listing exchange only from the end of 2020 on; before, the only Q prints come from other exchanges and are ten shares large. Where the same exchange sends both, price and size are the same on all 255,817 days.

**Three checks before any return, done 28 December 2026** ([sizes and minutes](../../center/departments/events_flow/notes/events_flow-r01_soundness.txt), [the final rule](../../center/departments/events_flow/notes/events_flow-r01_final_print.txt), `auctions_sound.py`, `auctions_final.py`, `auctions_check*.py`; no opening against any later price):

1. **Nasdaq-100, days without a gap, against the Databento cross: 0 of 91,894 days differ by more than half a bp** (upper 95% bound 0.003%). There is no day on which only one of the two shows a gap. False prints on 5% of days would have shown on about 4,600. So the rare fault that the control after the run would find only in 45 of 100 cases has hardly any room on Nasdaq names.
2. **NYSE: is the print an auction?** A second exchange sends an opening print over half as large as the NYSE's on 88 of 1.14 million days; the print is never before 9:30, inside the price range of its own minute on 99.99%, under 100 shares on 0.04% (order days: none).
   On the days of the known fault (a small first bar, the large minute later) it is not the early small trade: on 85% of such order days its minute **is** the late large one.
3. **The exchange's own label and the usual size.** From November 2020 the NYSE also sends its official open (Q): on order days it equals the print in 6,336 of 6,336 cases. Before, only the size speaks: the print is under a quarter of the stock's own usual opening print on 0.03% of order days.

**What stays open:** a wrong NYSE price of normal size before November 2020. One per cent of such prints would make about 0.8 bp in the main figure (skeptic).

**A bar that was missed, said openly.** The draft wanted at most 2% "unsound" NYSE prints, measured as "the print's minute is not the largest from 9:30 to 9:44 and the print is under a quarter of it". The NYSE has **2.6%** on all days with a pre-market move of the needed size (2.0% on the plan's exact 35,022 order days, after all exclusions). On Nasdaq names, where the print is proven true, it is 4.3% (3.1%): the measure counts days on which more is traded later, not false prints. The bar is therefore not lowered but given up as a wrong measure,
and the two tests under point 3 stand in its place. They were chosen after the figure was seen. **The head has accepted them on 29 December 2026, before any return:** the old measure calls 3 to 4% of proven Nasdaq prints unsound, so it cannot tell false from true.
The measure must not be used as a repair either: on every one of these days the larger volume comes **after** our entry, so dropping them could choose the outcome (3% of cases that are 100 bp worse than the rest would add 3 bp). They stay in the verdict and are shown apart.

**Repairs, in this order, each counted; none uses anything after the print's own minute except (iv), which compares two sources of the close:** (i) print under a quarter of the median size of the stock's last 20 official opening prints (split-adjusted, at least 10 of them): out; (ii) price more than 10 bp outside the low-high range of the bar of its own minute and of the minute before: out; (iii) overnight step of raw prices and
panel more than 3 points apart: out; (iv) official close and raw daily close more than 1% apart: out.
On the plan's exact order days (55,928, of them NYSE 35,022, Nasdaq 20,847) the repairs take out 11, 2, 16 and 16 cases; 10 have no opening auction. Left: 55,873 (repair (iv) for the close of the day itself comes with the run). In repair (iii) ten of the 16 are good cases whose raw close of D-1 is wrong, two (HR) false orders, two (MRK, IBM) look like spin-offs in no list, two are unexplained; in the last four the panel had settled a disputed step with the help of the day's close, which touches four cases at most.
**The verdict is given on the repaired cases;** without repairs beside it. Every opening over 40% either way was looked at by hand before any return: 50 among all eligible stocks, 4 of them order days (three on 9 March 2020, one on 9 November 2020, all late NYSE openings). In all 50 the daily open and, where they exist, the second source and the 9:27 price show a move of the same direction, in 42 of the same size (within 5 points). In eight the auction came minutes after the first trade elsewhere and at another price, always with far more than the usual size; three of these are order days. No fault of the data is shown, so none is taken out.

**Controls after the run:**

- **Independent price.** On Nasdaq-100 names from May 2018, before any repair, the whole test runs twice on the same orders: official opening, and Databento cross for fill and price. If the net lead of both legs is more than 3 bp lower with the cross: **FALSE PRICE.** On all 8,821 order days with both the two prices are equal, so this can no longer be expected; it checks the program.
- **NYSE:** no independent price exists. Shown: lead before cost on NYSE names before and from November 2020; days on which more is traded later (the 2.6% above) beside the rest; the main figure without them.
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

**What the sample can show.** Errors from stand-in stocks: both legs 3.6 bp (3.4 to 4.1 by the skeptic's three ways), long 5.5, short 4.4. Chance of passing **all five** conditions, simulated with the plan's own order days and planted leads ([output](../../center/departments/events_flow/notes/events_flow-r01_power_joint.txt); `scripts/research/center/events_flow/power_joint.py` rebuilds everything from the store):

| true lead before cost, bp | 0 | 7.5 (cost only) | 10 | **13.5 (my expectation)** | 17 | 22 |
|---|---|---|---|---|---|---|
| passes all, of 100 | 0 | 4 | 20 | **54** | 89 | 99 |
| account of 25,000 dollars, a year | -8% | 0% | 3% | 7% | 10% | 16% |

The finished program on 300 made-up markets of its own finds 15 at 10 bp and **49 at 13.5**, and at a true net lead of zero a false "worth a read" in 4.5 of 100; repeated on the final text (200 markets each) 48 and 4.0. The lower figures are the ones to quote.

**At the expected size this test is a coin toss: 49 in 100.** The first lines of the result page say so whatever comes out, with the net lead, its 95% interval and what the verdict refutes. If the lead lies above zero but misses p 0.05, the page says: "The estimate is x bp (from a to b). A true lead of the expected size would have been missed in about half of all such tests; this result neither shows nor refutes it." No second form is run on these years for that reason.

So **a STOP does not refute the idea at the size I expect; it refutes about 20 bp and more.** The yearly mean of the unhedged account has an error of 4.5 points over these five years: its figure is a description, only its sign is a condition.

**If the head orders the read** (2022-01-03 to 2026-12-24, once, by an `rc-checker`): CONFIRMED if the net lead passes p 0.05, no FALSE PRICE, and the account ends above zero; AGAINST at zero or below; else NOT SHOWN. Its error is assumed to be that of development; it is counted from pre-market and opening data of those years before the read, without returns. Tier B at most: no replication set exists.

## 6. Money

**Without a loan (owner, 29 December 2026: fixed stakes, fully paid, nothing shared).** Ten places a side of a tenth each need twice the account for some hours. The result therefore shows the account **fully paid** first: every place a twentieth of the account, that is half of the return and half of the loss of the form below, as arithmetic; no order, no case and no verdict changes with it.

Account of 25,000 dollars (10,000 and 100,000 beside it), ten places a side, step 7, **not hedged**: the net exposure is 18% of the account on average and over 40% on one day in ten. Shown: return a year, volatility, largest loss, worst single day with its number of positions, days without an order and without a fill, times the account is turned, share of the money lost to
whole shares (at 10,000 dollars about 85% is placed), each year; at base and twice the cost; before cost; SPY and its open-to-close return beside it. Beside it, chosen from never: twenty orders a side with the same size of a place; the same account with SPY sold or bought against the net exposure at the opening.

**Expected, corrected downwards.** Gate 1 said 15% a year. That counted every gap, also those nobody could have seen at 9:27. With ten orders a side the account is turned 52 times long and 54 times short: **about 7% a year**, volatility 8% to 12%, largest loss 10% to 15%; about 5% at 100,000 dollars; if there is no edge, 8% a year is lost.

## 7. Shown always, chosen from never

All years (how many above zero); without 2020; without the ten best days; March 2020 alone; each limit; by list, exchange, limit, weekday; results filed after 9:20; filing other than results since the last close or none; orders by the price at 9:20 instead of 9:27; age of the last pre-market trade; days on which the list itself moved more than one ATR against ordinary days; both legs on the same day against one alone;
filled against unfilled orders (what got away); share of orders that could not be sent for lack of places; gaps nobody could see at 9:27, as counts only.

## 8. Before the run

Code on made-up auctions first (`scripts/research/center/events_flow/gap_*.py`): no effect (must find nothing), a planted return of 10 bp, false openings with mean zero planted on 5% of NYSE order days (repair (i) must find the small ones, and the lead of the repaired cases must be zero), large later volume that goes with bad outcomes (must not flatter the lead), a planted false opening on Nasdaq names (must come out as FALSE PRICE), a market that falls all day after gaps (the lead must find nothing), a dividend, a split, a late opening, a missing auction, a print at the limit, more than ten
orders. Look-ahead: all data after 9:27 replaced by noise must leave every order unchanged. The three checks of section 4 on the loaded auctions are done and written there. The head reads the plan and freezes it; only then the auctions are joined with prices.

Settings: `config/research/ef_gap_auction.yaml`. **Not tested:** real fills, partial fills, refusal of an order by the broker, the time between 9:27:00 and 9:28:00 for a program, stocks outside the lists.

## 9. Readings, fixed before the freeze

Answers to the skeptic, the checker ([40 questions](../../center/departments/events_flow/notes/events_flow-r01_gap_readings.md)) and the quant ([25 questions](../../center/departments/events_flow/notes/events_flow-r01_gap_build.md)). Where a point is not named, the reading written there as "I would take" by the checker holds; where he and the program differ, this list decides.

**Stocks and the evening**
1. Three lists: S&P 500 with Nasdaq-100, 400, 600; a stock in two counts in the larger. Share classes are two stocks. Early-close days are out altogether.
2. Last close = the panel's `price` of D-1 (raw daily close, repaired), at most five calendar days old. An ordinary dividend of ex-day D is taken off for every use of it. A dividend of 5% or more counts as special.
3. ATR = mean of the 14 true ranges to D-1 on the panel's scaled prices over the scaled close of D-1; all 14 needed. Median turnover: all 20 sessions needed.
4. False days: the seven of note `data`, JWN 2018-03-26, WYN 2018-06-01, GRUB 2021-06-15, and the 14 sessions after each. The panel's `suspect` flag is not used.
5. Rule 201: low of D-1 at or under 90% of the close before, on scaled prices.

**The morning**
6. Last pre-market trade: close of the last minute bar stamped 4:00 to 9:26, any age and size.
7. Results known: 8-K with item 2.02 (no amendments), `accepted_at` turned from UTC to New York, from 16:00 of D-1 to 9:20 of D; or a calendar row announced in that window, or "before the open" of D without regard to its hour. Filing to stock by company number and by ticker, both; stocks without a match count as without results, their share is stated.
8. The cut to ten: by distance in ATR, ties alphabetical, after all exclusions known at 9:27. What a repair takes out later leaves its place empty.

**The prints**
9. **Official opening = the largest O print of the day of any exchange, else the largest Q print; listing exchange of the day = the exchange that sent it** (N = NYSE; T and Q = Nasdaq; others). It serves only to sort cases, no order depends on it. After 15:30: none. (The rule "exchange of the M print of D-1" named a wrong exchange on 17% of order days.)
10. Official close: the largest print with code 6 ("market center closing trade") of any exchange, else the largest M, else the raw daily close. No trading at all: the next official auction of either kind, else the panel's last payment.
11. A day for which the service gave no answer ("no auction data": six companies in December 2021, and units without a row) is out for cases and like stocks and counted; it is not "no auction held".
12. Repair (i) as in section 4; fewer than 10 earlier opening prints: the repair is not applied. (ii) the bar of the print's minute and the one before; none of the two exists: not applied, counted. (iii) raw daily bars against the panel, opening over the close before. (iv) on D-1 **and** D. All four also clean the like stocks.
13. By hand: an opening over 40% is taken out only if a second source shows a fault of the data, without looking at a later price; each decision with its reason in the file.

**Lead**
14. Like stocks pass steps 1 to 3 of section 2, had no order wanted before the cut (a stock without a pre-market trade is one of them, one over 40% away is not), no results known, both auctions, and an opening within half an ATR. Fewer than 20: the last condition falls, the others stay. They bear no cost.
15. Cost = the larger of 7 and (1 + 50 x root(q)).
16. One mean over all filled orders of a leg on a day; no average of four series. A day without a fill is not in the series; lags count its observations; Bartlett weights, no correction; normal p.
17. Each limit alone, and the lag-1 form (with stocks that had results in the night, no cut), use the like stocks of the main form.

**Conditions**
18. Condition 2: two separate figures. Ten best days by the net lead of both legs.
19. Condition 3: the list is **down for purchases, up for short sales**; median over all stocks of the list that pass steps 1 to 3; the cases of that list and side are taken out, not the day.
20. Condition 4: exchanges by point 9. Condition 5: final equity above the start, repaired cases only.
21. FALSE PRICE, independent source: the same orders, only days with both prices, only the case's opening is exchanged; official less cross in the mean net lead of both legs over 3 bp. (By the made-up markets this finds false prints on 20% of days in 95 of 100, on 5% of days in 45.)
22. No verdict FALSE PRICE for the NYSE; condition 4 (above zero before cost on NYSE and on Nasdaq names, each alone) stays.

**Account**
23. A place = a tenth of the equity of the evening before; whole shares at the limit price; q from the place at that equity. No interest. Hedge with SPY (shown only): 7 bp.
24. Second bar after the auction: the first bar stamped at least two minutes after the auction's minute. Pessimistic price: the minute's `vwap` from the raw bar file.
25. Shown apart in addition: the last 60 sessions of a company, by the reason of its end. A day on which a takeover is announced is no overnight move that comes back; it stays in, because nobody sorts it out by rule at 9:27.

Not taken over from the skeptic: a hedge in the main account (it would double the orders of a small account; shown beside it).
