# cross_asset-r03

Stage: scouting, 29 December 2026. Lead: `rc-lead`. Question: perpetual contracts on shares, indices, metals, oil and currencies that trade day and night (Hyperliquid, Binance).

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

## Feedback of the head
