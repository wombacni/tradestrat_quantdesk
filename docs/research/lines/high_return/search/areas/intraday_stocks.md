# Area `intraday_stocks`: day trades in single US stocks, from minute bars

State: 27 Dec 2026, one agent. 12 ideas, 98 rows in `scripts/research/search/intraday_stocks/trials.csv`. **No candidate.** Everything is
**screened, in-sample**, February 2017 to December 2021; nothing from 2022 on was loaded. The plan, fixed before any figure, is at the end.

## What I learned about this area (read first)

1. **The famous opening-range result can be rebuilt, and it rests on the fill and the cost.** With the published fill and a commission only, our
   data give a Sharpe of 2.7 against the published 2.8. With the measured half-spread the same trades lose 6 bp each. If the order goes in once the break is
   seen, three quarters of the gain before costs is gone within a minute.
2. **Costs in the first minutes are the wall.** A round trip in a stock in play costs 16 bp on average (5 to 7 bp in the last half hour). The best
   long rule here earned 13 bp before costs (t 0.9), the usual one -4 to +4.
3. **No long rule passes.** All figures that stand out are on the short side: earnings gaps that keep falling, surges sold short.
4. **The best short figure cannot be traded as shown.** It comes from stocks already down 10% that day, where US rules allow a short sale
   only above the best bid. For a buyer it is a warning: do not buy such a stock on the day of the fall.
5. **Trap met: a placebo with hindsight.** Random entries drawn only on days on which the signal came later earned 11 to 30 bp a trade, because those
   days are known to have moved the right way. Averaged over ALL selected days they earned -3 to 4. Draw random times after the signal, or on all days.
6. **A minute bar does not say what came first.** In 40% of the opening-range entries the entry bar also touches the stop; in 78% of those the bar cannot
   say whether before or after. That alone moves the result from +12 to -2 bp a trade before costs.

## Table

Per trade in bp; "gross" before, "net" after the half-spread on both sides; t with errors clustered by day. Book: at most 20 trades a day, 1/20 of the account each.

| id | idea | status | trades a year | gross (t) | net (t) | net, double cost |
|---|---|---|---|---|---|---|
| **IS01** | Opening range, stocks in play: published fill, stop from the next bar, long and short | replication; **dropped** | 4,027 | 10.1 (7.3) | -5.9 (-4.2) | -21.9 |
| IS01 B | the same, next bar's open, long only | dropped | 2,070 | 4.5 (2.1) | -11.4 (-5.3) | -27.2 |
| **IS02 C** | Earnings gap down of 1 ATR, still falling at 10:00, sold short to the close | **interesting, not proven, not tradable as shown** | 303 | 26.6 (2.8) | 16.1 (1.7) | 5.7 |
| IS02 A | Gap up that held, bought at 10:01 (on earnings days) | dropped | 554 (303) | 0.3 (6.7, t 0.9) | -10.3 (-4.2) | -20.9 (-15.0) |
| IS02 B | Gap down that turned, bought; gap up that turned, sold short | dropped | 449; 460 | 0.7; 18.3 (2.5) | -10.2; 7.6 (1.0) | -21.2; -3.2 |
| IS12 | Sudden fall within five minutes bought; surge sold short, to the close | dropped | 1,796; 1,851 | -4.2; 13.9 (3.1) | -14.1; 4.0 (0.9) | -24.1; -5.9 |
| IS10 | Busy stock that rises in a falling market | dropped | 298 | 13.2 (0.9) | 2.3 (0.2) | -8.7 |
| IS06 | Day's largest losers into the close | dropped | 5,038 | -0.8 | -7.3 | -13.7 |
| IS07 | Afternoon goes on in busy stocks | dropped | 570 | 0.5 | -8.0 | -16.4 |
| IS03 | First pullback after an opening drive | dropped | 2,236 | -3.0 | -13.1 | -23.2 |
| IS05 | First half hour predicts the last | dropped | 2,679 | -2.5 | -8.6 | -14.8 |
| IS04 | Yesterday's losers bought at 9:36 | dropped | 4,999 | 1.4 | -15.4 | -32.3 |
| IS08 | Day after a high-volume breakout | dropped | 476 | -9.2 | -26.9 | -44.7 |
| IS09 | Lunch-hour return to the average price | dropped | 1,284 | -2.2 | -9.8 | -17.3 |
| IS11 | Learned model at 10:00, 20 best | dropped | 3,082 | 4.2 (1.1) | -6.7 | -17.5 |

