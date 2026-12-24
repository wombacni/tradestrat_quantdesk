# Sector radar: design (22 Dec 2026)

> Since 22 Dec 2026 the panel is a tab of its own (`#/m/sectors`), not part of the Overview: the Overview shows
> prices of today, this tab closing prices. Where the text below says "Overview", read that tab.

Purpose: see within seconds which sectors lead or lag, and which large stocks behave unusually, with the reason. End-of-day data, one run a day, clearly dated. Monitoring only: **no signal, no advice**, never called a buy or sell.

## Feasibility (measured)

503 S&P 500 members with 18 months of adjusted daily bars from Yahoo: 22 s, 0 errors, no Twelve Data credits. Size and sector: iShares Russell 3000 holdings file (weight, sector), already used in `quantdesk/universe.py`. The close run (22:45 Berlin) has room; half-hourly runs reuse the last radar.

## Where the data lives

`python -m quantdesk.radar build` runs in close mode only, writes to the market cache (`history/market_cache/radar/`, orphan branch, never main) and every build copies it to `site/data/radar/`. If a run fails or coverage is below 95%, the last good radar stays with its date and a visible "from <date>".
Public site: no raw price histories of single stocks (the private site shows them, [HOSTING.md](HOSTING.md)). Published are metrics, the last close, and rebased lines (start = 100, relative to sector or market) of the **selected** stocks only.

## Universe and selection

All current S&P 500 members (share classes merged to the more traded one), sector from the holdings file, sector benchmark = its SPDR ETF, market = SPY. The shown stocks are not fixed; they are chosen again every day by rule:

- For horizons h = 5, 21, 63, 252 sessions: excess return over the sector ETF and over SPY.
- *Unusualness* z_h = beta-adjusted excess return against the sector, divided by the stock's own residual volatility x sqrt(h). Beta and residual volatility from the 252 sessions **before** the horizon starts, so a big move does not hide itself.
- Relative volume = 5-session mean against the 63 sessions before it; volatility ratio = 21-session against 252-session volatility and its percentile in the past year.
- *Attention score* = largest of the standardised signals (1W, 1M and 3M move, volume, volatility), with a small bonus for size; the reason shown is the signal that won.
- Per sector: leaders and laggards (1M excess return, at least 1 sigma), unusual (attention score), and largest (by weight), about 8 each, a stock may appear in several. Across the market: top 10 leaders, laggards, unusual.
- Tags in plain words, each with a fixed rule: "strong week in a weak quarter" and the reverse (1W and 3M of opposite sign, both beyond 1 sigma), "near 52-week high", "far below 52-week high", "volume 2x normal", "calmer than usual", "more volatile than usual", "new on the list", "earnings-sized gap" (one day beyond 4 sigma).
- Honest note on the page: among 500 stocks about 25 look unusual at 2 sigma by chance on any day.

## Shared risk metrics

`quantdesk/risk_metrics.py`: pure functions on arrays or frames, no look-ahead, tested against hand-computed cases: EWMA and realised volatility, percentile in the past year, downside deviation, average true range in percent, beta and residual volatility, maximum and current drawdown, distance to moving averages in ATR, historical 95% loss, relative volume. The later risk layer for strategies uses the same functions.

## Page

Market, Overview, between the tiles and the markets table: a panel **Sectors and outliers**, "end of day 21 Dec". One control: horizon 1D, 1W, 1M, 3M, 1Y (default 1M). One switch: "against S&P 500" or "absolute". Eleven sectors sorted by strength; each shows its name, a bar around zero, the figure, the share of its stocks beating the sector's benchmark, and its strongest and weakest outlier.
First entry "Whole market". The old "Sectors" tile links here.

