# Futures trend and carry: practitioner evidence

Date: 22 December 2026. Evidence only; nothing was computed. [n] points to the source table. Check any decision figure at the source.

## 1. Retail-scale practice

**Carver's live account** (UK tax years, a futures book of trend, carry and other rules, run by a former professional at a higher volatility target than the benchmarks):

- Year to April 2025: net -16.3%, his worst. A drawdown of about 17% from mid-July to September 2024. SG CTA and AHL were about -18% on his volatility-adjusted basis [2].
- Year to April 2026: net +23.7% [1].
- Since 2015 (as published in 2026): mean 13.8% a year, standard deviation 17.3%, Sharpe 0.80 with a zero risk-free rate. SG CTA 0.54, AHL 0.52. He says all would be lower after deducting T-bills [1].
- Correlation with SG CTA 0.68, with AHL 0.56 [1].
- The two reports I fetched state no expected Sharpe. I did not read his books, so I cannot compare expected with realised. A third-party review quotes 1.27 as the book's backtest figure for trend plus carry [6]. Treat a backtest figure as no forecast.

**Capital.**

- 2016 post, 20% volatility target: USD 50,000 for 6 instruments, 100,000 for 8, 300,000 for 15, 4.25 million for 37 with at least four contracts each. He wants four contracts at full signal; holding one costs about 20% of Sharpe. Contract sizes have shrunk since (micros) [3].
- 2021 post (backtest): 45 instruments, trend and carry, USD 100,000. A daily optimiser that picks whole contracts removes most of the rounding loss. It typically holds about 6 of the 45. At USD 50,000 it stays about 0.2 Sharpe below the fractional ideal [4].
- His futures book says it is most useful from USD 100,000 (excerpt) [5].
- Clenow: advises strongly against diversified futures trend following below USD 1 million, and wants at least 30 to 40 markets [7]. CFDs are his suggested substitute for smaller accounts, with higher costs.

**Framework.** Carver turns each rule into a scaled "forecast", combines forecasts with fixed weights, and sizes by volatility. pysystemtrade is the open implementation, with roll calendars and contract data handled in code [8]. I did not obtain a stated view from him on the stand-alone Sharpe of carry. In 2026 he keeps carry in the system [9].

**Replication literature.** ReSolve and Newfound both find that a simple trend model reproduces much of the SG Trend Index (Newfound: average of 15 variants, 47 contracts, 10% volatility) [10, 11]. Dispersion between managers is large [12]. These firms sell such products. I found nothing from Alpha Architect, or from Top Traders Unplugged on small accounts.

## 2. Experience after going live

**Long droughts (index data, not anecdote).**

- Newedge Trend Index: -0.8% a year from January 2009 to June 2013, against 8.0% a year in the five years before [13].
- SG Trend: longest drawdown March 2015 to April 2021 in USD (-20.7%) [14]. In EUR, to October 2021 (-25.8%) [15]. That is six to seven years under water.
- A fall of 20.4% from May 2024 to May 2025 [16].

**Forums (anecdotes only).**

- Bogleheads: the main complaints are lagging in bull markets and waiting ten years or more. Several posters expect most buyers to quit after a losing run, and to buy after a good one [17].
- A NexusFi thread on trading with GBP 10,000: one poster says the smallest contracts are thin, and to expect to top up the account after whipsaws. He argued from backtests, not live trading [18].
- Carver's EliteTrader journal and the pysystemtrade board show routine operational work: rolls, a position left in the wrong contract, roll-state bugs [19, 20].
- I found no first-hand account of a margin call or of a named person abandoning a system. Reddit and Wilmott returned nothing usable.

## 3. Funds that already do this

