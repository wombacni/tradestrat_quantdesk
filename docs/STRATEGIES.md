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

**Known weaknesses / next steps.**
- Hand-picked pairs carry hindsight. Next: automated screening within sectors, re-run yearly,
  with out-of-sample evaluation.
- Rolling OLS β lags regime changes. Next: Kalman-filter β.
- Pairs break permanently (mergers, business-model shifts). The stop and the cointegration gate
  limit damage, but do not prevent it.

---

## 2. Momentum (`quantdesk/strategies/momentum.py`)

### Cross-sectional: sector rotation
Rank the 11 SPDR sector ETFs on 12-month return skipping the last month (the "12-1" signal; the
skip avoids short-term reversal). Hold the top 3 equally weighted, rebalance at month-end.
`absolute_filter` (dual momentum) moves a slot to cash when the winner's own return is negative,
which historically cuts crash drawdowns.

### Time-series: multi-asset trend
For SPY, EFA, EEM, TLT, IEF, GLD, DBC, VNQ: long if the 12-month return is positive, short if
negative. Each sleeve is sized to a 10% volatility target from 63-day realised vol, gross capped
at 1×. This is the classic managed-futures trend recipe using ETFs.

**Diagnostics:** current ranking with scores, rebalance history, holdings.

**Known weaknesses / next steps.** Sector ETFs only start in 1998 (XLRE 2015, XLC 2018), so the
universe grows over time. Momentum crashes in sharp reversals (2009, 2020). Next: single-stock
momentum on a broad universe with volatility scaling, and residual (factor-neutral) momentum.

---

## 3. ETF vs basket: tracking-error stat-arb (`quantdesk/strategies/etf_tracking.py`)

**Idea (your original one).** An ETF and its holdings should move together. When the ETF
temporarily diverges from a basket of its main constituents, bet on convergence.

**Mechanics.**
1. Every 21 days, fit non-negative weights so that the basket of the 15 largest holdings best
   replicates the ETF's daily returns over the last 126 days (NNLS regression).
   Fitting weights from returns, instead of loading today's holdings file, avoids look-ahead
   bias and adapts automatically to index rebalances.
2. The fitted weights are only used **from the next day on** (tested in `tests/`).
3. Residual = ETF return − basket return; spread = cumulative residual; z-score over 60 days.
4. z > 2 → ETF rich → short ETF, long basket. z < −2 → the reverse. Exit at |z| < 0.5 or after
   20 days. Each side is half the book; the basket leg uses the fitted weights (beta-matched).

**Diagnostics:** basket weights, fit R², weight sum, rolling tracking error, ETF vs basket growth,
spread z-score with bands.

**Honest assessment.**
- The *textbook* ETF arbitrage (ETF price vs its NAV) is done intraday by authorised
  participants who can create/redeem shares. Premiums on liquid US ETFs like XLK close within
  seconds to minutes. On daily closes we cannot capture that, and we should not pretend to.
- What daily data *can* capture is slower divergence between the ETF and a partial basket:
  the ETF's remaining holdings, index reweights, and sector-internal dispersion. It's a
  stat-arb trade, not riskless arbitrage, and it carries basket-vs-rest-of-index risk.
- Concentrated ETFs (XLK, XLE, SMH) are better candidates because a 15-name basket covers most of
  the index. Broad ETFs (SPY) need hundreds of names to replicate.
- Better versions for later: (a) daily NAV premium/discount from issuer files, on less liquid ETFs
  (international, fixed income) where premiums persist; (b) intraday data (Alpaca minute bars) for
  the real ETF-vs-basket arbitrage.

---

## 4. Should we add arbitrage, market making, or others?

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

1. Create `quantdesk/strategies/<family>.py` with `tickers(params)` and
   `run(prices, params) -> StrategyOutput`.
2. Register it in `quantdesk/strategies/__init__.py`.
3. Add an entry to `config/strategies.yaml`.
4. Add a test in `tests/` (at minimum: runs, finite weights, no look-ahead).
5. Optionally add a family panel in `site/assets/app.js` (`extras.kind` picks the panel).
