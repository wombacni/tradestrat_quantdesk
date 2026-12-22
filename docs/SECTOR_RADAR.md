# Sector radar: design (22 Dec 2026)

Purpose: see within seconds which sectors lead or lag, and which large stocks behave unusually, with the reason. End-of-day data, one run a day, clearly dated. Monitoring only: **no signal, no advice**, never called a buy or sell.

## Feasibility (measured)

503 S&P 500 members with 18 months of adjusted daily bars from Yahoo: 22 s, 0 errors, no Twelve Data credits. Size and sector: iShares Russell 3000 holdings file (weight, sector), already used in `quantdesk/universe.py`. The close run (22:45 Berlin) has room; half-hourly runs reuse the last radar.

## Where the data lives

`python -m quantdesk.radar build` runs in close mode only, writes to the market cache (`history/market_cache/radar/`, orphan branch, never main) and every build copies it to `site/data/radar/`. If a run fails or coverage is below 95%, the last good radar stays with its date and a visible "from <date>".
Public site: no raw price histories of single stocks. Published are metrics, the last close, and rebased lines (start = 100, relative to sector or market) of the **selected** stocks only.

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
