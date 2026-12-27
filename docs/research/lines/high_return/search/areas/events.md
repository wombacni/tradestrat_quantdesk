# Area `events`: event-driven and calendar strategies (US stocks and funds)

Everything here is **screened, in-sample, development period only** (nothing after 2021-12-31 was computed). Code and
trials: `scripts/research/search/events/` (`evlib.py` shared code; `batch1.py`, `batch2.py`, `batch3.py` screens, variants
fixed in the docstrings before the run; `batch4.py`; second pass: `scrutiny_ev20.py`, `scrutiny_ev25.py`, `batch5.py`, `batch5_history.py`; third pass: `batch6.py`; `trials.csv` holds every look, 261 rows). Run with `QUANTDESK_STORE` set; `EV_SCRATCH` is a scratch folder in which
`batch1.py` keeps a reduced 8-K table (built on first use).

## Read this first: what was learned about this area (26 Dec 2026)

1. **Single-stock events in stocks a private investor can trade paid nothing in 2016-2021.** 18 event families, stocks with at
   least USD 5M a day, dead names included, bought one close after the news, against the equal weight of their size group:
   no book beats its group with t 2 after cost. Do not spend more time on
   8-K item codes, insider clusters, dividend changes, splits, share counts, index deletions, peers or late reporters
   without new information (the text of the news, estimates, deal terms).
2. **Flows on a known calendar in long government bonds are the exception** (`ev20`, `ev17`), strong only since 2009.
3. **The market's own calendar of earnings news** (`ev25`) is the second find: a rule on the whole market.
4. Traps met: stocks that had stopped trading stayed in the book as dead weight (fixed; first `ev01`/`ev04` rows void);
   event means and calendar-time books disagree when events bunch after crashes (insiders, March 2020): trust the book;
   the desk's daily store holds survivors only, so Nasdaq-100 deletions looked like +743 bp and are +200 bp (t 0.4) with dead
   names; `t` below for events is clustered by month.
5. More looks than three were taken at `ev17`, `ev20`, `ev25` (sub-periods, replications, the plain comparison) and `ev06`
   (replication): now 13, 29, 32 and 11 rows in `trials.csv`, the checks of the second pass included. A test must count them.
6. **Second pass (26 Dec 2026).** Both candidates were attacked: `ev25` stands as a published market-timing rule whose gain over the market at
   the same exposure is 2.2 points a year (t 2.8, not significant since 2000); `ev20` keeps a Sharpe ratio of roughly 0.4 to 0.8 instead of 1.05
   once the looks are counted, and about half of it is the known month-end effect. See the "Scrutiny" blocks.
7. **Calendar effects in funds** (17 ideas, 50 variants, `ev36` to `ev53`): of 50 looks about 2 or 3 pass t 2 by luck; 9 did, and only one
   survived older data and a placebo (`ev38`, small companies in the last week of June). Most effects are smaller than 10 bp of cost a round trip.
8. **Third pass (26 Dec 2026): seven published ideas from `literature.md`, 17 looks, no new candidate.** Three were true out-of-sample looks for a paper:
   the FOMC cycle (`ev57`) is reproduced to the paper's end (t 4.0) and then turns negative (t -1.7); routine against opportunistic insiders (`ev56`) keeps the right order but the
   purchases worth following earn nothing; beta on announcement days (`ev58`) is gone. The samples of the other papers already contain all or most of 2016-2021, so those looks are no independent evidence.
9. **Data found:** `ext/index_changes_zenodo/raw/S&P 500 Composition Changes 1970 - 2023.xlsx` has the true announcement day of nearly every S&P 500 change since 2000
   (`ev24` had used the quarterly rule date only). Dividend **payment** dates exist in the store only from the second quarter of 2020.

