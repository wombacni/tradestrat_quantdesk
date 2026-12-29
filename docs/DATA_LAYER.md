# Data layer for the market overview (design, T4a)

Status: built (T4b, 21 Dec 2026; see "Implementation notes" at the end). Builder: T4b. Scope: the market overview (`config/market.yaml`, ~44 series)
and the official rate feeds. The research store (`data/store`, `quantdesk/store.py`, `scripts/fetch_data.py`)
is not redesigned; it may reuse the adapters, the HTTP/redaction helper and the validators (WP2, WP5).

Owner requirements this design implements (21 Dec 2026):

- **R1 Twelve Data first.** Twelve Data (TD) is the primary source wherever its coverage and quality are
  at least as good. Yahoo covers what TD cannot and is a cross-check. Without the secret the build degrades
  to Yahoo and official sources, and the footer says which source is live.
- **R2 No API calls from the browser.** Only scheduled GitHub Actions runs fetch data, and they write
  static JSON. The key never reaches the client, so opening the page costs zero credits.
- **R3 Committed cache with per-class TTLs.** A run refetches only stale items, within the budget.
  Intraday runs touch only open markets, and weekends and holidays fetch nothing. Each value has an
  "as of", and so does the page.
- **R4 Cadence from the budget.** Hourly at least during EU and US hours, faster if the free tier allows
  it with at least 20 % headroom per minute and per day.
- **R5 Key handling.** The key comes only from env or a GitHub secret: never in the repo, a logged URL
  or an error message.

The secret `TWELVEDATA_API_KEY` exists (owner, 21 Dec 2026). TD is live from the first deploy. WP0
(smoke test) confirms per symbol what the free plan really serves before the schedule relies on it.

## 0. Research findings (checked 21 Dec 2026)

