# Data

Three sources of prices, chosen with `--source`. The market page has its own multi-source layer on top
(`quantdesk/feeds/`, [DATA_LAYER.md](DATA_LAYER.md)), and research uses further local sets (section "External research
sets" below).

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
| Momentum pullback | adjusted closes for 60 US large caps and SPY (Pages); on the local store point-in-time S&P 500 members with close, `close_raw` and volume | daily |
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
  meta/quarantine/                rows that were refused, with the reason; meta/flags.csv: what was only noted
  meta/replaced/                  old files of symbols that were given to another company on purpose
  daily_wide/<field>.parquet      fast copy of daily/, one column per ticker; can be deleted and rebuilt
```

**Daily bars.** Naive trading-date index. `open/high/low/close` are split- **and**
dividend-adjusted with one factor per day (so ranges and gaps stay consistent); `volume` is
split-adjusted; `close_raw` is the unadjusted close, for "price > $5" and dollar-volume filters.

**Intraday bars.** 1-minute, naive **exchange-local** timestamps (US: America/New_York, DAX:
Europe/Berlin), each bar labelled by its **start** time, regular session only (US 09:30-16:00,
DAX 09:00-17:30). Trading calendars (`store.us_early_closes`, `store.xetra_holidays`): on NYSE
13:00 early-close days (3 July and 24 December when Monday-Thursday, the day after Thanksgiving)
the bars after 13:00 are extended-hours trades and are dropped; the DAX CFD is quoted on Xetra
holidays too (24-26 and 31 December, Easter Monday, 1 May, ...), so those days are dropped. Both rules were checked against the live data (Alpaca SIP bar counts
2024-2026, Yahoo `^GDAXI` trading days 2013-2026). The filter runs on write and on read, so
files written before the rule existed are cleaned as well. `store.read_intraday(symbol, interval="5min")` aggregates inside each session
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
`members_on(date, original=False)`, `read_rates()`, `list_daily()`, `coverage()`,
`read_manifest()`. `read_membership()` resolves renamed tickers (see Known data biases).

### What may enter the store (`quantdesk/write_gate.py`)

Every delivery is checked before it is written; limits in `config/data.yaml`, section `write_checks`.

| Case | What happens |
|---|---|
| Impossible row: price zero, negative or not a number; high below low; open or close more than 0.5% outside the day's range; negative volume; a day that has not begun; two different closes for one day | The row is set aside in `meta/quarantine/`, the stored day stays |
| Another company under a known symbol: on the shared days neither the traded price nor the daily returns agree, or the delivery starts more than 10 days after the file ends | Nothing is written, the ticker is listed in `meta/failures.csv`. If the symbol did change hands: `fetch_data.py daily --tickers X --refresh --accept-new-company`; the old file is kept in `meta/replaced/` |
| The session is still running (before 18:00 New York time) | The day's bar is left out. A half-finished day can no longer become a daily close |
| A daily move above 40%, a past return the provider changed by more than 1%, a future's settlement outside its range | Written, and noted in `meta/flags.csv`. Such things can be real |

Negative prices of futures and indices are real (crude oil, 20 April 2020) and pass; the Yahoo adapter itself still
drops a negative close before it gets here. Tested on 24 Dec 2026 on 3,234
stocks: given the last days of the same company from another source, the check refused 23, nearly all of them symbols
that do belong to different companies in the two sources (FB, SBNY, RUBI, AMTD). The files written before 24 Dec 2026
were not changed by these rules: seven tickers outside the indices still hold negative adjusted closes (VATE, CBIO,
AVZO, NFE, DEC, VHI, TOPS).

### Data versions (`quantdesk/data_version.py`)

`python scripts/data_version.py show` prints a code per dataset, e.g. `daily@705ab3f5`: a checksum over every file it is
read from and the corrections applied while reading. Same code, same numbers. `record <dataset>` lists the state in
`docs/research/next-level/data/data_versions.csv`; `check <code>` says whether the store still holds it. New research
runs write the code into the trial register (`docs/RESULTS.md`).

### Reading many tickers

`store.read_daily` takes the numbers from `daily_wide/` when that copy matches `daily/` exactly (names, sizes and times
of all files), else from the single files. The result is the same to the last bit; all 6,149 tickers with four fields
take 0.9 instead of 16 seconds. Every `daily` download rebuilds the copy; by hand: `fetch_data.py wide`.

## External research sets (`data/store/ext/`)

**US stocks with the dead ones:** read `ext/alpaca_daily` through `quantdesk.us_panel.load(...)`, never file by file
([data sheet](research/next-level/data/us_panel.md)). It covers 2016 on, with quarterly index lists as they were
public. Read the sheet's limits first, above all the `suspect` flag on five whole-market days.

**Crypto:** [`crypto`](research/next-level/data/crypto.md) holds Bitstamp and Kraken bars. The
Binance public archive is complete in the local store since 26 Dec 2026 (`scripts/data/crypto_archive.py`, data sheet
`docs/research/next-level/data/crypto_archive.md`). Tests read it through `scripts/nl/crypto_base/tables.py`, which refuses files
dated 2025 or later and tables with an unlisted token swap (`config/token_swaps.yaml`). The archive's terms allow personal research
only, no redistribution, and an AI provider only as a processor that does not train on the data.

Research since 22 Dec 2026 also uses sets that are not part of the provider download: factor libraries (French, AQR,
OSAP, JKP), 1,454 ETFs from inception, 54 indices, futures samples, Cboe indices and VIX futures, crypto, municipal
closed-end funds, event calendars, and the sets added by the research lines. They live in `data/store/ext/<dataset>/`
in the main checkout, are built by `scripts/nl/data/build_*.py`, read through `scripts/nl/data/loaders.py`, and are
never committed. Each has a data sheet with source, terms, checks and a "do not use for" line:
[research/next-level/data/INDEX.md](research/next-level/data/INDEX.md), and for the newer sets
`docs/research/lines/<line>/data/`.

Rules for adding data (owner, 22 Dec 2026, `docs/research/department-review-2026-12/DECISION.md` section 8): free
sources only, no paid data for now (one exception since, ordered by the owner: the next section); no contact address is given to the SEC, so nothing is fetched from sec.gov; a
site that refuses automated access is not worked around; every set gets a data sheet and the checks of
`docs/research/next-level/PROTOCOL.md` section 7 before a test uses it. Which test has read which set and period is
recorded in [research/KNOWLEDGE_BASE.md](research/KNOWLEDGE_BASE.md): a set that was looked at is no longer unseen.

Where each part of the project runs, and which data may be where, is in [HOSTING.md](HOSTING.md), "What runs where":
the local store and the minute bars below exist only on the laptop and are used only for research; the site is built in
GitHub Actions without them. Daily results that would give away licensed prices go to the private repository, never here.
The private repository and the site behind the login are internal use; the minute bars themselves go to neither.

## Databento minute bars

One-minute bars with volume and the opening and closing auction prices ("crosses"), 1 May 2018 to 22 Dec 2026, bought on
23 Dec 2026 with Databento credit (98.07 USD). Owner's note of that day: this widens what can be tested; it does not
replace the Bloomberg plan. **The licence is internal use: neither the raw nor the prepared bars ever enter git**, result
files hold statistics and daily strategy returns only.

- **What:** the 180 stocks that were in the Nasdaq-100 at any time since May 2018 (delisted ones included), from Nasdaq
  (`XNAS.ITCH`), and SPY, QQQ, IWM, DIA from NYSE Arca (`ARCX.PILLAR`). Pre-market and after-hours bars are included.
- **Where:** `data/store/ext/databento/`: `raw/` (vendor files, untouched), `bars/<TICKER>.parquet`, `crosses.parquet`,
  `sessions.parquet`, `events.parquet`, `coverage.parquet`, `QUALITY.md` (every number per ticker), `checks/`.
- **Read it with** `quantdesk/minute_store.py`; its docstring is the contract (time zone, regular session, early closes,
  adjustment, missing cross). Rebuild: `scripts/data/databento_prepare.py` (about two minutes). The purchase is recorded in
  `scripts/data/databento_pull.py`; it reads the key from the environment variable `DATABENTO_KEY` only.
- **Crosses** are the vendor's `statistics` rows of type 1 (opening auction) and 11 (closing auction). Type 16 (early, IPO
  and halt auctions) is not used.
- **Splits:** 44, taken from the daily store's raw/adjusted ratio and each confirmed by the night jump of the raw minute
  prices. No split was refused. Spin-offs and special dividends above 5% are NOT in the prices (10 nights, `read_events()`):
  CMCSA, EXC, GEN, HON (two), HSIC, LBTYA, LBTYK, MTCH, WDC. A rule that reads the previous close must handle them.
- **Identity:** FB, WLTW, SYMC, NLOK, BHGE, FI and CTRP are joined to META, WTW, GEN, BKR, FISV and TCOM; the dates and
  sources are in the script (`SERIES`; `config/ticker_changes.yaml`, for CTRP the company's 6-K). Cut because the symbol
  meant something else: AXON before 2021-01-26, LIN before 2018-10-31, SPCX before 2026-06-12, CA from 2018-11-05, ANSS
  from 2025-07-17. FOX and FOXA change company on 2019-03-19 (`segment`).

Checks of 23 Dec 2026, members on the day only (221,453 member-days; the daily store ends on 11 Dec 2026, so the last seven
sessions have no reference):

| Year | Both crosses, % of member-days | Closing cross off the daily close by more than 50 bp | Last regular bar against the daily close, median / 95th percentile, bp | Nasdaq share of the daily store's volume, median % |
|---|---|---|---|---|
| 2018 | 99.99 | 0 | 0.88 / 5.57 | 35.1 |
| 2019 | 100.00 | 10 | 1.13 / 6.23 | 35.8 |
| 2020 | 99.83 | 0 | 1.30 / 11.07 | 37.5 |
| 2021 | 100.00 | 0 | 1.11 / 8.51 | 37.3 |
| 2022 | 99.98 | 0 | 1.36 / 7.95 | 37.5 |
| 2023 | 100.00 | 0 | 1.45 / 6.93 | 37.2 |
| 2024 | 100.00 | 0 | 1.61 / 7.69 | 36.9 |
| 2025 | 100.00 | 0 | 1.61 / 7.57 | 35.2 |
| 2026 | 99.99 | 0 | 1.58 / 7.60 | 34.7 |

The closing cross equals the official close (median and 95th percentile gap 0.0 bp). A regular minute has a bar in 97.5% of
cases (median stock 98.6%; the thinnest members are SHPG 74%, CA 76%, VOD 80%). Bars before 09:35 exist on all but 7 of the
covered member-days.

What is missing or needs care:

- **Eleven member-days without any bar:** XLNX 5, WBD 3 and ESRX 1 (the membership file ends a few days after the last
  session), BIIB 2 (trading halted all day). No ticker is missing altogether.
- **45 member-days without one of the crosses:** 42 opening crosses on 16 March 2020 (market-wide halt at the open), REGN
  opening 2022-09-08, INCY closing 2021-09-21, VRTX closing 2019-10-21.
- **QQQ has no usable cross:** it is listed on Nasdaq and the data is from Arca. The loader returns NaN; use the last regular
  bar or the daily close. QQQ also has no bars on 30 Nov, 1, 2 and 5 Dec 2022.
- **Before a stock moved its listing to Nasdaq there is no official cross** (AEP, AZN, BKR, CCEP, DASH, EXC, HON, KDP, LIN,
  PANW, PLTR, ROP, SHOP, TER, TRI, UAL, WMT; FISV from June 2023 to Nov 2025; KHC and AZN after they left in 2026). None of these spans is a
  membership span, but a look-back can reach into one; volume there is also a smaller share of the tape.
- **Not bought:** the time before a rename for names that were not yet members: Axon as AAXN, Praxair as PX, Dr Pepper as DPS.
- **Volume is one exchange's:** about 35 to 37% of the tape for the stocks, 11 to 26% for the funds.
- **The daily store is wrong, not the bars:** `close_raw` of MTCH before 2020-07-01 is 3.502 times the traded price (corrected on
  reading since 24 Dec 2026); FOX and
  FOXA on 12 to 18 March 2019 hold the when-issued new company (the ten gaps of 2019); SPCX on 2026-06-16 (211.39 against a cross of
  201.80, not a member then) and SHOP on 2022-03-18 (780.00 against 692.83) differ from the tape.
- **The last bar is not the close:** on index rebalance days the cross can be far from 15:59 (TSLA 2020-12-18: 664.99
  against 695.00).
- The vendor marks 28 sessions of the fund files and 4 of the stock files as degraded (dates in `QUALITY.md`).
- No quotes: spreads are unknown, costs stay an assumption.

## Alpaca minute bars (free)

Raw one-minute bars with volume of the whole US tape (SIP), 1 Jan 2016 to today, pre-market and after-hours included, from
the market-data service of the owner's free Alpaca account. Set up on 24 Dec 2026. **Never in git, never on the site.**

- **What:** 300 funds (list with asset classes in `config/minute_archive.yaml`) and 763 stocks: every member of the S&P 500
  or the Nasdaq-100 since 2016, the ones that left or were delisted included.
- **Where:** `data/store/ext/alpaca_minutes/`: `bars/<LABEL>/<YYYY>.parquet` (raw prices), `state/` (finished months, what makes
  a pull resumable), `corporate_actions.parquet`, `sessions.parquet`, `events.parquet`, `coverage.parquet`, `manifest.csv`,
  `QUALITY.md`, `checks/`.
- **Read it with** `minute_store.read_bars(ticker, ..., source="alpaca")`: the same columns and meaning as the Databento bars,
  which stay the default. The vendor-adjusted SPY and QQQ series in `data/store/intraday/` are separate and unchanged.
- **Pull** (keys in the environment, see step 3 of the download section below; one pull at a time, they share a rate limit):

  ```bash
  python scripts/data/alpaca_minutes.py pull --group etf --max-hours 6      # stop with Ctrl-C, start again: it goes on
  python scripts/data/alpaca_minutes.py pull --group stock --max-hours 12
  python scripts/data/alpaca_minutes.py actions                             # splits, spin-offs, dividends, renames
  python scripts/data/alpaca_minutes.py prepare                             # calendar, events, checks; needs no keys
  ```

  `status` says how much is left. The running month is pulled again on a later day.

**Group `smid` (mid and small caps; not part of `all`).** Added so that rules on relative strength can be tried with
intraday data on less liquid names. Its series are those of the checked daily panel (`ext/us_panel`) that were on the
S&P 400 or 600 lists at some time since February 2017 and are in neither the fund nor the stock group (settings `smid` in
`config/minute_archive.yaml`). Labels are the panel's. Each is pulled from its first to its last traded day in the panel,
with the symbol and `asof` of the daily pull (`ext/alpaca_daily/state`). `prepare` includes it: splits come from the
daily pull's corporate actions (no `actions` run needed) and, where the daily store has no series, the reference close is
`ext/alpaca_daily` (the same vendor, so not an independent check).

```bash
python scripts/data/alpaca_minutes.py pull --group smid --max-hours 14    # resumable
python scripts/data/alpaca_minutes.py prepare
```

On 25 Dec 2026 the archive holds 2,650 series: 300 funds, 763 stocks and 1,587 `smid` series, the last with about 926
million bars.

Limits: a company renamed within the lists can have two panel labels with the same history, and both are pulled. Do not
rebuild the panel while a pull is unfinished: a series whose dates change is deleted and pulled again.

**Terms** (read on 24 Dec 2026: Terms and Conditions, file dated 31 Aug 2021; Customer Agreement v25 of June 2026, section
30). Use must be personal and non-commercial, by a non-professional. Reproducing, distributing, selling or commercially
exploiting the data needs Alpaca's written consent; copying it to another computer or site for publication, distribution
or a commercial enterprise is ruled out. Neither document forbids a private copy for one's own research, and neither allows
it in so many words. So: keep it on the owner's machine, publish statistics only, and do not use it for an employer. The
terms also say that the service is meant for residents of the United States.

**What the free plan serves** (`scripts/data/alpaca_probe.py`, 24 Dec 2026):

| Question | Answer |
|---|---|
| Delisted names | Yes: TWTR, ATVI, CELG, TWX, SIVB and CA all came back |
| Renamed names | Yes: `asof` joins FB to META and AAXN to AXON. Not all: PX (LIN) and CBS, VIAC, PARA (SKYD) must be asked for by their old symbols, which the plan does (`config/ticker_changes.yaml`, `tape` in the config) |
| Whole tape? | Yes: AAPL's summed minutes were 99.9 to 104% of the daily store's volume on four days, SPY 100.0% |
| Raw prices | Yes: AAPL's last regular bar was 498.82 on 28 Aug 2020 and 128.85 on 31 Aug, against raw closes of 499.23 and 129.04 |
| Rate limit | 200 calls a minute (response header), 10,000 bars a page |
| Quotes (bid, ask) | Yes, from 2016 on (one minute of SPY looked at; nothing pulled) |
| Corporate actions | Yes, from 2016 on: 35,845 rows for 1,100 symbols |

Alpaca files some spin-offs as a forward split with an odd ratio (HON 2018: 1011 for 1000). Only simple share ratios count as
splits, and every split must show in the raw prices, as with the Databento bars.

**Sample of 24 Dec 2026** (10 funds and 10 stocks, whole history, 26.2 million bars, 0.69 GB); no split was refused:

| | Funds | Stocks |
|---|---|---|
| Sessions present between first and last bar | 99.97% | 100% |
| Regular minutes with a bar | 94.7% | 98.8% |
| Last regular bar against the daily close, median / 95th percentile, bp | 1.57 / 12.29 | 1.35 / 7.71 |
| Days off by more than 50 bp | 0.38% (VXX, SOXL) | 0.06% |
| Volume against the daily volume, median | 1.003 | 1.044 |
| Price gap to the Databento bars, median bp | 0.12 (2 funds) | 0.12 (6 stocks) |
| Databento's share of the volume | 16.7% | 29.7% |

What needs care:

- **The last regular bar is not the official close**, as with the Databento bars. There is no auction price in this set.
- **Volume against the daily store:** Yahoo also scales old volumes for spin-offs, so GE shows 0.68. The bars are right.
- **Spin-offs and special dividends are not in the prices** (`read_events(source="alpaca")`, kind `distribution`).
- **Two companies under one label:** AA, FOX, FOXA and SNDK (`segment` goes up by one).
- A symbol that later meant something else is cut at the end of the member company; where no daily series shows that end,
  the bars stop with the membership.
- The funds were chosen among those that exist today: a cross section of them is survivorship-biased.

### Known faults

- 27 Dec 2026: stocks are in this archive because they were index members at some time up to December 2026, so having bars leans upward (+10 to +13 bp a month); use it only for members of the day. Coverage, affected results and a second, smaller gap: [note](research/notes/minute_archive_hindsight.md).

## Providers (`quantdesk/providers/`)

Each provider implements `daily(tickers, start, end)` -> `(ticker, frame)` and/or
`intraday(symbol, start, end, market)` -> 1-minute chunks, and declares what it supports.
Network calls sit in one or two small methods per provider; everything else is unit-tested.

| Provider | Supports | Notes |
|---|---|---|
| `yahoo` (yfinance) | daily | `auto_adjust=False, actions=True`; adjusted OHLC = OHLC x Adj Close / Close (yfinance's own auto-adjust arithmetic), `close_raw` rebuilt from split ratios. Batches of 100, exponential backoff on rate limits, polite pause between batches, `BRK.B` -> `BRK-B`. |
| `alpaca` (alpaca-py) | 1-minute US, daily | Keys from `ALPACA_API_KEY` / `ALPACA_SECRET_KEY`; without keys the step is skipped at once with a warning (listed in `meta/failures.csv` as `skipped: ...`, not marked done), the rest of `all` continues and a later run with keys fetches the full range. Auth / plan errors (401, 403, "forbidden", "subscription") are not retried. `feed=sip`, intraday `adjustment="split"` (dividends not adjusted: the ORB is flat overnight), end capped at now - 20 min (free plan has no SIP data for the last 15 min), month-by-month. Daily: `adjustment="all"` + a `raw` request for `close_raw`. History starts 2016. |
| `dukascopy` (dukascopy-python) | 1-minute DAX | Instrument `DEU.IDX/EUR` (Germany 40 **CFD**, bid side, Dukascopy's own fractional volume figure, not exchange volume), UTC -> Berlin, month-by-month, stored as `^GDAXI`. The manifest notes that it is a CFD quote, not the Xetra cash index. |
| `csvdir` | daily, intraday | Import a folder of CSV/TXT/Parquet/XLSX (one file per ticker, or a long file with a ticker column). Column mapping, time zone, "already adjusted" vs `adj_close` options. Route for Stooq packs, FirstRate, Norgate/EODHD and Bloomberg exports. |
| `bloomberg` (xbbg/blpapi) | daily, intraday | **Untested (no terminal available).** BDH `PX_OPEN/HIGH/LOW/LAST/VOLUME` with split + normal + abnormal cash adjustment, unadjusted `PX_LAST` for `close_raw`; BDIB 1-minute bars (Bloomberg keeps only ~140 days). `AAPL` -> `AAPL US Equity`, `^GDAXI` -> `DAX Index`, overridable with a mapping CSV. |

Reference data (`quantdesk/refdata.py`, `quantdesk/universe.py`):

- **Universe** = iShares Russell 3000 (IWV) holdings (with sectors; `latest-holdings.csv`, the
  old `.ajax?fileType=csv` link now returns the HTML product page) + NASDAQ Trader symbol
  directory (all listed common stocks; test issues, warrants, units, rights, preferreds dropped;
  ETFs only from the curated list unless `universe.include_listed_etfs`) + every ticker ever in
  the S&P 500 + the curated ETF/index/extra lists in `config/data.yaml` + an optional user CSV.
  Each source fails soft. Measured 13 Dec 2026: 6,589 tickers (6,419 stocks, 158 ETFs,
  12 indices); iShares 2,587 equities, NASDAQ Trader 3,421 + 2,478 stocks, 1,209 tickers ever
  in the S&P 500 (499 of them only there, mostly delisted: they fail on Yahoo, about 10 % of
  all tickers). The config lists add the futures and indices of the market page's world board.
- **HTTP**: reference files are fetched with requests' default User-Agent. FRED drops requests
  with a custom agent (read timeout) and resets them for a faked browser agent.
- **S&P 500 membership** from [fja05680/sp500](https://github.com/fja05680/sp500) ("S&P 500
  Historical Components & Changes" CSV, file found through the GitHub contents API), stored as
  intervals.
- **Nasdaq-100 membership** (`python scripts/fetch_data.py ndx` -> `meta/ndx100_membership.csv`,
  intervals, end exclusive; read by `quantdesk/universes.py`). Source: Wikipedia, "Historical
  components of the Nasdaq-100" (one row per change with effective date, ticker added and removed,
  each citing a Nasdaq press release; 2007-02-01 on), walked backwards from today's list. No free
  point-in-time list exists before 2007-02-01, so the universe starts there and nothing earlier is
  filled with today's members. Checked against dated Wikipedia revisions of the member list
  (2009-06, 2012-12, 2016-12, 2019-12, 2021-12, 2023-12: 98-100% agreement) and against 98 daily
  scrapes of the current list (89 days identical, 9 differ by a few days of timing). The log is
  patched in four places found that way (`NDX_PATCHES` in `refdata.py`: CMCSA, DISCK, LMCK, BRCM)
  and three ticker aliases for the same company (PCLN=BKNG, KFT=MDLZ, NWSA=FOXA) plus NLOK=GEN and
  FI=FISV; the patches were fitted to those same snapshots, so only 2016-2023 is an independent
  check. Share of members with prices in the store (year-end): 57% 2007, 63% 2010, 69% 2013, 78%
  2016, 88% 2018, 93% 2021, 100% 2026; the rest (about 70 tickers, e.g. CELG, XLNX, ATVI, YHOO,
  DISH, SPLK) are delisted and not served by Yahoo, as for the S&P 500 file. No prices were
  downloaded for them. Wikipedia's API needs a descriptive User-Agent (`refdata.wikipedia_get`).
- **Rates**: FRED `DTB3`.

## One-off local download (macOS, step by step)

1. **uv** (installs Python 3.12 by itself): `brew install uv`.
2. **Project and environment.**
   ```bash
   git clone https://github.com/wombacni/tradestrat_quantdesk.git && cd tradestrat_quantdesk
   uv sync --locked --extra data --extra dev && source .venv/bin/activate   # versions of uv.lock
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
   (`meta/requested_starts.json` remembers what was asked for). Without Alpaca keys the US
   1-minute step is skipped with a warning and everything else runs.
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

Better than the next option for research on stocks: the archive in "Alpaca minute bars (free)" above, which has the delisted
names too.

Optional: `intraday.stocks.enabled: true` in `config/data.yaml` (or `fetch_data.py intraday
--region stocks`) pulls 1-minute bars for the 200 most liquid stocks (median dollar volume from
the daily store) for a stocks-in-play ORB study. Off by default because of its size.

### Expected duration and size

Extrapolated from runs on a Mac on 13 Dec 2026 (smoke test, one 100-ticker Yahoo batch from 2000,
QQQ 1-minute 2016-2026, DAX 1-minute Nov 2024-Dec 2026). Yahoo rate limits were not hit in
those runs; if they are, each retry waits 30 s, 60 s, ... up to 8 min.

| Step | Time | Disk |
|---|---|---|
| meta + universe | ~20 s | ~1 MB |
| daily, ~6,600 tickers from 2000 via Yahoo (67 batches of 100, ~6 s each + 2 s pause) | ~10 min without rate limits; 30-60 min with some | ~0.7 GB (~115 KB per ticker) |
| intraday QQQ + SPY, 1-min from 2016 via Alpaca (~1.1 s per month per symbol) | ~5 min | ~50 MB (24 MB per symbol) |
| intraday DAX CFD, 1-min from 2013-10 via Dukascopy (~4 s per month) | ~10-12 min | ~40 MB |
| quality + status | ~1-2 min (estimate) | - |
| optional: 200 stocks, 1-min from 2018 | ~7 h (200 x 108 months at the QQQ rate) | ~4 GB |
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

- **Survivorship bias** (the daily store; for stocks from 2016 use `quantdesk.us_panel`, which holds the dead
  names). Free sources list tickers that exist *today*. The local universe adds
  every past S&P 500 member, but Yahoo has no history for most delisted names, so they fail
  and stay out. Backtests on "today's" universe overstate returns. Use `members_on(date)` for
  point-in-time S&P 500 universes, and a survivorship-free vendor for serious stock selection.
  Share of point-in-time members with a price on the day (monthly samples, 13 Dec 2026), raw
  membership file -> with the ticker-change map below: 2000 47 % -> 49 %, 2001-07 53 % -> 56 %,
  2008-09 62 % -> 65 %, 2010-19 74 % -> 78 %, 2020-26 93 % -> 94 %
  (`history/snapshots/local-2026-12/_data/coverage.csv`, per year as well).
- **Ticker changes (fixed for 31 companies).** The membership file labels a company with the
  ticker it had when it left the index (`ANTM`, `BLL`, `FB`, `BK`), Yahoo serves the whole history
  under the current one (`ELV`, `BALL`, `META`, `BNY`). `config/ticker_changes.yaml` maps old ->
  current symbol with the date range in which it applies and a source per entry (31 renames and
  re-tickers: same company continuing, never an acquired company to its acquirer).
  `store.read_membership()` applies it, so `members_on(date)` returns store tickers;
  `members_on(date, original=True)` and the `orig` column keep the file's label for display,
  `read_membership(raw=True)` returns the file untouched. A map entry changes only the part of a
  membership interval inside its date range. It recovered 31 labels, a net 24 more member-intervals
  with prices (660 -> 684 of 1,262 in the file); the `symbol_reuse` section also drops six
  intervals (net 1,261 after resolving) whose symbol today belongs to an unrelated company.
- **What remains missing** (563 of the file's 1,209 tickers, 443 with membership after 2000): almost
  all acquired, merged away, bankrupt or taken private, which Yahoo no longer serves and which
  are not renames (Wyeth, Merrill Lynch, Bear Stearns, Lehman, Wachovia, Time Warner, Monsanto,
  Aetna, Express Scripts, Celgene, Anadarko, Raytheon, Xilinx, Activision, Twitter, Hess,
  Marathon Oil, Walgreens, Juniper ...). Re-fetching all 449 failed tickers on 13 Dec 2026 wrote
  nothing, so the failures are not transient; the 'live' ones are acquired companies (Hanesbrands
  by Gildan 2025-12-01, Sealed Air by CD&R 2026-04-09, Coterra by Devon 2026-05-07, Organon by Sun
  Pharma 2026-12-11) or renames (`BK` -> `BNY` on 2026-05-21, `MMC` -> `MRSH` on 2026-01-14,
  `FI` -> `FISV`). Known renames whose new ticker Yahoo no longer serves (COG -> CTRA, Discovery
  -> WBD, Ceridian -> DAY, ViacomCBS -> PARA) are listed under `unresolved:` in the map file.
- **Ticker reuse.** Membership is by ticker symbol. A symbol that was reused (e.g. `AAL` in 1996
  was not American Airlines, `TT` 2002-08 was Trane Inc, `IR` after 2020 is Gardner Denver) maps to
  today's company on Yahoo. The map cuts such labels at the rename date (`IR` -> `TT` only until
  2020-03-02) and drops a few documented reuses (`symbol_reuse`), but reuse in general is not
  detected: a ticker whose store series starts long after the membership interval began may
  still hold another company's prices (e.g. `FOXA`, `CNC`); the six cases checked are in the file.
- **DAX is a CFD.** Dukascopy's Germany 40 is a broker CFD quote (bid side, CFD volume, quoted
  around the clock), close to but not identical with the Xetra cash index; no real volume.
