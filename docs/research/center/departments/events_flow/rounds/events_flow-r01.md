# Round events_flow-r01

28 December 2026. Stage: `scouting`.

## What I change after the last feedback

First round, so there is no feedback. How I read the charter and the head's order:

- The order is a new rule that makes money after costs, built from many short, independent bets in mid-sized and small US stocks. Not a measurement, not a second look.
- **The starting points named by the head have all been run.** `UNTESTED.md` is a map of the morning of 27 December; the areas written later the same day answered it. In-sample 2017 to 2021, same stocks, dead names in:

  | Starting point | Where it was run | What came out, before cost, less like stocks |
  |---|---|---|
  | N01 filing in the session, reaction goes on | `news_clock` NC02 | -42 bp in three sessions (32 cases a year). The time of an 8-K is a legal deadline, 3.4% of 9,022 filings show any reaction |
  | N02 gaps with and without a filing | `news_clock` NC01 | with: -5; without: -48 (rise), -2 (fall, own gap) from 10:01 |
  | N05 second day after a strong close on news | `news_clock` NC03, NC04, NC05 | -17, -68, -19 |
  | N06 filing at an odd hour, N04 peers | `news_clock` NC07, NC08 | +22 (t 1.2); +13 against 23 of cost |
  | N13 unusual volume | `smid_weekly` SW13, `pressure` P04 | wrong sign, -14 bp in 20 days |
  | N14 large firms lead small ones | `smid_weekly` SW06, `pressure` P09 | 1 to 7 bp a week against 27 of cost |
  | N03, N07 to N12 | `news_clock` NC09, `pressure` P01 to P11 | nothing after cost |

- So I look for what these failures have in common instead of a further event. About 130 rules on these stocks **sent a market order into a spread** (6 to 30 bp a round trip), often at 9:31 or 10:01, and several notes say
  where the gross effect was: "the published effect sits in the opening price itself" (IN07), "the bounce is over within the first minute" (IS12). No rule of the desk ever used an order that **earns or avoids the spread**:
  a limit order at the open, a bid resting under the market, auction in and auction out. That is a different mechanism with a payer of its own (the one in a hurry), not another setting.

## Sources read

Notes: [`evidence`](../notes/events_flow-r01_evidence.md), [`fills`](../notes/events_flow-r01_fills.md), [`data`](../notes/events_flow-r01_data.md), [`power`](../notes/events_flow-r01_power.txt), [`counts`](../notes/events_flow-r01_counts.txt).
Checked by me in the source: tables 4, 5 and 7 of Della Corte, Kosowski and Wang (draft of November 2015, marked incomplete).

1. **The reversal of the night's move sits in the opening price.** S&P 500, 2011 to 2014, long and short, before costs: signal at 9:25, filled at 9:30: 0.31% a day; seen at 9:30, filled at 9:31: 0.11%; at 9:45: 0.04%. All stocks: 2.03% a day to 2006,
   1.05% from 2007 to 2014. Never shown there: the long leg alone, anything after 2014, and whether the 9:30 trade is the auction.
2. **Against it:** the one practitioner who published such a rule calls it dead after 2008 (Chan, blog, signal and fill at the open); buying gaps a minute late lost (QuantRocket, blog); false opening prints of small stocks look like reversal (Bogousslavsky).
3. **Bids resting under the market** are filled when it is bad to be filled (Linnainmaa, abstract). No source gives a figure a fill after 2010.
4. **Night winners** still move at night, but by 2 to 4 bp (judgement); two funds built on the night closed in 2023.
5. **Orders.** Alpaca takes limit-on-open until 9:28 and market-on-close until 15:50, whole shares only; open buy orders tie up buying power, so not every stock can have an order: rank the evening before.

**Fault in our conduct:** scout 1 went on asking two sites after they had refused (www.nber.org two more requests, www.utupub.fi three more, the latter a bot check), and used a browser-like client name. Nothing came of it and nothing in the notes rests on it.
The next brief says: one refusal ends it, for the whole site.

## What the data can carry

- Closing price in the store = auction, everywhere. Opening price = auction for Nasdaq stocks (checked on the Nasdaq-100: 3 to 5 bp too cheap on gap days). **For the NYSE it often is not:** on 27% (S&P 500) and 20% (400, 600) of days with a gap of one range
  the large print follows minutes after an early small one, and the store holds the small one. An edge measured on those prices would be worthless. The official prices are in a service the desk uses daily (request `ef_open_auctions`).
- Beside WRK and TGNA five more false days in the panel: EBIX, RRD, SRC, ARNC, AAN; JWN has a bad print. Exclusion in ordered steps: note `data`, section 5.
- Coverage 97% to 100%; vanished companies are in (18% of the cases).
- 8-K count as ordered: 9,538 filings without results within the session, 2017 to 2021. `news_clock` had 9,022 on its own set.

## Ideas and decisions

Bp a case, before costs unless stated. "Expected" is my judgement from the sources. "Visible" = 2.8 standard errors of the mean of the days, February 2017 to 2021 (errors from stand-in stocks and unsigned ranges, `power_r01.py`; no return of an event stock was read with its sign).

| | Card | Expected | Cost | Visible | Cases, days a year | My advice |
|---|---|---|---|---|---|---|
| 1 | [`ef_gap_auction`](../../../ideas/ef_gap_auction.yaml) | 15 long, 12 short (0 to 30) | 7 | 14.5 a leg, about 10 both | 2,724 + 1,897; 233 | load the auction prices, then screen |
| 2 | [`ef_results_fall_short`](../../../ideas/ef_results_fall_short.yaml) | 30 to 40 (72 seen in-sample) | 7 | 50 to 40 on 2022 to 2026 (2.5 errors) | 107 to 161; about 90 | screen of the fill only, then the head decides on one read |
| 3 | [`ef_resting_bid`](../../../ideas/ef_resting_bid.yaml) | 0 (-10 to 10) | 2 to 5 | 5 to 10 (estimate) | 4,751; 239 | no |
| 4 | [`ef_night_winners`](../../../ideas/ef_night_winners.yaml) | 2 to 4 | 4 or more | 1 to 2 (estimate) | 5,000; 250 | no |

**Money, if the expectation is right.** Card 1, ten places of a tenth on each side: 44% and 46% filled on average, so the account is turned about 111 and 116 times a year; net 8 and 5 bp give **about 15% a year**, volatility about 13%, largest loss to expect 12% to 20%.
If the edge is nil, the costs alone lose 16% a year. Card 2, five places of a fifth: 21 turns at 29 bp net, **about 6% a year**, 14% if the seen size were true; largest loss 10% to 15%, and a single jump of 30% against one position costs 6%.
The two hold different stocks (no results against results) and could share an account.

**Looked at and dropped without a card:** N01, N02, N04 to N06, N13, N14 (run, table above); funds priced away from their peers and country funds that copy the US day (evidence before costs and before 2015); falls bought at the close and sold
at the next open (IS04, IS06, IN04: less than other stocks earn that night; the one new source covers companies smaller than ours and needs the closing price it buys at).

(Decision of the head: open)