| Fund | Fee a year | Published live record | Note |
|---|---|---|---|
| iMGP DBi Managed Futures UCITS ETF, EUR R, LU2951555403 [21] | 0.75% | launched 24 Mar 2025; 1 year +27.17%, since start +35.65%, max drawdown -6.99% (snapshot date not shown) | EUR 252m |
| Same, EUR hedged, Xetra MFEH, LU3359622902 [22] | 0.75% | launched May 2026 | Xetra listing |
| BNP Paribas Easy Managed Futures UCITS ETF (FOLOW) [23] | 0.60% | not obtained | own CTA model |
| iMGP Trends Fund [24] | 0.45% | launched November 2026 | no record yet |
| Man AHL Trend Alternative, IN H EUR, LU0428380124 [25] | 1.66% ongoing, plus 20% performance fee | year to 30 June 2026: +11.47% | DNY class costs 2.68% plus 20%; its return since start was 2.95% a year as of June 2023 |
| AQR Managed Futures UCITS, LU1278923427 [26] | 0.59% ongoing (one institutional class) | GBP, to June 2025: 2.28% a year over 3 years, 5.23% over 5 | classes differ |
| DBMF (US ETF) [27] | 0.85% | 9.20% a year since May 2019; beta -0.20 | USD 5.57bn |
| KMLM (US ETF) [28] | 0.90% | NAV 6.90% a year, December 2020 to November 2026 | trend only, no equities |

No figures for Winton or Simplify CTA. EU retail investors generally cannot buy US ETFs (Team G, not verified at source). Their "low correlation" claims carried no number on the pages seen.

**This is a serious argument against building.** A UCITS ETF at 0.60 to 0.75% gives the trend exposure on Xetra, with no futures permission, no rolls, no minimum of USD 100,000 and limited loss. A home-built book must beat, after its own costs and tax, the **iMGP DBi Managed Futures UCITS ETF** in the overlap period. For longer history use DBMF (same manager, not the same fund) and the SG Trend Index (CAGR 5.59%, volatility 13.26%, Sharpe 0.36, January 2000 to August 2026) [14]. The fund's weaknesses: a short record, a replication of other managers, and no explicit carry sleeve.

## 4. Access from Germany

- **BaFin ruling of 30 September 2022, in force since 1 January 2023.** Firms may not sell exchange-traded futures to retail clients in Germany unless further payment obligations are contractually excluded, or the client confirms hedging before each trade [29].
- **In practice at IBKR** (as described by LYNX, an IBKR introducer): futures are still available after a separate permission. No intraday margin. Initial margin must come from free cash, with no margin loan. Margin above EUR 50,000 is doubled. Losses are limited to funds put up for futures. An opt-in lets all free cash back the positions, which raises what can be lost [30]. IBKR direct and other brokers were not checked.
- **Micro contracts.** CME: MES USD 5 per point, MNQ USD 2, MGC USD 10, crude MCL, FX M6E (EUR 12,500), M6B (GBP 6,250), M6A (AUD 10,000), copper MHG (2,500 lb), grains (500 bushels) [31, 32]. Treasuries: price micros at one tenth for 10-year and ultra bond; 2-year only as a yield contract at USD 10 per basis point [33]. Eurex: Micro-DAX and Micro Euro Stoxx 50 at EUR 1 per point [34]. I found no micro Bund.
- **Margin.** CME maintenance for December 2026: MES USD 2,621, MNQ USD 4,258 [35]. Brokers can ask for more.
- **CFDs.** IBKR adds a retail spread to financing rates and, from May 2026, 1% a year extra on gold and silver CFDs [36]. Commodity and index CFD terms were not found. Spread and counterparty risk apply [7].
- **Tax (not advice, not verified):** the EUR 20,000 loss-offset limit for derivatives was repealed by the Annual Tax Act 2024 [37].
- **Alpaca: no futures.** Alpaca Derivatives is registered as a futures merchant but had not started business; the first planned product is prediction markets [38].

## 5. Costs at retail size

- Carver, all-in: 0.88% of capital in 2025-26 (commissions 0.33%, slippage 0.55%); 0.85% in 2024-25. This relies on his own execution algorithm. At market prices slippage alone would have been 1.34% to 1.53% [1, 2]. His 2021 backtest shows costs of about 0.13 Sharpe [4].
- Commissions per micro contract: IBKR from USD 0.25 plus exchange fees [39]; all-in quotes of USD 0.74 to 1.19 at other brokers [31]; Micro-DAX EUR 0.38 a side [40]. MCL exchange fees rose in October 2026 [31].
- **Not found:** a published table of spreads in ticks for 15 to 25 markets, and separate roll costs. Both must be measured from quotes before any pre-registration.
- Data: IBKR's CME bundle fee is waived above USD 30 of monthly commissions [41]. Norgate history costs USD 270 a year (Team E).
- Minimum account, practitioner range: USD 100,000 as a workable floor with an optimiser (Carver) to USD 1 million (Clenow). One blogger says about EUR or USD 200,000 [42].

