# Department `events_flow` (short code `ef`)

**Question.** Who has to trade, when, and can a private investor with an order or two a day be on the other side? Company events, forced flows, news and intraday behaviour.

## Ground covered: do not walk it again

- 50 single-stock and calendar events on daily closes, 45 intraday rules on funds, 12 on stocks, news with a timestamp (`news_clock`), trade size and auctions (`pressure`), index changes, insiders,
  13F, fund flows, month ends, Treasury auctions. Areas `events`, `intraday`, `intraday_stocks`, `news_clock`, `pressure`, `holdings` of the strategy search.
- Lesson: effects sit where a private buyer cannot collect them: on the short side, in the first minute, where nobody quotes, in the smallest names.

## Current direction

**After round 11 (head, 1 January 2027): the department rests.** Dollars bought before the Tokyo fixing on payment days of Japanese firms: found on 2000 to 2014, held on 2015 to 2021, hardly anything left since 2022 (`ef_gotobi_fix`, `_later`, `_now2`). Currency minutes of 2000 to October 2026 lie in the store with the right clock; the next question about them must name what keeps others from taking the gain.

**Round 11 (head, 1 January 2027, afternoon): the days on which a fixing must be large.** Never asked here: `gotobi`, `tokyo fix`, `london fix`, `fx intraday` bring no entry. On record as reading only: `momentum-r06` J7 and M1, the dollar before and after every fix on every day (Krohn, Mueller, Whelan): a ratio near 2 before costs, 0.29 for the yen at half the quoted spread. It was put aside for cost and for want of minute data.

1. **The chain.** Banks in Tokyo set their customers' dollar price of the day at 9:55. Japanese importers pay on days that end in 5 and 0 (gotobi), moved to the working day before when that is a holiday. They must buy dollars at that price, whatever it is; the banks buy ahead of it, and the dollar should rise into 9:55 and give back after. Payer: the importer who accepts the price of 9:55.
2. **What is new:** not every day, only those on which the order must be large. The same gain that cost eats on 250 days may be several times as large on 70. Other calendars of the same kind, each with its own written reason: month end at the 4 pm fix in London, the last working day of the Japanese half year, days after a large move of share markets, oil payers. Name them before any figure; at most three go on.
3. **The cheapest question first:** is the move into 9:55 on gotobi days larger than on other days, and by more than a round trip costs today? Everything else waits for that.
4. **The bill:** hundredths of a per cent a case, cases a year, today's cost for a small account (spread in that minute and fee; say where the figure comes from), money a year on a fully paid account without a loan, largest loss. A rule that is right and brings 2% a year is a part for a mixture, not a find: say so at the gate. **Dead** if the extra on the special days is not at least three times the round trip, or if the difference to other days is under 2 errors on the years to 2014.
5. **Comparisons that hurt:** the days before and after; the same dates for pairs without the yen; the same hours on Japanese holidays; the same rule after the publication of the papers that made it known.
6. **Data.** No currency by the minute is in the store. HistData.com: robots.txt leaves it open, no terms of use found, no account; `ma_index_minutes_2012_2015` was refused only because nothing hung on it. Read its pages again for terms first. If nothing bars it: one-minute bars of USDJPY and at most five other pairs, one connection, 10 seconds between requests, generic name, at most 3 GB. The source names no origin and gives bid prices only: check against `fx_rates` by day, and against Kraken by the hour for the same years. Dukascopy is closed to us.
7. **Years:** to 2014 to find, 2015 to 2021 once to confirm, **2022 to 2026 closed** and not loaded.
8. **First odds: 1 in 3** that the special days differ, **1 in 12** that a small account earns something worth having from it.

**After round 10 (head, 1 January 2027): the department rests.** Coins carried to exchanges do not fall behind in the week after: nothing left on 162 unread weeks (`ef_deposit_rank`, closed for good). Before the transfers are used again: mend `r05_flows.block`, which gives a contract shared by two tickers to the later one only.

**Round 10 (head, 1 January 2027): coins that are carried to the exchange, on the weeks nobody has read.** `ef_deposit_rank` was rejected by a count, drawn by lot into `models-r10` and missed its line by a hair (t 1.65 of 1.71) on 24 drawn weeks; with another rounding of the fifth it had 0.89. So nobody knows. It is long and short in equal parts, needs no direction of the market, and the other 184 weeks of 2021 to 2024 were never read for it.

