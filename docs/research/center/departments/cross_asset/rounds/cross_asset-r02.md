# cross_asset-r02

Stage: scouting. Lead: `rc-lead`, 29 December 2026. No row of any new data was loaded, no return of any rule was computed (one slip with old prices, see Conduct).

## What I change after the last feedback

- **Data first, papers second.** Round 1 searched papers on links between funds and found nothing decidable. This round starts from kinds of data; a paper is read only to size the one question on a source that passes.
- **Cards die at the desk.** Six of seven cards of round 1 could have been dropped without a scout. Here a candidate without prices we may use, without its dead names or with fewer than several hundred cases falls in the list below, with its reason.
- **An approval names its sources.** Requests of this round name each site and each file; nothing "or a similar one".
- **robots.txt and terms are a step of their own**, before any other page of a site; one refusal ends the site.
- **An unknown size is called unknown** (`events_flow-r02`): then the card gives the smallest effect that could be seen, no chance to pass.
- **For shorts: how often does it double** (lesson 46). **The way of holding is chosen with the signal** (lesson 49).

## The list (from memory, before any page was read)

| # | Kind of data | Where | Prices beside it? | First verdict |
|---|---|---|---|---|
| 1 | Taiwan: every share by day, buying by foreigners, funds and dealers, margin buyers and shorts, **monthly sales of every company** | TWSE, TPEx, MOPS | in the same source, vanished companies in | check first |
| 2 | China: every A-share by day, vanished ones in | Baostock; open collection `investment_data` | in the same source | check |
| 3 | Coins and perpetuals never listed at Binance | public file archives of Gate, KuCoin, MEXC, Bitget | in the same source | check |
| 4 | Football matches of clubs that have a coin (fan tokens) | open football results | coins in the store | check |
| 5 | Page views of Wikipedia by hour: attention to a coin or a company | Wikimedia dumps | store | check |
| 6 | Short positions of every Australian share by day | ASIC | open day files of the ASX? | check |
| 7 | Short positions by holder in Europe | AMF, AFM, FI, FCA, CONSOB, CNMV | **none with dead names** | check the price side only |
| 8 | Drug trials: status changes by day | ClinicalTrials.gov | store to 2021 | check |
| 9 | Auctions of EU carbon permits, nearly daily | EEX | the auction price itself; exchange-traded notes | check |
| 10 | Positions of Japanese private currency traders by pair | Tokyo Financial Exchange | store (ECB) | check |
| 11 | News by company, every quarter of an hour | GDELT | store | check |
| 12 | Rates for lending dollars to margin traders | Bitfinex public interface | itself | check |
| 13 | Votes of coin holders | Snapshot | store | check |
| 14 | Options by customer type and share | OCC | store | fallen: the terms page refused in December |
| 15 | Short volume, fails to deliver | FINRA, SEC | store | fallen: barred, refused |
| 16 | Lists of failed deliveries and trading halts by day | nasdaqtrader.com | store | nasdaq.com refuses programs; same house: fallen |
| 17 | Short positions and margin by share, Japan | JPX | none | fallen: refused (403) |
| 18 | Hong Kong: short positions (SFC), holdings (HKEX) | | none | fallen: no prices that may be used |
| 19 | Brazil: lending fees by share, all prices since 1986; all funds by day | B3, CVM | in the same source | fallen: a private investor abroad cannot buy these shares, only about forty listed in New York |
| 20 | India, Indonesia, Thailand, Korea: day files with foreign buyers | exchanges | yes | fallen: closed to private foreigners, or behind a login (Korea) |
| 21 | Federal contracts by company | USAspending | store to 2021 | fallen: published up to 90 days late for defence, small effects in large firms |
| 22 | Holdings of private Robinhood customers by hour | Robintrack | store | fallen: ended August 2020, cannot be traded on |
| 23 | Weather forecasts, power prices, gas storage | NOAA, SMARD, EIA | power cannot be bought by him | fallen: about twenty winters are the cases, not days |
| 24 | Ship calls by port and day | IMF PortWatch | funds | fallen: imf.org is closed, few cases |
| 25 | Patents | USPTO | store | fallen: bulk files need an account, small effects |
| 26 | German day files of all shares and minutes (2017 to 2022) | Deutsche Boerse public data set | itself | fallen from memory: withdrawn, and non-commercial |

