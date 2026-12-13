# Data

## What the strategies need

| Strategy | Data | Frequency |
|---|---|---|
| Pairs | adjusted closes for both legs | daily |
| Trend pullback | adjusted closes for 18 index ETFs and 60 US large caps | daily |
| Opening | 5-minute OHLC bars for SPY, QQQ and the DAX, stored in `history/intraday/` (Yahoo keeps 60 days) | each close run |
| All | benchmark (SPY), later the risk-free rate | daily |
| Market page | adjusted close + volume for ~30 ETFs and VIX/VIX3M (6 years); 5-minute bars for sector ETFs + SPY (30 days) | daily + intraday |

Everything runs on **daily adjusted closes** (split- and dividend-adjusted), which is what free
sources provide reliably and what a once-a-day static build can use.

## Sources

### Yahoo Finance via `yfinance` (primary)
- Free, broad coverage (US and international stocks, ETFs, indices, FX, futures continuations).
- Unofficial: Yahoo can change the API or rate-limit cloud IPs, including GitHub runners. We make
  **one batched download per run**, cache the result, and merge new data into the cache, so a
  failed day keeps the last good history rather than breaking the site.
- `auto_adjust=True` gives total-return-style adjusted closes.

### Stooq (fallback)
- Free CSV endpoint (`https://stooq.com/q/d/l/?s=<ticker>.us&i=d`), used for any ticker Yahoo
  did not return. If Stooq requires an API key, set the `STOOQ_API_KEY` Actions secret; the loader
  appends it automatically.

### Synthetic (offline only)
- `--source synthetic` generates reproducible random prices with sector structure. Used by CI and
  for developing without internet. Output is flagged `synthetic`, the dashboard shows a yellow
  banner, and the pipeline refuses to record synthetic results into `history/metrics.csv`.

### Planned / upgrade path

| Source | Use | Cost |
|---|---|---|
| FRED (`DTB3`, `DGS10`) | risk-free rate, cash yield, macro regime panel | free, no key for CSV |
| iShares / SPDR holdings CSV | published ETF weights as a cross-check to the fitted basket | free, scraping, current-only |
| SEC N-PORT filings | quarterly *historical* ETF holdings (point-in-time) | free, heavier parsing |
| Tiingo | cleaner EOD prices, fundamentals | free tier with key |
| Alpaca | free daily + minute bars for US equities, paper trading | free with account |
| Polygon / EODHD | minute data, corporate actions, delisted tickers | paid |

Switching provider means adding a function in `quantdesk/data.py`; strategies never call a data
API directly.

## Known data biases

- **Survivorship bias.** Universes are lists of tickers that exist *today*. A 2012 backtest on
  today's largest tech names knows which companies became large. Mitigations: ETF and sector
  universes (ETFs rarely die), fitted rather than published basket weights, and, later,
  point-in-time membership from N-PORT.
- **Adjusted-close artefacts.** Dividend adjustment rewrites past prices. Fine for returns, wrong
  for price-level rules (e.g. "buy below $50").
- **Close-to-close execution.** Signals are computed at the close and filled at the next close.
  Real fills differ; the cost assumption (5 bps per unit turnover, configurable) is a rough proxy.
- **Shorting.** Short legs are assumed borrowable at no fee. Fine for large caps and ETFs, wrong
  for hard-to-borrow names.

## Data flow and storage

```
yfinance / Stooq ──► data/cache/prices.csv (actions/cache, not in git)
                 ──► site/data/manifest.json             overview payload
                     site/data/strategies/<id>.json      one file per strategy
                     site/data/history.json              from history/metrics.csv
                     site/data/changelog.json            from git log
```

Generated JSON is not committed. It is built fresh on every deploy. Only `history/metrics.csv`
(small, append-only) is committed, by scheduled runs.
