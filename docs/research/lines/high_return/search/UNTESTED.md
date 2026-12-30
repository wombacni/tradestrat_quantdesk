# Untested ground: what the search has not covered (cartographer, 27 Dec 2026)

Nothing was tested and no price was read. Sources: the brief; the tables and "what I learned" parts of every area file
(long entries skimmed, not all read); the `holdings` catalogue (appeared during this work); the trial files of the third coin pass, which has no write-up
yet, and the plan of `intraday_stocks`; the knowledge base by listing and search; `docs/WORKPLAN.md`; the data index and sheets (the main ones,
not all); the store by file names, sizes, column names and row counts. Published evidence marked **[mem]** is from memory
and unchecked. Priors are judgement, not measurement. State of 27 Dec: `intraday_stocks` (IS01 to IS12) was still running.

## 0. Data sets nobody has turned into a signal

| Data | Where (`$QUANTDESK_STORE/`) | State |
|---|---|---|
| Put/call volume and ratio (total, equity, index, VIX), 1995 to Oct 2019 | `ext/cboe_putcall` | no script of search or desk loads it |
| Commodity prices, 71 series, monthly | `ext/worldbank_pinksheet` | never loaded (monthly averages: trap for timing) |
| CFTC positions (legacy, disaggregated, financial), 1986 on | `ext/futures_proxies/clean/cot_*` | used once, for bitcoin (`co18`); never for stocks, bonds, gold, oil, currencies |
| Auction sizes (opening and closing cross), Nasdaq-100, May 2018 on | `ext/databento/crosses.parquet` | crosses used as fills at most; no code reads `open_size`/`close_size` |
| Pre-market and after-hours minute bars, about 2,650 series from 2016 | `ext/alpaca_minutes` | only regular-session signals so far |
| Trade count and VWAP per minute (average trade size) | `ext/alpaca_minutes`, `ext/alpaca_daily` | no signal built on trade size in stocks |
| 8-K items with acceptance time, joined to minute bars (non-earnings) | `ext/sec_fundamentals` + `ext/alpaca_minutes` | 8-K used on daily closes only (`ev`); minute joins only for earnings |
| 275 of the 300 funds' minute bars (country, commodity, sector, leveraged) | `ext/alpaca_minutes` | the `intraday` area cut 25 funds |
| ETF holdings by quarter | `ext/sec_nport_holdings/clean/etf_holdings.parquet` | only mutual-fund flows used (`HO11`); 2019Q3 on: too short (trap) |
| Trades by size and book depth of coins | `ext/crypto_archive/reduced` | **not** untouched: used by the crypto programme (B6, B7, models) |

The 4.8 GB `ext/databento`: one-minute bars and auction prices the owner bought on 23 Dec 2026 (USD 98.07): the 180 stocks
ever in the Nasdaq-100 since May 2018 (Nasdaq venue only), SPY, QQQ, IWM, DIA (Arca), and event-window bars for
`earn_react_intraday`. Internal use; no quotes, no order book. Development before 2022 is only 3.6 years.

## 1. Matrix: data down, strategy families across

Cell: **S** tested by the search (area ids), **K** tested by the desk before (knowledge-base), **L** listed, not screened,
`-` empty. Columns: MOM trend/momentum, REV reversal, CAR carry, V/Q value/quality.

| Data (folder) | MOM | REV | CAR | V/Q |
|---|---|---|---|---|
| Large US stocks daily (`daily`, `daily_wide`, `us_panel`) | S US06,14,24,32; K mom_rot_*, tech_momentum, ath_trend | S US15, ev03, ev59; K resid_reversal, reversal_lowturn | - | S US01-03,10,23; K eq_composite |
| Mid and small stocks daily (`us_panel`, `us_smid_universe`, `alpaca_daily`) | S US05,32; K x_rs_smid_map, x_rs_short_map | S US19, ev16; K short_term_mix | - | S US23,33, US17 |
| Stock minute bars (`alpaca_minutes`, `databento`) | S IS01-03,07,08 (running); IN15; K orb_in_play, band_stocks, night_day | S IN06,07, IS06,09,12; K earn_react_intraday | - | - |
| Fund minute bars | S IN08,09,14,25; K intraday_band | S IN01,16,24,35 | - | - |
| Fund daily (`etf_daily`, 1,454 funds) | S EA03,04,07,25,34,36; K xa_trend, dual_momentum | S IN41-47, EA23; K meanrev_* | S EA15,39,41-43; K x_fx_carry | S EA44,65; L idea_x4_19 |
| Index and long history (`index_daily`, `long_history`, `french`) | S pf_*, LT28,29; K ind_trend | S IN37 | S pf_calm | S US16 |
| Published factors (`aqr`, `jkp`, `osap`) | S ff_f1-f4, DE01 | L LT08, LT09 | - | S ff_f5 |
| Filings: fundamentals, 8-K, calendar (`sec_fundamentals`) | S US07,31,38 | S ev03,14 | - | S US01-42 |
| Insiders (`sec_insider_trading`) | - | S ev02,56 | - | S US08,18; LT33 |
| 13F, N-PORT (`sec_13f`, `sec_nport_holdings`) | S HO03,09 (`HO`: all dropped or unproven) | S HO11 | - | S US09, HO01-12 |
| Index changes, calendars (`calendars`, `index_changes_zenodo`) | S ev15,24,54; LT10,43 | S ev04,23; LT42 | - | - |
| Curves, rates, FX (`ust_gsw`, `jgb_mof`, `boe_curves`, `bund_curve`, `fx_rates`, `bis_policy_rates`) | S EA16 | - | S EA16,39; K x_treasury_curve_carry | - |
| Futures (`futures_proxies`, `futures_ext`) | S ff_t1,t3; K x_futures_trend_check | - | S ff_t2 | K x_futures_premia_check |
| CFTC positions | - | S co18 (bitcoin) | - | - |
| Cboe indices, VIX futures, volatility funds | S VO01,08 | S VO09 | S VO01,02 | - |
| Put/call (`cboe_putcall`) | - | - | - | - |
| Commodity monthly (`worldbank_pinksheet`) | - | - | - | - |
| Closed-end funds (`cef_daily`, `muni_cef`) | S cf11 | S cf01,02,04 | S cf06 | S cf01,03 |
| German and non-US stocks (`de_midcaps`, `intl_stocks`) | L DE01, DE02 (survivors) | L DE05 | - | L DE04 |
| Coins, bars (`crypto`, `crypto_archive`) | S co06,09,12; p3 LT36,37; K crypto_map T, crypto_trend | S co39; K crypto_map | S co01, co32 | - |
| Coins: funding, open interest, trades, depth, futures | K crypto_map B, D | K crypto_map B3 | S co01,31,32 | - |

| Data | EVT events | CAL calendar | FLOW flow, positioning | VOL | PAIR |
|---|---|---|---|---|---|
| Large stocks daily | S ev01,02,05-14,19,55; K earn_reaction, pre_announce | K same_month_stocks | S HO05, ev59 | S US16,39 | K pairs_coint, distance, vecm, range |
| Mid/small daily | S ev16,18,38, DE08; L US20 | S US19 | K x_rs_filter_map (volume as a filter) | S US23 | K pairs_range |
| Stock minute bars | S IS02 (running); K earn_react_intraday | - | S IN13 (signed volume, 50 largest) | S VO07 | - |
| Fund minute bars | S IN17,18,36 | S IN19 | S IN04,09 | S IN38 | S IN12 |
| Fund daily | - | S ev21,36-53, EA17,32 | S EA55 | S EA02,46; K vix overlays | S EA12,21; idea removed etf_basket |
| Index, long | - | S ev25,49, LT02 | - | S pf_vol_size, lt03 | - |
| Filings / insiders | S ev02,09-14,29 (L) | S ev08 | S ev56 | - | - |
| 13F / N-PORT | S HO12 | - | S HO05,09,11 | - | - |
| Calendars, index changes | S ev04,15,24,54 | S ev20,25,35, LT34,35 | S ev17,38,43 | - | - |
| CFTC, put/call, commodity | - | - | **- (except co18)** | **- (put/call)** | - |
| Cboe, volatility funds | - | S VO08 | - | S VO01-11 | S VO03 |
| Closed-end funds | L cf07-09 | S cf04; K muni_cef_january | S cf10,12 | - | S cf03 |
| Coins | S co14; K crypto_map K3; L co26, LT38 | S co02-05,16,36; K K4 | S co08,18; K B1-B7 | S co13, p3 e/f; K O1 | S co11,38; K P1-P3 |

