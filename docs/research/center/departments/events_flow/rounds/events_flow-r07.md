# events_flow-r07: the buyer in the closing auction

Stage: `scouting`, opened 31 December 2026, 14:40 UTC. Lead: `rc-lead`. **Up to gate 1 no return after a closing auction is computed for any case.** 2022 and later: closed.

## What I change after the last feedback

- **The swing is measured in the same hours on other days** (round 6 took it from quieter hours and was wrong by half): for a night that means the same nights, shares that were not filled.
- **One day must not carry the figure:** cases are counted by separate days, and the share of the ten fullest days stands beside every count.
- **The account, not the case:** stakes bound against stakes filled is worked out before anything is hoped for.

## What the memory says

Searched: limit on close, closing auction, overnight reversal, imbalance, close to open, month end. The years 2017 to 2021 are **not unseen** for the closing auction:

| Look (27 and 28 December 2026) | What it saw of these years |
|---|---|
| `P07` B, tape price of the auction to the next 9:30 bar | lowest tenth of auction price against 15:59 in units of the share's swing, and an auction twice its usual size: 2,884 cases a year, 6.3 bp before costs, 0.8 over like shares; the plain gap without a large auction 1.7; by size 2.6, 0.7, -1.4. `P07` A and C: next session, three days |
| `P08` B, official crosses, Nasdaq-100, 2018 to 2021 | 177 cases a year, 5.9 bp, 1.9 over like shares |
| `ef_gap_auction` | opening and closing auctions of the same day; nothing from a close to the next opening |

**What they did not see:** a fill rule (a limit fixed before the auction), fixed distances of 0.5 to 2%, cases whose fall came between 15:45 and 15:59, evenings with results apart. `P07` B says the middle of the lowest tenth holds nothing. Only the far tail is open.

## Assumptions, fixed before the count (31 December 2026, 14:45 UTC)

| Assumption | Value | Why |
|---|---|---|
| Shares | members of the day of S&P 500, 400, 600, Nasdaq-100; price from 5 dollars, median trade a day from 5 million dollars (20 days before) | as `P07` |
| Days | 1 Feb 2017 to 31 Dec 2021 without half days | auctions in the store |
| Price seen | last trade before 15:45 (bars up to 15:44) | head's order |
| Limit under it | 0.25, 0.5, 1, 1.5, 2, 3%; beside it 0.25, 0.5 and 1 daily swing (60 days before) | round figures, no search |
| Filled | official closing price **under** the limit; at the limit is counted apart, not as filled | an order at the clearing price may get nothing |
| Drift and push | drift = last trade before 16:00 against the price seen; push = auction against that last trade | |
| **Pushed case** | filled, and at least half of the way from the price seen to the auction price came in the auction | the rest is a **drift case** |
| Second line, Nasdaq only | price before 15:57, order by 15:58 | may be repriced |
| Known forced days | month end, third Friday (options, S&P rebalance each quarter), last June Friday but one or last (Russell), month end of Feb, May, Aug, Nov (MSCI) | published ahead |
| Sound print | inside the range of its own minute bar and the bar holds its volume; equal to the raw daily close and to a second vendor's close within 0.1% | a false price looks like the push |
| Hoped for | what is left of the push by the opening: 85% of it at best (source), half of it as the cautious case | direction |
| Chance to see | 5, 10, 20, 40 bp a case, errors by day | order of the head |

**Dies without a return if:** under 100 separate days with a pushed case at 0.5% or more, or drift cases outweigh pushed ones at every distance, or the account cannot earn 1% a year at 40 bp a case.

## Sources read

One scout ([note](../notes/events_flow-r07_sources.md)); the lead checked the tail figure in the paper's text and read the Dimensional page himself. All before costs.

