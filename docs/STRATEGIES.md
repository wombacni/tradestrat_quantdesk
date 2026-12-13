# Strategies

All strategies share one contract: given prices up to the close of day *t*, return target weights
(fractions of capital, negative = short). The backtester holds those weights over day *t+1* and
charges `cost_bps` on every unit of turnover. Parameters live in `config/strategies.yaml`.

---

## 1. Pairs trading (`quantdesk/strategies/pairs.py`)

**Idea.** Two securities driven by the same economics (KO/PEP, XOM/CVX, V/MA, EWA/EWC, HD/LOW)
drift apart temporarily and then converge. Buy the cheap leg, short the rich leg, wait.

**Mechanics.**
1. Hedge ratio β: rolling OLS slope of log(A) on log(B) over `hedge_lookback` (120d).
2. Spread = log(A) − β·log(B); z-score over `z_lookback` (60d).
3. **Cointegration gate:** an Engle-Granger test over `coint_lookback` (252d), refreshed monthly.
   New trades only while p < `coint_pvalue`. This is what separates a pair from two correlated
   stocks.
4. Enter at |z| > 2, exit at |z| < 0.5, stop at |z| > 4 or after `max_hold_days`.
5. Equal capital per pair, legs sized 1 : β, so each pair is roughly market neutral.

**Diagnostics on the dashboard:** current z, β, cointegration p-value, half-life of mean
reversion (from an AR(1) fit on the spread), open position, trade count, P&L per pair, the z-score
chart with entry/exit bands.

**Half-life filter.** The spread's mean-reversion half-life (from an AR(1) / Ornstein-Uhlenbeck fit,
re-estimated monthly) must lie between `min_half_life` and `max_half_life` days. Too fast is noise,
too slow ties up capital beyond the holding limit (Avellaneda & Lee 2010).

**Research basis.** Gatev, Goetzmann & Rouwenhorst (2006, RFS): ~11% a year 1962-2002, the
benchmark study. Do & Faff (2010, FAJ): profits fell after 2002 but survive in turbulent markets
and within industries. Rad, Low & Faff (2016, QF): distance, cointegration and copula methods
compared; cointegration holds up best in volatile periods. Krauss (2017, JES) surveys the field.

**Known weaknesses / next steps.**
- Hand-picked pairs carry hindsight. Next: automated screening within sectors, re-run yearly,
  with out-of-sample evaluation.
- Rolling OLS β lags regime changes. Next: Kalman-filter β.
- Pairs break permanently (mergers, business-model shifts). The stop and the cointegration gate
  limit damage, but do not prevent it.
- On the local store (2006-2026, see 1b) it made 5 round trips in 20 years, Sharpe -0.04: the
  combined entry gate almost never opens. Kept for comparison; 1b replaces it.

---

## 1b. Pairs with discovery (`quantdesk/strategies/pairs_auto.py`)

Two configured strategies of the family `pairs_auto`: **`pairs_coint`** (cointegration
selection) and **`pairs_distance`** (the Gatev distance baseline).

**Idea.** Let the data choose the pairs, from information available at the time, and fix
everything about a pair when it is chosen, so the spread can only "revert" when the prices
actually converge. Formation 12 months, trading 6 months (Gatev, Goetzmann & Rouwenhorst
2006).

**Mechanics.**
1. **Schedule.** A new portfolio is formed at every month end (`step_months: 1`, Gatev's
   staggered overlapping portfolios: six live at a time, each with 1/6 of the capital;
   `step_months: 6` = one portfolio at a time). Formation window: the 12 calendar months up to
   the formation date F; trading window: the next 6 months.
