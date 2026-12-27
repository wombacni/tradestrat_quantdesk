# Area `intraday`: minutes to a few days in US funds and liquid stocks

State: 26 Dec 2026, two agents done (second: the check of IN24 against the book, and IN38, IN39, IN41 to IN47). 36 ideas looked at (IN01 to IN37, number 29 not used), 415 rows in
`scripts/research/search/intraday/trials.csv`; roughly 240 of them are checks around one find (IN24, IN26, IN28),
far more than the three looks an idea is allowed; read its in-sample figures with that in mind.
Everything below is **screened, in-sample**, on data to 31 Dec 2021. Nothing from 2022 on was loaded.

## What I learned about this area (read first)

**Second agent (26 Dec 2026), read this before the six points below.** IN24 is mostly the desk's 15:40 reversal book
seen through another window and is **not a new strategy** (entry IN24, "Second agent's check"). Its status is now "not
new". IN28 is therefore a use of the existing reversal signal, not a new find (kin of `dip_overlay`). The one thing
found that is not the book again: N2 A, a breadth washout in an uptrend (entry below). The noise band is not paid more
in fear; leveraged funds only scale IN24. Six further 2 to 5 day ideas showed nothing that survives.

1. **Within the day there is almost nothing left after costs in funds and large stocks.** Lead and lag at 30 minutes,
   the same half hour repeating, night losers, gaps, midday reversion, late-day flows, data mornings, the Fed: gross
   figures of 0 to 5 bp a trade against 2 to 12 bp a round trip. End-of-day reversal in large stocks is real (1.1 bp
   against the group, t 3.7) and a tenth of its cost.
2. **The one thing that stands out is a condition, not a pattern: fear.** After a down session, the next US session
   pays well only if the VIX is above 20 (2001 to 2021: 25 bp a trade in SPY and QQQ, t 3.8) and nothing if it is
   below. After an UP session with the VIX above 20 the next session loses. Every reversal idea here (IN01, IN23, IN35)
   gets its return from those days.
3. **It is paid in the session, spread over the day, not at the open.** Filling at 09:36, 09:46 or 10:01 costs little,
   so an evening decision and an opening order are enough. No 15:40 snapshot is needed.
4. **It is about the whole US market.** Choosing among the 18 funds adds nothing (rank correlation of learned forecasts
   with the outcome: 0.00). Weakest stocks do no better than all stocks. Ridge, trees and a small network, fitted year
   by year, find the same rule and do worse than it (Sharpe 0.34, 0.22, 0.37 against 0.65 in the same years).
5. **What speaks against it:** nothing before 2001 (SPY 1994 to 2000: 0.3 bp), nothing in European and most Asian
   indices, the VIX line of 20 is one of the better ones: settings re-chosen every
   year cut the Sharpe to 0.4 to 0.5. A form without any line (exposure VIX/40) keeps 0.62 and 0.89.
6. **Traps met:** a rule that decides about the night on the same day's close (forms B and C of IN26 in `s09` looked
   great and are void; `s10` has the tradable form); a close divided by a differently scaled open (first run of IN05);
   booking a loss avoided on the wrong day (first run of IN02). All three are marked void in `trials.csv`.

## Table

Figures: net of cost, return a year on the whole account, idle money earning nothing extra. Costs a side: 1 bp SPY QQQ IWM
DIA and 2 bp other funds within the day (3 before 10:30), 2 and 5 bp at the close, stocks 5 bp (more in the morning).

