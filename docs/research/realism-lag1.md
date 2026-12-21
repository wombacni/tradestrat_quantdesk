# Realism: the six paper-book records at lag 1

Task T1 of docs/WORKPLAN.md, 21 Dec 2026. Code: `scripts/realism_lag1.py` (reproduce with
`QUANTDESK_STORE=data/store python scripts/realism_lag1.py`, 15 seconds). Records:
`history/snapshots/local-2026-12-21-lag1/<id>/` (the 14 Dec records are untouched). Engine: `lag`
option in `quantdesk/backtest.py`, `params["lag"]` in `quantdesk/strategies/momentum_rotation.py`,
`--lag` in `scripts/research_momentum_rotation.py` and `scripts/research_meanrev_ext.py`.

## What was run

- **Lag 1** = the signal uses data through the close of t-1, the order is filled at the close of t
  (market-on-close, in by 15:50 ET), the position earns from t+1. **Lag 0** = signal and fill at
  the same close: a labelled upper bound, not tradable.
- Parameters are the FROZEN ones of each 14 Dec record (`frozen_params` over `design_answers`;
  `meanrev_etf_opt`: IBS < 0.15, exit above 0.5, no regime filter). Nothing was re-tuned. Lag 0 and
  lag 1 run the same frozen parameters on the same days, so they differ in nothing but the lag. The
  lag-0 holdout reproduces the 14 Dec holdout exactly (checked for all five rotation/reversal
  records).
- **Headline** = days with `oos` = 1 and `holdout` = 0 of the 14 Dec record (development period up
  to 2021-12-31), **holdout** = 2022-01-01 to 2026-12-11. Caution: the 14 Dec headline is a
  walk-forward path; here the frozen parameters, which were chosen on the development period,
  run through it, so the headline columns are in-sample for the parameter choice and are higher than
  the walk-forward numbers (shown in the last column). Read the lag effect as the lag-0 to lag-1
  difference; the holdout is the clean out-of-sample read (second read of the holdout, noted in
  `read_count`).
- Sharpe interval: 95% stationary block bootstrap (`validation.sharpe_ci`, 2000 resamples). DSR:
  deflated Sharpe of the headline (of the excess return over the benchmark for the rotation records)
  with the 14 Dec trial count and the trial Sharpes of the 14 Dec grids (an approximation, the same
  for both lags). `portfolio_core` DSR uses 554 trials and the component Sharpes. CAGR and max
  drawdown after 5 bp per side costs.
- `portfolio_core` = P3 (inverse volatility over the three components, `quantdesk/portfolio.py`, the
  code of `scripts/research_portfolio.py`) on the lag-0 and lag-1 frozen component paths.

## Result: headline (development period, frozen parameters)

| Record | Lag | CAGR | Sharpe [95% CI] | Max DD | IR vs benchmark [95% CI] | DSR | 14 Dec walk-forward Sharpe |
|---|---|---|---|---|---|---|---|
| mom_rot_ndx100 | 0 | 34.5% | 1.14 [0.67, 1.60] | -39% | +0.68 [+0.14, +1.22] | 0.63 | 0.90 |
| | **1** | 29.8% | 1.02 [0.59, 1.46] | -40% | +0.50 [-0.01, +0.98] | 0.38 | |
| mom_rot_sp500 | 0 | 12.4% | 0.53 [0.12, 0.97] | -69% | +0.21 [-0.19, +0.63] | 0.28 | 0.52 |
| | **1** | 15.3% | 0.62 [0.20, 1.05] | -67% | +0.33 [-0.05, +0.72] | 0.46 | |
| mom_rot_sectors | 0 | 12.5% | 0.60 [0.21, 1.01] | -49% | +0.19 [-0.18, +0.53] | 0.38 | 0.50 |
| | **1** | 11.3% | 0.54 [0.15, 0.96] | -55% | +0.13 [-0.25, +0.48] | 0.30 | |
| dual_momentum_etf | 0 | 9.1% | 0.67 [0.25, 1.19] | -34% | -0.18 [-0.78, +0.22] | 0.04 | 0.61 |
| | **1** | 9.3% | 0.67 [0.24, 1.18] | -34% | -0.17 [-0.83, +0.23] | 0.05 | |
| meanrev_etf_opt | 0 | 7.2% | 0.86 [0.36, 1.29] | -12% | -0.60 [-1.33, -0.03] | 0.93 | 0.80 |
| | **1** | 3.7% | 0.44 [-0.03, 1.09] | -20% | -0.84 [-1.37, -0.40] | 0.52 | |
| portfolio_core | 0 | 15.5% | 1.09 [0.61, 1.60] | -23% | -0.11 [-0.59, +0.35] | 0.80 | 0.97 |
| | **1** | 13.0% | 0.89 [0.42, 1.46] | -30% | -0.31 [-0.69, +0.03] | 0.73 | |

