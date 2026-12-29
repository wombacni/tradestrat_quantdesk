# cross_asset-r01 scout 2: a traded coin arrives at a new place (29 Dec 2026)

Status: DONE. Nothing computed. Reading marks: [full] / [abstract] / [excerpt] (WebFetch summary or search snippet) / [memory].
Builds on crypto-r01 S5 (Coinsight raw medians after notices: Upbit -9% 24h, -18% 7d, n=180, from 3 min after notice, not market-adjusted).

## Sources

A1. Ante, Meyer, 2021, "Cross-listings of blockchain-based tokens issued through ICOs", Decisions in Economics and Finance,
  https://d-nb.info/1232794554/34 (doi 10.1007/s10203-021-00323-0). [full]
  - 250 listings, 135 ICO tokens, 22 exchanges, mostly Q4/2017-Q4/2018 (range to Q2/2019). Daily CoinMarketCap closes (aggregate, not one venue).
    Market model against BTC, estimation days -30..-10. Window only to +3. Means only (medians not given), no costs, no funding.
  - All venues, market model: day 0 +6.51% (56% positive), days -3..-1 +4.97% (run-up), day +1 -0.11%, day +2 -1.21% (41% positive),
    days +1..+3 -1.51% (40% positive, t -1.49), days +2..+3 -1.40%.
  - Upbit (n=12): -3..-2 -2.7, -1 -0.7, day0 +6.4, day +1 -3.3 (significant), +2..+3 -1.6. Bithumb (n=15): -3..-2 +7.7, -1 +4.2, day0 +5.5,
    +1 -2.1, +2..+3 -5.4 (87% negative). Coinbase (n=5): -0.2, +1.4, +0.5, +1.6, -2.6. Kraken (n=2): nothing to read. Binance (n=33): day0 +16.3, +2..+3 -6.8.
  - Weak: tiny per-venue samples, 2018 bear-market ICO coins, first listing day is aggregate data, run-up shows the date is often known before.

A2. Ante, 2019, "Market reaction to exchange listings of cryptocurrencies", Blockchain Research Lab WP 3.
  https://www.blockchainresearchlab.org/wp-content/uploads/2019/10/Exploring-Market-Reactions-to-Exchange-Listings-of-Cryptocurrencies-BRL-working-paper3.pdf [full]
  - 327 listings, 180 coins (at least 31 days of history), 22 exchanges, 2017-mid 2019 (65% in 2018). Same method as A1 (overlapping data, not independent of it).
  - All: day0 +5.7%, days -3..-1 +5.0%, days +1..+3 -1.5% (32% positive, t -1.8); means. After day +3 "drift sideways" in raw returns to day +10.
  - Days +1..+3: Upbit -2.4% (n=15, 20% positive), Bithumb -6.1% (n=18), Binance -6.3% (n=45), Coinbase -2.4% (n=7), Kraken +4.9% (n=3).
  - Exchanges with same-day notice (242 events): days +1..+3 +0.2% (34% positive): no drift in that group after day 0.

A3. Benedetti, Nikbakht, 2021, J. of Corporate Finance 66, "Returns and network growth of digital tokens after cross-listings".
  https://repositorio.uandes.cl/items/4c6c06a9-36e4-4dba-a661-5b05edb800a0/full [abstract]. 3,625 tokens, 108 venues, FIRST cross-listing:
  +16% crypto-market-adjusted in the two weeks around the date (before and after together; says nothing about the days after). SSRN version not asked.
  marketvector.com summary page refused (403): that site finished.

B1. The Tie (data vendor), 2026, "What does an exchange listing actually deliver in 2026?",
  https://www.thetie.io/insights/what-does-an-exchange-listing-actually-deliver-in-2026 [excerpt; charts are images, no figures in text].
  - 1,844 listing events, Binance, Coinbase, OKX, Bybit, Kraken, Upbit, Bithumb, Jan 2023-Jun 2026, BTC-adjusted, winsorised 1/99,
    day 0 = aggregate VWAP, D-14..D+42. Exactly our years. Text: run-up before listing, then flat or negative; drift gives back within about two weeks;
    no exchange consistently better; premium has shrunk since 2023; small caps fall more, partly the general small-coin fall of 2023-25 (their words
    in sense); first listings fall most, coins with 3+ earlier listings hold up best.