## Entries

### IS01: opening-range breakout on stocks in play            status: dropped (replication)
- Group:        momentum within the day
- Thesis:       News takes longer than minutes to be absorbed; the busiest openings go on in the direction of the first five minutes.
- Evidence:     Zarattini, Barbon, Aziz 2024, 7,000 stocks, 2016 to 2023, top 20: total 1,600%, Sharpe 2.81, alpha 36% a year (abstract and authors'
                page read). The full text could not be opened. Its rules here (stop 0.10 ATR, 1M shares a day, ATR over USD 0.50, commission USD 0.0035 a share,
                no spread, up to four times the capital) are **from memory** and partly from QuantConnect's write-up. Desk: `orb_in_play` (Nasdaq-100, Tier C).
- **Not a test:** our years lie inside theirs. Our stocks are the S&P 1500 and Nasdaq-100 of the day, dead ones included, not 7,000.
- Selected:     20 a day, RV 3.1, USD 104M traded a day, price USD 54, ATR 2.7% (medians); 80% break; 17% had earnings.
- Screen:       Long and short, bp a trade. Win rate 16%, median trade -25 bp.

  | what happens in the entry bar | gross | commission only: net, Sharpe | plus 1 cent a side | half-spread |
  |---|---|---|---|---|
  | A stop works from the next bar on | 10.1 | 8.3, **2.69** | 3.1, 1.00 | **-5.9**, -1.90 |
  | A stopped there where the bar shows it | 11.6 | 9.8, 3.23 | 4.6, 1.51 | -4.4, -1.45 |
  | A stopped there whenever the bar touches the stop (worst case) | -2.4 | -4.2, -1.67 | -9.4, -3.74 | -18.9, -7.45 |
  | B next bar's open after the break is seen | 2.5 | 0.7, 0.24 | not run | -13.5 |

                With their sizing (1% at risk, up to four times the capital): 67% a year, Sharpe 2.70, total 2,142% at commission only; 25% and 1.0 at one cent more;
                -47% at the half-spread; B +5.5% at commission only, -108% at the half-spread (simple sums).
                Break-even cost a side: 5 bp for A, 1.3 bp for B. Measured half-spread at 9:35: median 9 bp in the cost sample, 12 in names with RV over 3.
                The half-spread may be too hard on A: a stop order triggers on a trade that is often already at the ask. The one-cent column is the kind reading.
- First minute: from 10.1 (published fill) to 2.5 one bar later: 75% of the gross gain. Two bars later nothing more is lost.
- Sides (net):  A where the bar shows it: long -3.1 (t -1.3), short -5.8. B: long -11.4, short -15.7. C (stop 0.50 ATR): long gross 2.3, net -10.6; short -18.0.
- Placebo:      random entry minute, same direction and stop, all selected days: 3.2 bp gross (t 4.1), more than B. So the break adds nothing once it is seen; the
                small gain belongs to the choice of stock and the tight stop. Least busy names, long: A -1.6 gross, B -3.2.
- By year:      gross A 7, 14, 7, 10, 11; B long 2, -2, 0, 12, 10 (2017 to 2021).
- By group:     net, A where the bar shows it / B: USD 5 to 20 -1.2 / -19.3; 20 to 60 -4.6 / -13.1; over 60 -5.1 / -12.2. Under USD 50M a day -3.9 / -18.4 (gross 22.5, cost 26);
                over 200M -0.9 / -8.6. No group is positive after the half-spread with both sides together. Long only: A +16.3 at USD 5 to 20 (243 a year), B -1.2 there.
- Wider list:   every name of the archive (26% outside the lists, chosen with hindsight): Sharpe 2.80 at commission only, -1.89 at the half-spread. Same picture.
- Verdict:      dropped. The claim is reproduced under its own assumptions and does not survive a measured spread or a one-minute delay.
- Not shown:    smaller and newer companies outside the S&P 1500; whether resting orders get better prices than the half-spread. Needs data: trades and quotes
                around the break (Alpaca serves them; nothing was pulled).