## Result: holdout 2022-01-03 to 2026-12-11 (parameters frozen before it was read)

| Record | Lag | CAGR | Sharpe [95% CI] | Max DD | IR vs benchmark [95% CI] |
|---|---|---|---|---|---|
| mom_rot_ndx100 | 0 | 26.1% | 0.75 [0.01, 1.52] | -42% | +0.63 [-0.27, +1.43] |
| | **1** | 23.5% | 0.70 [-0.12, 1.51] | -45% | +0.56 [-0.38, +1.43] |
| mom_rot_sp500 | 0 | 31.0% | 0.83 [0.04, 1.64] | -41% | +0.71 [-0.17, +1.53] |
| | **1** | 22.4% | 0.68 [-0.08, 1.46] | -42% | +0.53 [-0.27, +1.31] |
| mom_rot_sectors | 0 | 10.9% | 0.50 [-0.20, 1.24] | -35% | +0.16 [-0.63, +0.92] |
| | **1** | 12.7% | 0.56 [-0.17, 1.38] | -37% | +0.23 [-0.60, +1.01] |
| dual_momentum_etf | 0 | 6.0% | 0.51 [-0.32, 1.41] | -26% | -0.32 [-1.01, +0.33] |
| | **1** | 6.4% | 0.53 [-0.28, 1.42] | -26% | -0.30 [-0.97, +0.35] |
| meanrev_etf_opt | 0 | 7.5% | 0.87 [0.07, 1.66] | -10% | -0.22 [-1.05, +0.61] |
| | **1** | 6.0% | 0.74 [-0.09, 1.60] | -13% | -0.31 [-1.18, +0.53] |
| portfolio_core | 0 | 15.0% | 1.05 [0.17, 1.86] | -15% | +0.36 [-0.46, +1.21] |
| | **1** | 11.1% | 0.85 [0.04, 1.79] | -14% | +0.06 [-0.84, +0.92] |

The verdict of every record is unchanged at lag 1 (`no_edge`, `lags_benchmark`): none of the six had
a demonstrated edge at lag 0 either. Double-cost results are in `lag_comparison.json` per record.

## Index-ETF reversal at 15:40 ET (the way the live paper book trades)

IBS from the 1-minute bars up to 15:40 ET (high and low of the day so far, last price at 15:40),
order filled at the official close, same frozen rule (`intraday_1540.json`, `returns_1540.csv`).
Only SPY and QQQ have 1-minute bars (from 2016-01-04), so this is a two-ETF book (slot 0.25 each);
lag 0 and lag 1 are shown on the same two ETFs and days. Exposure is only 8 to 10%, so the
intervals are wide. The 15:40 and the close-based positions agree on 86% of days.

| SPY + QQQ | 2016-2021 Sharpe [95% CI] | 2016-2021 at 2x cost | 2022-2026 Sharpe [95% CI] | 2022-2026 at 2x cost |
|---|---|---|---|---|
| lag 0 (same close, not tradable) | 1.19 [0.48, 1.89] | 1.08 | 0.90 [0.15, 1.66] | 0.79 |
| lag 1 (IBS of yesterday's bar) | 0.42 [-0.18, 1.29] | 0.32 | 0.80 [-0.03, 1.62] | 0.68 |
| **15:40 intraday, filled at the close** | **0.82 [0.27, 1.39]** | 0.73 | **0.83 [0.31, 1.40]** | 0.73 |

## Verdicts

- **mom_rot_ndx100: degraded, mostly robust.** Headline Sharpe 1.14 to 1.02 and CAGR 34.5% to 29.8%;
  the headline IR interval now touches zero (-0.01) and DSR falls from 0.63 to 0.38. The holdout is
  almost unchanged (Sharpe 0.75 to 0.70). The 6-1 score skips the last 21 days, so one day of lag
  barely changes the ranking; the cost is the next-day fill on trend names.
- **mom_rot_sp500: robust to the lag.** Headline better at lag 1 (0.53 to 0.62), holdout lower (0.83
  to 0.68); differences are inside the noise of the intervals.
- **mom_rot_sectors: robust.** 0.60 to 0.54 headline, 0.50 to 0.56 holdout.
- **dual_momentum_etf: robust.** Sharpe 0.67 and 0.67; 0.51 and 0.53.
- **meanrev_etf_opt: the edge depends on the same-close fill.** IBS uses today's high, low and close;
  with yesterday's bar the headline Sharpe halves (0.86 to 0.44, interval includes zero, DSR 0.93 to
  0.52). The 15:40 intraday rule recovers most of it (SPY and QQQ: 0.82 against 1.19 at lag 0 and
  0.42 at lag 1 in 2016-2021; 0.83 against 0.90 in 2022-2026), and its interval stays above zero in
  both windows. So the live rule keeps a real part of the edge, but the same-close number overstates it (by about
  a third in 2016-2021, 8% in the holdout).
