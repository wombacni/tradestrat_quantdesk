# Area `news_clock`: one to five sessions after news with a timestamp (US stocks, minute bars)

State: 27 Dec 2026, first agent. 11 ideas, 85 rows in `scripts/research/search/news_clock/trials.csv`. Everything is **screened, in-sample**, February 2017 to December 2021;
nothing from 2022 on was loaded. The plan, fixed before any figure, is at the end. **No candidate that meets the brief.** One find is worth one more
measurement (`NC09 D`), and it was chosen after the first look.

## What I learned about this area (read first)

1. **Buying a news day that closes strong does not pay.** Neither after earnings (-17 bp in three sessions against its list, t -1.2) nor after other filings (-68, t -2.0), nor without a filing (-99, t -2.3).
   A strong close was no better than a faded one in any of the three groups.
2. **By 10:00 the next morning a buyer is too late; at 18:00 the evening before he may not be.** After results published 16:00 to 17:30 the price goes on in the direction
   of its evening move until 10:00: +65 bp after rises (t 4.4), -63 after falls (t -4.5). From 10:01 on nothing is left for the buyer.
3. **What the area does give is a list of things not to buy**, none proven: earnings losers still falling at 10:00 (-39 bp to D+3, t -2.9), earnings winners that open below their evening price (-55, t -2.8),
   gaps up without a filing (-48, t -3.5, but -14 and t -0.9 without 2020).
4. **The timestamp of an 8-K inside the session is not the moment of the news.** The usual volume in the half hour after acceptance is 0.92 times normal, the median move 0.12 ATR. Only 3.4% of 9,022 filings show a reaction.
   The time is a legal deadline (up to four business days). After the close, for results, the time does work.
5. **Trap: "gap without a filing" is mostly a market gap.** On days when everything gaps, thousands of stocks have no filing. The first look at buying such falls gave +26 bp (t 2.0); with the stock's own gap it is -2.
6. **These five years can detect about 25 to 40 bp** for the common events and 100 bp or more for the rare ones (last column). A true edge of 10 to 20 bp would not be seen, and would not cover 10 to 17 bp of cost.

## Data checked

- 8-K index: acceptance time to the second in UTC, turned to New York time; per its documentation 99.8% carry the SEC's own offset; a filing held over by the SEC counts from 9:30 of the next session (6% of rows).
  Item codes are there, **the text is not** (the text column is empty), so repurchases and the direction of guidance cannot be told apart.
- Stock-days: 1.51 million (S&P 500 and Nasdaq-100 42%, S&P 400 31%, S&P 600 27%), 23,419 with results, 49,164 with another 8-K. 4.4% of the rows belong to 72 names without a company number match; they are left out as events.
- Replay of 250 random events from raw bars: no difference in the day's return; three-session returns agree with the minute closes (median gap 0.04%, one case over 1%).
- Costs: 10 to 12 bp a round trip from 15:31, 15 to 17 from 10:01, 23 in small caps at 10:01, commission included.

## Table

Bp a trade. "ex" = before costs, less the same trade in all stocks of the same list and day; "net" = ex after half-spreads and commission. Three sessions unless stated. t clustered by day (by week it is nearly the same).
"Detect" = the smallest true mean that would show a t of 2.8.