B2. CoinGecko, "Spot CEX report 2026", https://www.coingecko.com/research/publications/spot-centralized-exchanges-report-2026 [excerpt].
  Share of new listings above listing price after 30 days: Upbit 67% (best of top 12), Binance 50%, OKX 50%; all Upbit ones under by day 300-329.
  Start price and sample not stated in the text. Raw. Against the thesis for 30 days at Upbit.
B3. 4Pillars, 2026, Korean listings 2025 post-mortem, https://research.4pillars.io/en/research/2025-korean-cex-listings-post-mortem [excerpt].
  2025 KRW listings from day-1 close to 11 Mar 2026: Upbit (59) portfolio -69.5%, median -80.9%; Bithumb (144) -69.1%, -82.1%; Binance (92) -71.7%.
  Not market-adjusted (bear market), no fixed horizon. Binance listings fell as much: not a Korean effect.
B4. 4Pillars, 12 Aug 2026, "dying Upbit listing pump", https://research.4pillars.io/ko/data/content/the-dying-upbit-listing-pump [excerpt].
  Upbit KRW listings 2026: median first-day pump 42% before 15 Jun, 10% after (n=14). Coins up >40% on day one: day-7 close median 45% under the
  day-1 HIGH (a high is not a fill). The payer (Korean first-day buyer) got much smaller in mid-2026.
B5. BizWatch 8 Dec 2026 quoting rating platform Appiwa, https://news.bizwatch.co.kr/article/mobile/2026/12/08/0033 [excerpt].
  Past year, Upbit 63 and Bithumb 101 listings: average -15% after 7 days, -33% after 30, -45% after 90. Start price and market adjustment not stated.

P1. Foerster, Karolyi, 1999, J. Finance 54(3), https://ideas.repec.org/a/bla/jfinan/v54y1999i3p981-1013.html [abstract]. ADRs into US: about +19%
  abnormal the year before, +1.2% listing week, about -14% the year after. Months, not days.
P2. Sarkissian, Schill, 2009, RFS 22(1), https://ideas.repec.org/a/oup/rfinst/v22y2009i1p371-412.html [abstract]. 1,676 listings, 25 countries: much of
  the valuation gain is not permanent. Horizon of years; issuers choose when to list after a good run (a selection effect, same danger here).