| id | idea | status | headline |
|---|---|---|---|
| **IN42 (N2)** | Breadth washout in an uptrend: 8 of 9 sector funds under their 10-day mean, hold SPY 3 days | **candidate (small)** | 2001-2021, lag 1: 3.5% a year at 9% exposure, Sharpe 0.76, alpha 2.9% (t 3.0); correlation with the book 0.16 |
| IN44 (N4) | Week's end after a bad week | dropped | Sharpe 0.43 lag 1, weaker at Friday's close (0.27): the weekend cause is not there |
| IN47 (N7) | Stocks far behind bonds (month end) | interesting, not proven | B: Sharpe 0.48, alpha 1.3% (t 1.6), 308 days |
| IN41, IN43, IN45, IN46 | Sector laggards; gaps that held or failed; heavy-volume falls; defensive surge | dropped | alpha t between -3.1 and 0.8 |
| IN38 | Noise band (`intraday_band`) split by the VIX | dropped | 2.0 bp a day over 20, 0.8 at 20 or lower; both below holding the funds |
| IN39 | IN24 through leveraged funds | measurement | same Sharpe 1.0; 3x: 17.7% a year, loss -26%, worst day -11% |
| **IN24** | Session after a down session, only while the VIX is over 20 (SPY, QQQ) | **not new: the reversal book** | 2001-2021: 7.0% a year at 12% of days, Sharpe 0.75 (0.69 at double cost), alpha 4.9% (t 2.7); settings re-chosen yearly 0.38 and 0.49 |
| IN24v | The same without a line: exposure VIX/40, at most one | part of the candidate | 0.62 (2001-09) and 0.89 (2010-21); 0.54 and 0.77 at double cost; about 80 sessions a year |
| **IN28** | The same as a layer on a held index fund: twice the fund in those sessions, none after an up session in fear | **candidate (use of IN24)** | QQQ 2010-2021: 29.8% against 20.6%, loss -23% against -29%; 2004-2021 with yearly settings 19.7% against 15.8%, Sharpe 0.87 against 0.75; SPY 0.58 against 0.60 |
| IN26 | Held index, only the part that steps aside in fear | interesting, not proven | A, QQQ: Sharpe 1.29 against 1.05 (2010-21), 0.28 against 0.06 (2001-09); SPY 1.03/0.89 and 0.07/0.09 |
| IN24s | The same fear filter on the 15:40 weak-close rule, 18 funds, held a day | interesting, not proven | 12.3% a year, Sharpe 1.05 at 5 bp, but 55 of 73 points are 2020 |
| IN35 | Fear entry at the close instead of the next open | interesting, not proven | 51 bp a trade, Sharpe 0.82, 111 days, alpha t 0.8 |
| IN01 | Weak close at 15:40 on 18 other funds | interesting, not proven | 8.9% a year, Sharpe 0.65, alpha 0.3% (t 0.1); without 2020 nothing |
| IN14, IN25A | Opening gap followed to the close, big index funds | dropped | 9 bp gross 2016-21 (Sharpe 0.66, all in the second half); daily bars 2001-09 0.12, 2010-15 0.46 |
| IN02 | Index held, out from noon after a break lower | interesting, not proven | Sharpe 1.11/0.98 SPY, 1.25/1.14 QQQ, but leaving at 14:00 or 15:40 is worse than holding, and IN21 finds no afternoon effect: luck |
| IN34 | Continuation from noon after a two-sided morning | dropped | 4 to 13 bp gross, changes with the clock time, Sharpe 0.0 to 0.7 |
| IN03 | Learned model for the next session | dropped | Sharpe 0.22 to 0.37 out of fit, below the plain rule |
| IN23 | Session after any down session, 18 funds | dropped (became IN24) | 5.7 bp, Sharpe 0.30; with the VIX under 20 zero |
| IN22, IN11 | Night always held, session skipped after an up session or in bad conditions | dropped | cost eats it in SPY; QQQ 1.11 against 1.05; other conditions wrong sign |
| IN04 | Late selling paid back overnight | dropped | 6.7 bp against 7.1 on all nights |
| IN05 | Stocks ranked on the session or night part of past return | dropped | -2.4, -6.4, -3.3 points a year against all members |
| IN06, IN07 | End-of-day reversal; night losers recover in the session (stocks) | dropped | 1.1 bp (t 3.7) and 0.0 bp against the group |
| IN08, IN09 | Trend day from 11:00; last half hour after big days | dropped | 3 to 4 bp gross, Sharpe -0.1 to 0.3 |
| IN10 | VIX move out of line with the index | dropped | 0.5 bp against 2.4 on other days |
| IN12, IN20 | Lead and lag at 30 minutes; same half hour repeats | dropped | 0.0 bp against the group |
| IN13 | Buyers against sellers from signed minute volume | dropped | -0.9 and +1.7 bp against the group, t -0.7 and 1.5 |
| IN15 | Quiet range then a break (chart pattern) | dropped | 3.4 bp gross by trade, negative by day; 5 of 6 years negative |
| IN16, IN21 | Midday reversion; afternoon after a break lower | dropped | wrong sign; 0 to 2 bp |
| IN17, IN18, IN19 | Data mornings; after the Fed; month-end hour | dropped | 1 bp; -5 bp and 48 events; wrong sign |
| IN27 | VIX fund short, session or night | dropped | 18 bp session (t 1.2), 27 bp night (t 2.4) before borrow; belongs to the volatility area |
| IN30 | Weakest stocks, highest betas or weakest funds in fear | dropped | +4.8 bp against the group (t 0.8); high beta is just beta |
| IN31 | Before and after market holidays | dropped | 11 bp against 4.5, t 0.9 |
| IN32, IN33 | Holding time and time of day of the fear gain | measurement | best per unit of risk: one session; gain spread from 11:00 to the close |
| IN36 | Oil fund within the day, Wednesday stocks report | dropped | 0.8, 0.3, -1.4 bp |
| IN37 | Fear by the index's own volatility, 15 indices | measurement | US 12 to 27 bp, Europe -10 to 2, Japan and Korea 13 (t 1.5) |

## Entries

### IN42 (N2): breadth washout in an uptrend            status: candidate (small), screened in-sample
- Group:        reversal (liquidity after broad selling), conditioned on trend
- Thesis:       When nearly all sectors are under their 10-day mean while the index is above its 200-day mean, the selling is
                forced and broad rather than news about one industry; who buys is paid over the next days.
