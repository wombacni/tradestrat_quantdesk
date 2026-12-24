# Market overview: methods

The home page answers two questions every trading day:

1. **Where is money rotating?** Which sectors and styles are attracting capital, and which are losing it.
2. **How unusual is today?** For each asset: is today's move, and the current volatility,
   inside the range that is normal *for that asset right now*?

Everything is descriptive statistics, recomputed on every run, with parameters in
`config/market.yaml`. Code: `quantdesk/market.py`.

---

## 0. World markets board

The Overview opens with a board of the major markets, grouped by category (config: `world` in
`config/market.yaml`):

| Category | Instruments | Source |
|---|---|---|
| Equities | S&P 500, Nasdaq 100, Euro Stoxx 50, DAX, FTSE 100, Nikkei 225, Emerging markets (EEM) | Yahoo index quotes (EEM: Twelve Data first); FRED closes as cross-check when a key exists |
| Commodities | Gold, silver, Brent, WTI (front-month futures) | Yahoo (returns checked against GLD, SLV, USO and FRED) |
| Bonds | US 2Y / 10Y / 30Y, Bund 2Y / 10Y yields | US Treasury par yield CSV and Bundesbank term structure (official, final), Yahoo ^TNX/^TYX as a provisional live overlay, FRED as an identical-republication check |
| FX | EUR/USD, USD/JPY, GBP/USD, dollar index | Twelve Data (real time on the free plan), Yahoo as cross-check; ECB reference rates daily |

Prices get the same statistics as every other asset (normal day, ranges, levels) and a page on the
Volatility tab. Yields are levels: changes are in basis points, and the normal day is the EWMA standard
deviation of daily yield changes. Each yield lists sources in order and falls back to the next one;
FRED is a last resort because it times out from GitHub's runners. The data layer is built so a
Bloomberg feed can replace these sources later.

## 1. Volatility ranges

### Is "2 sigma" the right standard?
Mostly yes, with two caveats the dashboard handles explicitly:

- **σ has to be estimated, and it changes.** A fixed σ from the last 10 years would call every
  day in 2020 a 4σ event and every day in a calm year a non-event. We use an **EWMA**
  (exponentially weighted) estimate, the RiskMetrics standard with λ = 0.94. It gives the
  last ~20 days most of the weight, so the ranges adapt within days when the regime shifts.
  That is the "constantly adapting" behaviour you asked for.
- **Markets have fat tails.** If returns were normal, about 4.6% of days (roughly one day a month)
  would move more than 2σ. Real assets usually do so more often, and 4σ+ days happen far more
  than a normal curve predicts. So the volatility table shows both the 2σ flag and the
  **empirical** count of 2σ days over the past year, next to the theoretical 4.6%.

Rules of thumb used across the page: |z| < 1 is ordinary, 1-2 is notable, ≥ 2 is unusual
(flagged in orange), ≥ 3 is rare.

### Units: per day and per month, not per year

Annualized volatility (e.g. "20%") is the industry convention, but it is hard to act on. Since v0.4
the dashboard leads with the units a trader uses and keeps the annualized number as secondary detail:

- **Normal move**: the current EWMA σ per day, and scaled by √5 and √21 to a week and a month
  (square-root-of-time rule). "S&P 500 normal day ±1.3%" means a typical day moves about that much.
- **Today vs normal**: the σ move written as a multiple, e.g. "2.3×" = 2.3 times a normal day.
  Beyond 2× happens on roughly 1 day in 20 if returns were normal.
- **Next-month range**: price × exp(±σ·√21), the 68% (1σ) and 95% (2σ) range for the next 21 trading days.
- **Volatility level**: Low / Normal / High / Extreme from the 1-year percentile (<20%, 20–80%, 80–95%, ≥95%).
- **Big days**: count of beyond-2σ days in the past year vs the ~4.6% a normal distribution would give.
  Many more than expected = fat tails, so the 2σ ranges understate risk.
- **VIX implied daily move**: VIX / 100 / √252, e.g. VIX 16 implies about ±1.0% per day for the S&P 500.

