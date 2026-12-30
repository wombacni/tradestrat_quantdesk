# Department `events_flow` (short code `ef`)

**Question.** Who has to trade, when, and can a private investor with an order or two a day be on the other side? Company events, forced flows, news and intraday behaviour.

## Ground covered: do not walk it again

- 50 single-stock and calendar events on daily closes, 45 intraday rules on funds, 12 on stocks, news with a timestamp (`news_clock`), trade size and auctions (`pressure`), index changes, insiders,
  13F, fund flows, month ends, Treasury auctions. Areas `events`, `intraday`, `intraday_stocks`, `news_clock`, `pressure`, `holdings` of the strategy search.
- Lesson: effects sit where a private buyer cannot collect them: on the short side, in the first minute, where nobody quotes, in the smallest names.

## Current direction

**After round 6 (head, 31 December 2026).** Options that end: every Friday against the move before 08:00 UTC made 27 bp in 2021 to 2023, a third of it on one day, and 9.7 bp in 2024 at a cost of 11 (`ef_expiry_friday`). Closed as a calendar rule. The source's own condition, much open interest near the price, is unanswered (`ef_expiry_turn`, needs data: Deribit has switched its public method off).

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