- **US intraday volume excludes the closing auction.** The 16:00 bar (closing cross) is outside
  the stored session, so the summed 1-minute volume is ~80-87 % of the consolidated daily
  volume (QQQ, SPY, Nov 2024-Dec 2026). The 09:30 bar's open equals the official open.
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
- **Stooq**: CSV fallback per ticker Yahoo did not return (`STOOQ_API_KEY` secret if required). Stooq
  now serves a JavaScript proof-of-work page to scripts; this is not bypassed, so treat it as
  unavailable unless the key works. The build step no longer receives the secret.
- **Market overview (multi-source data layer, `quantdesk/feeds/`, `docs/DATA_LAYER.md`)**:

  | Source | Role | Key (GitHub secret) | Limit |
  |---|---|---|---|
  | Twelve Data Basic | primary for 27 US ETFs and FX; raw and adjusted daily history | `TWELVEDATA_API_KEY` | 8 credits/min, 800/day; used 6/min and 640/day |
  | Yahoo (yfinance) | indices, futures, VIX, DXY, volume; cross-check | none | no published limit; at most 4 batches a run |
  | Finnhub | optional third live quote for ETFs | `FINNHUB_API_KEY` | about 60/min; used 45/min |
  | US Treasury, Bundesbank, ECB, NY Fed | official yields and rates, final daily values | none | polite polling |
  | FRED | cross-check of closes and yields | `FRED_API_KEY` (API key, query parameter only) | skipped without a key |

  The keyless `fredgraph.csv` endpoint is blocked (HTTP 403) and is no longer used. Keys come only
  from the environment, go in headers where the API allows it, and are redacted from every log and
  file. `display: true` in `config/data_sources.yaml` shows Twelve Data values on the public site;
  its Basic licence says "internal non-display usage", so set `false` to keep it a non-display
  cross-check (owner decision, 21 Dec 2026). Without keys the build degrades to Yahoo and the
  official feeds.