| Data | INTRA intraday | ML learned | GATE risk gates | PORT construction |
|---|---|---|---|---|
| Large stocks daily | - | K learned_weights(_v2), path_shape, trend_factor, chart_patterns; L LT15, LT21 | S US14; K risk_layer, slope_rank | S pf_core_rebuilt, US39 |
| Mid/small | - | K x_rs_short_models | - | S US23 |
| Stock minute bars | S IS01-12 (running), IN05-07 | S IS11 (planned); K x_rs_short_models | - | L IS positions as a book |
| Fund minute bars | S IN01-47; K x_intraday_momentum | S IN03 | S IN02 | - |
| Fund daily | - | L LT16, LT20 | S EA22,24,27, pf_lt05 | S portfolio, EA49 |
| Index, long | - | - | S pf_*, LT32, IN42 | S pf_two_part, draft A/B |
| Curves, rates, macro | - | - | S LT28,32, pf_lt05(_own); L LT31 | - |
| Coins | S co15; K crypto_map S-level | K crypto_models | S co09,17, p3 limiters | S co19 |

**Truly empty:** carry, value and intraday almost everywhere (mostly for lack of data); put/call, CFTC and auction size in
every column; events on minute bars outside earnings; flow and positioning on mid/small stocks at minute or daily level;
stock-level market breadth as a gate (`idea_hb_breadth_dial`, never run).

## 2. Ideas from the empty and listed cells

Exec: **Y** = US stocks or coin spot, he can do it; **P** = US-listed funds (paper; real money doubtful, PRIIPs).
Prior = that it survives costs as something usable. Base rate of the search: about 3 in 100. Development: stocks and funds
to 2021-12-31, coins to 2024-12-31. "Nearest" = closest of the screened ideas.

### A. News with a timestamp, on minute bars (mid and small caps)

| Id | Thesis and who pays | Data | Evidence [mem] | Nearest, difference | Trades | Exec | Prior |
|---|---|---|---|---|---|---|---|
| N01 | A non-earnings 8-K filed in the session, with price and volume reaction in the first 30 minutes, goes on into the close and next 1-3 days; slow readers pay | `ext/sec_fundamentals` (8-K, `accepted_at`), `ext/alpaca_minutes` stock+smid | news drift, stronger in small firms (Chan 2003) | `ev14`: daily, 60 sessions; `IS02`: gap only. Here the minute of the filing | several a day | Y | low |
| N02 | Gap on a filing against gap with no filing: news gaps continue, empty gaps fade; attention buyers pay | same, pre-market bars | Chan 2003; Jiang, Li, Wang 2021 | `IS02` sorts by size and volume, not by whether a filing exists; `ev03` is daily falls | daily | Y | low-medium |
| N03 | After-close earnings: does the after-hours price under- or over-state the next day? Who trades thin after-hours pays | `alpaca_minutes` extended hours, earnings calendar | thin literature (Jiang, Likitapiwat, McInish 2012) | `IS02`, `earn_react_intraday` start at the open or later | clustered, 4 seasons | Y | low |
| N04 | Early reporter's surprise moves same-industry small peers only later the same day | `alpaca_minutes`, `sec_fundamentals` calendar and industry | intra-industry transfer (Foster 1981; Hou 2007) | `ev13`: daily, 10 sessions, +18 bp gross | seasonal, many | Y | low |
| N05 | Second day of a news day: stocks that closed above the day's VWAP and near the high on heavy volume go on 2-5 days (orders not finished) | `alpaca_minutes` smid, 8-K | institutional order splitting (Campbell, Ramadorai, Schwartz 2009) | `IS08` (60-day high, one day), `ev06` (100 largest): here news plus how the day closed, held days | daily | Y | low-medium |
| N06 | Filings after the close or on Friday evening are taken in slowly: drift from the next close | 8-K `accepted_at`, `us_panel` | DellaVigna, Pollet 2009; weakened | `ev18` late reports; no screen splits by filing hour | daily | Y | low |

### B. Who is pressing: trade size, auctions, hours outside the session

| Id | Thesis and who pays | Data | Evidence [mem] | Nearest, difference | Trades | Exec | Prior |
|---|---|---|---|---|---|---|---|
| N07 | Average trade size jumps while price has hardly moved (large buyer working an order); the impatient seller against him pays | `alpaca_daily` (trades, volume), `alpaca_minutes` smid | Lee, Radhakrishna 2000; weak since order splitting | `IN13` signed volume in 50 largest, intraday; here size, small names, 5-20 days | weekly | Y | low |
| N08 | Many small trades with a price jump (retail crowd) is paid back over a week; the crowd pays. Avoid rule | same | Barber, Odean 2008; Boehmer et al. 2021 (method differs) | `US15` and `IS` use volume, not the number of trades | weekly | Y | low (avoid rule: medium-low) |
| N09 | Closing cross far from the last continuous price with a large auction: index and fund orders, reverses by next open or close | `databento/crosses.parquet` + bars, Nasdaq-100 | Bogousslavsky, Muravyev 2023 | `IN06`, `IN07`: minute prices, never the cross or its size | daily | Y (MOC decided by 15:50 cannot use it: enter after) | low |
| N10 | Auction volume share unusually high for several days = institutions entering or leaving; drift weekly | `crosses.parquet`, Nasdaq-100 | weak | nothing screened uses auction size | weekly | Y | low |
| N11 | Signed volume piling up over a week with flat price in mid/small caps | `alpaca_minutes` smid (reduce once) | Chordia, Subrahmanyam 2004 | `IN13`; `x_rs_short_map` had no signed measure; on coins buyer side added "almost nothing" | weekly | Y | low |
| N12 | Price set before the open on real volume against on no volume: the latter is undone in the first hour | `alpaca_minutes` pre-market | Barclay, Hendershott 2003 | `IS02` does not use pre-market volume | daily | Y (morning spreads) | low |

### C. Weekly rules on mid and small caps, where institutions are less present

| Id | Thesis and who pays | Data | Evidence [mem] | Nearest, difference | Trades | Exec | Prior |
|---|---|---|---|---|---|---|---|
| N13 | A week of unusual volume raises attention and the price over the next weeks | `us_panel` S&P 400/600 + Russell 2000, `alpaca_daily` | Gervais, Kaniel, Mingelgrin 2001 | `x_rs_filter_map` used volume as a filter on winners; the plain premium was not run as a book | weekly | Y | low-medium |
| N14 | Large firms' weekly industry return leads small firms of the same industry | `us_panel`, `sec_fundamentals` industry | Hou 2007 (`idea_w4_12` never tested) | `ev13` (earnings peers), coin `K1`; no weekly lead-lag in stocks | weekly | Y | low-medium |
| N15 | Momentum that came in many small steps lasts; holders of jumpy winners pay | `us_panel` | Da, Gurun, Warachka 2014 (LT13) | `US06`, `US14`: residual and risk-managed momentum, not path smoothness; `x_rs_*` "steady" at 1-4 weeks found nothing | monthly, weekly tranches | Y | low |
| N16 | Stocks strong on the same weekday keep that weekday (recurring order flow) | `us_panel` | Keloharju et al. 2016 (LT14) | `same_month_stocks`, `ev` weekdays of the market only | daily | Y (cost high) | low |
| N17 | A cost-aware learner that chooses holdings, not forecasts, keeps what ridge and trees lose to turnover | `us_panel` | Jensen, Kelly, Malamud, Pedersen 2022 (LT15) | `learned_weights`, `x_rs_short_models`: forecasts then costs | weekly | Y | low |
| N18 | Short-term reversal only where the fall came without any filing, in liquid mid caps, limit entry | `us_panel`, 8-K | Da, Liu, Schaumburg 2014 | `ev03` (large falls, 10 sessions), `IS06`; only if a fill model from minute bars is used. Close to re-finding | daily | Y | low |

### D. As much as holding with less fall: new warning inputs

