# Area `crypto_other`: coin strategies outside the running programme

26 December 2026, first agent. **Everything here is screened in-sample at most.** Coins to 31 Dec 2024, US funds to 31 Dec 2021;
nothing later was opened. Code, fixed variants and every look: `scripts/research/search/crypto_other/` (`variants.yaml` was written before
each round, `trials.csv` has 108 rows, 56 of them for co09).

## All ideas at a glance

Base unless said: half Bitcoin, half Ether, April 2016 to December 2024, 26 bp a side, a day of delay. Holding made **104% a year with a
largest loss of 88%** (Sharpe 1.29). "t" is the alpha on holding.

| Id | Idea | Status | Headline, after costs |
|---|---|---|---|
| co09 b | Loss limiter: exposure falls with the rule's own loss from its 365-day high | **candidate, as risk reduction only** | 101% a year, largest loss 45%, t 3.3; from later start dates mostly behind holding |
| co01 a | Cash and carry: spot long, perpetual short, always on | screened, **blocked by access** | 7.6 points a year over T-bills 2020 to 2024, but -1.1, -0.3 and +2.8 in 2022, 2023, 2024 |
| co17 | Half co09 b, half 28-day trend | screened | 98%, loss 54%, t 2.9: no better than co09 b |
| co10 a | Coins only while QQQ is above its 50-day mean | screened, interesting | 178% like holding (to 2021), loss 82% against 88%, t 1.6 |
| co05 a | Three days after the monthly option expiry | screened, interesting | 13% with 10% exposure, t 1.3; 105 events |
| co15 | Sell at 23 UTC, buy at 21 UTC when trading anyway | screened, small helper | 0.7 points a year for co09 b; the hour effect has faded |
| co19 | Reset Bitcoin and Ether to half each every month | screened, building block | 104% against 89% left alone |
| co06 | Bitcoin or Ether, the stronger one | dropped | t 0.2; with a cash rule it is plain trend |
| co08 | Dollar demand: USDT price, US premium | dropped | t 1.3; lost against holding in 2019 to 2021 |
| co12 | Momentum of US hours or of the other hours | dropped | the better half is plain trend (t 0.5 beyond it) |
| co04 | Turn of the month | dropped | t 1.3, negative since 2022 |
| co07 | Bitcoin or the ten most traded others | dropped | t -1.1 to 0.8 |
| co18 | CFTC positions in CME Bitcoin futures | dropped | t -1.7 to -0.1 |
| co13 | Volatility rising or falling | dropped | t -1.1 both ways |
| co03 | Weekend: reversal, or stay out | dropped | t -5.0 to -1.4 |
| co02 | Hold only certain hours | dropped | costs of 730 trades a year take everything |
| co16 | Day before and after Fed decisions | dropped | t 0.2 and -0.3; 8 events a year |
| co11 | Bitcoin's weekend as a warning for Nasdaq on Monday | dropped | wrong sign, t 0.6 |
| co14 | Coins newly listed at Kraken | dropped | median -1.3% in 7 days, -4.7% in 28 |
| co20 | Buy stable coins below their peg | dropped | many small gains, one loss of 98% (UST) |
| co01 b, c | Carry switched on by funding; five highest-funding coins | dropped | worse than always on; c only breaks even |
| co09 a, c | Exposure by the coins' own fall; half coins, half cash | dropped | a: weaker than b; c: simply holds less |
| co31 to co35 | data scout: basis warning, dated carry, implied-volatility sizing, sentiment, chain activity | needs data | see "Data scout" |
| co21 to co30 | not screened | idea / needs data | see the end |

## What I learned about this area (read this first)

1. **Holding half Bitcoin, half Ether is a brutal benchmark in these years.** No rule here beat its return clearly. Everything that looks good does so
   by avoiding 2018 and 2022. Those are **two events**, whatever the number of trades.