- **The push comes back, but it is tiny.** 85% by 9:45; of the largest 1% (over 20 bp) 66% (Bogousslavsky and Muravyev, draft June 2021, 2010 to 2018). Mean 8 bp, large shares 2.7, small 20.6.
- **The fall just before 16:00 does not:** only 19% of the last five minutes comes back (same table).
- **Nothing was found by size of push after 2018,** nothing for 0.5, 1 or 2% in any years, nothing by published imbalance.
- **Shares leaving an index:** -30 bp from 16:00 to the auction, +63 bp by the next opening against other shares (Dimensional, 2019 to 2023; sells its own method, no number of cases, no scatter).
- Against: 2023 to 2026 the day's winners gain from 15:30 to the next opening in the whole S&P 500 (Vidovich and Zerjal, not reviewed); the turn after S&P 500 additions has shrunk (Pegoraro and others, excerpts).
- Order times: no change found since 28 December. `bmlltech.com` refused, added to the closed sites. The scout read a paper (Hu and Murphy) on a conference site whose file carries an SSRN stamp; nothing here rests on it.

## The count

[Full table](../notes/events_flow-r07_count.txt). 1,574,622 share-days with a sound price, 1,228 days, 1,811 names. Order in by 15:50, limit under the last trade before 15:45, filled when the official close is under the limit.

| Limit under 15:45 | Filled | On days | Filled by a push | On days | Pushed, of 100 filled | Mean fall: before 16:00 / in the auction |
|---|---|---|---|---|---|---|
| 0.25% | 308,662 | 1,228 | 5,788 | 1,105 | 1.9 | 52 / 1 bp |
| 0.5% | 108,266 | 1,226 | **989** | 504 | 0.9 | 83 / 1 |
| 1% | 21,310 | 1,023 | **113** | 70 | 0.5 | 153 / 1 |
| 1.5% | 6,870 | 537 | 43 | 24 | 0.6 | 225 / 1 |
| 2% | 3,133 | 263 | **24** | 14 | 0.8 | 292 / 1 |
| 3% | 1,018 | 99 | 11 | 6 | 1.1 | 401 / 4 |

- **The order buys the fall of the last quarter of an hour, not the push.** 99 of 100 fills come from trading before 16:00; the middle push of a filled order is zero.
- **Clustered:** at 1% the ten fullest days hold 36% of the fills, 20 February to 30 April 2020 holds 38%, one day 1,046 shares.
- **By size (pushed at 0.5%):** S&P 600 700, S&P 400 192, S&P 500 and Nasdaq-100 97.
- **Results that evening:** 12% of the pushed cases at 0.5%, 25% at 1% and 33% at 2%, against 1.6% of all orders. The largest pushes are partly news.
- **Known forced days** (month ends, third Fridays, Russell; 121 days): pushed cases twice as frequent at 0.5% (11.0 against 5.8 in 10,000 orders), still 1 in 100 fills.
- **Never common to all:** on no day was the middle push under -5 bp; four of five days with a pushed case at 0.5% have one or two.
- **Nasdaq line** (order by 15:58, price before 15:57): 4 to 8 pushed in 100 fills; at 1% 42 cases on 29 days in five years.
- **Short side:** the same picture, 0.6 to 1.8 pushed in 100.

**False prices.** Sound = inside its own minute bar, that bar holds its volume, equal within 0.1% to the raw daily close, to Sharadar's close (92% of share-days) and to the Nasdaq cross of Databento (102,035 share-days, none differs). 0.35% of all share-days fail, 7% of those with a push of 1% or more, 14% from 2%: left out; with them the table hardly changes (113 becomes 125). **Checked because it looked wrong:** the middle push is exactly zero. The last minute's bar does not hold the auction already: with Databento's own trades of Nasdaq members the pushes over 0.5% are 39 against 38, and 37 are the same.

## The bill

[Full table](../notes/events_flow-r07_bill.txt). Costs by the desk's model (floor 7 bp there and back); commission 0 at the broker of the paper books, seller's fees under 0.5 bp (rates from memory).

