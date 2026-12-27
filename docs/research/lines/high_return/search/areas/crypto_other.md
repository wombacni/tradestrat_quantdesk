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
| co31, co32 | futures basis as a warning; carry with dated futures | co31 dropped, co32 measured only | see "Third pass" |
| co33 to co35 | data scout: implied-volatility sizing, sentiment, chain activity | needs data | see "Data scout" |
| co36 to co39 | weekend after a rising week; quarterly expiry; dominance turns; shocks | co36 a interesting, the rest dropped | see "Third pass" |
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

### co31: futures basis as a warning state            status: dropped (third pass)
- Group: carry used as risk state
- Thesis: when dated futures trade far above spot, leverage is crowded, so holding spot is more dangerous in the following weeks.
- Edge: buyers with borrowed money are forced out in falls; the holder who steps aside avoids being on their side. It stops when arbitrage money keeps the basis flat, as after 2022.
- Evidence: Schmeling, Schrimpf, Todorov, BIS WP 1087, abstract read: high carry predicts price crashes. Paper body not read. Close to funding as a warning, which the programme holds (co01 left it alone).
- Instruments: BTC and ETH spot only; weekly or daily, in or out. The futures are read, not traded.
- Data: Binance quarterly klines BTC and ETH (coin-margined from 2020-09), 1h, months to 2024-12 only; under 20 MB. Spot from the store (Bitstamp, Kraken). Terms as the archive.
- Question: after a day with annualised basis in its top fifth of the trailing year, is the next 28 days' worst fall of spot larger than otherwise, beyond what 28-day trend and volatility already say?
- Weakness: four years, two falls (May 2021, 2022) carry it.

### co32: carry with dated futures            status: measured only, blocked by access (third pass)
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

## Third pass, after the programme (27 December 2026)

**In-sample and not blind:** the programme and the first agent had read these years. Spot in USDT from the shared tables (dead coins in, token swaps split), 3 January 2018 to
31 December 2024. Nothing dated 2025 or later was opened. Variants: `p3_variants.yaml`, written before the first figure. 33 new variants, with checks 201 rows in `trials.csv`.

### Part 1: which simple loss limiter for someone who holds coins?

**None meets the whole measure of the owner. Every filter on Bitcoin cuts the loss; none is shown to earn more than Bitcoin.** 10 bp a side plus the half-spread, a day of delay. Each rule is the mean
of four books that decide at 00, 06, 12 and 18 UTC (LT37: seven weekdays). *Money half* = return at least Bitcoin's and loss at most two thirds of it. *Round trips* = positions entered
and left in one book. *Resampled* = share of histories in which the money half holds against Bitcoin / Ether / basket (blocks of three months, as the map).