2. **Most timing ideas are trend in disguise.** Always add the 28-day trend as a second benchmark: co06 b and co12 b vanish against it.
3. **Costs forbid anything daily at a retail venue.** A round trip costs 52 bp; the best hours of the day give 4 to 14 bp.
4. **Known clock effects have faded.** 21 to 24 UTC paid 17 bp a day to 2018, 11 to 2021, 2 since 2022.
5. **Carry was real and nearly free of price risk, but it paid little over T-bills from 2022 to 2024,** and a paper reports it negative in 2025.
6. **Large other coins did badly:** the ten most traded without Bitcoin lost about 6% a year from April 2018, Bitcoin made 47%.
7. **About 45 rules were tried on one market.** The best of so many worthless ones would show a t near 2 (my estimate). Only co09 b and its mix with trend lie above.

**Touching the programme.** Nothing of the programme was changed, no cell was computed. But the lead should know what was seen beside it: hours and
weekends of Bitcoin and Ether (nearest cell K4, small coins), the ten most traded coins against Bitcoin (near K6 and T3), volatility state (near O1),
loss limiter (near family R). **The three plans were not yet frozen on 26 December: nothing here may be used to change them.** Breadth, funding as a
warning, open interest, new Binance listings and signed volume were left alone on purpose.

## Data scout, 26 December 2026 (public pages only; nothing downloaded, nothing screened)

"Summary" means a search-result summary, not the page itself. All sizes are estimates unless said.

### Sources

| Source | Contents, history, delivery | Terms, automated access | Dead instruments | Use |
|---|---|---|---|---|
| Binance archive, dated futures | klines per contract; coin-margined BTC and ETH quarterlies expiring 2020-09 to 2026-12, BTC in USDT from 2021-03 (listings read); ETH in USDT not listed by me | Binance Vision terms as in `crypto_archive.md`: CC BY-NC-SA 4.0 plus own-money trading, automated download allowed | yes, expired contracts stay | **usable**; not in the store's plan files |
| Deribit volatility index (DVOL) | BTC and ETH, `public/get_volatility_index_data`, 1 s to 1 day, no key; BTC launched 31 Mar 2021 (summary), ETH start not found | terms of Jan 2021, clause 4.6: personal use only (read); current membership terms answered 403, not read; unauthenticated calls risk an IP ban (usage policy, read) | index, not relevant | **usable with care**: few, slow calls |
| Deribit option trades, expired instruments | `expired=true` lists only recently expired ones (docs, read); no free bulk archive confirmed; Tardis gives the first day of each month free | as above | unclear | not usable now |
| DefiLlama stablecoins | free official API `stablecoins.llama.fi`, supply per coin and chain (docs, read); history start and frequency not stated | terms (read): personal, non-commercial; no robots on the site, programmatic use only of the official API; no republishing | not checked (per-coin list) | **usable**; past values may be restated |
| Coin Metrics community | daily per-asset network data; API without key, 10 requests per 6 s; CSV copy on GitHub updated daily (README read) | CC BY-NC 4.0; **owner decides whether own-account trading is non-commercial** | not checked | **usable if NC is fine**; which metrics are free, exchange flows above all, is not confirmed; some are being retired (summary) |
| alternative.me fear and greed | daily 0 to 100, Bitcoin only, from Feb 2018 (third party); volatility 25, momentum/volume 25, social 15, surveys 15 (paused), dominance 10, searches 10 (read) | free, commercial use with attribution (read) | n/a | **usable**; method has changed, no vintages |
| Blockchain.com charts | free BTC chain series | legal page shows only a link to a PDF of 11 Dec 2026, not read; a 2019 text limits scraping and caching (summary) | n/a | not until the PDF is read |
| Glassnode free tier | basic metrics, daily, on the web page (FAQ, read); lag not stated | API only in paid plans | n/a | not usable for code |
| CME futures by expiry | DataMine is paid; no free contract history found | CME data terms forbid scripts and robots (summary); I stopped there | n/a | not usable without buying |
| Farside ETF flows | daily flow table | terms page answered 403; I stopped there | n/a | not usable |
| Fund issuer pages, SEC filings | iShares shows the latest share count, filings are quarterly (summary) | issuer terms not read; automated sec.gov requests are ruled out by the programme | n/a | not usable for daily flows |
| OKX funding and history | funding from 2022-03, trades 2021-09 (`crypto_archive.md`) | API agreement 9.4: no automated pulls beyond own trading needs | not checked | weak: starts late |
| Kraken Futures | funding and candle endpoints (guide, read); history of matured contracts not confirmed | terms not read | unknown | cross-check only, unverified |
| Hyperliquid funding | `fundingHistory`, 500 rows a call (third-party docs) | terms not found | unknown | cross-check only, short history |
| Bybit; BitMEX | not opened (Bybit refuses automated reading); nothing found | unknown | unknown | not usable |

