# External data for the next-level programme: index

Team 1B, 22 December 2026. Files: `data/store/ext/<dataset>/` in the main checkout (never committed). One import for
all loaders: `scripts/nl/data/loaders.py`. Each data sheet (same folder as this file) holds source, terms, checks,
errors and the reproduced published number. **Read the sheet's "do not use for" before using a set.**

Verdict: *good* = passed the section 7 checks, use as described; *limits* = usable only as the sheet says;
*context* = for replication or description, not for a tradable result.

| Dataset | What it enables | Coverage | Verdict | Loader |
|---|---|---|---|---|
| [etf_daily](etf_daily.md) | cross-asset trend, carry, volatility-managed and sector rules on tradable funds | 1,454 funds, each from inception (SPY 1993-01) to 2026-12-21 | good for a list of funds fixed for economic reasons; **limits** for any cross section (closed funds missing: 1 of 127 recovered) | `load_etf_panel`, `load_etf_daily`, `load_etf_meta` |
| [index_daily](index_daily.md) | index rules on other markets and earlier decades | 54 indices (S&P 500 from 1928) and 81 paired ETFs | limits: high and low real only from the year in the sheet; opens mostly not | `load_index_daily`, `load_index_meta`, `load_index_etfs` |
| [futures_proxies](futures_proxies.md) | trend and carry on futures, same-contract returns; CFTC positions with release dates | 252 markets to 2024-03; EIA energy to 2024-04; COT 1986 to 2026-12-16 | limits: samples, not settlements; price rights unclear; Yahoo `=F` must not be used for returns | `load_futures_returns`, `load_futures_contracts`, `load_cot`, `load_eia_futures` |
| [fx_rates](fx_rates.md) | currency trend and carry, T-bill, yield curve, credit spreads | ECB 41 currencies from 1999; 160 FRED series (DGS10 from 1962) | good; publication lags are our assumptions; macro series are revised | `load_ecb_fx`, `load_fred` |
| [french](french.md) | factor regressions, replication back to 1926, 48 industries, regions | 443 tables, 1926-07 to 2026-10 | good as published portfolios (gross, mostly lag 0, not tradable) | `load_french`, `french_us_factors`, `french_intl_factors` |
| [aqr](aqr.md) | replication of time-series momentum, value and momentum everywhere, betting against beta, quality | 56 tables, 1877 to 2026-11 | good as published factors (gross) | `load_aqr`, `aqr_factor`, `aqr_tsmom` |
| [osap](osap.md) | 212 published anomalies, original sample and after publication | 1926 to 2025-12, monthly and daily | good as published portfolios (gross, lag 0) | `load_osap_ls`, `load_osap_ports`, `osap_signaldoc` |
| [osap_costs](osap_costs.md) | what trading a published signal costs: share of a side renewed a month | 181 signals, tenths, 1926 to 2017 | good as a cost rate; some signals were renewed more rarely than in `osap` | read `clean/turnover.parquet` |
| [ef_eth_flows](ef_eth_flows.md) | who sends which token to an exchange, every ERC-20 transfer | 169 coins with a perpetual, 96 drawn days in 24 blocks, 2021 to 2024 | agrees with Coin Metrics' count; wallet labels are from 2022 on; the whole span (165 GB) was refused | read `days/`; program `scripts/research/center/events_flow/r05_load.py` |
| [ef_coin_themes](ef_coin_themes.md) | public tags of coins: what a coin is for | 240 tags, read 1 January 2027 | limits: a list of today, loose tags, 65 tickers by hand; the site asks for payment beyond it | `scripts/research/center/events_flow/r12_theme.py` |
| [ml_staking_rates](ml_staking_rates.md) | gross reward of a coin locker by month: ADA, DOT, KSM, XTZ, KAVA, ETH from chain data; ATOM, AVAX, SOL and a few more rough | 2021 to 2024, 16 coins with a rate, no dead one | limits: gross rates; rough rows marked in `basis`; name TzKT where a figure of Tezos is shown | `scripts/research/center/models/r12_rates_load.py` |
| [jkp](jkp.md) | the same factors by country and region | 29 tables to 2025-12 | context: some small-country months are implausible, filter first | `load_jkp`, `jkp_wide` |
| [cboe_vix_futures](cboe_vix_futures.md) | term structure, volatility carry, hedges, same-contract returns | every VX contract since 2004-03 and VXM, to 2026-12-18 | **on hold** (terms); data good, the settle is never known at 15:50 ET | `vx_contracts`, `vx_monthly_wide`, `vx_roll_returns`, `vx_constant_maturity_returns` |
| [cboe_indices](cboe_indices.md) | VIX family, SKEW, option strategy indices | 39 series to 2026-12-21 | **on hold** (terms); back-calculated parts flagged, VIX closes at 16:15 ET | `load_index`, `load_index_closes` |
| [vol_etps](vol_etps.md) | tradable volatility products | 9 products to 2026-12-21 | limits: XIV, ZIV and the first VXX are missing, so any short-volatility test is flattered | `load_etp` |
| [crypto](crypto.md) | BTC and ETH trend, old coins | Bitstamp and Kraken daily and hourly, 2011-08 to 2026-12; the Binance download of 22 Dec was cancelled (the new Binance archive has its own sheet: [crypto_archive](crypto_archive.md)) | good for BTC and ETH; limits for old coins (thin, holes) | `load_crypto_daily`, `load_crypto_hourly`, `ny_close`, `alpaca_crypto_fees` |
| [muni_cef](muni_cef.md) | municipal closed-end funds in January | 71 funds and MUB, 2000-01 to 2026-12-11 | limits: overlay of missing distributions; dead funds missing | `load_muni_cef`, `muni_cef_issues`, `dead_muni_funds` |
| [store_audit](store_audit.md) | which members and days of the old store can be trusted | S&P 500 and Nasdaq-100 members, 2000 to 2026 | apply it to every stock-level test | `clean_members_on`, `bad_price_ranges`, `wrong_company_series`, `member_coverage` |
| [calendars](calendars.md) | event studies with real release times, month ends, expiries, Treasury auctions, first-release macro values | FOMC 1980, CPI 1949, jobs 1955, auctions 1979-10, NYSE sessions 1928 to 2029 | good from 1998 (dates before 1965 are not event days; S&P, MSCI and most Nasdaq-100 dates follow a rule) | `load_events`, `load_nyse_calendar`, `scheduled_closes`, `load_expiries`, `load_auctions`, `load_first_release` |
| [long_history](long_history.md) | longer index, gold, bond and country histories | Shiller 1871, JST annual 1870-2020 (18 countries), gold monthly 1960 and Frankfurt daily 1968-1998, German share prices 1960, XNDX 1999, computed 10-year Treasury 1962 | limits: most monthly series are averages, not month ends; JST is annual and non-commercial; the 10-year series is computed | `load_shiller_monthly`, `load_gold_daily`, `load_gold_monthly`, `load_jst_annual`, `load_germany_share_price_monthly`, `load_ndx_total_return`, `load_sp500_realestate_index`, `load_ust10_computed` |
| [ust_gsw](ust_gsw.md) | US yield curve (par, zero) and computed 2/5/10/30-year bond returns | 1961-06 to 2026-12-18 | good; fitted curve, returns computed | `load_yield_curve`, `load_bond_returns_computed` |
| [jgb_mof](jgb_mof.md) | Japanese yields and computed bond returns | 1974-09 to 2026-12-23 | good; returns computed | same |
| [boe_curves](boe_curves.md) | gilt and OIS spot curves, computed gilt returns | 1979 (OIS 2009) to 2026-11-30 | good; limits at 30 years | same |
| [bund_curve](bund_curve.md) | German zero curve, computed returns | 1997-08 to 2026-12-23 | good | same |
| [bis_policy_rates](bis_policy_rates.md) | policy rates of 49 areas, differential to USD | 1945 to 2026-12-21 | good; hyperinflation rows | `load_policy_rates`, `load_policy_differential_usd` |
| [worldbank_pinksheet](worldbank_pinksheet.md) | 71 commodity price series | 1960-01 to 2026-11 | limits: monthly averages | `load_commodity_prices_monthly` |
| [cboe_putcall](cboe_putcall.md) | put/call volume and ratio | 1995-09 to 2019-10-04 | limits: ends 2019; Cboe terms, local only | `load_put_call` |
| [sec_insider_trading](sec_insider_trading.md) | Form 4 insider trades, point in time | 2006 to 2026 | limits: filer errors kept, filter; third-party build | `load_sec_table` |
| [sec_nport_holdings](sec_nport_holdings.md) | fund and ETF holdings | 2019-09 to 2026-05 | limits: quarter ends, no SPY, QQQ from 2025-12, few tickers | same |
| [sec_13f](sec_13f.md) | 13F institutional holdings | 2013 to 2026 | limits: stale by 45 days, third-party build | same |
| [us_smid_universe](us_smid_universe.md) | Russell 1000 and 2000, S&P 400 and 600 members by quarter | 2015-12 to 2026-06 | limits: quarter ends, reconstructed before 2019-09, local use | same |
| [alpaca_daily](alpaca_daily.md) | daily bars of 5,620 US names, dead ones included | 2016 to 2026-12 | limits: flagged closes, personal use, no delisting returns | same |
| [ca_listing_dates](../../center/departments/cross_asset/notes/cross_asset-r01_bithumb_dates.md) | days of exchange listing notices, Bithumb and Upbit | 2018 to 2026-12; Bithumb nothing 2021-09 to 2024-05 | limits: dates only, third-party lists, private and non-commercial use | none |
| [ca_football](ca_football.md) | results and kick-off times of European and South American football, public domain | see sheet | limits: leagues in local time, European cups in Central European time; national cups of France, Portugal and Brazil missing before 2024/25; no second source for all | loaded and checked |
| [ma_gmx_accounts](ma_gmx_accounts.md) | what traders on GMX v2 held, change by change, by private account number | 5.59 million changes, 176,102 accounts, 2023-08 to 2026-11 (2025 on read once, used up for choosing accounts by past gain); 1 in 32 accounts left out | limits: sort by block; no gain, leverage or liquidation flag; rows have no second source; nothing by account leaves the store | none; scripts/research/center/masters/gmx_checks.py |
| [ma_pool_house](ma_pool_house.md) | what GMX's pools earned and how large they were, by day and market | 458 days, 62 markets, 2023-10 to 2024-12 | limits: fees hold a pay-out that ended on 21 August 2024; no price of a pool share | `scripts/research/center/masters/r10_exact.py` |
| [ca_hl_accounts](ca_hl_accounts.md) | what every account on Hyperliquid held at midnight, by private account number | 457 days, 2025-09-28 to 2026-12-28 | limits: all in locked months, unread until the head's written order; no licence named, nothing by account leaves the store; gains within a day not seen | none; `scripts/research/center/cross_asset/hl_holdings.py` |
| [cr_hl_state](cr_hl_state.md) | hourly state of every market on Hyperliquid: funding, prices, open interest, cost of a real order | 592 days, 2023-05-20 to 2024-12-31, 166 coins, ended ones included | limits: funding paid every eight hours before 8 June 2023; 301 hours missing August to December 2024; no licence named, nothing published | none; `scripts/research/center/crypto/r03_hl_load.py` |
| [cr_binance_trades](cr_binance_trades.md) | trades against best bid and offer: queue position, cost of resting orders | 126 drawn coin-days, 85 perpetuals, May 2023 to Mar 2024 | good for those coin-days; a sample, best price only, no series | `scripts/research/center/crypto/r06_load.py` |
| [cr_usdc_trades](cr_usdc_trades.md) | perpetuals settled in USDC: trades against true best prices | 20 drawn coin-days, January to March 2024; funding of 2024 unread | limits: shows that best prices cannot be rebuilt from trades (half the spread 0.70 bp too wide); no cost for a rule | `scripts/research/center/crypto/r07_load.py` |
| [alpaca_auctions](alpaca_auctions.md) | official opening and closing auction prices of S&P 1500 and Nasdaq-100 members | 2017-01-03 to 2021-12-31 | limits: personal use, never in git; no second source for the NYSE; six names lack December 2021 | loaded and checked |
| [us_panel](us_panel.md) | **checked panel of the two above: returns, members, delisting returns by reason; the way to read them** | 2016 to 2026-12 | ready, limits in the sheet | same |
| [de_midcaps](de_midcaps.md) | MDAX and SDAX members as of date, daily bars where free | see sheet, bars to 2026-12 | **do not use for any test** while dead names lack prices | same |
| [index_changes_zenodo](index_changes_zenodo.md) | index constituent changes | to early 2023 | usable with limits (owner's ruling, 24 Dec 2026): checked from 2007 only; local use only | none |
| [crypto_archive](crypto_archive.md) | Binance spot and perpetual bars, funding, open interest and ratios, trades by size, depth; expired BTC and ETH quarterly futures. **Complete since 26 Dec 2026** | from 2017-08; trades by size 2021 to 2024, depth 2023 to 2024; dated futures 2020-06 to 2024-12 | limits: one exchange; non-commercial terms; five token swaps split in the tables; 2025 on locked; dated files run past delivery, cut them | `scripts/nl/crypto_base/tables.py` (development tables to 2024) |
| [cr_weekend_twins](cr_weekend_twins.md) | gold and currencies against USDT on Binance spot, by the minute | 2020 to 2024, 593 monthly files, load stopped by choice | nothing of 2025 or later; rand, lira and real are partly street rates | `scripts/research/center/crypto/r11_load.py` |
| [ef_fx_minutes](ef_fx_minutes.md) | USDJPY, EURUSD, GBPUSD by the minute, bid only | 2000 to 2021, 66 yearly files from HistData.com | no origin named; the site states a wrong clock, mended in the loader: New York time with daylight saving, from 2019 on by Europe's dates | `scripts/research/center/events_flow/r11_bars.py` |
| [mo_minutes_ground](mo_minutes_ground.md) | 20 currency pairs, Nikkei, Australia, Euro Stoxx, Nasdaq, Brent, gold in pounds by the minute, bid only | first year 2000 to 2010, to 2021 (Euro Stoxx to January 2019, gold to 2018), 332 yearly files from HistData.com | no origin named; load ended at the second empty answer; half of it closed until the test of `momentum-r12` | `scripts/research/center/momentum/r12_bars.py` |
| [cr_low_bid_trades](cr_low_bid_trades.md) | single trades of Binance perpetuals around 256 drawn crash fills, with the side that was in a hurry | two short windows a fill, 2021 to 2024, 0.3 GB, ended contracts included | 238 of 256 agree with the bars within 0.1%; published trades have a hole on 19 May 2021, 13:15 to 13:40; not for refused orders or queues | `scripts/research/center/crypto/r10_load.py` |
| [cr_funding_minutes](cr_funding_minutes.md) | what a coin perpetual costs and does in the minutes around a large funding payment | one-minute bars and premium index of 13,849 and 11,210 coin-days, 2021 to 2024; best prices of 60 stamps, May 2023 to March 2024 | drawn by the rate paid; private use, never in git | files read by `scripts/research/center/crypto/r09_*.py` |
| [coin_exchanges](coin_exchanges.md) | Daily bars of Coinbase and Upbit, perpetuals and funding of Bybit, volatility index of Deribit | 2021 to 2024; Coinbase and Upbit to 2026-12-24 (read once by `coin_premia`) | limits: Upbit living pairs only; terms of four exchanges not read; Hyperliquid incomplete | none; `scripts/research/coin_premia/` |
| [cr_coinmetrics](cr_coinmetrics.md) | Coin Metrics community: market value, price, supply by day; old states 2021 to 2024; map to Binance perpetuals | to 2024-12-31, 754 assets (632 with market value) | limits: supply flat then steps, most large steps no releases; written afterwards before late 2022; CC BY-NC, nothing published | none; `scripts/research/center/crypto/r04_cm_load.py` |
| [ca_nonstock_perps](ca_nonstock_perps.md) | two-hour bars of the perpetuals on shares, indices, metals and more of Hyperliquid's operator xyz, with number of trades | 154 names, 2025-11-07 to 2026-12-29, one ended name with bars (17 more never traded, as far as holdings show) | limits: all in locked years, unread until the head's written order; one exchange, matches its own fills, no second party; no order book; months of history at most; nothing published | none; `scripts/research/center/cross_asset/r03_bars.py` |
| [sharadar](sharadar.md) | US daily prices with the vanished companies, splits, takeovers, delistings, S&P 500 members (paid, owner's licence) | 1997-12-31 to 2026-12-28 | good for rules held for weeks or months, from 1999; agrees with CRSP's averages at 0.995 to 0.998 a month; endings must be booked by reason | none yet; `scripts/research/sharadar/` |
| [sharadar_sample](sharadar_sample.md) | Sharadar's free part: all US securities with the vanished ones, S&P 500 members since 1998, five years of the 30 Dow Jones companies | list to 1997, S&P 500 changes to 1957, prices from 2021-12-29 | good as far as it goes: prices agree with ours, vanished companies are there; says nothing on prices of small or vanished ones | none; `scripts/research/sharadar/` |
| [coin_delistings](coin_delistings.md) | when Binance announced that a coin leaves spot; end of its perpetual where found | 190 ended pairs, 166 dated, 2022 to 2026 (none before) | limits: mostly day precision, dates from search summaries not read page by page, perpetual end dated in 52 rows only | none; `scripts/research/center/crypto/delisting_notices.csv` |
| [crypto_onchain](crypto_onchain.md) | stablecoin supply (DefiLlama) | none | **blocked**: terms do not clearly allow storing the data | none |
| [macro_vintages](macro_vintages.md) | first-printed unemployment outside the US, as known at the time (Dallas Fed OECD vintages) | quarterly, issues 1962-02 to 1998-11 | limits: ends 1998, many rates not seasonally adjusted | none |
| [eu_funds](eu_funds.md) | real prices of European small-company, market and overnight-money funds in euro | seven funds, 2008-01 to 2021-12-30; later years only through the frozen run of `europe_smallcap_filter` | limits: Yahoo closes, two lines in dollars to the end of 2008, one without distributions before June 2013; read through the test's loader | `tests_europe_smallcap_filter.funds` |
| [us_stocks_delisted](us_stocks_delisted.md) | US daily prices with delisted names (DoltHub) | see sheet, delisted names from 2018 | **doubtful origin**, serious faults; `us_panel` is the better way from 2016 | none |
| [intl_stocks](intl_stocks.md) | large stocks of five non-US indices | see sheet | limits: survivors only | see sheet |
| Databento minute bars ([`docs/DATA.md`](../../../DATA.md#databento-minute-bars)) | one-minute bars and auction prices of Nasdaq-100 stocks and four funds | May 2018 to 22 Dec 2026 | limits: one exchange's volume, licence is internal use | `quantdesk/minute_store.py` |
| Alpaca minute bars ([`docs/DATA.md`](../../../DATA.md#alpaca-minute-bars-free)) | one-minute bars of the US tape: 300 funds, S&P 500 and Nasdaq-100 stocks, and the group `smid` (S&P 400 and 600 members, about 926 million bars) | 2016 to today | limits: personal use, no auction price, never published | `quantdesk/minute_store.py`, `source="alpaca"` |

The rows from `ust_gsw` down were added on 24 December 2026 (`scripts/nl/data/build_archive.py`, loaders in
`loaders_archive.py`; the curve, rate and put/call loaders date rows by observation day). **Not added:** FINRA daily short
sale volume files: finra.org's terms of use (https://www.finra.org/terms-of-use) forbid robots and bulk copying and
"develop or create a database of data using the FINRA Website"; nothing was downloaded.

## Rules that are easy to get wrong

- Daily bars are known at the close. With the repository's lag 1, a signal uses data through t-1 and fills at the close of t.
- VIX and its family close at 16:15 ET; VX settled at 16:15 ET until 2020-10-23 and at 16:00 since.
- Asian and European index closes of day t are known before the US close of day t; US-listed country funds do not have
  the same daily range as their index (correlation of the range position 0.0 to 0.3 for Europe and Asia).
- Published portfolios (french, osap, jkp) are formed at the close they are bought at. Shifting them does not repair that.
- Crypto rows are dated by the UTC day that has ended.
- `load_fred` returns rows dated by the first day a value may be used (observation date plus lag). For the observation date pass
  `as_of_available=False`; do not add another lag on top of the default.
- Metadata (listed, dollar volume, name) are of December 2026 and never a selection criterion for the past.

## Terms, and what holds until the owner decides (rulings of the main session, 22 December 2026)

- **Nothing in `ext/` may be published or committed.** French and AQR forbid redistribution, OSAP is CC BY 4.0, JKP is
  CC BY-NC 4.0, Binance's archive is non-commercial with permission for trading one's own money.
- **Cboe, on hold:** the website terms allow one personal, non-commercial copy, and otherwise forbid storing the material in a
  retrieval system or using it to verify other data without written consent. The files stay as the one local copy, there
  are no further downloads, **no test uses them** and nothing derived from them is published.
- **futures_proxies (pysystemtrade):** the rights to the prices are unclear. Local use in the pre-registered tests only;
  aggregate statistics may be published, series never.
- **stockanalysis.com, on hold:** its terms restrict automated access. No further requests. The muni distributions taken from
  it stay, marked with their source quality.
- **sec.gov** refused our agent without contact details, **bls.gov** refuses bots: nothing was downloaded with our scripts, and no
  contact details are sent.
- **Yahoo** data come through yfinance, whose default session imitates a browser; Yahoo attaches no licence.

`common.fetch` raises an error for new requests to the hosts on hold or refusing.

## Update, 22 December 2026, evening (documentation audit)

The table and rulings above are the state when the programme ended on the morning of 22 December. What changed
since, and where it is recorded:

- **The holds are lifted for local research.** The owner decided in the evening that free data may be kept and used
  in the local store without asking (`docs/research/department-review-2026-12/DECISION.md`, section 8). This covers
  `cboe_vix_futures`, `cboe_indices`, the delisted-stock set and `pst-csv-data`. The two Cboe sets were used once since,
  for the rerun in `docs/research/department-review-2026-12/teams/E2_cboe_rerun/`. Nothing in `ext/` may be published
  or committed; that rule is unchanged, and so is the rule not to work around sites that refuse automated access.
- **`us_stocks_delisted` has a sheet**: [us_stocks_delisted.md](us_stocks_delisted.md). The programme did not use the set
  (origin doubtful, one symbol can hold several companies, splits missing). It covers about 49% of dead small filers
  and over 90% for 2019 to 2024 (`docs/WORKPLAN.md`). Any test that uses it states these faults.
- **No paid data, and no contact address for the SEC** (same section 8). `paid_sources.json` in this folder is the
  survey of vendors read on 22 December; nothing was bought.
- **The 16 sheets linked above and `data.json`** were written by team 1B on the branch `research/next-level` and were left
  out of the pull request that published the programme. They were added here unchanged on 22 December.
- **Sets added by later work, with their own sheets:** `futures_ext` and trend benchmark funds
  (`docs/research/lines/futures_trend_carry/data/`), company fundamentals, corporate actions, filings and the security
  master (`docs/research/lines/smallcap_quality/data/`). [intl_stocks](intl_stocks.md) (580 large stocks of five non-US
  indices, survivors only) in this folder. The closed-end fund sets (`ext/cef_universe`, `ext/cef_daily`: living
  funds only, not to be used for any test) in `docs/research/lines/cef_discounts/data/`.
- **Known error not yet in a sheet:** in `futures_proxies`, SUGAR_WHITE has prices ten times too small on single days
  from 1989 to 1994 (found by the `trend_restart` data check, `docs/research/restart/notes/D1_data_and_counts.md`).

Which test has read which dataset and period, and what is still unread, is kept in one place:
`docs/research/KNOWLEDGE_BASE.md`, section "What data has been read".
