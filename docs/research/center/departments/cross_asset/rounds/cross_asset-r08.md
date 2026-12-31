# cross_asset-r08

Started 31 December 2026, 19:09 UTC. Lead: `rc-lead`. Stage: `scouting`. Question of the head: in which events does a written rule make somebody trade, pay, stop or be counted at a known second, often enough and by enough against our cost, and which of them has this desk never asked about?

## What I change after the last feedback

- **The arithmetic that ends an idea comes first.** Round 7 was sent to ask for a proof hardly any rule can give. Here every row meets one written line before anything is read in depth.
- **Somebody else can recount.** Every count names its file, filter and years in the script, so that a stranger gets the same figure.
- **A payment that everybody sees is not a gain** (`crypto-r09`: 86% given back). So the question put to each row is not only "how much is paid", but "who knows the hour, and who could stand against it".

## The line, written before it was put to any row

A row passes only with all six:

1. **Cases:** at least 200 a year in the years we may trade in, dead payers not counted.
2. **Size:** the payment or push is at least five times the round trip in that market. Costs: futures and large funds 1 to 2 bp; large US shares in the auctions 7; companies of the S&P 400 and 600 about 25 (half spreads of 5 to 10 bp a side and the fill); smaller US shares 50 to 200; coin perpetuals 15.
   A size counts if it is written in a contract, measured in a source, or follows from amounts we can count and a stated rule for the push of an order. A row whose size nobody knows and nobody can bound is "unknown" and does not pass; it is named.
3. **Time:** the position lasts minutes to a few days.
4. **Known before:** the moment is known when the order is sent, by a rule or by data public then.
5. **Data:** in the store, or open without account, key or closed site.
6. **Not walked:** no entry or card asked the same. Dividends, index changes, expiries, unlocks, listings, delistings, month ends are walked by the order of the head, trading pauses belong to `events_flow-r08`.

## The list

[Note with all rows](../notes/cross_asset-r08_list.md).

## Counts: definitions (written before the run, 31 December 2026)

No mean of a signed price move is computed or printed anywhere. Shares: companies of `ext/sharadar`, price from USD 5, mean of USD 5 million a day over the 20 sessions that end two sessions before the event. Prices and volume only to 31 December 2021; from 2022 filings are counted, no price file is read.

**Sell-to-cover** (`r08_vest.py`).
- *Sale for tax:* a Form 4 row, code S, no derivative, whose footnote says "sell to cover", or names both tax or withholding and vesting or restricted units. One case = company and date of sale, by the filer's number (CIK). *Shares kept by the company* (the group that hurts): code F, same company-days, companies without a sale for tax in the 400 days before or after.
- *Known before:* a date is expected if the same company had a sale for tax on the same day of the month three or twelve months earlier, filed before; moved to the next session. Hit = a sale for tax by that company from that session to two sessions later. Hits after the end of 2021 are not needed, because the years stop there.
- *Is anything really sold?* Shares traded on days -1 to +3 against the mean of days -20 to -6, median over cases; the same for the group that keeps shares. This is volume, no price move. Days with results are not taken out here; the store has no full calendar.
- *Scatter:* return from the close before to the close of the day, and to two sessions later, less the mean of all shares that pass the filter; every day gets one random sign (number 20261231). Error of a mean with whole days as units.

**Ban on short sales** (`r08_ban.py`). Trigger = low of the day at least 10% under yesterday's close, both on the same split basis. Near miss = low between 9 and 10% under. By year; S&P 1500 apart. For companies with minute bars, 2017 to 2021: the minute of the trigger (9:30 to 16:00), scatter from the open of the second minute after it to the close, and to the next close, signs scrambled by day.

**Others, days and names only** (`r08_others.py`): listings (first price, no blank cheques, no spin-offs, no move from another market where the store says so), pay days, reverse splits, closed funds, contracts that change to hourly payment.