| id | idea | status | headline figure (development, net, lag 1) |
|---|---|---|---|
| ev25 | Newsy-month rule: market or T-bills | **candidate**, modest | 1937-2021: 10.6% a year, Sharpe 0.63, largest loss -34%; market 10.4%, 0.51, -55%; +2.2 points over the market at the same exposure (t 2.8; since 2000 t 1.2) |
| ev20 | Bond calendar: TLT from the 30-year auction to month end | **candidate**, figure optimistic | 2009-2021: 12.2%, Sharpe 1.05 (0.4 to 0.8 after counting looks), -13%; TLT held 4.5%, 0.34, -23%. Not present before 2009 |
| ev38 | Small against large companies in the week of the Russell reconstitution | screened, interesting | +52 bp a year in 5 sessions 2004-2021 (t 2.2), +114 bp 1984-2003 (t 3.5); one trade a year |
| ev17 | Out of long Treasuries in the week before 30-year auctions | screened, interesting (part of ev20) | 2002-2021: 8.6%, 0.63 against 6.7%, 0.45; alpha t 2.4 |
| ev35 | Switch: TLT from auction to month end, SPY in the rest | screened, interesting (uses ev20) | 2009-2021: 20.1%, 1.17, -27%; SPY 15.9%, 0.89, -34%; 60/40 12.2%, 1.18, -20% |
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
| ev21 | Month end in credit funds | dropped | LQD alpha 0.8% (t 0.9), EMB 2.2% (t 1.9, mostly 2008-09), HYG 0.2% |
| ev22 | Overnight only in GLD, SLV, EEM | dropped | GLD 3.9% net at 1 bp, -1.2% at 2 bp; negative after 2013 |
| ev23 | 20-session rebound after forced index selling | dropped | +16 and +21 bp (t 0.1) |
| ev24 | S&P 500 additions, announcement to effective day | dropped | +90 bp (t 0.9); since 2013 +26 bp |
| ev34 | Newsy months across 48 industries | dropped | +0.9 to 1.9% a year gross (t 0.9 to 1.5), nothing after 10 bp; plain momentum does better |
| ev49 | Winter half-year (November to April) | interesting, not proven | SPY +215 bp per winter above its average (t 1.4), 17 country funds +445 (t 2.3); US 1927-1992 +180 (t 1.1) |
| ev43 | Quarterly refunding weeks in TLT | screened, part of ev17 and ev20 | 5 sessions before -52 bp (t -2.4), 10 after +90 (t 2.1); other auctions +51 after (t 1.4) |
| ev41 | Commodity funds in their roll window | dropped | USL minus USO +46 bp a month (t 1.6), all of it in the second half; USO changed its roll in 2020 |
| ev36 | Quarter-end rebalancing, SPY against TLT | dropped | +38 bp a quarter (t 1.2), +18 net |
| ev44 | Oil sector before the driving season | dropped | XLE minus SPY +328 bp (t 1.6), second half -15; UGA t 0.5; XOP minus XLE t 2.8, 1.5 after its beta |
| ev51 | Municipal bond reinvestment months | dropped | January +97 bp (t 1.8), second half +7; summer 0; before the tax day the opposite of the thesis |
| ev52 | Retirement deposits before the tax day | dropped | before: -2 bp; after: +94 bp (t 2.9), but -22 bp in 1955-1992 |
| ev45 | Gold before weddings and Christmas | dropped | September -103 bp, with November -61; January and February +295 (t 1.8) |
| ev46 | Retailers before Thanksgiving | dropped | XRT +61 bp (t 0.5), XLY +61 (t 1.3) |
| ev48 | Japan's new financial year | dropped | EWJ minus EFA in April -195 bp (t -2.6), the opposite of the thesis |
| ev37 | Days around VIX settlement and option expiry | dropped | +7 bp before settlement (t 0.6), -11 the week after expiry (t -1.0), -28 after quarterly expiry (t -1.3) |
| ev42 | Treasuries on jobs, CPI and Fed days | dropped | TLT -3 bp, IEF 0 (608 days) |
| ev39 | Day before and after holidays | dropped | SPY +4 bp (t 0.7), IWM +8 (t 0.9), below cost |
| ev40 | Tax-loss rebound in small-company funds | dropped | IWM minus SPY -40 bp (t -1.0), January +12 (t 0.2) |
| ev47 | Lunar New Year in Asian funds | dropped | -17 bp before (t -0.7), -36 after |
| ev53 | Pay-day savings on the 15th | dropped | SPY +10 bp (t 1.0), second half 0; IWM +1 |
| ev57 | FOMC cycle: hold in even weeks | dropped, refuted after its sample | 1994-2016: +10.0 against -2.6 bp a day (t 4.0); 2017-2021: +0.8 against +12.6 (t -1.7) |
| ev54 | S&P 500 additions: direct against migration from the S&P 400 | dropped; avoid rule | direct +153 bp (t 0.9), -13 without Tesla; migrations -100 bp (t -1.8) to the effective close |
| ev55 | Announcement premium of early reporters | dropped | expected week +6 bp per event (t 0.5), late reporters +12; actual week (not tradable) +19 (t 1.4) |
| ev56 | Opportunistic insiders, routine ones removed | dropped | +2 bp next month (t 0.1); routine purchases -58 (t -2.1) |
| ev58 | High beta on announcement days | dropped | SPHB minus SPLV +5 bp on 422 days (t 0.8), cost 20 bp |
| ev59 | Month-end forced-sale losers bought back | dropped | +21 bp (t 0.4), all losers +11 (t 0.5) |
| ev60 | Market days with large dividend payments | needs data | payment dates only from 2020Q2; counts only, no return looked at |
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
  ([abstract](https://ideas.repec.org/a/oup/rfinst/v38y2025i6p1730-1782..html), first pass: from memory. The second pass read the
  working paper of 3 Dec 2021, [96 pages](https://fnce.wharton.upenn.edu/wp-content/uploads/2022/07/Paper4_Guo.pdf); the published version was not read). Knowledge base: no entry. The closest failed relatives are plain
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
  the paper, it is no independent evidence. Other regions, 1996-2021 (US months used, not the paper's: see Scrutiny): Europe t 1.2, Japan 1.3, Asia-Pacific 0.7, all with the
  right sign, none significant; North America 3.1 is the same data.
- **Scrutiny (second pass, `scrutiny_ev25.py`, 12 more looks, the rule unchanged):**
  - *The paper's rule and claims.* US market (CRSP) 1926-2021, monthly; the market's return on the sum of the last four newsy-month returns: slope +0.129 (t 4.8)
    in the other months, lower by 0.232 (t -4.9) in newsy months; after 1974 the difference is -0.176 (t -3.1). Its strategy: signal minus its expanding mean, sign turned
    for newsy months, times a coefficient estimated on the past; long **and short**, about market neutral; Sharpe 0.44, alpha 0.75% a month (t 4.3), without costs.
  - *What was coded instead:* long only; in or out by the lowest third of the signal's own past (the paper has no threshold, the weight is proportional); the
    signal divided by its past deviation; 60 + 60 months of start-up; T-bills when out; a session's delay and 5 bp. The signal and the sign rule are the paper's.
    The threshold and the long-only form are the desk's, so the 0.63 is not a figure of the paper.
  - *The paper's own rule on our data (one look):* Sharpe 0.34 monthly before cost (0.44 in the paper; our file starts later because of the start-up), 0.36 with a session's delay and cost,
    alpha 6.2% a year at the market's volatility (t 3.5); by era 0.30, 0.55, 0.30 (alpha t 1.6, 3.0, 1.8).
  - *Abroad* the paper calls the first **two** months of a quarter newsy, because companies there report later. The first pass used the US months. With the paper's months
    the difference (paper: negative) is Europe t -1.2, Japan -3.5, Asia-Pacific -0.7.
  - *What the rule is made of.* In the market 68% of the time, the same in newsy and other months, spread over all calendar months (out 26% to 39%). Against the market at
    68% exposure all the time: +2.2 points a year (t 2.8); 1937-69 +1.5 (t 1.3), 1970-99 +3.2 (t 2.2), 2000-21 +2.1 (t 1.2). 1.8 of the points come from the other months (trend), 0.7
    from newsy months (reversal: in 5.5 bp a day, out 1.8, t 1.4).
  - *Trend in disguise?* No: beside the market and the 12-month trend rule the alpha is still 2.3% a year (t 2.7), since 2000 1.6% (t 0.9). Placebo calendars
    (newsy = February, May, ... or March, June, ...): -0.9 points against the same exposure both times. The calendar matters, as the paper says.
  - *Counting looks:* alpha t 3.1 times about 30 looks is a corrected p of 0.05. The rest of the evidence is the paper's own sample. What happened after it (2022 on) is locked and not known here.
  - *Left:* real timing, not only holding less, worth about 2 points a year at 68% exposure, unproven since 2000. Most of the smaller loss (-55% to -34%) is exposure: -40% at constant 68%.
- Verdict: keep as candidate with modest expectations. It fits the owner's wish (market-like return, less loss).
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
  The auction day adds 3.0 points a year (t 2.1) to the plain "second half of the month" version.
- **Scrutiny (second pass, `scrutiny_ev20.py`, the rule unchanged):**
  - *Known in advance?* Yes. All 154 auctions 2009-2021 were announced at least 5 days (3 sessions) before, median 7 days; they fall on session 5 to 10 of the month. All but one closed at 13:00.
  - *Two separate books, 2009-2021, 5 bp a side:*

    | book | exposure | above T-bills | Sharpe (double cost) | alpha to TLT (t) | Sharpe 2009-14, 2015-21 |
    |---|---|---|---|---|---|
    | A, both parts | 61% | 11.7% | 1.05 (0.94) | 8.9% (4.6) | 1.32, 0.80 |
    | auction to the sixth-last close | 37% | 5.0% | 0.56 (0.43) | 3.2% (1.8) | 0.72, 0.42 |
    | last five sessions (`tsy_eom`) | 24% | 4.9% | 0.74 (0.55) | 3.9% (2.6) | 0.85, 0.62 |

    Half of the return is the known month-end effect, which fell from 0.71 to 0.44 when `tsy_eom` was read to 2026. The new half has no significant alpha of its own (since 2015 t 0.8).
  - *Start year:* 1.05 from 2009, 0.96 from 2011, 0.86 from 2013, 0.80 from 2015, 0.76 from 2016. No single year carries it (0.93 to 1.14 with one year left out).
  - *Why only since 2009?* There was nothing monthly to trade: two auctions a year in 2006-08; a reopening was added in February 2009 and monthly auctions in May 2009
    (Treasury statements, search summary), USD 129 bn in 2009, 168 bn in 2010-15, 296 bn in 2021. Fed buying and tighter dealer balance sheets began in the same years, so the cause cannot be told apart. The start was chosen with this knowledge.
  - *Falsification:* 20-year auctions (monthly since May 2020, 21 cases): -2 bp in the five sessions before, +3 after (t 0.1): no effect, but little power and inside the
    rule's window. The 10-year auctions with IEF (first pass) gave alpha 1.4% (t 2.0) and nothing before the auction. The auction story holds for one bond only.
  - *Counting looks:* standard error of the Sharpe ratio 0.28 (13 years). The best of N worthless rules would show 0.52 (N 20, own looks), 0.61 (N 42, with ev17 and these checks), 0.78 (N 245, the area);
    1.05 minus that is 0.53, 0.44, 0.27. Multiplying the p-value by N instead gives 0.82, 0.76, 0.58. The looks overlap, so the truth lies between: **0.4 to 0.8 survives**, and less if the fall since 2015 goes on.
  - *What the owner would do each month:* buy TLT with an order for the close on the day of the 30-year auction (result at 13:00, order in by 15:50 New York), sell with an order for the close on the
    last session, hold a T-bill fund between. 24 orders a year, no signal, no choice. Cost about 1.2% a year at 5 bp a side; quoted half-spreads of such funds are nearer 1 bp. A European UCITS version closes before the auction ends, so it would be bought a day later (not tested).
- Verdict: keep as candidate, still the strongest figure of this area and a natural partner to a stock book: 50% this and 50% ev25,
  2009-2021: 12.4% a year, Sharpe 1.39, largest loss -17%; 60/40 held: 12.5%, 1.18, -20%.
- Next step: pre-register A and the plain version, TLT, one read of 2022-2026 (the month-end part of 2019-2026 has been read by
  `tsy_eom`; the auction part has not). The one question: is the
  return from auction to month end above the return of the rest of the month? Report the auction part and the last five sessions apart. Outside check: German and Japanese auction dates
  (public, not in the store).

## Interesting, not proven

### ev38: Small companies into the Russell reconstitution            status: screened, interesting
- Group: event, flows. Thesis: on the last Friday of June index funds must trade the new Russell lists at one close; dealers and funds build small-company positions in the days before.
- Edge: paid by index funds that may not trade early. It stops when more money goes ahead of them. From memory, no paper read; `idea_w4_06` (single-stock index effect) was rejected from the literature, the fund view is new.
- Instruments: IWM bought, SPY sold short (or IWM instead of SPY for that week); two orders per leg and year.
- Screen (3 variants, 2004-2021, 18 cases): IWM minus SPY, five sessions to the reconstitution close +52 bp (net +32), t 2.2, 78% up, halves +47 and +48; without the two best +24. Five sessions
  after: -40 bp (t -1.2). From 1 June: +86 bp (t 2.1). Less its market beta: +69 bp (t 3.7).
- Older years, not looked at before: French small minus large, last five sessions of June 1984-2003: +114 bp (t 3.5); the whole of June +101 (t 1.3). Placebo, the other three quarter ends:
  +47 bp in 1984-2003 (t 2.4), +1 bp in 2004-2021 (t 0.0). June is different; part of the older figure was a general quarter-end effect.
- Reading: a real-looking flow effect of about 0.3 points a year. A side trade or a tilt for an account that holds stock funds anyway, not a strategy.
- Next step: no test of its own (one case a year; since 2026 FTSE Russell planned a second reconstitution in November, from memory: check, it would double the cases).

### ev49: Winter half-year            status: screened, not proven
- Bouman and Jacobsen 2002 (from memory): stocks earn their premium from November to April; stated cause: less risk is taken in the holiday months. Weak cause.
- Screen: excess return per winter beyond the average for as many days: SPY 1993-2021 +215 bp (t 1.4), 17 country funds 1996-2021 +445 (t 2.3; halves +525, +371), SPY minus IEF +206 (t 0.8). US
  market 1927-1992 +180 (t 1.1). A stock-winter, bond-summer switch adds nothing provable. The relative `season_sectors` lost its spread after 2018.
- Next step: none; two switches a year is also slower than the owner wants.

### ev17: Out of long Treasuries in the five sessions to a 30-year auction            status: screened
- Thesis, edge, data: as ev20; the half without the month end. TLT except in these weeks.
- Screen: TLT 2002-2021: pre-auction days -5.6 bp, others +4.6 (t of difference -2.8; -2.3 without month-end days); rule 8.6%,
  Sharpe 0.63 against 6.7%, 0.45; alpha 2.8% (t 2.4); 2002-11 and 2012-21 alike (-8.6 and -4.6 bp). Independent years 1985-2002
  (computed bond): -3.5 against +4.9 bp (t -1.9). Refunding months (Feb, May, Aug, Nov) -51 bp per auction, others -15.
  IEF before 10-year auctions: nothing (alpha -0.1%). One bad year: 2014, -11 points.
- Verdict: the auction half is the only part with support before 2009. Use inside ev20, not alone.

### ev35: Stock-bond switch on the bond calendar            status: screened, interesting
- SPY from the start of the month to the close of the 30-year auction day, TLT from there to the last close, always invested, two
  trades of the full account a month, 5 bp a side and leg.
- Screen (one variant): 2009-2021 20.1% a year, Sharpe 1.17, largest loss -27%; SPY 15.9%, 0.89, -34%; 60/40 12.2%, 1.18, -20%.
  2009-14: 25.9%, 1.42; 2015-21: 15.4%, 0.93 against SPY 14.8%, 0.83 and 60/40 1.07.
- Reading: the timing of SPY adds nothing (SPY alone in its part 0.62, in the other part 0.46); the whole gain is ev20. Not better
  than 60/40 for the risk taken, but more return without leverage. A way to use ev20, not a new find.
- Next step: no test of its own; a second read-out of an ev20 test.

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
- **ev34 Newsy months across industries.** Quiet months only: +1.4 to 2.9% a year gross (t 1.2 to 2.7), which is industry momentum;
  plain 12-month momentum +2.3 to 5.2% with a third of the turnover.
- **ev23, ev24 Short-run index effects:** gone.

Second pass, funds (`batch5.py`; causes and windows in its docstring; count = occurrences to 2021; figures in the table):

- **ev36 Quarter-end rebalancing** (balanced funds sell the winner; 76 quarters): right sign, t 1.2, no better after large moves (31), pressure does not come back. `stockbond_flow` had failed at month ends.
- **ev37 Settlement days** (dealers' hedges expire; 213 VIX, 347 option, 116 quarterly expiries): the "weak week after expiry" is there with t -1.0 and gone in the second half.
- **ev39 Holidays** (short sellers cover; 251 days): right sign, 4 to 8 bp, below cost.
- **ev40 Year end in small companies** (tax selling ends; 21 years): the rebound of single losers (`ev16`) does not show in IWM or IWC.
- **ev41 Commodity roll** (forced sale of the near contract; 168 to 188 months): t 1.6 at best, from the second half only; needs a short in USO.
- **ev42 Announcement days in Treasuries** (premium for bearing the news; 608 days): zero.
- **ev43 Refunding weeks** (58): larger than at other auctions, both ways; already inside ev17 and ev20, no rule of its own.
- **ev44 Oil sector, February to April** (refineries; 23 years): lives before 2010; XOP minus XLE is partly market risk.
- **ev45 Gold** (wedding season; 17 years): wrong sign. **ev46 Retailers** (holiday attention; 16 to 23): t 0.5 to 1.3. **ev47 Lunar New Year** (20): wrong sign.
- **ev48 Japan in April** (new financial year; 20): significant with the wrong sign, so the cause is refuted; not turned round.
- **ev51 Municipal bonds** (coupons reinvested; 14 years): January lives in 2008-2014. **ev52 Tax day** (29): what looked like a find after the tax day failed in 1955-1992. **ev53 Pay day** (347): nothing.
- Not screened again because the knowledge base has them: month-end stock and bond flows (`stockbond_flow`), expiry week, turn of the month, jobs and CPI days in SPY, winter sectors.

## Third pass: published ideas (`batch6.py`, variants fixed in its docstring; 26 Dec 2026)

"Out of sample" means: years after the data of the paper. How each source was read is stated; none was read cover to cover.

### ev57 (LT23): FOMC cycle, stocks in even weeks            status: dropped, the paper's pattern did not continue
- Thesis and payer: news and leaks from the Fed come in a two-week rhythm; paid by holders who sell before the news. Cieslak, Morse, Vissing-Jorgensen, Journal of Finance 2019: definition and
  tables read in the authors' [draft](http://www.stern.nyu.edu/sites/default/files/assets/documents/cycle_paper_cieslak_morse_vissingjorgensen.pdf) (data 1994-2013); the published version's data to 2016 are from a summary.
- Rule as published: day 0 is the scheduled meeting; week 0 = weekdays -1 to 3, then 9-13, 19-23, 29-33. US market (French), 5 bp a side, about 50 trades a year.
- **Out of sample, 2017-2021 (589 days in):** in +0.8 bp a day, out +12.6 (t of the difference -1.7); -1.5% a year above T-bills against 17.8% for the market; alpha -8.6% (t -1.8); no year of the five
  clearly positive (+1, -24, -4, -12, -20 bp). Week 0 alone: -10.2 against +10.3 bp (t -2.1). March 2020 is only one of these years.
- Paper's years 1994-2016 on our data: +10.0 against -2.6 bp (t 4.0), 9.2% a year above T-bills, Sharpe 0.69 against 0.44. So the coding is right and the pattern is what stopped.
- Reading: a clean example of a published calendar pattern with t 4 that did not live on. Not turned round. The brief `idea_t13` ("found after the fact") was right.

### ev54 (LT10): S&P 500 additions, direct against migration            status: dropped; an avoid rule at most
- Thesis and payer: index funds must buy a direct addition; a stock coming from the S&P 400 is sold by mid-cap funds at the same time. Vijh and Wang 2022, Financial Management
  ([paper](https://www.biz.uiowa.edu/faculty/avijh/SP_1.pdf), samples and Table 2 read): 2016-20, three days around the news: direct +4.2%, migrations -2.5%. Greenwood and Sammon: only a search summary
  (NBER and Harvard copies refused automated reading). **Not out of sample:** the paper's data run to 2020; new here is only the tradable fill.
- Count 2016-2021: 135 changes, 130 in the panel, 107 with a known day and 60 sessions of history (spin-offs out): 33 direct, 74 migrations. Median 3 sessions between fill and effective close.
- Screen, bought at the close after the announcement evening, against SPY: direct +153 bp (t 0.9), median +24, **-13 without Tesla**; against the large-stock group +144 (t 0.9). Migrations -100 bp (t -1.8; against
  the group -114, t -2.3; plus in 2019 and 2020). Migrations bought at the effective close, 6 sessions: +35 bp (t 0.7; paper +96), against the group +61 (t 1.3).
- Reading: the jump is gone before a private investor can buy. The one usable thing: do not buy a stock promoted from the S&P 400 between the news and the effective day.

### ev55 (LT01): announcement premium of the early reporters            status: dropped
- Thesis and payer: the first reports of a season tell about the whole economy, so holders are paid for that risk by those who sell before the report. Gutierrez and Pfiffer, working paper of 31 Aug 2024
  ([text](https://rogutierrez.net/files/Earnings-AnnPrem_Aug2024.pdf), pages 1-14 and Tables 1 and 5 read): 0.42% in the report week for the first half of reporters, 2009-22 0.30% (large 0.11, small 0.43), late ones nothing.
  **Not out of sample:** its data run to early 2022.
- Rule: calendar-quarter companies, report 15 to 60 days after quarter end, week of the EXPECTED report (last year's day + 364; right in 58% of cases), first half of the season, bought at the last close before the week, sold at its last close.
- Screen, 48 initial weeks, 12,290 events, against the size group: +5.6 bp (t 0.5; large +1, small +13), book -1.6 points a year (t -1.3). Late reporters (control, 8,472): +12.4 (t 0.8), so the order is wrong.
  By the actual week, as in the paper (needs the future): +18.9 bp (t 1.4; large +8, small +35), about half to two thirds of the paper's figure.
- Reading: part of the published figure is there, but it sits in small stocks and mostly goes when the week must be guessed; the rest is below 10 to 30 bp of cost. Not run: early reports as a forecast for the market in the
  late weeks (24 seasons, no power); for industry peers see `ev13`.

### ev56 (LT12): opportunistic insiders only            status: dropped
- Thesis: insiders who buy in the same month every year say nothing, the others know something; paid by those who treat all filings alike. Cohen, Malloy, Pomorski, Journal of Finance 2012 (abstract and a
  [summary](http://corpgov.law.harvard.edu/2012/02/03/decoding-inside-information/): 0.82% a month value weighted). The exact definition was read in the appendix of
  [Biggerstaff, Cicero, Wintoki](https://www.economics.utoronto.ca/index.php/index/research/downloadSeminarFile/12189). **Out of sample:** all of 2016-2021 lies after publication. New against `ev02`: the routine traders are removed.
- Screen, officers and directors with trades in each of the three years before: opportunistic purchases held the next month +1.8 bp (1,592 events, t 0.1), book -2.4 points a year (t -0.7); held 126 sessions
  +164 bp (t 0.7), median -199, book +0.7 (t 0.3; most of it 2020). Routine purchases (control) -58 bp (1,031 events, t -2.1), book -6.4 points (t -2.2).
- Reading: the paper's order survives, its profit does not: the gap comes from the routine buyers lagging, not from the informed ones leading.

### ev58 (LT24): high beta on announcement days            status: dropped
- Savor and Wilson, JFE 2014 ([draft of June 2013](https://faculty.wharton.upenn.edu/wp-content/uploads/2013/06/draft20130612pp-full.pdf), introduction read; data to 2011): one unit of beta earned 10.3 bp on inflation, jobs and Fed days, -1.5 on others.
- **Out of sample, 2012-2021, 422 days** (CPI, PPI, jobs, scheduled Fed days): SPHB minus SPLV +4.6 bp (t 0.8) against +1.8 on other days; against the other days +15 in 2012-16, -10 in 2017-21; a round trip costs 20 bp. SPY +3.6 bp on the days, +6.9 on the others.

### ev59 (LT27): month-end losers bought back            status: dropped
- Nathan, Suominen, Tasa 2026, not opened here (the scout read the appendix, which itself finds little). Large stocks, held from T-3 to T+3, 59 months 2017-2021: ten losers sold hardest +21 bp (t 0.4), all losers +11 (t 0.5),
  winners -16 (t -0.7). Right order, no edge.

### ev60 (LT02): market days with large dividend payments            status: needs data
- Hartzmark and Solomon ([draft of 24 Oct 2021](https://www.acem.sjtu.edu.cn/sffs/2021w/pdfs/1.pdf), pages 1-15 and Table II read; journal version AER 2025 not read): the market earns 4.8 bp more (t 3.3) when that day's or the day before's payments are among the top
  50 of the past 252 days, 12.8 bp (t 3.0) for the top 5, 1926 to 2018; paid by whoever sells to the reinvestors.
- **Counts only.** Payment dates in the action feed: none in 2016-2018, 2 to 13% in 2019, 37% in 2020Q1, all from 2020Q2. Before that `process_date` is the ex-date. The delisted-stock file and the SEC file have none (the latter says so itself).
  The ranking needs a year of history, so only half of 2021 would be left; one year at 2021's volatility has a standard error of 11 bp against an effect of 5.
- Next step: payment dates 1993-2021 (CRSP `paydt`, or a paid dividend feed). The published rule needs about 100 days a year in the market; at 2 to 4 bp a round trip most of 5 bp is lost, so it is an overlay question for a book that trades anyway.

Literature entries without data, not started: LT22 (dated headlines), LT25 (single preferred shares). LT08 belongs to the portfolio area.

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

1. ev20 and ev25 have been attacked and are ready for the lead's decision: no more looks at them on the development period. For ev25 the clean question is
   the country panel with the paper's months (first two of each quarter newsy).
2. Fund calendars are done: 17 ideas gave one small side trade. Another list of dates will mostly find chance.
3. Worth a look: gilt, Bund and JGB auction dates (needs data), the corporate issuance calendar, index dividend payment days (reinvestment; needs payment dates and weights).
4. Not worth a look: more single-stock event codes on 2016-2021 without the text of the news.
5. The published ideas assigned to this area are done (third pass). What is left needs data: dividend payment dates (`ev60`), headlines, deal terms.

## Frozen form proposed for ev20

Proposal for the lead; nothing was run for it.

- **Rule.** Long at the close of the day of each auction of a nominal Treasury bond with an original term of 30 years (new issues and reopenings, no TIPS); sold at the last close of the same month; T-bills on all
  other days. A month without such an auction: T-bills. No signal, no parameter. The auction day is taken from the Treasury's announcement (at least 3 sessions ahead in 2009-2021); if an auction is moved, the day known on
  the evening before counts. Auction closes at 13:00, order for the close in by 15:50 New York, so the fill on the same day is realistic (state it, since it is not lag 1 in form).
- **Instruments.** TLT, total return, against the T-bill rate. 5 bp a side; 10 bp beside. Full weight, no leverage, no volatility sizing.
- **Period.** 2022-01-03 to the last session available, one read. Development figures (2009-2021) stand as reported above.
- **Comparison.** TLT held all the time at the rule's own average exposure in the period, the rest in T-bills. Beside it, information only: the plain version (session 11 to month end), and the two parts as own books:
  auction close to the sixth-last close, and the last five sessions.
- **Single claim.** The rule's net daily return is above that of the comparison: mean difference above zero, one-sided, t of at least 1.65 (Newey-West, 20 lags).
- **Refuted if** the difference is zero or negative, **or** the auction part alone earns no more per day than the days outside the window. Between the two: not proven, no paper book.
- **Power.** At the development strength (alpha t 4.6 in 13 years) five years would give a t near 2.9; at 60% of it about 1.7, a coin toss. After the count of looks the lower figure is the honest expectation.
- **Not blind.** (1) The last five sessions of the month were read by the desk's `tsy_eom` for TLT and IEF from 2019 to December 2026 (locked Sharpe 0.44): the month-end part is not a new test and may not carry the claim, hence the
  second refutation condition. (2) The large fall of long bonds in 2022-2023 is general knowledge; the comparison at equal exposure removes most of its effect, not all. (3) The start in 2009, the window and the fund were chosen with development data seen (29 looks).
  Blind is only the stretch from the auction to the sixth-last session, 2022 on.
- **Check before freezing:** that the auction file covers 2022 to today with announcement days; count, do not compute returns.

## Frozen form proposed for ev25

Proposal for the lead; nothing was run for it.

- **Rule.** At the end of month t: S = sum of the total returns of the US market in the last four newsy months (January, April, July, October) completed by then. z = (S minus the mean of all monthly values of S so far) / their standard
  deviation (at least 60 months). If month t+1 is itself newsy, z changes its sign. In the market in month t+1 if more than one third of all earlier values of z (at least 60) are below the present one; else T-bills. All past
  values from July 1926 on; nothing is re-estimated otherwise. Order for the close of the first session of month t+1 (one session of delay).
- **Instruments.** Signal and record: the US market of the French library (value weighted, total return) and its T-bill rate. Traded: SPY or a UCITS fund on a broad US index. 5 bp a side; 10 bp beside.
- **Period.** 2022-01-03 to the last month available, one read.
- **Comparison.** The market held all the time at a constant 68% (the rule's exposure in 1937-2021, fixed now), the rest in T-bills. Not the market itself, which the rule need not beat. Information only: the 12-month trend rule and the
  rule's gain by newsy and other months.
- **Single claim.** The rule's net return is above that of the comparison (mean daily difference above zero, one-sided, t of at least 1.65, 20 lags).
- **Refuted if** the difference is negative and the slope of the market's monthly return on z is negative too. Anything else is "not proven".
- **Power: too low to decide.** +2.2 points a year had t 2.8 in 85 years, so five years give an expected t near 0.7; even if the rule is as good as in the past, the claim would pass about one time in six and the difference would be
  negative one time in four. A read now would spend the locked years for little. Proposal: freeze the rule, do not read, and let it run forward as a record; or pre-register the paper's slope on a panel of countries with its own months abroad (first two of
  each quarter newsy) as the claim instead: more observations, though markets move together.
- **Not blind.** (1) The paper's sample (US to 2021) is the development sample: the 1926-2021 figures confirm the paper and prove nothing new. (2) The US market of 2022-2026 has been read by many of the desk's tests, and its path is general
  knowledge (fall in 2022, rise after); the rule's own positions in those years were never computed. (3) The lowest-third threshold and the long-only form are the desk's, chosen in development (32 looks). (4) Regions outside the US were looked at for 1996-2021, both month definitions.