Tap a sector: detail view with its own address (`#market/sector/XLK`), back works. Headline sentence, sector line against the S&P 500, then tabs Unusual, Leaders, Laggards, Largest. Row: name and ticker, small relative line, 1W, 1M, 3M, 1Y against sector or market (switch), relative volume, volatility state, reason tag. Sortable. No more than needed: details on tap.
Tap a stock: relative line against sector and market over the chosen horizon, a horizon table (stock, sector, market, difference, how unusual), risk (volatility now and usual, beta, drawdown, average daily range, 95% loss), volume, distance to 50- and 200-day average and 52-week high, and one plain sentence on why it is listed. Search (`>` Find) knows the stocks.

Look: the existing calm terminal style, tabular figures, sign and position carry the meaning (not colour alone), readable at 375 px, keyboard and screen reader usable, no library, no build step.

---

# Build notes (22 Dec 2026)

## Decisions that refine the design above

1. **Members, sector and weight come from one file**: the iShares Core S&P 500 ETF (IVV) holdings, instead of a member list from
   one source and sector and weight from the Russell 3000 file. One request, one date, weights are S&P 500 weights. If it fails, the
   last good member list in the cache is used (its date is shown). Display names: NASDAQ Trader directory, `config/names.yaml` wins.
2. **History: 26 months, not 18.** The 1-year horizon needs beta and residual volatility from the 252 sessions before it (505 closes).
   Measured: 515 symbols, 569 sessions, 19 s.
3. **"× usual" instead of "sigma" on the page.** z is shown as "3.1× its usual size"; 1× = one standard deviation of the stock's own
   move after taking out the sector. Same vocabulary as "times a normal day" on the rest of the page.
4. **Volume and volatility signals are measured against the typical stock of the day** (the cross-sectional median is taken out), so
   an expiry Friday or a holiday week does not make all 500 stocks "unusual". Only increases count for the attention score.
5. **Base rate from data, not only theory**: next to the 4.6% a normal distribution gives, the page shows how many stocks passed 2×
   on a typical day of the past quarter.
6. **"One-day jump" instead of "earnings-sized gap"**: we do not know the cause.
7. **Relative line**: (stock / sector) rebased to 100. It compounds, the table shows simple differences in percentage points; the (i) text says so.
   Stock against market = stock/sector line x sector/market line, so one line per stock is stored.
8. **Leaders and laggards follow the chosen horizon** (rule: at least 1× usual in that direction, ranked by excess return, 8 per sector,
   10 for the whole market). Unusual and largest do not depend on it.
9. **Addresses** follow the existing router: `#/m/sector/XLK/<tab>/<horizon>`, `#/m/sector/market/...`, `#/m/stock/NVDA`.
10. Two panes on the overview: sectors left, whole-market outliers right. Each sector row shows its bar **and every one of its
    stocks as a tick on the same axis**, so an outlier is visible before anything is clicked.

## Data contract: `site/data/radar/`

Horizon arrays always have the order `["1d","1w","1m","3m","1y"]` = 1, 5, 21, 63, 252 sessions. Returns are fractions (0.0123 = 1.23%), total
return (dividends included), 4 decimals. Missing = null. `z` values: 2 decimals.