| Rule | Return a year | Largest loss | Round trips; days with orders, a year | Longest flat, days | Double costs | Money half against BTC, ETH, basket | Whole measure against BTC | Resampled |
|---|---|---|---|---|---|---|---|---|
| Bitcoin held | 30% | 81% | 0 | 0 | 30% | | | |
| Ether held | 21% | 94% | 0 | 0 | 21% | | | |
| all eligible coins, equal parts | -2% | 90% | 201; 53 | 26 | -4% | | | |
| five largest held | -1% | 92% | 13; 32 | 4 | -2% | no, no, no | no | 0 / 0 / 0% |
| **a** Bitcoin above its price of 28 days ago | 39% | 68% | 15; 30 | 56 | 34% | no, no, no | no | 19 / 29 / 45% |
| **b** co09 b, BTC and ETH | 45% | 42% | 0; 26 | 0 | 45% | **yes, yes, yes** | no (round trips) | 65 / 73 / 90% |
| **c** LT36, 20 coins, sized as published | 9% | 12% | 264; 293 | 14 | 8% | no, no, yes | no | 24 / 36 / 63% |
| c' LT36 without the sizing | 26% | 48% | 264; 291 | 14 | 23% | no, yes, yes | no | 40 / 52 / 81% |
| **c' the nine breakout speeds on Bitcoin** | 31% | 45% | 11; 81 | 15 | 29% | **yes, yes, yes** | no (round trips), see below | 41 / 56 / 80% |
| **d** LT37 without the losers | 6% | 91% | 751; 51 | 26 | 2% | no, no, no | no | 0 / 0 / 0% |
| d' LT37, best fifth | 13% | 93% | 434; 50 | 26 | 5% | no, no, no | no | 0 / 0 / 0% |
| **e** Bitcoin at 60% volatility | 33% | 73% | 0; 8 | 0 | 33% | no, no, no | no | 0 / 7 / 15% |
| **f** a times e | 41% | 54% | 15; 32 | 56 | 37% | **yes, yes, yes** | no (round trips) | 37 / 51 / 68% |
| **g** five largest, own 28-day trend | 32% | 63% | 79; 118 | 35 | 27% | no, no, no | no | 14 / 26 / 46% |
| g five largest, co09 b | 30% | 52% | 10; 27 | 4 | 29% | no, yes, yes | no | 33 / 48 / 75% |
| g five largest, 60% volatility | 8% | 84% | 13; 61 | 4 | 7% | no, no, no | no | 0 / 0 / 2% |
| **g five largest, trend and volatility** | 30% | 38% | 79; 134 | 35 | 27% | no (30.27 against 30.32%), yes, yes | **misses by a hair** | 43 / 55 / 80% |

Neighbours: a with 21 days 37% and 57% loss, 35 days 48% and 60% (flat for 87 days); b on Bitcoin 42%, 44%; on Ether 44%, 44% (flat for 152 days); e at 40% 30%, 64%, at 80% 34%, 74%;
f at 40% 36%, 42%, at 80% 42%, 60%. All figures, the other holdings, single years, one-month blocks and a retail fee of 25 bp: `p3_limiters.csv`.

**What the table hides**

- **Two of the three "yes" are photo finishes.** The nine speeds beat Bitcoin's return by 0.4 points and miss it at double costs or a day later; f's loss of 54.0% stands against a limit of 54.1% and misses it at double costs. Only co09 b has room, and it owes it to its start (below).
- **The resampled column flatters every rule.** It mixes the finished months, in which the rule had already left in 2018 and 2022. Rules *run again* on resampled prices (1,000 histories) meet the money half
  against Bitcoin far less often. This reconciles the 65% of co09 b with the first agent's 1 to 17%.

| Rules run again | a | e | f | nine speeds on BTC | co09 b | co09 b on BTC |
|---|---|---|---|---|---|---|
| both halves, blocks of 1 / 3 / 12 months | 11 / 9 / 4% | 0 / 0 / 0% | 19 / 18 / 11% | **28 / 39 / 40%** | 18 / 23 / 27% | 16 / 23 / 31% |
| return half, 3 months | 52% | 58% | 54% | 43% | 39% | 38% |
| loss half, 3 months | 12% | 0% | 26% | **83%** | 54% | 61% |

- **The start matters most.** January 2018 lies just after a peak. From ten later half-yearly starts (July 2018 to January 2023) the money half against Bitcoin holds in 4 of 10 for a, 2 for co09 b, 1 for co09 b on Bitcoin
  and **0 for every other rule** tested (nine speeds, f, e, LT36, all of g). The losses stay small (f 47% against 77%, nine speeds 45%); the return falls short, by little for f (50 against 51% from July 2018, 65 against 71% from January 2019).