The realized-volatility chart is plotted per day (annualized value ÷ √252).

### The measures

| Measure | Definition | Answers |
|---|---|---|
| **σ move** | today's log return ÷ yesterday's EWMA daily σ | "Was today a big day *for this asset*?" Uses yesterday's σ so the shock doesn't hide itself. |
| **Expected daily range** | ±1σ and ±2σ in %, from the current EWMA σ | "How much should I expect it to move tomorrow?" |
| **Realized volatility** | 20-day standard deviation of daily log returns, annualised | Current volatility level |
| **Normal volatility range** | 1-year mean of realized vol ± 2 standard deviations | "How far off its mean volatility is the asset trading?" Shown as the range bar and the shaded band. |
| **Vol z-score / percentile** | (current − 1y mean) / 1y SD; rank vs past 1y and 5y | Same question as one number. Percentiles don't assume normality. |
| **Bollinger bands** | 20-day mean ± 1σ and ± 2σ of price | Whether price is stretched relative to its recent average ("Band pos." column) |
| **Expected-move cone** | price × exp(± k · σ · √h) for the next 21 trading days | Forward 1σ / 2σ price range, the same logic options traders use for implied moves |
| **Volatility cone** | realized vol at 10/20/60/120 days vs its 5-year min, quartiles and max | Whether volatility is cheap or rich at each horizon (Burghardt & Lane) |

Implied volatility: VIX (30-day S&P 500 implied vol) and VIX3M. **VIX / VIX3M > 1** (inverted
term structure) means markets price more near-term than medium-term risk, a classic stress signal.
Per-stock implied vol is not freely available; this is a planned upgrade.

---

## 2. Rotation: where the money goes

True "money flow" (who bought and who sold) is not observable from public data: every share
bought is a share sold. What *is* observable, and what professionals use as proxies:

| Measure | Definition | Reading |
|---|---|---|
| **Relative performance** | sector return − S&P 500 return (1D, 5D, 20D) | Price is where flows show up first |
| **Dollar-volume share shift** | sector's share of total sector-ETF dollar volume today − its 20-day average share | Where trading activity concentrates today, in percentage points |
| **Relative volume (RVOL)** | volume ÷ 20-day average; intraday it is **time-of-day adjusted**: volume so far ÷ average volume by the same time on prior days | Volume is U-shaped through the day, so an unadjusted 11:00 RVOL is meaningless |
| **Up/down volume balance** | (dollar volume on up-bars − on down-bars) ÷ total, 5-minute bars | A rough buying vs selling pressure proxy (tick rule) |
| **Rotation map (RRG-style)** | x = trend of relative strength vs SPY (RS-Ratio), y = momentum of that trend (RS-Momentum), both normalised to 100 | Sectors typically rotate clockwise: Improving → Leading → Weakening → Lagging |
| **Risk-appetite spreads** | long-short returns: cyclicals − defensives, tech − industrials, growth − value, small − large, equal − cap weight, stocks − bonds, credit − Treasuries, gold − dollar | z-score of the 5-day spread vs its 1-year distribution says whether a rotation is unusual |
| **Sector correlation and breadth** | average pairwise 60-day correlation of sector returns; share of assets above their 50/200-day averages | High correlation = macro-driven market where rotation matters less |

The **"What stands out"** box ranks sectors by a composite (cross-sectional z of relative return +
z of volume-share shift) and writes plain sentences only when a statistic crosses a threshold.
It is a reading aid, not a signal.

The rotation map follows the public idea of Relative Rotation Graphs (RRG®, Julius de Kempenaer).
The exact JdK formulas are proprietary; ours is a documented approximation:
`RS-Ratio = 100 + z(rs / EMA50(rs) − 1)`, `RS-Momentum = 100 + z(ΔRS-Ratio over 10 days)`,
z-scores over a trailing year per sector.

---

## 3. Data and refresh