### New ideas, ranked by my prior and by cost of the data

| Rank | Id | Idea | Data to fetch |
|---|---|---|---|
| 1 | co31 | Futures basis as a warning state for holding coins | Binance dated klines, under 20 MB |
| 2 | co33 | Size Bitcoin and Ether by implied instead of realised volatility | DVOL, under 1 MB |
| 3 | co32 | Carry with dated futures, only when the locked rate beats T-bills | the same files as co31 |
| 4 | co24 | Stablecoin supply growth | DefiLlama, a few MB |
| 5 | co34 | Fear and greed extremes | one series, under 0.2 MB |
| 6 | co35 | Chain activity against price | Coin Metrics CSV for two coins, a few MB |

co25 (fund flows) has no usable source. co22 (selling volatility) needs option prices and is not open to a spot account. co23 (CME) needs bought data.

## Needs data

### co31: futures basis as a warning state            status: needs data
- Group: carry used as risk state
- Thesis: when dated futures trade far above spot, leverage is crowded, so holding spot is more dangerous in the following weeks.
- Edge: buyers with borrowed money are forced out in falls; the holder who steps aside avoids being on their side. It stops when arbitrage money keeps the basis flat, as after 2022.
- Evidence: Schmeling, Schrimpf, Todorov, BIS WP 1087, abstract read: high carry predicts price crashes. Paper body not read. Close to funding as a warning, which the programme holds (co01 left it alone).
- Instruments: BTC and ETH spot only; weekly or daily, in or out. The futures are read, not traded.
- Data: Binance quarterly klines BTC and ETH (coin-margined from 2020-09), 1h, months to 2024-12 only; under 20 MB. Spot from the store (Bitstamp, Kraken). Terms as the archive.
- Question: after a day with annualised basis in its top fifth of the trailing year, is the next 28 days' worst fall of spot larger than otherwise, beyond what 28-day trend and volatility already say?
- Weakness: four years, two falls (May 2021, 2022) carry it.

### co32: carry with dated futures            status: needs data
- Group: carry
- Thesis: spot long and quarterly future short locks a known rate to expiry; enter only when it beats T-bills by a margin fixed in advance.
- Edge: demand for leverage; unlike co01 the rate is known at entry. It ends as capital arrives.
- Evidence: BIS WP 1087 abstract (read): carry averages above 10% a year in its sample, before arbitrage money grew. co01 a: 7.6 points over T-bills 2020 to 2024, little from 2022.
- Instruments: variant only: needs futures at a venue the owner may use (not checked; Alpaca has none; CME micro is the alternative). Spot plus margin, a daily look.
- Data: as co31, plus `meta/rates.csv`.
- Question: what did contracts entered above T-bills plus 5 points earn to expiry after both legs' costs, and in how many of the quarters since 2022 was there an entry at all?

### co33: implied volatility as the sizing input            status: needs data
- Group: volatility, allocation
- Thesis: the option market's 30-day forecast sizes a coin position better than trailing realised volatility.
- Edge: option traders price known events and stress earlier than a trailing window. No extra return is claimed, only a steadier risk.
- Evidence: none for sizing read. arXiv 2410.15195 (summary): a large variance premium in Bitcoin 2017 to 2022. Desk: volatility sizing is the programme's risk yardstick, and co09's check gave 86% a year, loss 80%.
- Instruments: BTC, ETH spot, weekly.
- Data: DVOL daily BTC and ETH from 2021 to 2024-12, under 1 MB, a handful of calls. Personal use only.
- Question: at equal average exposure, does sizing by DVOL give a smaller largest loss and a higher Sharpe than sizing by 30-day realised volatility?
- Weakness: under four years.