- **Without 2018 and 2022 no rule earns as much as Bitcoin** (134% a year; the best, a at 35 days, 116%). As before: two events.
- **No rule beats the plain trend a in return.** Paired differences have t between -0.6 and 0.3. The loss is smaller than a's in 87 to 100% of histories (g with trend alone: 50%).
- **Against Bitcoin at the same average exposure** (nine speeds: 40% invested) holding made 18% with a loss of 45%, the rule 31% with 45%. So the rule does not lose less than *holding less*; it earned more for it, with t 1.6.
  Alpha on Bitcoin: a t 1.5, f 2.0, co09 b 2.3, LT36 1.9, g with trend and volatility 1.7. On Bitcoin *and* its trend nothing planned as a main form reaches 2 (co09 b 1.9, f 1.8). The one neighbour above it is f at 40% (2.1). 21 rules were tried.
- **Why volatility sizing is the map's yardstick:** calm weeks follow calm weeks, so any rule that leaves in wild times looks good against plain holding. Alone it does not help here: loss 73%. Bitcoin's bear markets were slow, not only wild. On top of the trend it takes 14 points off the loss at no cost in return.
- **LT37 is dead on these coins** (T2 had said so): the basket with fewer losers is still the basket. **LT36 as published** keeps its promise (loss 12%, Sharpe 1.06) but holds 8% in coins: no answer to the owner's aim.
- **Luck of the date:** single books of a differ from 33 to 43% a year by the hour alone; with one decision a week from 33 to 51% by weekday, loss 62% for the mix and up to 70% for one. Use parts.
- **A day later** changes little (f 38%, nine speeds 30%, g with trend and volatility 29%).
- **Bitstamp, February 2016 to 2017:** every rule trailed Bitcoin (237 to 343% a year against 554%) and lost 27 to 34% against 35%.

**Order of preference:** *the nine breakout speeds on Bitcoin.* It is published, needs no chosen length, is never flat for more than 15 days, and holds the loss half best when run again. *Second:* f. The nine speeds are nine small positions; counted one by one they
are left 71 times a year, so on that reading the rule meets all four conditions in 2018 to 2024. That is generous: it is one coin, a neighbour and not the main form of c, and half a coin flip on return. co09 b keeps its place as "risk reduction"; its best figure is its start date.

### Part 2: the basis of the dated futures

**co31, dropped: a high basis was no warning.** Coin-margined quarterly futures from June 2020, nearest contract with at least 30 days left, against spot in dollars, mean of 7 days; high = top fifth of its last year; judged from December 2020 (Bitcoin) and January 2021 (Ether).

| After a high basis against other days | Bitcoin | Ether |
|---|---|---|
| next 7 days | 1.7 against 0.9% | 2.0 against 0.7% |
| next 28 days | 5.8 against 3.4% | 8.7 against 1.9% |
| worst fall within 28 days | -8.2 against -9.6% | -7.5 against -12.8% (difference 5.3 points, 1.0 to 9.6) |
| trend a, then with "out while the basis is high" | 52%, loss 49%, then **16%, 49%** (t -2.1) | 26%, 50%, then **16%, 49%** |

- The sign is the wrong way round: the basis is high in bull markets, so it is trend in another form. It was never high in 2022, the year that mattered. Beside 28-day return and volatility a higher basis goes with somewhat deeper falls in Bitcoin (t -2.1) and not in Ether (-0.3).
  13 and 15 spells only. This does not refute the published link to crashes; it is useless as a gate here.

**co32, a measurement only (carry is blocked for the owner):**
- Mean yearly basis of Bitcoin 2020 to 2024: 10, 16, 2, 6, 12%; of Ether 12, 16, 0, 5, 12%.
- Spot long and the future short, rolled with 30 days left, after costs, per dollar of spot: Bitcoin 5.9% a year (13.1, 3.0, 0.2, 12.1% in 2021 to 2024), Ether 5.8% (12.2, 1.4, -0.7, 11.7%). T-bills paid 0, 2.0, 5.1 and 4.6%.
- On the way it was up to 12% (Bitcoin) and 17% (Ether) under water when the basis widened, before margin. It beat T-bills clearly in 2021 and 2024 only.

### Part 3: new ideas of hours to days