| id | idea | status | events a year | ex (t) | net | net, double cost | net without best 1% | net by year 2017 to 2021 | detect |
|---|---|---|---|---|---|---|---|---|---|
| **NC09 D** | Results after the close, up 1 ATR at 18:00: bought 18:01, sold 10:01 | **interesting, not proven; chosen after the first look** | 219 | 61 (4.1) | 43 (t 2.9) | 24 | 27 | 78/63/62/27/-30 | 41 |
| NC09 A | the same, sold at the close (as planned) | not proven | 219 | 27 (1.4) | not costed | | | gross 59/66/59/-18/-46 | |
| NC09 C | the same stocks if they open lower, bought 10:01 | dropped; avoid | 151 | -55 (-2.8) | -71 | -88 | -93 | -29/-63/-32/-164/-65 | 54 |
| **NC10** | Avoid list: earnings gap down, still falling at 10:00 (five sessions) | **avoid rule at most** | 438 | -34 (-2.3) | | | | ex -57/-17/8/-100/-24 | |
| NC01 A | Gap up held, with a filing | dropped | 587 | -5 (-0.5) | -22 | -39 | -40 | -10/32/-19/-126/13 | 28 |
| NC01 B | Gap up held, no filing | dropped; avoid | 544 | -48 (-3.5) | -65 | -82 | -87 | -45/-17/-36/-123/-8 | 39 |
| NC01 C | Gap down, no filing, bought | dropped | 1,986 | 26 (2.0); own gap -2 (-0.2) | 8; -17 | -9 | -19 | -25/-10/3/22/3 | 35 |
| NC02 A | 8-K in the session, up in 30 minutes | dropped | 32 | -42 (-1.2) | -58 | -74 | -76 | -43/22/-98/-120/-116 | 103 |
| NC03 A | Earnings, gap up, strong close | dropped | 191 | -17 (-1.2) | -27 | -38 | -42 | 18/-28/-32/-153/35 | 41 |
| NC03 B | Earnings, gap up, faded | comparison | 296 | -4 (-0.3) | -15 | -26 | -33 | -20/6/14/-40/-37 | 34 |
| NC03 C | Earnings, up 1 ATR, strong close | dropped | 437 | 1 (0.1) | -9 | -20 | -25 | -19/-5/-4/-62/39 | 26 |
| NC04 A | Other 8-K, gap up, strong close | dropped | 28 | -68 (-2.0) | -79 | -90 | -96 | -2/9/-147/-257/11 | 95 |
| NC04 C | Other 8-K, up 1 ATR, strong close | dropped | 104 | -36 (-1.8) | -48 | -60 | -69 | 9/-20/-20/-115/-88 | 55 |
| NC05 C | No filing, up 1 ATR, strong close | dropped | 1,120 | -19 (-1.9) | -31 | -43 | -58 | -23/-23/-23/-38/-42 | 27 |
| NC06 A | Earnings gap down, bought back by the close | dropped | 163 | -9 (-0.6) | -20 | -30 | -36 | 9/41/-16/-113/-58 | 42 |
| NC06 B | Earnings gap down, over its open at 10:00 | dropped | 358 | -5 (-0.5) | -23 | -40 | -38 | -2/-13/9/-136/-18 | 32 |
| NC07 A | 8-K on Friday evening, five sessions | dropped | 272 | 22 (1.2) | 12 | 1 | -9 | -17/-20/2/62/-3 | 51 |
| NC08 A | Small peers of a reporter that gapped up | dropped | 3,134 | 13 (2.3) | -10 | -33 | -32 | 15/-13/-7/-18/-29 | 17 |
| NC11 | Repurchase announced | needs data | | | | | | | |

## Entries

### NC09: the evening price after results            status: D interesting, not proven; A not proven; C dropped (avoid)
- Group:        event, momentum over one night
- Thesis:       Results come between 16:00 and 17:30, the call with management follows. Few trade in the evening, so the price at 18:00 has moved too little; most investors act at the open.
- Edge:         paid by those who sell into a rise in the evening, or who cannot trade before the morning. It would stop when more people trade in the evening, and 2021 may show that.
- Evidence:     thin (Jiang, Likitapiwat, McInish 2012 on after-hours price discovery, from memory). Desk: `earn_react_intraday` and `IS02` start at the open or later.
- Rule D:       8-K with item 2.02 accepted 16:00 to 17:30; last price before 18:00 at least 1 ATR over the close; bought from 18:01, sold 10:01 on the next session.
- Fill:         bought at the **high** of the first minute with a trade after 18:01 (within 30 minutes); exit at the modelled half-spread. **No after-hours quotes exist in the store**, so the true cost of the entry is unknown.

  | buyer's fill | ex (t) | net (t) |
  |---|---|---|
  | first price after 18:01 | 65 (4.4) | 47 (3.2) |
  | high of the first minute | 61 (4.1) | 43 (2.9) |
  | highest price of the first three minutes | 44 (3.0) | 26 (1.8) |

- For it:       the falls show the same with the opposite sign: a short seller would have had 54 net (t 3.9), 51/13/79/55/75 by year. The larger the move, the more: up 0.5 to 1 ATR -7, 1 to 2 -2, **over 2 ATR 80 (t 4.2)**; down -31, -39, **-114 (t -6.0)**, buyer's return net.
                An hour later is as good (19:01: 46). With USD 5M or more traded before 18:00 it is 65 (t 3.6), and every year is positive (92/53/94/40/30).