- **Sources** (`config/data_sources.yaml`, design in `docs/DATA_LAYER.md`): Twelve Data is primary for
  the 27 US ETFs and FX (real-time quotes, raw and adjusted daily history); Yahoo carries indices,
  futures, VIX and the dollar index and supplies consolidated volume; official feeds (Treasury,
  Bundesbank, ECB, NY Fed, optionally FRED) carry yields. Several sources are compared on every
  run; deviations are logged and one value is chosen by fixed rules, never averaged. The footer of
  the Overview says which sources are live, the age of the newest value and how many checks
  passed; each row's tooltip names its source, time and deviation. Without a Twelve Data key the
  page runs on Yahoo and says so.
- **Daily**: adjusted close (Twelve Data `adjust=all`, Yahoo as cross-check and for volume), 6 years.
- **Intraday**: 5-minute bars for the 11 sector ETFs and SPY, last 30 days (Yahoo serves up to 60),
  used only on the Market page.
- **Refresh**: every 30 minutes, 06:07-21:37 UTC on weekdays (cron `7,37 6-21 * * 1-5`), plus the
  close run 45 minutes after the NYSE close (22:45 in Frankfurt; backup cron 22:30 UTC). A run refetches only stale items of markets that are open, within the
  Twelve Data budget of 640 of 800 daily credits (about 480 used on a US trading day); weekends
  and holidays fetch nothing and skip the deploy. The cache is committed (orphan branch
  `market-cache`), so a page view or a build never costs a credit and the browser never calls a
  data API. GitHub's scheduler can start runs hours late, so `market-clock.yml` starts them at
  the right minute (docs/DATA_LAYER.md section 4); every value
  carries its own "as of", and "intraday" means "as of the last run".
- **Sector ETFs as the lens.** Sector ETF volume includes creation/redemption and hedging activity,
  so it is a proxy for sector demand, not a census of it.

## 4. Caveats

- Statistics describe the past; a 2σ range is not a forecast that price will stay inside it.
- Volume on the latest daily bar is partial while the market is open. The rotation table uses the
  time-of-day adjusted intraday RVOL when intraday data is available.
- Yahoo data is unofficial and can contain errors or gaps.

---

## 5. Sector radar

Which sectors lead or lag, and which large stocks behave unusually. End-of-day data, built once a
day, **descriptive only**. Code `quantdesk/radar.py`, shared measures `quantdesk/risk_metrics.py`,
parameters `config/radar.yaml`; design and file contract in `docs/SECTOR_RADAR.md`.

### Data
- **Members, sector, weight**: the iShares Core S&P 500 ETF holdings file (one request, one date).
  Share classes are merged to the more traded one. If the download fails, the last good list is
  used and its date is shown. Display names: NASDAQ Trader directory, `config/names.yaml` wins.
- **Prices**: about 27 months of daily bars from Yahoo (no Twelve Data credits), only **completed**
  NYSE sessions (half days included, 20 minutes after the close at the earliest). Sector benchmark:
  its SPDR ETF; market: SPY. Returns include dividends.
- **Calendar**: the sessions are the dates most stocks have a price for (and the exchange calendar
  calls sessions). If SPY or a sector ETF lacks one of the last 505, the build fails and the last
  good radar stays: figures against a fund with a hole would be wrong. A day nobody has is fine.
- **Spin-offs and warrants Yahoo does not record** look like a fall that never happened to a holder.
  They are listed in `config/radar.yaml`, `adjustments` (ex-date and value received per share, from
  the first traded price of what was distributed), and the ex-date return is restated with the price
  store's correction loader, which scales all earlier prices: Aptiv (Versigent, 1 Apr 2026: stored
  -10.6%, true +2.8%) and Skydance (warrants, 14 Oct 2026: stored -23.8%, true -0.1%). The build log
  lists other large falls at the open without a split record, for a human to check.
- **Nothing raw is stored.** The cache is pushed to a public branch, so it holds figures, the last
  close and rebased lines (start = 100, against sector or market) of listed stocks only. The private site
  also has the daily prices ([HOSTING.md](HOSTING.md), "Private data").