| Id | Rule (half BTC, half ETH unless said) | Gross, net a trade | Trades | Verdict |
|---|---|---|---|---|
| **co36 a** | bought Friday 21 UTC after a rising week, sold Monday 00 UTC | **97, 76 bp** (t 3.3) | 187 | **interesting, not proven** |
| co36 b | the same after a falling week | 32, 11 bp (t 1.1) | 178 | dropped |
| co36 c | Monday 00 to 12 UTC after a rising week | -3, -24 bp | 203 | dropped |
| co37 | days around quarterly expiry | not looked at | 28 | dropped by arithmetic: only 3 points an event could be seen |
| co38 a, b | 20 large coins or Bitcoin, by whichever is ahead of its 10- or 20-day mean | 25%, 39% a year, loss 86%, 83% | 350 to 520 a year | dropped (t 0.1, 1.0 on Bitcoin) |
| co38 c | a, and out in Bitcoin's downtrend | 49%, loss 69%; 35% at double costs | 370 a year | dropped: t 1.1 beyond plain trend |
| co39 a | 48 hours after a jump of 1.5 usual days | 68, 47 bp (t 2.6) | 512 | dropped: beside the 28-day trend the jump adds -34 and -15 bp |
| co39 b, c | 48 hours after a fall; only in an uptrend | 7, -14 bp; 18, -3 bp | 406; 180 | dropped, no rebound |

### co36 a: the weekend after a rising week            status: screened, interesting
- Group: short momentum, clock. Thesis: private buyers have time at the weekend and buy what rose; professional sellers and the funds are away. Who pays: whoever sells to them. It would stop if weekend trading became professional. No study was read.
- Screen: 20% a year after costs, money at work in 15% of the time, largest loss 32%, Sharpe 0.94, 27 trades a year, 44 bp a trade left at a retail fee of 25 bp. Alpha on Bitcoin and its trend 15% a year, t 2.0. Signal of 18 UTC, bought 21 UTC.
- For it: the same sign in Bitcoin on Bitstamp 2015 to 2017 (120 against -60 bp, difference t 2.8) and in 20 other coins (96 against 7 bp, t 1.8). It stands three hours later (69 bp).
- Against it: **the difference to falling weeks has t 1.6 only**, and any weekend made 66 bp. Beside the 28-day trend the week adds 48 bp (t 1.1). Bitcoin alone 51 bp (t 1.9). 2020 made 5 bp, 2022 lost 41. Without its five best weekends 63 bp.
  Weeks that end on Sunday do as well (100 bp), on Friday or Saturday nothing. It is the best of nine new variants, and its return is below Bitcoin's. The longest time out was 82 days.
- Next step: it is the only item here that is *unseen* in 2025 and 2026 as far as this desk knows. See below.

### What a pre-registered test could settle

| | Nine speeds on Bitcoin | co36 a |
|---|---|---|
| Owner's week | one coin on the paper account, a look a day at a fixed hour, orders on about 80 days a year, each a ninth of the money or more; from a few hundred euros | one look on Friday evening, in about every second week two purchases, two sales at Sunday midnight UTC as timed orders; from a few hundred euros |
| Costs | 28% a year at 25 bp a side instead of 31% | 44 bp a trade instead of 76 |
| Locked years | 24 months. Trend on Bitcoin in 2025 and 2026 is partly known to have lost: a check, no proof | 103 weekends, about 53 trades, not seen |
| Expected t | alpha on Bitcoin about 0.9 (alpha of 7 years scaled); in resampled 24 months 0.5 on average, above 1.65 in 12% | about 1.7 if all of the 97 bp is true, 0.9 if half is |
| What it could settle | only whether the rule broke, and the loss half. The money half would hold by chance: the resampled 24 months meet it in 46%, and *simply holding 40% in Bitcoin* meets it in 38% | whether the gross gain has the right sign; not its size, and not that it beats any weekend |