*Added after the first count of volume (only about 5% of a day's trade is added on a sale day):* does the extra volume come back at the same companies? Extra = trade of the day over the mean of the day before and the second day after. Expected days are cut into fifths by the extra on the day that made them expected (known before), 2016 to 2021, and the extra on the expected day is shown by fifth, with the number of cases. Further look, volume only (`r08_vest2.py`).

*Exact words for the others (before their run):* **pay day** = `payable_date` of a cash dividend in the feed, ex-day before it, common shares by the filter above; yield = this dividend over the price of the day before; "high" = top fifth of its quarter; scatter from the close before to the close of the pay day, less the mean of all shares, by day, 2019-10 to 2021. **Listing** = first price of a common share, no blank cheque, no spin-off or move in the action list within five days, passes the filter 20 sessions later. **Hourly switch** = a contract whose payments were four or eight hours apart and are one hour apart from this stamp on; days and contracts by year, funding rows only.

*Added after the counts:* (a) what is paid after a switch to hourly payment: sum of the rates of the next 8 and 24 hours, funding rows only; (b) extra volume on a tax-sale day by size of the company; (c) losses with scrambled signs for the ban and the pay day, five places of a fifth, fully paid. Script `r08_bill.py`.

**Pay day, second count** (`r08_pay.py`, written before its run). *A correction of my line, said openly:* its 25 bp for middle-sized companies is an order sent into the session. A position from one closing auction to the next costs less by the desk's own rule (`momentum-r08`, `ef_gap_auction`): the larger of 7 bp and 1 + 50 x root(place in per cent of the usual day). That is what a pay-day position would pay; I saw the source's sizes before I noticed this.
- *Group:* top fifth of the quarter by yield of this dividend. The cut uses the whole quarter; a rule would use the quarter before. *Peers:* shares in the top fifth of the same quarter that do not pay within three sessions.
- *Is anybody buying?* Shares traded on days -3 to +4 over the mean of days -20 to -6, divided by the median of the same figure for the peers of that day. Volume only. Companies above and below USD 50 million a day apart.
- *Scatter* against the mean of the peers, signs scrambled by day, October 2019 to 2021 and from July 2020. *Account:* at most five (and ten) a day, highest yield first, a fifth (a tenth) each, fully paid; largest loss from 2,000 draws of signs with a given net gain on every case.

## Sources read

[Scout's note](../notes/cross_asset-r08_sources.md): one scout, about 42 searches and pages. Most papers read in part, no size after costs, almost none after 2015. New refusal: `eatonvance.com`.

## What the line leaves

82 rows (69 of mine, 13 of the scout). **One passes, and only if a question to the head is answered with yes.**

| Reason to fall (the first one) | Rows | Examples |
|---|---|---|
| walked, or left to another team | 21 | funding, lock-ups, funds before the close, fixes, rolls, unlocks, pauses |
| no data we may read | 24 | notices of coin exchanges, record dates, buy-in lists, India, Korea, Japan, option holdings |
| size too small, or known to nobody | 19 | ban on short sales, sales for tax, weekend loan fee, currency roll on Wednesday, reverse splits |
| fewer than 200 cases a year | 17 | quiet period, switch to hourly funding, token swaps, halving, notes called |
| **passes** | **1** | **pay day of dividends** |

47 rows were never asked here. What the rules have in common: **where the hour and the amount are both public the price reckons with it, where the amount is not public it turns out small.**

**The question to the head.** The direction calls dividends walked. That is true for the ex-day and the month. The PAY day of the single share was never asked: `ev60` and `idea_w4_14` were days of the whole market and lacked data. On the ex-day a holder is paid; on the pay day nobody gets anything for holding, and plans must buy. I name it and ask; I have not treated the row as open by myself.

## The best three

| | Pay day | Ban on short sales | Sales for tax |
|---|---|---|---|
| Cases a year | 666 a year (840 in 2021), 172 days a year | 1,800 to 4,500 | 1,157 to 2,322 expected |
| Size in the source | 58 bp (1996 to 2009) | 35 bp to 66 (2011 to 2013) | none; my arithmetic 3 to 17 |
| Cost, there and back | 7.5 (auctions) | about 20 (assumed) | 8 and the loan fee |
| Size over cost | 7.7; at half size 3.9 | 1.8 to 3.3 | 0.4 to 2 |
| Error of the mean, cases equal | 7.7 bp | 14 | 4.3 |
| Seen after cost: full size; half | 100; 87 (days equal 58) of 100 | 28; 3 | 67; 6 |
| Money a year: full; half | 28%; 12% (ten places) | 25%; -4% (five) | 17%; 1% (five) |
| Largest loss, middle; one in ten | 13 to 15%; 24 to 28% | above 50% | 30 to 50%; 49 to 86% |

*Losses:* moves of the open years, signs scrambled by day, the net gain put on every case, stakes not growing. Real falls come together, so the true loss is larger. *Money* is the size times the cases, not a result of anything.

**Why the price may not reckon with it.**
- **Pay day.** The day is public, so why does nobody stand there? The source's answer: the push is a few tenths of a per cent in shares that are dear to trade, and it grew while reinvestment spread. A fund cannot place much in a share that trades USD 27 million a day; a private account can.
  What speaks against: `crypto-r09` (a payment known 15 minutes ahead was given back to 86%) and the years since the paper. Whether buyers still come we have measured: yes, about 6% more trade that day. Whether they still move the price we have not looked at.
- **Ban on short sales.** The rule takes one kind of seller away, it does not bring a buyer. Professionals wait at a higher price with the same shares, so 8% less short volume is all that is seen. In our own store shares down a tenth on results went on falling with the ban on.
- **Sales for tax.** Amount and hour are nowhere in a calendar; they stand in footnotes. That is the best reason of the three. But the sales are 5% of a day's trade and only a third of the expected days are right.

**The comparison that hurts.**
- Pay day: like shares of the same day that do not pay; the same shares ten sessions earlier and later; the first and the fifteenth of the month against other days, because pay days crowd there.
- Ban: shares that stopped at 9 to 10%, at the same hour. Tax sales: companies that keep the shares themselves.

**Nearest miss: the switch of a perpetual to hourly payment.** Shorts then pay 2.6 to 3.2% in the first eight hours (middle case), 17 to 21 times our cost. It falls by the count (168 in 2026, 79 in 2025), lies in closed years only, and is the payment question again, where the fall matched the payment. No card.

## Ideas and decisions

| Card | Lead's advice |
|---|---|
| [`ca_pay_day`](../../../ideas/ca_pay_day.yaml) | **one look on October 2019 to 2021, if the head lets the pay day count as unasked.** Decidable, cheap, no short sale, no closed year. My odds that at least 15 bp after cost are left: 1 in 6 |
| [`ca_short_ban`](../../../ideas/ca_short_ban.yaml) | reject at the count: the cost takes more than half of the published size |
| [`ca_tax_sales`](../../../ideas/ca_tax_sales.yaml) | reject at the count: the flow is real and too small. Card kept so that nobody counts it again |

**If the head says yes, what the plan must settle first:** special dividends marked and shown apart; the yield cut taken from the quarter before; a pay day taken from the feed only if the ex-day lies before it (a stand-in for "announced"); cost by the desk's rule and twice; one form; drop lines before the skeptic sees it. 2022 to 2026 hold about four times the cases and stay closed.

## Weak points of this round

1. **I corrected the cost of my own line after I had seen the sizes** (25 bp in the session, 7.5 between auctions). The auction figure is the desk's older rule, but without it the pay day would score 2.3 and fail. The rule itself is an estimate; real fills in closing auctions of shares with USD 5 to 30 million a day were never measured here.
2. The 58 bp belong to shares with a plan. We do not know who has one; our group is thinner, so half of the size is the fair starting point and a quarter is possible (27 of 100 after cost).
3. The two smaller sizes are weak: the push of the tax sales is arithmetic, the cost of the ban is assumed.
4. Many counts of cases outside the store are guesses and marked so. A row that falls by "size known to nobody" is not shown to be empty.
5. Nobody else recounted. The volume on pay days was checked with a second vendor (4% instead of 6%).
6. The scatter with scrambled signs holds the unseen mean, so it is slightly too wide.
7. The account assumes that all places can be filled on the days with cases; early 2020 is in it.

## What the next round should do

1. If yes: plan of one page, skeptic, one look, checker. An evening.
2. If no: close; the list is the result. Do not take rows with "no data" up again without a source for the notices of the coin exchanges.

## Word of the head, gate 1 (31 December 2026, 20:35, no signed move seen)

**The list is what I wanted: 82 rules, 47 never asked, one passes.** It closes the ground for a while: whoever thinks of a rule-bound event looks here first.

**`ca_pay_day` is unasked and gets one look** on October 2019 to 2021. My sentence "dividends are walked" meant the ex-day and the month. What speaks for it is measured by us: 6% more trade on that day, 4% with a second vendor. What speaks against it: the size is from before 2010, and the paper is out.

Binding for the plan (one page, before the skeptic):
1. One form, as on the card. Headline after cost, against like shares of the same day that do not pay, **both ways of counting** (cases equal, days equal), errors by day.
2. **It goes on only if all hold:** lead after cost above zero with t of at least 1.645 in both ways; at least 10 bp after cost by cases; above the same shares ten sessions earlier and later by at least half; above zero in 2021 alone (the only full, calm year); not more than half of the gain from ten days.
3. **Early 2020 is shown apart** and cannot carry a pass: without 15 February to 30 April 2020 the first condition has to hold as well.
4. What was given back the day after is shown once (the source says all of it): it tells a push from a drift.
5. Account in money, ten places, fully paid, with the market in it: a year, largest loss, SPY beside it. Cost twice beside it.
6. Special dividends marked and out; yield cut from the quarter before; ex-day before the pay day; closing prices official.
7. Words fixed for pass, miss and between, with the smallest effect the sample could see. 2022 to 2026 stay closed whatever comes out; a pass leads to a frozen plan for them, as with every rule from now on (`momentum-r10` has shown why).

## Plan of the look (31 December 2026, no signed move seen; attacked, then released by the head's commit)

Settings `config/research/ca_pay_day.yaml`, program `pay_day.py`, tests `test_pay_day.py`. The head's seven points hold; this says them exactly.

1. **Case.** A cash dividend of a common US share, one line a company (`primary`), paid from 1 October 2019 to 31 December 2021. Pay day = `payable_date` of `ext/alpaca_daily`; on a day without trade the next session. The ex-day lies before it, and `ext/sharadar` knows a dividend of the share within three days of that ex-day.
   Known when the order is sent: mean dollars of the 20 sessions to two before the pay day at least USD 5 million, price two sessions before at least USD 5. No trade on the day of purchase: no case.
2. **High yield.** Dividend over the price two sessions before the pay day, at or above the 80% point of all regular dividends whose ex-day lay in the quarter before (same filter, price before the ex-day). Above 10% it falls out. At most ten a day, highest yield first: these are the rule's cases.
3. **Orders.** Bought in the closing auction of the session before, sold in the closing auction of the pay day. Return = the table's close to close with dividends and splits. A share that ends on that day is booked by its reason (`sharadar_reason_v1`).
   *Cost of the round trip:* larger of 7 bp and 1 + 50 x root(USD 2,500 in per cent of the usual day). Twice beside it.
4. **Like shares.** Same filter, last regular ex-day at most 100 days ago with a known pay day, yield above the same cut, no pay day within three sessions, no ex-day on the day. Mean of all of them, at least ten. Lead = return less that mean.
5. **Windows beside.** The same share ten sessions earlier and later, less the like shares of those days. A window falls out if the share pays within three sessions of it or goes ex within one, because ten sessions before the pay day often is the ex-day. Each window is held against the pay day of the same cases, before cost.
6. **Error.** Cases equal: whole days as units, about the mean. Days equal: mean of the days' means.
7. **It goes on only if all six hold:** (1) lead after cost with t of at least 1.645, both ways; (2) at least 10 bp after cost, cases equal; (3) the lead on the pay day beats each window beside by at least half of itself; (4) above zero in 2021, both ways; (5) ten best days at most half of the gain; (6) rule 1 without 15 February to 30 April 2020.
8. **Shown, decides nothing:** the three sessions after the pay day, spring 2020 alone, each year, all cases and not only ten a day, month's edge, 14th to 16th and other days, the S&P 1500 cases at the official prints of `ext/alpaca_auctions`, the account of ten places at once and twice the cost beside SPY held.
9. **Words** (split after the skeptic). *Pass:* all six; a frozen plan for 2022 to 2026 comes next, on the head's order. If nothing is left on the days off the month's edge and the 15th, the pass is called an effect of these days. *Miss:* mean after cost at or below zero. *Not told apart from nothing:* above zero, t under 1.645 in one of the two ways. *Between:* t reached, another rule missed. The last three are dropped, each with the largest gain that is not excluded.
10. **Lock.** No price after 31 December 2021 is kept; of January 2022 only the dates of dividends that went ex in 2021. One run, on the released commit.

**What falls out.** Before: 589 dividends since 2019 unknown to the second vendor, 78 with another amount there. Of 11,396 rows with a pay day in the years: 248 are special dividends and never a case, 4 more fall for a special on the same day, 5 for the ex-day, 3,654 for price, dollars, second line or no trade, 1 for a yield above 10%, 1 for the next ex-day on the pay day, **0 for a missing price or an ending**; 5,960 are the other four fifths.
**Left: 1,506, of them 1,273 of the rule on 397 days** (53 in 2019, 536, 684); 774 have a window earlier, 1,231 later; 144 like shares in the middle.

**What the six rules can see** (real cases, signs scrambled by day, 500 worlds a line; no mean of the data shown):

| True gain before cost | 0 | 10 | 17.5 | 25 | 35 | 50 bp |
|---|---|---|---|---|---|---|
| all six pass, of 100 | 0 | 0 | 0 | 2 | 37 | 92 |
| rule 1; rule 5 alone | 0; 0 | 5; 0 | 20; 0 | 49; 2 | 87; 43 | 100; 99 |
| all but rule 5 pass, and the gain is no more bunched than an even one | 0 | 1 | 10 | 27 | 31 | 0 |

Error of the mean 7.5 bp (days equal 9.6): seen 80 times in 100 from about 19 (24) bp after cost.

**One choice for the head, before the release: rule 5.** It measures the size of the gain, not its unevenness: a steady 35 bp puts half of itself into the ten luckiest of 397 days. As it stands a true 25 bp passes 2 times in 100.
My proposal, in the skeptic's words: with rule 5 alone missed, the look still counts as passed if the part of the ten best days is not above the 95% point of 500 worlds in which the measured mean came evenly on every case. A true 25 bp then passes 29 times in 100, 35 bp 68, no gain at all 0, a gain that just pays the cost about 1.
In the program: `even_gain_exception` in the settings. **It stands at `false`, the head's own words.** He sets it to `true` in the commit or leaves it; afterwards it does not move.

## The skeptic on the plan

[His note](../notes/cross_asset-r08_skeptic_plan.md): "freeze after four small mends". No look-ahead, no wrong session found. All four are taken:
1. *Rule 5 alone was an open door* ("the head decides" after the figure). Closed, see above.
2. *"A lead was seen" came out in 20 of 100 worlds without any gain.* Now "not told apart from nothing".
3. *Stock dividends stand in the feed as cash* (TR, CBSH, GLPI; eight cases). Amounts are now held against the second vendor, later splits undone: over 3% off falls out. For this the dates and factors of splits after 2021 are read, no price.
4. *The tests missed 13 of his 19 planted faults.* Eleven tests added, 27 in all. The cases are now stored after everything that can fail.

**To be said beside the result**
- *Fill:* 779 cases had both official closing prints, no gap over 0.5 bp to our table; USD 2,500 is at most 1.8% of such an auction. The other 501, the thinner names, are unchecked.
- *Before April 2020* the feed knows 12 to 40% of the pay days, and half of those cases are property trusts. "2019 alone" says nothing.
- *Month's edge:* 32% of the pay days lie there and none of their windows beside, so rule 3 cannot take such a drift out (about 1 bp by his estimate). Read the line "other days".
- *Known beforehand:* the feed has no day of announcement; a payment put off after the ex-day would not be seen, most likely in spring 2020.
- *Renamed companies:* 83% of their dividends are lost, because the feed uses the symbol of the day. 2022 to 2026 would need symbols by date.

**Slips, both without a figure seen.** The skeptic's scripts kept the case table with signed moves in scratch for some minutes; deleted, nothing printed. I ran the whole output once on the real cases with scrambled signs and a planted 40 bp to see that nothing breaks; deleted.

## Word of the head, freeze and run (31 December 2026, 20:50, no signed move seen by anybody)

**Released for one run on the commit that holds this sentence.**

- **`even_gain_exception` is `true`.** Rule 5 was mine and measured the wrong thing; `crypto-r09` had shown it the same evening (ten best days carry half of any steady gain of 10 to 20 bp). The exception comes before any figure, passes no gain at all in 0 of 100, and a pass leads only to a frozen plan for 2022 to 2026, not to a depot. All other rules stay.
- **Even so the look sees only a good part of the size:** a true 25 bp before cost passes 29 times in 100, 35 bp 68. A miss closes this form; it does not say that nothing happens on the day. The largest gain not excluded stands beside it.
- The line "other days" (off the month's edge and the 15th) has to stand in the first paragraph of the result, whatever it says.

## Result of the look (31 December 2026, run once, released commit 04a568f5)

Output [`cross_asset-r08_pay_day.txt`](../notes/cross_asset-r08_pay_day.txt). 1,273 cases, 397 days, October 2019 to 2021. Everything above this line stands as it was frozen.

**MISS, all six rules. On the pay day high-yield shares gained 7.4 bp more than like shares; the trade costs 7.8. After cost -0.4 bp a case (5 to 95%: -12.8 to 12.1), with days equal -0.3 (to 15).**
**On the other days, off the month's edge and the 15th, nothing either: +3.9 bp, error 11.2.**

| bp a case, error in brackets | Cases equal | Days equal |
|---|---|---|
| lead before cost | 7.4 (7.6), t 0.98 | 7.6 (9.6), t 0.79 |
| **lead after cost** | **-0.4 (7.6), t -0.05** | **-0.3 (9.6), t -0.03** |
| after twice the cost | -8.2 | -8.2 |
| after cost without 15 February to 30 April 2020 | -0.4 (7.1) | -0.2 (9.3) |
| 2019 (53 cases); 2020; 2021 | -19.1; 6.7; -4.5 | -19.3; 20.6; -16.6 |
| ten sessions earlier; later, before cost | 15.1; 3.0 | |
| session 1; 2; 3 after the pay day, before cost | 15.0 (8.3); -2.2; -2.0 | 17.1 (9.6); -15.8; -10.0 |

| Rule | |
|---|---|
| 1. t of 1.645 after cost, both ways | missed (-0.05; -0.03) |
| 2. 10 bp after cost | missed (-0.4) |
| 3. half better than the windows beside | missed (earlier window 15.1 against 11.3; error of the difference 19.4) |
| 4. above zero in 2021 | missed |
| 5. not from ten days, or no more bunched than an even gain | missed: no gain to share out ("inf" and "nan" in the output mean this) |
| 6. rule 1 without spring 2020 | missed |

**Money on USD 25,000,** ten places of 2,500, fully paid, the market in it: 1.6% a year, about USD 400, largest loss 23.2%; at twice the cost -2.8%. SPY held: 25.3% a year, largest loss 33.7%. The account is no evidence for or against the idea: only about a fifth of its places are filled.

**Not excluded:** up to 12 bp after cost (15 with days equal), about 20 before. Out for this group are the old 58 bp of high yielders, the 31 of all plan shares and half of the 58. A quarter of it is not. A true 25 bp before cost would have passed 29 times in 100, so the miss alone says less than this range.

## The skeptic on the result

[His note](../notes/cross_asset-r08_skeptic_result.md): **"stands with these limits".** 13 further readings, all after the figures; none may become a rule.
- **Dilution is the main limit.** Nobody here knows which shares have a plan that buys in the market. The old 58 bp are out only if more than about 34 to 40% of our cases have one. The rule could not pick them either, so for the rule nothing changes.
- **The word "miss" hangs on 0.4 bp;** a hair above zero it would have read "not told apart from nothing". Both mean dropped. Do not write "shown to be zero".
- **The session after the pay day** (+15 bp, t 1.8) gets one sentence: in 2021 alone it is 1.6, and one such line in fifteen is expected by chance.
- Noise: 2020 against 2021; the earlier window, of whose 15 bp more than half is one case. Without rule 3 the others still fail.
- **My own sentence was too strong.** "The buyers still come" was never measured, only that these shares trade about 6% more than on the days around the pay day; against like shares of the same day it is 1.3%.
- No reason to open 2022 to 2026.

## The recomputation

[Checker](../notes/cross_asset-r08_checker.md), blind, own code from the page: **agrees.** 1,270 cases on the same 397 days; before cost 7.3, after -0.5 and -0.3 bp, same errors, all six rules missed, account 1.6% and 23.2%. Every case of his is among ours, equal to the last digit.
- *Faults of my program, small:* two dividends of one ex-day are added for the case, but not in the cut and the yield of a like share (3 cases too many); a like share that ends on the day drops out of the mean instead of being booked (17 cases). Together about 0.1 bp.
- *Open in the plan:* whether a window beside has to pass the price and dollar filter on its own day. If it has to, rule 3 is met; the verdict stays a miss through the other five.
- *Not recomputed:* the official auction prints, the table of what the rules can see.

## What the next round should do

1. **Close.** No further day, yield, size or month on these years. The session after the pay day is not a second try.
2. Reopen only with a list of the companies whose plans buy in the market; that is a new question with a new plan, on unread years.
3. The list of 82 rules stays the desk's map of rule-bound events. What could be taken up is the 24 rows without data, if a readable source for the notices of the coin exchanges is ever found.

## Feedback of the head (31 December 2026, result review)

**Verdict: useful negative, closed.** -0.4 bp a case after cost on 1,273 cases, all six rules missed, the blind recomputation the same. The page agrees with `cross_asset-r08_pay_day.txt`.

- **What is out:** the 58 bp of 1996 to 2009, their half and the 31 for our group of shares. More than 12 bp after cost is excluded. For shares whose plans are known to buy in the market nothing is shown.
- **The list stays the better half of the round:** 82 rules, 47 unasked, one large and frequent enough, and that one is empty. Known payments and known orders are reckoned with, today three times over: funding, pay day, and the closing auction.
- **Good:** a gate that was the head's own fault was named before the figure; "miss is not zero" stands on the page. **Weak:** "the buying is still there" was volume and not a buyer.
- **Where next:** the department rests. No line of the list without a new source of dates.