| Source | Limits and terms | Coverage relevant here | Evidence |
|---|---|---|---|
| **Twelve Data Basic (free)** | **8 credits/min, 800/day.** Basic is the only plan with a daily cap. Credits are charged per symbol (1 per symbol for `/time_series`, `/quote`, `/price`, `/eod`). `/batch` costs the sum of its requests and returns partial data once the quota runs out. `outputsize` is at most 5000 bars per call, so a full 6-year daily history costs 1 credit. Errors: 429 = limit reached, 403 = not on plan. Auth by header `Authorization: apikey <key>` (the docs recommend it) or `?apikey=`. WebSocket on Basic: trial only, 1 connection, 8 trial symbols. **Licence: "Internal non-display usage"; individual plans are for personal or internal use ("not shown to anyone outside it").** | All 27 US ETFs of the page are Basic-level on their primary listing: ARCX, except QQQ, TLT and IEF on XNMS (checked with keyless `/etfs?show_plan=true`). Forex is real time on Basic. US real-time prices come only from licence-free venues (**about 5 % of US volume**). Consolidated (100 % volume) EOD is published after midnight ET the next day. Commodities and bonds: no market data on Basic (Grow and up). Indices: the `/indices` catalogue (1,539 entries) has **no US index** (no SPX, NDX or VIX). `GDAXI` and `FTSE` need Grow; `STOXX50E` and `N225` need Pro. Basic has no `/dividends` or `/splits` (Grow and up), but `/time_series?adjust=all\|splits\|dividends\|none` works on Basic (default `splits`). | [pricing.md](https://twelvedata.com/pricing.md), [llms-full.txt](https://twelvedata.com/llms-full.txt), [batch](https://twelvedata.com/docs/advanced/batch-requests), [time series](https://twelvedata.com/docs/market-data/time-series), [quote](https://twelvedata.com/docs/market-data/quote), [quickstart (auth, errors)](https://twelvedata.com/docs/introduction/quickstart), [US stock data](https://support.twelvedata.com/en/articles/9935903-us-stock-market-data), keyless `https://api.twelvedata.com/indices?show_plan=true` and `/exchanges?show_plan=true` |
| **Finnhub free** | 60 calls/min is reported by third parties; the official pricing page could not be read. Official docs: 429 when over the limit, plus a cap of 30 calls/s. Auth by header `X-Finnhub-Token` or `?token=`. | `/quote` (c, pc, d, dp, t) is free. **Premium:** `/stock/candle`, `/forex/candle`, `/forex/rates`, `/bond/yield-curve`, `/index/constituents`, `/calendar/economic` (flags in the official docs JSON). Free: `/stock/market-status` and `/stock/market-holiday`. | [docs](https://finnhub.io/docs/api/rate-limit), [GitHub issue 546](https://github.com/finnhubio/Finnhub-API/issues/546) |
| **Yahoo (yfinance)** | No published limits. Throttling is IP-based: `YFRateLimitError` / 429, empty frames, blocks that can last over 24 h. yfinance needs curl_cffi sessions. | Indices, futures, VIX, FX, US ETFs with consolidated volume, dividends and splits. **Failure mode seen today:** UUP 21 Dec 2026 has `Dividends = 0` and `Adj Close == Close` on the ex-date (29.6952 vs 30.49, -2.61 %), so the adjustment arrives late. | [yfinance #2422](https://github.com/ranaroussi/yfinance/issues/2422), [#2431](https://github.com/ranaroussi/yfinance/discussions/2431), local probe |
| **US Treasury** par yield curve | Keyless CSV or XML, one file per year or month. | Quotes are taken about 15:30 ET ([source](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics)). `Last-Modified` was Fri 18 Dec 20:51 UTC for the 18 Dec row, so the data is the same day at about 21:00 UTC. | probe; [XML feed](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed) |
| **FRED** | The keyless `fredgraph.csv` returned **403 Access Denied** (Akamai) on 21 Dec 2026, and it already times out from runners. The API needs `api_key` **as a query parameter only** (max 100,000 observations). Third parties report 120 requests/min; not stated officially. | DGS2/10/30, DTB3, SP500, NASDAQ100, NIKKEI225, VIXCLS, DCOILWTICO, DCOILBRENTEU, DEXUSEU, WRESBAL (reserves) | [observations docs](https://fred.stlouisfed.org/docs/api/fred/series_observations.html), probe |
| **ECB Data Portal** (SDMX REST) | Keyless, `format=csvdata`, `lastNObservations=N`. No published limit; be polite. | `EXR/D.USD.EUR.SP00.A` (14:15 CET reference rate; 21 Dec present the same day), `EST/B.EU000A2X2A25.WT` (€STR, T+1), `FM/D.U2.EUR.4F.KR.DFR.LEV` (deposit rate 2.5), `YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y` (euro-area **AAA** curve, not Bunds; latest 17 Dec on 21 Dec, so about 2 days of lag) | [API help](https://data.ecb.europa.eu/help/api/data), probe |
| **Bundesbank** (SDMX REST) | Keyless CSV. | BBSIS Bund term structure (Svensson). On 21 Dec 2026 the value for **today** was present (`last update 2026-12-21 12:41`), so the data is the same day around midday CET. | probe |
| **NY Fed Markets API** | Keyless JSON. | `rates/unsecured/effr/last/1.json`: EFFR plus target range (4.00-4.25 on 18 Dec); SOFR. Published the next business day. | probe |
| **Stooq / Cboe CSV** | Stooq now serves a JavaScript proof-of-work page; **do not bypass it** (bot detection). The Cboe CDN (`VIX_History.csv`) returned a Cloudflare block locally. | Stooq is dropped as a fallback unless `STOOQ_API_KEY` works (WP0 tests it). Cboe is tried in WP0 from a runner. | probe |
| **GitHub Actions** | Standard runners are free for public repos. Scheduled runs can be delayed, worst at the top of the hour. Schedules are disabled after 60 days without repo activity. Minimum interval 5 min. | | [schedule docs](https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#schedule) |

**Licence flag for the owner (not blocking, R1 overrides).** (Written before 24 Dec 2026; the site is now private, [HOSTING.md](HOSTING.md), the repository and its `market-cache` branch are still public.) The site is a public GitHub Pages site (repo
visibility PUBLIC). TD Basic is licensed for "internal non-display usage", and Yahoo's data is for personal
use. Showing TD values publicly may breach the TD terms. The design keeps a switch,
`twelvedata.display: true|false` in `config/data_sources.yaml`, default `true` per the owner. With `false`,
TD is used only as a non-display cross-check: it votes in the consensus, but the shown value comes from
the next source. Owner options: confirm with TD, upgrade, or flip the switch.

**Conclusions.**

1. TD Basic is the best primary source only for the **US ETFs and FX**: 30 of 47 series.
2. Indices, VIX, futures and Bund yields are not on Basic. Yahoo stays primary for them, and official
   feeds are the cross-checks.
3. TD Basic real-time volume is partial, so **volume always comes from Yahoo** (intraday) or from TD EOD
   (the next morning, consolidated).
4. Finnhub adds one thing: a free, independent third live quote for the US ETFs, which breaks ties. It is
   optional (`FINNHUB_API_KEY`). Recommend the owner creates a free key.
5. A free **FRED API key** (`FRED_API_KEY`) unlocks daily-close cross-checks for S&P 500, Nasdaq 100,
   Nikkei, VIX, oil and US yields. Strongly recommended. Without it these checks are skipped, not failed.

### Price series that are public (noted 29 December 2026, for the next clean-up or check)

The site is private, the repository is not. These price series can be read by anyone:

| Where | What | Written by |
|---|---|---|
| branch `market-cache`, `daily/yahoo/` and `daily/twelvedata/` | daily bars, 43 and 27 symbols, the longest looked at from August 2020; one commit, replaced each time | `scripts/save_market_cache.sh`, called by `market-data.yml` (about every half hour on trading days) and the close run of `pages.yml` |
| the same branch, `quotes/`, `deviations/`, `radar/` | last quotes, comparisons of the sources, sector radar | the same |
| `main`, `history/intraday/QQQ.csv.gz` and `_GDAXI.csv.gz` | 5-minute bars from Yahoo since 18 and 21 September 2026 | `load_intraday_store(save=True)` in `quantdesk/data.py`, committed by the close run |

**Owner's decision, 29 December 2026: both stay as they are.** Nobody changes this without his word. What a later clean-up has to know:

- The site build restores the cache from the branch, and the opening-range records need the 5-minute bars, because Yahoo serves only about 60 days of them. Move first, delete after.
- The natural place is `quantdesk-private`. The build's key there is read only; writing needs a second key, which the owner has to allow.
- Deleting the files on `main` leaves their older states in the git history. Rewriting that history is advised against: the frozen test plans name commits by their hash.
- The terms of Twelve Data and Yahoo on showing or passing on data: the licence flag above, and the scout's reading of 29 December (`docs/HANDOVER.md`).
- Any check of the data layer should list again what is public: `git ls-tree -r origin/market-cache` and `git ls-files history`.

## 1. Source matrix

Canonical IDs stay the current `config/market.yaml` keys, so the site does not change. The matrix lives
in the new `config/data_sources.yaml` (WP3).

| Asset (canonical ID) | Live (intraday) primary | Daily history primary | Cross-checks (kind) | Why / notes |
|---|---|---|---|---|
| 27 US ETFs: SPY QQQ IWM DIA RSP, XL* (11), TLT IEF HYG GLD SLV USO UUP EFA, IVW IVE, EEM | **TD `/quote`** (symbol plus `mic_code`: ARCX; QQQ, TLT and IEF on XNMS) | **TD `/time_series 1day`**, `adjust=none` (raw) and `adjust=all` (adjusted), final the next morning | Yahoo (level), Finnhub `/quote` (level, optional), proxy index (return, below) | All on Basic. Price from TD. Volume from Yahoo. Corporate actions are cross-checked between TD's adjustment and Yahoo's actions. |
| ^GSPC, ^NDX | Yahoo | Yahoo | FRED SP500 / NASDAQ100 (level, daily close), SPY / QQQ (return) | No US indices on TD at any listed level. |
| ^STOXX50E, ^GDAXI, ^FTSE | Yahoo | Yahoo | TD `STOXX50E` (Pro), `GDAXI` / `FTSE` (Grow): only if the plan allows (WP0) | Single source on Basic: flagged `single_source`, not an error. |
| ^N225 | Yahoo | Yahoo | FRED NIKKEI225 (level) | Closes 06:00 UTC; covered by the 06:xx run. |
| GC=F, SI=F | Yahoo (front-month future) | Yahoo | TD `XAU/USD`, `XAG/USD` spot (return; Grow per the pricing page, WP0 checks Basic), GLD / SLV (return) | Future vs spot or ETF: compare **returns, never levels** (basis, roll). |
| BZ=F, CL=F | Yahoo | Yahoo | FRED DCOILBRENTEU / DCOILWTICO (return, lags days), USO (return, CL only) | Skip the check on roll days (`roll_suspected`). |
| ^VIX, ^VIX3M | Yahoo | Yahoo | FRED VIXCLS (level, VIX only), Cboe CSV if WP0 shows it reachable | Not on TD. |
| US2Y, US10Y, US30Y | Yahoo ^TNX / ^TYX (10Y, 30Y; provisional) | **US Treasury par CSV** (official, final) | FRED DGS2/10/30 (identical republication, 0.5 bp), ^TNX vs Treasury 10 Yr on the same date (5 bp) | Keep the existing ordered `yield:` lists, with the roles made explicit. US2Y has no live source (daily only). |
| DE2Y, DE10Y | none | **Bundesbank BBSIS** (same day, about midday CET) | ECB AAA curve (sanity only, ±40 bp; it is a different curve) | Bonds on TD need Grow or Pro. |
| **New world group FX**: EUR/USD, USD/JPY, GBP/USD | **TD `/quote`** | TD `/time_series 1day` | Yahoo `EURUSD=X`, `JPY=X`, `GBPUSD=X` (level, 5 bp), ECB EXR (level, daily, 25 bp) | 3 credits per run. |
| FX: DXY (`DX-Y.NYB`) | Yahoo | Yahoo | UUP (return) | Not on TD Basic. It is also the UUP distribution proxy. |
| **New rates strip** (optional, WP6): €STR, ECB deposit rate, EFFR plus Fed target, US 3M bill | none | ECB EST / FM, NY Fed API, Treasury bill-rates CSV (`type=daily_treasury_bill_rates`, replaces FRED DTB3 without a key) | FRED (if key) | Official, keyless, daily. Reserves (FRED WRESBAL, weekly) are phase 2. |
| Intraday 5-minute bars (11 sectors plus SPY) | **Yahoo** | (n/a) | (none) | TD Basic intraday volume is about 5 % of the tape, so RVOL and the flow shares need consolidated volume. Yahoo is the better source here (R1). |

Proxy pairs for return checks (`proxy:` in the config): SPY~^GSPC, QQQ~^NDX, GLD~GC=F, SLV~SI=F,
USO~CL=F, UUP~DX-Y.NYB.

## 2. Architecture

New package `quantdesk/feeds/`. It is network-light; everything except `_get` is unit-tested.

```
feeds/schema.py      Quote, DailySeries, Candidate, Resolved dataclasses + to_json()
feeds/http.py        get(url, headers, params, timeout) with retries/back-off, redaction, User-Agent
feeds/budget.py      TokenBucket(per_min), DailyLedger(per_day), persisted in cache/budget.json
feeds/calendar.py    is_open(mic, ts), session(mic, date), last_session(mic, ts), expected_pub(source, date)
feeds/cache.py       read/write quotes, daily series, official series, state.json; TTL logic
feeds/planner.py     build the fetch plan for this run (what is stale, which market is open, credit cost)
feeds/adapters/{twelvedata,yahoo,finnhub,treasury,fred,ecb,bundesbank,nyfed}.py
feeds/validate.py    staleness, outliers, corporate-action detection, proxy checks
feeds/consensus.py   per-asset selection + provenance + deviation rows
feeds/run.py         CLI: python -m quantdesk.feeds.run --mode intraday|close|cache-only|smoke
```

**Adapter interface**, one per source:

```python
class Adapter(Protocol):
    name: str                       # "twelvedata"
    requires_env: tuple[str, ...]   # ("TWELVEDATA_API_KEY",) ; missing -> adapter.available=False
    def cost(self, op: str, symbols: list[str]) -> int: ...       # credits; 0 for keyless sources
    def quotes(self, symbols: list[str]) -> dict[str, Quote]: ...
    def daily(self, symbol: str, start: str, adjust: str) -> DailySeries: ...
```

The planner maps canonical IDs to source symbols, so adapters never see canonical IDs. A missing key sets
`available=False`; the planner then skips the adapter and the reason ends up in `data_quality`. A 401 sets
`key_rejected`, and a 403 sets `not_on_plan[symbol]` (persisted until the next smoke test).

**Normalised schema.** `Quote`, one per (source, symbol):

| Field | Type | Notes |
|---|---|---|
| `id`, `source`, `source_symbol` | str | canonical ID, adapter name, vendor symbol |
| `asset_class` | enum | `etf`, `index`, `future`, `fx`, `yield`, `rate`, `vol` |
| `price` | float | last; yields in % |
| `prev_close` | float | the same source's previous **official** close, raw (unadjusted) |
| `change`, `change_pct` | float | recomputed by us from `price` and `prev_close` (vendor values are only compared) |
| `volume`, `volume_scope` | float, enum | `consolidated`, `partial_venue` (TD Basic real time) or `none`; only `consolidated` is displayed |
| `currency`, `mic`, `exchange_tz` | str | e.g. USD, ARCX, America/New_York |
| `ts_utc`, `ts_local` | ISO 8601 | time of the last trade or bar (TD `last_quote_at`, Finnhub `t`, Yahoo last 1m/5m bar) |
| `session_date` | date | exchange-local trading date the price belongs to |
| `is_final` | bool | official close (TD EOD, Yahoo after the close plus 30 min, official feeds) |
| `adjusted` | enum | `raw`, `split`, `all` |
| `delay_min` | int | declared vendor delay (0 TD and Finnhub US, 15 Yahoo for some indices) |
| `fetched_utc` | ISO 8601 | |

`DailySeries` columns: `date, open, high, low, close_raw, close_adj, volume, final`.

**Cache (R3).** It lives on an orphan branch **`market-cache`**, checked out at `history/market_cache/` in
the workflow. Each run amends and force-pushes a single commit, so neither main nor the changelog (built
from git log) gets 30 commits a day. If the branch is missing, the first run creates it.

```
quotes/<source>.json            {id: Quote}
daily/<source>/<SAFE>.csv       DailySeries (SAFE = pipeline.safe_name); ~100 kB each, ~6 MB total
official/<source>_<series>.csv  date,value
state.json                      per (source,id): last_ok, last_try, fails, breaker_until, not_on_plan
budget.json                     {"date": "2026-12-21", "twelvedata": {"used": 312, "runs": [...]}, "finnhub": {...}}
deviations/<YYYY-MM-DD>.csv     every comparison of the day (rolled into main at the close run)
```

**TTLs** (an item is refetched only if stale and its market is relevant):

| Class | Market open | Market closed |
|---|---|---|
| US ETFs, FX (TD) | 25 min (one per 30-min run) | none until the next session; one post-close fetch (`close+10 min`); TD EOD final the next morning (after 05:00 UTC) |
| Yahoo live (indices, futures, VIX, DXY) | 25 min | one post-close fetch per exchange, then none |
| Yahoo daily history | tail (`period=5d`) every run; full refetch (re-adjustments) at the close run | |
| Official (Treasury, Bundesbank, ECB, NY Fed) | poll from `expected_pub` every 2 h until today's value is present, then stop for the day | |

**Budget scheduler.** `TokenBucket(per_min=6)` for TD: 75 % of 8, so at least 20 % headroom (R4). It
blocks and sleeps until the rolling 60-s window has room, and it charges `cost()` before each request.
`DailyLedger(per_day=640)`: 80 % of 800, shared across runs through `budget.json`. The ledger resets at
00:00 UTC. TD's own reset time is not documented; WP0 checks `/api_usage`. The planner orders the work
by priority:

1. Morning finalisation.
2. ETF quotes for open markets.
3. FX.
4. Back-fills.

It drops low-priority items when the planned cost exceeds the remaining daily budget minus a reserve of
40 credits. Finnhub: bucket 45/min. Yahoo: at most 4 HTTP batches per run (live 5-minute bars for all
Yahoo symbols, daily tail, intraday sector bars, actions at the close run).

**Budget arithmetic (TD Basic, US trading day, winter time).** Runs at :07 and :37 past each hour, 06:07-21:37 UTC.

| Item | Runs | Credits/run | Credits/day |
|---|---|---|---|
| ETF quotes while NYSE is open (14:30-21:00 UTC: runs 14:37 … 20:37) | 13 | 27 | 351 |
| ETF post-close quote (21:07) | 1 | 27 | 27 |
| FX quotes, 06:07-21:37 | 32 | 3 | 96 |
| Morning finalisation: ETF `time_series` raw + adjusted (`outputsize=5`) | 1 | 54 | 54 |
| FX daily top-up | 1 | 3 | 3 |
| **Total** | | | **531 = 66 % of 800** (34 % headroom) |
| One-off back-fill (6 years raw + adjusted, outputsize 1600) | once | 54 | 54 (fits in the reserve) |

Per minute: 30 credits per run at 6/min means about 5 min of pacing per run, or 75 % of the
8-credit minute. **A faster cadence does not fit:**

- 20-min runs: 20 × 27 + 48 × 3 + 57 = 741 credits (93 %).
- 15-min runs: 27 × 27 + 64 × 3 + 57 = 978 credits (over 800).

**So the cadence is every 30 min, 06:07-21:37 UTC, Mon-Fri.** That is twice the minimum, and it covers
Xetra (07:00/08:00-15:30/16:30 UTC), LSE and the US session in both DST regimes. The planner, not the
cron, decides what is open. If the owner upgrades to Grow (55/min, no daily cap), set `plan: grow` in
`config/data_sources.yaml`. That allows 15-min cadence plus GDAXI, FTSE, commodities and bonds on TD.
Finnhub (optional): 14 × 27 = 378 calls/day at ≤ 45/min. Yahoo: ≤ 4 requests per run, about 130 a day.

**Retries and back-off** (`feeds/http.py`):

| Error | Action |
|---|---|
| 429 | Sleep until the next minute window plus 2 s jitter; max 2 retries; then defer the item to the next run. |
| 5xx or timeout | Back off 2 s, 4 s, 8 s with jitter; max 3 tries. |
| 401 / 403 | No retry; mark `key_rejected` or `not_on_plan`. |
| Yahoo `YFRateLimitError` / empty frame | One retry after 30 s, then use the cache. |
| Any source failing 3 runs in a row | Circuit breaker: skipped for 6 h; recorded in `state.json`. |

A run has a wall-clock cap of 15 min (`timeout-minutes: 20` on the job).

**Graceful fallback.** Every displayed value is the consensus result (section 3). If all live sources fail,
the cached value is shown with its old `as_of` and the flag `stale`. A run never writes an empty frame over
good cached data; this extends the current `combine_first` rule.

**Integration with the existing build.** `pipeline.build_market_data` gets its frames from
`feeds.run.market_frames(cfg, mode)` instead of `load_ohlcv` and `world.load_yield`, in the same shape:
`{"close": df, "volume": df}`, yields as `{key: (series, source)}`. The live price becomes or overwrites
the row for the current `session_date`. `market.py` and `world.py` statistics stay unchanged.
`--source synthetic` and `--source local` keep working: the feeds layer is bypassed.

## 3. Validation and cross-checking (`feeds/validate.py`, `feeds/consensus.py`)

**Per-candidate checks** (before any comparison):

| Check | Rule | Flag |
|---|---|---|
| Staleness, open market | `now - ts_utc > ttl + delay_min + 15 min` | `stale` |
| Staleness, closed market | `session_date < calendar.last_session(mic)` | `stale` |
| Staleness, official yield | date < last expected publication by more than 1 business day (SIFMA/TARGET days can differ from exchange days) | `stale` |
| Sanity | price > 0; yields between -2 and 20; FX within ±20 % of the 1-year range | `invalid` (dropped) |
| Outlier vs own volatility | z = ln(price / prev_close) / σ_EWMA(t-1) (same λ = 0.94 as market.py); yields Δbp / σ_bp | `\|z\| > 6`: `outlier`, needs confirmation |
| Corporate action (funds) | see below | `suspected_distribution`, `split` |
| Futures roll | Yahoo continuous front month jumps while the spot or ETF proxy does not (residual > 2 %) | `roll_suspected`; skip the return checks that day |

**Distributions and splits (UUP test case).** The adjusted history used for statistics is rebuilt at every
close run from vendor-adjusted series: TD `adjust=all` as primary, Yahoo adjusted close as the check.

- **Payout recorded by one vendor only.** Twelve Data records a fund's payout days after the ex-date. A payout
  of the last 10 sessions that only Yahoo has is applied to the Twelve Data series (`with_recent_payouts`), so
  the fall is not shown as a market move (21 Dec 2026: XLP -1.1 %, not -2.1 %; 11 sector funds and RSP).
- **Futures, change of contract.** Yahoo's continuous futures switch delivery month overnight, and the previous close
  is then that of the old month (22 Dec 2026: Brent +0.4 % shown by Yahoo, +2.6 % in one contract). The 5-minute history
  is of one contract, so its bar at settlement gives the right previous close (`Quote.contract_prev`, kept per date in
  `state.json`); `join_contracts` scales the earlier history when the two differ by more than 0.3 %.
- **High and low of the day** (futures, indices, VIX) come from the 5-minute bars and are shown only when Yahoo's daily bar
  confirms them within 0.3 %.
- **Factor check.** The adjustment factor `close_adj / close_raw` is compared between TD and Yahoo over
  the last 30 days. A difference of more than 0.2 % gives the flag `adjustment_mismatch` (and the TD
  factor is used).
- **Live day, ex-date not yet adjusted.** For a fund with a `proxy`, compute the residual
  `r_fund - β·r_proxy`. β is the 1-year OLS of the daily returns and is cached. The day is flagged
  `suspected_distribution` when either:
  - the residual is below `-max(1 %, 5·σ_resid)`, or
  - there is no proxy, `z < -4`, and the month is in `distribution_months` (config; UUP: [12]).

  The estimated amount is `-residual × prev_close`. The row still shows the reported change, with a
  marker and the tooltip "probably ex-distribution, est. $0.79". The day is **excluded** from the σ-move,
  "big days" and band statistics until a source records the event. The flag then clears and the
  total-return change replaces it.
- **Fixture.** `tests/fixtures/feeds/uup_2026-12-21/`, built from the probe values: prev close 30.49,
  live 29.6952, Yahoo `Dividends = 0` on the ex-date, DXY +0.05 %. Expected: `suspected_distribution`
  with an estimated amount of about 0.80, and `sigma_move` is None. The next-day fixture has a dividend of
  0.80 on 21 Dec plus adjusted closes. Expected: the flag clears and `ret_1d` is the total-return value
  (|ret_1d| < 0.3 %).

**Calendars** (`feeds/calendar.py`). Use `exchange_calendars` (new dependency) for XNYS, XETR, XLON and
XTKS. It covers holidays and early closes (13:00 ET on 24 Dec and the Friday after Thanksgiving). Add a
small TARGET2 rule set for the ECB (1 Jan, Good Friday, Easter Monday, 1 May, 25-26 Dec). For CME
futures and FX, treat the market as open Sun 22:00 to Fri 22:00 UTC except 25 Dec and 1 Jan. If the
import fails, the fallback is weekdays only, logged. `store.us_early_closes` and `store.xetra_holidays`
stay for the research store.

**Multi-source comparison.** Compare only candidates whose `ts_utc` lie within 10 min of each other (live)
or with the same `session_date` (final). Deviation: `dev_bp = 1e4·|p_a/p_b - 1|`. For yields and rates it
is `|y_a - y_b|·100` bp; for return checks, `1e4·|r_a - r_b|`.

| Class | Comparison | Tolerance (ok if ≤) |
|---|---|---|
| US ETF live (TD / Yahoo / Finnhub) | level | `max(8 bp, 2·σ_d·√(Δt/390 min))` |
| US ETF final (TD EOD vs Yahoo close) | level | 2 bp |
| Index final (Yahoo vs FRED) | level | 2 bp |
| VIX final (Yahoo vs FRED VIXCLS) | level | 0.05 vol points |
| FX live (TD vs Yahoo) | level | 5 bp |
| FX vs ECB reference (daily) | level | 25 bp (different fixing times) |
| US yields: Treasury vs FRED | level | 0.5 bp |
| US yields: ^TNX vs Treasury 10 Yr | level | 5 bp |
| DE yields vs ECB AAA | level | 40 bp (sanity only) |
| Proxy pairs SPY/QQQ vs index | 1-day return | 15 bp |
| Proxy pairs UUP vs DXY | 1-day return | 30 bp |
| Proxy pairs GLD/SLV/USO vs future | 1-day return | 60 / 80 / 80 bp |
| Gold/silver future vs TD spot | 1-day return | 60 bp |

**Consensus and selection rule** (per asset, per run). Prices are never averaged, because averaging
mixes timestamps; one source is selected:

1. Drop `invalid` candidates. Drop `stale` candidates unless nothing else is left.
2. `primary` is the first available source in the asset's priority list (TD first where it is listed; with
   `twelvedata.display: false`, TD is skipped here but still votes).
3. Only one candidate: select it, flag `single_source`.
4. All level comparisons with the primary within tolerance: select the primary, flag `ok`.
5. A comparison breaches tolerance:
   - **3+ sources:** select the candidate closest to the median and flag `resolved`. Log which source is
     out of line.
   - **2 sources:** keep the primary if it is not an `outlier` (flag `disputed`). If the primary is an
     outlier and the other source is not, select the other source and flag `fallback`.
6. `outlier` with no confirming source within tolerance: show the value with `unconfirmed`, and exclude
   it from the σ statistics.
7. Return checks against proxies never change the selection. They only add flags
   (`suspected_distribution`, `roll_suspected`, `proxy_breach`).

**Provenance in `market.json`.** Every world-board item and asset row gets:

```json
"src": {"id": "twelvedata", "asof": "2026-12-21T15:37:12Z", "final": false,
        "vs": ["yahoo", "finnhub"], "dev_bp": 1.4, "flag": "ok", "n": 3}
```

Top-level fields:

```json
"data_quality": {"primary": "twelvedata" | "yahoo",
                 "live": ["twelvedata", "yahoo", "treasury", "bundesbank"],
                 "inactive": {"finnhub": "no key"},
                 "asof_oldest_live": "...", "asof_newest": "...",
                 "checked": 41, "ok": 38, "flagged": {"disputed": 1, "stale": 1, "single_source": 7},
                 "td_credits_today": 312, "td_status": "ok" | "no key" | "key rejected" | "over budget"}
```

**Deviations log.**

- Every comparison is appended to `deviations/<date>.csv` on the cache branch. Columns: `ts, id, a, b,
  kind, dev_bp, tol_bp, ok, flag`.
- The close run aggregates the day into **`history/data_quality/deviations.csv`** on main: one row per
  (date, id, pair) with `n, median_bp, max_bp, breaches, flags`. It is committed with the existing
  metrics commit.
- `site/data/data_quality.json` holds the last 30 days per source pair: median deviation and breach rate.
- Sources with a breach rate above 10 % over 20 days are listed for review in the build log.

**Dashboard surface** (`site/assets/market-data.js` and the views that use it, no new dependencies):

- **Data-quality line** (in the menu behind the brand), for example "Data: Twelve Data (US ETFs, FX) · Yahoo (indices, futures,
  VIX) · Treasury, Bundesbank · as of 15:37 UTC · 41 checked, 1 disputed, 1 stale". Without the key the
  line reads "Twelve Data inactive (no key), Yahoo live".
- **Per value:** the source, as-of time and deviation on a tap (the "!" of a flagged tile, "Source" in a
  market's view). A small "!" marker for `disputed`, `stale`, `suspected_distribution`, `unconfirmed`,
  `fallback` and `roll_suspected`.
- **Header:** the overall as-of ("Updated ...") in the top bar.

## 4. Scheduling (`.github/workflows/market-data.yml`, `pages.yml`)

| Trigger | Cron (UTC) | Mode | Credits |
|---|---|---|---|
| Intraday (`market-data.yml`, then a build) | `7,37 6-21 * * 1-5` | `intraday`: planner fetches only stale items of open markets; 06:07 also finalises TD EOD | as section 2 |
| Close | `30 22 * * 1-5` (keep; update the `CLOSE_RUN` comparison) | `close`: final quotes, full Yahoo history, official yields, deviations roll-up, metrics history, paper book | ETF post-close already done |
| Push to main, `workflow_dispatch` | | `cache-only` (zero credits) unless the dispatch input `refresh: true` | 0 |
| Smoke test (WP0) | `workflow_dispatch` only, separate workflow | `smoke` | ≤ 24 |

- **Market clock.** GitHub started this repo's scheduled runs 1 to more than 10 hours late (15 to 18
  Dec 2026), while dispatched runs start within seconds. `market-clock.yml` therefore keeps one job up
  from Monday to Friday, nights included (`scripts/market_clock.py`), that dispatches the refresh at :07 and :37, the paper job
  22 minutes before the NYSE close and the close run (`close=true`) 45 minutes after it. The crons above stay
  as a backup; a double start does no harm. Its own start still depends on GitHub's scheduler, so it
  has a start time every two hours and hands over to a new job before the 6-hour limit.
- **Offsets.** `:07` and `:37` avoid the top-of-hour congestion. A late run is harmless because the
  TTLs, not the clock, decide.
- **Concurrency.** Keep the group `pages` with `cancel-in-progress: false`; at most one run is queued.
  The smoke test uses its own group, `data-smoke`.
- **No-op runs.** If the planner finds nothing open and nothing due (holidays, early-morning runs with
  no European session, weekend dispatch), it writes `noop=true` to `$GITHUB_OUTPUT`. The build and deploy
  steps are then skipped, so there are no credits, no Pages deploy and no cache commit.
- **Weekends.** The cron does not fire. FX trades from Sunday 22:00 UTC, but is refreshed from Monday
  06:07. The Monday 06:07 run fetches the overnight Asian closes and the TD EOD for Friday.
- **Runtime.** About 6-8 min per run (5 min of TD pacing), 33 runs/day, free on a public repo.
- **Inactivity rule.** The daily metrics commit on main keeps the 60-day rule from disabling the schedule.

## 5. Security

- Keys only from the environment: `TWELVEDATA_API_KEY`, optional `FINNHUB_API_KEY`, `FRED_API_KEY`,
  `STOOQ_API_KEY`. In the workflow they are set as `env:` from `secrets.*` **only on the build step that
  fetches**, never on the changelog, stamp or deploy steps.
- Send keys in headers where the API allows it: TD `Authorization: apikey <key>`, Finnhub
  `X-Finnhub-Token`. FRED allows only the query parameter. The `/batch` body must not carry `apikey=`;
  the header covers it (WP0 verifies).
- `feeds/http.py` builds requests itself and never logs URLs with parameters. It logs
  `source host path status` only.
- A redaction function is applied to every log record (a `logging.Filter` on the root logger) and to every
  exception message, before it is re-raised or stored in `state.json`, `market.json` or the deviations log.
  It replaces:
  - the literal values of all four keys;
  - their URL-encoded forms;
  - `(apikey|api_key|token)=[^&\s]+` with `***`.
- Never use `set -x`. Never print the environment. GitHub masks secrets in logs, but not transformed
  copies, so the redaction step is required regardless.
- The browser never calls a data API (R2). A test greps `site/` for `twelvedata`, `finnhub`, `apikey`,
  `api_key` and `token=` and fails on any hit.
- Recorded fixtures are scrubbed. A test fails if a fixture contains a 32-hex-character string next to
  `apikey`, `token` or `api_key`. The fixture recorder in WP0 strips headers.
- The key the owner pasted in chat must not appear anywhere in the repo, the docs, the commits or the
  fixtures. Rotation is recommended because it was shared in plain text.

## 6. Work packages (builder: one PR, commits per WP; no live calls in CI)

All tests use recorded fixtures under `tests/fixtures/feeds/` plus monkeypatched `feeds.http.get`; the
existing gate is `ruff check . && pytest -q && python -m quantdesk.pipeline --source synthetic`.

| WP | Content | Files | Acceptance tests |
|---|---|---|---|
| **WP0** Smoke test (first, merge alone) | Manual workflow. Calls each adapter once for a handful of symbols with the secrets. Prints a table `source, symbol, status (ok / not_on_plan / no_data / error), latency, as-of, price` without the key. Writes `history/data_quality/smoke-<date>.json` and commits it to main. TD symbols (≤ 24 credits, paced 6/min): SPY, QQQ (XNMS), UUP, EUR/USD, XAU/USD, XAG/USD, GDAXI, FTSE, STOXX50E, N225; one `/batch` of 2; `/api_usage`. Also records whether TD response headers report credits used or left. Yahoo: 5 symbols. Finnhub: SPY (if key). FRED: DGS10 (if key). Treasury, ECB (EXR, EST, FM), Bundesbank, NY Fed, Cboe VIX CSV, Stooq (if key). | `.github/workflows/data-smoke.yml`, `scripts/data_smoke.py` (may use minimal inline adapters until WP2 lands, then switch to `feeds.adapters`) | `tests/test_data_smoke.py`: with fake adapters, the output JSON has one row per (source, symbol); a fake key never appears in stdout or the JSON; 403 maps to `not_on_plan` |
| **WP1** Core | schema, http (retries, back-off, redaction), budget (bucket and ledger), calendar | `quantdesk/feeds/{__init__,schema,http,budget,calendar}.py`, `pyproject.toml` (+`exchange_calendars`) | Redaction of the literal key, URL-encoded key and query parameters in log records and exceptions. The bucket never exceeds 6 per 60 s on a fake clock. The ledger persists, resets at 00:00 UTC and refuses work when the request plus the reserve exceeds 640. 429 → wait, then retry; 401/403 → no retry. `is_open(XNYS)` is false on 25 Dec 2026, closes 13:00 ET on 24 Dec 2026 and is false for Xetra on 24 Dec. |
| **WP2** Adapters | twelvedata (quote, time_series raw/all, batch, header auth, `not_on_plan`), yahoo (live 5-minute batch, daily tail, actions, curl_cffi default session), finnhub (quote), treasury (CSV, par and bill rates), fred (API key), ecb (csvdata), bundesbank, nyfed. Optional `providers/twelvedata.py` implementing the store `Provider.daily` for local use. | `quantdesk/feeds/adapters/*.py`, `tests/fixtures/feeds/<source>/*.json\|csv` | Each fixture parses into `Quote` / `DailySeries` with UTC timestamps, `session_date`, `volume_scope` and `currency`. TD error JSON `{"code":403}` → `not_on_plan`. TD `/quote` volume is marked `partial_venue`. ECB `csvdata` and Bundesbank `"."` rows parse. Missing env → `available=False` with no network call. |
| **WP3** Config | Source matrix as data: per ID the priority list, source symbols, `mic_code`, proxy, `distribution_months`, asset class, market MIC. Plan block `twelvedata: {plan: basic, per_min: 8, per_day: 800, headroom: 0.2, display: true}`. Add the world group FX (EUR/USD, USD/JPY, GBP/USD, DXY) to `config/market.yaml`. | `config/data_sources.yaml`, `config/market.yaml` | Config test: every `market.yaml` ID has an entry; every TD symbol is in the Basic whitelist from the WP0 result or is marked `plan: grow\|pro`. |
| **WP4** Cache and planner | Cache read/write on `history/market_cache/`, TTLs, `state.json`, circuit breaker, planner ordering and budget cut, modes `intraday`, `close`, `cache-only`, `smoke` | `quantdesk/feeds/{cache,planner,run}.py` | Fake clock at 15:37 UTC on a weekday: the plan holds 27 ETF + 3 FX TD credits plus the Yahoo batches. At 09:07 UTC: FX only for TD, plus Yahoo EU indices. On Saturday or 25 Dec: `noop`. Planned TD credits for a simulated full day ≤ 640. With the ledger at 630: priority items only. `cache-only` makes zero adapter calls. |
| **WP5** Validation and consensus | Section 3: staleness, outliers, the distribution rule, roll, tolerances, the selection rule, the deviations CSV and the daily roll-up | `quantdesk/feeds/{validate,consensus}.py`, `history/data_quality/.gitkeep` | Table-driven cases for rules 1-7. UUP fixtures for both days (section 3). A stale TD quote plus a fresh Yahoo quote → Yahoo with `fallback`. A one-source asset → `single_source`. Yields compared in bp. Futures vs spot compared by returns only. |
| **WP6** Pipeline and site | `build_market_data` uses `feeds.run.market_frames`; `src` per row and tile, `data_quality` top level; `site/data/data_quality.json`; footer line, tooltips and markers in `market.js` (and `ticker.js` for the as-of; both were replaced by the Bento front end, see DASHBOARD.md); optional rates strip | `quantdesk/pipeline.py`, `quantdesk/world.py` (yields via feeds), `site/assets/market.js`, `site/assets/style.css` | `pipeline --source synthetic` still passes and sets `data_quality.primary = "synthetic"`. A fixture-driven build produces `src` on every item. Grep test: no API host or key strings in `site/`. |
| **WP7** Workflow | Crons, modes, `noop` output and skipped steps, cache-branch checkout and amend/force-push, secrets only on the fetch step, `timeout-minutes: 20` | `.github/workflows/pages.yml` | `actionlint`, if available; a test parses the YAML and asserts the crons, that secrets are referenced on exactly one step, and that the `CLOSE_RUN` string matches the close cron |
| **WP8** Docs | Update `docs/DATA.md` (providers table, keyless FRED is broken, Stooq), `docs/MARKET.md` (sources, cadence), `CHANGELOG.md` line, this file's status | docs | |

**Order:**

1. **WP0**: merge, then the coordinator dispatches it once and reads `history/data_quality/smoke-*.json`.
2. WP1.
3. WP2 and WP3 in parallel. WP3 uses the WP0 result for the Basic whitelist.
4. WP4 and WP5 in parallel.
5. WP6.
6. WP7.
7. WP8.

If time runs short, ship WP0-WP4 plus WP6 with only the consensus rules 1-4 first. That gets TD live
for ETFs and FX with provenance and the footer. WP5's distribution and proxy rules follow in a second PR.

**Open questions for the owner** (defaults chosen, nothing blocks):

1. TD display licence. Default: `display: true`.
2. Free `FRED_API_KEY` and `FINNHUB_API_KEY` secrets. Recommended; everything works without them, with
   fewer cross-checks.
3. Rotate the TD key that was pasted in chat.

## Implementation notes (T4b)

Since 25 Dec 2026 the site's trading hours and the paper job read a generated holiday file,
`config/exchange_holidays.yaml` ([DASHBOARD.md](DASHBOARD.md), "Exchange holidays"). The feeds calendar below is separate.
The site is private on Cloudflare Pages ([HOSTING.md](HOSTING.md)).

Built as designed, with these differences:

- **Calendars** (`feeds/calendar.py`): no `exchange_calendars` dependency. The standing holiday and
  early-close rules for XNYS, XETR, XLON, XTKS, TARGET and FX/CME are coded (Easter computed), with
  tests for 25 Dec, 24 Dec early close and DST. One-off closures are not modelled.
- **Cron**: the workflow decides the mode (`intraday`, `close`, `cache-only`) from the schedule;
  `workflow_dispatch` is `cache-only` unless the input `refresh` is true. Only the close run commits
  to main (metrics, paper book, `history/data_quality/deviations.csv`).
- **STOOQ_API_KEY** is no longer passed to the build step (only the fetch step sees data secrets);
  the Stooq fallback in `data.py` therefore runs keyless.
- **Distribution days** keep the reported change but lose their sigma-move (`sigma_move: null`), with
  the marker and tooltip; the estimated amount is in `src.flags` (`est_distribution:<amount>`).
- **Yields**: official daily history (Treasury, Bundesbank) with the Yahoo ^TNX/^TYX value as a
  provisional newer row; FRED and ECB series are cached as cross-checks and compared in
  `daily_checks`. With an empty cache the legacy `world.load_yield` path runs.
- **Back-fill**: at most 10 Twelve Data assets (2 credits each) per run until each has 1,200 rows;
  a changed adjustment factor in the morning finalisation re-queues an asset.
- **First run**: an empty cache fetches every open or never-fetched asset once (bootstrap), then the
  TTL rules apply. The first intraday runs therefore spend the back-fill credits from the reserve.