### co24: stablecoin supply growth            status: needs data
- Group: flows
- Thesis: fast growth of dollar tokens is money waiting to buy coins.
- Edge: doubtful. Issuance seems to answer demand and price, not to lead it.
- Evidence: Lyons and Viswanath-Natraj, column of April 2020 (summary): no systematic price effect of issuance; Griffin and Shams claim one for 2017. A New York Fed post (summary): inflows follow good crypto days.
- Instruments: BTC, ETH spot, weekly.
- Data: DefiLlama `stablecoincharts/all`, daily supply to 2024-12, a few MB. No vintages: lag at least two days.
- Question: does 28-day supply growth say anything about the next 28 days of BTC and ETH beyond their own 28-day trend?

### co34: fear and greed extremes            status: needs data
- Group: sentiment
- Thesis: buy after extreme fear, hold less after extreme greed (or the opposite, followed as momentum: fix one before looking).
- Edge: crowd overreaction. Half of the index is volatility and momentum, so this is likely trend in another form.
- Evidence: mixed short-sample studies, one reports prediction over one week to a month (summaries); no out-of-sample test seen.
- Instruments: BTC spot, weekly.
- Data: the index from 2018-02, one series, under 0.2 MB, with attribution.
- Question: does the level add to the next 7 days' return once 28-day return and volatility are in?

### co35: chain activity against price            status: needs data
- Group: value
- Thesis: a price low against the number of active addresses earns more afterwards.
- Edge: slow adoption data ignored in manias and panics. Exchange trading off the chain and address tricks weaken it.
- Evidence: from memory only (network-value ratios; Liu and Tsyvinski report network factors tied to returns). Not read.
- Instruments: BTC, ETH spot, monthly or weekly (fewer trades than the owner likes).
- Data: Coin Metrics community, `AdrActCnt` and price for BTC and ETH to 2024-12, a few MB. NC licence.
- Question: does market value per active address, against its own trailing two years, forecast the next 28 days beyond trend?

## Candidate

### co09: loss limiter on Bitcoin and Ether            status: candidate (b), risk reduction, not return
- Group: allocation, drawdown control
- Thesis: the share in coins falls as the book falls from its own high of the last 365 days: full at the high, half at 20% down, zero at 40% down. The high
  expires after a year, so the book cannot stay locked out. (b) uses the rule's own value, (a) the coins'.
- Edge: none in a market without memory. It pays when falls continue, as with trend. Who pays: holders who sell late in long bear markets. It stops paying
  in fast falls with fast recoveries.
- Evidence: portfolio insurance with a moving floor (Black and Perold 1992; Estep and Kritzman 1988; from memory). No study on coins found.
  Knowledge base: `risk_layer` and the drawdown rules of section 3 mostly cut losses by holding less.
- Instruments: BTC and ETH spot, market or limit order, checked daily, traded when off by a tenth: about 35 small changes a year, 4.7 times the book.
  Any size above a few hundred dollars. Alpaca lists both; whether the owner may use its coin trading was not checked.
- Data: Bitstamp BTC, Kraken ETH, hourly.
- Screen (b), after 26 bp:

| | Rule | Holding | Holding at the rule's average exposure |
|---|---|---|---|
| Return a year, largest loss | 101%, -45% | 104%, -88% | 59%, -63% |
| Sharpe; at double costs | 1.71; 1.68 | 1.29 | 1.28 |
| Sharpe 2016-18, 2019-21, 2022-24 | 2.38, 1.84, 0.85 | 1.62, 1.65, 0.48 | |
| 2018; 2022 | -22%; -20% | -76%; -65% | |
| 2017; 2020; 2021; 2023; 2024 | 1825%; 170%; 126%; 70%; 43% | 4818%; 401%; 205%; 122%; 81% | |

  Alpha 30% a year on holding (t 3.3), 20% on holding and trend together (t 2.7); best year 2017 with 39% of it. Of 1,000 time-shifted copies 1% did better.