| Id | Thesis and who pays | Data | Evidence [mem] | Nearest, difference | Trades | Exec | Prior |
|---|---|---|---|---|---|---|---|
| N19 | Breadth of 500 to 3,000 stocks: washout in an uptrend (buy), breadth thrust (stay in); forced sellers pay | `us_panel`, `daily_wide` + `meta/sp500_membership.csv` (survivor bias: state it) | Zweig thrust (practitioner); Zaremba et al. 2021 | `IN42` 9 sector funds (candidate), `pf_breadth` industries. Stock-level is an independent check of `IN42` | about 20 signals a year | Y (UCITS index fund) | **medium** (as a check), low as new return |
| N20 | Put/call extremes: hedgers overpay after falls; speculators overreach at tops | `ext/cboe_putcall` 2003-2019 | Pan, Poteshman 2006 (stock level, private data; index ratio weak) | `VO03-05` other gauges; `idea_w2_15` never run. No live feed in the store | weekly | Y | low |
| N21 | Speculators' crowding in equity-index, Treasury, gold, oil, currency futures warns over weeks; late trend followers pay | `futures_proxies/clean/cot_*` + `etf_daily` | de Roon et al. 2000; mixed, often nothing | `co18` bitcoin only | weekly | P, or index UCITS | low |
| N22 | Share of stocks at new lows / above 200 days as second key to the price filter | `us_panel`, `daily_wide` | practitioner | `LT32`, `pf_lt05`: economy and credit keys; breadth of members never | monthly checks | Y | low |
| N23 | The breadth washout and the IN28 fear rule on other markets' indices and in 1928-2000 sector portfolios | `ext/french` industries daily, `index_daily` | - (replication) | `IN42`, `IN28` themselves; not a new idea, the cheapest test of two candidates | - | - | medium that it kills or keeps |

### E. Funds across assets (paper account)

| Id | Thesis and who pays | Data | Evidence [mem] | Nearest, difference | Trades | Exec | Prior |
|---|---|---|---|---|---|---|---|
| N24 | A commodity's move reaches its producers' shares late, or the ratio overshoots and returns (GDX/GLD, XLE/USO, COPX/CPER) | `etf_daily`, `alpaca_minutes` funds | Driesprong et al. 2008; `idea_x4_19` never tested | `EA68` oil then market; desk pairs are stocks | weekly | P | low |
| N25 | Morning moves in credit, dollar, copper, rates lead sector and country funds into the afternoon | `alpaca_minutes` 300 funds | Rapach et al. 2013 (monthly) | `IN12` lead-lag among 25 funds, 30 minutes | daily | P | low |
| N26 | Network or macro momentum across funds | `etf_daily` | Pu et al. 2023 (LT16); Brooks 2017 (LT20) | `EA07`, `EA29` plain relative strength | weekly | P | low |
| N27 | Weak sector funds against strong ones only in the month-end selling window | `etf_daily` sectors | Nathan et al. (LT09) | `loser_eom`, `pf_lt08` stocks and books | monthly (rare) | P | low |

### F. Coins and carrying out

| Id | Thesis and who pays | Data | Evidence [mem] | Nearest, difference | Trades | Exec | Prior |
|---|---|---|---|---|---|---|---|
| N28 | **Run on 27 December 2026 and dropped (catalogue, row `N28`).** Limit orders instead of market orders for signals that are positive before cost (coin model ranks, IN42, IS): the hurried side pays the spread | `alpaca_minutes`, `crypto_archive` 5-minute and trades | adverse selection usually takes it back | `co15`, `mom_fill`: clock time only. **Needs the owner: the crypto plan allows no second inputs on these years; a cost model, not a new signal** | - | Y | low-medium (saving), not a strategy |
| N29 | Holding bands and slower turnover on the three passing coin rankers (7 bp a day gross, books lose) | stored model fits (`nl_results/crypto_models`) | Garleanu, Pedersen 2013 | programme ran fixed books. **Seen data; needs the owner** | daily | Y | low |
| N30 | Token unlocks, delistings, stablecoin supply, implied-volatility sizing | **not in the store** (LT38, co26, co24, co33) | scout | - | - | Y | needs data |

## 3. Proposed search areas, by expected value for this owner

| # | Area | Ideas | Why this place | First step |
|---|---|---|---|---|
| 1 | `breadth_gates` | N19, N22, N23, N20 | the only kind that has survived (loss reduction), fits "return of holding with less fall", cheap on daily data, checks two candidates | N23 then N19 |
| 2 | `news_clock` | N02, N01, N05, N06, N04, N03 | most untouched data, small and mid caps, daily trading, momentum-like; coordinate with `intraday_stocks` | one reduced table: filing time x minute reaction |
| 3 | `pressure` | N07, N08, N11, N13, N12 | his buyer/seller wish, done with trade counts nobody used; priors low | one reduction of smid minutes to daily features, shared with area 2 |
| 4 | `smid_weekly` | N14, N13, N15, N17, N16 | frequent, small caps, all daily data; monthly filings books are used up | N14, N13 |
| 5 | `auctions_positioning` | N09, N10, N21 | two untouched sets; short history (auctions 3.6 years) or slow | N09 gross edge in bp first |
| 6 | `cross_fund` | N24 to N27 | real money cannot buy the funds; many neighbours dropped | only if agents are spare |
| - | execution (N28, N29) | | not a search: a decision for the owner and the lead | ask |

One loose end from `holdings`, not a new search: `HO11 b` (stocks sold by funds with outflows) is the only idea there with unread years
(2022-26); its retest on 13F found nothing and a read is the owner's decision.

## 4a. What the search keeps re-finding (do not propose again)

- **The trend filter on the market**, in any costume, second keys included (`pf_*`, `EA03/22/24`, `LT28/32`, `VO`, coins `co09`, map trend rule): less loss, no more return.
- **The 15:40 / weak-close reversal** (`IN01/23/24/35`, `dip_overlay`): every short index dip rule is the book again.
- **Low volatility or calm names dressed as a signal** (`US01/06/14/32`, `EA46/49`); **technology lean** dressed as R&D or net cash.
- **Calendar dates in funds**: 40+ screened; about as many pass as luck gives.
- **Monthly long-only books from filings, 13F and insiders**: about 50 ideas, one that lowers risk.
- **Single-stock event codes on daily closes** (8-K items, splits, dividends, index changes): nothing after cost.
- **Intraday patterns in funds and the 50 largest stocks**: gross 0 to 5 bp against 2 to 12 bp cost.
- **Long-only momentum in large US stocks** and **pairs** (five failures); **learned models that lose to ridge**.

## 4b. Looks untouched, but is a trap

| Data or idea | Why it cannot carry a test |
|---|---|
| `ext/de_midcaps` prices, `ext/intl_stocks` | survivors only; dead German and foreign names missing |
| `ext/cef_daily`, `ext/muni_cef` | living funds only (542 gone) |
| `ext/us_stocks_delisted` (DoltHub) | unnamed origin, serious faults; released for local research by the owner on 22 December, but no dead names before 2018 |
| Cash mergers from `alpaca_minutes/corporate_actions` | the terms appear for deals that closed: choosing them looks ahead; broken deals absent |
| Dividend payment dates (`ev60`) | `payable_date` is filled only from late 2019 (checked: 5 rows 2016, none 2017-18) |
| ETF holdings (`nport`) | from 2019Q3: two years before the lock |
| Spin-offs (48 in the action feed), token swaps, halvings, elections, shutdowns | too few events |
| `worldbank_pinksheet` | monthly averages: a signal from them contains future days |
| Published portfolios (`french`, `osap`, `jkp`, `aqr`) | gross, lag 0; describe, do not trade. `jkp` non-commercial licence |
| Short interest (`osap` IO_ShortInterest looks huge) | the portfolio is published; the input is not in the store |
| Short-volatility funds | dead products (XIV, TVIX) missing: biased up |
| Thin coins on Kraken lagging Binance; thin coins generally | the old price cannot be filled |
| Coin and US-stock data from the locked years, crypto-linked stocks (miners, MSTR) | history before 2022 too short |
| Yahoo `=F`, futures carry and trend | splices; and about USD 200,000 capital needed |
| `daily/` outside index members | only today's names: survivors |

## 5. Parked earlier (`docs/WORKPLAN.md`, "Open points"; only on the owner's word)

