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