- **portfolio_core: degraded.** Headline Sharpe 1.09 to 0.89, holdout 1.05 to 0.85, IR vs SPY in the
  holdout +0.36 to +0.06; driven by the reversal leg (its lag-1 Sharpe is half). Still `lags_benchmark`.

## The live paper book (quantdesk/paper.py): which price each book uses

`cmd_trade` runs at 15:38 ET (cron `38 19/20 * * 1-5`, window 12 to 25 minutes before the close,
MOC cutoff 15:50). It takes an Alpaca snapshot per symbol (`latestTrade.p`, `dailyBar.h/l`, IEX
feed) and uses daily history only through yesterday (`TradeEnv.close`: SIP daily bars up to
t-1, adjusted, plus today's row = the 15:38 last trade). Nothing after about 15:38 is used, so the
signals are causal and implementable. Per book:

| Book | Price it uses at 15:38 | Fully implementable? |
|---|---|---|
| meanrev_etf_opt (SPY, QQQ, IWM, DIA) | IBS from the IEX snapshot: last trade, day high, day low so far | Yes, and it is the rule of the 15:40 variant above. Caveats: IEX high/low and last trade cover only IEX volume, not the tape (config comment), so IBS can differ from the SIP-based backtest; IWM and DIA have no 1-minute history to test it |
| mom_rot_ndx100 | Score 6-1 = close[t-21] / close[t-126] from yesterday's adjusted daily bars; today's 15:38 price is not in the score (only in the 52-week-high leaders list) | Yes |
| mom_rot_sp500 | Same 6-1 score; weights 1 / 63-day volatility whose last return includes the 15:38 price | Yes |
| mom_rot_sectors | mom_6 = close[t] / close[t-126] with close[t] = the 15:38 last trade | Yes; the backtest used the official close, the live price differs by 22 minutes of noise |
| dual_momentum_etf | voladj_12 and the 126-day test against T-bills (rate known at the previous close) with close[t] = the 15:38 last trade | Yes, same remark |
| portfolio_core | Runs its three components inside the sleeve, so the component prices above; weights at month end from component returns through t-1 | Yes |

Findings and fixes needed (paper.py not changed):

1. **The model book is not implementable for the reversal.** `replay_model` computes IBS from the
   day's official close, high and low (Yahoo daily bars after the close), i.e. lag 0. The Alpaca book
   uses the 15:38 values. The model-book NAV of `meanrev_etf_opt` therefore carries the same-close
   advantage (about a third of the Sharpe) and will run ahead of the Alpaca book by design. Fix:
   label the model book as "same-close upper bound", or record the 15:38 IBS inputs each day
   (the trade job already has them) and replay from those.
2. **IEX against SIP.** Log the day's IEX-based IBS next to a SIP-based IBS (history feed, from
   15:55 on) for SPY and QQQ for a few weeks; if they disagree on more than a few percent of days
   the free feed is not good enough for the reversal book (a paid feed is the alternative).
3. **Rotation research at lag 0 for the ETF-rotation books.** `mom_rot_sectors` and
   `dual_momentum_etf` trade the 15:38 price against research at the official close; the lag-1
   results show no sensitivity, so no change is needed; the price at 15:40 cannot be backtested
   without 1-minute bars for the sector ETFs.
4. The momentum stock books are insensitive to the last 22 minutes by construction (21-day skip),
   no fix.

## Caveats

- Frozen parameters were chosen on the development period; headline columns are therefore
  in-sample for that choice (the 14 Dec walk-forward Sharpe is the out-of-sample reference) and the
  holdout is read a second time.
- The deflated Sharpe uses the 14 Dec trial Sharpes (lag-0 grids) for both lags: indicative.
- The 15:40 variant covers SPY and QQQ only and is a two-ETF book; costs 2 bp per side.