- Edge:         De-risking flows. Stops if dip buying is crowded. It is a narrower form of the old "buy the pullback".
- Evidence:     Nagel 2012 (from memory); breadth rules are mostly practitioner lore. Desk: nothing on breadth of sector funds
                (`idea_hb_breadth_dial` never tested).
- Instruments:  SPY; decided once a day, bought at the next close, held 3 days (overlapping thirds). About 24 signal days a year,
                in clusters; invested 9% of the time on average. Any account size; in Germany a UCITS S&P 500 fund.
- Data:         `ext/etf_daily`, nine sector funds and SPY (all exist since 1999, none died), 2001-2021.
- Screen:       Fixed variants A (with trend filter), B (without), C (all nine, 5 days). A: lag 1, 2 and 5 bp, T-bills from DTB3
                before BIL: 3.5% a year, volatility 4.6%, Sharpe 0.76 (0.73 at double cost), largest loss -10%, alpha 2.9%
                (t 3.0), 16 of 21 years up, best year 18%, 2001-09 0.99, 2010-21 0.66, without 2008 and 2020 0.77. B and C:
                alpha t 0.1: **the whole result needs the trend filter**.
                Plain version (SPY itself under its 10-day mean, uptrend): Sharpe 0.65, 8.3 bp a day against 15.7; difference of
                Sharpe 0.11 (-0.18 to 0.40), so breadth is not shown to beat the plain rule. Days with SPY under but breadth not
                washed: 3.4 bp a day, the level of all uptrend days (4.0); washed days: 15.7.
                Against the book (close-fill proxy 2001-21): correlation 0.16, 31% of its days shared, alpha over book and SPY 3.0%
                (t 3.1); combined Sharpe 1.02 to 1.17 (-0.12 to 0.41). Against the 1540 record 2016-21: 0.27, alpha 2.3% (t 1.3).
                Price at 15:40, filled at that close, 2016-21: Sharpe 0.51 against 0.87 for lag 1 in the same years.
- Reading:      A modest, mostly market-independent dip premium. One of 21 variants looked at in this batch, so t 3.0 is worth
                less than it looks.
- Verdict:      keep as candidate, small.
- Next step:    One form (A, lag 1), one read of 2022 on, with the plain version as the control. Or first on other markets'
                sector indices if the store has them.

### IN41 to IN47, the rest of the 2 to 5 day batch            status: dropped (IN47 interesting)
2001-2021, SPY or sector funds, lag 1, `s20_days.py`. Sharpe / alpha t:
- IN41 (N1) sector laggards over 3 days: long in uptrend 0.15 / -0.2; against SPY -0.67 / -3.1 (costs); no filter 0.30 / -0.2.
- IN43 (N3) gaps: down gap held 0.13 / -0.5; up gap held 0.20 / -0.2; down gap failed 0.03 / -1.3.
- IN44 (N4) week's end: after a bad week 2 days 0.43 / 1.2 (2001-09 0.15), 5 days 0.32 / 0.2; after a good week -0.04 / -0.7.
  Filled at Friday's close (upper bound) the bad-week form is weaker, 0.27.
- IN45 (N5) heavy-volume falls: heavy 0.13 / -0.9 against quiet 0.25 / -0.7: the opposite of the published order.
- IN46 (N6) defensives against cyclicals: 0.20 / -0.2; neutral pair -0.07 / -1.1; after a cyclical surge 0.33 / 0.8.
- IN47 (N7) stocks against bonds over 5 days: any day 0.21 / -0.2; last 8 sessions of a month 0.48 / 1.6 (308 days); mirror 0.24 / 0.5.
  Month-end rebalancing is published; if anyone takes it up, it belongs with the month-end ideas of the events area.

### IN38: the noise band in fear            status: dropped
Development daily returns of `intraday_band` (2016-2021, 1 bp), VIX of the day before. Over 20: 2.0 bp a day (t 1.0, 413
days), Sharpe within those days 0.74 (funds held 1.53). 20 or lower: 0.8 bp (t 1.1), 0.53 (0.94). Over its one-year
median: 2.0 bp, 0.82 (0.94). At double cost 0.14, -0.28, 0.17 on the whole account. No split worth a filter.

### IN39: IN24 through leveraged funds            status: measurement
July 2010 to 2021, open to close, 4 bp a side (8 at double). Plain SPY+QQQ: 5.9% a year, Sharpe 0.99, loss -10%, worst day
-3.6%. UPRO+TQQQ, whole account: 17.7%, 1.00, -26%, -11.2%, 2020 alone +130%. SSO+QLD: 11.6%, 0.97, -19%, -7.2%. A third
in UPRO+TQQQ: 6.0%, 1.00 (the plain figure again). Session return per trade 80 bp for UPRO against 81 for three times SPY,
95 for TQQQ against 101 for three times QQQ. Daily reset: bought at the open and sold the same day there is no compounding
drag, but the leverage on the session is 3 x (1 + gap) / (1 + 3 x gap): above 3 after a gap down. Fund fee and financing
are inside the prices. Leverage adds nothing per unit of risk; spreads of these funds in fear are not measured. A German
private investor cannot buy US-listed UPRO or TQQQ (PRIIPs); UCITS 3x products differ.