- Against it:   (1) **chosen after the look**: the planned sale at the close gives 27 before costs (t 1.4); 18:01 to 10:01 was seen on the way. (2) The buyer's side loses in 2021 (-30; first half -110, second +48), and falls year by year. (3) All of it comes from moves over 2 ATR, a cut also seen afterwards.
                (4) Evening spreads after results may be tens of bp wide; about 45 bp paid over the last trade would use it all up. (5) S&P 600: 19.
- When earned:  43 of 65 bp by the open, the rest by 10:00; after that 28 are given back by the close.
- As a book:    at most 10 positions of a tenth each: 11.2% a year on the account, volatility 7.3%, Sharpe 1.54, largest loss -13%; by year 17.7/15.4/16.1/7.1/-1.0 (sums; not reduced by the market). Invested on 102 nights a year only.
- Owner's day:  results at 22:00 to 23:30 German time, decision at midnight, limit order in Alpaca's extended hours (until 02:00; limit orders only, from memory, to be checked), sale at 16:01 the next afternoon. About 4 to 5 trades a week on average, bunched in
                four seasons of about five weeks. Only a program can do it: filings, evening prices and orders at midnight. No limit from size (USD 5,000 against a median of USD 0.2M traded in that half hour).
- Verdict:      interesting, not proven. Not on the candidate list: one of 85 looks, buyer's side fails its last year, and the entry cost is not measured.
- Next step:    first measure: quotes at 18:01 for about 200 of these evenings (Alpaca serves historical quotes; needs the owner's word). Only if half the spread is under about 25 bp, pre-register one form: up 2 ATR, 18:01 to 10:01, one read of 2022 on.
- C (avoid):    up 1 ATR at 18:00 but opening lower: bought 10:01 it loses 55 against its list in three sessions (t -2.8), every year. Do not buy an earnings winner that opens under its evening price.

### NC10: the avoid list on the desk's books            status: avoid rule at most
- List:         earnings gap down of 1 ATR or more, three times the usual volume, still under its open at 10:00: 438 cases a year. From 10:01, less its list:

  | | close of D | D+1 | D+3 | D+5 | D+20 |
  |---|---|---|---|---|---|
  | all (438) | -21 (t -2.6) | -36 (-3.2) | -39 (-2.9) | -34 (-2.3) | -56 (-2.4) |
  | down 10% or more at 10:00 (144) | -55 (-2.7) | -75 (-2.9) | -79 (-2.4) | -68 (-2.0) | -100 (-1.9) |
  | the rest (294) | -4 (-0.6) | -16 (-1.6) | -20 (-1.7) | -17 (-1.2) | -34 (-1.6) |

                D+5 without 2020: -23 (t -1.4). S&P 500 -35, S&P 400 -59, S&P 600 -1.
- On the books (gain in bp of the whole book a year):

  | book | purchase put off by five sessions | purchase skipped for the month | holders out at 10:01 for five sessions, net |
  |---|---|---|---|
  | momentum 12-1, 50 stocks, monthly (rebuilt here, plain form) | **+5** (12 cases in 4.8 years) | -16 (12 cases) | +44 (130 cases, t -1.5 on the stocks' return) |
  | US23 c, 40 profitable calm small and mid caps | **0** (no case) | 0 | **-29** (78 cases; the stocks came back: +55 in five sessions, t 0.9) |

- Reading:      **as a filter on purchases it is worth nothing**, because monthly books hardly ever buy such a stock in that week. Selling holdings on the signal helps one book and hurts the other, neither beyond luck. No change to the books.
- Use:          a reminder for purchases made by hand: not in the week after such a fall. It costs nothing.

### Dropped, with the reason in one line
- NC01 gaps with and without a filing: with a filing nothing goes on; without one the rise fades, but -48 bp is mostly 2020, and there is nothing to buy in it. With the stock's own gap: with filing -2, without -48 (t -2.1), falls bought -2.
  In the 12-cell table: earnings gaps up that turned by 10:00 -26 (t -2.4), falls without filing over their open at 10:00 +49 (t 2.5), which is +5 with the own gap (the market's rebounds).
- NC02 8-K in the session: 32 cases a year; the acceptance time is not the news. Up 1 ATR: -44 (60 cases); S&P 400 and 600: -18. Falls go on (101 bp for a short seller, t 2.0, 149 cases, two of five years negative).
- NC03 earnings with a strong close: the strong close is 13 bp worse than the faded one (t -0.7). Results in the evening -22, in the morning -13. By list net 10/-47/-59.
- NC04 other filings: strong close 121 bp worse than faded (t -2.5, 141 and 182 cases). By item: contracts -1 (t 0), managers -126 (t -2.4, 97 cases), guidance and other -42 (t -2.2). The faded form +53 has t 1.5.
- NC05 no filing: strong close -99, faded -1, up day -19 (t -1.9; without 2020 -17, t -2.1). So the shape of the day carries no gain for a buyer, with or without news.
- NC06 gap down bought back: -9, -5, and -47 after other 8-Ks: sellers were not done.
- NC07 hour of filing: Friday evening +22 (t 1.2), other evenings -1, before the open +9. The order fits the thesis, the size does not pay; 62 in 2020.
- NC08 peers: the one effect that is there on average (13 bp, t 2.3), but under its cost of 23. Bought at 15:31 (chosen afterwards): 12 before, -3 after costs, falling from 32 in 2017 to about 0. First three reporters -5, large reporters +4.
- Small against mid caps: no list stands out in more than one idea. After the close against before the open: no difference.

## Changes to the plan

- NC11 and the repurchase cell could not be run (no text). NC01 A to C and NC05 A were repeated with the gap less its list's median gap (point 5). NC09 D and its checks (23 rows), NC08 D and the figures without 2020 came after the first look.
- The first run of the avoid list stopped with an error after the first book; the three rows on the list itself are therefore in `trials.csv` twice.
- With 85 rows, about 35 of them separate rules, the best of so many worthless rules reaches t 2.1 in the middle case and about 3 in one of twenty.

## For the next agent

Do not spend time on: shapes of the news day bought at 15:30, 8-K item codes, in-session filings, peers. Open: `NC09 D` with quotes; the same question for results before the open (pre-market at 8:00 to 10:00, not looked at).

## Files

`scripts/research/search/news_clock/`: `env.sh`, `build.py` (news and day tables), `extra.py` (one pass over the minute archive), `nc.py` (statistics), `s1.py` (NC01, NC03 to NC07), `s2.py` (NC02, NC08, NC09), `s3_avoid.py` (NC10),
`s4.py`, `s5_sceptic.py` (follow-ups, replay), `trials.csv`. `build.py` needs the reduced tables of `intraday_stocks` in its scratch folder.

## Plan written BEFORE any figure was looked at (27 Dec 2026)

**Stocks.** On the day a member of the S&P 500, Nasdaq-100, S&P 400 or S&P 600 (`intraday_stocks` key table), dead companies included; price from
USD 5, median dollar volume of 20 earlier days from USD 5M; no split, spin-off or early-close day. 1 Feb 2017 to 31 Dec 2021, exits included.

**News.** 8-K filings (no amendments) with the acceptance time of the SEC, turned to New York time; a filing the SEC held over counts from 9:30 of the next session
(as the data set dates it). "News at T on session D" = public after 16:00 of the session before and before T. Earnings = item 2.02. "No filing" = none since the open of
the session before D. A press release can be older than its 8-K (up to four business days), so "no filing" means "none known at T", not "no news".

**Clock.** Decided at 10:00 or 15:30 on D; filled at the open of the bar one minute later (none within five minutes: no trade). Sold at the close of session D+3 (headline
for every idea unless stated); D, D+1 and D+5 are shown beside it, never chosen from. After the close of D returns come from `ext/us_panel` (dividends, dead companies' last payment).

**Compared with** (a) the same trade in all eligible stocks of the same list (S&P 500/Nasdaq-100, 400, 600) on the same day; (b) placebo: the same stock, same clock, on
five random sessions within 60 sessions that have no 8-K within three sessions, also less its list. **Costs:** half-spread model of `intraday_stocks` at entry and at the
close, USD 0.0035 a share a side; double beside. t clustered by day, by week as a check. "ATR" = mean true range of 14 days; "RV" = volume so far over its usual volume by that time.
"Place" = where the price stands between the day's low (0) and high (1).

| id | map | idea, cause, who pays | evidence (from memory) | variants fixed (long only) |
|---|---|---|---|---|
| NC01 | N02 | Gaps with a filing hold information and go on; gaps without one are attention and fade; late attention buyers pay | Chan 2003; Jiang, Li, Wang 2021 | decided 10:00, gap 1 ATR: A up, over its open, filing: buy; B the same without a filing (should be worse); C down without a filing: buy the return |
| NC02 | N01 | 8-K during the session (no earnings), reaction in its first 30 minutes goes on; slow readers pay | as above, small firms | bought 31 minutes after acceptance (9:30 to 15:00): A up 0.5 ATR, volume 2 times the usual for that half hour; B up 1 ATR; C as A, S&P 400 and 600 only; falls shown as mirror |
| NC03 | caller | Earnings day that gaps up, holds and closes strong goes on: large orders are not finished; one that fades does not | drift after earnings (Bernard, Thomas 1989), order splitting | 15:30, RV 2: A gap 1 ATR, over the open, place 0.8; B gap 1 ATR, under the open, place under 0.4; C up 1 ATR on the day, place 0.8, over the day's average price, gap not needed |
| NC04 | N05 | The same after 8-Ks without earnings | the same | A, B, C as NC03; table of C by item: 1.01 contracts, 5.02 managers, 7.01 and 8.01 guidance and other, repurchase text |
| NC05 | N02, N05 | The same shapes without any filing: is it the news or the shape? | Chan 2003: reversal without news | A, B, C as NC03 |
| NC06 | caller | Earnings gap down on volume that is bought back by the close: sellers absorbed | none known | gap -1 ATR: A 15:30, RV 2, over the open, place 0.8; B 10:00, RV 3, over the open; C as A, 8-K without earnings |
| NC07 | N06 | Filings after the close or on Friday evening are read late | DellaVigna, Pollet 2009 | 8-K without earnings, up 0.5 ATR at 15:30, held to D+5: A public Friday after 16:00; B after 16:00 on other days; C before the open |
| NC08 | N04 | First reporter's surprise reaches small companies of the industry late | Foster 1981; Hou 2007 | 10:00: an earnings reporter gaps up 1 ATR, RV 3, over its open; buy S&P 400/600 companies of the industry without filing and with a gap under 0.25 ATR: A all; B among the first three reporters of the industry in the quarter; C reporter is large (list 1) |
| NC09 | N03 | After-hours price after earnings over- or understates the next day; hurried traders in thin trade pay | thin | results 16:00 to 17:30, price at 18:00: A up 1 ATR bought 18:00, sold at the close of D; B down 1 ATR bought 18:00; C up 1 ATR at 18:00 and opens lower than that: bought 10:01, to D+3. Before costs (no after-hours spreads) |
| NC10 | caller | Avoid list: earnings gap down 1 ATR, RV 3, still under the open at 10:00 | IS02 C | effect on two books of the desk (12-1 momentum; US23 c, profitable and calm): A no purchase within five sessions; B holders sell at 10:01 and return after five sessions; C as A, only names down 10% |
| NC11 | own | Repurchase announced (8-K text) | Ikenberry and others 1995 | 15:31, to D+5: A all without earnings on the same day; B only if up on the day; C S&P 600 only |

Splits shown for every idea, not counted as variants and not to be chosen from: after the close against before the open, list, year. About 33 looks: the best of
33 worthless rules reaches t 2.1 in the middle case and about 3.0 in one case of twenty.

## Lead's quote check of NC09 D (27 December 2026)

Evening quotes for the seed-fixed sample of 240 trades (48 a year) were read from Alpaca's market-data service
by the lead (script and spread table in the scratch folder, not in the repository; the fetch did not see
outcomes). Window: 18:00 to 18:02 New York time on the evening, and 10:00 to 10:02 the next session.

- A two-sided quote existed in the window for 174 of 240 trades. Half-spread there: median 14.5 bp, mean 31.3,
  75th percentile 37, 90th 81; by list (median): S&P 500 10, S&P 400 30, S&P 600 38. Median quoted size at the
  smaller side: 100 shares. Next morning: median 5.6 bp, mean 8.0.
- The sample's modelled net result: 68.5 bp (t 2.5). **It sits where nobody quoted:** the 66 trades without a
  two-sided quote average 160 bp (t 2.6); the 174 with a quote average 34 bp (t 1.1), and 3 bp (t 0.1) after the
  measured evening half-spread (an upper bound on the extra cost, since the model already enters at the high of
  the first traded minute).
- Subset with a half-spread of at most 25 bp (63% of the quoted): 45 bp net, 35 bp after the half-spread
  (t 1.0, n 109).

**Verdict: dropped as a trade.** The gain is largest where there was no market to buy in, and where a market
existed the spread takes what is left. The pre-registration condition (half-spread under about 25 bp) is not met
on the mean, and the tight-spread subset is not distinguishable from zero. One look, no variant; logged in
`trials.csv`.