| | Filled at 0.5% | 1% | 2% | Pushed at 0.5% | 1% |
|---|---|---|---|---|---|
| Source's slopes would give back, bp (arithmetic) | 6 | 10 | 18 | 44 | 112 |
| Cost at 1,000 / 5,000 dollars, bp | 7 / 9 | 7 / 9 | | 7 / 11 | 7 / 10 |
| Error of the mean, less other shares, bp | 1.2 | 3.5 | 5.1 | 3.8 | 11.2 |
| Chance in 100 to see 5 / 10 / 20 / 40 bp | 99 / 100 / 100 / 100 | 41 / 88 / 100 / 100 | 25 / 62 / 99 / 100 | 38 / 85 / 100 / 100 | 12 / 23 / 55 / 97 |

The pushed columns cannot be bought alone: at 15:50 nobody knows which fills they will be. The scatter comes from other shares of the same nights that were not filled; only the scatter was printed. One share's night swings 124 bp.

**The account** (25,000 dollars, 25 open orders of 1,000 tie up all of it):

| Limit | Filled a year | Pushed a year | Money at work a night | A year at 5 / 10 / 20 / 40 bp a case, all fills | At 40 bp, pushed alone |
|---|---|---|---|---|---|
| 0.5% | 894 | 15.6 | 14% | 1.8 / 3.6 / 7.2 / 14.3% | 0.25% |
| 1% | 236 | 1.8 | 3.8% | 0.5 / 0.9 / 1.9 / 3.8% | 0.03% |
| 2% | 34 | 0 | 0.5% | 0.1 / 0.1 / 0.3 / 0.5% | 0 |

## The stops

| Stop, written before | |
|---|---|
| Under 100 separate days with a pushed case at 0.5% or more | 504 at 0.5%: not met; at 1% 70 days, at 2% 14: **met for the tail** |
| Falls before 16:00 outweigh the push at every distance | **met**, 99 to 1 |
| The account cannot earn 1% a year at 40 bp a case | **met** on the pushed cases (0.37% at best, ten orders of 2,500 at 0.5%); all fills at 0.5% would pass it, at 40 bp the source does not carry |

**The idea as ordered ends here.** The push is real, but a limit against the price of 15:45 is the wrong net for it.

## Where the push really sits: shares that leave an index that evening

Looked at because it is the head's own question (who must trade in this auction) with a date known ahead. A market order for the close is always filled, so no fall before 16:00 chooses the cases. [Counts](../notes/events_flow-r07_leavers.txt), nothing after the auction.

- Leaving the S&P 500 or Nasdaq-100, moving from the S&P 400 to the 600, or leaving either: 283 cases on 141 evenings. **254 on 126 evenings** remain without renamings, spin-offs, mergers and auctions under 20 times the usual.
- **Our prices show the source's push:** all 283 cases -34 bp against the middle share, clean ones -38 (source: -30). A push over 50 bp in 45 of 254, 18 in 100, against 0.075 in 100 share-days.
- **But the middle case is zero;** a sixth of the cases carry the mean.
- Error of the mean 19 bp by evening. Chance to see 60 bp 94 in 100, 40 bp 70, 30 bp 49, 15 bp 20; if the cases swing 1.5 times as much 70, 42, 29, 13.
- Account of 25,000 dollars, ten places of 2,500, cost 8 bp: 50 cases on 26 evenings a year; 2.6% a year at 60 bp, 1.1% at 30, 0.4% at 15. Five places of 5,000: 4.6, 2.0, 0.6%. The money is free on all other nights.

## Ideas and decisions

1. [`ef_close_leavers`](../../../ideas/ef_close_leavers.yaml): buy in the auction what index funds must sell that evening, out next morning. **Advice: one first look**, plan below. The head closed shares thrown out of an index twice (`ev04`, `LT42`, round 4): those held for a year or more, after the exit. Whether one night is a different thing is his decision.
2. [`ef_close_limit`](../../../ideas/ef_close_limit.yaml): the idea as ordered. **Advice: reject**, two of three stops met.
3. [`ef_close_late_fall`](../../../ideas/ef_close_late_fall.yaml): the late fall itself. **Advice: reject**: about 10 bp by the source against 7 to 9 of cost, about 0.3% a year.

## Plan of one first look at card 1 (draft of 31 December 2026; no figure exists, the skeptic has not seen it)