1 momentum with delisted names (done for four records); 2 one drawdown test on the momentum book; 3 the two-part book;
4 **next-open entry of the index reversal** (the internal-bar-strength idea as a shadow book); 5 rebuild of the core book;
6 **the IBS check that mixes timing with feed error** (log fields done); 7 six books or three, stop rules; 8 broker and markets
(not needed now); 9 more sophisticated methods for momentum and technical work (tried in part: learned weights, chart engine,
models); 10 intraday (closed, minute data arrived); 11, 12, 14, 15, 18 data faults and checks (closed); 13 `orb_in_play`
second version (closed, not wanted); 16 Databento licence (closed); 17 `rs_onset`, one locked test of six-month strength
(not started). Also parked: closed-end fund discounts behind two gates; the one read of coins 2025-26 (owner only); chart
engine stage 2 (owner's marks). The knowledge base also holds 92 literature ideas never tested; those relevant here:
`idea_hb_breadth_dial` (N19), `idea_w4_12` (N14), `idea_x4_19` (N24), `idea_w2_15` (N20), `idea_b15` (N15),
`idea_w4_09` short interest (needs data), `idea_w2_16` dealer gamma (needs data).

## Appendix: every idea id of the search (generated from the area files; wording and status are theirs)

Where an area file gives only a prior or no status column, the second field says so; the entry itself holds the verdict.
An id that appears in two files (literature and the area that screened it) is listed once per file.

| Area | Id | What | Data used | Status |
|---|---|---|---|---|
| us_stocks | US23 | Cash profit among calm companies | us_panel, sec filings | candidate for lower risk, not for return (c, small companies) |
| us_stocks | US33 | Cash profit without the heavy investors | us_panel, sec filings | interesting, not proven |
| us_stocks | US39 | Defensive stock books for the calm half | us_panel, sec filings | interesting, not proven |
| us_stocks | US12 | R&D / market value | us_panel, sec filings | interesting, not proven |
| us_stocks | US02 | Cash-based profitability | us_panel, sec filings | interesting; the building block of US23 |
| us_stocks | US31 | R&D that turned into sales | us_panel, sec filings | interesting, not proven |
| us_stocks | US22 | Cash profit, low accruals and R&D in one score | us_panel, sec filings | interesting, not proven |
| us_stocks | US16 | Low volatility alone | us_panel, sec filings | known premium, baseline |
| us_stocks | US01 | Conservative formula | us_panel, sec filings | dropped |
| us_stocks | US32 | Momentum inside calm, cash-profitable companies | us_panel, sec filings | dropped |
| us_stocks | US11 | Low accruals, low asset growth | us_panel, sec filings | dropped |
| us_stocks | US03 | Shareholder yield, falling share count | us_panel, sec filings | dropped |
| us_stocks | US29 | Net cash | us_panel, sec filings | dropped |
| us_stocks | US19 | January rebound of the year's losers | us_panel, sec filings | dropped |
| us_stocks | US05 | Quality, value and momentum | us_panel, sec filings | dropped |
| us_stocks | US06 | Residual momentum | us_panel, sec filings | dropped |
| us_stocks | US14 | Momentum with drawdown control | us_panel, sec filings | dropped |
| us_stocks | US24 | Momentum sized by its own active risk | us_panel, sec filings | dropped |
| us_stocks | US04 | Avoid the worst | us_panel, sec filings | dropped |
| us_stocks | US07 | Fundamental momentum | us_panel, sec filings | dropped |
| us_stocks | US08 | Insider dollars bought / market value | us_panel, sec filings | dropped |
| us_stocks | US09 | 13F breadth | us_panel, sec filings | dropped |
| us_stocks | US10 | Value, cheap with F-score | us_panel, sec filings | dropped |
| us_stocks | US17 | Small and profitable | us_panel, sec filings | dropped |
| us_stocks | US18 | Falling share count and insiders buying | us_panel, sec filings | dropped |
| us_stocks | US26 | Low turnover, smallest fifth | us_panel, sec filings | dropped |
| us_stocks | US27 | Good companies on sale | us_panel, sec filings | dropped |
| us_stocks | US28 | Steady earners | us_panel, sec filings | dropped |
| us_stocks | US30 | Paying down debt | us_panel, sec filings | dropped |
| us_stocks | US36 | Outside money, funded buybacks | us_panel, sec filings | dropped |
| us_stocks | US40 | Management score | us_panel, sec filings | dropped |
| us_stocks | US38 | Sales and margin surprise | us_panel, sec filings | dropped |
| us_stocks | US37 | Earnings quality (three measures) | us_panel, sec filings | dropped |
| us_stocks | US42 | Turn to cash | us_panel, sec filings | dropped |
| us_stocks | US35 | Dividend growth, dividend starts | us_panel, sec filings | dropped |
| us_stocks | US34 | Fallen companies whose business held | us_panel, sec filings | dropped |
| us_stocks | US41 | Growth without investment | us_panel, sec filings | dropped |
| us_stocks | US20 | Short interest as an avoid list | us_panel, sec filings | needs data |
| us_stocks | US13 | Rebound of stocks dropped from an index | us_panel, sec filings | screened/listed |
| us_stocks | US15 | Weekly reversal without news in liquid mid caps | us_panel, sec filings | screened/listed |
| etf_allocation | EA36 | 60% large growth or value by ratio trend, 40% best two of five hedges, weekly | etf_daily, french, futures_proxies | interesting, no longer a candidate |
| etf_allocation | EA34 | Large growth or large value by the trend of their ratio | etf_daily, french, futures_proxies | interesting, faded |
| etf_allocation | EA52 | Inflation-linked or nominal Treasuries by commodity trend | etf_daily, french, futures_proxies | interesting, small |
| etf_allocation | EA21 | EA36 without the style rule, stock share cut by a trend share, 1.5 times | etf_daily, french, futures_proxies | interesting |
| etf_allocation | EA12 | The rotating hedge alone (best two of five by 3 months) | etf_daily, french, futures_proxies | interesting, depends on gold |
| etf_allocation | EA03 | 2x fund above the 200-day average, else bills | etf_daily, french, futures_proxies | interesting, second look passed in part (see below) |
| etf_allocation | EA29 | Best 2 of 6 macro assets by 3 months, weekly | etf_daily, french, futures_proxies | dropped after a second look (0.26 against 0.34 on substitute markets) |
| etf_allocation | EA26 | SPY plus 10% VIXY while the VIX curve is inverted | etf_daily, french, futures_proxies | interesting |
| etf_allocation | EA30 | 55% UPRO, 45% TMF | etf_daily, french, futures_proxies | interesting, dangerous |
| etf_allocation | EA01 | Stocks, Treasuries, gold lifted with 2x funds | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA02 | Volatility-managed index, cap 1.5 | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA04 | Canary rotations DAA, VAA | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA05 | Utilities as a warning light | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA06 | Bond momentum as a stock signal | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA07 | Best 4 of 14 funds, weekly | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA08 | Nights only: gold, silver, miners | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA09 | Country funds faded at 15:40 | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA10 | SVXY with VIXM as the hedge | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA11 | Short trend in credit funds | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA13 | QQQ or SPY in an uptrend, else IEF and GLD | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA14 | One-month industry momentum, funds | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA15 | USO only when the curve pays | etf_daily, french, futures_proxies | dropped as a return source |
| etf_allocation | EA16 | Treasury duration by slope and trend | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA17 | Treasuries August to November | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA19 | Trend share times volatility scaling, 0 to 2 | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA20 | Commodity futures by carry | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA22 | Two keys to leave (trend and volatility) | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA23 | Five-day dips in uptrends, 14 funds | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA24 | Credit as the signal for stocks | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA25 | Country momentum with trend filter | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA27 | Bonds as hedge only while they hedge | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA28 | More exposure after a 20% fall | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA32 | Same calendar month in 20 commodities | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA33 | Defensive industries in a downtrend | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA35 | Foreign stocks while the dollar falls | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA37 | Size first, then style | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA38 | The ratio rule on many twins | etf_daily, french, futures_proxies | dropped |
| etf_allocation | EA39 | High yield or Treasuries by the curve | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA40 | High yield or Treasuries by the stock trend | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA41 | Hedged or unhedged foreign stocks by the interest gap | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA42 | Emerging bonds, local or dollar | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA43 | Oil and gas funds while the front fund leads the 12-month fund | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA44 | Countries by dividend yield | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA45 | US or foreign stocks by the ratio rule | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA46 | Three calmest sectors, weekly | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA47 | Sectors by the same calendar month | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA48 | Risky or calm industries by breadth | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA49 | Calm stocks as the calm half of a two-part book | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA50 | Best 2 of 7 bond funds by 63 days | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA54 | Gold while real yields fall | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA55 | Credit funds after forced selling | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA57 | Currencies by relative strength | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA61 | Growth or value by the direction of yields | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA65 | Sectors by their own dividend yield | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA66 | Small or large stocks by credit spreads | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA67 | Banks or utilities by the direction of yields | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA68 | Stocks after falling oil | etf_daily, french, futures_proxies | dropped (second batch) |
| etf_allocation | EA18 | Trend by many speeds on stocks, bonds, gold with 2x funds, cadence daily, sized by forecas | etf_daily, french, futures_proxies | dropped (second batch) |
| events | ev25 | Newsy-month rule: market or T-bills | us_panel/daily, sec filings, calendars, etf_daily | candidate, modest |
| events | ev20 | Bond calendar: TLT from the 30-year auction to month end | us_panel/daily, sec filings, calendars, etf_daily | candidate, figure optimistic |
| events | ev38 | Small against large companies in the week of the Russell reconstitution | us_panel/daily, sec filings, calendars, etf_daily | screened, interesting |
| events | ev17 | Out of long Treasuries in the week before 30-year auctions | us_panel/daily, sec filings, calendars, etf_daily | screened, interesting (part of ev20) |
| events | ev35 | Switch: TLT from auction to month end, SPY in the rest | us_panel/daily, sec filings, calendars, etf_daily | screened, interesting (uses ev20) |
| events | ev06 | Drift, not reversal, after earnings in the 100 most traded stocks | us_panel/daily, sec filings, calendars, etf_daily | interesting, not proven |
| events | ev15 | Nasdaq-100 December additions, announcement to effective day | us_panel/daily, sec filings, calendars, etf_daily | interesting, not proven |
| events | ev18 | Company late with its report | us_panel/daily, sec filings, calendars, etf_daily | avoid rule at most |
| events | ev16 | Year-end rebound of the year's losers | us_panel/daily, sec filings, calendars, etf_daily | interesting, not proven |
| events | ev08 | Seasonal earnings quarter | us_panel/daily, sec filings, calendars, etf_daily | not proven |
| events | ev05 | Profit, revenue and price surprise agree | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev01 | Deal stocks (merger spread) from prices and 8-K | us_panel/daily, sec filings, calendars, etf_daily | dropped in this form, needs data |
| events | ev02 | Insider clusters | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev03 | Large fall without news | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev04 | Index deletions held a year | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev07 | Announcement premium around the expected day | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev09 | After forward splits | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev10 | Dividend start, raise, cut | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev11 | Expected dividend month | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev12 | Repeat winners on earnings days | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev13 | Industry peers of early reporters | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev14 | Restructuring, new managers, auditor change (8-K) | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev19 | Share count down 5% | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev21 | Month end in credit funds | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev22 | Overnight only in GLD, SLV, EEM | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev23 | 20-session rebound after forced index selling | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev24 | S&P 500 additions, announcement to effective day | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev34 | Newsy months across 48 industries | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev49 | Winter half-year (November to April) | us_panel/daily, sec filings, calendars, etf_daily | interesting, not proven |
| events | ev43 | Quarterly refunding weeks in TLT | us_panel/daily, sec filings, calendars, etf_daily | screened, part of ev17 and ev20 |
| events | ev41 | Commodity funds in their roll window | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev36 | Quarter-end rebalancing, SPY against TLT | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev44 | Oil sector before the driving season | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev51 | Municipal bond reinvestment months | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev52 | Retirement deposits before the tax day | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev45 | Gold before weddings and Christmas | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev46 | Retailers before Thanksgiving | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev48 | Japan's new financial year | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev37 | Days around VIX settlement and option expiry | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev42 | Treasuries on jobs, CPI and Fed days | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev39 | Day before and after holidays | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev40 | Tax-loss rebound in small-company funds | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev47 | Lunar New Year in Asian funds | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev53 | Pay-day savings on the 15th | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev57 | FOMC cycle: hold in even weeks | us_panel/daily, sec filings, calendars, etf_daily | dropped, refuted after its sample |
| events | ev54 | S&P 500 additions: direct against migration from the S&P 400 | us_panel/daily, sec filings, calendars, etf_daily | dropped; avoid rule |
| events | ev55 | Announcement premium of early reporters | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev56 | Opportunistic insiders, routine ones removed | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev58 | High beta on announcement days | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev59 | Month-end forced-sale losers bought back | us_panel/daily, sec filings, calendars, etf_daily | dropped |
| events | ev60 | Market days with large dividend payments | us_panel/daily, sec filings, calendars, etf_daily | needs data |
| events | ev26 | see "Ideas that need data or were not screened" | us_panel/daily, sec filings, calendars, etf_daily | needs data / idea |
| events | ev27 | Odd-lot tender offers: under 100 shares are taken in full | us_panel/daily, sec filings, calendars, etf_daily | screened/listed |
| events | ev28 | Spin-offs held 1 to 3 years | us_panel/daily, sec filings, calendars, etf_daily | screened/listed |
| events | ev29 | Buyback announcements, guidance changes | us_panel/daily, sec filings, calendars, etf_daily | screened/listed |
| events | ev30 | Lock-up expiry, 180 days after listing | us_panel/daily, sec filings, calendars, etf_daily | screened/listed |
| events | ev31 | Activist stakes (13D) | us_panel/daily, sec filings, calendars, etf_daily | screened/listed |
| events | ev32 | SPACs below trust value | us_panel/daily, sec filings, calendars, etf_daily | screened/listed |
| events | ev33 | Announcement-day trades of the S&P 400 and 600 | us_panel/daily, sec filings, calendars, etf_daily | screened/listed |
| intraday | IN42 | Breadth washout in an uptrend: 8 of 9 sector funds under their 10-day mean, hold SPY 3 day | etf_daily, minute bars, Cboe | candidate (small) |
| intraday | IN44 | Week's end after a bad week | etf_daily, minute bars, Cboe | dropped |
| intraday | IN47 | Stocks far behind bonds (month end) | etf_daily, minute bars, Cboe | interesting, not proven |
| intraday | IN41 | Sector laggards; gaps that held or failed; heavy-volume falls; defensive surge | etf_daily, minute bars, Cboe | dropped |
| intraday | IN38 | Noise band (intraday_band) split by the VIX | etf_daily, minute bars, Cboe | dropped |
| intraday | IN39 | IN24 through leveraged funds | etf_daily, minute bars, Cboe | measurement |
| intraday | IN24 | Session after a down session, only while the VIX is over 20 (SPY, QQQ) | etf_daily, minute bars, Cboe | not new: the reversal book |
| intraday | IN24v | The same without a line: exposure VIX/40, at most one | etf_daily, minute bars, Cboe | part of the candidate |
| intraday | IN28 | The same as a layer on a held index fund: twice the fund in those sessions, none after an  | etf_daily, minute bars, Cboe | candidate (use of IN24) |
| intraday | IN26 | Held index, only the part that steps aside in fear | etf_daily, minute bars, Cboe | interesting, not proven |
| intraday | IN24s | The same fear filter on the 15:40 weak-close rule, 18 funds, held a day | etf_daily, minute bars, Cboe | interesting, not proven |
| intraday | IN35 | Fear entry at the close instead of the next open | etf_daily, minute bars, Cboe | interesting, not proven |
| intraday | IN01 | Weak close at 15:40 on 18 other funds | etf_daily, minute bars, Cboe | interesting, not proven |
| intraday | IN14 | Opening gap followed to the close, big index funds | etf_daily, minute bars, Cboe | dropped |
| intraday | IN02 | Index held, out from noon after a break lower | etf_daily, minute bars, Cboe | interesting, not proven |
| intraday | IN34 | Continuation from noon after a two-sided morning | etf_daily, minute bars, Cboe | dropped |
| intraday | IN03 | Learned model for the next session | etf_daily, minute bars, Cboe | dropped |
| intraday | IN23 | Session after any down session, 18 funds | etf_daily, minute bars, Cboe | dropped (became IN24) |
| intraday | IN22 | Night always held, session skipped after an up session or in bad conditions | etf_daily, minute bars, Cboe | dropped |
| intraday | IN04 | Late selling paid back overnight | etf_daily, minute bars, Cboe | dropped |
| intraday | IN05 | Stocks ranked on the session or night part of past return | etf_daily, minute bars, Cboe | dropped |
| intraday | IN06 | End-of-day reversal; night losers recover in the session (stocks) | etf_daily, minute bars, Cboe | dropped |
| intraday | IN08 | Trend day from 11:00; last half hour after big days | etf_daily, minute bars, Cboe | dropped |
| intraday | IN10 | VIX move out of line with the index | etf_daily, minute bars, Cboe | dropped |
| intraday | IN12 | Lead and lag at 30 minutes; same half hour repeats | etf_daily, minute bars, Cboe | dropped |
| intraday | IN13 | Buyers against sellers from signed minute volume | etf_daily, minute bars, Cboe | dropped |
| intraday | IN15 | Quiet range then a break (chart pattern) | etf_daily, minute bars, Cboe | dropped |
| intraday | IN16 | Midday reversion; afternoon after a break lower | etf_daily, minute bars, Cboe | dropped |
| intraday | IN17 | Data mornings; after the Fed; month-end hour | etf_daily, minute bars, Cboe | dropped |
| intraday | IN27 | VIX fund short, session or night | etf_daily, minute bars, Cboe | dropped |
| intraday | IN30 | Weakest stocks, highest betas or weakest funds in fear | etf_daily, minute bars, Cboe | dropped |
| intraday | IN31 | Before and after market holidays | etf_daily, minute bars, Cboe | dropped |
| intraday | IN32 | Holding time and time of day of the fear gain | etf_daily, minute bars, Cboe | measurement |
| intraday | IN36 | Oil fund within the day, Wednesday stocks report | etf_daily, minute bars, Cboe | dropped |
| intraday | IN37 | Fear by the index's own volatility, 15 indices | etf_daily, minute bars, Cboe | measurement |
| intraday | IN07 | Night losers recover in the session | etf_daily, minute bars, Cboe | prior 7 |
| intraday | IN09 | Last half hour after a big day where leveraged funds are large | etf_daily, minute bars, Cboe | prior 9 |
| intraday | IN11 | Hold the night always, the session only in good conditions | etf_daily, minute bars, Cboe | prior 11 |
| intraday | IN18 | After the Fed statement | etf_daily, minute bars, Cboe | prior 18 |
| intraday | IN19 | Month-end hour | etf_daily, minute bars, Cboe | prior 19 |
| intraday | IN20 | The same half hour repeats (Heston, Korajczyk, Sadka) | etf_daily, minute bars, Cboe | prior 20 |
| intraday_stocks | IS01 | Opening-range breakout, stocks in play | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS02 | Large gap on news: goes on or fades | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS06 | Largest losers of the day into the close | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS12 | Sudden drop within five minutes | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS07 | Afternoon goes on in busy stocks | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS03 | First pullback after an opening drive | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS05 | First half hour predicts the last, per stock | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS04 | Yesterday's move, split into night and session | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS08 | The day after a high-volume breakout | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS09 | Lunch-hour return to the day's average price | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS10 | Busy stock that rises while the market falls | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| intraday_stocks | IS11 | Learned model on the state at 10:00 | alpaca_minutes (stocks) | being run (27 Dec), no write-up |
| crypto_other | co09 | Loss limiter: exposure falls with the rule's own loss from its 365-day high | crypto, crypto_archive | candidate, as risk reduction only |
| crypto_other | co01 | Cash and carry: spot long, perpetual short, always on | crypto, crypto_archive | screened, blocked by access |
| crypto_other | co17 | Half co09 b, half 28-day trend | crypto, crypto_archive | screened |
| crypto_other | co10 | Coins only while QQQ is above its 50-day mean | crypto, crypto_archive | screened, interesting |
| crypto_other | co05 | Three days after the monthly option expiry | crypto, crypto_archive | screened, interesting |
| crypto_other | co15 | Sell at 23 UTC, buy at 21 UTC when trading anyway | crypto, crypto_archive | screened, small helper |
| crypto_other | co19 | Reset Bitcoin and Ether to half each every month | crypto, crypto_archive | screened, building block |
| crypto_other | co06 | Bitcoin or Ether, the stronger one | crypto, crypto_archive | dropped |
| crypto_other | co08 | Dollar demand: USDT price, US premium | crypto, crypto_archive | dropped |
| crypto_other | co12 | Momentum of US hours or of the other hours | crypto, crypto_archive | dropped |
| crypto_other | co04 | Turn of the month | crypto, crypto_archive | dropped |
| crypto_other | co07 | Bitcoin or the ten most traded others | crypto, crypto_archive | dropped |
| crypto_other | co18 | CFTC positions in CME Bitcoin futures | crypto, crypto_archive | dropped |
| crypto_other | co13 | Volatility rising or falling | crypto, crypto_archive | dropped |
| crypto_other | co03 | Weekend: reversal, or stay out | crypto, crypto_archive | dropped |
| crypto_other | co02 | Hold only certain hours | crypto, crypto_archive | dropped |
| crypto_other | co16 | Day before and after Fed decisions | crypto, crypto_archive | dropped |
| crypto_other | co11 | Bitcoin's weekend as a warning for Nasdaq on Monday | crypto, crypto_archive | dropped |
| crypto_other | co14 | Coins newly listed at Kraken | crypto, crypto_archive | dropped |
| crypto_other | co20 | Buy stable coins below their peg | crypto, crypto_archive | dropped |
| crypto_other | co31 | futures basis as a warning; carry with dated futures | crypto, crypto_archive | co31 dropped, co32 measured only |
| crypto_other | co33 | data scout: implied-volatility sizing, sentiment, chain activity | crypto, crypto_archive | needs data |
| crypto_other | co36 | weekend after a rising week; quarterly expiry; dominance turns; shocks | crypto, crypto_archive | co36 a interesting, the rest dropped |
| crypto_other | co21 | not screened | crypto, crypto_archive | idea / needs data |
| crypto_other | co32 | Carry with dated futures, only when the locked rate beats T-bills | crypto, crypto_archive | screened/listed |
| crypto_other | co24 | Stablecoin supply growth | crypto, crypto_archive | screened/listed |
| crypto_other | co34 | Fear and greed extremes | crypto, crypto_archive | screened/listed |
| crypto_other | co35 | Chain activity against price | crypto, crypto_archive | screened/listed |
| crypto_other | co22 | Selling or buying Bitcoin volatility by its premium | crypto, crypto_archive | screened/listed |
| crypto_other | co23 | Carry with CME micro futures instead of perpetuals | crypto, crypto_archive | screened/listed |
| crypto_other | co25 | Flows of the Bitcoin funds | crypto, crypto_archive | screened/listed |
| crypto_other | co26 | Buying before or after announced delistings | crypto, crypto_archive | screened/listed |
| crypto_other | co27 | Breadth and market-wide states as timing | crypto, crypto_archive | screened/listed |
| crypto_other | co28 | Halving cycle, distance from the four-year mean | crypto, crypto_archive | screened/listed |
| crypto_other | co29 | Month of the year, day of the week | crypto, crypto_archive | screened/listed |
| crypto_other | co30 | Idle cash of co09 b in carry | crypto, crypto_archive | screened/listed |
| crypto_other | co37 | days around quarterly expiry | crypto, crypto_archive | screened/listed |
| crypto_other | co38 | 20 large coins or Bitcoin, by whichever is ahead of its 10- or 20-day mean | crypto, crypto_archive | screened/listed |
| crypto_other | co39 | 48 hours after a jump of 1.5 usual days | crypto, crypto_archive | screened/listed |
| de_stocks | DE08 | January: hold the MDAX fund instead of the DAX fund | index_daily, jkp, french, de_midcaps | candidate, small |
| de_stocks | DE11 | MDAX fund behind the two market gates | index_daily, jkp, french, de_midcaps | interesting: insurance, not return |
| de_stocks | DE10 | DAX or MDAX, whichever was stronger over 12 months | index_daily, jkp, french, de_midcaps | interesting, not proven |
| de_stocks | DE01 | Momentum in MDAX and SDAX, plain or behind a gate | index_daily, jkp, french, de_midcaps | needs data, first in line |
| de_stocks | DE05 | Run-up before the yearly dividend | index_daily, jkp, french, de_midcaps | needs data |
| de_stocks | DE04 | Low volatility, with cash profit | index_daily, jkp, french, de_midcaps | needs data |
| de_stocks | DE06 | Index changes of MDAX and SDAX | index_daily, jkp, french, de_midcaps | needs data |
| de_stocks | DE03 | Drift after results | index_daily, jkp, french, de_midcaps | needs data |
| de_stocks | DE02 | 52-week high | index_daily, jkp, french, de_midcaps | needs data, low prior |
| de_stocks | DE07 | Directors' dealings | index_daily, jkp, french, de_midcaps | needs data, low prior |
| de_stocks | DE09 | Dividend season in the DAX | index_daily, jkp, french, de_midcaps | dropped |
| de_stocks | DE12 | Mid caps follow large caps a day later | index_daily, jkp, french, de_midcaps | dropped by reasoning |
| de_stocks | US | -58 (t -1.1), 1982-2004 | us_panel, sec filings | screened/listed |
| closed_end_funds | cf01 | Widest discount within class | cef_daily | candidate, cannot be confirmed on this data |
| closed_end_funds | cf11 | NAV momentum within class | cef_daily | interesting, faded |
| closed_end_funds | cf05 | Premium funds as an avoid list | cef_daily | interesting (avoid rule) |
| closed_end_funds | cf12 | New funds as an avoid list | cef_daily | interesting (avoid rule) |
| closed_end_funds | cf04 | December tax selling, non-municipal | cef_daily | interesting, not proven |
| closed_end_funds | cf02 | Short reversal of the discount | cef_daily | dropped |
| closed_end_funds | cf03 | Cheapest among a sponsor's sibling funds | cef_daily | dropped |
| closed_end_funds | cf06 | Distribution cuts and raises | cef_daily | dropped |
| closed_end_funds | cf10 | Buy the whole group when discounts are wide | cef_daily | dropped |
| closed_end_funds | cf07 | Term funds converging to NAV | cef_daily | needs data |
| closed_end_funds | cf08 | Rights offerings | cef_daily | needs data |
| closed_end_funds | cf09 | Activists and tender offers | cef_daily | needs data |
| factors_futures | ff_t4 | Carry and trend in small contracts, 25,000 to 100,000 dollars | french, osap, jkp, aqr, futures | dropped as a book for him |
| factors_futures | ff_t2 | Time-series carry on 52 futures | french, osap, jkp, aqr, futures | interesting, not executable |
| factors_futures | ff_f5 | What is left of anomalies after publication (a measurement) | french, osap, jkp, aqr, futures | done, use it |
| factors_futures | ff_t1 | Trend on 52 futures | french, osap, jkp, aqr, futures | interesting as insurance, not a return source |
| factors_futures | ff_t3 | Trend book as the calm half | french, osap, jkp, aqr, futures | interesting, does not beat the existing half |
| factors_futures | ff_f4a | Volatility-managed factors (Moreira and Muir) | french, osap, jkp, aqr, futures | interesting on paper, not holdable |
| factors_futures | ff_f2 | Factor momentum in 22 countries | french, osap, jkp, aqr, futures | V1, V2 dropped; V3 (1 month) a curiosity |
| factors_futures | ff_f1 | Factor momentum, 13 US themes | french, osap, jkp, aqr, futures | dropped |
| factors_futures | ff_f3a | Factor momentum long-only, on the long legs | french, osap, jkp, aqr, futures | dropped |
| factors_futures | ff_f3b | Factor momentum with factor funds | french, osap, jkp, aqr, futures | dropped |
| factors_futures | ff_f4b | Factor timing by value spread, 5-year reversal, own trend | french, osap, jkp, aqr, futures | dropped |
| factors_futures | US | 1926 (regions 1990) | us_panel, sec filings | screened/listed |
| portfolio | pf_lt05 | Out only if the index is under its 10-month mean and unemployment is above its 12-month me | desk records, french, index, etf_daily | candidate, downgraded by the sceptic (gate for a book; not shown to be |
| portfolio | pf_lt05_own | The same gate with each country's own first-printed unemployment | desk records, french, index, etf_daily | screened: no support outside the US (fifth pass) |
| portfolio | pf_lt03 | Volatility sizing only in the top and bottom fifth of volatility | desk records, french, index, etf_daily | dropped |
| portfolio | pf_lt06 | Sleeve weights that fall with market volatility | desk records, french, index, etf_daily | dropped |
| portfolio | pf_lt08 | Momentum trades 10 or 3 sessions before the month end | desk records, french, index, etf_daily | dropped |
| portfolio | pf_lt04 | A managed-futures fund (WTMF, FMF) as the calm half | desk records, french, index, etf_daily | dropped / too short to judge |
| portfolio | pf_stagger | The market filter decided on four weekly dates, a quarter of the book each | desk records, french, index, etf_daily | screened: use it as the form of the candidate |
| portfolio | pf_calm | A calm half that is not bonds: gold, gold trend, a trend rule on 5 funds, against T-bills | desk records, french, index, etf_daily | screened; no sleeve beats the existing calm half on loss |
| portfolio | pf_turn_filter | Momentum book goes to T-bills only when the index lost over 12 months and over the last mo | desk records, french, index, etf_daily | candidate (risk reduction) |
| portfolio | pf_two_part_filter | Half momentum (with that filter), half calm sleeves | desk records, french, index, etf_daily | candidate (the book to propose) |
| portfolio | pf_long_two_part | The same shape on published data: half winners, half Treasuries | desk records, french, index, etf_daily | screened, supports the line above |
| portfolio | pf_core_rebuilt | Core book rebuilt: momentum once, 15:40 reversal, half each | desk records, french, index, etf_daily | screened |
| portfolio | pf_five_families | Five families, equal money or equal risk | desk records, french, index, etf_daily | screened, interesting |
| portfolio | pf_add_tsy_eom | Treasuries at month end as an extra sleeve | desk records, french, index, etf_daily | screened, interesting |
| portfolio | pf_trend_out | Plain filter: out below the 200-day average | desk records, french, index, etf_daily | screened, second choice |
| portfolio | pf_vol_size | Volatility sizing of the whole book | desk records, french, index, etf_daily | dropped |
| portfolio | pf_crash_state | Crash-state scaling, or the index instead of winners | desk records, french, index, etf_daily | dropped |
| portfolio | pf_dd_rule | Half size after a 20% fall, three ways back | desk records, french, index, etf_daily | dropped |
| portfolio | pf_breadth | Out when most industries are weak | desk records, french, index, etf_daily | dropped |
| portfolio | pf_hide | Treasuries or trend sleeve instead of T-bills while out | desk records, french, index, etf_daily | dropped as a separate rule |
| portfolio | US | 10.6%, -55% | us_panel, sec filings | screened/listed |
| volatility | VO03 | SPY 90% plus 10% VIXY while VIX > VIX3M | cboe, vol_etps, etf_daily | interesting, not proven |
| volatility | VO08 | SVXY in the five sessions before the VIX settlement | cboe, vol_etps, etf_daily | interesting, not proven |
| volatility | VO01 | Short volatility (SVXY) while VIX/VIX3M is low | cboe, vol_etps, etf_daily | dropped |
| volatility | VO02 | Small sized SVXY sleeve beside SPY | cboe, vol_etps, etf_daily | dropped |
| volatility | VO04 | VVIX as a warning | cboe, vol_etps, etf_daily | dropped |
| volatility | VO07 | Volatility sizing of momentum with 5-minute variance | cboe, vol_etps, etf_daily | dropped |
| volatility | VO09 | Short volatility after a VIX jump | cboe, vol_etps, etf_daily | dropped |
| volatility | VO06 | Variance risk premium as a size | cboe, vol_etps, etf_daily | dropped |
| volatility | VO10 | Bond volatility (VXTLT) as a warning | cboe, vol_etps, etf_daily | dropped |
| volatility | VO11 | Implied correlation as a warning | cboe, vol_etps, etf_daily | dropped |
| volatility | VO05 | SKEW as a warning | cboe, vol_etps, etf_daily | dropped |
| literature | LT01 | Announcement premium only early in the earnings season | published work; store as screened | prior medium-high |
| literature | LT02 | Market days with large dividend payments | published work; store as screened | prior medium |
| literature | LT03 | Volatility targeting only in extreme volatility states | published work; store as screened | prior medium (risk) |
| literature | LT04 | Managed-futures funds as a ready-made crisis sleeve | published work; store as screened | prior medium (risk) |
| literature | LT05 | Trend filter that acts only when unemployment also turns | published work; store as screened | prior medium (risk) |
| literature | LT06 | Factor weights that fall with market volatility | published work; store as screened | prior medium |
| literature | LT07 | Coin trend as an ensemble of breakouts over the 20 largest coins | published work; store as screened | prior medium |
| literature | LT08 | Momentum turnover placed around the month-end selling window | published work; store as screened | prior medium-low |
| literature | LT09 | Sector-fund version of the intramonth momentum cycle | published work; store as screened | prior medium-low |
| literature | LT10 | S&P 500 additions split: direct against migration from the S&P 400 | published work; store as screened | prior medium-low |
| literature | LT11 | "Best ideas" from 13F | published work; store as screened | prior medium-low |
| literature | LT12 | Opportunistic insiders, routine ones removed | published work; store as screened | prior medium-low |
| literature | LT13 | Smooth winners against jumpy winners (frog in the pan) | published work; store as screened | prior medium-low |
| literature | LT14 | Same-weekday momentum | published work; store as screened | prior medium-low |
| literature | LT15 | Cost-aware learner that outputs holdings directly | published work; store as screened | prior medium-low |
| literature | LT16 | Network momentum across funds (graph learning) | published work; store as screened | prior medium-low |
| literature | LT17 | Crypto trend factor learned from many indicators (CTREND) | published work; store as screened | prior medium-low |
| literature | LT18 | Peer momentum from text-based industries | published work; store as screened | prior medium-low |
| literature | LT19 | Changes in 10-K wording ("lazy prices") | published work; store as screened | prior medium-low |
| literature | LT20 | Macro momentum across asset funds | published work; store as screened | prior medium-low |
| literature | LT21 | Daily-input network on the last 60 days, large stocks | published work; store as screened | prior low |
| literature | LT22 | Language-model news score as an avoid list | published work; store as screened | prior low for returns |
| literature | LT23 | FOMC cycle: hold in even weeks | published work; store as screened | prior low |
| literature | LT24 | High beta on announcement days | published work; store as screened | prior low |
| literature | LT25 | Preferred shares on the ex-dividend day | published work; store as screened | prior low |
| literature | LT26 | Coins: price against new addresses | published work; store as screened | prior low |
| literature | LT27 | Buying month-end forced-sale losers back | published work; store as screened | prior low |
| literature | LT28 | The unemployment gate on foreign markets, with US and with own data | published work; store as screened | prior medium for the trend part, low-medium for the key |
| literature | LT29 | One trend rule per country, twenty small decisions | published work; store as screened | prior medium (risk) |
| literature | LT30 | Average the surviving gates instead of choosing one | published work; store as screened | prior medium (risk) |
| literature | LT36 | Coin breakouts with a trailing exit against the programme's sign rule | published work; store as screened | prior medium (risk) |
| literature | LT37 | Two-week coin momentum: leave out the losers | published work; store as screened | prior medium-low |
| literature | LT31 | Labour key from unemployment and vacancies | published work; store as screened | prior medium-low |
| literature | LT41 | German squeeze-outs: cash offer plus the claim to a later top-up | published work; store as screened | prior effect medium-high, capture low-medium |
| literature | LT39 | Europe's winners as the momentum half, behind the filter | published work; store as screened | prior medium-low |
| literature | LT32 | Credit level or yield curve as the second key | published work; store as screened | prior medium-low |
| literature | LT33 | Insiders in aggregate as the signal to come back | published work; store as screened | prior medium-low |
| literature | LT40 | Smooth winners outside the US | published work; store as screened | prior medium-low |
| literature | LT34 | Three days from every long Treasury auction | published work; store as screened | prior low-medium, decides ev20 |
| literature | LT35 | The afternoon after a Treasury auction | published work; store as screened | prior low-medium |
| literature | LT43 | German index changes, predicted before the announcement | published work; store as screened | prior low-medium |
| literature | LT42 | Index deletions held for years, against small value | published work; store as screened | prior low-medium |
| literature | LT38 | Coins before large token unlocks: do not hold | published work; store as screened | prior low-medium |
| literature | LT44 | Aggregate short interest as a warning | published work; store as screened | prior low-medium |
| literature | LT45 | Check the desk's filter against live trend funds | published work; store as screened | prior measurement |
| literature_screens | LT32 | Credit level or yield curve as second key | published work; store as screened | dropped |
| literature_screens | LT28 | US unemployment key on 27 foreign indices | published work; store as screened | dropped |
| literature_screens | LT33 | Insiders in aggregate as the way back in | published work; store as screened | dropped (too few falls to judge) |
| literature_screens | LT35 | Afternoon after a Treasury auction | published work; store as screened | dropped |
| literature_screens | LT42 | Index deletions held for years | published work; store as screened | dropped |
| literature_screens | LT43 | German index changes predicted | published work; store as screened | needs data |
| literature_screens | LT45 | Desk's filter against live trend funds | published work; store as screened | measured |
| literature_screens | US | 11.0% (2x cost 10.9%) | us_panel, sec filings | screened/listed |
| holdings | HO11 | Stocks sold by funds with outflows | sec_13f, nport, osap, us_panel | interesting, not proven |
| holdings | HO01 | Best ideas of concentrated managers | sec_13f, nport, osap, us_panel | interesting, not proven |
| holdings | HO08 | New positions opened at 2% of the book | sec_13f, nport, osap, us_panel | interesting, weak |
| holdings | HO03 | Managers with a good record | sec_13f, nport, osap, us_panel | dropped |
| holdings | HO02 | Patient, concentrated managers agree | sec_13f, nport, osap, us_panel | dropped |
| holdings | HO09 | Horizon of the owners | sec_13f, nport, osap, us_panel | dropped |
| holdings | HO07 | Ownership beyond what size explains | sec_13f, nport, osap, us_panel | dropped |
| holdings | HO05 | Crowding | sec_13f, nport, osap, us_panel | dropped |
| holdings | HO06 | Persistent selling and buying | sec_13f, nport, osap, us_panel | dropped |
| holdings | HO04 | Breadth of ownership, new forms | sec_13f, nport, osap, us_panel | dropped |
| holdings | HO10 | Large owner with conviction | sec_13f, nport, osap, us_panel | dropped |
| holdings | HO12 | Copying large new positions the day after filing | sec_13f, nport, osap, us_panel | dropped |
| crypto_other (third pass) | co31 | futures basis as a warning state | crypto, crypto_archive | screened, no write-up (p3_*.csv) |
| crypto_other (third pass) | co32 | carry with dated futures | crypto, crypto_archive | screened, no write-up (p3_*.csv) |
| crypto_other (third pass) | co36 | week into the weekend | crypto, crypto_archive | screened, no write-up (p3_*.csv) |
| crypto_other (third pass) | co37 | quarterly expiry | crypto, crypto_archive | dropped by arithmetic |
| crypto_other (third pass) | co38 | turns in Bitcoin dominance | crypto, crypto_archive | screened, no write-up (p3_*.csv) |
| crypto_other (third pass) | co39 | after a shock | crypto, crypto_archive | screened, no write-up (p3_*.csv) |
| crypto_other (third pass) | LT36 | coin breakouts with a trailing exit | published work; store as screened | screened, no write-up (p3_*.csv) |
| crypto_other (third pass) | LT37 | two-week coin momentum without losers | published work; store as screened | screened, no write-up (p3_*.csv) |