### IN24: the session after a down session, in fear            status: not new (was candidate)
- **Second agent's check (26 Dec 2026, `s18_book.py`, `s19_parts.py`): IN24 is largely the existing 15:40 reversal book.**
  Daily excess returns, IN24 at 2 bp a side; "equal risk" = each scaled by its own volatility of the whole period, half each;
  interval = paired block bootstrap (blocks of 20 days), difference of Sharpe.

  | against | correlation | IN24 days also in the book | share of IN24's profit on those days | Sharpe book / IN24 / both | both less book, 95% | IN24 alpha over book and SPY (t) |
  |---|---|---|---|---|---|---|
  | record `meanrev_etf_opt_1540`, 2016-21 | 0.51 | 57% | 71% | 0.80 / 1.27 / 1.19 | 0.01 to 0.77 | 4.8% (2.2) |
  | `index_reversal_live` grid, rebuilt, 2016-21 | 0.40 | 67% | 83% | 0.56 / 1.32 / 1.12 | 0.22 to 0.92 | 5.5% (2.4) |
  | record `meanrev_etf_opt` (lag 1), 2011-21 | 0.34 | 58% | 49% | 0.79 / 0.92 / 1.04 | -0.08 to 0.64 | 3.2% (1.9) |
  | close-fill proxy of the 15:40 rule, 2001-21 | 0.62 | 70% | 96% | 1.02 / 0.69 / 0.95 | -0.24 to 0.12 | 0.7% (0.4) |
  | the same, 2001-09 | 0.66 | 73% | 105% | 1.05 / 0.58 / 0.89 | -0.39 to 0.09 | -0.5% (-0.2) |

  The added value seen in 2016-21 is 2020: without that year IN24's alpha over the 15:40 record is 1.3% (t 0.6), over the grid
  1.7% (t 0.8). On IN24 days when the book is out it earns 19 and 16 bp in 2016-21 (40 and 31 days outside 2020, t under 1),
  and 2.5 bp in 2001-21 against the close-fill proxy (which cannot be traded and flatters the book, lag 0).
  **So: not a new strategy.** At most an entry variant of the book (next session only, VIX over 20), to be judged inside that family.
- Where it is paid (2016-02 to 2021, SPY and QQQ mean, bp): first half hour 7.3 (t 1.5), 10:00 to 15:00 19.6 (t 2.3), last
  hour 11.7 (t 2.1), session 38.4 (t 3.6); all other sessions 0.7, 0.4, -1.8, -0.7.

  | year | 2016 | 2018 | 2019 | 2020 | 2021 | all |
  |---|---|---|---|---|---|---|
  | sessions | 17 | 29 | 9 | 53 | 38 | 147 |
  | first half hour | -18 | 19 | 40 | 7 | 3 | 7 |
  | 10:00 to 15:00 | 37 | -11 | 31 | 24 | 26 | 20 |
  | last hour | 21 | 11 | 5 | 29 | -15 | 12 |
  | session | 40 | 19 | 76 | 59 | 15 | 38 |

  Whole session by year, 2001-21 (days: bp): 2001 87:35, 2002 91:28, 2003 46:28, 2004 4:-4, 2006 2:-9, 2007 36:-14, 2008
  91:25, 2009 64:16, 2010 60:25, 2011 56:-4, 2012 19:28, 2013 2:-38, 2014 7:-16, 2015 18:62, 2016 21:38, 2018 33:1, 2019
  9:76, 2020 66:61, 2021 43:16. (Daily bars count 2016 on a full year; the minute split starts in February.)
- Group:        reversal, volatility (pay for providing liquidity)
- Thesis:       In frightened markets the day's selling by hedgers, leveraged funds and index products overshoots; who buys
                the next morning and carries the risk through the session is paid. In calm markets nobody needs that service.
- Edge:         Sellers who must sell (volatility targets, margin calls, dealers short options). Stops when closing imbalances
                get smaller: the New York Fed reports exactly that for 2021 to 2025, so decay is the main risk.
- Evidence:     Baltussen, van Bekkum, Da 2019, "Indexing and stock market serial dependence" (read in part): index returns
                reverse since about 1999, before that they continued; a rule against it had Sharpe 0.63 (S&P 500 alone 0.67)
                before costs, and they doubt it survives costs. Nagel 2012, "Evaporating liquidity" (abstract read): the pay
                for reversal rises with the VIX. New York Fed, July 2026, "The disappearing overnight drift" (read): spread of
                closing imbalances fell from 6.5% to 2.9% after 2020. Desk: `index_reversal_live` (weak close at 15:40, held
                over night, Sharpe 0.59 from 2022, alpha not proven), `x_reversal_next_open_entry` (same idea, next open),
                `vix_spike_spy` (failed). New here: the VIX condition, session only, no night, no 15:40 price. Correlation with
                the weak-close rule 0.35; alpha over it and SPY 6.1% a year (t 2.6), 2016 to 2021.