2. **Candidates at F.** Local store: point-in-time S&P 500 members on F (raw close ≥ $5, median
   dollar volume ≥ $5M over the window), curated ETFs (config/data.yaml) grouped by the theme
   headers of that list, and share-class twins derived from `extra_tickers` (GOOG/GOOGL,
   BRK-A/BRK-B, ...). Complete price history over the formation window. Stock pairs only
   within a sector (today's iShares classification). Daily Yahoo build and synthetic data: the
   `groups` in config (the tickers the job already downloads), no price or liquidity filter.
3. **Selection, cointegration (`method: coint`).** Per group, a pre-filter on the correlation
   of daily log returns (≥ 0.5, at most 200 pairs per group) keeps the tests tractable (about
   1,900 per date). Engle-Granger on log prices (OLS of the alphabetically first leg on the
   second, ADF with one lagged difference, MacKinnon p-value; matches statsmodels' `coint`),
   then **Benjamini-Hochberg FDR at 5%** across all tests of that date (`selection: tstat` with
   `t_threshold` is the alternative). Survivors need a formation half-life of 2-40 days, a
   hedge ratio β of 0.2-5 and a spread sigma of at least 20 bp per unit of gross (drops index
   trackers whose spread cannot pay for its round trip). Ranked by the t-statistic, top
   `max_pairs`.
4. **Selection, distance (`method: distance`).** Prices normalised to 1 at the start of the
   formation window; pairs ranked by the sum of squared deviations; same sigma floor.
5. **Trading.** Hedge ratio, spread mean and sigma come from the formation window and stay
   fixed. Spread = log A − β log B − α (coint) or A/A_F − B/B_F (distance, mean 0). Enter at
   |z| ≥ `entry_z`, exit when z is back within `exit_z` of the mean, time stop after
   `time_stop_hl_mult` × formation half-life (coint; the distance baseline has none, as in
   Gatev, `max_hold_days` is available), optional `stop_z` (off). A pair that hit a time or z
   stop is not re-opened in the same window. Everything closes at the end of the window; a leg
   without a price closes the pair at the last available price.
6. **Sizing.** Committed capital: each portfolio has `max_pairs` equal slots, unused slots stay
   in cash. A trade puts 2 × slot gross into its legs (1 : β in dollars, 1 : 1 for distance)
   and then holds the shares, so the weights move only with prices. Gross capped at 2.
7. **Speed.** The per-date statistics (candidates, tests, β, sigma, half-life) do not depend on
   the trading parameters and are cached, so a grid over entry, exit, FDR level and slot count
   reuses them. On the local store (946 tickers, 312 formation dates, 2000-2026): about 9 s
   for the first run, then about 0.5 s per parameter set including the backtest.

**Research grid** (`research.grid`). coint: entry_z {1.5, 2, 2.5} × max_pairs {10, 20, 40} ×
fdr_alpha {5%, 10%} × exit_z {0, 0.5} = 36; distance: entry_z × max_pairs × exit_z = 18.

### Results on the local store (run 13 Dec 2026, `history/snapshots/local-2026-12/`)

Yahoo daily data 2000-2026, returns from 2001; walk-forward with an **expanding** training
window (3-year burn-in, 1-year test windows, out of sample 2004-2026), plateau selection,
switch cost scaled by gross. Costs 5 bp per unit of turnover and double (10 bp). Deflated
Sharpe counts the grid plus five reported variants (coint 41, distance 23 trials).

| | coint 5 bp | coint 10 bp | distance 5 bp | distance 10 bp | old 5 pairs 5 bp |
|---|---|---|---|---|---|
| Walk-forward OOS Sharpe | **0.35** | 0.11 | −0.26 | −0.61 | −0.04 (2006-26) |
| 95% bootstrap CI | [0.02, 0.71] | [−0.23, 0.40] | [−0.65, 0.05] | [−1.08, −0.30] | |
| P(Sharpe ≤ 0) | 0.019 | 0.25 | 0.95 | 1.00 | |
| OOS CAGR | 0.13% | 0.04% | −0.23% | −0.55% | −0.02% |
| Deflated Sharpe (full sample, chosen set) | 0.84 | 0.23 | 0.31 | 0.01 | |
| Rolling 3-year training instead | 0.18 [−0.16, 0.56] | −0.02 | −0.31 | −0.62 | |
| Max drawdown (OOS) | −0.9% | −1.4% | −6.1% | −12.3% | −2.3% |
| Average gross exposure | 2% | | 46% | | 0.7% |
| Round trips (chosen set, 2001-26) | 1,909 | | 4,514 | | 5 |
| Win rate (before / after cost) | 56% / 51% | | 57% / 51% | | |
| Average holding | 9 days | | 48 days | | |
| Exits: mean crossing / time stop / window end | 5% / 94% / 1% | | 31% / – / 69% | | |

Chosen set (plateau on the full sample): coint entry 2.5, FDR 10%, 40 slots, exit at the mean;
distance entry 2.5, 20 slots, exit band 0.5. Plateau stability (neighbours' Sharpe / chosen)
0.63 for coint, 0.30 for distance.

Walk-forward OOS Sharpe by period (5 bp; 2001-2003 is burn-in, so the first column is 2004-07):

| | 2001-2007 | 2008-2009 | 2010-2019 | 2020-2026 |
|---|---|---|---|---|
| coint | 0.23 | 0.99 | −0.01 | 0.43 |
| distance | −0.86 | 0.43 | −0.42 | −0.35 |

**FDR survivors per formation date** (coint, from about 1,900 tests): median 11.5, mean 19;
after the half-life, β and sigma filters a median of 3 pairs are tradable. 1-8 per date in
2000-2006, about 47 in 2009, 70-76 in 2020-21, and one extreme: 596 at Feb 2021, whose
formation year holds the COVID crash and rebound. A single common V-shaped swing makes
hundreds of log-price pairs look cointegrated, so the weak-dependence assumption behind
BH fails exactly then.

**Sensitivities** (chosen set, same OOS period, 5 / 10 bp): one portfolio every 6 months 0.38 /
0.25; wide z stop at 4: 0.41 / 0.13; time stop 4 × half-life 0.46 / 0.27; trading one day
after each signal (bid-ask bounce check) 0.32 / 0.07; stock pairs only 0.45 / 0.26. Distance:
without the sigma floor (pure Gatev) 0.50 / −0.63 (ETF-clone pairs earn tiny spreads; cost
doubles kill them), 63-day max hold −0.34 / −0.74, one-day delay −0.55 / −0.93, stocks only
0.05 / −0.15.

**Reading.** The cointegration version earns a positive but small and fragile out-of-sample
Sharpe: significant at 5 bp only under the expanding window, not at 10 bp, not under the
rolling window, and the deflated Sharpe (0.84) is below 0.95. Its profit comes from 2008-09
and 2020-21 (turbulent markets, as Do & Faff found); 2010-2019 is flat. It is economically
tiny as specified: few pairs pass the FDR filter, trades last about 9 days and average gross
exposure is 2%, so CAGR is 0.1% a year on committed capital. 94% of trades end at the time
stop: the formation half-life (selected for speed of reversion) overstates the reversion that
follows. The distance baseline, filled with ETF trackers and twins, loses after costs; its
stock pairs alone earn about +1.6% per trade net, but they are only a tenth of its trades.
Verdict: **not a credible edge after costs**; status stays `research`.

**Known biases (results likely too good).** No delisted stocks: the store covers 47% of
point-in-time S&P 500 members in 2000, 53% in 2001-07, 62% in 2008-09, 74% in 2010-19 and
93% in 2020-26 (the rest are delisted, acquired or renamed). Pairs whose losing leg collapsed
are missing, and a long-loser / short-winner strategy would have held them. Sector map is
today's, not point in time. Yahoo adjusted prices; non-synchronous or stale closes in thinly
traded twins (BRK-A moves ±3-6% against BRK-B for one day and reverses) create profits no one
could trade. Ticker reuse in old membership data. No short-borrow fees, no hard-to-borrow
limits, no interest on cash. Engine costs include the price drift of held legs (3-8% of
turnover): a small cost overstatement. No earnings filter: the store has no earnings calendar,
and a proxy from price gaps would not be sound.

**Research basis.** Gatev, Goetzmann & Rouwenhorst (2006); Do & Faff (2010, 2012); Rad, Low &
Faff (2016); Engle & Granger (1987); Benjamini & Hochberg (1995); Krauss (2017).

---

## 2. Momentum pullback, short-term (`quantdesk/strategies/pullback.py`)

Rebuilt in Dec 2026 (family `trend_pullback`, id `pullback_stocks_st`). The old version (strong
run, one-third retrace, 20/50 MA cross, exit only below the correction low) never sold winners:
on its own list of 60 of today's large caps it made 20 round trips from 2012 to 2026, 10 still
open, median holding 5 years, and more than 100% of its profit came from positions held longer
than a year. It was buy-and-hold of a hindsight list: simply holding the 60 names equally earned
21.9% a year against its 16.0% (SPY 14.1%). Table: `history/snapshots/local-2026-12/
pullback_stocks_st/before.csv`.

**Idea.** A simple, self-made cousin of Qullamaggie-style swing trading: own the market's
leaders, buy them after a pullback that leaves the trend intact, cut trades that do not get going
within days, and let working trades run on a trailing exit.

**Mechanics (decided at the close of day t, filled at the next close, `lag: 1`).**
1. **Leaders.** Eligible stocks are ranked every day against each other on `score` (default
   nearness to the 52-week high; also 12-1 month return, 6-month return or a rank composite).
   The top `top_pct` (20%) above their 200-day average are leaders. The ranking is
   cross-sectional, so in a falling market the leaders are the stocks that hold up best; no
   market uptrend is required.
2. **Pullback.** A closing high inside the last `high_window` (20) days, at least 3 days old,
   and a correction low since then `depth_min`–`depth_max` (2–8) ATR below it. ATR here is the
   20-day mean absolute close-to-close change, so the strategy runs the same on the close-only
   Yahoo feed. Optional filters: no news-like crash day (a fall beyond `shock_atr` ATR on volume
   above `shock_vol` x its 50-day average; off, it did not help), no close below the 200-day
   average (off). Data guards: no |1-day move| over 40% and no spike-and-reverse bar in the past
   year.
3. **Trigger.** The 10-day EMA crosses above the 20-day EMA (`trigger: ema_10_20`) within 10 days
   of the correction low. Alternatives: `ema_10_50`, `reclaim_ema10` (close back above the
   10-day EMA after 2 closes below it), `breakout` (close above the highest close of the last 5
   days), `none` (control).
4. **Exits.** Stop: a close below the correction low. Failure exit: a trade that is not
   *working* (best close since entry less than 1 ATR above the entry) is closed once it has been
   held `fail_days` (5) days and is not above the entry. Working trades are managed only by the
   trailing exit, a close below the 10-day EMA. `max_hold` (120 days) is a backstop.
5. **Portfolio.** 20 slots of 5%, signals ranked by momentum, at most 5 new entries a day.
   Unused slots hold SPY (`idle_asset`), so the book is "market plus stock selection".
   Switchable: market regime filter on entries (SPY above its 200- or 50-day average, SPY 10/20
   EMA, breadth), inverse-volatility sizing, book volatility targeting.

On the local store the universe is point-in-time S&P 500 members with a raw close of at least $5
and a 50-day median dollar volume of at least $10M (`research_data`). The daily Pages build has no
membership file and uses the configured 60-name list (today's large caps, so it inherits the
hindsight bias above; read its numbers as a demo of the rules, not as evidence).

**Dashboard:** watchlist of the leaders with their stage (Not a leader, Near high, Pulling back,
Too deep / news, Signal, Holding), the pullback in ATR against the buy zone, stop distance and
"working" flag for holdings, win rate and holding days of winners and losers, the latest trades
with their exit reason.

**How it was researched** (`scripts/research_pullback.py`, results in
`history/snapshots/local-2026-12/pullback_stocks_st/`). Five design questions were answered one
at a time on 2001-2021 only, judged on the *selection return* (the stock book's net return minus
SPY's return on the capital it occupies) and its information ratio, with a pre-stated rule: adopt
an alternative only if it improves the selection IR on 2001-2021 and on 2010-2021 and beats the
incumbent in at least half of the years. 2022-2026 stayed untouched until the design was frozen
and was then read once. All 58 design variants and the 27-combination final grid (85 trials) are
counted in the deflated Sharpe (`design_trials.csv`).

- **Trigger:** none of the triggers produced a positive selection return. The slow crosses
  looked best mainly because they trade least (10/50 EMA: 4.5% average exposure); 10/20 EMA was
  kept as the owner's choice with more signals. Entries come about 4 ATR above the correction low
  and 1-2% below the prior high. Buying the leaders with no pullback at all (same exits) was the
  worst variant: the fast exits themselves cost about 7% a year per unit invested.
- **Exits:** a 5-day failure rule beat 2 and 3 days; trailing variants, ATR stops, break-even and
  the working threshold made little difference.
- **Filters:** the news-like crash filter did not help (turned off); the 52-week-high score beat
  momentum returns; the data guards helped. **Next-day execution** (`lag: 1`) was adopted for
  realism and was also better, consistent with short-term reversal (Lehmann 1990, Jegadeesh 1990):
  a close-triggered buy after an up day and a close-triggered sell after a down day both trade
  against next-day reversal.
- **Portfolio:** slots, ranking, daily entry caps and inverse-volatility sizing changed little.
  The SPY 200-day regime filter improved the selection IR but failed the yearly-consistency test;
  it is reported as an alternative, not switched on.

**Results (local store, 5 bp per unit of turnover; observed).**

| | 2001-2021 | 2010-2021 | held out 2022-2026 |
|---|---|---|---|
| Strategy with idle SPY: CAGR / excess over SPY | 8.1% / -0.2% | 15.2% / +0.1% | 6.2% / -3.5% |
| Same at 10 bp: excess over SPY | -1.3% | -1.0% | -5.2% |
| Stock book alone (idle cash): CAGR / Sharpe / max DD | 2.1% / 0.44 / -11% | 2.9% / 0.55 / -9% | -0.5% / -0.05 / -9% |
| Top-20 momentum held monthly: excess over SPY | -3.3% | -4.6% | -9.1% |

Walk-forward out of sample (expanding window, 3-year burn-in, 2004-2026, selection on the active
return): information ratio -0.38, 95% bootstrap interval -0.76 to +0.02, probability that the
active return is not above zero 97%; deflated Sharpe of the active return 0.01 with 85 trials.
The total-return Sharpe of the idle-SPY book (0.56 out of sample) is SPY's, not the strategy's.
Trades: about 120 a year, win rate 46%, average win +4.1% (+1.1 R), average loss -2.6% (-0.9 R),
losers held 5.7 days and winners 13.7 days on average, median 6 days, 99th percentile 37 days,
none longer than 70. Average 4.4 positions of 20; no position on 16% of days. In market
drawdowns the idle-SPY book tracks SPY (2022: -16% vs -24%; Q4 2018: -14% vs -19%; 2008: equal);
the stock book alone lost little in every drawdown because it was mostly in cash, and the leaders
lagged SPY by 8 points in the three months after the March 2020 low (Daniel & Moskowitz 2016).

**Verdict: no credible edge after costs.** The trade profile is what was asked for (small, fast
losses; winners held two to three weeks), but the expectancy per trade (+0.06 R) is about the
market's drift over the holding period, and it turned negative in the held-out years. Status
stays `research`.

**Literature.** Jegadeesh & Titman (1993) and George & Hwang (2004) for stage 1; Jegadeesh (1990)
and Lehmann (1990) for short-term reversal (the dip that should bounce, and the reason a
next-day fill helps); Da, Liu & Schaumburg (2014), Bernard & Thomas (1989) and Medhat & Schmeling
(2022) for rejecting news-driven, heavy-volume declines (tested, no help here); Han, Yang & Zhou
(2013) and Han, Zhou & Zhu (2016) for moving-average signals (strongest in volatile,
information-uncertain stocks, not S&P 500 large caps); Barroso & Santa-Clara (2015) and Daniel &
Moskowitz (2016) for volatility scaling and momentum crashes; Sullivan, Timmermann & White (1999)
for data snooping. Links in the module's `REFERENCES`.

**Known biases.** Survivorship: the share of point-in-time S&P 500 members with prices in the
store is about 47% in 2000, 53% in 2001-07, 62% in 2008-09, 74% in 2010-19 and 93% in 2020-26, so
pre-2010 results (and downturn results) are indicative only and likely flattered. Ticker reuse
and renames in the membership file. Fills at the close after the signal, costs only per unit of
turnover, no cash yield. Re-run after a data repair with
`python scripts/research_pullback.py design` and `python scripts/research_pullback.py report`.

---|---|---|---|---|
| `pullback_stocks_st` (short-term) | 60 US large caps | ≥ 20% in 12 m | 33–80% | 20 over 50 |

**Dashboard:** a watchlist of every asset with its stage (No trend → No pullback → Armed →
Crossed → Holding, or Too deep), its pullback inside the buy zone, the stop distance for open
positions, and the latest trades. The win rate counts open trades at the last close, because a
stop-only exit closes mainly the losers while the winners keep running.

**Research basis.** Jegadeesh & Titman (1993) for 3-12 month winners continuing; Moskowitz, Ooi &
Pedersen (2012) for time-series momentum across asset classes; George & Hwang (2004): nearness to
the 52-week high predicts returns; Brock, Lakonishok & LeBaron (1992) for MA crossover rules;
Sullivan, Timmermann & White (1999) for why rule variants must be tested for data snooping.

**Known weaknesses.** The stock universe is today's large caps, so the backtest carries
survivorship bias (yesterday's losers that dropped out are missing). Crossover signals lag, and
the correction-low stop can sit far below price after a long run.

---

## 3. Opening strategies (`quantdesk/strategies/opening.py`)

Intraday strategies, flat every night. They return daily P&L directly instead of weights (their
own fill simulation). Sessions in exchange-local time: US 09:30–16:00 New York, Europe
09:00–17:30 Berlin, so daylight-saving shifts between the two do not move either rule (the US
open falls into the DAX afternoon at 15:30 Berlin, 14:30 in the 2-3 weeks a year when the
clocks differ).

### Opening range breakout (`mode: orb`)

**Rule.** The first `or_minutes` define the range (high, low) and the bias (range candle up =
long, down = short, unchanged = no trade). `entry`: `open` = market order at the open of the
first bar after the range in the bias direction (Zarattini & Aziz 2023), `break` = stop order at
the range high or low in the bias direction (Zarattini, Barbon & Aziz 2024), `either` = stop
orders on both sides, no bias. Stop: `stop_atr` × 14-session ATR from the fill, or `null` = the
opposite side of the range. `exit`: `eod` (last bar's close), `target` (`target_r` × initial
risk) or `trail` (stop trails `trail_atr` × ATR behind the best close). Switches: `gap_min_atr`
(|overnight gap| ≥ x ATR), `rvol_min` (range volume / its 14-session average, US only),
`atr_rank_min` (ATR/price percentile over 252 sessions), `side`. `sizing`: `unit` (one
unlevered position) or `risk` (`risk_pct` = 1% of equity to the stop, at most `max_leverage` =
4x, the papers' sizing).

**Fill model** (`simulate`, checked bar by bar against an independent loop in
`tests/test_opening.py` and on 17,000 real day-variants): on the local store fills are simulated
on 1-minute bars and the range is the 5/15/30/60-minute candle; on Yahoo the same code runs on
5-minute bars. Range and bias use only the range's bars; ATR, gap, regime and relative-volume
averages use prior sessions only. A stop entry fills at the level or at the open of a bar that
gaps through it; a stop loss at the stop or the gap-through open. A touch of the stop in the
entry bar counts as stopped (order inside a bar is unknown); stop and target in one bar = stop;
no target fill in the entry bar and no price improvement on targets; a trailing stop for bar t
uses closes up to t-1. Days with data holes (missing range bars, session ending early, < 90% of
bars) are skipped and counted (QQQ 4, SPY 4, DAX 45 of 2,752 / 2,752 / 3,345 sessions); US half
days are traded and exit at 12:59.

**Costs** (`costs`, per side, price units, all × `cost_mult`): half the quoted spread on every
fill, `slip_market` on market orders (open entry, close exit), `slip_stop` on stop orders
(breakout entries, stop losses), `commission`. QQQ/SPY: spread $0.01 (QQQ's usual quote),
$0.005 / $0.01 slippage, $0.0035 commission (IBKR fixed) = about $0.03 per share round trip.
DAX: the data is the Dukascopy Germany 40 CFD bid, so the trade is a CFD: 1.5-point spread (IG
lists 1.2 in core hours, 1.4-1.5 in other regions; the FDAX/FDXM future is cheaper: 1 tick plus
about 0.1-0.2 points commission), 0.5 / 1.0 point slippage, no commission = about 3 points round
trip (1.5 bp at 20,000). Every result is shown at this base cost and at double cost, with the
break-even cost and cost as a share of the initial risk (R). Tight stops make cost large in R:
the paper rule's median risk is $0.43 per QQQ share, so $0.03 is 0.07R (mean 0.12R).

**Research** (`scripts/orb_research.py dev | final`, grid in `research.local`, results in
`history/snapshots/local-2026-12/open_us_orb/` and `open_eu_orb/`). Development sample
QQQ/SPY Jan 2016–Dec 2023 (Alpaca SIP 1-minute), DAX Oct 2013–Dec 2023; held-out
2024-01-01–2026-12-11, read once after the design was frozen in the config. Grid: range
{5, 15, 30, 60} × entry {open, break, either} × stop {range, 0.05, 0.10, 0.25, 0.5 ATR} × exit
{eod, 10R target, 0.5-ATR trail} = 180; the 60-minute range and the 0.5 ATR stop were added after
a first development pass picked the edge of the 108-set grid (counted). Filters and sides are
on/off switches on the chosen set. Trials counted for the deflated Sharpe: 185 (US), 184 (DAX).
Walk-forward: rolling 3-year training, 1-year tests, plateau selection, no switch cost (flat
every night). SPY runs the same procedure as a robustness check, not a separate fit.

**Replication of Zarattini & Aziz (2023)** (checked on SSRN 4416622 summaries: enter at 09:35 in
the first candle's direction, stop at its other end, 10R or the close, 1% risk, 4x cap,
$0.0005/share commission, no spread or slippage, 1 Jan 2016–17 Feb 2023; +676% vs +169% buy and
hold, 24% hit rate, +0.13R per trade). Ours, same period and costs, risk-sized: **+603%**, CAGR
31.5%, hit rate 24.1%, +0.18R gross, Sharpe 1.09 [0.42, 1.70], max drawdown −23%, average
leverage 3.5x (cap binding on 60% of trades). The gross result replicates. With our base costs:
Sharpe 0.61 [−0.09, 1.24], +162%; double cost 0.12. After the paper (18 Feb 2023–Dec 2026, the
true out-of-sample): Sharpe 0.52 [−0.45, 1.39] at the paper's costs, 0.31 [−0.68, 1.21] at ours,
gross +0.10R per trade. Break-even cost $0.075 per share round trip (3.7 bp).

**Results** (Sharpe with stationary-bootstrap 95% interval; unit = unlevered, risk = 1% / 4x).

| | QQQ | SPY | DAX CFD |
|---|---|---|---|
| Walk-forward OOS (dev) unit, base cost | −0.28 [−1.10, 0.56] | −0.04 [−0.86, 0.85] | 0.51 [−0.10, 1.14], P(≤0) 0.05 |
| same, double cost | −0.18 | −0.24 | −0.16 |
| same, risk-sized base / double | 0.33 [−0.51, 1.05] / 0.01 | 0.51 [−0.35, 1.32] / 0.42 | −0.13 / −0.49 |
| OOS CAGR / max DD (unit, base) | −4.2% / −38% | −1.1% / −22% | 5.3% / −22% |
| OOS CAGR / max DD (risk, base) | 5.3% / −28% | 8.7% / −35% | −3.2% / −38% |
| First pass (108 sets), unit / risk | 0.57 / 0.50 | 0.27 / 0.58 | 0.32 / 0.26 |
| Deflated Sharpe, cross-trial / null variance | 0.001 / 0.24 | 0.000 / 0.09 | 0.000 / 0.03 |
| Chosen set (plateau, dev) | 30 min, open, 0.5 ATR, 10R (≈ close) | 5 min, open, 0.5 ATR, trail | 60 min, either, 0.5 ATR, trail |
| its dev Sharpe unit base / double | 0.72 [0.11, 1.31] / 0.47 | 0.50 [−0.01, 1.01] / 0.25 | 0.26 [−0.15, 0.66] / −0.38 |
| trades a year, win rate | 249, 49% | 247, 44% | 243, 43% |
| avg win / loss, gross per trade | +0.85R / −0.72R, +0.063R | +0.84R / −0.60R, +0.051R | +0.77R / −0.56R, +0.055R |
| cost per trade (mean, median), break-even | 0.023R, 0.015R, 3.8x base | 0.021R, 0.016R, 3.0x | 0.041R, 0.038R, 1.4x |
| Plateau stability (neighbours / chosen) | 0.76 | 0.68 | 0.79 |
| **Holdout 2024–Dec 2026**, chosen set, unit | 0.21 [−0.90, 1.22] | 0.44 [−0.62, 1.56] | 0.41 [−0.76, 1.46] |
| holdout, double cost / risk-sized | 0.11 / 0.33 | 0.29 / 0.35 | −0.01 / 0.41 |
| holdout, walk-forward continued, unit | 0.36 [−0.77, 1.42] | −0.05 | 0.60 [−0.59, 1.62] (double −0.07) |
| holdout by year (chosen, unit) | 2024 0.5, 2025 0.8, 2026 −0.8 | −0.2, 1.0, 0.3 | −0.9, 0.9, 0.8 |
| Paper rule in the holdout, risk base | 0.30 [−0.79, 1.28] | | |

**Research questions** (walk-forward restricted to one value, unit sizing, base cost, dev OOS):
1. *Range length.* QQQ 5 / 15 / 30 / 60 min: −0.52, 0.17, 0.58, 0.93 [0.21, 1.59]; SPY 0.29,
   0.38, −0.14, 0.23; DAX 0.36, −0.09, 0.05, 0.00. Full-sample averages are flat. The longer
   range only helps on QQQ, one of 16 restricted views: not evidence.
2. *Direction.* Entering at the end of the range in the first candle's direction ranks first on
   every instrument (plateau means QQQ 0.31 vs 0.12 break vs −0.17 either; DAX −0.16 vs −0.38 vs
   −0.42), but no walk-forward difference is significant.
3. *Stop.* 0.05 ATR loses everywhere (means −1.0 to −1.4: cost is 0.1-0.3R a trade); 0.25-0.5
   ATR or the range's other side are the better region. Tight stops are a cost trap, not an edge.
4. *Exit.* Close, 10R target and trailing stop are indistinguishable (QQQ 0.26 / 0.28 / 0.31);
   with wide stops the 10R target is never reached.
5. *Filters* (on the chosen set, two-column walk-forward vs always off): QQQ gap 0.61 vs 0.63,
   ATR regime 0.46, relative volume never selected (fixed on 0.18 vs 0.63: a busy opening
   **hurts** the index ETF, unlike the stocks-in-play result). The gap filter helped SPY (0.77 vs
   0.37) but not QQQ or the DAX (0.07 vs 0.24): inconsistent, so nothing was adopted. Day of the
   week was not tested (no prior reason).
6. *Long vs short.* The long side carries the result (QQQ dev OOS period long-only 0.83, short
   0.08; holdout long 0.56, short −0.33): mostly the equity drift, not the breakout.

**Verdict: no credible out-of-sample edge after costs on QQQ, SPY or the DAX.** The published
QQQ rule replicates gross on its own period, but costs that the paper left out take about two
thirds of its return, and after publication its Sharpe is 0.3-0.5 with intervals wide across
zero. Walk-forward results change sign with a one-step change of the grid, the chosen
parameters move between folds, no deflated Sharpe is near 0.95, and no holdout interval excludes
zero. Status stays `research`; live params are the development-sample plateau choice.

**Known biases.** US bars are SIP consolidated trade prints, not executable quotes, and the
16:00 closing auction is missing (the close exit uses the 15:59 bar). The DAX series is a
broker CFD bid quote, not the Xetra index or the future; its volume is a broker figure (no
volume filter on the DAX). No market impact, partial fills or queue position. Skipped data-hole
days are chosen with the whole day's data. The 2024 paper's details (10% ATR stop, all-stock
Sharpe 0.48) are from our earlier notes; its PDF could not be read here.

**Stocks in play (Zarattini, Barbon & Aziz 2024: top 20 by opening relative volume, Sharpe 2.81
net, 2016-2023) is not tested.** It needs 1-minute bars (or at least the first 5-minute bar's
volume plus a 1-minute path for the day's top 20) for all ~7,000 US stocks from 2016 including
delisted ones, the 14-session average opening volume per stock, and point-in-time price, volume
and ATR filters. With Alpaca SIP that is roughly 7,000 × 130 months ≈ 1 million monthly
requests (about 280 hours at 1 s each) and on the order of 100+ GB; a cheaper route is daily
opening-volume screening first, then 1-minute bars only for each day's candidates. Survivorship
needs a vendor with delisted symbols (Polygon, Norgate, Bloomberg).

**References.** Zarattini & Aziz (2023), SSRN 4416622; Zarattini, Barbon & Aziz (2024), SSRN
4729284; Crabel (1990).

---

## 3b. Qullamaggie swing setups (`quantdesk/strategies/qullamaggie.py`)

Family `qullamaggie`, three strategies: **`qm_breakout`**, **`qm_episodic_pivot`** and
**`qm_parabolic_short`**, each evaluated and judged on its own. A daily-bar approximation of
Kristjan Kullamägi's swing setups ("My 3 timeless setups that have made me tens of millions",
qullamaggie.com, 2021, and his FAQ; both checked 13 Dec 2026).

**Why this family.** The rebuilt momentum pullback (section 2) found no edge in S&P 500 large
caps and pointed at two leads: moving-average timing pays mainly in volatile, smaller stocks
(Han, Yang & Zhou 2013), and buying at the close after an up day fights short-term reversal.
This family trades volatile small and mid caps and enters with a buy-stop above a prior high,
with a hard stop at the entry day's low.

**What comes from his site, what is ours.**

| | His rule (site) | Our daily-bar version / our parameter |
|---|---|---|
| Leaders | top 1-2% by 1, 3 or 6-month return | cross-sectional percentile among eligible stocks every day, `top_pct` 2%, any of 21/63/126 days |
| Prior move | 30-100%+ within 1-3 months | pivot ≥ 30% above the lowest low of the last 63 days |
| Consolidation | 2 weeks to 2 months, higher lows, tightening, surfing the rising 10/20-day | highest high of the last 40 days set ≥ 10 days ago; lowest low since then ≤ 3 ADR below it and in the older half of the base; close within 1 ADR of the high, above a rising 20-day average |
| Entry | opening-range high (1/5/60-minute) | buy-stop at the consolidation high for the next day, fill at max(open, trigger) |
| EP | gap ≥ 10% on heavy volume, best if no rally in 3-6 months, entry at the opening-range high | gap ≥ 10% (open / prior close), volume ≥ **3x** 50-day average (ours), ≤ +30% over the prior 126 days (ours, adopted), entry at the **gap day's close** (proxy, see below) |
| Stop | low of the day, not wider than the ADR | see fill model; skip if wider than 1 ADR; a stop closer than 0.25 ADR is widened to 0.25 ADR (ours) |
| Exits | sell 1/3-1/2 after 3-5 days, stop to break-even, trail on the first close below the 10/20-day; EP has no partial rule | partial third at the close of day 3, break-even stop, first close below the 10-day average exits at the next open; EP: trail only |
| Parabolic short | +50-100% (large caps) / +300-1000% (small caps), 3-5+ up days, short the opening-range low or first red 5-minute candle, stop at the high of the day, cover at the 10/20-day | +50% if 50-day dollar volume ≥ $250M (our size proxy, no market caps in the store) else +300% from the 20-day low, ≥ 3 up closes in a row; short the close of the first down day, stop at its high, cover with a limit at the 10-day average |
| Sizing | risk mostly 0.3-0.5% (rarely > 1%), positions generally 5-25% | 0.5% risk, position cap 20%, gross ≤ 100%, ≤ 10 positions |
| Universe | none stated | raw close ≥ $5, 50-day average dollar volume ≥ $5M ($20M for the EP, adopted), ADR% ≥ 5, common stocks only: **all ours** |
| Market filter | none stated | QQQ 10-day above 20-day, both rising (secondary sources): tested, off |

**Fill model** (`simulate`, an event-driven loop over candidate events; signals are a
vectorised scan over all stocks; about 2-5 s per variant on 5,886 stocks x 27 years).
Orders are placed after the close of day t for day t+1. A buy-stop fills at max(open, trigger)
if the high reaches the trigger, otherwise not; if the open gaps so far above the trigger that
the stop would be wider than 1 ADR, the order is cancelled at the open. **The entry-day stop:**
his stop is the low of the day *at the moment of the fill*, which daily bars cannot show. The
default stand-in is the prior day's low during the entry day, switching to the entry day's own
low from the next day; a bar that touches both trigger and stop counts as stopped (at the
stop). Alternatives tested: 1 ADR below the fill, and an "oracle" that uses the entry day's
final low and never stops out on the entry day (look-ahead, reported only as an upper bound).
Stops fill at the stop or at the open when the open gaps through. The EP and the parabolic short
enter at the close (a market-on-close order placed minutes before the close, when the gap and
nearly all the day's volume are known), so their stop (that day's low / high) is exact. Exits on
a close below the average are executed at the next open. Equity is marked to the close every
day; returns go to `StrategyOutput.returns`, the `weights` are end-of-day position weights for
display only. Orders of one day are filled in priority order (momentum percentile; EPs by
volume ratio) until capacity runs out, not in time order. Idle cash earns nothing; the reports
also show the book with idle capital in SPY.

**Costs** (per fill, all x `cost_mult`; double cost = 2x everything). Half spread =
max(half a cent on the raw price, 10 bp x (dollar volume / $10M)^-0.5), clipped to 1-50 bp:
about 10 bp a side at $10M a day, 3 bp at $100M, 1 bp at $1B. The shape follows the evidence
that spreads fall steeply with liquidity (e.g. Corwin & Schultz 2012); the level is our
assumption. Stop orders slip a further 3% of the ADR (about 18 bp at ADR 6%), market and close
orders 2 bp. Commission IBKR fixed ($0.005 a share, min $1, max 1% of value) on a $100,000
account. Check: on breakout signal days the median Corwin-Schultz two-day estimate is a 1.4%
full spread against our model's 0.15%; that estimator reads intraday volatility as spread and is
known to be biased upward for volatile stocks, so it is an upper bound, but it says our base
cost may be low; the double-cost results matter. Typical round trip: 0.1-0.2R of cost.
Parabolic short: borrow 30% a year on the short notional (punitive for most names, cheap for
true hard-to-borrow ones), sensitivity 10% and 100%. **Borrow availability is not modelled:
the hardest-to-borrow parabolic names may not have been shortable at all.**

**Data guards** (`guards`). Bars with zero volume or an inconsistent range are dropped (850,510
ticker-days, almost all zero-volume days of illiquid names); a ticker is locked for 60 days after
an unconfirmed jump (|move| > 50% on volume below 2x its average, the shape of a missed split
adjustment) or a spike-and-reverse print (known the next day). Signals removed by the locks:
breakout 53 of 8,220 signal-days, EP 202 of 7,229, parabolic 191 of 3,251. A random sample of 12
of the 40 best trades per setup was checked by hand against the raw bars (adjusted and raw
close, volume): all were real moves (earnings gaps such as BBY Aug 2015, MELI May 2020, REGN Jan
2012, SMCI Jul 2022; meme and momentum spikes such as KODK Sep 2020, AI May 2023, ASST May 2025),
with raw/adjusted ratios consistent with later splits; no bad print was found among them.

### Research (`scripts/research_qullamaggie.py`, results in `history/snapshots/local-2026-12/qm_*/`)

Universe: every common stock in the local store (5,886 tickers, 2000-2026), point-in-time
filters. Development window 2001-2023; **held out 2024-01-01 to 2026-12-11**, read once after
the design was frozen in the config. Design questions were answered one at a time on the
development window; the pre-stated rule adopts an alternative only if it raises the selection
information ratio (book minus SPY on the capital it occupies) on 2001-2023 and on 2010-2023 and
beats the incumbent in at least half of the years. After a first pass showed that this rule
rewards trading less when a book loses (it adopted a 2-trade variant), two conditions were
added before continuing: the net expectancy per trade must rise and at least max(100, half the
incumbent's) trades must remain. All runs are counted. The breakout consolidation was also
redefined after a first pass (a fixed 10/20/40-day window whose depth included the lows of the
prior advance, so only 10-day "bases" ever qualified); both first-pass rounds are counted.
Final grids (walk-forward with an expanding window, 3-year burn-in, 1-year folds, plateau
selection, switch cost scaled by gross): breakout base_min {5, 10} x depth {2, 3, 4, 5 ADR} x
trail {10, 20} = 16; EP volume {2, 3, 5}x x trail {10, 20} x prior-rally cap {0, 30%, 100%} = 18;
parabolic small-cap move {200, 300, 400%} x up days {3, 4, 5} x large-cap move {50, 100%} = 18.
Trials counted for the deflated Sharpe (distinct variants): **breakout 113, EP 39, parabolic
short 29**. Re-run: `python scripts/research_qullamaggie.py design` and `... report` (`diag`
for the survivorship and guard diagnostics, `inspect` prints bars of top trades to the console).

**Design answers (development window, observed).**
- *Setups.* Breakout alone vs both: "both" is dominated by the EP's volume of trades and was
  worse (selection IR -0.45 vs -0.10); breakout and EP are reported separately.
- *Universe thresholds (ours).* Breakout: none passed the rule. A $20M dollar-volume floor
  looked better on 40 trades; ADR cutoffs of 3-4% raised IR and expectancy slightly but beat
  the 5% cutoff in under half the years; 8% was worse (-0.31R). Results vary smoothly, no
  spike. EP: the $20M floor
  was adopted (IR -0.03 vs -0.12, expectancy +0.07R vs +0.05R); $10 minimum price was similar.
- *Momentum window.* 1, 3, 6 months alone and top 1/5/10%: none adopted; wider slices trade
  more and lose more (top 10%: -0.16R).
- *Consolidation.* Minimum age 5 days: 478 trades at -0.25R; 20 days: 1 trade. Depth 2 / 4 ADR,
  10/50-day averages, no higher-low rule, a contraction filter, a 50% prior move: none better.
  Under the first (fixed-window) definition the breakout traded 300-830 times at -0.17R to
  +0.02R net (gross -0.06R to +0.13R): no version of the setup had a positive net edge.
- *Exits.* 20-day trail, no partial, partial after 5 days, half instead of a third, no
  break-even: all within 0.05R of each other on 95 trades; none adopted. EP: the 20-day trail
  raised expectancy from +0.07R to +0.27R but beat the 10-day in only 39% of years (not adopted;
  it is in the final grid).
- *Entry-day stop.* 1 ADR stand-in: -0.25R; oracle (look-ahead): -0.13R on 187 trades. The
  stand-in matters for trade count more than for the sign. In the first-pass breakout the oracle
  lifted expectancy from +0.02R to +0.41R: much of whatever edge the setup has lies in intraday
  information daily bars do not contain.
- *EP entry proxy.* Gap-day close -0.08R vs next-day buy-stop above the gap-day high -0.20R
  (107 trades) vs next open -0.12R (first question, before the later choices); close kept.
- *Market filter (QQQ 10/20).* Breakout: better IR and expectancy (-0.04R) but only 52 trades
  in 23 years (fails the trade floor). EP: lower IR. Not adopted for any setup.
- *Parabolic short.* +100% / +200% small-cap thresholds traded more and earned less; 5 up days
  and a +100% large-cap threshold looked better (+0.36R, +0.54R) but on too few trades to pass
  the rule; low-break entry -0.13R; covering at the 20-day average -0.05R.

### Results (local store; observed)

| | Breakout | Episodic pivot | Parabolic short |
|---|---|---|---|
| Walk-forward OOS Sharpe 2004-2023 (95% CI) | **-0.41** [-0.87, -0.01] | **0.16** [-0.28, 0.56] | **0.44** [0.06, 0.70] |
| same at double cost | -0.45 | 0.02 | 0.30 [-0.14, 0.58] |
| Walk-forward OOS IR vs SPY (selection) | -0.39 [-0.78, -0.05] | 0.19 [-0.23, 0.54] | 0.44 (overlay on SPY) |
| Deflated Sharpe (chosen set, dev) / trials | 0.00 / 113 | 0.16 / 39 | 0.24 / 29 |
| Chosen set dev 2001-2023: CAGR / Sharpe / max DD | -0.2% / -0.11 / -5% | 0.7% / 0.11 / -33% | 0.7% / 0.14 / -25% |
| same at double cost: CAGR / Sharpe | -0.4% / -0.25 | -1.1% / -0.03 | -0.9% / -0.12 |
| Alpha / beta vs SPY (dev) | -0.2% / 0.01 | 0.2% / 0.13 | 1.3% / -0.05 |
| Idle capital in SPY: excess CAGR over SPY, dev | -0.2% | -1.0% | +0.9% (SPY + shorts) |
| Share of years beating SPY (idle in SPY), dev | 26% | 30% | 57% |
| Average gross exposure / days flat (dev) | 0.5% / 94% | 14% / 57% | 2.5% / 87% |
| Trades per year (dev) | 4 | 43 | 29 |
| Win rate | 32% | 25% | 45% |
| Average win / loss | +1.07R / -0.65R | +4.0R / -1.25R | +1.64R / -1.23R |
| Expectancy net (gross) | -0.10R (0.00R) | +0.07R (+0.19R) | +0.08R (+0.20R) |
| Without the best 10 trades | -0.39R | -0.16R | -0.03R |
| Top 5% of trades / total net profit | n/a (loss) | 958% | 348% |
| Holding: median / winners / losers (days) | 2 / 9.1 / 1.7 | 2 / 12.9 / 2.1 | 1 / 2.6 / 1.7 |
| 2001-2007 / 2008-09 / 2010-19 / 2020-23 Sharpe | -0.70 / -1.53 / 0.14 / -0.15 | -0.59 / -0.25 / 0.44 / 0.25 | 0.07 / 0.52 / 0.39 / 0.11 |
| **Held out 2024-2026**: Sharpe (95% CI) | -0.63 [-2.07, 0.55] | -0.57 [-1.82, 0.47] | **-1.39 [-2.46, -0.45]** |
| held out: CAGR / max DD / expectancy | -1.5% / -6% / -0.30R | -11.9% / -42% / -0.18R | -19.3% / -54% / -0.22R |
| held out, double cost: CAGR | -2.0% | -17.3% | -27.9% |
| held out, idle in SPY: CAGR (SPY 15.6%) | 14.0% | -6.7% | -6.4% |
| Walk-forward continued into 2024-26: Sharpe | 0.21 | -0.41 | -0.17 |

Baselines on the same universe (dev 2001-2023, SPY 7.8% CAGR, Sharpe 0.48): equal weight of the
eligible universe (price, dollar volume, ADR ≥ 5%) 1.1% CAGR, Sharpe 0.22, max drawdown -75%;
top-10 momentum held monthly in it -7.1% CAGR, max drawdown -95% (held out: -52% a year); the
momentum pullback snapshot (S&P 500) -0.2% excess over SPY on 2001-2021. Volatile small-cap
leaders, held without a setup, lose badly even in a survivor-only store.

In the market drawdowns (2000-02, 2007-09, 2011, 2015-16, Q4 2018, Feb-Mar 2020, 2022, Aug-Oct
2023, Feb-Apr 2025) the breakout and parabolic books were almost flat (-5% to +3.5%) because they
were mostly in cash; the EP lost up to 13% (Feb-Apr 2025 at 27% exposure, SPY -19%). With idle
capital in SPY all three track SPY within about 1-7 points.

**Verdict, per setup.**
- **Breakout: no edge.** Negative out of sample (interval excludes zero on the wrong side),
  negative in the held-out years, negative gross of costs. On daily bars the setup is rare (4
  trades a year) once the stop must fit inside one ADR, and its result depends on the intraday
  stop that daily bars cannot show. Because survivorship flatters a long book, a negative answer
  here is informative.
- **Episodic pivot: no credible edge.** A small positive development result (+0.07R net,
  Sharpe 0.11-0.16, intervals wide across zero, deflated Sharpe 0.16), carried by a handful of
  outliers (the best 10 trades are more than the total), gone at double cost, and clearly
  negative in the held-out years, the period with the least survivorship bias.
- **Parabolic short: no credible edge.** The development walk-forward was positive at base cost
  (0.44, interval above zero) but the deflated Sharpe is 0.24, double cost removes significance,
  100% borrow turns it negative, and the held-out years lost 19% a year with an interval below
  zero. Its sample is also almost entirely 2020 onward (6 trades a year before 2020, 100-200
  after), a survivorship signature: earlier pump-and-dumps that collapsed and delisted are
  missing. Status of all three stays `research`.

**Survivorship diagnostics.** Of the tickers with prices in year Y (1,702 in 2000, 4,885 in
2023), none are gone one, three or five years later through 2011, and at most 4 in any later
year (0.0-0.14% within five years); only 6 of 5,886 stock tickers end before the store's last
date. In reality a material share of small listed companies disappears every year (failures,
mergers, delistings; Shumway 1997 documents the large negative delisting returns that such
data omits). The store is therefore survivor-only, and the bias is strongest in the early years
and for exactly the small, volatile names this family trades. Inference: long results here are
an upper bound; the breakout's and the EP's held-out losses are the most trustworthy numbers in
this section. For the short side the sign of the bias is unknown (collapsed names would have
been winning shorts, bought-out names losing ones).

**Known biases.** Survivorship (above); intraday entry and stop approximated (the oracle
sensitivity shows how much this can matter); spread model not measured (Corwin-Schultz suggests
it may be low for these names); no borrow availability; dollar volume understated by the
dividend factor; size proxy for the parabolic thresholds is dollar volume, not market cap; trade
counts rise with the store's coverage (more young listings after 2020), so recent years weigh
more in trade statistics. **What would make the answer trustworthy:** a survivorship-free daily
history with delisting returns (CRSP, Norgate, Polygon with delisted symbols), 1- or 5-minute
bars around each signal for the opening-range entry and the true low of day, and historical
borrow availability and fees for the short.

**References.** Kullamägi (2021, site and FAQ); Jegadeesh & Titman (1993); George & Hwang
(2004); Han, Yang & Zhou (2013); Bernard & Thomas (1989); Gervais, Kaniel & Mingelgrin (2001);
Bali, Cakici & Whitelaw (2011); D'Avolio (2002); Shumway (1997); Corwin & Schultz (2012); Bailey &
López de Prado (2014). Links in the module's `REFERENCES`.

---

## 3c. Mean reversion A: next-day reversal in index ETFs (`quantdesk/strategies/meanrev_index.py`)

Family `meanrev_index`, id `meanrev_index_etf`. Pre-registered on 13 Dec 2026: rules,
thresholds and pass/fail criteria were fixed before any result was computed, with no
parameter search. Reproduce with `python scripts/research_meanrev.py index` (about 10 s).
Results are in `history/snapshots/local-2026-12/meanrev_index_etf/`.
The daily dashboard build loads closes only, so it runs A2 (RSI(2)). A1 and A4 need
highs and lows; without them they hold nothing and the Signals tab says "needs OHLC".

**Idea.** Since about 2000, index returns have been negatively autocorrelated. Baltussen, van
Bekkum & Da (2019) link this to the growth of indexing. Buying an index ETF after a weak close
should earn a premium on the next day. The risk is that a long-only "buy weakness" rule only
earns the equity premium on volatile days. So the baselines decide the result, not the
headline Sharpe.

**Rules** (SPY, QQQ, IWM, DIA; equal capital of 1/4 per ETF, gross at most 1; decided and
filled at the close of day t, held over t+1):
- **A1** IBS = (close − low) / (high − low) < 0.2: long for the next session. The position
  is closed at the next close unless IBS is again below 0.2.
- **A2** (Connors & Alvarez 2009, a practitioner book): long when RSI(2) < 10 (Wilder) and
  the close is above its 200-day average. Exit when the close is above its 5-day average.
- **A3** (after Baltussen et al.): weight = −sign(sum of the last 5 daily returns), long or
  short, always invested.
- **A4** A1 scaled by VIX / its 252-day median, capped at 2 (after Nagel 2012), then cut to
  gross 1.

**Cost model.** 2 bp per side for SPY, QQQ and DIA, 4 bp for IWM, charged on turnover, and
the same at double. The engine pays nothing on idle cash. The research adds the T-bill rate
(FRED DTB3) on 1 − gross held and reports both versions. The criteria use returns net of
costs, with cash, in excess of the T-bill rate.

**Execution checks.** (1) *15:50 signal*: on SPY and QQQ 1-minute bars from 2016, the signal
uses the 15:50 price and the day's high and low up to 15:50 (RSI and averages with today's
close replaced by that price; VIX at the previous close). The fill is the 15:59 bar's close,
dividend-adjusted with the daily close / close_raw ratio. (2) *Next open*: the order is
filled at the next day's open. The old position earns the overnight move, the new one the
session.

**Pre-registered pass criteria** (2008-2026; all must hold for at least one variant):
1. Alpha against SPY (Newey-West) has t > 2.
2. The block-bootstrap 95% interval of the alpha lies above 0.
3. The deflated Sharpe is at least 0.95, with 12 trials: the 4 rules, their 4 next-open
   executions and 4 for the surveyor's earlier unvalidated look at this data.
4. The alpha is positive in both 2008-2016 and 2017-2026.
5. The strategy beats the 95th percentile of 1,000 random-entry schedules on both Sharpe and
   mean return. Each schedule has the same trades per ETF, holding lengths, signs and sizes,
   placed at random dates.
6. The 15:50-signal Sharpe is at least 70% of the close-signal Sharpe on the same 2016-2026
   sample, and positive. The 70% figure was defined before any result, borrowing B's skip
   threshold.
7. At double cost, the alpha still has t > 2.

### Results (local store, run 13 Dec 2026; observed)

2008-2026, base cost unless stated. Sharpe values have stationary-bootstrap 95% intervals.
"Excess" means with cash at the T-bill rate, minus the T-bill rate. Alpha is annualised,
on excess returns.

| | A1 IBS | A2 RSI(2) | A3 5-day L/S | A4 IBS × VIX |
|---|---|---|---|---|
| Sharpe, no cash | **0.78** [0.47, 1.08] | 0.52 [0.15, 0.96] | 0.07 [−0.24, 0.36] | 0.68 [0.41, 0.96] |
| Sharpe, excess with cash | 0.75 [0.44, 1.05] | 0.49 [0.13, 0.94] | −0.01 [−0.33, 0.28] | 0.66 [0.38, 0.94] |
| Alpha vs SPY (NW t) | 4.3% (2.24) | 1.8% (1.53) | −2.8% (−0.75) | 3.7% (1.79) |
| Alpha bootstrap 95% | [0.3%, 9.3%] | [−0.5%, 3.7%] | [−8.7%, 3.1%] | [−0.1%, 8.3%] |
| Beta to SPY | 0.29 | 0.12 | 0.25 | 0.33 |
| CAGR no cash / with cash | 7.5% / 8.7% | 3.1% / 4.4% | −0.4% / −0.4% | 7.1% / 8.3% |
| Max drawdown (with cash) | −13% | −15% | −48% | −18% |
| Average exposure | 19% | 12% | 100% | 19% |
| Turnover a year | 76× | 16× | 100× | 78× |
| Trades a year (all ETFs) | 152 | 33 | 200 | 152 |
| Gross / net per trade | +0.25% / +0.20% | +0.43% / +0.38% | +0.08% / +0.03% | +0.25% / +0.20% |
| Break-even cost per side | 12.6 bp (5.0× base) | 22 bp (9.0×) | 3.8 bp (1.5×) | 12.1 bp (4.8×) |
| Double cost: Sharpe no cash, alpha t | 0.59, **1.25** | 0.46, 1.19 | −0.07, −1.43 | 0.50, 0.82 |
| Deflated Sharpe (12 trials) | 0.952 | 0.66 | 0.04 | 0.88 |
| Alpha 2008-16 / 2017-26 (t) | 7.2% (2.5) / 1.8% (0.7) | 2.1% / 1.4% | 1.8% / −7.2% | 6.1% (2.0) / 1.4% (0.5) |
| Exposure-matched buy-and-hold: CAGR with cash | 3.5% | 2.8% | 11.1% | 3.5% |
| Strategy minus that baseline (NW t) | +5.3% a year (2.7) | +1.7% (1.6) | −11.4% (−2.2) | +5.0% (2.4) |
| Random entries: 95th pct Sharpe, strategy's rank | 0.39, 100th | 0.58, 91st | −0.01, 98th | 0.40, 99.9th |
| 15:50 test, SPY+QQQ 2016-26: close → 15:50 Sharpe | 0.89 → 0.75 (84%) | 0.65 → 0.56 (87%) | 0.02 → 0.08 | 0.83 → 0.78 (94%) |
| Next open: excess Sharpe, alpha t (base / double) | 0.59, 1.54 / 0.40, 0.42 | 0.47, 1.41 / 0.41, 1.07 | 0.19, 0.27 / 0.05 | 0.55, 1.32 / 0.37, 0.24 |
| **Criteria met** | 6 of 7 (fails 7) | 2 of 7 | 2 of 7 | 4 of 7 |

For context, SPY's excess Sharpe over 2008-2026 was 0.54 (CAGR 10.6%). Buy-and-hold of the
four ETFs has an excess Sharpe of 0.55 at any exposure. The 15:50 and close signals agree
on 91% of days for A1 and A4, and on 98% for A2 and A3.

Sharpe by period (no cash, base cost):

| | 2000-2007 | 2008-2009 | 2010-2019 | 2020-2026 |
|---|---|---|---|---|
| A1 | 0.66 | 1.37 | 0.57 | 0.81 |
| A2 | 0.72 | 0.96 | 0.34 | 0.75 |
| A3 | 0.15 | 0.05 | 0.06 | 0.10 |
| A4 | 0.62 | 1.01 | 0.58 | 0.72 |
| SPY | 0.18 | −0.15 | 0.93 | 0.73 |

**Verdict: FAIL.** No variant meets every criterion. A1 comes closest. It beats exposure-matched
buy-and-hold by 5.3% a year (t 2.7) and every random-entry schedule, keeps 84% of its Sharpe
with a 15:50 signal, and reaches a deflated Sharpe of 0.952. But at double cost its alpha
t-statistic falls to 1.25, and its 2017-2026 alpha is small (1.8% a year, t 0.7). Next-open
execution loses about a quarter of the Sharpe. The VIX scaling (A4) did not help. The
Baltussen-style long-short rule (A3) earns nothing after costs: the long-short version has no
edge. Status stays `research`.

*Inference, not a criterion:* A1 looks like a real but modest conditional premium for buying
weakness. It is concentrated in 2008-2016 and in turbulent years, and its size is close to
plausible retail costs. The pre-registered costs (2 bp per side) are above SPY's quoted
half-spread, so real costs may be lower. Whether A1 survives depends mainly on the cost of
trading at the close, which this data cannot measure.

**Known biases.** A1 and A4 signal and fill at the same close (a real order must be sent
before the close; test 6 measures this on 2016-2026 only). The highs and lows are Yahoo
adjusted daily bars. Early IWM bars have IBS exactly 0 or 1 on 5-8% of days in 2000-2007,
against below 2% later, which suggests poor early high/low data. Daily IBS matches IBS from
1-minute bars closely in 2016-2026 (correlation 0.993). There is no market impact. The 15:59
bar stands in for the closing auction. Index ETFs have no survivorship problem.

**References.** Baltussen, van Bekkum & Da (2019, JFE), "Indexing and stock market serial
dependence around the world"; Nagel (2012, RFS), "Evaporating liquidity"; Connors & Alvarez
(2009), *Short Term Trading Strategies That Work* (practitioner, no peer-reviewed test).
Links in the module's `REFERENCES`.

---

## 3d. Mean reversion B: weekly residual reversal in S&P 500 stocks (`quantdesk/strategies/residual_reversal.py`)

Family `residual_reversal`, id `resid_reversal_sp500`. Pre-registered on 13 Dec 2026, with no
parameter search. Reproduce with `python scripts/research_meanrev.py stocks` (about 1 min).
Results are in `history/snapshots/local-2026-12/resid_reversal_sp500/`.
The daily build runs B1 on the configured 60 large caps (today's list, hindsight, demo
only) with the sector ETFs it downloads. It has no opening prices, so the gap screen is
off, and no membership or liquidity filter applies.

**Idea.** Stocks whose returns over a week were unusually low *relative to the market and
their sector* tend to bounce. The reason is that the move was likely a liquidity shock, not
news (Blitz, Huij, Lansdorp & Verbeek 2013; Dai, Medhat, Novy-Marx & Rizova 2024). Raw
short-term reversal has almost vanished, and turnover is high. The deciding question is
whether the residual version clears costs.

**Mechanics** (everything at the close of t uses data up to t):
1. **Universe.** Point-in-time S&P 500 members with a raw close above $5 and a 60-day median
   dollar volume above $20M. Primary evaluation is 2012-2026, with 2010-2011 as warm-up.
2. **Sector ETF.** At each month end, each stock gets the SPDR sector ETF whose regression on
   SPY plus that ETF has the highest R² over the previous 252 days. This replaces today's
   (not point-in-time) sector labels. The choice is used from the next day. An ETF needs a
   full window to qualify (XLRE from late 2016, XLC from mid 2019). A stock needs a year of
   history.
3. **Residual.** The day-t return minus the fitted value (intercept, SPY, sector ETF) of an
   OLS over the 60 days ending at t−1. The residual is therefore out of sample.
4. **Signal.** The sum of the last 5 residuals divided by the 60-day residual standard
   deviation.
5. **News screen.** A crude stand-in for an earnings calendar, which the store does not have:
   a stock gets no new entry if any day in t−5..t had an overnight gap larger than 3 × its
   60-day daily volatility. Results are reported with and without it.
6. **Portfolio.** Five overlapping tranches. Tranche *i* mod 5 is re-formed on day *i*: long
   the bottom decile and short the top decile, equal weight, 0.5 gross per side, 1/5 of the
   capital. A buy/hold band keeps a name while it stays in the extreme quintile. Between
   re-formations a tranche holds its shares and lets the weights drift. Daily rebalancing to
   constant weights would itself be a free reversal trade.
7. **Variants.** B1 is as above. B2 scales the tranche gross by VIX / its 1-year median,
   capped at 2. B3 holds the long side only, hedged with short SPY × the long basket's
   trailing 60-day beta (what a small account can do). B4 is the same book on the raw 5-day
   return: the naive baseline. The bid-ask bounce check ranks on the signal of t−1.

**Cost model.** 5 bp per side on all turnover, plus 50 bp a year borrow on every short
position (the SPY hedge included). Everything is also run at 10 bp. There is no cash yield;
the book is dollar-neutral.

**Pre-registered pass criteria** (B1, out of sample 2012-2026; all must hold):
1. Net Sharpe at least 0.5 at 5 bp.
2. Net Sharpe above 0 at 10 bp.
3. Bootstrap 95% lower bound above 0.
4. Deflated Sharpe at least 0.95, with 10 trials: B1-B4 with and without the gap screen, plus
   B1 and B4 with the skip.
5. Sharpe excluding 2020 at least 0.3.
6. B1 beats B4, with a paired-bootstrap interval of the Sharpe difference that excludes zero.
7. The skip result is at least 70% of the no-skip result.

### Results (local store, run 13 Dec 2026; observed)

The store state was 6,149 daily files, membership file sha256 `8e189cf5…`, and
`config/ticker_changes.yaml` sha256 `239d31ad…`. The ticker-rename repair was in progress, so
the universe can shift slightly on a rerun. 768 member tickers have prices. Eligible names at
mid-year were 110 in 2000, 295 in 2009, 348 in 2012 and 480 in 2024. Figures are for
2012-2026 at 5 bp unless stated.

| | B1 residual | B2 × VIX | B3 long + SPY hedge | B4 raw 5-day |
|---|---|---|---|---|
| Net Sharpe [95% CI] | **−0.34** [−1.05, 0.27] | −0.03 [−0.86, 0.55] | −0.30 [−0.81, 0.15] | 0.10 [−0.37, 0.54] |
| Net Sharpe at 10 bp | −1.11 | −0.56 | −0.84 | −0.34 |
| Alpha vs SPY (NW t), beta | −2.5% (−1.6), 0.05 | −1.4% (−0.5), 0.08 | −1.7% (−1.5), 0.03 | −1.3% (−0.6), 0.15 |
| CAGR / max drawdown | −1.9% / −35% | −0.6% / −44% | −1.3% / −26% | +0.5% / −32% |
| Gross exposure / turnover a year | 0.97 / 83× | 1.02 / 88× | 0.98 / 45× | 0.94 / 80× |
| Positions opened a year, average days held | 17,600, 6.2 | 17,600, 6.2 | 8,700, 6.2 | 17,000, 6.5 |
| Gross / net per position | +0.05% / −0.05% | +0.05% / −0.05% | +0.41% / +0.31% (long leg, before hedge) | +0.12% / +0.01% |
| Gross return / costs / borrow a year | 2.6% / 4.1% / 0.2% | 4.4% / 4.4% / 0.3% | 1.3% / 2.3% / 0.2% | 5.1% / 4.0% / 0.2% |
| Break-even cost per side | 2.8 bp | 4.7 bp | 2.3 bp | 6.1 bp |
| Deflated Sharpe (10 trials) | 0.01 | 0.11 | 0.01 | 0.23 |
| Sharpe excluding 2020 | −0.76 | −0.61 | −0.44 | −0.04 |
| Without gap screen | −0.45 | −0.09 | −0.34 | 0.06 |
| One-day skip | −0.33 | | | −0.10 |

Sharpe by period at 5 bp. The pre-2010 columns are flagged: survivorship-biased. In this run
62% of members had prices in 2000, 68% in 2006 and 73% in 2009, against 98% in 2024.

| | 2000-2007 ⚠ | 2008-2009 ⚠ | 2010-2019 | 2020-2026 |
|---|---|---|---|---|
| B1 | 0.30 | 0.14 | −0.75 | −0.09 |
| B2 | 0.42 | 0.48 | −0.54 | 0.21 |
| B3 | 0.57 | 0.80 | −0.48 | −0.17 |
| B4 | 1.15 | 0.79 | 0.02 | 0.26 |

**Criteria (B1):**
1. Sharpe at 5 bp −0.34: fail.
2. Sharpe at 10 bp −1.11: fail.
3. Bootstrap lower bound −1.05: fail.
4. Deflated Sharpe 0.01: fail.
5. Sharpe excluding 2020 −0.76: fail.
6. B1 − B4 Sharpe −0.44 [−0.94, −0.09]: fail. The residual version is *significantly worse*
   than raw reversal.
7. Skip ratio undefined, because B1's Sharpe is not positive: fail.

**Verdict: FAIL**, clearly. Weekly gross spreads are far below costs: B1 earns about 2.6% a
year gross against 4.1% of trading costs, and break-even is 2.8 bp per side. The decile spread
of the forward 5-day return was 9 bp a week for the residual signal against 18 bp for the raw
signal (2012-2026, eligible names). Removing the sector and market component removed more
signal than noise in these large caps. 2020 alone made +16% for B1. The other fourteen years
of 2012-2026 together lost 43%, and 2008-09 made +2% net. The gap screen excluded 3% of
candidate name-days and raised Sharpe by about 0.1 throughout. That is a small effect, and
the screen is a crude proxy. VIX scaling (B2) helps, which matches Nagel's liquidity story,
but it stays below zero. The hedged long-only version (B3) fails like B1. The book is
market-neutral in practice (beta 0.05) and sector-neutral (average net weight per sector ETF
group within ±0.3%). Today's pairs result (`pairs_coint`, walk-forward OOS Sharpe 0.23 over
2012-2026) is better than any B variant but also fails. The correlation with B1 is 0.17.
Status stays `research`.

*Inference:* the published residual edge (Blitz et al., 1990-2008) and the industry-relative
edge (Dai et al., 58 bp a month gross, May 2001-2021) do not carry over to a weekly,
equal-weighted, S&P 500-only book after 2012 at realistic costs. Dai et al. form portfolios
monthly, value-weighted, across all stocks, and remove earnings-announcement returns using
actual dates. This test has none of that.

**Known biases.** Survivorship: no delisted stocks, and before 2010 the losers that collapsed
are missing (the long side would have bought them). The gap screen is not an earnings
filter. There is ticker reuse in the membership file. Shorts are assumed always borrowable at
50 bp, with no recalls. Fills are at the signal close, with no impact. The sector ETF choice
by R² sometimes gives unexpected labels (over the last year AAPL and HD fit XLP better than
XLK/XLY, because SPY already holds their own weight). This is part of the pre-registered
definition, not tuned.

**References.** Blitz, Huij, Lansdorp & Verbeek (2013, J. Financial Markets), "Short-term
residual reversal"; Dai, Medhat, Novy-Marx & Rizova (2024, FAJ), "Reversals and the returns to
liquidity provision" (headline numbers checked in the PDF: IRRX 58 bp/month, t 3.29, against
REV 18 bp, t 0.62, May 2001-Dec 2021, value-weighted, monthly); Nagel (2012, RFS); Novy-Marx &
Velikov (2016, RFS), "A taxonomy of anomalies and their trading costs". Links in the module's
`REFERENCES`.

---

## 4. Parameter research (`quantdesk/research.py`)

Each strategy's `research.grid` in the config lists alternative parameter values; every
combination is backtested after each daily close (`--research`).

- **Out-of-sample split:** parameters are ranked on data before `research.split` (a date, or a
  fraction such as 0.7 for the short intraday sample) and then checked on the data after it.
- **Deflated Sharpe ratio** (Bailey & López de Prado 2014): the probability that the best
  in-sample Sharpe is real after accounting for the number of trials, skewness and kurtosis.
  Above 95% counts as significant.
- Results are appended to `history/research/<id>.csv` with the config hash, so the history of
  every run is kept. The Research tab plots in-sample vs out-of-sample Sharpe for each set.
- **Live parameters are never switched automatically.** Promoting a set is a config change, which
  creates a new config version visible in the Evolution card.

### Validation standard (`quantdesk/validation.py`)

Every strategy change is judged out of sample, never by its best in-sample number. The same
yardstick applies to every strategy; defaults are in the `validation:` section of the config.

- **Walk-forward.** Each parameter combination is backtested once over the full history (allowed
  because of the no-look-ahead contract). Time is cut into consecutive test windows (1 year);
  before each, a combination is chosen using only the preceding training window (3 years
  rolling, or everything before it), with an embargo of 5 trading days between the two. The
  chosen combination's test-window returns are stitched into one out-of-sample series. When the
  chosen set changes at a fold boundary, a switching cost (10 bps) is charged, because the
  stitched series would otherwise assume the book changes for free. Given each combination's
  daily gross exposure (`gross=`), the charge scales with it: half the rate on outgoing plus
  incoming gross. Without it the flat 10 bps assumes gross 1, which can dominate the result of
  a low-exposure book (seen with the pairs families, average gross 2-46%).
- **Runner.** `scripts/run_validation.py <id> --source local` runs a strategy's grid at the
  configured cost and at double it and writes `validate()`, the trials, the daily OOS and
  chosen-set returns and a `meta.json` (source, dates, universe, costs, commit, biases) to
  `history/snapshots/local-2026-12/<id>/`. Families can supply `research_data()` (their own
  universe), `validation_report()` (family statistics) and `KNOWN_BIASES`.
- **Plateaus, not peaks.** The selection rule scores each combination by the average training
  Sharpe of itself and its grid neighbours (one step up or down on one parameter). A broad region
  of good values beats a single lucky spike. The plateau report shows the metric per parameter
  value and the neighbours' mean relative to the chosen set (about 1 = plateau, near 0 = spike).
- **Uncertainty.** A stationary block bootstrap (Politis & Romano 1994; block length from the
  Politis-White rule on returns and squared returns) gives a 95% interval for the out-of-sample
  Sharpe and the probability that it is not above zero.
- **Multiple testing.** The deflated Sharpe ratio (Bailey & López de Prado 2014) discounts the
  full-sample Sharpe for the number of combinations tried, their spread, skewness and fat tails.
  Count every combination ever tried for a strategy, not just the current grid.
- A strategy is worth promoting when the walk-forward Sharpe is positive with a bootstrap
  interval mostly above zero, most folds are positive, the choice sits on a plateau and the
  deflated Sharpe is high (above 95% counts as significant).

---

## 5. Should we add arbitrage, market making, or others?

Rule of thumb: on **free daily data, published as a static site**, a strategy fits if its edge
plays out over **days to months** and needs only prices (and maybe slowly changing fundamentals).

| Strategy | Fit | Why |
|---|---|---|
| **Statistical arbitrage** (PCA residual mean reversion, sector baskets) | ✅ Strong | The natural generalisation of pairs; daily data is standard in the academic literature. Phase 2. |
| **Short-term reversal** (1-week losers bounce) | ✅ Good | Simple, daily data, but turnover-heavy, so costs matter. Good test of the cost model. |
| **Risk parity / vol targeting** | ✅ Good | A strong diversified benchmark and the basis for the portfolio layer. |
| **Carry** (bond-ETF term structure, FX via ETFs, dividend yield) | 🟡 Partial | Doable with ETFs; true futures carry needs futures curves, which free sources lack. |
| **Volatility strategies** (VIX term structure via VIXY/SVXY) | 🟡 Partial | ETP data is free, but the products have path dependence and blow-up risk (Feb 2018). Research only. |
| **ETF premium/discount to NAV** | 🟡 Partial | Needs daily NAV from issuers (scrapable). Edge mostly in less liquid ETFs. |
| **Cross-exchange / triangular crypto arbitrage** | ❌ Not here | Needs real-time order books and execution in milliseconds. A daily static site can only show *historical* spreads after the fact. |
| **Merger arbitrage** | 🟡 Partial | Price data is easy, but deal terms and timelines need a curated event dataset. A manual "deal list" config could work. |
| **Riskless arbitrage** (index vs futures, ETF creation/redemption, put-call parity) | ❌ Not here | Exists for microseconds to seconds, captured by firms with co-location and AP status. Daily closes show none of it. |
| **Market making** | ❌ Not here | Earns the bid-ask spread while managing inventory. Needs Level-2 order-book data, queue position, sub-second latency, and exchange connectivity. Daily bars contain no bid-ask, no order flow, no queue. A daily backtest of market making would be fiction. |

**On market making specifically.** If you want to *learn* it, the honest route is a separate
simulation module: a synthetic limit-order-book with a market maker following the
Avellaneda-Stoikov model (inventory-skewed quotes), shown as an educational page. Real research
would use recorded crypto order books (free from exchanges' public websockets, but you need an
always-on recorder, which GitHub Actions is not). I'd keep it out of the core dashboard and add it,
if at all, as a clearly labelled simulation in Phase 3 or later.

**Recommendation:** next additions in this order: (1) PCA stat-arb on a sector universe,
(2) short-term reversal, (3) risk-parity benchmark plus a portfolio layer, (4) ETF NAV
premium/discount. Skip market making and riskless arbitrage unless the project moves to intraday
data and live infrastructure.

---

## Adding a strategy

1. Create `quantdesk/strategies/<family>.py` with `SUMMARY`, `REFERENCES`, `rules(params)`,
   `tickers(params)` and `run(prices, params) -> StrategyOutput` (intraday: `INTRADAY = True`,
   `intraday_tickers(params)` and `run_intraday(bars, params)` returning daily returns).
2. Register it in `quantdesk/strategies/__init__.py`.
3. Add an entry to `config/strategies.yaml`.
4. Add a test in `tests/` (at minimum: runs, finite weights, no look-ahead).
5. Add a `research.grid` to test alternatives out of sample.
6. Optionally add a family panel in `site/assets/app.js` (`extras.kind` picks the panel).