1. **The rule is frozen as it ran** (`models-r10_sheets.md`, card 2; `r10_coins.py deposits`, commit 05be4d4f): same inputs, same fifths rounded down, same hour of entry, same week, same cost. Nothing is chosen anew. Readings the sheet left open are settled as the program did.
2. **New evidence only:** one reading a week for the weeks outside the 24 drawn blocks and at least seven days away from them. The verdict comes from the new weeks alone; the 24 old ones stand beside it.
3. **What it can show:** a true yearly ratio of 1.0 is seen in 59 of 100 cases, 1.5 in 88, 0.5 in 24.
4. **First odds, before the load: 1 in 8.** It is the best near miss of twelve, its size (1.2% a week) is four times what the round of 30 December thought possible, and wallet labels were written from August 2022 on.
5. **The lines, fixed now:** t of the weekly lead above 1.645 on the new weeks; above the comparison that hurts (the same coins ranked by last week's return alone); above zero at double cost; above zero in the weeks from September 2022 on, when the labels no longer know the future; and above zero with the other rounding of the fifth. One missed: dead, closed for good.
6. **2025 and 2026 stay closed.** Only if all lines hold: a frozen plan for them.
7. **The load:** Amazon's open bucket, the five columns, one connection, no raw file kept; at most 30 GB read in passing, 3 GB kept; stopped by 1 January, 11:30 UTC, whatever is there. The weeks are loaded in an order drawn by lot, so that an early stop leaves a fair sample.

**After round 9 (head, 1 January 2027): the department rests.** A learner read the state of the holders at 0.23 where 0.5 was asked, behind a crude formula (`ef_people_teacher`). It wakes with new data on people, not with a better machine.

**Round 9 (head, 31 December 2026, night): teach the machine people, ask the price later.** From the forum, the psychologist's first method; its first half is done (`forum-2026-12-31/4_psychologist.md`, method 1). New ground: here nothing was ever trained on what holders do, only on returns.

1. **The question.** GMX shows person by person, August 2023 to December 2024, how many buyers of a coin are under water. Two halves of the accounts agree on that state at 0.79 even after the returns of 1, 7 and 28 days are taken out. Can a learner read the *rest* from public Binance series alone, on coins it has not seen?
2. **No return in this round's first step.** The target is the state of the holders, never a later price.
3. **Kill line, the author's, fixed before the fit:** rank correlation between coins, mean of the days, of the learned with the true rest at least **0.5 on whole coins left out** and at least **0.4 in the last five months** (August to December 2024), kept out of the fit. Missing one: dead, and no price is asked.
4. **The comparison that hurts:** the crude formula from price and volume (0.23 to 0.37), and a constant trait of the coin (its own mean over the training months for a seen coin, its age and size for an unseen one). If the learner reads only a trait of the coin, it reads no state.
5. **Only if it passes:** a page for one look on 2021 to 2024, one direction fixed beforehand (sell the coins whose holders are under water longer than the price path explains, buy the opposite), cost as measured, coins that ended included, 2025 and 2026 closed. The head commits it before a return is seen.

**After round 8 (head, 31 December 2026): the department rests.** Five-minute pauses of large US shares after a fall: 101 on 49 days in six years outside spring 2020, too few to judge anything (`ef_halt_reopen`). No return computed.

**Round 8 (head, 31 December 2026): shares the exchange has stopped for five minutes.** The owner wants new ground, no retests (Telegram, 19:25). Searched first: `halt`, `LULD`, `limit up`, `limit down`, `reopening auction`, `circuit breaker`, `trading pause`: nothing on record but book-keeping. The lists of halts at nasdaqtrader.com are closed to us; the halts themselves can be seen in the minute bars of the store.

1. **The chain.** Since 2013 a US share that leaves a band around its price of the last five minutes (5% for index members and large funds, 10% for others, double near the open and the close, wider for cheap shares) is paused for five minutes and opened again by an auction. In front of a pause stand stop orders, forced sales and market makers who step back; the pause gives buyers time to read. A staff paper of the SEC on 2013 to 2016 is said to find that prices mostly return into the band they had left (search summary; sec.gov is closed to programs, so look for others who quote or repeat it).
2. **What a private account could do.** Put an order into the **reopening auction** (no spread is paid), buy after a pause caused by a fall, and leave in the closing auction of the same day or after 30 minutes. Long only: no loan, no interest. The rise side is shown beside it and needs shorts.
3. **The condition that makes it a thought and not a dip rule:** a pause with news (results, filing, takeover) should go on, one without news come back; a pause in one share alone and one on a day on which hundreds are paused (9, 12, 16, 18 March 2020) are different things.
4. **Comparison that hurts, inside the rule from the start:** falls of the same size and speed that did **not** end in a pause (just short of the band). If those come back as much, the pause explains nothing and it is the dip rule that failed here before (`IS12`, `IS06`, `ev03`).
5. **Count first, no return after the reopening:** pauses found in the minute bars of 2016 to 2021 (S&P 1500 and Nasdaq-100, funds apart): a move of band size, then at least five minutes without a trade, then a large print. By year, list, side, time of day, news or not, separate days, how many without March 2020. How sure is the finding: other reasons for a hole (news halt by the company, no trade at all) must be told apart; try it on days that are known publicly.
6. **The bill:** the reopening print as the price (is it in the bars, is it the first trade?), what orders the broker takes during a pause, spread for an exit after 30 minutes, own weight.
7. **Years:** design 2016 to 2021; 2022 to 2026 closed, counted only, no return.

*Gate for a look:* at least 300 pauses after falls on 100 separate days outside February to April 2020, and 60 chances in 100 to see 50 bp a case after costs. *Stop* if one is missing, or if the reopening price cannot be told from the bars. The size to hope for is large (such shares have moved 5 to 10%), the number is the doubt.

**After round 7 (head, 31 December 2026): the department rests.** A limit order in the closing auction catches the fall before 16:00 and not the push of those who must trade (99 of 100 fills, `ef_close_limit`). Shares leaving an index that evening are pushed 38 bp on average, but that is 1 to 3% a year (`ef_close_leavers`). Nothing more on the closing auction without imbalance messages.

**Round 7 (head, 31 December 2026): be the buyer in the closing auction when others must trade there.** The owner asked for new topics (Telegram, 15:35). Searched first: `N09`, `limit on close`, `LOC`, `MOC`, `closing auction`, `closing cross`, `Bogousslavsky`, `resting`. On record: `P07` and `P08` (pressure.md: bought the next morning or 3 days, and form B, auction price to the next open, called "cannot be filled": 6 bp before costs, 0.8 more than the same gap without a large auction), `ef_gap_auction` (the opening auction, lost), `ef_resting_bid` (bids within the day, rejected), `mo_forced_close` (with the pressure). **Nobody asked for the order that can be filled:** a limit order on the close.

1. **The chain.** Index funds, leveraged funds and everybody who is paid at the official close must trade in the auction whatever it costs. Their order pushes the auction price off the price before it. A buy order for the auction with a limit well under the last price is filled only when that happens, and at the auction price, not at the limit: no spread is paid. Out in the next opening auction. The push should be given back by the morning: 85% by 9:45 in Bogousslavsky and Muravyev (2010 to 2018; mean push 8 bp, 2.7 in large and 20.6 in small shares).
2. **The three bills first.** Trading: two auctions, no spread, but commission, fees of the seller, and what our own order does to a small auction. Short side: buy side alone is the headline (no loan, no lost interest); the short side beside it with 2 points a year and the short-sale rule. Simple alternative: the same shares bought in every auction and sold at the open (the night's own drift), and SPY. The first look of 2026 found only 6 bp in the lowest tenth: **so the question is the tail.** Is the push of 0.5%, 1%, 2% given back, or is it news?
3. **What tells pressure from news,** known before the order must be in: days on which much must trade (month ends, index changes, expiries: `calendars`), no results or filing that evening, the push common to many shares at once or in one alone, size of the auction against its usual one (only as a description, it is not known beforehand).
4. **The order must be real.** Sources read on 28 December: `cls` limit orders at the broker of the paper books until 15:50; at Nasdaq itself until 15:58, late ones may be repriced; NYSE until 15:50. **Headline: order in by 15:50, limit from a price seen before 15:45.** The later Nasdaq form is a labelled second line. An order at 15:50 is also filled by everything that happens in the last ten minutes: that adverse filling is the main danger, count it apart. Money is fixed in advance: many orders, few fills, so say how many stakes are bound and how many are filled, and what the account earns, not the case.
5. **Data in the store:** official opening and closing auctions of S&P 1500 and Nasdaq-100 members 2017 to 2021 (`alpaca_auctions.md`), minute bars from 2016, quotes for costs. **Design 2017 to 2021 (say what of it `P07`, `P08` and `ef_gap_auction` have seen); 2022 on is closed** and has auctions for the Nasdaq-100 only (Databento), so name what a later judge would be.

*Gate for a plan:* chance of 60 in 100 to see the size hoped for after costs, on separate days. *Stop* if the tail has under 100 separate days, if fills by news outweigh the push, or if nothing is left beside the night's own drift. The effect is small a case: what counts is money a year on the account and the largest loss.

**After round 6 (head, 30 December 2026).** Options that end: every Friday against the move before 08:00 UTC made 27 bp in 2021 to 2023, a third of it on one day, and 9.7 bp in 2024 at a cost of 11 (`ef_expiry_friday`). Closed as a calendar rule. The source's own condition, much open interest near the price, is unanswered (`ef_expiry_turn`, needs data: Deribit has switched its public method off).

**Round 6 (head, 30 December 2026, night): who must hedge when options end.** Searched first: `option trades`, `gamma`, `dealer`, `skew`, `expiry`, `implied`, `order flow`. On record are only the sale of coin options (`x_coin_variance`, `x_coin_straddle`, `coin_options`) and two calendar looks without any option data (`co05`: three days after the monthly expiry, `co37`: days around the quarterly one; both dropped). Nobody here asked what the options force their sellers to do with the coin itself.

1. **The chain.** Options on Bitcoin and Ether end every day at 08:00 UTC and are settled against the mean of the index from 07:30 to 08:00. Whoever sold them holds coins or perpetuals against them. When many options end close to the price, a small move changes that holding a lot: sellers must run after the price into the settlement, and give the position back afterwards. So the move before 08:00 is partly pressure and should turn round after it, but only on days with much open interest near the price and with sellers on the wrong side. On other days nothing should happen: that is the comparison that hurts.
2. **The source.** "Bitcoin option expiration, gamma exposure, and intraday price reversals", Finance Research Letters, September 2026 (Weiss and others; seen by the head in search summaries only): reversal around expiry, on days above the 90th percentile of open interest at the money, strongest when the sellers' position is negative; reported as 1,059 expiry days, January 2021 to December 2023. Size in basis points not seen: find it first.
3. **Why it could be decided:** one case a day, two coins; Bitcoin and Ether are the cheapest coins to trade (6.6 bp a trade hurried is the mean over many coins, so these two cost less: say what was measured in `cr_patient_orders`). Against: the strong days are perhaps 36 a year, and the paper is out.
4. **The years are kind to an honest test:** if the paper ends in 2023, then 2024 is a first year after it that nobody chose on. 2025 and 2026 by the head's written order only.

*Second question, only if the first leaves time:* does the price of upside against downside options (risk reversal) tell the next day of Bitcoin? A thesis (Singapore Management University, April 2021 to December 2025, summary only) says yes; its trading result was not seen.

*Stop* if the source's own size is under twice the cost of the round trip, if fewer than 25 cases a year remain, or if the option data for 2021 to 2024 cannot be had. Deribit is cleared by the owner (29 December 2026); an earlier note says its public trades reach back only to November 2024: that is the first thing to settle.

**After round 5 (head, 30 December 2026): the department rests.** Deposits of coins at exchanges are frequent enough (6 to 53 large ones a week), but a middle one is 1.3% of the day's trade and could move the price by half a per cent at most, 0.15% if half is sold before us; 0.55% is needed. Users against market value would be seen in one case of three. No return was computed. Nothing more on the chain (deposits, addresses, holders) until a source shows a fall of 1% or more in the week after a deposit, or the user ratio after 2021 among large tokens.

**Round 5 (head, 30 December 2026): the seller announces himself.** Searched first this time: nothing on record for flows to exchanges, wallets or whales; `ca_float_growth` and `cr_dilution` asked for the supply of a coin, not for who sends it where. Who wants to sell a coin on an exchange must first send it there, and on Ethereum every such transfer stands in public, minutes to days before the sale. Amazon's open bucket holds all token transfers by day (about 120 MB a day, no account; read in passing, only the reduced table is kept).

1. **The chain:** a founder, a fund or an early buyer moves a block of tokens to an exchange; then he sells, over hours or days, into a book that is thin for most coins. The price falls while he sells. The other way round: tokens that leave the exchanges are not for sale. What the price has done in the same hours tells whether the sale is over (already fallen) or still to come (not yet).
2. **What is measured:** for each coin with an Ethereum token and a perpetual at Binance, by day: tokens to and from known exchange wallets against the coin's daily trade and against its own past; how concentrated (one sender or thousands); from whom (wallets that received the tokens at the start, wallets of market makers, other exchanges: a transfer between exchanges or by a market maker is no sale).
3. **Who pays:** those who buy from the seller without looking at the chain. Against: market makers do look, and paid services sell just this; many deposits serve as margin or for lending; the figure may be known and in the price within minutes.
4. **Traps:** lists of exchange wallets are made today (a wallet counts from its own first use, and what was unlabelled then is unlabelled now?); a token moved to a new contract; coins with their own chain have no such data, so the list is not all coins; the day's file must have been there in time.

Short the coins with large, concentrated, fresh deposits, long like coins without them, fully paid, days to a week. Coins to 2024; 2025 and 2026 by written order only.

**Round 4 (head, 30 December 2026) was withdrawn on the day it was given out: a repeat, and the head's own fault.** Shares thrown out of an index: `ev04` (+1.6 points a year, t 0.3) and `LT42` (3.8 points a year behind small value, largest loss 69 against 46%) had dropped it, and the seller of the idea himself finds no lead in the last ten years. The department rests.

**After round 3 (head, 30 December 2026): the department rests until there are dated deal documents.** Takeovers can be seen from price and volume alone (91 of 100), but calm shares without a jump earned as much on the same days (`ef_deal_pins`), so there is no sign of a pay for waiting. No other wait, exit or number of places on the same prices. The daily bills of `ext/french` are rounded: use them for means over many years, not for single years.

**Round 3 (head, 30 December 2026): deals and separations seen without a text.** New ground: `ext/sharadar/panel`, US common shares from 1999 with the vanished ones, about 6,200 companies that ended by being paid out. Market-neutral books first, high return where the reason carries it.

1. **A takeover shows in the price alone.** After the offer the share jumps on heavy volume and then stops moving: its swing collapses and it no longer follows the market. A rule that sees this needs no deal terms, and deals that later break are in it by themselves (the table `actions` lists only deals that closed: never select by it). Who sells to us: holders who take the jump and do not want the risk of a break. Earns the last per cent up to the payment, with a small market exposure that grows in falls; that has to be measured, not assumed.
2. **The chain behind it:** if many such pinned shares fall *together* without news of their own, the funds that hold them are being forced out (Mitchell, Pedersen and Pulvino on slow-moving capital). One share that falls *alone* is news about its deal. The two cases call for opposite actions. This is the kind of linked reasoning the owner asks for.
3. **Spin-offs** (579 in the table): funds sell what does not fit them. Only with the sign of forced selling itself (volume far above normal with a falling price, then drying up), and only if the count carries it.

Limits: blank-cheque companies are pinned by construction, keep them apart by the flag. Book every ending by its reason, on the cautious side. The announcement day itself is never earned: lag 1. Years: develop on 1999 to 2009, one confirming run on 2010 to 2021, 2022 on only by the head's written order.

**After round 2 (head, 29 December 2026): the department rests.** The opening of the day and dated events of US shares to 2021 are closed: costs take what the sources still find, or the cases are too few. It starts again when a source with the text of news, the terms of lock-ups or quotes is there. The owner looks for new, profitable strategies with a high return, fully paid; his paper books are no subject.

Then:

1. **Events with a text.** The desk knows only that a filing came, not what it says. Which free source of filing text or headlines can be used under its terms, with the time it was known? A data question
   first. (No contact address is given to the SEC; sec.gov is not used.)
2. **Forced sellers over weeks, not minutes:** index deletions, spin-offs, fund closures, tax selling, dividend cuts. Few events a year, so say first what the sample can show.
3. **Avoid lists.** What should a long book not hold after an event? The desk found warnings, never confirmed one.

## Data

`ext/sec_fundamentals` (8-K times, no text), `ext/alpaca_minutes`, `ext/calendars`, `ext/sec_insider_trading`, `ext/index_changes_zenodo`, `quantdesk.us_panel`. The minute archive holds *future* index members
(`docs/research/notes/minute_archive_hindsight.md`): cut to members of the day. No quotes and no order imbalance exist in the store.

## Sources to start with

Journals on market structure and corporate events, replications of post-event drift, studies of index deletions, the forums' reports on real fills.