- **Yields for the market page** (legacy path, used only when the cache is empty): Yahoo / US
  Treasury / FRED / Bundesbank (see `world.py`); skipped under `--source local`.

```
feeds (Twelve Data, Yahoo, official) ──► history/market_cache/ (orphan branch market-cache, not on main)
yfinance / Stooq ──► data/cache/prices.csv (actions/cache, not in git)
                 ──► site/data/manifest.json             overview payload
                     site/data/market.json, market/*     market page
                     site/data/strategies/<id>.json      one file per strategy
                     site/data/lab.json, lab/<id>.json   research records from history/snapshots/
                     site/data/paper.json                paper book from history/paper/
                     site/data/history.json              from history/metrics.csv
                     site/data/changelog.json            from git log
```

Generated JSON is not committed; it is built fresh on every deploy. Only the close run commits to main:
`history/metrics.csv`, the paper book files under `history/paper/` and `history/data_quality/deviations.csv`.
The feed cache is committed to its own branch. Outputs built from the local store carry
`data_source: "local"` and a `data_store` summary (provider, coverage, notes such as "CFD").

## External sets added on 24 Dec 2026 (local only)

Free sets from official or documented sources, in `data/store/ext/`, never in git: US, Japanese, British and German
government yield curves with computed constant-maturity bond returns (`ust_gsw`, `jgb_mof`, `boe_curves`,
`bund_curve`), BIS central bank policy rates with short-rate differentials against the dollar (`bis_policy_rates`),
World Bank monthly commodity prices from 1960 (`worldbank_pinksheet`), Cboe put/call ratios to October 2019
(`cboe_putcall`), and SEC filings as compiled by ZipLime: insider trades, fund holdings and 13F holdings
(`sec_insider_trading`, `sec_nport_holdings`, `sec_13f`). The bond returns are computed from fitted yields, not traded
prices. `index_changes_zenodo` (index membership changes, Nasdaq-100 from 1995, S&P 400 and 600, Russell) may be
used with limits by the owner's ruling of 24 Dec 2026: it agrees with the desk's Nasdaq-100 file from 2007 on 99.2% of
member-days, its earlier years and its other indices cannot be checked here, and its licence label is doubtful (the
workbooks carry a commercial vendor's name), so it stays local. FINRA's daily short-volume files were not taken: the terms
forbid automated retrieval. One sheet per set: `docs/research/next-level/data/INDEX.md`.

