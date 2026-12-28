# Department `events_flow` (short code `ef`)

**Question.** Who has to trade, when, and can a private investor with an order or two a day be on the other side? Company events, forced flows, news and intraday behaviour.

## Ground covered: do not walk it again

- 50 single-stock and calendar events on daily closes, 45 intraday rules on funds, 12 on stocks, news with a timestamp (`news_clock`), trade size and auctions (`pressure`), index changes, insiders,
  13F, fund flows, month ends, Treasury auctions. Areas `events`, `intraday`, `intraday_stocks`, `news_clock`, `pressure`, `holdings` of the strategy search.
- Lesson: effects sit where a private buyer cannot collect them: on the short side, in the first minute, where nobody quotes, in the smallest names.

## Current direction

**Round 1 (head, 28 December 2026; owner's word: focus on finding new, profitable strategies, high return, swing accepted).** A rule of **many short, independent bets** in mid-sized and small US stocks: something happens (a filing, a burst of volume, a gap), the price goes on or comes back over hours to a few days, and thousands
of cases decide whether it pays after costs. Slow books of few names cannot be decided with the years at hand; this can. Minute bars and daily bars of S&P 400 and 600 members with dead names run from 2016, and **2022 on is unread** for them. His paper books are no subject.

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