- **My choice: neither read now.** Two years cannot tell a loss limiter from holding less Bitcoin. If the owner wants something running, the nine speeds go on paper beside two yardsticks: 40% Bitcoin held and the plain 28-day trend. The question would be the loss, not the return.
- If one read is ordered, co36 a is the better use of the locked data: one line, fixed as written, one-sided on rising minus falling weekends, with a power below one half stated in advance. The token-swap scan is not needed for Bitcoin and Ether.
- Whether the owner may use Alpaca's coin trading is still not checked.

### For the next agent
1. The limiter question is answered as far as these seven years can answer it. More rules on Bitcoin's price will differ by start date, not by skill.
2. Always run the rule again on resampled prices. Resampling finished returns gave two to three times the share for co09 b.
3. Code: `p3_cache.py` (table in scratch, 20 seconds), `p3_lib.py` (books in parts), `p3_limiters.py`, `p3_checks.py`, `p3_basis.py`, `p3_new.py`, `p3_weekend.py`. Five Bitcoin rules were computed a second time with separate daily arithmetic: loss and return agree within 1.5 points. Prices, volumes and eligibility
   after June 2021 replaced by noise moved no earlier target.
4. Limits: spot alone sets the size class behind one filter against made volume; idle USDT earns nothing; no impact; the parts are averaged daily without a cost.

## Fourth pass: the models' information among large coins, and patient execution (27 December 2026)

**Nothing is left that meets the owner's measure or clearly beats Bitcoin after costs, so no test on 2025 and 2026 is proposed.** The trees' information does exist among large coins, as strong as among small ones. It
improves a basket that itself falls far behind Bitcoin. Waiting orders save nothing at equal fees.

**In-sample and not blind:** three passes and the programme had read these years. Decisions from 2022 to 2024 (the only years with forecasts), trend from 2018. Nothing dated 2025 or later was read and nothing was refitted.
The tables in the store load: the shared check finds no unlisted price jump, hourly or five-minute. Variants: `p4_variants.yaml`, written before the first figure. 273 rows in `trials.csv`.

### 1. Is there skill among large coins? Yes, before costs

Best less worst third by the forecast, freed from volatility and beta, return net of beta, 24 hours, bp a day, mean of six decision hours. Intervals from calendar months drawn again.

| Rank by turnover | Trees (M1) | Network (M2) | Mix (M3) | Ridge (M0) |
|---|---|---|---|---|
| **1 to 10** | **34 (17 to 52)** | 6 (-14 to 24) | 34 (17 to 52) | 27 (10 to 45) |
| **1 to 20** | **38 (27 to 50)** | 16 (2 to 28) | 38 (26 to 51) | 26 (14 to 39) |
| 21 to 60 | 27 (19 to 36) | 19 (9 to 28) | 28 (17 to 38) | 10 (-2 to 21) |
| beyond 60 | 34 (18 to 56) | 30 (15 to 46) | 31 (15 to 49) | 13 (2 to 25) |

- Chain check: all coins by fifths at 00 UTC give 37.4 bp (the run: 37.7).
- The trees among the 20 largest: 24, 58 and 30 bp in 2022, 2023 and 2024. About half of it is avoiding the worst third.

### The three books

Six books (decided at 00, 04 ... 20 UTC, traded an hour later), 10 bp a side plus the half-spread. "Basket" = the same coins in equal parts, same rule and costs. Trees only; the other models: `p4_books.csv`.

