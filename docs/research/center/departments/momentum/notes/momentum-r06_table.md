# momentum-r06: everything looked at

30 December 2026. Joined from the three scouts' tables, which hold payer, source with link, years, who computed and nearest entry here: [coins](momentum-r06_coins.md) (C), [other markets](momentum-r06_markets.md) (M), [judges](momentum-r06_replications.md) (J). L is the lead's own row.

**100 rows: 84 candidates, 11 judges or collective rows that name no rule, 5 seen twice. None meets all five conditions.**

**How far to trust it.** Two thirds of the rows rest on an abstract or a search summary, marked in the scouts' tables. That is enough to drop an idea for want of later years, not to quote its figure. The lead read again at the source only what stands under "Looked at twice".

The conditions: (a) about 1.0 after costs, (b) at least three later years, or somebody else's, (c) a payer, (d) free data, (e) new here.

## Looked at twice

### L1 and M1: the euro falls in Europe's hours and rises in America's

*Rule:* short euro against dollar from 3:00 to 11:00 New York time, long from 11:00 to 16:00, every weekday. *Payer:* companies and funds that buy foreign money in their own working hours and at the fixes; dealers charge them for it.
The only candidate whose whole life can be followed, from its fixing to 2024:

| Years | Who | Ratio after costs | |
|---|---|---|---|
| 1997-2007 | the authors, Breedon and Ranaldo, [SNB paper 2011-4](https://www.snb.ch/en/publications/research/working-papers/2011/working_paper_2011_04) (lead: result section) | 1.3 (short leg), 0.9 (long leg), quotes of the dealers' platform | rule fixed here |
| 2010-2014 | [a rebuild on QuantConnect](https://www.quantconnect.com/terminal/cache/embedded_backtest_1948bed1c108bf7be834ed86600ba0a6.html) (page read) | 0.96, 8.9% a year, largest loss 8.9% | cost of 0.7 pip was chosen to meet a published figure; at 1 pip its author notes a loss |
| 2005-March 2024 | [QuantRocket's notebooks](https://www.quantrocket.com/codeload/fx-bizday/fx_bizday/Part4-Moonshot-Backtest.ipynb.html) (code and charts read; sells software) | **0.61, 5.1% a year, largest loss 15.2%**, swing 7.0% | 0.3 bp a side: commission 0.2, half spread 0.1 |
| **2017-March 2024** | same, read off its chart by the lead | **about 0.2: 1.3% a year** (from 2020: 2.1%) | before costs about 4.0% a year, against 9.7% from 2005 to 2016 (costs 2.7% a year by the same chart) |

- The sister study of the currency fixes (Krohn, Mueller, Whelan, [Bank of Canada 2021-48](https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-48.pdf), lead: results, costs, tables I to III and IX) agrees. Euro around the European fixes 1999 to 2019: 2.01 without costs, 1.03 at half the quoted spread, 0.05 at the full one. The dollar basket's two European legs made 8.8% a year before costs over all years and 5.3% in 2014 to 2019; the authors put it under 5% for the last two.
- The chart reading was checked on its end point: 2.58 times the money against 2.57 in the source's table. Single years are good to about one point.
- **Falls on (a).** Our costs (about 0.3 to 0.4 bp a side) are not the reason; the gain before costs shrank. Free unread years exist (euro against USDT at Binance, one-minute bars from January 2020, about 110 MB; only the listing was seen). Chance to see it there: 48 in 100 at the ratio of 2005 to 2024, 13 at that of 2017 to 2024. With the source's own years taken out, 26 and 9.

### M10: short natural gas around the weekly storage report

*Rule:* sell 90 minutes before the report (Thursday 10:30), buy back 30 minutes after it. Prokopczuk, Wese Simen and Wichmann, Energy Journal 2021: 12% a year, 1.76 after costs (search summary of the society's page; the paper's open copies lie on sites that refused us; its years are not known to us).
- **Falls on (b) and (c):** nobody has looked at later years, the authors write that the effect has shrunk and may be arbitraged away, and nobody can say who pays.
- It is the one near miss that our store can decide: minute bars of the fund UNG, 45 to 52 Thursdays a year at the entry, 2016 to 2026. But one cent of UNG is 4 to 15 bp, against 23 bp a case at the source.

| Size against the source | Round trip 5 bp | 10 bp | 14 bp |
|---|---|---|---|
| full: % a year, chance to see it | 9.4, 100 | 6.8, 95 | 4.7, 74 |
| half | 3.4, 50 | 0.8, 10 | -1.3, 1 |

  At the size of the source a look would settle it, at half the size nothing is left to earn. The source itself says it is smaller now.

### C35: depositing in Hyperliquid's own vault (HLP)

Meets (a) for some stretches (1.65 for early 2025, above 4 for 2024, [Onchain Times](https://www.onchaintimes.com/analyzing-hlp-jlp-returns/), March 2025, weekly) and has a payer: traders with too much leverage.
- **Falls on (b):** there is no rule. The operator trades as he likes and may change it.
- Two episodes, October 2025 and January 2026, made 41% of all profit since May 2023 ([CoinGecko](https://www.coingecko.com/learn/hyperliquid-hlp-vault-analysis), June 2026); deposits fell from 604 to 269 million dollars in nine months.
- The whole stake hangs on one venue, a risk no ratio shows. The desk closed Hyperliquid's vault pages after a ban for programs (`masters-r02`). An account there would be the owner's matter.

## All rows

### Coins

| No | What | Ratio before -> after costs | Data | Falls on |
|---|---|---|---|---|
| C1 | Short-horizon reversal: bet against the last 15-minute candle (Binance pairs) | gross about 1.3 bp a trade -> negative at their 5 bp round trip | minute bars, store | falls (a): gross a quarter of cost |
| C2 | Cross-sectional book on about 110 Binance perpetuals: trend + carry + order flow + low volatility, 2/15 of gap traded a day | dev 1.54; test 1.07 (90% -0.14 to 2.26), measured costs and funding; deflated 0.43 over 147 trials | store | closed ground (weekly cross-section of standard signals) |
| C3 | Daily PCA-residual reversion on liquid coins; hourly reversion on illiquid coins; 210 cointegration pairs | daily -0.06 gross, -0.58 net at 5 bp (SEARCH SUMMARY, not read); hourly dies at 50-100 bp spreads (stale prices); pairs lose out of sample | store | falls (a): no gross edge |
| C4 | Stablecoin-flow overlay on crypto premia | 1.18 in window, then noise when data extended (t 0.48, overfit probability 0.11->0.51) | DefiLlama | falls (b): collapsed |
| C5 | DVOL above trailing realised volatility: sell BTC volatility | premium about zero since 2024 (author) | store | closed ground (selling volatility) |
| C6 | Long-short coins on lagged returns of OTHER coins (adaptive LASSO / PCA, Binance) | no Sharpe in what was read | store | falls (b): no years after 2021 shown; a daily 2% claim points to same-close fills or untradable coins (my inference) |
| C7 | Factors after 2020: 2-week momentum, size, price-to-new-address value, carry, cross-exchange gap | weekly long-short, GROSS: momentum +2.1% (t 3.7), size -0.9%, value -2.3% (t -2.3); carry Sharpe 6.45, 4.06 from 2024, negative 2025; no costs | CoinGecko; new addresses | momentum/size/carry closed ground; value: see row 8 |
| C8 | Buy coins with low price-to-new-address ratio, short high (on-chain user growth as value), weekly | no Sharpe given, gross, equal weight over thousands of coins incl. untradable | address counts: Coin Metrics community (terms not checked) | falls (a)/(b): no net figure, no 2022+ split, no large-coin version seen. New to us; near miss on knowledge, not on evidence |
| C9 | Cross-exchange price gap long-short | 4.1% a week gross "implementable pairs", no Sharpe | many venues | falls (d)/(a): transfer and venue risk not costed |
| C10 | TVL-sorted coin portfolios | explained by standard factors | DefiLlama | falls (a): nothing there |
| C11 | ETH/USDT exchange net inflows predict ETH/BTC returns 1-6 h | no trading figure, no costs | on-chain flows | closed ground (tokens to exchanges) |
| C12 | Wallet identity on Hyperliquid predicts 1-second moves | R2 only, no net figure | full order book | falls (a),(b): one month, one-second horizon |
| C13 | Reversal as liquidity provision, stronger in low-volume small pairs | no net figure seen; premium sits in small pairs | store | falls (b): no years after 2022; thin coins |
| C14 | Buy BTC at 22:00 UTC, hold 2 h (later 21-23 UTC) | costs not reported | store | falls (c): no payer; tested here |
| C15 | Turn of the 15-minute candle in BTC returns | net-positive claimed for 2021 data | 1-min bars | falls (b) |
| C16 | BTC first half hour (volume time) predicts last half hour | costs unclear | store | falls (b) |
| C17 | Trade around funding settlement | no tradable drift shown by anybody | store | no rule found |
| C18 | Daily option expiry reversal with dealer gamma (Deribit) | no net figure | Deribit trades, store | falls (a),(b) |
| C19 | BTC risk reversal / butterfly of 30-180 day options predicts next-day return | coefficients only | Deribit, store | falls (a): no strategy figure; effect one day |
| C20 | Stablecoin mint -> BTC up | effect minutes, fades after 60 min; no daily predictability | chain data | falls (b) |
| C21 | Short on Binance delisting / monitoring-tag news | none | announcements (times needed) | falls (a),(b): nobody shows a trade after the first minute; squeeze risk |
| C22 | Buy on token buyback announcement / hold buyback coins | mostly negative after the first day | DefiLlama revenue | falls (a),(b): no study, window results negative |
| C23 | Follow spot bitcoin ETF flows next day | next-day correlation 0.09 (seller); options flow: null, 60 weekends | free flow tables | falls (a): flows follow price; (b) too short |
| C24 | Prediction market crypto contracts against option-implied odds | price gaps, no returns | Polymarket/Kalshi | falls (b); access/terms closed by head |
| C25 | Short altcoins bought by treasury companies after the announcement | none | filings (sec.gov closed) | falls (b),(d): one year, no study |
| C26 | Buy stETH / liquid-staking tokens at a discount, redeem | no backtest exists | chain/CEX prices | falls (a): rare episodes, no figure |
| C27 | Contrarian to retail long/short account ratio | no study | store | falls (b): no source |
| C28 | LLM news sentiment trading of coins | none found with post-training-cutoff split in coins | news | falls (b) |
| C29 | Weekend CME gap fill | none; CME trades 24/7 since 29 May 2026 | - | dead: the gap no longer exists |
| C30 | High realised variance predicts low coin returns | regression, no net rule | store | closed ground (market timing) |
| C31 | CEX-DEX arbitrage on Ethereum | USD 234m over 19 searchers, three take about 3/4 | chain | falls (d)/capacity: needs builder ties and low latency |
| C32 | Hedged Uniswap liquidity provision | mixed; v3 providers trailed holding in 2021 | chain | falls (a),(b): no net 2023-26 figure |
| C33 | BTC carry / perpetual basis | 4.06 from 2024, negative 2025 | store | closed ground |
| C34 | Daily long-short of coins on "world order flow" (signed volume in 11 currencies, lagged; made orthogonal to past returns), or machine-learned on it | GROSS: weekly sort 1.68 (t 2.1); daily orthogonalised 1.34; boosted trees 3.63; break-even for long-only ML about 1% per day | CryptoCompare signed volume (key needed: from memory); Binance takers ... | falls (b): no year after mid-2022; also survivor panel. NEAR MISS 2 |
| C35 | Deposit USDC in Hyperliquid's HLP vault: it quotes, takes over liquidations and earns funding | 1.65 (2025 to March), about 4 (2024-25); net to depositor, no fee | Hyperliquid public API, no key | **falls (b)**: a deposit with an operator whose rule is not public and changes; two episodes made 41% of all profit. See "Looked at twice" |
| C36 | Hold GLP / JLP pool tokens, hedge the coins | JLP 2.93 UNHEDGED over a bull window; no hedged live figure; Jupiter closed its own delta-neutral JLP vault (search) | chain | falls (a)/(b): unhedged figure is coin beta; hedged: no figure |
| C37 | Benchmark, not a rule: crypto market-neutral funds | net of fees; no ratio | - | *no candidate:* not a candidate: no rule. Says what is left after costs for professionals |

### Futures, currencies, rates, volatility, funds, shares abroad

| No | What | Ratio before -> after costs | Data | Falls on |
|---|---|---|---|---|
| M1 | Dollar against G9: long dollar into the Tokyo, ECB and London fixes, short after ("W" around the clock) | very high before costs; negative at full quoted spread; 0.12-1.03 at half spread (authors' wording) | intraday FX quotes not in store; 6E etc. minute bars not in store | **falls (a), (b)**; checked at the source by the lead, see "Looked at twice" |
| M2 | Treasury: short the maturity being auctioned before the auction, long after (multi-day, 2y against bill+10y) | 0.84 after bid-ask and repo (t=10 days, 2y); unprofitable for windows under 7 days | store: futures daily | falls (a): under 1.0 already in the old years |
| M3 | Same, within the auction day: short hours before, long after | no Sharpe; 0.7-1.2 bp of yield over the six hours, 0.3-0.9 bp after 2014 | minute bars of Treasury futures not in store | falls (a): a few bp of price on about 70 events a year in notes, against 1-2 bp a side |
| M4 | Sell a G10 currency against USD for one day when its companies have just paid large dividends (top 5% of past year) | 0.68 -> 0.56 after spread; 4.4% -> 3.6% a year, in the market 25% of days | dividend calendar by country not in store; FX daily yes | falls (a): 0.56 |
| M5 | Sell stocks and buy bonds (and the reverse) ahead of pension and target-date rebalancing | not in abstract | store | falls (e): already tested and failed |
| M6 | Short Nikkei (Japan sector) intraday after a US up day, long after a down day, plus Japan's own night return | 1.59 claimed, costs unknown | store has Nikkei futures daily open/close | falls (b) and (a): nothing about costs or later years could be read |
| M7 | Japan 17 sectors open-to-close from the US sectors of the night before (PCA with priors) | 2.47 before costs; blog: 1.20 -> 0.27 between 0.01% and 0.02% one-way slippage | Japanese sector funds, thin | falls (a): dies at about 2 bp a side; (b) none |
| M8 | Overnight-intraday reversal across futures: buy at the open what fell most overnight, sell at the close | gross only; "much weaker" in futures than in US shares | store futures daily | falls (a): gross, full turnover every day, about 10% a year of cost at 1 bp a side |
| M9 | Last 30 minutes follow the day's return, over 60 futures (bonds, commodities, FX, indices) | 0.87-1.73 by asset class, gross | minute bars of futures not in store | falls (b) and (d): gross, no later years, data lack |
| M10 | Natural gas: short from 90 minutes before the weekly EIA storage report to 30 minutes after | 12% a year, 1.76 after costs and funding (SEARCH SUMMARY) | gas futures minutes not in store; UNG and BOIL minute bars 2016-26 ... | **falls (b), (c)**: no later years, its authors see it fade, no payer. See "Looked at twice" |
| M11 | Short ETFs with high creations, long ETFs with redemptions | 1-4% a month before costs, no ratio seen; short leg needed | store US funds daily; shares outstanding by day not in store | falls (b) and (d) |
| M12 | Trade against the rebalancing of ETFs in VIX and commodity futures | 1.78 (VIX strategy) | store | closed ground |
| M13 | S&P futures' drift in the hour around 2-3 am New York | - | - | closed ground |
| M14 | China convertibles: long the 10 most underpriced by a pricing model (or "double low"), daily | model 2.09, double low 0.38, at 0.1% cost | not in store | falls (b): five months |
| M15 | Currencies: long those whose economic fundamentals trended up, short the rest | 0.70 | macro releases with vintages not in store | falls (a): 0.70 |
| M16 | Index futures and currencies: short those with a high futures-cash basis (demand for leverage), long low | no ratio seen | spot-futures basis with rates and dividends not in store | falls (b) and (d) |
| M17 | MSCI index changes, 56 markets: long additions, short deletions from announcement to the day before effect | about 5.4% per trade after lending fees, no other costs, no ratio; long side alone not given | world share prices and change lists not in store | falls (d), (a) not shown, (b) none |
| M18 | Japan: short new-share offerings up to the pricing day | no rule with costs | not in store | falls (b) and (d) |
| M19 | Credit leads shares: trade equity or high-yield funds on the other market's lag | no ratio after costs found | store | falls (a),(b): nothing found |
| M20 | China commodity night session predicts the next day session (at home or abroad) | no figure after costs | China minute bars not in store | falls (b),(d) |
| M21 | Commodity futures: buy what speculators sold hard in the last weeks, sell what they bought (from CFTC reports) | only regression slopes seen; no portfolio ratio, no costs | CFTC and futures daily in store; reports known Friday for Tuesday | falls (a): no size shown anywhere I read |
| M22 | Long emerging-country and Indian momentum index (Nifty200 Momentum 30) against its own index | return/risk 0.80 against 0.57 for the index, gross of costs | not in store | falls (a): 0.8 with market in it |
| M23 | Treasury yields keep drifting for weeks after a surprise rate rise | no ratio | store | falls (b),(a) |
| M24 | Gold: long overnight, short the London/New York day | no net ratio | store: gold futures daily open/close | falls (a),(b): no payer, no net figure |
| M25 | Seasonal commodity futures positions | about 0.2-0.25 | store | falls (a) |
| M26 | Bond mutual funds: buy and sell on their stale daily prices | predictability strong, no ratio seen | NAVs free | falls on tradability: US mutual funds with round-trip blocks, not for a German private investor (from memory) |
| M27 | China: overnight against day under the T+1 rule | no ratio | not in store | falls (b),(d); foreigner cannot trade it |
| M28 | Japan: hold shares with shareholder perks into the record date | - | not in store | falls (b): nothing |
| M29 | Dividend futures below later dividends (Euro Stoxx 50) | no ratio read | dividend futures not in store | falls (b),(d) |
| M30 | Country funds: reversal of premium or discount to holdings | - | NAV history not in store | falls (a) |
| M31 | Pre-release drift in futures before macro numbers | no rule with costs | minute futures not in store | falls (b),(d) |
| M32 | Currency month-end: sell the currency whose share market rose, into the 4pm fix | no ratio; about 12 trades a year | intraday FX not in store | falls (b),(d) |
| M33 | Currencies: momentum of currency factors | - | store FX daily | falls: not read |
| M34 | Chinese A-shares: low-turnover and size factors (CH-3/CH-4) | long-short; long side over its index not read | not in store (baostock unread) | falls (b) and (d) |
| M35 | Commodity futures curve dynamics (calendar positions) | 1.41 and 1.27 out of sample | store | closed ground |
| M36 | Selling variance or VIX carry, trend and carry on futures (several newer versions seen) | - | - | *no candidate:* closed ground |

### Replications, live records, contests

| No | What | Ratio before -> after costs | Data | Falls on |
|---|---|---|---|---|
| J1 | 1,726 bank strategy indices (10 houses, six asset classes; carry, momentum, value, vol), live after launch | mean first-12-month live return 1.0% a year at 10% volatility (ratio about 0.1), GROSS of trading costs; backtest before launch 4.1%. FX -0.1%, rates ... | proprietary | *no candidate:* judge: a new bank index is worth about 0.1; no single rule named |
| J2 | 215 bank "alternative beta" indices, backtest against live | figures withheld | proprietary | *no candidate:* judge of the same direction as J1; no size taken from it |
| J3 | 72 published share strategies after publication | out-of-sample about half of in-sample; newer publications decay more | US shares | *no candidate:* closed ground |
| J4 | M6 contest: monthly long/short weights on 50 US shares + 50 ETFs, 12 months, scored by return/volatility | no costs; only 31% beat the benchmark's ratio (benchmark 0.453); top ratios consistent with luck (bootstrap p 0.93); teams short more often ranked ... | free | falls (b) one year, (a) no costs; no rule to copy |
| J5 | Numerai: hedge fund on crowd machine-learned US/global share signals, market-neutral | seller's one-year figure; multi-year ratio not found | own data, obfuscated | closed ground; also (b): a 17% loss year next to a 25% gain year |
| J6 | Catastrophe bonds, buy and hold via a fund (fixed rule: hold) | net of fund fees | NAVs free (Yahoo); not in store | falls (a) over ten years: the 3-year ratios of 2-4 are the 2023-25 hard market; loss years are hurricanes. Not new to us |
| J7 | FX fix reversal: long USD into the Tokyo / ECB / London fix, short after it, daily | gross ratios up to about 2; at full quoted spread negative; at half spread 0.12 to 1.03 | FX minute bars not in store (free sources exist, terms unchecked); FX ... | same as M1 |
| J8 | Treasury auction day: short before the auction time, long after (intraday V) | no rule return or ratio given | Treasury futures minute data not in store | same as M3 |
| J9 | Smart-beta indices after their ETF lists | CAPM alpha -0.44% a year after listing | - | *no candidate:* judge: rule-based share ETFs add nothing on average after listing |
| J10 | 16 published share and timing strategies + 9 combinations, pre-registered | none passed after costs | free (French library) | *no candidate:* judge: nothing stands |
| J11 | Retail chart scripts, one frozen rule per premise, pre-registered | none supported | - | *no candidate:* closed ground |
| J12 | Kalshi event contracts: buy favourites with resting orders | none taken | exchange terms need the owner | falls (e), (b): known to the desk |
| J13 | Bitcoin: buy 21:00 UTC, sell 23:00 UTC | 33% a year in the seller's sample; no fee-adjusted later ratio | in store | same as C14 |
| J14 | Factor market-neutral fund (value, momentum, quality, low risk; AQR QMNIX) | 10-year ratio about 0.44-0.49; 5-year 1.25-1.3; net of a high fee | - | falls (a) on ten years: the high ratio is one regime (2021-25) |
| J15 | Volatility-managed versions of 103 share strategies | managed beats unmanaged in 53 of 103: a coin toss | - | *no candidate:* judge: falls (a) |
| J16 | 46 published predictors of the equity premium | most fail out of sample; a few hold, sizes not seen | free | *no candidate:* closed ground |
| J17 | Buy S&P 500 additions, sell deletions | announcement-day effect fell from 7.6% (1990s) to under 1% | store | falls (a): gone |
| J18 | CME Group trading challenge and amateur contests: follow past winners | persistence of ranks; no rule disclosed | - | falls: no rule; closed ground |
| J19 | Machine-trader contests (many coded strategies, then live) | ratios of entries spread over 2 units and more in most contests | - | *no candidate:* judge: a single winner says little |
| J20 | Kaggle JPX Tokyo (daily ranking of ~2000 Japanese shares, scored on a daily spread ratio) and G-Research coin 15-minute forecasts | no costs; winners' live results after the window not found | competition data only | falls (b), (a) no costs, (d) no Japanese share data |
| J21 | Coin perpetuals: LASSO forecasts at the quarter hour | gross about 0.5 bp a trade, a tenth of one taker fee | in store | falls (a) |
| J22 | Blank-cheque shares below trust, hold to redemption | 0.6 to 2.3 over one year, different funds | - | falls (e): already here |
| J23 | Odd-lot tender offers | - | - | falls (e), (b) |
| J24 | Gold: hold overnight (PM fix to AM fix), not by day | no net ratio seen | partly | same as M24 |
| J25 | S&P momentum / quality index funds (SPMO, SPHQ) | SPHQ 14.6% vs S&P 12.1% a year (10y); ratios near the market's own | store | closed ground; (a) about the market's ratio |
| J26 | Trade ahead of pension/target-date rebalancing | no ratio read; no later years | store | same as M5 |
### Lead

| No | What | Ratio before -> after costs | Data | Falls on |
|---|---|---|---|---|
| L1 | Euro short in Europe's hours, long in America's (Breedon and Ranaldo) | 2005 to 2024: 0.61 after 0.3 bp a side; about 0.2 from 2017 | free from 2020 (Binance, euro against USDT) | **falls (a)**, see above |

## Sites that refused in this round

research-information.bris.ac.uk, ink.library.smu.edu.sg, medium.com (robots.txt), research-api.cbs.dk, livrepository.liverpool.ac.uk (connection reset), artemis.bm, ucd.ie, ifo.de, sbai.org, research.aalto.fi. No answer: wrap.warwick.ac.uk, eprints.lancs.ac.uk.
