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

---

## 2. Trend pullback (`quantdesk/strategies/pullback.py`)

**Idea.** Buy strength after a rest: an asset that ran up strongly, corrected by a meaningful
share of that run, and then shows momentum again. The exit is the correction low: if the low
breaks, the setup has failed.

**Mechanics (per asset, decided at the close of day t).**
1. **Trend:** the up-move from the lowest close to the highest close inside the `lookback`
   window (252d), with the low before the high, is at least `min_return`.
2. **Correction:** since that high, price has fallen by at least `retrace` (e.g. 1/3) and at most
   `max_retrace` of the up-move. The lowest close after the high is the *correction low*.
3. **Entry:** the `fast` moving average crosses above the `slow` one after the correction low.
4. **Exit:** a close below the correction low (optionally also on the MA cross back down,
   `exit_on_cross_down`, which research tests as a variant).
5. **Sizing:** equal weight, `1 / max_positions` per position; when more signals fire than
   slots, earlier entries keep their slot and new ones are ranked by the up-move.

Two configurations:

| id | Universe | Trend | Correction | Cross |
|---|---|---|---|---|
| `pullback_indices_lt` (long-term) | 18 country / index ETFs | ≥ 15% in 12 m | 33–100% | 50 over 200 |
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

Intraday strategies on 5-minute bars, flat every night. They return daily P&L directly instead
of weights. Sessions: US 09:30–16:00 New York (15:30–22:00 Berlin), Europe 09:00–17:30 Berlin.

### Intraday momentum (`mode: intraday_momentum`)
Signal = return from yesterday's close to the end of the first 30 minutes. Trade the last 30
(or 60) minutes in that direction; skip days where the signal is smaller than `min_move`.
*Gao, Han, Li & Zhou (2018, JFE)*: on SPY 1993-2013 the first half-hour predicts the last
half-hour, more strongly on volatile, high-volume and news days. *Li, Sakkas & Urquhart (2022,
JFM)* find the effect in 16 international index markets (Sharpe ≈ 0.9 Germany, 1.2 France / UK),
strongest in crises and on illiquid days.

### Opening range breakout (`mode: orb`)
The first `or_minutes` candle sets the range and the bias (up candle = long only, down = short
only). Enter on a break of the range in the bias direction, stop at `stop_atr` × 14-day ATR,
optional target in multiples of risk, otherwise exit at the close.
*Zarattini, Barbon & Aziz (2024, SSRN 4729284)*: a 5-minute ORB on the 20 "stocks in play" with
the highest relative volume each day earned a Sharpe of 2.81 (2016-2023); the same rule on all
stocks only 0.48, and longer ranges were weaker. *Zarattini & Aziz (2023)* show a positive but
smaller edge on QQQ alone. Crabel (1990) is the practitioner origin.

**What we run.** Yahoo has no relative-volume screen across thousands of stocks, so the
stocks-in-play version is not feasible yet (a Bloomberg upgrade). We test both modes on index
proxies: SPY / QQQ for the US open and the DAX (^GDAXI) for Europe.

**Data limits.** Yahoo serves only ~60 days of 5-minute bars. Every close run appends the new day
to `history/intraday/*.csv.gz`, so the sample grows by one session per day. Results with fewer than
~250 sessions or |t| < 2 are not evidence. The Signals tab shows hit rate, profit factor, t-stat,
how often the opening bias held to the close, and the latest 20 sessions.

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