- Owner's day:  about 16 orders between 15:35 and 15:45 German time, each with a stop, half of them short; only a program could do it. Size is no
                limit (USD 5,000 a trade against USD 100M a day); price is.

### IS02: gaps with news and volume            status: C short interesting, not proven; the rest dropped
- Group:        event, momentum within the day
- Thesis:       After bad results holders sell through the day; who waits at 10:00 still sees the larger part.
- Evidence:     drift after earnings (from memory), weaker since 2000. Desk: `earn_reaction`, `earn_react_intraday` (weeks, long side).
- Rule C short: earnings before the open or the evening before; opening gap at least 1 ATR down; RV to 10:00 at least 3; price under its open at 10:00. Sold short 10:01, bought back at the close.
- Screen:       1,478 trades, 303 a year: gross 26.6 bp (t 2.8), less the market 24.1 (t 2.9), cost 10.5, net 16.1 (t 1.7), double cost 5.7; 2.4% a year on the account, Sharpe 0.77;
                gross by year 51, 19, 16, 8, 34. At 10:00 sharp 25.8: nothing is lost in the first minute. Random later entries: 11.0. No earnings session, same rule: -3.0.
                Without the best 1% of trades net 4.3 (t 0.5).
- **Where it sits:** down 10% or more by 10:00 (525 trades): gross 72.4 (t 3.6), net 59.2 (t 2.9), by year 151, 54, 80, 13, 47. All others (953): gross 1.4, net -7.6.
                From a fall of 10% on, the US short-sale rule (Rule 201, from memory) allows short sales only above the best bid, that day and the next. The fill at 10:01 assumed here is then not available;
                a waiting order is filled mostly when the price turns up. This cut was made after the first look, one of twelve.
