# Department `events_flow` (short code `ef`)

**Question.** Who has to trade, when, and can a private investor with an order or two a day be on the other side? Company events, forced flows, news and intraday behaviour.

## Ground covered: do not walk it again

- 50 single-stock and calendar events on daily closes, 45 intraday rules on funds, 12 on stocks, news with a timestamp (`news_clock`), trade size and auctions (`pressure`), index changes, insiders,
  13F, fund flows, month ends, Treasury auctions. Areas `events`, `intraday`, `intraday_stocks`, `news_clock`, `pressure`, `holdings` of the strategy search.
- Lesson: effects sit where a private buyer cannot collect them: on the short side, in the first minute, where nobody quotes, in the smallest names.

## Current direction

**Round 4 (head, 30 December 2026): what the index funds had to throw out.** A company that shrinks falls out of the S&P 500 or out of the thousand largest. Funds that copy the list sell it at any price around a known day; nobody has to buy. Practitioners report that such shares beat the market for years afterwards (Research Affiliates sells a fund on it: read them as sellers), older papers report a rebound within months. The desk looked at index changes only from 2007 or 2016 on and without most of the vanished companies. `ext/sharadar` has every removal since 1998 with the prices of those that died later.

1. **Two lists:** (a) the true removals from the S&P 500, takeovers and mergers taken out by what was known on the day; (b) a much larger one built by our own rule, shares that fall out of the largest 500 or 1,000 by dollars traded or by the best stand-in for size there is, with a band.
2. **The condition that has to tell two kinds apart:** thrown out because it was forgotten, or because it is dying. What marks the end of forced selling (volume far above normal around the day, then drying up; the fall inside the weeks before the day against the fall of the year before), and what marks a company on its way to nothing.
3. **Against whom:** not only against SPY. A fallen share is a small, cheap, wild loser: compare it with shares that fell as much and are as large and were NOT on a list. Without that lead there is no index effect, only an old one.

Held one to three years in many small fixed stakes, long only; beside it hedged with an index. High return is the aim, a largest loss up to 50% stops nothing. Years: design on 1999 to 2009, one confirming run on 2010 to 2021 (say what the desk has seen of them), 2022 on closed.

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
