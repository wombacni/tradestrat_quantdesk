# Area `events`: event-driven and calendar strategies (US stocks and funds)

Everything here is **screened, in-sample, development period only** (nothing after 2021-12-31 was computed). Code and
trials: `scripts/research/search/events/` (`evlib.py` shared code; `batch1.py`, `batch2.py`, `batch3.py` screens, variants
fixed in the docstrings before the run; `trials.csv` every look). Run with `QUANTDESK_STORE` set; `EV_SCRATCH` holds the
reduced 8-K table (`items8k.parquet`: columns cik, item_code, is_amendment, knowledge_date, filing_date of the raw 8-K files).

## Read this first: what was learned about this area (26 Dec 2026)

1. **Single-stock events in stocks a private investor can trade paid nothing in 2016-2021.** 18 event families, stocks with at
   least USD 5M a day, dead names included, bought one close after the news, against the equal weight of their size group:
   no family reaches t 2 on the long side net, and most have the wrong sign in half the years. Do not spend more time on
   8-K item codes, insider clusters, dividend changes, splits, share counts, index deletions, peers or late reporters
   without new information (the text of the news, estimates, deal terms).
2. **Flows on a known calendar in long government bonds are the exception** (`ev20`, `ev17`), strong only since 2009.
3. **The market's own calendar of earnings news** (`ev25`) is the second find: a rule on the whole market.
4. Traps met: stocks that had stopped trading stayed in the book as dead weight (fixed; first `ev01`/`ev04` rows void);
   event means and calendar-time books disagree when events bunch after crashes (insiders, March 2020): trust the book;
   the desk's daily store holds survivors only, so Nasdaq-100 deletions looked like +743 bp and are +200 bp (t 0.4) with dead
   names; `t` below for events is clustered by month.

| id | idea | status | headline figure (development, net, lag 1) |
|---|---|---|---|
| ev25 | Newsy-month rule: market or T-bills | **candidate** | 1937-2021: 10.6% a year, Sharpe 0.63, largest loss -34%; market 10.4%, 0.51, -55% |
| ev20 | Bond calendar: TLT from the 30-year auction to month end | **candidate** | 2009-2021: 12.2%, Sharpe 1.05, -13%; TLT held 4.5%, 0.34, -23%. Not present before 2009 |
| ev17 | Out of long Treasuries in the week before 30-year auctions | screened, interesting (part of ev20) | 2002-2021: 8.6%, 0.63 against 6.7%, 0.45; alpha t 2.4 |
| ev06 | Drift, not reversal, after earnings in the 100 most traded stocks | interesting, not proven | up 5%+: +75 bp in 20 sessions 2009-15 (t 2.1), +25 to +135 bp 2016-21 (t 0.6 to 1.8) |
| ev15 | Nasdaq-100 December additions, announcement to effective day | interesting, not proven | +123 bp against QQQ, t 1.6, 66 stocks in 14 years |
| ev18 | Company late with its report | avoid rule at most | book -7.0 points a year against its group (t -1.8) |
| ev16 | Year-end rebound of the year's losers | interesting, not proven | +145 bp to the 10th session of January, t 1.4, 20 years |
| ev08 | Seasonal earnings quarter | not proven | +70 bp a month t 1.7, but bottom fifth +14 and all reporters +45 |
| ev05 | Profit, revenue and price surprise agree | dropped | +140 bp in 60 sessions (t 1.8); the opposite group +131 bp |
| ev01 | Deal stocks (merger spread) from prices and 8-K | dropped in this form, needs data | 11.8%, beta 0.56, alpha 1.1% (t 0.3) |
| ev02 | Insider clusters | dropped | -0.5 points a year against its group (t -0.1) |
| ev03 | Large fall without news | dropped | +17 bp in 10 sessions (t 0.5) |
| ev04 | Index deletions held a year | dropped | S&P 500: +1.6 points a year (t 0.3) |
| ev07 | Announcement premium around the expected day | dropped | large -0.5 bp, small +11 bp per event (t 1.2) |
| ev09 | After forward splits | dropped | -357 bp in 60 sessions (t -2.3), +163 in 252 |
| ev10 | Dividend start, raise, cut | dropped | raise +27 bp in 60 sessions (t 0.6) |
| ev11 | Expected dividend month | dropped | long side -3 bp a month against all members |
| ev12 | Repeat winners on earnings days | dropped | large -8 bp; small +30 bp (t 2.2), book -0.7 points net |
| ev13 | Industry peers of early reporters | dropped | +18 bp in 10 sessions (t 0.9), costs 7 points |
| ev14 | Restructuring, new managers, auditor change (8-K) | dropped | +51, +119, +41 bp in 60 sessions, t 0.4 to 0.8 |
| ev19 | Share count down 5% | dropped | -16 bp in 252 sessions (t -0.1) |
| ev21 | Month end in credit funds | dropped | LQD alpha 0.8% (t 0.9), EMB 2.2% (t 1.9, all of it 2008-09), HYG 0.2% |
| ev22 | Overnight only in GLD, SLV, EEM | dropped | GLD 3.9% net at 1 bp, -1.2% at 2 bp; negative after 2013 |
| ev23 | 20-session rebound after forced index selling | dropped | +16 and +21 bp (t 0.1) |
| ev24 | S&P 500 additions, announcement to effective day | dropped | +90 bp (t 0.9); since 2013 +26 bp |
| ev26-ev33 | see "Ideas that need data or were not screened" | needs data / idea | none |