| Book | Return a year | Largest loss | Positions left a year | Against its basket, bp a day | At double costs: return; against basket | Against Bitcoin, bp a day |
|---|---|---|---|---|---|---|
| **Bitcoin held** | **26%** | **67%** | 0 | | 26% | |
| 10 largest, equal parts | -14% | 85% | 63 | | -17% | -6.7 (-22 to 7) |
| 20 largest, equal parts | -33% | 86% | 142 | | -35% | -13.0 (-26 to -1) |
| a: 10, best third doubled | -8% | 85% | 63 | 1.9 (0.1 to 3.8) | -14%; 0.7 | -4.8 (-21 to 9) |
| a: 20, best third doubled | -26% | 84% | 142 | 3.0 (1.3 to 4.6) | -32%; 1.1 | -10.0 (-22 to 2) |
| a: 20, best third alone | -0.4% | 81% | 926 | **10.8 (5.7 to 16.1)** | -24%; 3.9 (-1.3 to 9.2) | -2.2 (-14 to 10) |
| b: 70% Bitcoin, 30% best of 20 | 19% | 71% | 854 | 2.3 (0.2 to 4.4) | 11%; 0.5 | -0.9 (-4.6 to 2.9) |
| **b: 70% Bitcoin, 30% best of 10** | **26%** | **70%** | 410 | 2.5 (0.3 to 4.8) | 17%; 0.7 | 0.5 (-3.9 to 4.8) |
| c: 10 without the worst third | 9% | 82% | 445 | 6.5 (2.0 to 11.2) | -9%; 2.4 | -0.3 (-15 to 13) |
| c: 20 without the worst third | -8% | 81% | 1,035 | **8.7 (5.0 to 12.8)** | -26%; 3.5 (-0.3 to 7.5) | -4.3 (-17 to 9) |

- **Owner's measure: failed by every book, in every model, at both costs.** The loss half would need 45%; the best book of any model has 68%. It held in none of 2,000 resampled histories, and from none of ten quarterly starts in the four books checked. A book that is always
  invested in coins could not have met it in 2022: this part was decided by the design, not by the model.
- **The universe problem is not "small coins" but "not Bitcoin".** Large coins also fell as a group against Bitcoin: 7 to 13 bp a day. The model wins back 2 to 11.
- **The one tie with Bitcoin is not skill.** b with 10 coins makes 25.8% against 25.7%, loses more, and has an alpha on Bitcoin of 0.2 bp a day (t 0.1). It leads from all ten starts, by 0.1 to 52 points a year, but the same
  mix *without* the model leads from one of them only, so the model helps, too little to tell from luck (p 0.41). Without its best month (November 2024) it is behind; at double costs it leads from four starts.
- **What is solid is the gain over the basket.** "20, best third alone" and "20 without the worst third": alpha t 3.8 and 4.3, 9.9 and 7.9 bp without the best month, 72 and 78% of months up, none of 100 copies with the forecasts moved in time as good.
  At double costs the gain is no longer clear for the trees; of all models only the mix without its worst third of 20 keeps one (5.4 bp, 0.8 to 9.9).
- **It dies quickly and needs cheap trades:** 8.1 and 7.1 bp when traded four hours later, 2.3 and 3.2 a day later; at 25 bp a side 2.1 and 2.2 bp (p 0.22, 0.13), with a return of -30% a year for both.

### 2. Do waiting orders change the verdict? No

