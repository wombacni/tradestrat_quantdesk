# cross_asset-r02

Stage: handed in, 29 December 2026. Lead: `rc-lead`, 29 December 2026. Two new data sets in the store, one screen of one form.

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
| 2 | [`ca_club_coins`](../../../ideas/ca_club_coins.yaml): a club's coin before its match | 0.02 GB | 3 | yes: 0.9% before costs is seen to 2024, 0.75% with all years | size unknown (corrected on the head's word, first draft said 35%); 40 to 60% | 1 in 20 |
| 3 | [`ca_float_growth`](../../../ideas/ca_float_growth.yaml): coins whose free supply grows fastest | step 1: 1.3 GB; step 2: 180 GB read, 8 kept | 2, then 20 to 30 | 87 of 100 at 20% a year, 40 at 10% | size unknown; 25 to 35% | 1 in 15 |
| 4 | [`ca_fall_without_news`](../../../ideas/ca_fall_without_news.yaml): falls that nobody explains | step 1: 0.1 GB; step 2: 85 GB read, 3 kept | 2, then 20 | 2.6% in 20 sessions is seen, if a third has no news | up to 20% at 2% net; as the index | 1 in 30 |

Money figures are arithmetic on assumed sizes, not results. **No card has a published size for the thing it would trade.** This table is the state before the counts; what they changed stands under "The counts".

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

## The head's answer (29 December 2026)

Step 1 of `ca_hl_accounts` approved, later the same night widened to six hourly files of `funding_payments` and the account column of the same hours a month later; `ca_football` approved whole. Step 2 waits for `ma_gmx_follow`, `ca_float_growth` for the owner's word, `ca_fall_without_news` is rejected. No price joined to accounts, no gain looked at.

## The counts

### Hyperliquid: one small table shows every holding

Code `hl_step1_load.py`, `hl_step1_check.py`, `hl_step1_count.py`; output [proof](../notes/cross_asset-r02_hl_proof.txt), [count](../notes/cross_asset-r02_hl_count.txt). 0.29 GB loaded, scratch only.

**Is the hourly funding table a full picture? Yes, for every market that pays funding.** Three proofs that do not lean on each other, at 08:00 on 15 December 2025, 15 June and 15 November 2026:

| Proof | Result |
|---|---|
| Every contract has two sides: longs and shorts of a market must be equal | equal in all 214, 316 and 347 markets, to the last digit |
| Both sides added, against the open interest the exchange states itself (15 November, 179 coins; the only one of the three days for which that table was loaded) | equal in all 179, none missing |
| Position before the first fill after the picture, 20,202, 39,431 and 41,799 account-markets of up to 10,103 accounts | equal in 99.96, 99.93 and 99.90% |

- **Holding without a row:** 0, 19 and 36 account-markets, all in markets that have no row at all (the euro, yen and pound markets and a few small share markets, which paid nothing that hour). No coin among them. Zero funding never appears as a row, so such a market drops out whole.
- **Isolated against cross:** the table does not say which; since the sums agree with the open interest, both kinds are in.
- **Row, but not equal:** 8, 7 and 4 cases, probably fills in the same moment as the picture; not followed up.
- **Long and short:** the size carries the sign. Every fill called "Close Long" had a position above zero before it, every "Close Short" one below, 100% of them.
- **Not seen:** what is opened and closed between two pictures. Within an hour that is 3 to 4% of account-markets that trade and 4 to 7% of the money. A daily picture misses more; how much needs a whole day of fills.
- Fills follow one another without a hole: first position plus all fills gives the last position in every account-market. So holdings can also be reckoned backwards.

**The head's questions**