T1. pianist161, "crypto-exchange-listings" (site newcoinlistings.com), https://github.com/pianist161/crypto-exchange-listings , README [excerpt via WebFetch]. CC BY 4.0.
  Raw medians, not market-adjusted, no costs; export 11 Dec 2026. "announcement" = price at the notice minute (the jump is inside); "start of trading" =
  10 min before the venue opened, coin already traded elsewhere (OUR case); "first trade" = coin new to the market (not our case).
    coin already traded:  Coinbase (74) 24h -0.3%, 7d -8.0%, higher after 7d 34%; OKX (55) -5.0, -13.7, 24%; Gate (87) -5.9, -13.4, 29%;
                          HTX (126) -1.2, -4.8, 35%; BingX (111) -0.3, -3.2, 41%; MEXC (70) -4.1, -12.5, 22%.
    from the notice:      Upbit KRW (107) 24h +9.0%, 7d +2.4%, higher 58%; Upbit BTC/USDT (68) +4, -4.7, 44%; Bithumb (10) -11.9, -7.7, 38%;
                          Binance spot (71) +2, -4.7, 41%.
  Dates reach back to 2017 by the README (the repo's "About" says since Nov 2024): period of each row unclear.
T2. cryptomarkets-cc, "price-after-listing", https://github.com/cryptomarkets-cc/price-after-listing (README.md) [excerpt]. MIT. Raw medians, start
  10 min before the notice on Binance/OKX/Bybit/KuCoin, never the listing venue; no market adjustment; matched by ticker; dead coins not stated.
    Upbit (40, notices Oct-Dec 2026 only as printed): 1h +13.3, 24h +3.7, 7d -5.3, 30d -17.1. Coinbase (152, 2023-Nov 2026): 1h +3.1, 24h +2.5,
    7d -5.4, 30d -15.0, higher after 7d 38%. Bybit (49): 7d -2.7, 30d -11.7. OKX (23): +1.8, -12.7. Binance (41, 2023-2026): 7d -1.1, 30d -23.0.
    Bithumb (9, Dec 2026): 7d +2.8.
    Counted from 5 min AFTER the notice, 7d: Upbit -13.4, Bithumb -13.9, Coinbase -10.1, Bybit -2.3, OKX -1.2 (counts per row not given).
  In a falling altcoin market raw 30-day medians of -12 to -23 say little about the listing itself.
T3. jhonnyisaacc, "listing-pump-study", https://github.com/jhonnyisaacc/listing-pump-study [excerpt]. Code and data shown. 467 events, Nov 2025-Nov 2026.
  Buying at the trading open, 24h median: Upbit KRW -17.7% (n=85), after a 0.6% round trip; Bithumb 1h -5.5% (63); Coinbase 1h +0.6% (90, outliers).
  No short side reported. Survivorship: delisted markets return no candles (author).

F1. dimaquant (pseudonym, practitioner), "A 1.5 sharpe crypto short strategy", https://dimaquant.substack.com/p/a-15-sharpe-crypto-short-strategy
  [excerpt]. Experience, not evidence: no code, no account. Upbit KRW notice + Binance perp: first RED daily close within 3 days, short at 01:00 UTC,
  stop at the pump high (max 25%), cover after 3 days; 15 bp a side plus real funding; dead contracts included; Jan 2020-17 Oct 2026.
  Mean net per trade about +2.8% (median not given). Funding paid by the short about 1.1% per trade, 4x the fees. Without stop: worst -69%.
  By period: 2020-22 about flat, 2023 +2.6%, 2024 +1.7%, since 2025 14.6% a year, Sharpe 1.50 (8% of equity per position). Median listing of 2020-24
  still about +4% a week later (older listings faded less). Controls: same coins random dates -0.1%, other +25% pumps -0.2%. About 120 variants
  tried (his words: 1.50 is the good case). Rule needs the listing boom. Starts from the notice and the red day, not from the first trading day.

## The case against, collected
1. Market-adjusted and after day 0, the academic drift is small and short: days +1..+3 -1.5% mean (2017-19), mostly day +2; raw returns then drift
   sideways to day +10 while Bitcoin rose (A1, A2). Exchanges with same-day notice: +0.2% in days +1..+3 (A2). No study read gives day +4..+30 adjusted.
2. Many listings go on up: CoinGecko Upbit 67% above the listing price at 30 days (B2); 46% of Upbit and 38% of Coinbase above the pre-notice price
   after 7 days (T2). Short squeeze and crowding: news cases only (Espresso, YGG, ICP; unverified snippets); funding cost F1.
3. Leak and run-up: +5% abnormal in days -3..-1 (A1, A2); The Tie: much of the move is before the venue opens. Harmless for an entry at t+1, but it
   means the "jump" is partly elsewhere and earlier, and the coins listed are those that just ran (selection; same in stocks, P1).
4. Selection: exchanges list small young coins that fall anyway; The Tie says small caps' later weakness is partly the small-coin headwind of 2023-25.
   So the comparison must be with like coins (size, age, run-up), not with Bitcoin.
5. Decay and regime: premium shrunk since 2023 (B1); Upbit first-day pump 42% -> 10% from mid-June 2026 (B4); short rule weak before 2025 (F1).
6. Coins new to the market fall far more than cross-listed ones (T1); much of the dramatic Korean figures (B3, B5) mix both and are a bear market.

## How a listing is announced
- Upbit [excerpt, news snippets]: notice usually hours before trading, often the same day; deposits open within about 1.5-3 h of the notice; start time
  can be postponed (thin liquidity). At the open: buys blocked about 5 min, sells more than 10% under the reference close blocked, limit orders only
  for about 2 h. Sources: e.g. https://bitcoinist.com/upbit-nine-token-rollout-shows-why-korean-listings-still-move-altcoins/ (search result, not opened).
  A guaranteed minimum lead time: not found.
- Bithumb: same pattern [memory]; times in free sources are thin and third-party (T3).
- Coinbase [excerpt, search]: roadmap entry can be days to weeks earlier (GRASS: 5 days), then deposits, then auction of at least 10 min, limit-only
  and full phases. help.coinbase.com refused the fetch (403): treat coinbase.com as finished.
- Kraken [excerpt, search]: says it reveals nothing until shortly before launch; also a public roadmap; "available for trading" posts carry a go-live time.
- Event date = first daily bar at the venue: usable and known at its close, IF (a) it is the first market of that coin there (Upbit often lists BTC/USDT
  before KRW; a first KRW bar can be a second event), (b) relistings and ticker reuse are removed, (c) on Coinbase the first bar may be a limit-only or
  auction day, (d) dead markets are covered: delisted Upbit, Bithumb and Coinbase markets return no candles (T3 and search result), which biases the
  list towards survivors (a short then looks worse, not better, but unknown). The first price is an auction print far from the market (web3coverage).

## Free tables of listing dates (looked at pages and robots.txt only, nothing downloaded)
- newcoinlistings.com / pianist161 GitHub: 14 exchanges, delist and warning events, CC BY 4.0; robots allow all except /api/. Coinbase, Bithumb, Kraken
  dates come from today's market lists (so delisted markets are likely missing; Kraken 5 and Bithumb 10 events: useless there). Upbit 773 from notices.
- cryptomarkets-cc GitHub / cryptomarkets.cc: 832 coins, notices of 8 exchanges since 2023, MIT; robots allow pages, not /api/ or /data/*.json.
- web3coverage GitHub / web3coverage.com: Upbit and Bithumb KRW listings, CC BY 4.0, but only a rolling window of about 200 days; robots allow all but /api/.
- None states that dead markets are complete. Terms of the underlying exchanges not read. All are young hobby or vendor sets: need a second source.

## The idea, as it can be written down (not supported well enough to call it found)
- Rule: coin with a Binance USDT perpetual and at least 30 days of trading; first ever KRW market at Upbit (second run: Bithumb; Coinbase apart).
  Short the perpetual at the close (00:00 UTC) of the day AFTER the first trading day; hold 7 days (second figure: 28); long leg an equal-stake basket
  of like perps (age, size, 30-day run-up), not Bitcoin alone; fixed stake per case, fully paid; funding and 10 bp a side charged; no filter on the pump.
- Who pays: Korean private buyers on day one; holders abroad sell to them. He keeps paying while new KRW listings draw first-day money; B4 says he
  paid much less from mid-2026.
- Data: listing date = first KRW daily bar (known at its close); Binance perps and funding (store). Events: Upbit about 60 new KRW coins in 2025 and 58
  by July 2026 (B3, B4); how many had a Binance perp 30 days earlier: not found, likely well under half [guess].
- Size after publication: unknown. Nothing market-adjusted beyond day +3.
- Strongest objection: the fade sits in the first hours and day one, which we skip; what is left is indistinguishable from young small coins falling.

## Not found
Any market-adjusted day +2..+30 result for 2021-2026 with mean and median; anything on Kraken beyond A1/A2 (n=2-3); any study of a second perpetual
market (S8 of crypto-r01 is the nearest); a Korean academic event study (one KCI paper on first-day surges seen in a snippet, not read:
https://journal.kci.go.kr/jksci/archive/articlePdf?artiId=ART003305943); fixed-horizon BTC-adjusted figures of The Tie (charts). Not read: Ante/Meyer
follow-ups, Erasmus theses (PDF not readable). SSRN not asked. marketvector.com and help.coinbase.com refused. No page carried instructions to act on.