- Checks (about 50 looks, `protection.csv`):
  - *Settings:* all 15 settings (180 to 730 days, floor 50 to 70%) beat holding at the same exposure in return. The largest loss runs from 37% to 64%.
    365 days is the best window, and it was my first guess. It fits the length of the coin cycle, which may be luck.
  - *Start dates:* 11 half-yearly starts. The return beats holding in 4 of them, holding at the same exposure in all 11. Started October 2018: 40%
    against 57% a year. **"As much as holding" depends on the start.**
  - *Other coins, 2017 to 2024:* on eight old coins the return beats the same exposure in 6 of 8, but the largest loss is 55 to 68% and **deeper than
    that of the same exposure in 6 of 8.** Ether alone: no gain.
  - *Bitcoin 2012 to March 2016:* 80% a year against 181%, loss 66% against 85%, t 0.9. **The 40% floor is no guarantee:** the price can fall through it in a day.
  - *Resampled histories:* return at least holding's and loss at most two thirds of it, **the owner's measure, in 1 to 17%** of cases, depending on the
    block length (28-day trend: 0 to 6%). The loss half alone: 61 to 79%.
  - *Against simple rules,* 2017 to 2024: 200-day mean 108%, loss 63%; volatility sizing 86%, loss 80%. Alpha on holding and these three t 2.4; since 2021 t 0.9.
- Nearest cell of the programme: family R (volatility, trend, breadth, funding, open interest on baskets of coins). None of them looks at the book's own loss.
- Reading: a disciplined way to hold coins with about half the loss. It behaves like slow trend (correlation 0.90 with the 200-day rule) but limits the loss better.
  No proof of extra return.
- Verdict: keep as candidate for the question "does it lose less than the same coins simply held smaller", not for "does it earn as much as holding". The old coins speak against it.
- Next step: pre-register b unchanged, against (1) the same exposure, (2) the 200-day rule, (3) the programme's O1. 2025 and 2026 are known for trend on these
  coins and this is close to trend, so a locked read is a check; a paper period must follow. It should wait for family R.

## Screened, kept as interesting

### co01: cash and carry with perpetuals            status: screened (a), dropped (b, c)
- Group: carry
- Thesis: buyers with borrowed money pay the holders of short perpetuals; long spot plus short perpetual collects it without price risk.
- Edge: demand for leverage and scarce arbitrage money (Schmeling, Schrimpf, Todorov, BIS WP 1087, search summary). It ends when capital comes, as it did.
- Evidence: Borri and others, arXiv 2510.14435 (read in part): Sharpe 6.45 for August 2020 to May 2025, 4.06 from 2024, **negative in 2025**.
- Instruments: spot and perpetual at one venue. **Whether the owner may trade perpetuals is not checked; Alpaca has none.** Daily look at the margin.
- Data: development tables, funding and hourly bars, February 2020 to 2024. Difference to the programme: funding is income here, never a signal for the price.
- Screen: spot 26 bp, perpetual 6 bp, capital 1.5 times the spot leg.

| Over T-bills | 2020 | 2021 | 2022 | 2023 | 2024 | All | Sharpe | Largest loss |
|---|---|---|---|---|---|---|---|---|
| a, always on | 13.2 | 22.8 | -1.1 | -0.3 | 2.8 | 7.6 | 6.7 | -0.8% |
| b, only when funding is high | 12.6 | 22.0 | -3.2 | -4.2 | 1.2 | 5.8 | 4.8 | -2.2% |
| c, five highest-funding coins | 7.1 | 22.2 | -8.0 | -12.7 | -7.6 | 0.2 | 0.0 | -17% |

- Reading: a known premium that was large to 2021. The Sharpe ratio hides the real risks, which are not in the data: failure of the exchange, forced closing. Weekly
  rises of 43% mean 25% margin is not enough without a daily look. Switching costs more than it saves.
- Verdict: interesting, not usable now. Next step: the owner's access; then compare funding with the T-bill rate before starting, nothing to optimise.

### co10: signals from US funds            status: screened (a), dropped (b, c)
- Group: trend across markets. Thesis: coins are a bet on risk appetite, which QQQ shows first. Evidence: correlation with shares 0.01 before 2020, 0.39 after
  (Borri and others, read); no study of a daily lead found.