| Question | Answer |
|---|---|
| Active on a day and again a month later | of those who trade in one hour 17 to 59% trade in the same hour a month later, of those with 20 fills 45 to 70%; of those who hold 1,000 dollars or more **64 to 70% hold something a month later** |
| Accounts | 66,594 holders in December 2025, 125,730 in November 2026; with 1,000 dollars or more 29,128 and 49,978 |
| How concentrated | ten largest accounts 11 to 26% of all holdings, hundred largest 43 to 59%. **In the middle coin the ten largest hold 60 to 64%, the largest 23 to 26% of its side** |
| Coins | about 180; one side of the middle coin is 0.7 million dollars; 112 to 123 coins have 50 holders of 1,000 dollars or more |
| Market makers | 150 to 260 accounts with 100 fills, 80% resting and both sides: 19 to 26% of the money traded. A definition of mine, two hours a day |
| Vaults | the exchange's own vault (addresses from memory) 0.1 to 1.1% of trading, 0.1 to 0.4% of holdings. **Other vaults cannot be told from accounts in these files;** the table ledger_updates would say |
| Position before and after a fill | complete, see above |
| Forced closings in two hours of a day | 7 to 136 accounts, at most 0.3% of the money: on ordinary days nothing to build on |
| Step 2, measured | **5.3 GB instead of 349:** one hourly file a day since 27 September 2025, about 1.5 hours at the speed seen, about 1.1 GB kept. To go back to 25 May 2025: about 14 GB of fills more, 3 to 4 hours |

**What it means for card 1.** The data are better and far cheaper than thought. The idea is not stronger: 57 separate weeks (75 with the fills) see 32% a year (28%), and money-weighted positions are the positions of a few accounts, so heads must count, not dollars.

### Club coins

Code `club_matches.py`, `club_count.py`; [output](../notes/cross_asset-r02_club_count.txt); [data sheet](../../../../next-level/data/ca_football.md). No mean was printed.

- **Kick-off times:** league and cup files are in local time, European cups in Central European time. Ten matches I knew agree, the clocks do not move between summer and winter, and the coins' volume peaks in the first three hours from the kick-off as read for eight of ten clubs, clearly for five. For Porto and Santos it shows nothing.

| | 2021 | 2022 | 2023 | 2024 | Sum |
|---|---|---|---|---|---|
| Matches with a tradable coin | 311 | 458 | 513 | 499 | **1,781** in 179 weeks |
| of them in Europe's cups | 62 | 87 | 88 | 90 | 327 |

| Measured | |
|---|---|
| Half-spread | 2 to 11 bp, 3 to 4 in 2024; round trip with fees 31 bp |
| Dollars traded a day, middle day | 0.5 to 7 million; in the last hour before kick-off 49,000, in a tenth of cases under 10,000 |
| Scatter of the 48 hours before kick-off | 8.6%; error 0.39 points by weeks |
| **Smallest effect seen in 80 of 100** | **0.97% before costs**, European cups alone 1.8% |
| Perpetuals to the end of 2024 | SANTOS only, from October |

**Size unknown.** The rise before a match is my inference from the volume, and the volume I counted fits it: it is two to four times the usual in the six hours before a European match. That says people trade, not that they pay more.

## Plan of the screen of `ca_club_coins` (written 29 December 2026, 06:37, before any figure)

One form, no variant, one look. Seen before: counts, costs and the centred scatter of the 48 hours before kick-off; no mean.

