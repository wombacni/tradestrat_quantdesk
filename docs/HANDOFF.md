# Handoff: strategy research on the large local dataset

_Written 13 Dec 2026 by the cloud session that planned this work. A session running on the
owner's Mac continues from here. Delete this file when the work is merged._

## How the owner wants the work done
- Plan and decide with the strongest model; delegate execution to subagents on Sonnet 5.5 or
  Opus 5.5 depending on difficulty, to save usage.
- Results of the one-off large run are stored and pushed. The raw data stays local
  (`data/store/`, git-ignored). The repo is **public**: never upload the data bundle to it.
- Goal: statistically robust, profitable models. Judge every change out of sample, not by the
  best in-sample number.

## Done and pushed on `claude/funny-keller-2nxucr`
- Removed `pullback_indices_lt`, `open_us_momentum`, `open_eu_momentum` and the
  `intraday_momentum` mode. Overview cards no longer show strategy descriptions.
- Local data layer: `quantdesk/store.py`, `quantdesk/providers/` (yahoo, alpaca, dukascopy,
  csvdir, bloomberg), `quantdesk/universe.py`, `quantdesk/refdata.py`, `quantdesk/fetch.py`,
  `scripts/fetch_data.py`, `config/data.yaml`, `--source local` in the pipeline,
  `load_panel()` for OHLCV. See `docs/DATA.md`.
- **Not yet exercised against live services** (the cloud container could not reach them): the
  Yahoo, Alpaca, Dukascopy, iShares, NASDAQ Trader and FRED calls. First job locally is the
  smoke test below, fixing whatever the real APIs return differently. Check one known split
  (e.g. NVDA June 2024) for correct adjusted prices and `close_raw`.

## Step 1: download (on the Mac)
```
python3 -m venv .venv && source .venv/bin/activate && pip install -e ".[data,dev]"
export ALPACA_API_KEY=... ALPACA_SECRET_KEY=...        # free Alpaca account
python scripts/fetch_data.py all --limit 5 --start 2024-11-01    # smoke test
caffeinate -i python scripts/fetch_data.py all                   # full run, resumable
python scripts/fetch_data.py status
```
Data: daily OHLCV from 2000 for about 6,000-8,000 US stocks and about 150 ETFs (Yahoo);
1-minute QQQ and SPY from 2016 (Alpaca, SIP feed); 1-minute DAX CFD from about Oct 2013
(Dukascopy, stored as `^GDAXI`); sectors (iShares IWV); S&P 500 membership over time
(fja05680/sp500); T-bill rate (FRED DTB3). Optional: `intraday.stocks.enabled` in
`config/data.yaml` for 1-minute bars of the 200 most liquid stocks.
Known biases: no delisted stocks (survivorship), DAX is a CFD quote, ticker reuse in old
membership data.

## Step 2: findings to act on
**Classic pairs is a design problem, not a data problem.** 2012-2026 total return 0.13%, 0.00%
YTD. Entry needs Engle-Granger p < 0.10 on 252 days AND half-life 2-40 days AND |z| > 2 at once,
which almost never happens. The research "trades" column counts days with a weight change, not
round trips (`quantdesk/research.py`, fix it). The z-score is computed on a rolling-beta spread,
which can revert without prices converging.

## Step 3: strategy work
Validation for everything: walk-forward out-of-sample, deflated Sharpe, block-bootstrap
confidence interval for Sharpe, parameter plateaus instead of single peaks, realistic costs,
a look-ahead test per strategy (CLAUDE.md contract: weights at close t applied to t+1).

1. **Pairs rebuild.** Automatic pair discovery within sectors plus ETF pairs and share-class
   twins. Formation 12 months, trade 6 months (Gatev et al. 2006), hedge ratio fixed from the
   formation window, sigma from the formation window, cointegration with multiple-testing
   control (FDR or t > 3), cap on traded pairs, time stop (about 2x half-life) instead of the
   z-stop, skip earnings windows if cheap to add. Compare with a distance-method baseline.
2. **Momentum pullback (stocks).** Universe = S&P 500 members as of each date. Test: market
   regime filter (index above 200-day average), volatility-scaled sizing (Barroso &
   Santa-Clara), 52-week-high proximity ranking (George & Hwang), 10/20-day moving-average
   trailing exit versus the correction-low stop, more positions (20-30).