- Gap table:    size and volume of the gap alone say nothing: 35 cells, 10:01 to the close less the day's mean; the largest t is -3.0 (up 0.5 to 1 ATR on thin volume: -7 bp, under its cost), then -2.2 (down over 2 ATR, RV over 5: -17 bp).
- Reading:      one of about 90 looks, so a t of 2.8 before costs is roughly what luck can give; the split at 10% makes economic sense (sellers without short sellers' competition), but it is not proven.
- Owner:        short sales need a margin account and borrowable shares. As a rule for buyers it costs nothing: do not buy an earnings loser that is down 10% before its close.
- Next step:    only if the owner wants a short rule: one form (down 10%, short 10:01 to the close), one read of 2022 on, with quotes for the fill above the bid. Or puts (needs option data).

### IS12: sudden moves within five minutes            status: dropped
- Falls of 0.5 ATR bought: 1.3 bp after 30 minutes, -4.2 to the close. The signal bar's close would have given 4.7: the bounce is over within the first minute.
- Surges sold short: 6.7 after 30 minutes (t 2.8), 13.9 to the close (t 3.1; random later entries 4.5), net -5.4 and 4.0 (t 0.9). Gross by year 13, 6, 3, 41, 11; without March and April 2020 9.6. Falls or surges of 1 ATR: about 200 a year, t under 1.5.
- Cost is probably understated here: spreads widen in such minutes. Short only.

### Dropped, with the reason in one line
- IS03 first pullback: buying the pullback -3.0 bp gross, 60 minutes -1.9, without volume -2.6; buying every such drive at 10:01 -6.2. Short 3.8 against 8.8 for the plain drive.
- IS04 yesterday's move: losers 1.4 gross from 9:36, winners sold short 3.7, losers overnight 5.8 against 8.1 for other stocks. Table less the day's mean: sessions after a fall of 0.5 to 2 ATR +3, after a rise of 0.5 to 1 ATR -2; nights after a rise over 2 ATR +7, session -4. Right sign, a fifth of the cost.
- IS05 first half hour and last half hour: the wrong sign in single stocks (long -2.5, t -2.1), also with high volume (-3.2) and with the move to 15:30 (-2.1). Cost 6.
- IS06 losers into the close: -0.8 from 15:31, 1.8 from 14:01, 4.8 to the next morning (others 7.5). Winners sold short 3.3 (t 3.4) against a cost of 6.3.
- IS07 afternoon in busy stocks: 0.5 from 12:01, -1.5 from 14:01; short 0.6 and 1.2.
- IS08 day after a breakout: -9.2, -4.4 and -14.4 gross. The second-day buyer pays.
- IS09 lunch hour: quiet names under their average price -2.2; short side 4.9 to 14:00, 6.6 to the close (t 1.9), net -0.5, most of it 2020.
- IS10 strong in a falling market: 13.2 gross (t 0.9), less SPY 7.8, net 2.3; 2021 decides.
- IS11 learned model, 22 features, volatility-neutral target, each year from the years before: rank correlation 0.019 (trees), 0.017 (ridge); the 20 best 4.2 and 0.1 bp gross, cost 11 to 17.

## Costs and data

- Half-spread fitted on 5,759 of the desk's quotes, 2018 to 2021 (`x_cost_check`), by time, turnover, price, volatility and opening volume (R2 0.75). It is a mean, not a median, because a rule
  pays the mean. In names with RV over 3 it is too low at 9:35 (14 against 18.5 measured, 62 readings), so opening rules are treated kindly.
- `check.py` replays random stock-days bar by bar in a plain loop: 1 difference in 1,646 (a rounding tie).
- 1.3% of the member days have no bars. Mid and small caps start in February 2017. Early closes, split and spin-off days are left out.
- Changed after the plan: the fixed placebos of IS01, IS03 and IS08 had hindsight (point 5) and were replaced by random entries on all days (IS01) or the plain form (IS03). A first run of IS01 with missing costs was
  overwritten in `trials.csv`; same variants, same gross figures. For the clock rules the comparison is other stocks of the day; random later entries only for IS02 C.

## For the next agent

Do not spend time on: more opening-range settings, clock times, volume floors, or long rules within the day in the S&P 1500. Costs of 6 to 16 bp a round trip against gross gains of 0 to 5 leave no room.
Open, and all need data: IS02 C with quotes or options; the opening range with trades and quotes and with companies outside the S&P 1500. Within the store, holding times of one to five days after such events are the more
promising direction, because the same cost is spread over a larger move.

## Files

`scripts/research/search/intraday_stocks/`: `reduce.py` (one row per stock and day, two parts of 5 minutes each), `check.py`, `lib.py` (members, costs, statistics; run once after `reduce.py`), `s01_orb.py`, `s01b_path.py`,
`s01c_report.py` (IS01), `s02_clock.py`, `s03_paths.py`, `s04_model.py`, `s05_checks.py`, `trials.csv`. Tables lie in the scratch folder (1.4 GB) and can be rebuilt.

## Plan written BEFORE any figure was looked at (27 Dec 2026)

**Data.** `ext/alpaca_minutes`, whole tape, cut at 2021-12-31 in the reader. Stocks: on the day a member of the S&P 500, Nasdaq-100,
S&P 400 or S&P 600 (lists as known that day), dead companies included; 1 Feb 2017 to 31 Dec 2021 (the archive holds mid
and small caps that were members from February 2017 on). Early closes, split days with doubt, spin-off days: no trade.
Price at least USD 5. Rules other than the opening range: median of 20 earlier days at least USD 20M traded a day.

**Clock.** A decision at time T knows bars that ended by T. Clock rules rank many stocks, so they are filled at the open of the bar that
starts one minute AFTER T (F1); the open of the bar at T (F0) is shown to see what the first minute holds. Rules that wait for a price
in one stock are filled at the open of the bar after the signal bar; one bar later beside it. No bar within five minutes: no trade.
Stops: filled at the stop or at the bar's open if that is worse. Exit at the last regular bar's close.

**Costs.** Half-spread a side by stock, day and time, fitted on the desk's own quotes of 2018 to 2021 (`cost_check`), double beside it.
Day trade against zero, and against placebos: the same stock-days with a random entry time after the selection; other stocks of the same day,
same clock, same liquidity third. "ATR" = mean true range of the 14 earlier days. "RV" = volume so far today over its mean by that
time on the 14 earlier days. Long only is the headline; shorts apart. At most 20 positions a day, each 1/20 of the account.

| rank | id | idea | cause and who pays | evidence | variants fixed |
|---|---|---|---|---|---|
| 1 | IS01 | Opening-range breakout, stocks in play | news takes longer than minutes; late buyers and stopped-out shorts pay | Zarattini, Barbon, Aziz 2024 (abstract read, rules from memory and QuantConnect's write-up): Sharpe 2.8. Desk: `orb_in_play`, Nasdaq-100 only, Tier C | top 20 by RV at 9:35, RV over 1, 1M shares a day, ATR over USD 0.50, direction of the first five minutes, stop 0.10 ATR: A resting stop order at the range's edge (the paper's fill); B next bar's open after the break is seen; C as B, stop 0.50 ATR |
| 2 | IS02 | Large gap on news: goes on or fades | slow reading of news, or overshoot by hurried buyers | drift after earnings (Bernard, Thomas; from memory), weaker since 2000 (Martineau 2022) | gap at least 1 ATR, RV to 10:00 at least 3: A gap up and price over the open at 10:00, buy to the close (short mirror); B gap down and price over the open at 10:00, buy to the close (short mirror); C as A, earnings sessions only |
| 3 | IS06 | Largest losers of the day into the close | day traders and funds must be flat; shorts cover | Baltussen, Da, Soebhag (abstract): reversal in the last half hour. Desk IN06: 1 bp in the 50 largest | 20 largest losers in ATR: A bought 15:31 to the close; B 14:01 to the close; C 15:51 to the next 9:36 |
| 4 | IS12 | Sudden drop within five minutes | someone sells in a hurry, the buyer is paid for liquidity | Nagel 2012; short-term reversal papers (from memory) | fall over 5 minutes, 10:00 to 15:00, first of the day: A 0.5 ATR, held 30 minutes; B 0.5 ATR to the close; C 1.0 ATR, 30 minutes (short mirror: surges) |
| 5 | IS07 | Afternoon goes on in busy stocks | large orders are worked over the whole day | Heston, Korajczyk, Sadka 2010; desk `band_stocks`: nothing in large stocks | RV at least 3, up at least 0.5 ATR, in the top fifth of the day's range: A 12:01 to the close; B 14:01 to the close (short mirror) |
| 6 | IS03 | First pullback after an opening drive | those who missed the move buy the dip | trading books only | move from the open to 10:00 at least 0.5 ATR, RV at least 2; pullback of a quarter to a half; first 5-minute close over the 5-minute high before; stop under the pullback: A to the close; B 60 minutes; C as A without the volume condition |
| 7 | IS05 | First half hour predicts the last, per stock | late informed or rebalancing orders the same way | Gao and others 2018 on SPY; one unpublished paper on single stocks (search summary). Desk: nothing in SPY and QQQ | bought at 15:31 to the close: A 20 largest moves in ATR from the last close to 10:00, in their direction; B the same with RV at least 3; C 20 largest moves from the last close to 15:30, in their direction |
| 8 | IS04 | Yesterday's move, split into night and session | attention buying at the open, paid back in the session | Lou, Polk, Skouras 2019; Berkman and others 2012 (from memory). Desk IN05, IN07: nothing | 20 stocks by yesterday's return in ATR: A largest losers bought 9:36 to the close; B largest winners sold short 9:36 to the close (long mirror shown); C losers bought at the close of the day after, held to 9:36 |
| 9 | IS08 | The day after a high-volume breakout | second-day buyers | trading books; desk: breakouts over days earn nothing | close over the 60-day high, volume 3 times normal, up at least 1 ATR: A next day 9:36 to the close; B only if over the last close at 10:00; C after a break of the breakout day's high |
| 10 | IS09 | Lunch-hour return to the day's average price | impatient orders in thin trading | practitioners; desk IN16 wrong sign in funds | 12:00, at least 0.5 ATR under the average price: A RV under 1.5, 12:01 to 14:00; B the same to the close; C RV at least 3 (short mirror) |
| 11 | IS10 | Busy stock that rises while the market falls | a buyer who does not care about the market | the owner's own reading of charts | 10:30, SPY down 0.3% since its open, stock up 0.5 ATR since its open, RV at least 2: A 10:31 to the close; B the same less SPY (short mirror) |
| 12 | IS11 | Learned model on the state at 10:00 | any mix of the above | none asked for | return 10:01 to the close less the mean of the day; walk forward by year (2019, 2020, 2021): A trees; B ridge; 20 best a day |