| | |
|---|---|
| Cases | the matches of the count, kick-off from 1 January 2021 to 31 December 2024: ten clubs, coin at least nine days old at entry; matches marked as cancelled are out |
| Buy | during the hour that begins 48 hours before kick-off, at the average price of that hour (money over coins, 5-minute bars, Binance spot in USDT) |
| Sell | during the last hour before kick-off, at the average price of that hour; if nothing trades in it, the next hour with a trade |
| Known in time | fixtures are public weeks ahead; for a match put off after the buying the file knows more than the buyer did (not repairable, stated) |
| Costs | 5 bp a side as ordered, plus the half-spread measured in that very hour (what buyers paid over what sellers got, halved, mean of its 5-minute bars, never below zero; the coin's mean of the year if the hour has none). Beside it 10 bp a side, which is the exchange's list price |
| Stake | 5,000 dollars, a fifth of the account, but not more than a tenth of what traded in the hour BEFORE buying. Fully paid, spot, at most five at a time, first come first served. Reported: how often the stake is more than a tenth of the selling hour |
| **Main figure** | mean net return of a case, each case the same weight |
| Beside it, no second chance | the mean weighed by stake, and dollars a year on 25,000 with the largest loss |
| Comparison | the same coin over 48 hours that begin at the same hour of the day, within 60 days before or after, with no match of the club from 24 hours before to 24 hours after; case minus the mean of its windows. Uses later days, so it explains and cannot be traded |
| Error | cases of one calendar week are one lump |
| **Goes on only if** | the main figure is above zero with a one-sided p of at most 0.05 AND the case beats its comparison. Else the card closes |
| Shown first | the four years, then the ten largest cases and the mean without them, then coins |

## Result of the screen: passes by the letter, falls in the attack

[Output](../notes/cross_asset-r02_club_screen.txt), code `club_screen.py`. One look, no variant.

| Net, 5 bp a side and the hour's half-spread | Cases | Mean a case | Error | p |
|---|---|---|---|---|
| 2021 | 311 | +2.77% | 1.68 | 0.049 |
| 2022 | 458 | -0.53% | 0.83 | 0.739 |
| 2023 | 513 | +0.80% | 0.52 | 0.062 |
| 2024 | 499 | +0.62% | 0.36 | 0.042 |
| **All (main figure)** | 1,781 | **+0.75%** | 0.41 | **0.033** |
| without the ten largest | 1,771 | +0.33% | 0.33 | 0.163 |
| at 10 bp a side, the list price | 1,781 | +0.65% | 0.41 | 0.056 |
| case minus the same coin without a match, before costs | 1,781 | +0.60 points | 0.42 | 0.078 |

Ten largest, net: ATM 16 May 2021 +141%, PSG 10 March 2021 +96%, ACM 15 September 2021 +82%, JUV 8 April 2023 +78%, PSG 7 April 2021 +74%, LAZIO 5 December 2021 +66%, SANTOS 28 October 2024 +65%, ASR 13 March 2022 +56%, PSG 13 April 2021 +50%, ATM 12 May 2021 +49%.
Money on 25,000 dollars: +38,894, -4,972, +24, +9,453 by year; largest fall 11,407 dollars, 46% of the starting account (the output says 16.3%, measured on the grown account: misleading). Nine tenths of the money is 2021.

**Both conditions of the plan are met by the letter. I advise to close the card all the same.** The reasons came after the figures and are named as such:

### The skeptic: falls ([note](../notes/cross_asset-r02_club_skeptic.md))

- **It is not the match.** In the same hours the coins of clubs without a match rose as much: difference -0.01 points (error 0.28; 1,318 cases that have such a club). My own check with a stricter definition: -0.13 (error 0.49, 938 cases). Half a point is not excluded, but the reason for the trade is gone.
- What is real is the published fall during and after matches: coins in or after a match lag idle ones by 1.03 points (0.36). The rule only stays out of it. To earn on it one must sell short, and nine of the ten had no perpetual before 2025.
- Calendars moved by whole weeks pass both conditions in 8 of 100 draws, moved onto idle days in 14. 2022 to 2024 together: +0.32%, p 0.17.
- An order of this size would move the price; by a rule of thumb, not measured, +0.22% is left.
- **2023 and 2024 look good together** (+0.71%, p 0.012), but that pair was chosen after the table was seen and is +0.11 against idle clubs. Not a result.
- One read of 2025 and 2026: 847 matches, 70 chances in 100 to see 0.75%, and it could not tell the match from the class of coins. Not worth it.

### The recomputation: agrees ([note](../notes/cross_asset-r02_club_checker.md))

Own code from the plan alone: 1,781 cases, +0.746%, p 0.034, same prices in every shared case, three cases by hand. He has +0.54 instead of +0.60 for the comparison, because my quiet windows may begin in a coin's first days, where the plan was silent. He found two departures of my code from the plan: the age rule was counted to kick-off and not to entry (one case), and one match marked "awarded" was
left out. Neither moves a figure. One fault in the store: Binance's file of JUV for March 2022 holds every bar four times; both programs remove the copies.

**My faults.** The second condition named no error, so it was nearly empty. The comparison that decided, clubs without a match in the same hours, was mine to think of before the run; the counts had even measured the scatter "against the other clubs".

**Proposed lesson:** *Compare an event with others of its kind in the same hours, not with the same one on other days.* The same coin on days without a match gave a lead of 0.60 points, coins of idle clubs in the same hours none.

## The daily holdings are in the store

[Data sheet](../../../../next-level/data/ca_hl_accounts.md), [output](../notes/cross_asset-r02_hl_daily.txt), code `hl_holdings.py`. Every account's holdings on Hyperliquid at midnight, 28 September 2025 to 28 December 2026: 457 days without a gap, 1.08 GB. **Longs equal shorts on all 457 days.** A daily picture misses 2 to 3% of the holdings standing at 08:00, but at most 0.2% of the money in the middle coin.
200 coins and 307 other markets. No price joined, no gain computed; the set stays unread until the head orders it in writing. The key that turns addresses into numbers lies in `~/.config/quantdesk/ca_hl_accounts.key`; without it no later day can be added to the same numbers.

## What the lead advised after the counts

1. **Card 1 waits for `ma_gmx_follow`, as ordered.** If winners go on winning there, load the 5.3 GB (no price needed for that), then write the plan. If they do not, close it.
2. **Card 2: one screen, one form, no variant, or drop it.** Everything is built, it would take an hour. It must show about 1% before costs to be seen at all, and I know no source for such a figure: 1 in 25 that anything tradable comes of it. I would do it only because the answer is cheap and nobody has it.
3. **The hourly holdings are worth more than card 1.** They are the first complete record of who holds what in any market this desk can trade. Whoever takes the next idea about positions of others should start there.

## What this round leaves

| Question | Answer |
|---|---|
| Which free data has the desk never touched? | Of 28 kinds, four are usable now: holdings of all accounts on Hyperliquid, all token transfers on Ethereum, football matches, news from GDELT. Exchanges abroad mostly bar programs |
| Do fans push a club's coin up before a match? | It rises, but so do the coins of clubs that do not play. Falls; no locked year read |
| Do the coins held by earlier winners do better? | Open. Data in the store, plan needs on the card, waits for `ma_gmx_follow` |

**Where to look next:** (1) `ca_money_of_winners`, once `masters` has answered; (2) other single questions on the daily holdings, each with its own card and count, as this record is the only one of its kind here; (3) `ca_float_growth`, if the owner's word on Coin Metrics is no.
**Not again:** club coins held before a match in another form, hour or choice of clubs; exchanges abroad named under "Closed".

## Feedback of the head

29 December 2026. **Outcome: `useful_negative`.** The round was asked for new data and brought the best the desk has: what every account on Hyperliquid holds, day by day, losers included, free and without an account. The one screen it ran fell.

- **Good.** The find itself, and the proof before use: longs equal shorts to the last digit on 457 of 457 days, positions agree with the fills in 99.9% of cases. The reading shrank from 350 to 5 GB because somebody asked what a field really means. The lead advised to close a screen that had met its own conditions, and says so on the page.
- **Weak.** The comparison that decided, clubs without a match in the same hours, came from the skeptic and not from the plan. The second condition named no error. Some pages were opened before their terms were read.
- **I checked** the fault in the JUV file: 2 of 75,137 hourly files hold repeated bars, noted in the data sheet of the archive.
- **Kept as lesson 51.**
- **Where next.** The holdings, as soon as `ma_gmx_follow` has said whether winners go on winning; if they do not, one other question on who holds what, with a card and a count of its own. All of it lies in locked months, so the first plan must be good.
- **Where not.** Club coins; weights by money, where a few accounts are the whole signal.
