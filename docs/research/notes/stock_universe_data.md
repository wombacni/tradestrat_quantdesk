# Stock universe data: plan (written 24 Dec 2026, not yet executed)

Order of the owner, 24 Dec 2026: more high-quality single stocks, with the dead ones, above all smaller companies; other
regions with good free data; more depth per name. He then asked that the work be **planned and written down first** and
started only on his word. **Nothing below is to be run before the lead says so.** Marks: **[M]** measured here, **[P]**
stated by a page opened today, **[S]** seen only in a search result summary, **[J]** judgement, **[U]** unverified
(from memory, to be checked first).

## State on disk

- Downloaded by this task: **nothing** (0 GB). No folder was created under `data/store/ext/`.
- Code written: `scripts/data/smid_walkback_check.py` (read only, no network, passes ruff).
- Already there and used below **[M]**: `ext/sec_nport_holdings` (5.0 GB), `ext/sec_fundamentals` (0.8 GB),
  `ext/sec_insider_trading` (2.1 GB), `ext/sec_13f` (5.5 GB), `ext/index_changes_zenodo` (54 MB).
  `ext/de_midcaps` belongs to another agent. Disk free: 246 GB.

## What was found

**Fund holdings pages are not usable.** BlackRock's terms forbid "any robot, intelligent agent, other automated device
or manual process" and "database scraping" to copy site data
([ladder tool terms, naming the whole "BlackRock Site"](https://blackrock.com/us/individual/compliance/ibonds-ladder-tool-terms))
**[P]**. The general iShares US terms page was not opened (the addresses tried gave 404). The desk had already rejected
iShares on this ground (`us_stocks_delisted.md`). SSGA and Vanguard: only current holdings seen **[S]**, terms not read.

**But the holdings history is already on disk**, from SEC Form N-PORT (ZipLime copy, Apache-2.0) **[M]**:

| fund | index proxy | first date | dates | equity lines, median | CUSIPs leaving, 2020-2025 per year |
|---|---|---|---|---|---|
| IWB | Russell 1000 | 2019-09-30 | 28 quarter ends | 1,010 | 58 to 85 |
| IWM | Russell 2000 | 2019-09-30 | 28 | 1,992 | 238 to 297 |
| IJH | S&P MidCap 400 | 2019-09-30 | 28 | 401 | 39 to 53 |
| IJR | S&P SmallCap 600 | 2019-09-30 | 28 | 603 | 61 to 87 |

4,820 CUSIPs, 4,656 symbols. CUSIP and ISIN given; 3.8% of rows have no symbol; the symbol is the latest one in the SEC
security master, not that of the date. No sector field. Public about 60 days after the date (`filed_date`).

**2016 to 2019** can be rebuilt by undoing the index changes of `index_changes_zenodo` from the first N-PORT date
(licence label doubtful; owner ruled: usable with limits, local only). Test on 2019-2022, three years back **[M]**:

| fund | holdings found by symbol | Jaccard | Jaccard without the changes |
|---|---|---|---|
| IJH | 92.8% | 0.850 | 0.496 |
| IJR | 91.7% | 0.825 | 0.531 |
| IWB | 89.4% | 0.774 | 0.653 |
| IWM | 92.7% | 0.815 | 0.464 |

The gap is probably mostly renames **[J]** (not attributed yet). Russell 1000 changes are quarterly ranges; S&P and
Russell 2000 are dated. The Russell 3000 workbook's dates did not parse (not needed: 1000 plus 2000).

**Dead names beyond the indices** **[M]**: the security master holds dated symbols per company (CIK) from 2006, mostly
from Form 4 (CELG to 2019-11, SIVB to 2023-03, TWX and MON to 2018-06). 11,100 plausible symbols valid in 2016 or later
with at least 3 sightings; 10,547 without those whose issuer is now on OTC.

**Alpaca** (docs only, no call made): bars accept many symbols, `limit` 10,000 across them, sorted by symbol, `asof`
resolves renames (`-` off), adjustment `raw` or `all`, `vw` in every bar
([bars](https://docs.alpaca.markets/reference/stockbars)) **[P]**; corporate actions need no symbol, up to 1,000 rows a
page, types include `cash_merger`, `stock_merger`, `name_change`, `worthless_removal`
([actions](https://docs.alpaca.markets/reference/corporateactions-1)) **[P]**. Terms as recorded in `docs/DATA.md`:
personal use, never redistributed, service meant for US residents.

## Part A: steps (US small and mid caps, from 2016)

**A1. Universe (no network; about 1 hour of work).** New `scripts/data/us_smid_universe.py`, output
`data/store/ext/us_smid_universe/{clean/,provenance.jsonl,QUALITY.md}` (no `raw/`: inputs are other `ext/` sets).

- `membership.parquet`: fund, date, ticker, name, CUSIP, ISIN, weight, `source` (`nport` or `walked_back`),
  `known_from` (filed date; for walked-back rows the change date), sector from
  `sec_fundamentals/raw/ZipLime__industry-classification/data/spans` (SIC with dates; check its columns).
- `spells.parquet`: series = (company, symbol), first and last date, funds. Company = CIK, else CUSIP. A symbol with two
  companies gets two series (`TICKER` and `TICKER@<last year>`).
- `symbols.csv` for the pull: group `index` (every member 2016+, about 5,600 symbols) and group `rest` (the other
  symbols of the security master, to about 11,000 in all). Columns: label, symbol, asof (last day the symbol meant the
  company), first, last.
- Checks: names per date against 400, 600, 1,000, 2,000; leavers per year; symbols with two companies; unmapped CUSIPs;
  the walk-back table above; 20 known deaths present (CELG, TWTR, SIVB, TWX, MON, ...).

**A2. Puller.** New `scripts/data/alpaca_daily.py` with `quantdesk/alpaca_daily.py`, settings
`config/research/alpaca_daily.yaml`, tests `tests/test_alpaca_daily.py` (fake provider).

- Reuse `AlpacaProvider.get_page`, `RateLimiter` (180 a minute), and the state and manifest pattern of
  `quantdesk/minute_archive.py`. Add to `quantdesk/providers/alpaca.py` a multi-symbol raw page method with `timeframe
  1Day`, and let `corporate_actions` take no symbols. Market-data host only.
- Batches of 100 symbols sharing one `asof` (group by quarter of the last day; `-` is not used). Fields o h l c v n vw,
  from 2016-01-01, adjustments `raw` and `all`. One state file per batch; files written atomically; Ctrl-C safe.
- A batch refused for one bad symbol (HTTP 400) is split until the symbol is found and recorded.
- Store: `ext/alpaca_daily/{bars_raw/,bars_adj/,state/,corporate_actions.parquet,manifest.csv,QUALITY.md}`.
- Commands for the lead (keys in the environment, no other Alpaca pull at the same time):

  ```bash
  python scripts/data/alpaca_daily.py pull --group index --max-hours 3
  python scripts/data/alpaca_daily.py pull --group rest --max-hours 3
  python scripts/data/alpaca_daily.py actions
  python scripts/data/alpaca_daily.py prepare   # no keys
  ```

| group | symbols | requests (both adjustments) | time | disk |
|---|---|---|---|---|
| index | about 5,600 | about 2,500 | 20 to 40 min | about 0.5 GB |
| rest | about 5,400 | about 2,000 | 20 to 30 min | about 0.5 GB |
| actions, whole market | - | 300 to 600 | under 5 min | under 0.1 GB |

All estimates **[J]**, from 10,000 bars a page; the script must print measured counts after the first 10 batches.

**A3. `prepare` and QUALITY.md.** Sessions present between first and last bar; symbols with nothing served, by year of
death; dead-name coverage per year against `membership.parquet` (member-days with a price); close and adjusted return
against the daily store for names in both (median, p95, share over 50 bp) and at least 50 stock-days listed; reuse (cut
a series at its spell's end plus 10 days, or at a gap over 30 sessions, and flag jumps over 80%); ends of dead names
against cash-merger terms in the actions; delisting returns are absent (assumption needed for bankruptcies).

**A4. Before 2016 (check, then decide).**

| candidate | where | to check | state |
|---|---|---|---|
| Quandl/Nasdaq WIKI, about 3,000 US names to 2018-03, "in the public domain" | archived quandl.com/data/WIKI | a login-free mirror with a clear licence (Zenodo, Kaggle, Hugging Face, web.archive.org); Kaggle needs a login, so it is out | 22 Dec: none found (data sheet); search again |
| `ext/us_stocks_delisted` (DoltHub) | on disk | no dead names before 2018: no help for pre-2016 | ruled out for this |
| other academic sets | Zenodo, Dataverse, Figshare | searched 22 Dec, none usable | low hope **[J]** |

If a mirror is found: 50 stock-days against the daily store (close_raw within 0.1%), dead names counted per year, then
`ext/quandl_wiki/{raw,clean,provenance.jsonl,QUALITY.md}`. About 450 MB, 5 min **[U]**.

## Part B: steps (other regions)

**Nothing opened yet; every line is [U].** Order of work: for each, read the terms page and the download page first
(about 3 to 5 page requests each), at 1 request a second; stop at any refusal, login or captcha.

| rank before checking | candidate and URL pattern to try | why | expected size, requests | tradable for him **[J]** |
|---|---|---|---|---|
| 1 | Poland: GPW daily quotation archive, `gpw.pl/price-archive` | EU, delisted names in daily files, possibly | under 1 GB; about 2,500 daily files for 10 years | partly, Warsaw lines at some brokers |
| 2 | Japan: JPX/TSE and J-Quants | large market, many names | J-Quants needs an account: then out | yes, main names at large brokers |
| 3 | India: NSE and BSE bhavcopy, `nsearchives.nseindia.com/...` | full history with dead names | 1 to 3 GB; about 2,500 files | **no**, not directly for a German retail investor |
| 4 | Brazil: B3 COTAHIST annual files, `bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A<YYYY>.ZIP` | one file a year, all securities, documented layout; unadjusted | about 1 GB; about 30 files | hardly (ADRs only) |
| 5 | Korea: KRX data portal | full market | export may need a session: then out | hardly |
| 6 | Taiwan: TWSE daily reports | full market | many requests, rate limits | hardly |
| 7 | Australia, Nordics (ASX, Nasdaq Nordic) | developed markets | history often paid or forbidden (nasdaq.com refuses: do not use) | partly |

Also search Zenodo and Hugging Face for open EU stock panels with delisted names. For each candidate record: years,
number of securities, dead names, adjustments (splits, dividends), volume, ISIN, sector, index membership by date,
terms quoted, size, one spot check. Download the best one or two only if terms allow and each is under 20 GB:
`ext/<name>/{raw,clean,provenance.jsonl,QUALITY.md}` and a data sheet `docs/research/next-level/data/<name>.md`, listed
in `data/INDEX.md`. Time **[J]**: research 1 to 2 hours of agent time; download 1 to 2 hours at 1 request a second.

## Part C: information depth (US names)

| field | source on disk | point in time | to do |
|---|---|---|---|
| shares outstanding, public float | `sec_fundamentals/raw/DenyTranDFW__edgar_xbrl_companyfacts` (381,098 and 117,438 rows) **[M]** | `filed` | join by CIK; market value = shares x raw close; adjust for splits after `end` |
| statements (as reported) | `ZipLime__company-fundamentals` | knowledge quarter and time | value, quality, growth features |
| earnings dates, 8-K events, splits, dividends | `ZipLime__earnings-calendar`, `-sec-8k-events`, `-corporate-actions` | yes | events |
| sector | `ZipLime__industry-classification` (SIC, NAICS with dates) | yes | A1; not the funds' GICS-like sector, which is not available |
| insider trades | `sec_insider_trading` | `knowledge_date` | ready |
| institutional holdings | `sec_13f` (from 2013), `sec_nport_holdings` (from 2019) | yes | ready |

Missing: short interest (FINRA refuses automated access; an exchange source is unverified), analyst estimates, news,
delisting returns, sector as index providers state it, membership before 2019 from a first-hand source. Steps: one
loader that joins the above by CIK and date, a coverage table per year for the A1 universe; no download; 2 to 3 hours.

## Order and time

A1, A2 (code and tests), lead runs the pull, A3, then A4, B, C. Agent time **[J]**: A1 to A3 about 3 hours plus about
1 hour of pulling; B 3 to 4 hours; C 2 to 3 hours.

## Open questions for the owner

1. Alpaca's terms are meant for US residents and do not expressly allow storing data; about 11,000 symbols of daily bars
   is the same use as the minute archive, larger. Go on?
2. The zenodo change lists (doubtful licence) would define membership 2016 to 2019. Acceptable, local only?
3. Start with `index` only, or also `rest` (more dead and tiny names, many illiquid)?
4. `config/data.yaml` still points `ishares_url` at an iShares holdings file that `quantdesk/universe.py` reads, although
   BlackRock's terms forbid automated access. Remove it?
5. Markets he cannot trade (India, Korea, Taiwan, Brazil) only as research replication sets, or not at all?
6. Would he create a free account anywhere (Nasdaq Data Link for WIKI, J-Quants for Japan)? The agent may not.