`index.json` (below 80 KB):
```
schema 1 · asof "2026-12-21" · generated_at · source · synthetic · stale (bool, set when publishing: a newer completed session exists)
status {last_attempt, ok, message}
universe {name, holdings_asof, members, companies, used, coverage, left_out: [{t, n, why}], left_out_counts {why: n}}
horizons [...]  sessions [1,5,21,63,252]  base [date of the close each horizon starts from]
market  {id "market", etf "SPY", name "Whole market", n, ret[5], up[5] (share of stocks that rose), beat[5] (share ahead of SPY), best[5], worst[5] (tickers or null)}
sectors [{id "XLK", name, short, n, weight, ret[5], rel[5] (minus SPY), z[5] (against SPY), ahead[5] (share of its stocks ahead of the sector ETF),
          up[5], best[5], worst[5] (first leader / first laggard against the sector, ticker or null), vol21, volp}]
stocks  {t[], n[], s[] (index into sectors), r[] ([5 returns]), u[] (bit mask: bit i = |z| >= 2 against the sector on horizon i, bit 5+i = against the market)}
lists   {unusual [t..], leaders {"1d": [t..], ...}, laggards {...}}      whole market, against SPY
notes   {t: {why, tags[]}}      for every ticker in lists
chance  {theory (4.55% of used), found[5], typical[5] (median daily count over the past quarter; null if too little history)}
```
`<ETF>.json`, e.g. `XLK.json`, and `market.json` with the same shape:
```
schema, asof, id, etf, name, short, synthetic, n, weight
ret[5], rel[5], z[5], ahead[5], up[5], mret[5] (SPY)
risk {same keys as a stock's risk block}
days [63+1 dates]  weeks [~52 dates, every 5th session back from asof]
line {d[], w[]}     sector ETF / SPY, first value of each = 100   (market.json: null)
lists {unusual, leaders{h}, laggards{h}, largest}
rows [{t, n, s (sector id), w (weight %), last (unadjusted close), ret[5], z[5] (against the sector), zm[5] (against the market),
       beta, betam, vol21, vol252 (daily), volp (0..1), ewma (daily), dn (downside deviation, daily), atr (fraction of price), dd (now against the 52-week high close, <= 0),
       mdd (deepest drawdown of the past year, <= 0), p52 (0..1 position in the 52-week range), var95 (1-day loss, > 0), rv (relative volume), rvz, volz,
       d50, d200 (distance to the average, fraction), a50, a200 (same in average daily ranges),
       score, why (short), say (one sentence), tags [text], in [lists it is on, e.g. "unusual","leaders:1m"], line {d[], w[]} (only if on a list)}]
```
Sector files hold every used stock of the sector; `market.json` holds the listed ones only and its lines are stock / SPY.

### Additions after the independent check (22 Dec 2026)

- `own[5]` in every sector block (index and file, against SPY) and in every stock row (against the sector), `ownm[5]` in stock rows (against the market):
  the return the benchmark's move does not explain, `exp(log return - beta x benchmark log return) - 1`, with the beta used for z. The page shows it as
  "own move"; `z` ("x usual") is the size of **this** figure, not of the plain difference.
- `index.listz {leaders {h: [zm..]}, laggards {h: [zm..]}}` parallel to `lists`, so a leader or laggard shows the reason for its own list and span.
- `index.alias {"GOOG": "GOOGL", ...}`: merged share classes, for the find box.
- `in` also carries the whole-market lists, prefixed `market:` (`market:laggards:1d`); such stocks have a line and a fitting `say`.
- `weeks` has 52 points, the first exactly 252 sessions back. `market.json`: `rel` zeros, `z` null. Unusual lists need a signal of at least 2.
  `members` counts listed lines, `companies` merged ones. Falls are tagged "one-day drop".
- `chance` text: the honest comparison is `typical`; `theory` is the bell curve only.

- **Session calendar from the data**: the dates most stocks have, cross-checked with `feeds.calendar`; SPY or a sector ETF with a hole fails the build.
- **`adjustments` in `config/radar.yaml`**: spin-offs and distributions Yahoo does not record (Aptiv/Versigent, Skydance warrants), restated on the ex-date. The build
  log lists other suspicious gaps; add an entry there when one is confirmed.

## Status (22 Dec 2026): built and checked, not merged

- [x] risk_metrics.py, radar.py, config, workflow step, tests
- [x] page: overview panes, sector view, stock view, find, date line fix
- [x] independent check (13 findings, all fixed except the sort order that resets on Back or theme switch); new fields recomputed a second time
- [x] docs (DASHBOARD.md, MARKET.md), CHANGELOG
- [x] ruff (clean export), pytest, synthetic pipeline, screenshots
- [ ] after the merge: look at the first close run in GitHub Actions (are iShares and Yahoo reachable from the runner, run time of the step)
