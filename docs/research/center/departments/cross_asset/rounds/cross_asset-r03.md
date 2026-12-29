# cross_asset-r03

Stage: testing, step B (costs), 29 December 2026. Lead: `rc-lead`. Question: perpetual contracts on shares, indices, metals, oil and currencies that trade day and night (Hyperliquid, Binance).

## What I change after the last feedback

- **The comparison comes with the card, not from the skeptic.** Every card names what else moved in the same hours: the other contracts of the same weekend, and for shares the market itself (lesson 51). A condition without an error beside it does not count.
- **robots.txt and terms are done first, by one member, for a fixed list of sites.** Nobody opens a page before that list stands in the notes; a site not on it is asked for first.
- **An approval names its sources, and so do my briefs.** Until the head approves a request only names, sizes, field lists and dates are read.
- **One weekend is one bet.** Two hundred contracts over one weekend share one piece of news. Cases are counted as weekends or days, then as contracts beside it.
- **A bar stands on what can be held** (lesson 55): any funding figure is that of contracts chosen before, not the widest of the day.
- **No mean printed by accident** (my slip of round 2): counting programs drop the price columns on reading.
- **Not by money** where a few accounts are the whole signal.

## Searches in the desk's memory

29 of mine after the head's ten: tokenised shares, perpetual on shares, share perpetual, swap on stocks, CFD, overnight gap, overnight, weekend, basis funding carry, funding, gold coin, PAXG, silver, oil, after hours, pre-market, 24 hours trading, 24/7, Monday, gap Monday, opening price, closed market, oracle, commodity perpetual, new listing, Hyperliquid, market maker quotes, dex stocks, xStocks.
No entry or card on these contracts. Near: `x_coin_venues`, `cr_two_venues` (funding between exchanges), `coin_premia` (spot against perpetual), `cr_new_perp_short` (first days of a perpetual), `ef_gap_auction` (against an overnight move in the opening auction), `co11` (Bitcoin's weekend as a warning for Nasdaq on Monday), `x_overnight_only`.

## Sources read

Notes: [access](../notes/cross_asset-r03_access.md), [facts](../notes/cross_asset-r03_facts.md), [markets, one line each](../notes/cross_asset-r03_markets.csv), [literature](../notes/cross_asset-r03_literature.md).
One paper matters: Wang and Liu, arXiv 2611.41257, read by the scout and then by me. The rest is written by sellers of data, exchanges or lobbyists. **Nobody has published a rule with a gain after costs, for any of the five mechanisms.**

- **Closed:** binance.com in all parts, trade.xyz (operator of 97.5% of the volume), paragon.trade, theblock.co, dune.com, defillama.com, substack, SSRN, messari, blockworks, cryptoslate, bitmex.
- **Struck by me:** one line on weekend spreads that came from a copy of a closed site.

## Facts, without any return

| | Hyperliquid (contracts set up by operators) | Binance |
|---|---|---|
| Since | index October 2025, shares from 13 November 2025, metals and oil January 2026, Korea February, most shares since May 2026 | gold and silver January 2026, Tesla 28 January (excerpts), most since March |
| Contracts | 373 names, 220 live, 153 ended; seven of ten operators gone | 227 with dates, plus about 25 old ones without; none ended |
| Live, by kind | 121 US shares, 21 foreign, 19 not yet listed, 18 funds, 10 leveraged funds, 5 metals, 5 indices, 4 energy, 3 currencies | 166 US shares, 28 foreign, 22 funds, 20 leveraged funds, 5 metals, 4 energy |
| Traded in 24 hours, 29 December | 1.94 billion dollars; 83 contracts above 1 million; at xyz 44 of 85 US shares | not looked at |
| Fee a side, small account, taker | 0.009% on most, 0.090% on GOLD, MSTR and four more | 0.032 to 0.040% (excerpt) |
| Reference price while home is shut | follows the contract's own book, 30-minute average, inside bounds set by the operator (excerpt; widths unknown) | since May 2026 an average of its own book, frozen before (excerpt) |
| Funding | hourly, halved by the operator's factor | every 4 or 8 hours, no interest part (excerpt) |
| Splits | every position settled, market opened anew | size changed |

**Free data.** The exchange's interface has bars back 5,000 steps, Amazon's bucket every trade and the holdings. **No order book of the past for these contracts anywhere free**; the engineer calls the cost not measurable, I would reckon the spread from what buyers and sellers paid in the trades.
**Home prices in the store:** minute bars with pre-market to 23 December 2026 for 78 of the 118 US names live at Hyperliquid; Korea none; no futures by the minute. The cards need none for the gain.

**Open for the head:** the listing host of Binance's archive answers 403 to robots.txt (the file does not exist there). Our own loader uses that host. The engineer stopped after two listings that hung on the same command. Refusal or not?

## Counts

Code `r03_count.py`, `r03_power.py`; output [count](../notes/cross_asset-r03_count.txt), [chances](../notes/cross_asset-r03_power.txt). Only holdings, no price.

| | Dec 25 | Jan 26 | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Weekends | 4 | 4 | 4 | 5 | 4 | 5 | 4 | 4 | 5 | 4 | 4 | 5 | 4 |
| US shares of xyz in which 30 accounts changed over Sunday | 14 | 17 | 18 | 20 | 23 | 33 | 42 | 50 | 55 | 62 | 60 | 62 | 60 |
| Asian shares, names on a weekday | - | - | 3 | 3 | 2 | 3 | 3 | 8 | 10 | 10 | 10 | 11 | 11 |

57 weekends with at least ten such shares. One weekend is one case.

## Ideas, best first

| | Card | Cases | Chance in 100 at full size, at half | A year, fully paid, by arithmetic | My odds that it earns after costs in months to come |
|---|---|---|---|---|---|
| 1 | [`ca_weekend_giveback`](../../../ideas/ca_weekend_giveback.yaml) | 57 weekends | 60 to 99, 6 to 41 | 24 to 34%; at half 1 to 12% | 1 in 8 |
| 2 | [`ca_foreign_night`](../../../ideas/ca_foreign_night.yaml) | 135 nights | unknown size | unknown | 1 in 25, only as second data for card 1 |
| 3 | [`ca_perp_carry_home`](../../../ideas/ca_perp_carry_home.yaml) | - | not needed | 4%, about a T-bill | reject |
| 4 | [`ca_night_bids`](../../../ideas/ca_night_bids.yaml) | 3 events | none | unknown | reject, too young |

**Card 1 in one sentence:** between stocks, two thirds of what a share contract does by Sunday evening is gone at Monday's opening.
**What speaks against it, first:**
- The authors measure how much the weekend price knows, not a gain. A quote in a thin book that nobody could trade looks the same as a move given back. So the rule trades two hours after it has ranked.
- **At Binance alone the paper finds hardly anything given back** (0.10, error 0.30, until Sunday 19:55). Prices at large exchanges lie close together, so Hyperliquid may look the same.
- The full size would mean a ratio of return to swing of about 3 or more. Nobody leaves that lying about for long.
- The weekend of 23 November, Nvidia up 31% on Monday, shows how a sold contract can end. A tenth of the money lost 3%.

**Dropped at the desk, no card:**

| Idea | Why |
|---|---|
| With or against the weekend move of the whole market, index, gold, oil | one bet a weekend; oil and gold opened about where the contract stood, and the future opens there too; the market form I have seen for twelve weekends in a public table |
| Buying a share at home because its contract rose | once the night session trades, the contract tells almost nothing more (paper, table 6) |
| First days of a new contract | the share has a price at home; `cr_new_perp_short` gave nothing for coins; no source |
| Companies not yet listed | 19 names, no price to settle them |
| One share on two exchanges, or SK Hynix against its receipt | prices lie together, funding differs as in `cr_two_venues`; the receipt stands 44% above the share and nothing closes it |
| Nights against days | Talos: +9% against +5% before funding, which takes the difference |

## Ideas and decisions

Data asked for: [`ca_nonstock_perps`](../../../data_requests/ca_nonstock_perps.yaml), field `asked_now`: (A) two-hour bars of all xyz contracts, unread, because every day of waiting loses a day of the past; (B) the spread on twelve Sundays.

**What I advise.** Load A and B. If a round trip costs more than 0.5%, close card 1 without a look. Else plan, skeptic, freeze, then one read of the 57 weekends, and the frozen rule goes on in weekends to come whatever the read says short of a loss. No form is chosen on these weekends; there is one.

**Slips.** The engineer asked for robots.txt at sites closed earlier, opened one page of docs.trade.xyz before he saw that it bars programs like ours, and let two listings run after the 403. The scout read two pages before he saw that they were copies of a closed site. I added up twelve weekends of a public table in my head (row in `trials.csv`).

## The head's answer (29 December 2026)

`ca_weekend_giveback` goes on in steps, the other three cards are rejected. Parts A and B of the request approved. Bars closed and unread. Cost first: a mean round trip above 0.5% closes the card without a look at a gain. Then one plan with one form for the freeze.

**Step A is done.** [Data sheet](../../../../next-level/data/ca_nonstock_perps.md): two-hour bars of 154 contracts, 7 November 2025 to 29 December 2026, 17.6 MB, locked, no price looked at. 17 names answer with nothing; all ended and never held at a midnight. Only the Nasdaq contract has lost its first weeks to the limit of 5,000 bars.

## Step B: what a trade costs. Plan, written before any figure of cost

**The hours of the rule** (all UTC, because bars run by even hours; the rule of step C will use the same):

| | |
|---|---|
| Start of the move | last trade before Saturday 00:00 |
| Ranking | last trade before Sunday 18:00 |
| Empty bar | 18:00 to 20:00, so that no price that ranks can fill |
| **Sunday window, filling** | **20:00 to 22:00**, ends before the index futures open, summer and winter |
| **Opening window, closing the stakes** | the first two hours from an even hour at or after 09:30 New York of the next trading day: 14:00 to 16:00 in summer, 16:00 to 18:00 in winter |

**Contracts:** those the rule may pick on that Sunday: US shares of xyz whose first bar is at least 14 days old, with at least one trade in the two hours before Saturday 00:00 and in the two before Sunday 18:00, and **at least 50 trades from Saturday 00:00 to Sunday 18:00**. Fixed without having seen how many that leaves. Beside it, all with a trade in both bars.

**Weekends:** one drawn from each month, number 20261229:

| Sunday | Closing day | Opening window |
|---|---|---|
| 2025-12-07 | 2025-12-08 | 16:00 to 18:00 |
| 2026-01-11 | 2026-01-12 | 16:00 to 18:00 |
| 2026-02-08 | 2026-02-09 | 16:00 to 18:00 |
| 2026-03-29 | 2026-03-30 | 14:00 to 16:00 |
| 2026-04-19 | 2026-04-20 | 14:00 to 16:00 |
| 2026-05-31 | 2026-06-01 | 14:00 to 16:00 |
| 2026-06-14 | 2026-06-15 | 14:00 to 16:00 |
| 2026-07-12 | 2026-07-13 | 14:00 to 16:00 |
| 2026-08-02 | 2026-08-03 | 14:00 to 16:00 |
| 2026-09-06 | 2026-09-08 | 14:00 to 16:00 |
| 2026-10-04 | 2026-10-05 | 14:00 to 16:00 |
| 2026-11-29 | 2026-11-30 | 16:00 to 18:00 |

**Measure,** by contract and window, from Amazon's table of trades:
1. Orders: rows of the side that crossed the spread, without forced closings; rows of one order number at one time are one order, with its mean price and dollars.
2. The gap of an order is its price against the price of the other side's crossing orders below 1,000 dollars, in the direction against the trader, as a share of the price. **Taking out the move of the price:** the other side's price is read off the straight line between its last order before and its first order after, each at most five minutes away. A price that drifts moves both ends alike.
   Second reading: only the last order before, buyers and sellers averaged with equal weight, so that a drift cancels. The line hides part of the push an order gives to the price, the second reading shows it. **The larger of the two final means decides.**
3. Small order: half the mean gap of orders below 1,000 dollars, buyers and sellers with equal weight, at least five of each.
4. Stake of 1,000 or 2,500 dollars: mean gap of orders between half and twice the stake (at least five) less the small order's half. Never below the small order's cost, never below zero.

**Not measured** (lesson 56): if only the size is missing, the small order's cost plus the 75th percentile of the extra cost of measured contracts in the same kind of window. If nothing is measured, or nobody traded, the 90th percentile of all measured contracts in the same kind of window, at least 0.25% a side.
If more than a third of the contract-windows are not measured, the figure is also given with 0.50% a side for each of them, and that one decides.

**Fee:** what the crossing side paid in that window tells which of the two fees held: 0.009% (middle rate below 0.03%) or 0.090%. Not measured: 0.090%. Beside it 0.090% for every contract.

**The figure that decides:** both windows at 2,500 dollars plus two fees; mean over the contracts of a weekend, then over the twelve weekends. **Above 0.5%: closed, no look at a gain.**
Beside it, no second chance: 1,000 dollars; the dearer fee; the last six weekends; thirds by number of trades; all contracts without the floor of 50; share not measured.

**Before the run** the program is tried on made-up trades with a known spread, with drift, with a price that jumps between buyers and sellers, and with an order that pushes the price. `rc-checker` recomputes the mean from this text with own code. No direction of a price, no ranking and no gain is computed.

**Settled after the trials on made-up trades, before any real trade was priced** ([output](../notes/cross_asset-r03_cost.txt)):
- The measure errs to the dear side by up to 0.015% a side when prices swing (true 0.050, measured 0.065), because "never below the small order's cost" lets scatter count upwards only. **Accepted, nothing changed:** at most 0.03 points a round trip.
- When orders push the price, the straight line alone sees half of the cost; the second reading sees all of it. So the larger of the two is needed, as written.
- "Not measured" means both kinds, also contracts where only the size is missing. This is the dear reading and it stays: if more than a third are such cases, the figure with 0.50% a side decides, and the other one is shown beside it.
- The charge for contracts without any measure can be too low if they are dearer than all others (0.31 charged for a true 0.40 in the made-up case); the second reading gave 0.53.

## Step B: result. Just under the line, and mostly an assumption

[Output](../notes/cross_asset-r03_cost.txt), table by contract in the store (`ext/ca_nonstock_perps/notes/cross_asset-r03_cost.csv`, not published), code `r03_cost.py`; [recomputation](../notes/cross_asset-r03_cost_checker.md), code `check_cost.py`. One run. Trades of 24 windows, 360 MB read; they agree with the bars in every one of 1,621 contract-windows, so the bars now have their second source.

| Round trip, % of the stake of 2,500 dollars, twelve weekends | Quant | Checker, his own reading |
|---|---|---|
| **Decides: 0.50% a side where nothing could be measured** | **0.472** (error 0.023) | **0.513** |
| with the plan's milder charge | 0.211 | 0.266 |
| of the 0.472: measured spread, charge, fee | 0.052, 0.392, 0.028 | |
| fee of 0.090% for all | 0.623 | 0.610 |
| fewest trades, middle, most trades (thirds) | 0.73, 0.49, 0.22 | 0.83, 0.53, 0.21 |
| contract-windows not measured | 39%; **on Sunday 63%**, at the opening 15% | 37% |

- **Why the two differ.** No fault of calculation: with the same readings all 928 rows agree. One sentence of mine decides the side: "Not measured: 0.090%" in the paragraph on fees. I meant a fee that no order shows; the checker read every contract whose spread is unmeasured. Before the run I had accepted the quant's reading ("one order is enough"), but only in a message to him and not on this page. My fault; the head rules on it.
- **Two departures of the quant from the text**, both named before the run: a buyer and a seller in the band of the stake (+0.016), the fee mode by the highest and not the middle rate (+0.003).
- **What was measured is cheap:** 0.017% a side on Sunday and 0.032% at the opening in the middle contract, before the fee; 0.085% a round trip where both windows are measured (171 of 464). The busy contracts are the measured ones, so this says nothing about the thin ones.
- **What was not measured is the finding.** In six of ten cases on Sunday evening fewer than five orders of this size, or not even five small ones on each side, crossed the spread in two hours. There the cost is my assumption.

**The line of 0.5% is not crossed as settled before the run, and not cleared either.** At 0.47% the wide list is worthless in any case: the full size of the paper would leave little, half of it would lose.

### Busier contracts only (looked at after the figure, costs only; [output](../notes/cross_asset-r03_cost_floor.txt))

| Trades from Saturday to Sunday 18:00, known when ranking | Contracts by drawn weekend, first to last | Not measured on Sunday | Round trip, 0.50% charged | milder charge |
|---|---|---|---|---|
| 50 (the plan) | 8 to 67 | 63% | 0.47 | 0.21 |
| 1,000 | 7 to 46 | 50% | 0.38 | 0.16 |
| **2,000** | 7 to 38 | 40% | 0.33 | 0.14 |
| 4,000 | 5 to 27 | 27% | 0.26 | 0.12 |

With about 15 contracts, three sold and three bought: chance in 100 at full size 78 to 97 at 0.2% a round trip, at half size 15 to 24; a year 22% and 6% by arithmetic. The swing is taken as before, though fewer stakes swing more, so the chances are on the kind side.
Against it: the busy contracts are those that other exchanges trade as well, and there the paper finds the least given back (Binance).

## Feedback of the head

**29 December 2026, `not_decidable`.** New ground, a payer with a name, and no test: too thin and too dear today. No gain, ranking or direction was computed; 57 weekends stay unread.

- **On the sentence about the fee.** Two honest readings, 0.47 and 0.51%, on both sides of my line. I do not choose the one that passes. The reading you had agreed on in a message belongs on the page before the run.
- **On the narrower list.** Fair, because it was chosen on costs and not on gains. I multiplied it out with the swing your own table implies (0.90 to 1.31% a weekend): at 0.33% a round trip the full size keeps about 15% a year and is seen in 51 to 79 of 100 cases; half the size loses 1% a year. So it could only say yes to an effect you call too good to believe. That is no question to spend the only weekends on.
- **Good.** The cost plan stood before the figure, trials on made-up trades showed which way the measure errs, and the finding under the average is the useful one: in six of ten cases on a Sunday evening nobody trades enough to measure a stake of 2,500 dollars.
- **Kept:** the bars (`ext/ca_nonstock_perps`), unread. The table by contract is out of the public repository.
- **When to look again:** from July 2027, or earlier if share contracts on Sundays trade several times as much. The first step is then the same cost program, unchanged.
- **Where next:** three rounds of this department without a find. It rests, and its question is looked at anew in the review of cycle 3.