### Measures (horizons 1, 5, 21, 63, 252 sessions)
| Measure | Definition |
|---|---|
| **Gap** | stock return minus sector ETF return (or minus SPY) |
| **Own move** | exp(log return − β × the benchmark's log return) − 1: the part the benchmark's move does not explain (`own` against the sector, `ownm` against the market) |
| **× usual (z)** | the size of the **own move**, not of the plain gap: (log return − β × benchmark log return) ÷ (residual daily volatility × √h). β and the residual volatility come from the 252 sessions **before** the horizon starts (at least 60), so a large move cannot hide itself |
| **Relative volume** | mean of the last 5 sessions ÷ mean of the 63 before them |
| **Volume / volatility signal** | log relative volume (log 21-day volatility) against the stock's own past year, minus the median of all stocks that day; only increases count |
| **Attention score** | the largest of \|z\| over 1 week, 1 month, 3 months, the volume and the volatility signal, plus up to 0.3 for size (by weight rank) |
| **Risk block** | EWMA and realised volatility and its percentile, downside deviation, average true range in %, beta, drawdown now and deepest of the year, 52-week range position, historical 95% one-day loss, distance to the 50 and 200 day average |

### What is shown
- Per sector (8 each) and for the whole market (10 each), chosen again every day: **unusual**
  (strongest signal at least 2×, ranked by score), **leaders** and **laggards** per horizon (at least
  1× usual in that direction, ranked by the gap), **largest** (by weight). A list can be short or empty.
  A stock on a whole-market list only is marked `market:...` in its sector file and explained against
  the S&P 500.
- Tags have fixed rules (`config/radar.yaml`), e.g. "strong week in a weak quarter" (1 week at least
  +1×, 3 months at most −1×), "one-day jump" or "drop" (a day in the last five sessions with a gap beyond 4× usual and an own
  move of at least twice a usual day).

### Base rates: many unusual stocks are chance
A bell curve would put 4.6% of stocks beyond 2× (about 23 of 500). Real stocks do it more often:
over all days that can be measured (data of 21 Dec 2026) the share was 5.3% (1 day), 6.1% (1 week),
6.5% (1 month), 6.4% (3 months) and 10.0% (1 year). Fat tails, an estimated β and, over long spans,
a drift that adds up all play a part, and stocks move together, so single days differ a lot. The
honest comparison is therefore the **typical** day of the past quarter, shown next to today's count;
the bell-curve figure is only a reference. An outlier is a reason to look, not evidence of anything
that will follow.

### Data checks, and what they cannot detect
A stock is left out, with the reason listed, when its latest bar is older than the session, it has
fewer than 64 closes, a price is not positive, a large move came with little trading (25% or more
and beyond 6 usual days), a price jumped by a split ratio without a split record, a spike was undone
the next day, or an odd split ratio (how Yahoo records many spin-offs) coincides with a move of 15%
or more. A large fall or rise with heavy trading stays. The build needs at least 95% of companies,
otherwise the last good radar stays with its date.

One stock whose figures cannot be computed is left out and counted; it never stops the build, and a
missing bar only blanks the figures that need it.

Not detected: a spin-off or special distribution without any record that looks like an ordinary
heavy-volume fall and is not in `adjustments`; small errors (a wrong print of a few percent, a wrong dividend); volume around a
spin-off, which the provider's adjustment can distort for some months; a wrong sector in the
holdings file (stocks that follow another sector fund much more closely are only logged: fertiliser
and chemical makers with energy, waste haulers with staples, which is how they trade, not an error).
A large company is part of its own sector ETF, which narrows its gap. The member list is today's, so
nothing here may be used for a backtest.

### Refresh
The close run builds the radar into `history/market_cache/radar/`; other runs build it only when
none exists. A cached radar counts only if every file parses and fits together. Every build of the
site copies it to `site/data/radar/` and marks it `stale` when a newer session ended more than 180
minutes ago (the 21:37 UTC run in US summer comes 97 minutes after the close, before the backup
close run). `python -m quantdesk.radar build --force` rebuilds it.