**Claim.** Shares sold by index funds in the closing auction of their last evening in the list gain more by the next opening auction than like shares the same night.

| | |
|---|---|
| Cases | leavers of S&P 500, Nasdaq-100, S&P 400 and 600, and moves from 400 to 600; evenings February 2017 to December 2021; price from 5 dollars |
| Date | **to be repaired first:** the 400 and 600 evenings are found by auction size, which is known only afterwards. Needed: published lists with effective dates (data request; candidate: the change tables of Wikipedia's index pages, terms to be read). Without them the look is limited to the S&P 500 and Nasdaq-100 |
| Left out, by what was known that evening | shares under a signed takeover or in bankruptcy, renamings, spin-offs. Not by whether they still traded later |
| Trade | market order for the closing auction by 15:50, sale in the next opening auction, dividends and splits of the night booked; 2,500 dollars, ten places, fully paid. More than ten leavers: the largest by usual trade a day |
| Cost | `gap_common.cost_bp`, once and twice |
| Headline | mean by evening of the case less the mean of its comparison shares |
| **Comparison that hurts, 1** | five shares of the same evening, size group and swing third, nearest in the fall from the last close to 16:00, that leave no list |
| **Comparison that hurts, 2** | the same share bought in each of the 20 closing auctions before the announcement or, if unknown, sessions 40 to 21 before |
| Shown only | pushed cases (auction 25 bp or more under the last trade) against the rest; by list; by year; the account's return and largest loss; SPY those nights |

**Goes on only if all hold:** (1) headline at least 16 bp, twice the cost; (2) error by evening gives p under 0.05, one-sided; (3) after cost still above zero without the ten best cases; (4) above zero in 2017 to 2018 and in 2019 to 2021; (5) above comparison 2 as well. Any miss: dropped, no other exit, list or cut-off afterwards. One variant.
**Can it decide?** At the source's 60 bp yes (70 to 94 in 100), at half of it no better than a coin. A miss would exclude about 50 bp, not 20.
**Later judge:** 2022 to 2026, unread for this, by the head's written order. Closing and opening auctions are in the store for Nasdaq-100 names only, the others would need official opens and closes from the daily data. Otherwise some 50 cases a year from now on.
**Seen already:** `P07` B had most of these evenings among its 2,900 cases a year, never apart; the lead has seen the push up to the auction, nothing after it.

## Weak points of this round

- The largest: card 1 grew out of the count, after the ordered idea had failed. Its size comes from one seller's page.
- "Still trading 15 of the next 20 days" and "auction 20 times the usual" look ahead. They were used for counting; the plan replaces them.
- The last trade before 16:00 stands in for the middle of bid and ask. Half a spread is inside every push; against the last minute's mean price 0.5% pushes are 1.6 times as frequent (11.9 against 7.5 in 10,000), which changes no verdict.
- Shares with results that evening were found by release times after the fact. An order at 15:50 would need the announced calendar.
- The cost of 8 bp is a model, not a fill. The opening auction after a leaving may be thin.
- No second person has recomputed the counts. Checked by the lead: Nasdaq names against Databento, three pushed cases against raw bars.

## Feedback of the head (31 December 2026, gate 1)

**Verdict: useful negative, closed at the count.** I read the counts in the output files; the table of the page agrees with them.

- **What decides:** 113 of 21,310 fills at 1% are pushes of the auction. My chain had a hole: an order placed at 15:50 is filled by the last ten minutes far more often than by the auction. I had named the danger and not its size; an hour of counting did that.
- **`ef_close_leavers`: no.** One night is another question than a year, so it is no repeat. But 1 to 3% a year on 26 evenings, a middle case of zero and one seller's page as the source are not what the owner looks for.
- **Good:** the push was split from the drift before anything else; false prints were hunted with four checks; the card that grew out of the count is labelled as such.
- **Weak:** nobody recomputed the counts. For a stop with a factor of 200 I accept that.
- **Where next:** nothing on the closing auction without imbalance messages. The department rests.