- Data: QQQ, UUP **to 2021 only** (funds are locked from 2022), so the years of the highest correlation cannot be seen.
- Screen, April 2016 to 2021 (holding 178%, loss 88%): **a** QQQ above its 50-day mean 178%, loss 82%, exposure 78%, same exposure 139%, t 1.6 (1.2 beyond trend),
  time-shifted copies better in 8%. **b** the day after a rising QQQ day -10%. **c** falling dollar 49%, t -0.8.
- Not in the programme: it reads no fund. Verdict: interesting, not proven; the loss is hardly smaller. Next step: only as one input of a mix, with a plan that opens 2022 to 2024 for QQQ.

### co05: around the monthly option expiry            status: screened
- Group: event. Thesis: hedging of large option positions holds the price before the last Friday, 08:00 UTC, and frees it after. Evidence: market commentary only.
- Screen: **a** 72 h after: 12.8% a year at 10% exposure, loss 31%, t 1.3, all three sub-periods positive (Sharpe 0.62, 1.03, 0.36); double costs 5.9%.
  **b** 72 h before: -4.8%. Control, all other Fridays: 1.7% a year net. Gross about 1.8% an event against 1.0% on other Fridays.
- Not in the programme. Verdict: right shape, too few events (105) to tell from luck. Next step: none before a source with option positions exists.

### co15: when to place orders one has to place anyway            status: screened, helper
- Return from 21 to 23 UTC: 5, 14 and 4 bp a day in the three sub-periods (t 0.7, 4.2, 1.6). Published for 2015 to 2022 (Padyšák and Vojtko, search summary).
- co09 b with buys at 21 and sales at 23 UTC: 101.4% against 100.7% a year. Harmless and free, but not a strategy.

### co19: how to hold the base            status: screened, building block
- Reset monthly 104% a year, when five points off 103%, never 89%; ahead in all three sub-periods. Not in the programme. It rests on Bitcoin and Ether taking turns, and is no signal.

### co17: half co09 b, half 28-day trend            status: screened
- 98% a year, loss 54%, Sharpe 1.61, t 2.9 (2.5 beyond trend), 0.65 against 0.48 in 2022 to 2024. Two views of the same thing; no gain over co09 b alone.

## Dropped

| Id | What was tried | Figures (rule / holding where given) | Why dropped | Nearest programme cell |
|---|---|---|---|---|
| co02 | hours held: a 21-23 UTC, b 14-21, c 00-08 | gross 34%, 24%, 15% a year; net below -79% | costs; even at 6 bp a side a loses | K4 (small coins) |
| co03 | a, b buy Monday after a falling weekend; c out at weekends | -5%, 9%, 12% | no reversal; weekends themselves paid | K4 weekend (unconditional) |
| co04 | a last day plus three; b three plus five days | 19% (exposure 13%), 36% (26%) | a: Sharpe -1.02 since 2022 | none |
| co06 | weekly stronger of BTC, ETH: a 28 days, b with cash, c 90 days | 99%, 89%, 92% | a, c nothing; b is trend (t -0.4 beyond it) | T1 leaves both out |
| co07 | weekly BTC or ten others, April 2018 on: a 28 days, b cash, c 90 days | 12%, 26%, 28% against 22% for the half-half mix, 47% for BTC | far behind plain Bitcoin | T3, K6 |
| co08 | 7-day above 90-day mean: a USDT in dollars, b Bitstamp over Binance, c both | 36%, 21%, 24% / 27% from 2018 | a: Sharpe 0.61 against 1.65 in 2019-21; one good year | none |
| co09 a, c | a exposure by the coins' own fall; c half cash, reset | a 78%, loss 52%; c 54%, loss 62% | a weaker than b; c only holds less | R |
| co11 | QQQ Monday open to close after a BTC weekend below -3%, 2016 to 2021 | +17 bp against +7 bp, 39 cases | a published warning (Mourey and others 2025, summary) does not show after the open; it says the effect grew after May 2022, which is locked | none |
| co12 | 28-day sum of a US hours, b other hours above zero | 57%, 93% | b is trend, a weaker | T1 |
| co13 | 5-day volatility a below, b above 60-day | 27%, 21% | no gross edge | O1 (level, not change) |
| co14 | 138 coins new at Kraken, bought day 2: a 7, b 28 days, against ten large coins | mean +1.8%, -0.3%; median -1.3%, -4.7% | nothing before costs; cannot be sold short | K3 (new at Binance) |
| co16 | 24 h before and after Fed decisions | 2.0%, 1.4% at 2% exposure | nothing | none |
| co18 | CFTC, CME Bitcoin: a asset managers adding, b small traders low, c funds less short | -6% / 39%; 38%, 11% / 73% | nothing; a even points the wrong way | none |
| co20 | stable coins at Kraken below 0.99 (a), 0.98 (b), at most 30 days (c) | USDT 37 trades, +0.4% each; USDC one, +4.9%; UST -98% | rare small gains against total loss; the large USDS gains are first prints of a new, thin pair | none |