3. **Opening range breakout (QQQ, DAX).** Re-test on 10+ years with realistic costs/slippage.
   Filters: gap size, relative volume of the opening range, volatility regime, direction rule
   (first candle), stop at the opposite side of the range versus a fraction of ATR. Reference:
   Zarattini & Aziz 2023 (QQQ, 5-minute, 1% risk, max 4x leverage), Zarattini, Barbon & Aziz
   2024 (stocks in play; only testable with the optional stock intraday pull).
4. **Qullamaggie (new family).** Daily-bar approximation of Kristjan Kullamägi's setups.
   **Read https://qullamaggie.com first** ("My 3 timeless setups...") and correct the numbers
   below; they come from memory and secondary write-ups, the site was not reachable from the
   cloud session.
   - **Checked against the site on 13 Dec 2026** (article "My 3 timeless setups", 2021, and the
     FAQ). Confirmed: top 1-2% by 1/3/6-month return; prior move 30-100%+ over days to weeks
     within the past 1-3 months; consolidation 2 weeks to 2 months with higher lows, surfing the
     rising 10/20-day (sometimes 50-day); stop = low of the day, not wider than ADR/ATR; sell
     1/3-1/2 after 3-5 days and move the stop to break-even; trail on the first close below the
     10- or 20-day average (10-day for faster stocks); EP gap >= 10%, best if the stock has not
     rallied in the past 3-6 months; ADR% formula as below (20 sessions).
     Corrections: parabolic short is +50-100% for large caps but **+300-1000%** for small caps
     (not +200%), up 3-5+ days in a row; risk per trade 0.25-1% (FAQ: mostly 0.3-0.5%);
     positions mostly 10-20%, never more than 30% overnight; the EP has no partial-sell rule
     (trail on the 10/20-day only); entry is the opening-range high (1/5/60-minute), so the
     daily buy-stop above the consolidation high is our approximation.
     **Not on the site, so these are our own parameters and must be tested as such:** minimum
     price, dollar-volume floor, the ADR% >= 5 cutoff, the EP volume multiple (he says the best
     trade their average daily volume in the first 15-30 minutes), and any market filter (the
     QQQ 10/20-day rule comes from secondary sources).
     **Decided:** an event-driven simulator inside the strategy module returning daily returns
     via `StrategyOutput.returns`, as the opening family does; no engine extension.
   - Universe: raw close > $5, 50-day average dollar volume > about $5-10M,
     ADR% = 100 * (mean(high/low, 20) - 1) >= 5.
   - Breakout: top 1-2% by 1/3/6-month return (or +30-100% in 1-3 months); tight consolidation
     with higher lows above rising 10/20-day averages; buy-stop next day above the consolidation
     high (fill at max(open, trigger)); stop = entry-day low, skip if wider than 1 ADR; risk
     0.25-1% of equity per trade, position cap about 10-25%; sell 1/3-1/2 after 3-5 days and
     move the stop to break-even; trail the rest on a close below the 10- or 20-day average.
     When a daily bar touches both trigger and stop, assume the stop was hit.
   - Episodic pivot: gap up >= 10% on volume several times the average after a flat base of
     months; same stop and exits.
   - Parabolic short: large caps +50-100% in 3-5 up days, small caps +200% or more; short on
     the first red day; cover into the 10/20-day average. Test separately, report separately.
   - Market filter: QQQ 10-day average above the 20-day, both rising.
   - Needs open/high/low/volume: use `data.load_panel()`. The engine currently takes weights
     only; intraday stop fills on daily bars need either a small event-driven simulator inside
     the strategy module returning daily returns (as the opening family does) or an engine
     extension. Decide this first.
5. **Result snapshot.** The daily GitHub Pages job runs on Yahoo and cannot reproduce the large
   run. Commit the large-run results (metrics, equity curves, research tables) in a compact
   snapshot under `history/` that the pipeline/dashboard reads and labels with data source and
   date. Do not record local runs into `history/metrics.csv` without marking the source.

## Before pushing
`ruff check . && pytest -q && python -m quantdesk.pipeline --source synthetic`, a CHANGELOG
line per user-visible change, parameters in `config/strategies.yaml`.
