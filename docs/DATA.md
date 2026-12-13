# Data

Two ways to get prices into QuantDesk:

| `--source` | Where the data comes from | Used by |
|---|---|---|
| `yahoo` | Live download every run (yfinance, Stooq fallback), small cache in `data/cache/` | GitHub Actions dashboard build |
| `local` | The **local data store** (`data/store/`, Parquet), downloaded once with `scripts/fetch_data.py` | Research on a big universe / long intraday history |
| `synthetic` | Reproducible fake prices, flagged everywhere | CI and offline development |

Strategies never call a data API. They get frames from `quantdesk/data.py`
(`load_prices`, `load_ohlcv`, `load_panel`, `load_intraday_store`), which read whichever source
was chosen. Swapping the data vendor therefore means writing one provider adapter, nothing else.

## What the strategies need

| Strategy | Data | Frequency |
|---|---|---|
| Pairs | adjusted closes for both legs | daily |
| Trend pullback | adjusted closes for 60 US large caps | daily |
| Opening (ORB) | 5-minute OHLC for QQQ and the DAX (built from 1-minute bars in the local store; Yahoo keeps only 60 days) | intraday |
| All | benchmark (SPY), risk-free rate (`meta/rates.csv`) | daily |
| Market page | adjusted close + volume for ~30 ETFs and VIX/VIX3M; 5-minute bars for sector ETFs | daily + intraday |

## The local data store

Root: environment variable `QUANTDESK_STORE`, default `data/store/` (git-ignored, never
committed). Format is provider-agnostic: every provider writes the same canonical layout.

```
data/store/
  daily/<TICKER>.parquet          date index; open high low close volume close_raw
  intraday/<SYMBOL>/<YYYY>.parquet 1-minute bars; open high low close volume
  meta/universe.csv               ticker,name,sector,industry,type(stock|etf|index),source
  meta/sp500_membership.csv       ticker,start,end   (point-in-time S&P 500, end exclusive)
  meta/rates.csv                  date,dtb3          (FRED 3-month T-bill, % p.a.)
  meta/manifest.json              per dataset: provider, fetch time, start/end, rows, notes
  meta/failures.csv               tickers/symbols that failed, with the reason
  meta/quality.csv                data-quality findings (see below)
```

**Daily bars.** Naive trading-date index. `open/high/low/close` are split- **and**
dividend-adjusted with one factor per day (so ranges and gaps stay consistent); `volume` is
split-adjusted; `close_raw` is the unadjusted close, for "price > $5" and dollar-volume filters.

**Intraday bars.** 1-minute, naive **exchange-local** timestamps (US: America/New_York, DAX:
Europe/Berlin), each bar labelled by its **start** time, regular session only (US 09:30-16:00,
DAX 09:00-17:30). `store.read_intraday(symbol, interval="5min")` aggregates inside each session
(bins anchored at the open, first/max/min/last/sum) and returns exactly the layout the opening
strategies already use.