- Rule:         Evening of day t: VIX close over 20, and the fund's session (open to close) fell by more than half its 60-day
                standard deviation. Buy at the opening auction of t+1, sell at the closing auction. SPY and QQQ, half each.
- Instruments:  SPY, QQQ (or UCITS twins in US hours); about 36 sessions a year, in clusters: none in 2017, dozens in 2008,
                2011, 2020. One decision each evening, two auction orders. Any account size. An owner who dislikes long pauses
                will not like it alone; it belongs on top of a held fund (IN28).
- Data:         `ext/etf_daily` open and close 1994 to 2021, `ext/cboe_indices` VIX, minute bars 2016 to 2021 for the fills.
- Screen:       2001-2021: 755 sessions, 24.7 bp a trade before cost (t 3.8), median 25 bp, 56% winners, worst -7.8%,
                break-even 12 bp a side; 7.0% a year, volatility 9.2%, Sharpe 0.75 (halves 0.68 and 0.99), double cost 0.69,
                largest loss -19.6%, 15 of 21 years up (losing years -0.2 to -1.5%), best year 21% of the sum. Beta 0.21, alpha
                4.9% (t 2.7). Without 2008 and 2020 0.66; without the ten best days 0.51.
                SPY alone 0.66, QQQ alone 0.73, 18 funds a 1/18 each 0.56 (2001-09 0.37, 2010-21 0.83).
                Dose: VIX 0-13 -2 bp, 13-16 -1, 16-20 -5, 20-25 -1, 25-35 +6, over 35 +22 (18 funds, 2001-21); the same after UP
                sessions: 1, -1, -4, -10, -12, +5.
                Random sessions of the same number drawn among the fear sessions beat it in 2.8% (SPY) and 0.2% (QQQ) of draws in
                2001-09 and in none of 5,000 in 2010-21.
                Fills 2016-21, SPY / QQQ: official open 29 / 48 bp, 09:36 28 / 39, 10:01 24 / 40, 09:36 to 15:56 31 / 43.
                Without a line (IN24v): exposure VIX/40, at most one, after every clear down session: 2001-09 6.3% a year, Sharpe 0.62,
                loss -17%; 2010-21 4.7%, 0.89, -7%, 11 of 12 years up; about 80 sessions a year. So the find does not hang on the
                20. It is the level that counts, not the term structure: 2010-21 VIX above VIX3M 24 bp (t 1.7), over 20 but below
                VIX3M 25 bp (t 3.5).
                Settings re-chosen each January (six VIX lines, three sizes of fall): Sharpe 0.38 SPY, 0.49 QQQ (2004-21) against
                0.61 and 0.61 with 20 and 0.5. Mean of all 18 settings 0.38 and 0.46.
- Against it:   SPY 1994-2000: 0.3 bp (275 sessions). Foreign indices in their own session: DAX -1.5 bp, CAC -1, FTSE MIB 3, Nikkei -2,
                Hang Seng 5, Korea 13, TecDAX -29; China 23 to 25 but in calm times too. It was found as the mirror of IN11 C after
                about 45 looks. Per-trade standard deviation 170 bp.
- Reading:      Most likely a real premium for carrying risk in frightened US markets, larger here than it will be in future.
                Expect a Sharpe of 0.4 to 0.5, not 0.75.
- Verdict:      (first agent) keep as candidate. Superseded: not new, see above.
- Next step:    (first agent, not advised now) Pre-register one form: I would take IN24v (no line, twice as many trades, so more chances and more power), with the
                line at 20 beside it as the second figure; SPY and QQQ, half each, 2 bp a side; one read of 2022-01-03 on. Question: is the mean session after a down session in fear above that after all other fear
                sessions, and above cost? Power: 150 sessions and a true 25 bp give t 1.8, so a clear yes is not guaranteed.
                State that `index_reversal_live` has already seen those years with a related signal.

### IN28 and IN26: the fear rule on a held index fund            status: candidate (IN28), interesting (IN26)
- Group:        market timing on top of an index holding, drawdown control
- Thesis:       Hold the fund always; while the VIX is over 20, leave out the session that follows an up session (IN26 A) and hold
                twice the fund in the session that follows a clear down session (IN28 B).
- Edge:         As IN24, and its mirror: rallies in fear are sold into the next day.
- Instruments:  QQQ or SPY; about 50 to 70 fund-sized trades a year, all at auctions, decided the evening before. The second unit is held
                within the day only (no margin interest, no gap risk). A holder in Germany pays tax on each sale of the core; the
                version without IN26 A (form A of IN28: only add, never sell the core) avoids that.