## Not screened

| Id | Idea | Status and reason |
|---|---|---|
| co21 | Bitcoin and tokenised gold (PAXG, on Alpaca's list), weekly mix or rotation | idea; **lead to decide:** PAXG shows the gold price of 2022 to 2024, which is locked for gold funds |
| co22 | Selling or buying Bitcoin volatility by its premium | needs option prices; no free archive confirmed, not open to a spot account (scout) |
| co23 | Carry with CME micro futures instead of perpetuals | needs data: CME Bitcoin contracts by expiry (the store's futures set has none); perhaps the more realistic access; scout: CME history is paid and its terms forbid robots |
| co24 | Growth of stable coin supply as a buying signal | needs data: entry above |
| co25 | Flows of the Bitcoin funds | no usable source: Farside refuses automated reading (scout) |
| co26 | Buying before or after announced delistings | needs data: announcement dates. The archive shows only the last trade |
| co27 | Breadth and market-wide states as timing | covered by the programme (O3); not touched |
| co28 | Halving cycle, distance from the four-year mean | dropped by arithmetic: two or three events |
| co29 | Month of the year, day of the week | dropped unseen: studies contradict each other; eight cases a month |
| co30 | Idle cash of co09 b in carry | arithmetic only: about half the book times the carry; pointless while carry pays about the T-bill rate |

## For the next agent

1. Do not tune co09. If time is left, test the *question*, not the settings: does a loss limiter help on funds that fall slowly (another area's data)?
2. Fresh information is worth more than another rule on the same two price series: co22, co23 and co24 are the ones to fetch first.
3. `screen_timing.py` judges any exposure series in one call (`base.judge`): costs, double costs, same exposure, trend, time shifts, sub-periods.

## Method and limits

- Trades at the last price of the hour, half-spread 1 bp assumed for Bitcoin and Ether, 6 bp for others, no impact. Idle cash earns nothing.
- Alpha: daily regression, Newey-West 7 lags. Time-shifted copies: the same positions moved by at least 30 days, before costs.
- A signal from daily data waits a full day. Exceptions: co03 (weekend known at 22 UTC on Sunday, bought two hours later) and co10 b (three hours after the US close).
- Clock and calendar rules need no delay. 2016 to 2018 carries much of every result.

## Sources

Read in part: [Borri, Liu, Tsyvinski, Wu](https://arxiv.org/html/2510.14435v4). Search summaries only: [Crypto carry, BIS 1087](https://www.bis.org/publ/work1087.pdf);
[Quantpedia on Bitcoin hours](https://quantpedia.com/are-there-seasonal-intraday-or-overnight-anomalies-in-bitcoin/);
[Mourey, Shahrour, Şoiman on weekends](https://ideas.repec.org/p/hal/journl/hal-05415054.html);
[Vasileiou on the turn of the month](https://www.inderscience.com/info/inarticle.php?artid=129336), against it [Ergün](https://econpapers.repec.org/RePEc:ahs:journl:v:9:y:2024:i:1:p:43-60);
[CryptoQuant on the US premium](https://cryptoquant.com/blog/6b045e2925900016f066580b-Coinbase-Premium-Index-Explained-How-to-Read-US-Spot-Demand-for-Bitcoin) (a vendor).