**File names.** Tickers are encoded so they are file-name safe and round-trip
(`^GSPC` -> `_iGSPC`, `BRK.B` -> `BRK_dB`, `GC=F` -> `GC_eF`; escapes are lower case so nothing
collides on macOS' case-insensitive disk). `store.file_to_ticker` decodes them.

**Storage details.** Values are float32 (relative precision 6e-8, far below a price tick; readers
return float64), Parquet with zstd. Every write merges into the existing file and replaces it
atomically (temp file + rename): interrupting a download never corrupts or loses history. When a
provider has re-adjusted history after a new dividend or split, the overlap between stored and
new rows reveals the new factor and older stored rows are rescaled to match.

**Reader API** (`quantdesk/store.py`): `read_daily(tickers, start, fields) -> {field: wide df}`,
`read_intraday(symbol, start, end, interval)`, `read_universe()`, `read_membership()`,
`members_on(date)`, `read_rates()`, `list_daily()`, `coverage()`, `read_manifest()`.

## Providers (`quantdesk/providers/`)

Each provider implements `daily(tickers, start, end)` -> `(ticker, frame)` and/or
`intraday(symbol, start, end, market)` -> 1-minute chunks, and declares what it supports.
Network calls sit in one or two small methods per provider; everything else is unit-tested.

| Provider | Supports | Notes |
|---|---|---|
| `yahoo` (yfinance) | daily | `auto_adjust=False, actions=True`; adjusted OHLC = OHLC x Adj Close / Close (yfinance's own auto-adjust arithmetic), `close_raw` rebuilt from split ratios. Batches of 100, exponential backoff on rate limits, polite pause between batches, `BRK.B` -> `BRK-B`. |
| `alpaca` (alpaca-py) | 1-minute US, daily | Keys from `ALPACA_API_KEY` / `ALPACA_SECRET_KEY`. `feed=sip`, intraday `adjustment="split"` (dividends not adjusted: the ORB is flat overnight), end capped at now - 20 min (free plan has no SIP data for the last 15 min), month-by-month. Daily: `adjustment="all"` + a `raw` request for `close_raw`. History starts 2016. |
| `dukascopy` (dukascopy-python) | 1-minute DAX | Instrument `DEU.IDX/EUR` (Germany 40 **CFD**, bid side, tick volume), UTC -> Berlin, month-by-month, stored as `^GDAXI`. The manifest notes that it is a CFD quote, not the Xetra cash index. |
| `csvdir` | daily, intraday | Import a folder of CSV/TXT/Parquet/XLSX (one file per ticker, or a long file with a ticker column). Column mapping, time zone, "already adjusted" vs `adj_close` options. Route for Stooq packs, FirstRate, Norgate/EODHD and Bloomberg exports. |
| `bloomberg` (xbbg/blpapi) | daily, intraday | **Untested (no terminal available).** BDH `PX_OPEN/HIGH/LOW/LAST/VOLUME` with split + normal + abnormal cash adjustment, unadjusted `PX_LAST` for `close_raw`; BDIB 1-minute bars (Bloomberg keeps only ~140 days). `AAPL` -> `AAPL US Equity`, `^GDAXI` -> `DAX Index`, overridable with a mapping CSV. |

Reference data (`quantdesk/refdata.py`, `quantdesk/universe.py`):

- **Universe** = iShares Russell 3000 (IWV) holdings (with sectors) + NASDAQ Trader symbol
  directory (all listed common stocks; test issues, warrants, units, rights, preferreds dropped;
  ETFs only from the curated list unless `universe.include_listed_etfs`) + every ticker ever in
  the S&P 500 + the curated ETF/index/extra lists in `config/data.yaml` + an optional user CSV.
  Each source fails soft. Expect roughly 6,000-8,000 tickers (estimate).
- **S&P 500 membership** from [fja05680/sp500](https://github.com/fja05680/sp500) ("S&P 500
  Historical Components & Changes" CSV, file found through the GitHub contents API), stored as
  intervals.
- **Rates**: FRED `DTB3`.

## One-off local download (macOS, step by step)

1. **Python 3.11+.** `python3 --version`; if older, install from python.org or
   `brew install python@3.12`.
2. **Project and environment.**
   ```bash
   git clone https://github.com/wombacni/tradestrat_quantdesk.git && cd tradestrat_quantdesk
   python3 -m venv .venv && source .venv/bin/activate
   pip install -e ".[data,dev]"          # pyarrow, yfinance, alpaca-py, dukascopy-python
   ```
3. **Alpaca keys (free).** Sign up at alpaca.markets, open the *Paper Trading* dashboard, then
   *API Keys* -> *Generate New Keys*. A paper account is enough for market data (free "Basic"
   data plan, SIP history from 2016). Put the keys in your shell session only, never in a file
   in this repository:
   ```bash
   export ALPACA_API_KEY="PK..."   ALPACA_SECRET_KEY="..."
   ```
4. **Smoke test** (5 tickers and the intraday symbols from a recent date, a few minutes):
   ```bash
   python scripts/fetch_data.py all --limit 5 --start 2024-11-01
   python scripts/fetch_data.py status
   ```
   The full run later back-fills the earlier history of these series automatically
   (`meta/requested_starts.json` remembers what was asked for).
5. **Full run.** Keep the Mac awake; safe to interrupt (Ctrl-C) and re-run, it continues where
   it stopped and skips what is up to date:
   ```bash
   caffeinate -i python scripts/fetch_data.py all
   ```
   Or step by step: `meta`, `universe`, `daily`, `intraday` (`--region us`, `--region eu`),
   `quality`, `status`. Useful flags: `--store`, `--provider`, `--start`, `--tickers A,B`,
   `--universe-file f.csv`, `--refresh`, `--limit N`.
6. **Check** `meta/failures.csv` (delisted S&P names failing on Yahoo is expected) and
   `meta/quality.csv`; re-run `daily` to retry failures.
7. **Pack and upload** for the cloud dev container (which can reach GitHub but not the data
   vendors):
   ```bash
   python scripts/fetch_data.py pack      # writes data/bundle/, prints the gh command
   gh release create data-v1 data/bundle/* --repo wombacni/tradestrat_quantdesk \
       --title "QuantDesk data data-v1" --notes "..."
   ```
   Files above 1.9 GB are split into `.part001`, `.part002`, ... (release assets must be < 2 GB).
   Alternative without the `gh` CLI: repository page -> *Releases* -> *Draft a new release* and
   drag the files in. Use a new tag (`data-v2`, ...) for later refreshes.
8. **In the cloud container** (or any machine):
   ```bash
   gh release download data-v1 --repo wombacni/tradestrat_quantdesk --dir data/bundle
   python scripts/fetch_data.py unpack    # verifies sha256, rebuilds data/store/
   python -m quantdesk.pipeline --source local --out site/data
   ```

Optional: `intraday.stocks.enabled: true` in `config/data.yaml` (or `fetch_data.py intraday
--region stocks`) pulls 1-minute bars for the 200 most liquid stocks (median dollar volume from
the daily store) for a stocks-in-play ORB study. Off by default because of its size.

### Expected duration and size (estimates, not measured)

These are rough estimates from request counts and typical file sizes; nothing was downloaded
in the environment where this code was written.

| Step | Time (estimate) | Disk (estimate) |
|---|---|---|
| meta + universe | < 1 min | < 5 MB |
| daily, ~7,000 tickers from 2000 via Yahoo | 1-3 h (longer if Yahoo rate-limits) | 0.3-0.8 GB |
| intraday QQQ + SPY, 1-min from 2016 via Alpaca | 10-30 min | 30-60 MB |
| intraday DAX CFD, 1-min from 2013-10 via Dukascopy | 0.5-2 h | 30-60 MB |
| optional: 200 stocks, 1-min from 2018 | 5-15 h | 3-6 GB |
| bundle (`pack`) | a few minutes | about the size of the store |

## Swapping in Bloomberg or a paid survivorship-free vendor

- **Bloomberg Terminal**: `pip install -e ".[bloomberg]"` on the terminal PC, then
  `python scripts/fetch_data.py daily --provider bloomberg --refresh`. Map tickers that do not
  follow `<TICKER> US Equity` with a CSV (`ticker,bbg_ticker`) named in `QUANTDESK_BBG_MAP` (see
  `quantdesk/providers/bloomberg.py`, `mapping_template()` writes a starting file). Intraday from
  Bloomberg only covers ~140 days; use it to top up, not to seed. Excel/CSV exports from the
  terminal can be loaded with `import-csv` instead.
- **Norgate / EODHD / FirstRate / Stooq packs**: export to CSV and run e.g.
  ```bash
  python scripts/fetch_data.py import-csv --path ~/Downloads/stooq/us --strip-suffix .US
  python scripts/fetch_data.py import-csv --path export.csv --ticker-column Symbol \
      --mapping "Adj Close=adj_close" --unadjusted          # raw OHLC + adjusted close column
  python scripts/fetch_data.py import-csv --kind intraday --path firstrate/QQQ_1min.txt \
      --symbol QQQ --tz America/New_York
  ```
  Check each vendor's adjustment convention (already adjusted? bar labelled by start or end?)
  and set `--unadjusted` / `--bar-label end` accordingly. A survivorship-free vendor with
  delisted tickers plus `meta/sp500_membership.csv` gives point-in-time universes.
- **A new API**: add `quantdesk/providers/<name>.py` with `daily()` / `intraday()` returning the
  canonical columns, register it in `providers.get_provider`, set it in `config/data.yaml`.

## Data quality pass (`meta/quality.csv`)

After a download, `fetch_data.py quality` (part of `all`) flags per ticker: non-positive prices,
high < low (or close outside the range), daily |adjusted return| > 80 % (noting whether the
raw/adjusted ratio changed that day, i.e. a corporate action the provider may have mis-adjusted),
runs of >= 10 zero-volume days, a last date more than 5 business days behind the store, and fewer
than 250 rows. Thresholds are in `config/data.yaml`.

## Known data biases

- **Survivorship bias.** Free sources list tickers that exist *today*. The local universe adds
  every past S&P 500 member, but Yahoo has no history for most delisted names, so they fail
  and stay out. Backtests on "today's" universe overstate returns. Use `members_on(date)` for
  point-in-time S&P 500 universes, and a survivorship-free vendor for serious stock selection.
- **Ticker reuse.** Membership is by ticker symbol. A symbol that was reused (e.g. `AAL` in 1996
  was not American Airlines) maps to today's company on Yahoo.
- **DAX is a CFD.** Dukascopy's Germany 40 is a broker CFD quote (bid side, tick volume, quoted
  around the clock), close to but not identical with the Xetra cash index; no real volume.
- **Alpaca intraday starts in 2016**, so the US ORB history is ~10 years; it is split- but not
  dividend-adjusted (fine for intraday-only strategies).
- **Adjusted-close artefacts.** Dividend adjustment rewrites past prices. Fine for returns, wrong
  for price-level rules; use `close_raw` for those.
- **Close-to-close execution and shorting.** Signals are computed at the close and filled at the
  next close; short legs are assumed borrowable at no fee. The cost assumption (5 bps per unit
  turnover) is a rough proxy.

## Live sources used by the GitHub Actions build (`--source yahoo`)

- **Yahoo Finance via `yfinance`**: one batched download per run, cached in `data/cache/` and
  merged with fresh data so a failed day keeps the last good history. Yahoo can rate-limit cloud
  IPs.
- **Stooq**: CSV fallback per ticker Yahoo did not return (`STOOQ_API_KEY` secret if required).
- **Yields for the market page**: Yahoo / US Treasury / FRED / Bundesbank (see `world.py`);
  skipped under `--source local`.

```
yfinance / Stooq ──► data/cache/prices.csv (actions/cache, not in git)
                 ──► site/data/manifest.json             overview payload
                     site/data/strategies/<id>.json      one file per strategy
                     site/data/history.json              from history/metrics.csv
                     site/data/changelog.json            from git log
```

Generated JSON is not committed; it is built fresh on every deploy. Only `history/metrics.csv`
(small, append-only) is committed, by scheduled runs. Outputs built from the local store carry
`data_source: "local"` and a `data_store` summary (provider, coverage, notes such as "CFD").