- Data:         as IN24
- Screen:       (rule / held, return over T-bills a year, Sharpe, largest loss)
                QQQ 2010-21: IN28 B 29.8 / 20.6, 1.35 / 1.05, -23 / -29; alpha 9.4% (t 3.1). IN28 A 26.7, 1.15, -25. IN26 A 23.4, 1.29, -26.
                QQQ 2001-09: IN28 B 17.7 / 1.9, 0.47 / 0.06, -46 / -70. IN26 A 7.4, 0.28, -53.
                SPY 2010-21: IN28 B 21.8 / 15.1, 1.13 / 0.89, -30 / -34. SPY 2001-09: 5.2 / 2.0, 0.20 / 0.09, -54 / -57.
                Settings re-chosen yearly, 2004-21: QQQ 19.7 / 15.8, 0.87 / 0.75, -40 / -55; SPY 11.8 / 11.3, 0.58 / 0.60, -49 / -57.
                IN26 A on other funds: Sharpe higher in 10 of 19 (2001-09) and 16 of 24 (2010-21), mean alpha t 0.5 and 1.0.
                IN26 C (in fear hold open to open only after a down session): SPY 0.24 / 0.09 and 0.91 / 0.89; QQQ 0.37 / 0.06 and
                1.16 / 1.05; difference of Sharpe 2001-21: SPY 0.09 (-0.13 to 0.33), QQQ 0.23 (-0.01 to 0.47). SPY 1994-2000: 0.87
                against 1.03 (worse). It misses rebounds: 2009 QQQ 5% against 54%.
- Reading:      Fits what the owner asked for (about the index return or more, smaller losses), and rests wholly on IN24.
- Verdict:      IN28 A/B: test together with IN24 as its use, not as a second independent find. IN26 alone: not proven.
- Next step:    In the IN24 pre-registration add one line: IN28 A on QQQ against QQQ at the same volatility.

### IN24s, IN01, IN35: weak close, bought the same day            status: interesting, not proven
- Thesis:       Funds that close near the day's low at 15:40 recover the next day. New against the desk's records: 15:40 prices for
                18 funds other than SPY and QQQ, and the VIX condition.
- Screen:       2016-2021, close to close. IN01 A: 16.6 bp a day held against 5.7 on all days (t 3.2), Sharpe 0.65 at 5 bp, 1.05 at 2 bp,
                -0.03 at 10 bp; alpha 0.3% (t 0.1); years at 2 bp 12, 7, -17, 13, 55, 15; without 2020 alpha -1.0%.
                With the VIX over 20: 51 bp a day, Sharpe 1.05 at 5 bp, 0.85 at double, alpha 5.9% (t 1.5), 240 days; 2020 gives 55 of
                73 points. With the VIX at 20 or lower: 4.8 bp, nothing. IN35 (SPY, QQQ, fall by 15:45): 51 bp to the next close,
                25 bp of it to the next morning (t 1.6).
- Reading:      The same premium as IN24 with a night on top; six years, one of them decides.
- Next step:    None of its own. If IN24 passes, compare entry at the close with entry at the next open.

### IN14 and IN25 A: the opening gap goes on            status: dropped
- Thesis:       A gap beyond one standard deviation in an index fund shows one-sided orders that continue (kin of `intraday_band`).
- Screen:       SPY QQQ IWM DIA, 2016-2021, 09:36 to 15:56: 9.1 bp gross (t 2.1, 589 days), 4.5% a year, Sharpe 0.66, double cost 0.48,
                beta 0.0; halves -0.16 and 1.37. With the VIX above its one-year median 14.4 bp, Sharpe 0.72, of which 2020 is 22 of
                27 points. The other 14 funds: 3.6 bp, negative after cost.
                Daily bars, open to close, filled at the very open that gives the signal (upper bound): 2001-09 4.0 bp (t 0.7, Sharpe
                0.12), 2010-15 7.2 bp (t 1.6, 0.46), 2016-21 5.3 bp (t 1.1, 0.28).
- Verdict:      dropped: positive in every period and uncorrelated with the market, but too small to trade on or to prove.

### IN02: index held, out after an intraday break            status: interesting, not proven
- Screen:       Down more than one standard deviation since the last close at 12:00: out until the next day's close. SPY 16.5% against
                17.6% a year, Sharpe 1.11 against 0.98, loss -26% against -34%; QQQ 23.3 / 24.5, 1.25 / 1.14, -26 / -29. At 14:00 and 15:40
                the same rule loses 19 to 25 bp per exit (Sharpe 0.67 to 1.04). A constant smaller holding of the same volatility
                has a loss of -28% and -25%.
- Reading:      One clock time of three works, and IN21 shows no afternoon continuation in SPY, QQQ or 16 other funds. Selling after a
                fall also goes against IN24.