## Candidates

### ev25: Newsy-month rule for the whole market            status: candidate
- Group: seasonality and trend, market timing (monthly)
- Thesis: the first month of each quarter (January, April, July, October) brings the earnings news. Investors carry that
  news forward too far: a good run of these four months is followed by strength in the quiet months and by
  disappointment in the next newsy month.
- Edge: paid by investors who extrapolate earnings without noticing that newsy months are different. It stops if the
  pattern becomes common knowledge (the paper appeared in 2025) or if earnings news spreads over the quarter.
- Evidence: Guo, "Earnings Extrapolation and Predictable Stock Market Returns", Review of Financial Studies 38 (2025)
  ([abstract](https://ideas.repec.org/a/oup/rfinst/v38y2025i6p1730-1782..html), read as a search summary, the paper itself was not
  opened; the construction here is from memory). Knowledge base: no entry. The closest failed relatives are plain
  trend rules and FOMC or turn-of-month timing.
- Instruments: SPY (or a UCITS fund) against T-bills. Signal at the month's last close, order for the close of the first
  session. About 5 switches a year. No minimum. Taxable gains at each switch.
- Data: `ext/french` US factors, monthly and daily, 1926 to 2021-12.
- Screen (3 variants, then the long-only one with daily data): signal = sum of the last four newsy months' market returns
  against its own past, sign turned for newsy months; T-bills when the signal is in the lowest third of its own past,
  else the market. 5 bp a side (10 bp takes 0.02 off the Sharpe ratio).

| | rule | market | 12-month trend rule |
|---|---|---|---|
| 1937-2021 | 10.6%, 0.63, -34% | 10.4%, 0.51, -55% | 8.8%, 0.52, -47% |
| 1937-1969 | 8.7%, 0.70, -30% | 9.4%, 0.64, -51% | 7.2%, 0.62, -47% |
| 1970-1999 | 14.7%, 0.76, -19% | 13.4%, 0.51, -48% | 12.0%, 0.50, -32% |
| 2000-2021 | 8.3%, 0.48, -34% | 7.9%, 0.41, -55% | 7.2%, 0.45, -35% |

  Return a year, excess Sharpe, largest loss; the rule is invested 68% of the time. Alpha on the market 2.7% a year
  (t 3.1); by era t 1.6, 2.6, 1.3. Slope of the monthly regression t 4.8 (3.6, 2.8, 2.4 by era). Against the market held at 68%
  all the time: +2.2 points a year, 60% of years positive, the five best years are 48% of the gain, +1.1 points
  without the ten best months; largest loss -34% against -40%.
- Reading: a market-timing rule with the return of the market and less loss. Part of the smaller loss is simply being
  out a third of the time (-40% against -55%). It is a published pattern looked at on the published sample: this confirms
  the paper, it is no independent evidence. Other regions, 1996-2021: Europe t 1.2, Japan 1.3, Asia-Pacific 0.7, all with the
  right sign, none significant; North America 3.1 is the same data.
- Verdict: keep as candidate. It fits the owner's wish (market-like return, less loss) better than anything else here.
- Next step: freeze this rule as it stands (lowest third, 60-month start) and read 2022-2026 once; low power (5 years), so pair it
  with the unread country indices (`ext/index_daily`, `ext/jkp`) as the real question: is the slope positive on average
  outside the US? Compare with the market at the same exposure, not with the market.

### ev20: Bond calendar, long Treasuries from the 30-year auction to month end            status: candidate
- Group: seasonality, flows (days to two weeks)
- Thesis: dealers push long bonds down before the monthly 10- and 30-year auctions (second week of the month) and let them
  recover after; index funds, pension funds and insurers then buy duration into the month-end index extension.
- Edge: paid by the Treasury (a cheaper sale) and by funds that must match the index on the last day. It stops when
  dealers have more balance sheet or when enough money front-runs it.
- Evidence: Lou, Yan and Zhang 2013, "Anticipated and Repeated Shocks in Liquid Markets"
  ([paper](https://personal.lse.ac.uk/loud/Shocks.pdf), search summary read): prices fall before auctions and recover; cost to the Treasury 9 to 18 bp.
  Month end: the desk's own `tsy_eom` (Sharpe 0.71 in development, 0.44 locked 2019-2026, Tier C). `idea_t10`
  (auctions) was rejected from the literature as "faded after 2010"; the data to 2021 say otherwise for the 30-year bond.
- Instruments: TLT (or IEF, or a UCITS fund of 20+ year Treasuries) against T-bills. Buy at the close of the day of
  the 30-year auction (13:00 New York), sell at the last close of the month. One round trip a month. Auction days are
  announced about a week ahead (median 8 days) and follow a fixed pattern.
- Data: `ext/etf_daily`, `ext/calendars` (auctions), computed bond returns `ext/ust_gsw`, `bund_curve`, `boe_curves`, `jgb_mof`.
- Screen, 5 bp a side (double cost beside):

| | rule | fund held | alpha (t) |
|---|---|---|---|
| A: TLT 2009-2021 | 12.2%, 1.05 (10.9%, 0.94), -13% | 4.5%, 0.34, -23% | 8.9% (4.6) |
| plain: TLT, session 11 to month end, 2009-2021 | 9.0%, 0.83 (7.7%, 0.71), -20% | the same | 6.2% (3.2) |
| plain: TLT 2002-2008 (6 auctions in 7 years) | 9.7%, 0.85, -11% | 11.2%, 0.76, -16% | 2.5% (1.1) |
| B: computed 30-year bond 1985-2002, quarterly auctions | 6.6%, 0.31, -8% | 11.2%, 0.57, -19% | 0.4% (0.4) |
| C: IEF 2002-2021, 10-year auctions | 4.6%, 0.71 (3.5%, 0.49), -8% | 4.8%, 0.57, -10% | 1.4% (2.0) |

  A: halves 1.30 and 0.79; 11 of 13 years above T-bills, best year 19% of the sum; per month +109 bp inside the window
  (t 5.9; +74 bp without the ten best months) and -64 bp outside. By part of the month 2009-2021: start of month to auction week
  -10.6 bp a day, auction week -5.7, after it +6.8, last five sessions +11.4.
  Abroad, sessions 11 to month end minus sessions 1 to 10: 2009-2021 Germany 30y t 2.6, 10y 1.7; Britain 0.9 and 1.7; Japan
  3.6 and 1.9. 1990-2008: between -0.4 and 1.6. (Same years, linked markets: not five independent tests.)
- Reading: a flow effect in one asset, not a premium for holding bonds (alpha to TLT). Correlation with the market
  -0.31. **Honest limits:** the profile around auctions had been seen before A was written; the last five sessions were known
  from `tsy_eom`; nothing of it is visible before 2009; the second half (0.79) is weaker than the first (1.30).
  The auction day adds about 2.7 points a year to the plain "second half of the month" version.
- Verdict: keep as candidate, the strongest figure of this area and a natural partner to a stock book: 50% this and 50% ev25,
  2009-2021: 12.4% a year, Sharpe 1.39, largest loss -17%; 60/40 held: 12.5%, 1.18, -20%.
- Next step: pre-register A and the plain version, TLT, one read of 2022-2026 (the month-end part of 2019-2026 has been read by
  `tsy_eom`; the auction part has not). A fall of TLT of this size in 2022-23 is also the stress test. The one question: is the
  return from auction to month end above the return of the rest of the month? Outside check: German and Japanese auction dates
  (public, not in the store).

## Interesting, not proven

### ev17: Out of long Treasuries in the five sessions to a 30-year auction            status: screened
- Thesis, edge, data: as ev20; the half without the month end. TLT except in these weeks.
- Screen: TLT 2002-2021: pre-auction days -5.6 bp, others +4.6 (t of difference -2.8; -2.3 without month-end days); rule 8.6%,
  Sharpe 0.63 against 6.7%, 0.45; alpha 2.8% (t 2.4); 2002-11 and 2012-21 alike (-8.6 and -4.6 bp). Independent years 1985-2002
  (computed bond): -3.5 against +4.9 bp (t -1.9). Refunding months (Feb, May, Aug, Nov) -51 bp per auction, others -15.
  IEF before 10-year auctions: nothing (alpha -0.1%). One bad year: 2014, -11 points.
- Verdict: the auction half is the only part with support before 2009. Use inside ev20, not alone.

### ev06: Earnings reactions in the 100 most traded stocks go on            status: screened, not proven
- Group: event, momentum. Idea was a reversal in the largest names; the data show the opposite.
- Screen: reaction of 5% or more against the equal weight, bought a day later, 20 sessions. Panel 2016-2021 (top 100 of all US
  stocks): up +135 bp (t 1.8), down -107 bp (t -1.1). Replication on unused years, S&P 500 members (survivors): 2009-2015
  up +75 bp (t 2.1), down -132 bp (t -3.2); 2016-2021 up +25 (t 0.6), down -52 (t -1.1). Ranks 101 to 500: no pattern after 2015.
- Reading: attention or momentum in very large names, weaker over time; about 45 events a year fill only 4 slots.
  Relation to the momentum books not measured.
- Next step: only as an overlay question for the owner's momentum books (hold a winner after a good report, do not
  buy a large stock that has just fallen on its report).

### ev15: Nasdaq-100 December additions            status: screened, not proven
- Bought at the first close after the announcement (second Friday of December), sold at the close before the effective Monday: +123 bp
  against QQQ, median +78, t 1.6, 66 additions 2008-2021 (survivors). Additions held 126 sessions +382 bp (t 1.0). Deletions 126
  sessions: +743 bp on survivors, +200 bp (t 0.4) with dead names. One week a year: a side trade, not a strategy.

### ev16: Year-end rebound of losers            status: screened, not proven
- Bottom tenth by return since January, USD 2M to 100M a day, bought 5 sessions before year end. To the 10th session of January
  +145 bp against the same universe (t 1.4, 70% of years), to month end +135 (t 1.3), last ten years +87. Survivors only;
  with dead names four years only (+323 bp, one year carries it). Costs of about 40 bp a round trip are not yet taken off.

### ev18: Companies late with their report            status: avoid rule
- Release date within 3 days of the year before, now 5 sessions overdue: -18 bp in 20 sessions per event (t -0.3), book -7.0
  points a year against its group (t -1.8), negative in all five years. Too weak to short; usable as "do not buy".

### ev08: Seasonal earnings quarter            status: screened, not proven
- Chang, Hartzmark, Solomon and Soltes 2017 (from memory). Top fifth held in the expected month +70 bp (t 1.7), bottom +14, all
  expected reporters +45 (t 2.1); only 2018-10 to 2021 has enough history. The premium belongs to small reporters as a whole
  (+81 bp), which `pre_announce` tested and failed (Tier C).

## Dropped (one line each; figures in the table and in `trials.csv`)

- **ev01 Merger spread.** 8-K item 1.01 with a jump of 10% and four quiet closes: 257 cases, 77% end within a year, but the rest are
  not deals and give the book a beta of 0.56; median raw gain 0.9%. A break exit makes it worse (alpha -3.2%). Needs deal terms (ev26).
- **ev02 Insider purchases.** Three insiders in 30 days +122 bp in 60 sessions (t 1.0), after a fall +294 (t 1.1), CEO or CFO -22; the
  books trail their group: the good events bunch in March 2020.
- **ev03 Falls without news.** +17 bp without an 8-K, -12 with one; the right order, far below cost.
- **ev04 Index deletions, one year.** S&P 500 +169 bp (t 0.2, 66 events), Russell 1000 to 2000 +739 (t 0.6, six Junes, one of them
  most of it), out of the S&P 1500 37 events.
- **ev05 Triple earnings surprise.** Good and bad groups both beat: no drift.
- **ev07 Announcement premium.** Nothing in large stocks on 19,427 events.
- **ev09 Splits.** Forward -357 bp in 60 sessions (80 events), +163 in 252; reverse -1,057 (35 events).
- **ev10 Dividends.** Initiation -124 bp in a year, raise +27, cut or omission -41: t below 0.7.
- **ev11 Dividend month.** Expected payers minus other payers +7 bp a month (t 1.3; 2011-21 t 2.3), but not better than all
  members and 90% turnover a month.
- **ev12 Earnings-day persistence, ev13 industry peers, ev14 8-K zoo, ev19 share count:** t below 1 after cost.
- **ev21 Month end in credit:** the Treasury effect is not visible in LQD, EMB, HYG.
- **ev22 Overnight funds:** died in 2013 (GLD -2.0, SLV 0.7, EEM -0.9% a year net at 1 bp).
- **ev23, ev24 Short-run index effects:** gone.

## Ideas that need data or were not screened

| id | idea | why it could pay | what is missing |
|---|---|---|---|
| ev26 | Cash mergers with terms: spread against the deal price, by deal type | insurance against a break; published 4 to 6% over bills before 2000, less since (from memory) | deal price, date and terms (text of 8-K item 1.01, DEFM14A; the store has the item codes only). 594 paid prices since July 2020 are in the action feed, but only at the end |
| ev27 | Odd-lot tender offers: under 100 shares are taken in full | an edge only small investors have; a few hundred dollars per case | SC TO-I filings; whether the broker passes on odd-lot tenders |
| ev28 | Spin-offs held 1 to 3 years | forced selling by index funds | 21 spin-offs in the action feed to 2021, almost none before 2020 |
| ev29 | Buyback announcements, guidance changes | drift after news the price does not fully take in | text of 8-K items 8.01, 7.01, 2.02 (status `discovered`, not parsed) |
| ev30 | Lock-up expiry, 180 days after listing | sale by insiders on a known day | offering dates and lock-up terms; listing days exist only for survivors |
| ev31 | Activist stakes (13D) | about 7% around the filing, little after (from memory) | 13D filings |
| ev32 | SPACs below trust value | bond-like floor with a free option | trust values, list of SPACs |
| ev33 | Announcement-day trades of the S&P 400 and 600 | bigger price impact than in the S&P 500 | dates of the announcements |

## For the next agent in this area

1. ev20 and ev25 are ready for the lead's pre-registration: do not tune them further.
2. Worth a look: calendar flows in other rates markets (gilt, Bund and JGB auctions; swap month end), the corporate issuance
   calendar, quarter-end repo; the newsy-month idea across industries (the paper claims it) and countries.
3. Not worth a look: more single-stock event codes on 2016-2021 without the text of the news.