A purchase waits at the last five-minute close less the half-spread (the bid proxy), a sale mirrored. It is filled when a later bar trades beyond the limit by a price step or 1 bp. Small orders, always whole. Bars, not order books.
Fees: *10/10* = 10 bp waiting and taking (the plan's figure for the archive venue, so only the spread can be saved); *15/25* = Alpaca's lowest tier (`docs.alpaca.markets/docs/crypto-fees`, read today).

| Per side, bp | Trees, 30 min | Trees, 2 h | Trend, 30 min | Trend, 2 h |
|---|---|---|---|---|
| filled | 88% | 93% | 89% | 94% |
| half-spread not paid | +2.3 | +2.5 | +2.4 | +2.6 |
| better price of the filled orders | +1.9 | +2.3 | +2.0 | +2.3 |
| **price that ran away from the unfilled ones** | **-9.0** | **-10.4** | **-9.8** | **-9.7** |
| **sum: patient, then taker, against taking at once** | **-4.7** | **-5.5** | **-5.4** | **-4.9** |

**The adverse selection, measured directly** (trees, 30 minutes; next 24 hours in the order's direction): filled orders +1 bp, unfilled +87 bp (difference -127 to -45). The whole gap arises *during* the wait. After it, both groups do alike (11 and 14 bp).
For the trend rule the gap has the same sign but is not clear (-8 against +50 bp).

| | Cost of a round trip, 10/10 | Book, a year | Against taking, bp a day | Cost, 15/25 | Book, a year |
|---|---|---|---|---|---|
| **Trees, 24 hours:** taker | 26 bp | -12% | | 56 bp | -42% |
| patient 30 min, then taker | 35 | -23% | -3.6 (-4.2 to -3.1) | 48 | -35% |
| maker only, 30 min | 16 | -19% | -2.8 (-5.7 to -0.1) | 26 | -28% |
| maker only, 2 h | 15 | -18% | -2.2 (-4.2 to -0.4) | 25 | -27% |
| **Trend, 28 days:** taker | 26 | 24.3% | | 56 | 20.0% |
| patient 30 min, then taker | 36 | 22.7% | -0.3 (-0.5 to -0.2) | 49 | 21.0% |
| maker only, 30 min | 15 | 24.2% | 0.0 (-0.5 to 0.5) | 25 | 22.9% |
| maker only, 2 h | 15 | 24.6% | 0.1 (-0.3 to 0.5) | 25 | 23.2% |

- **"Maker only" looks cheap and is not.** Its round trip costs 10 bp less, but the missed purchases are those that rise and the missed sales those that fall. For the trees that costs more than it saves.
- **Against its size class the trees' book gains 7.5 bp a day as taker, 8.0 and 8.3 as maker only, 3.9 and 3.3 with the taker at the end.** The small lead of maker only was not tested. The loss above is mostly the market's own move while an order waits, which this reading leaves out.
- **At Alpaca's fees waiting does help, by the fee difference alone** (3 to 6 bp a day for the trees, 0.2 to 0.7 for the trend). The trees' gain over their class is then -1 to 5 bp, never clear of chance on both sides, and the book still loses 27% a year or more.
  The spreads are those of the archive venue; Alpaca's own are not known here and are probably wider.
- **The trend rule is insensitive:** 24 against 24%, largest loss 35 to 37%.
- *A limit at the last close* (2 hours) lies between the two: -3.3 bp a side for both books.

**A correction made after the first figures.** I first used the shared layer's rule that the first five-minute bar never fills. It leaves the limit at an old price while the market moves, then "fills" it there although the market is already better:
filled orders lost another 24 bp within the wait. That form gave -16 to -20 bp a side. The table counts every later bar, as this pass was worded. All forms are logged (`*_skip.csv`).
The models' report used the same shared rule for its line "waiting orders do not help"; its size is probably overstated, its sign stands here.
**The other bound:** if a trade *at* the limit already filled the order, waiting would cost 0.6 and 1.0 bp a side for the trees and 2.6 and 1.6 for the trend (bid proxy); a limit at the last close would save 0.4 and 0.3. Even the optimistic form saves next to nothing at equal fees.

### Verdict and what a locked read could settle

- **Skill among large coins: shown before costs, in-sample. A strategy: no.** Q1 and N28 are both dropped as routes to a book the owner could hold.
- **No frozen form is written,** since nothing passed. For the record: 24 months would show the trees' gain over the basket of 20 (8.7 bp) with an expected t near 3.5 if it is all true and 1.8 if half is. That would prove a ranking, at costs the owner
  does not have, inside a basket that lost to Bitcoin. It is not worth the read.
- **For the next agent:** do not look for a cheaper way to trade this ranking. It could pay only inside a book that has another reason to hold large coins and pays about 10 bp a side; none is known here.
- **Limits:** three years, one exchange; the measure of size is spot turnover; class, beta and volatility come from the recheck of the models (own code, agrees with the run); filled sales are taken to pay for purchases of the same wait; no order book, no queue.
- **Code:** `p4_cache.py` (tables in scratch, under a minute), `p4_large.py`, `p4_execution.py`, `p4_checks.py`. Chain checks: taker book of the trees 7.5 bp over its class (run 7.6), trend 24.3% with a loss of 34.6% (map 24%, 35%).

### 3. One more look: the ranking behind Bitcoin's trend

**The gated ranking beats the gated basket clearly, but it misses both halves of the owner's money measure and earns less than Bitcoin. No test is proposed and no frozen form is written.**

The combination was thought of after both halves had been seen. Form (`q3_gate` in `p4_variants.yaml`, written before any figure): the trees' best third of the 20 largest coins, held only while Bitcoin is above its price of 28 days ago, else cash.
Six daily tranches; the ranking is one hour old at the trade, the gate at least a day, as in the third pass. 19 further rows in `trials.csv`; figures in `p4_gate.csv`.

| 2022 to 2024, after costs | Return a year | Largest loss | Positions left a year | Longest flat, days | Owner's measure | Money half, resampled (blocks of 1 / 3 months) | Ten later starts: return / loss / both | At double costs |
|---|---|---|---|---|---|---|---|---|
| Bitcoin held | 26% | 67% | 0 | 0 | | | | 26% |
| **Gated best third of 20** | **16%** | **58%** | 571 | 56 | **no** | 4 / 4% | 1 / 0 / 0 | -2%, loss 66% |
| Bitcoin, same gate | 20% | 44% | 15 | 56 | no (return, round trips) | 23 / 24% | 0 / 1 / 0 | 16%, 46% |
| 20 largest, same gate | -14% | 69% | 380 | 56 | no | 1 / 1% | 0 / 0 / 0 | -18%, 71% |
| Best third, no gate | -0.4% | 81% | 926 | 0 | no | 0 / 0% | 2 / 0 / 0 | -24%, 86% |

- **The figure that matters:** gated best third less gated basket, **7.9 bp a day (3.6 to 12.4)**, alpha t 3.8; 7.0 without the best month; 3, 14 and 6 bp in 2022, 2023 and 2024. At double costs 4.6 (0.6 to 8.9). The ranking works behind the gate too.
- **It still does not pay.** Against Bitcoin held -2.4 bp a day (-17 to 13). Against *Bitcoin behind the same gate* 1.0 (-8 to 12), alpha t -0.1: the ranking only makes up for what large coins lose to Bitcoin.
- **The loss half fails by far:** 58% against a limit of 45%. The gate cuts Bitcoin's loss to 44%, but in 2022 the coins lost 52% even behind it (Bitcoin gated: 41%).
- **Years:** -52, +169 and +21%; Bitcoin -65, +156 and +121%. Without its best month (November 2024) the rule makes -3% a year.
- **Neighbours, a measure of luck only:**

| | Return, largest loss | Against its gated basket, bp a day | At double costs |
|---|---|---|---|
| **10 coins** | **45%, 49%** | 7.3 (1.4 to 14.0) | 24%, 59% |
| best quarter | 16%, 61% | 8.0 | 0%, 68% |
| 21 days | 3%, 64% | 7.6 | -13%, 67% |
| 56 days (flat for 94 days) | 20%, 61% | 6.8 | 2%, 65% |

- **The 10-coin neighbour must not be promoted.** It is the best of five forms, misses the loss limit too (49 against 45%), and is not shown to beat Bitcoin held (p 0.30) or gated (p 0.06). At double costs it trails Bitcoin. The gain over the basket is steady across all five; the return ranges from 3 to 45%, so the level is luck of the form.
- **Limits:** one bear and one bull market. The resampled shares draw finished returns, which flatters gated rules (third pass). Later starts are cut from the running books, by quarter. Bitcoin's gated book differs little from the third pass's own (21%, 44%).
- *Code:* `p4_gate.py`, with a check that the gate is always at least 24 hours old at the trade.