### Dropped, with the reason in one line
- IN03 learned models: 15 features, 18 funds, yearly walk-forward 2006-2021; ridge 0.34, trees 0.22, network 0.37; correlation 0.6 to 0.7 with IN24.
- IN04 late selling: nights after a last-hour sell-off pay what all nights pay; in fear 14.4 against 11.9 bp.
- IN05 session and night parts: Russell 1000 members 2017-2021, best fifth, weekly, lag 1; no part beats holding all members.
- IN06 end-of-day reversal (Baltussen, Da, Soebhag, working paper, abstract read): exists at 1 bp in the 50 most traded stocks, costs 10.
- IN07 night losers: no recovery from 10:00 on; the published effect sits in the opening price itself (2016-2021: 0.0 bp).
- IN08, IN09: trend days and late-day flows 3 to 4 bp gross; over 2 sd smaller, not larger, which speaks against the leveraged-fund story.
- IN10 VIX residual: no information about the next session or day in 1994-2009 or 2010-2021.
- IN11, IN22, IN23: sessions after up sessions are weak (QQQ -2.5 against 8.7 bp, t -3.2, 2010-2021), too little for two auctions a day.
- IN12, IN20: zero before cost with 15,000 observations each.
- IN13 signed volume: sellers ahead of the price slightly better, all of it in 2020.
- IN15 range breaks: negative in 5 of 6 years by day.
- IN16 midday reversion: wrong sign everywhere. IN34, its mirror, moves with the clock time.
- IN17, IN18, IN19: nothing, and too few events to learn more.
- IN27 VIX fund: decay is earned at night and in the session alike; borrow and gap risk not measured here.
- IN30 cross-section in fear: 135 sessions; nothing beyond beta.
- IN31 holidays: gone or too small. IN36 oil fund: nothing.

## For the next agent: untried, in this order

1. (done, IN38: no) Instead: N2 A on a second market; month-end rebalancing (IN47) with the events area.
2. Closing imbalance as the signal behind IN24. Needs data: imbalance messages (Databento, Nasdaq and Arca imbalance feeds, paid).
3. Futures-hours versions (entry at 02:00 to 03:00 New York time). Needs data: index futures minute bars (Databento CME, paid).
4. (done, IN39) IN24 through the session on the triple funds: 2010-21 UPRO 77 bp and TQQQ 90 bp a session, 18% and 20% a year at a
   volatility of 18% and 21% (Sharpe 0.98, 0.97), flat at night; spreads of these funds in fear are not measured.
Do not spend time on: more VIX lines, more clock times, more single funds, more stock cross-sections within the day.

## Files

`scripts/research/search/intraday/`: `reduce.py` (one-time cut of minute bars to 5-minute tables, 25 funds and the 50 stocks most
traded in early 2016, ends 2021-12-31), `lib.py` (loaders with the cut, cost and statistics), `s01` to `s21` (screens, one function an
idea), `trials.csv`. Tables lie in `/private/tmp/claude-501/s/458681496549/scratchpad/search/intraday/`; rebuild in about a minute with
`PYTHONPATH=. python scripts/research/search/intraday/reduce.py funds` and `... stocks`. Run screens with `PYTHONPATH=.` and
`QUANTDESK_STORE` set.

## Plan written BEFORE any figure was looked at (26 Dec 2026, 13:50)

Variants are fixed here. T = clock time New York. "sd" = the fund's own standard deviation of that quantity over the
20 earlier sessions. Signals use prices known at T; fills are the close of the minute that starts at T.

| prior | id | idea | variants fixed before looking |
|---|---|---|---|
| 1 | IN01 | Weak-day reversal at 15:40 on 18 funds the desk has never tested with a 15:40 price (sectors, IWM, DIA, MDY, countries) | A: IBS at 15:40 < 0.2, buy at the close, sell at the next close; B: hold until IBS > 0.5, at most 5 days; C: A only where the fund also trailed SPY that day |
| 2 | IN02 | Index held, but out for a night and a day after an intraday break (less drawdown at a similar return) | QQQ and SPY, out at 12:00 (A), 14:00 (B), 15:40 (C) if down more than 1 sd since the last close, back at the next day's close |
| 3 | IN03 | A learned model on the state of 22 funds at 15:40, forecasting the next day | yearly walk-forward: ridge (A), boosted trees (B), small network (C) |
| 4 | IN04 | Late selling pressure is paid back overnight | SPY QQQ IWM DIA: move 15:00 to 15:45 below -1 sd: buy the close, sell 09:35 (A), sell the next close (B), A with VIX above its 60-day median (C) |
| 5 | IN05 | Rank stocks on the session part or the night part of the past return, hold all day | S&P 500 members with the dead names, best fifth, weekly: 12-month session return (A), 1-month night return (B), 1-month night minus session (C) |
| 6 | IN06 | End-of-day reversal in large stocks | 50 stocks, ten weakest since the last close at 15:30: sell at the close (A), next 10:00 (B), next close (C) |
| 7 | IN07 | Night losers recover in the session | ten weakest from the last close to 10:00, bought 10:00, sold 15:55: stocks (A), sector funds, three weakest (B), stocks ranked on the night only (C) |
| 8 | IN08 | Trend day: strong by 11:00, held to the close | funds up more than 0.5 sd and above the day's average price at 11:00: three strongest (A), SPY and QQQ only (B), three strongest minus SPY (C) |
| 9 | IN09 | Last half hour after a big day where leveraged funds are large | QQQ IWM SMH XBI: move to 15:30 over 1 sd (A), over 2 sd (B), traded in its direction to the close; the fade over the next day after A (C) |
| 10 | IN10 | Fear out of line with the index: VIX change not explained by the index move | residual above +1 sd: long SPY next open to close (A), next close to close (B), residual below -1 sd: out of SPY (C) |
| 11 | IN11 | Hold the night always, the session only in good conditions | SPY, QQQ: session held if VIX < 20-day mean (A), if the index > 10-day mean (B), if yesterday's session was up (C) |
| 12 | IN12 | Lead and lag at 30 minutes and over the morning | sector fund furthest behind its beta to SPY, next 30 minutes (A); behind at 11:00, held to the close (B); HYG behind SPY at 15:40, out of SPY next day (C) |
| 13 | IN13 | Buyers against sellers: signed minute volume to 15:40 | funds: signed volume high against the day's return: next day relative to SPY (A), low (B), SPY alone, two-day hold (C) |
| 14 | IN14 | The opening gap: fade or follow | gap beyond 1 sd: 09:35 to 12:00 (A), 09:35 to the close (B), gap down and above the open at 10:00, long to the close (C) |
| 15 | IN15 | Quiet range, then a break (chart pattern) | after the narrowest range of 7 days, buy the first 5-minute close above the earlier high, sell at the close (A); same after an inside day (B); A held to the next close (C) |
| 16 | IN16 | Midday distance from the day's average price reverts | at 12:00 beyond 1 sd: fade to 15:00 (A), to 15:55 (B), only after a two-sided morning (C) |
| 17 | IN17 | 08:30 data mornings: does the gap go on | payrolls and CPI days: follow the gap 09:35 to 12:00 (A), to the close (B), 10:00 to the close (C) |
| 18 | IN18 | After the Fed statement | 14:35 to the close in the direction of 14:00 to 14:30 (A), the next day against the move 14:00 to the close (B) |
| 19 | IN19 | Month-end hour | last session: 15:00 to the close against the month's stock minus bond move, SPY (A) and TLT (B) |
| 20 | IN20 | The same half hour repeats (Heston, Korajczyk, Sadka) | funds (A), stocks (B): mean of the same half hour over the 20 earlier days, ranked, gross first |