Searches in the desk's memory before the list (about 110 words): short selling, insiders, foreign investors, margin, Taiwan, China, Japan, Korea, India, Hong Kong, Australia, Brazil, weather, electricity, shipping, crop, carbon, liquidation, DEX, lending rate, order book, daily holdings, activist, takeover, buyback, Wikipedia, attention, news, GDELT, patents, FDA, trial, contracts, option volume, fan token, football, Gate, KuCoin, Bitget, MEXC, governance, sales. None of numbers 1 to 13 has an entry.

Number 27 came to light while checking number 12: **every trade of every account on the exchange Hyperliquid, in Amazon's open bucket.**

## What the check found

Two scouts, then the lead. Notes: [shares abroad](../notes/cross_asset-r02_shares_abroad.md), [coins and other](../notes/cross_asset-r02_coins_other.md), [counts and scatter](../notes/cross_asset-r02_counts.txt) (`r02_counts.py`, coins to 2024, shares to 2021, no mean).

| # | Source | robots.txt and terms (read 29 December 2026) | Cases | Word |
|---|---|---|---|---|
| **27** | **Hyperliquid: every fill with account, gain and forced closing** (Amazon's open bucket) | none (404); "No AWS account required"; no restriction stated, no licence named for these tables | all accounts, all markets since 25 May 2025; market state by minute since May 2023; order book since April 2023 | **usable**, request 1 |
| **28** | **Every token transfer on Ethereum** (same bucket) | the same | every coin on Ethereum since 2015, one file a day, 109 to 499 MB | **usable**, request 3 |
| 4 | Football matches (openfootball) | public domain | about 1,800 matches to 2024 (estimate) | **usable**, request 2 |
| 11 | GDELT news | free for any use, seen in excerpts only | 13,755 falls of a tenth in index shares to 2021, news unknown | **with limits**, request 4 |
| 1 | Taiwan | terms of both exchanges bar programs; the sales register bars robots; the government's open data give the newest day only | thousands | **closed** for history |
| 2 | China | Baostock does not answer; `investment_data` hands on prices of paid vendors (Wind, Caihui, Tushare) without their leave | thousands | owner, and I advise against |
| 3 | Gate, KuCoin, Bitget, MEXC, Kraken | refused, or terms bar programs or collections | - | **closed** |
| 3 | HTX | no clause on programs, "not for commercial purposes"; how far back unknown | unknown | owner |
| 5 | Wikipedia page views | free of rights; the client must name a contact | thousands | owner: a contact address |
| 6 | Australia | refused (403); the price collection is gone | - | **closed** |
| 7 | European short positions | France: open licence, history since 2012 | hundreds of shares | **worth nothing without prices**: no usable European prices with vanished companies |
| 8 | Drug trials | programs barred from the interface, old versions not offered; AACT needs an account | unknown | owner |
| 9 | Carbon auctions (EEX) | "a single copy for exclusive personal, non-commercial use" | about 2,500 auctions, one market | owner |
| 10 | Tokyo currency traders | no copy without consent; long and short only of last week | - | **closed** |
| 12 | Bitfinex lending | terms not readable by a program | one series | owner |
| 13 | Votes of coin holders (Snapshot) | robots.txt open, terms not read | not counted | not pursued: no price effect known, each vote needs reading |
| - | Warsaw day files | robots.txt open, data policy not readable | about 700 shares (memory) | open, last reserve: prices only, small market |

### The find: Amazon's bucket

`masters-r02` had recorded that Hyperliquid's files must be paid by the reader and that only SQD (with its clause) is left. That holds for the exchange's own buckets. The same files, and cleaned tables of them, also lie in Amazon's open collection, free and without an account.

| Table | From | Size a day | What a row holds |
|---|---|---|---|
| fills | 25 May 2025 | 160 to 820 MB, 1,241 MB on 10 October 2025 | time, market, account, side, price, amount, position before, realised gain, fee, forced or not |
| funding by account | 27 September 2025 | 210 to 400 MB | hourly, with the position held |
| deposits, withdrawals, forced closings | 27 September 2025 | about 10 MB | by account |
| market state by minute | 20 May 2023 | 1.5 to 15 MB | funding, open interest, price of a real order on both sides |
| raw order book | 15 April 2023 | about 55 MB an hour in March 2024 | 120 coins then |

In the same bucket: trades of the exchange Lighter since 17 January 2025, and markets on shares and goods at Hyperliquid (their names carry a colon). Neither was counted.

## Ideas, best first

Order: chance that the question can be decided, times what could be earned, against the hours.

| Order | Card | Data to load | Hours to load and check (guess) | Can it be decided? | Return a year, fully paid; largest loss | Lead's odds that something tradable comes of it |
|---|---|---|---|---|---|---|
| 1 | [`ca_money_of_winners`](../../../ideas/ca_money_of_winners.yaml): coins held by earlier winners against those held by losers, a week | step 1: 0.3 GB; step 2: 140 to 350 GB read, about 10 kept | 2, then 15 to 25 | only a large effect: 52 of 100 at 20% a year, 21 at 10%; better every month | size unknown; 20% if as good as the ranking found; 11 to 25% | 1 in 10 |
| 2 | [`ca_club_coins`](../../../ideas/ca_club_coins.yaml): a club's coin before its match | 0.02 GB | 3 | yes: 0.9% before costs is seen to 2024, 0.75% with all years | about 35% at 0.4% net a match; 40 to 60% | 1 in 20 |
| 3 | [`ca_float_growth`](../../../ideas/ca_float_growth.yaml): coins whose free supply grows fastest | step 1: 1.3 GB; step 2: 180 GB read, 8 kept | 2, then 20 to 30 | 87 of 100 at 20% a year, 40 at 10% | size unknown; 25 to 35% | 1 in 15 |
| 4 | [`ca_fall_without_news`](../../../ideas/ca_fall_without_news.yaml): falls that nobody explains | step 1: 0.1 GB; step 2: 85 GB read, 3 kept | 2, then 20 | 2.6% in 20 sessions is seen, if a third has no news | up to 20% at 2% net; as the index | 1 in 30 |

Money figures are arithmetic on assumed sizes, not results. **No card has a published size for the thing it would trade.**

**If only one source may be loaded: Hyperliquid's accounts.** No other free source shows who holds what, who is losing and who must sell; it holds everyone who lost, grows by the hour, and serves `ma_hl_follow` as well. Its weakness is its age: 75 weeks. All of them lie in 2025 and 2026, so a read needs the head's written order.
**The cheapest answer is card 2**: three hours, a clear yes or no, low odds.

**What would change the ranking:** if `ma_gmx_follow` finds that winners do not go on winning, card 1 falls and the source keeps only its forced closings (whole positions sold at known prices, thousands of cases, but bunched on few days).

## What the owner could open, in my order

1. A contact address for programs (Wikipedia page views, and by the same word sec.gov): attention to coins and companies by the hour since 2015.
2. "Non-commercial" means what for his own money: decides EEX, HTX, Coin Metrics and SQD together.
3. An account at AACT for the monthly history of drug trials.

## Conduct

- **Closed from now on:** twse.com.tw, tpex.org.tw, mops.twse.com.tw and mopsov, asic.gov.au, wienerborse.at, bvb.ro, athexgroup.gr, tdr.lib.ntu.edu.tw, gate.com and gatedata.org, kucoin.com, bitget.com (site and files; the owner's own trading interface was not looked at), mexc.com, kraken.com, football-data.co.uk, tfx.co.jp, click365.jp, iris.ru.is, confit-sfs.atlas.jp, pmc.ncbi.nlm.nih.gov.
- **bitget.com and kraken.com matter elsewhere:** `coin_trend` stands on Bitget and Kraken's daily bars are in the store. The clauses are quoted in the scout's note; what follows is the head's decision.
- **Requests to Amazon's bucket before approval:** about 60 listings of names and sizes, the table list and the description of fields. No data file. The listing command is the way of access named on the registry page.
- **Slips of the scouts:** Gate's file host was asked in the same command as the refused site; pmc.ncbi.nlm.nih.gov, gpw.pl's front page and three article pages were opened before their terms; Bitfinex's documentation although its terms stayed unread; arXiv faster than its 15 seconds.
- **Slip of mine:** looking for a fault in the scatter I printed a summary that held the mean of the five sessions after all falls of a tenth (-0.3%, 30,208 cases, old prices, not split by news). It is a row in `trials.csv`; no choice rests on it.
- Trust Wallet's list of coins and contracts: its front page puts scripts and documentation under MIT and says nothing on the data; named in request 3 as needed, not opened.

## What the next round should do

Step 1 of request 1 and the whole of request 2, together half a day. Then the count decides, before any plan.

## Feedback of the head