## 6. Judgement

**Buy a fund first. Do not build a futures book now.** This is a judgement, not a result.

- A UCITS ETF can fill the diversifier role today. Judge it on correlation on bad equity days and change in book drawdown.
- Building costs capital (USD 100,000 or more for this part alone, unless coverage is thin), contract-level data, roll handling and years of patience. The index has spent up to six or seven years under water.
- The one serious counter-argument is Carver's record above the indices (0.80 against 0.54). It is one expert, at higher volatility, without fees. It should not be assumed for a first-time operator.
- Keep the research line open only as a narrow question: does a carry sleeve, or instrument-level trend plus carry, add something to the fund? Test that in a pre-registration if the owner's capital is above USD 100,000. Otherwise drop the build.

## Sources

"Page" = page fetched, read through the fetch tool's summary (partial for long pages). "Excerpt" = search excerpt only. No source was read in full text by hand.

| n | Source and date | URL | Type | Read |
|---|---|---|---|---|
| 1 | Carver, Annual performance year 12, Apr 2026 | https://qoppac.blogspot.com/2026/04/annual-performance-update-year-12.html | practitioner blog, own account | page |
| 2 | Carver, Annual performance year 11, Apr 2025 | https://qoppac.blogspot.com/2025/04/annual-performance-update-returneth.html | same | page |
| 3 | Carver, Diversification and small account size, Mar 2016 | https://qoppac.blogspot.com/2016/03/diversification-and-small-account-size.html | blog | page, partial |
| 4 | Carver, Mr Greedy (minimum tracking error), Oct 2021 | https://qoppac.blogspot.com/2021/10/mr-greedy-and-tale-of-minimum-tracking.html | blog, backtest | page, partial |
| 5 | Carver, Advanced Futures Trading Strategies, 2023 | https://www.everand.com/book/636527522/Advanced-Futures-Trading-Strategies-30-fully-tested-strategies-for-multiple-trading-styles-and-time-frames | book | excerpt |
| 6 | 8W9aG, literature review of [5] | https://github.com/8W9aG/open-familyoffice/pull/392 | third-party summary | excerpt |
| 7 | Clenow, Following the Trend, Q&A page | https://www.followingthetrend.com/the-trading-system/questions-and-answers/ | author site | page |
| 8 | pysystemtrade data documentation (fork) | https://www.github.com/willsliou/pysystemtrade/blob/master/docs/data.md | code docs | excerpt |
| 9 | Carver, True backtesting, Nov 2026 | https://qoppac.blogspot.com/2026/11/introducing-true-backtesting.html | blog | excerpt |
| 10 | ReSolve, replicating trend following | https://investresolve.com/how-to-replicate-trend-following-managed-futures/ | manager research | excerpt |
| 11 | Newfound, Flirting with Models, CTA posts | https://blog.thinknewfound.com/tag/cta/ | manager blog | excerpt |
| 12 | Kaminski, Top Traders Unplugged | https://www.toptradersunplugged.com/podcast/how-best-to-replicate-managed-futures-returns-ft-katy-kaminski/ | podcast | excerpt |
| 13 | UCC working paper on trend following, Feb 2014 | https://www.ucc.ie/en/media/research/centreforinvestmentresearch/wp/TrendFollowingFeb2014.pdf | working paper | excerpt |
| 14 | Curvo, SG Trend (USD), to Aug 2026 | https://curvo.eu/backtest/en/market-index/sg-trend?currency=usd | index data site | page |
| 15 | Curvo, SG Trend (EUR) | https://curvo.eu/backtest/en/market-index/sg-trend?currency=eur | index data site | excerpt |
| 16 | Cambridge Associates, is trend following broken, 2025 | https://www.cambridgeassociates.com/insight/does-trend-followings-recent-struggle-signal-that-the-strategy-is-structurally-broken/ | consultant note | excerpt |
| 17 | Bogleheads threads, various years | https://www.bogleheads.org/forum/viewtopic.php?t=366309 and ?t=246828 | forum, anecdote | excerpt |
| 18 | NexusFi, trend following with GBP 10k | https://nexusfi.com/showthread.php?t=41041 | forum, anecdote | excerpt |
| 19 | EliteTrader, Fully automated futures trading | https://www.elitetrader.com/et/threads/fully-automated-futures-trading.289589/ | forum journal | excerpt |
| 20 | pysystemtrade discussion 1342 | https://www.github.com/robcarver17/pysystemtrade/discussions/1342 | board, anecdote | excerpt |
| 21 | justETF, LU2951555403, seen Dec 2026 | https://www.justetf.com/en/etf-profile.html?isin=LU2951555403 | fund database | page |
| 22 | iMGP presentation; justETF LU3359622902 | https://www.imgp.com/documents/iMGP_DBi_Managed_Futures_Presentation.pdf | issuer, database | excerpt |
| 23 | ETF Stream, managed futures ETFs in Europe | https://www.etfstream.com/articles/managed-futures-etfs-spring-to-life-in-europe | trade press | excerpt |
| 24 | iMGP press release, Trends Fund, 2026 | https://www.imgp.com/press-release/im-global-partner-broadens-access-to-managed-futures-with-the-launch-of-the-imgp-trends-fund/ | issuer | excerpt |
| 25 | Citywire and Man fund documents, 2023 to Jun 2026 | https://citywire.com/selector/fund/man-ahl-trend-alternative-dny-h-eur-acc/c738981 | database, issuer | excerpt |
| 26 | Morningstar UK, AQR Managed Futures UCITS, 2025 | https://www.morningstar.co.uk/uk/funds/snapshot/snapshot.aspx?id=F00000W78B | database | excerpt |
| 27 | StockAnalysis, DBMF, seen Dec 2026 | https://stockanalysis.com/etf/dbmf/ | database | page |
| 28 | KraneShares, KMLM, as of 30 Nov 2026 | https://kraneshares.com/etf/kmlm/ | issuer | page |
| 29 | BaFin Allgemeinverfügung, 30 Sep 2022 | https://www.bafin.de/SharedDocs/Veroeffentlichungen/DE/Aufsichtsrecht/Verfuegung/vf_20220930_Allgemeinverfuegung_Produktintervention_bezueglich_Futures.html | regulator | page, partial |
| 30 | LYNX, futures for retail clients | https://www.lynxbroker.de/service/produkte-und-regularien/regularien/futureshandel-kleinanleger/ | broker | page |
| 31 | NinjaTrader, TradeStation, TopstepX fee pages | https://ninjatrader.com/pricing/commissions/ | brokers | excerpt |
| 32 | TradeStation, micro futures list | https://www.tradestation.com/learn/futures/micro-futures/ | broker | excerpt |
| 33 | CME, Micro Treasury futures | https://www.cmegroup.com/markets/interest-rates/micro-treasury-futures | exchange | excerpt |
| 34 | Eurex micro factsheet | https://www.eurexchange.com/resource/blob/2615554/026c2cacb3423f07a5ea870d90d56903/data/micro_factsheet_en.pdf | exchange | excerpt |
| 35 | BrokerChooser, micro futures margin, 2026 | https://brokerchooser.com/education/options-and-futures/intraday-vs-overnight-margin-micro-futures | review site | excerpt |
| 36 | LYNX, IBKR CFD financing rates | https://lynxbroker.com/info/ibkr-rates-cfds | broker | excerpt |
| 37 | CMS, repeal of the loss-offset limit, 2024 | https://cms.law/de/deu/legal-updates/Verlustverrechnungsbeschraenkung-bei-Termingeschaeften-Gesetzgeber-schafft-Vorschrift-ab | law firm | excerpt |
| 38 | Alpaca, futures commission merchant registration | https://alpaca.markets/blog/alpaca-registers-as-futures-commission-merchant-with-the-cftc-and-nfa-to-advance-launch-of-prediction-markets/ | broker | excerpt |
| 39 | Guide to IBKR for Europeans, 2026 | https://www.proptraderz.com/interactive-brokers-europe-us-futures-options/ | third party | excerpt |
| 40 | Kagels Trading, futures against CFDs | https://www.kagels-trading.de/futures-vs-cfds/ | trading site | excerpt |
| 41 | IBKR market data pricing | https://investors.interactivebrokers.com/en/pricing/market-data-pricing.php | broker | excerpt |
| 42 | Systematic Individual Investor, Dec 2017 | https://systematicindividualinvestor.com/2017/12/26/trend-following-for-individual-investors-a-manageable-futures-strategy/ | blog | excerpt |