## Second agent: plan written BEFORE any figure of these was looked at (26 Dec 2026)

Development only (to 31 Dec 2021). Job 3 variants, fixed: **3a** noise band (`intraday_band` development daily
returns, `nl_results/intraday_band/dev_daily.parquet`) split by VIX of the day before: A over 20, B 20 or lower,
C over its 252-day median. **3b** IN24 session through leveraged funds, 2010-2021: A UPRO+TQQQ with the whole
account, B SSO+QLD with the whole account, C UPRO+TQQQ with a third (same exposure as 1x).

New ideas, 2 to 5 days, one decision a day. Two forms of each: daily closes 2001-2021 with lag 1 (signal through
t-1, fill close t; headline) and, where the headline is positive, price at 15:40 filled at that close 2016-2021.
"sd" = own standard deviation over the 60 earlier days. Costs a side: SPY 2 bp, sector funds 5 bp. A holding of h
days is h overlapping slices of 1/h.

| rank | id | idea, cause, evidence (from memory unless said) | variants fixed |
|---|---|---|---|
| 1 | N2 | Breadth washout: most sector funds under their 10-day mean = broad forced selling, liquidity is paid (Nagel 2012) | hold SPY: A >=8 of 9 below and SPY over its 200-day mean, 3 days; B >=8 of 9, any market, 3 days; C all 9, 5 days |
| 2 | N1 | A sector that lagged SPY over 3 days in a rising market is flow pressure, not news (desk: monthly sector reversal failed; new is the 3-day horizon) | 3-day return less SPY below -1.5 sd, hold 3: A buy the sectors, SPY over 200-day; B the same against SPY short; C A without the filter |
| 3 | N5 | A fall on heavy volume reverts more than a quiet one (Campbell, Grossman, Wang 1993) | sector funds, day down over 1 sd, hold 3: A volume over 1.5 x 20-day median; B volume not over it (comparison); C SPY alone, A |
| 4 | N4 | Weekend: after a bad week retail and margin selling spills into Monday, then reverts (Abraham, Ikenberry 1994; Lehmann 1990) | SPY, last close of the week: A after a week under -1 sd, hold 2 days; B after a week over +1 sd, 2 days; C as A, 5 days |
| 5 | N7 | Stocks far behind bonds over 5 days pulls rebalancers into stocks (Harvey, Mazzoleni, Melone 2025) | 5-day SPY less TLT below -1.5 sd, hold 3 days SPY: A; B only in the last 8 sessions of a month; C the mirror (stocks far ahead: what follows) |
| 6 | N3 | A large gap that holds is news the market still digests; one that fails is noise | SPY, gap over 1 sd of gaps, hold 3: A down gap, close over open; B up gap, close over open; C down gap, close under open |
| 7 | N6 | A surge of defensive sectors over cyclicals is a fear move that overshoots | XLP XLU XLV against XLY XLI XLK XLF, 3 days, beyond 1.5 sd, hold 3: A SPY after a defensive surge; B cyclicals less defensives after it; C SPY after a cyclical surge |
