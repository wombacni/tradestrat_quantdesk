# Chart engine: how to make it more advanced, and what order-book data is free

25 December 2026. Literature and web research on the owner's question. No price was read, nothing was run, **nothing here
is started**. Every item would need the owner's word and its own plan. (mine) marks my judgement or arithmetic; the rest is
what a source says. Section 9 says how each was read. Companion: note 11.

## 1. Verdict

- **The effect is real in the literature, but it sits in the wrong place for us:** very small stocks, one week, very high turnover.
- **It has faded.** The latest study of the original model finds losses after costs in large stocks for 2019 to 2023.
- **What the networks see is mostly temporary selling pressure that partly reverses.** So the owner is right that the balance
  of buyers and sellers matters. The sign is usually the opposite of a breakout.
- **A more complex network is not the missing piece.** More independent history, truly signed order flow and slower, cheaper
  trading are (mine).
- **No direction below has more than about one chance in ten of a tradable result** (mine).

## 2. What the evidence says

**Charts and networks**

- Jiang, Kelly and Xiu (2023), tested on 2001 to 2019: weekly Sharpe ratio 7.2 with equal weights, 1.4 to 1.7 weighted by
  company size, about 700% turnover a month, before costs.
- Kaczmarek and Pukthuanthong (2026): the equal-weight figure falls from 10.97 (2001 to 2005) to 3.34 (2019 to 2023). Most of
  the rest is in microcaps. Retraining on recent years does not bring it back.
- An outside replication on Russell 1000 and 3000 stocks (Divecha, not reviewed) first showed large gains. With penny stocks and
  an averaging error fixed, the plain signal earned about zero at 8 basis points. Five-day reversal forecast better.
- On the other side, Guan, Li and Si find a Sharpe of 3.7 for 2020 to 2024, also without the first day. It is equal-weighted and
  I found no cost figure. They describe the network as a refined detector of short-term reversal. Drawing levels such as the
  52-week high into the picture made it worse.

**The "market memory" (candidate 2 of note 11) has now been tested by others.** Chen, Liu, Wu and Zhou (November 2026) look up
the most similar past charts and average what followed.

| Their result, 2001 to 2025 | Figure |
|---|---|
| Sharpe with equal weights, before and after costs | 6.4 and 4.1 (picture network before costs: 4.5) |
| Sharpe with capped size weights, before and after costs | 2.4 and **0.01** |
| Capped weights by period, before costs | 4.1 (2001 to 2009), 2.6, **0.66** (2018 to 2025) |
| Best minus worst fifth a year: most and least liquid stocks | 11% and 135% |

A look-up that never saw returns was much weaker. The gain came from fitting it to later returns.

**Pre-training and foundation models**

- Rahimikia, Ni and Wang (2025): ready-made models (Chronos, TimesFM) are worse than boosted trees on daily stock returns.
  Training from scratch on financial data helps. Artificial series helped about as much, so the gain is hardly market
  knowledge (mine). All versions lose at 40 basis points.
- Upadhyay (2026), pre-registered, index futures: none of 160 combinations beat "no change".
- For Kronos, trained on candles, I found no independent result after costs.

**Order flow from trades alone**

- Signing single trades is more accurate than bulk volume classification (Chakrabarty and others 2015). One-minute bars allow
  only the bulk kind. VPIN, built on it, is said to forecast volatility only through its own errors (Andersen, Bondarenko).
- Daily imbalance predicts the next day (Chordia, Subrahmanyam 2004). Over a week, what follows an imbalance in retail trades is
  the unwinding of institutional price pressure (Barardehi and others 2022).
- Volume cuts both ways: moves from risk-sharing trades reverse, moves from informed trades go on (Llorente and others 2002).
- **Levels are real, but short.** Stop-loss clusters speed up currency trends for hours, not days (Osler 2002). Support and
  resistance coincide with depth in the book (Kavajecz, Odders-White 2004).
- **I found no study showing that a consolidation breaks in the direction of accumulated signed volume.**

**Patterns and technical rules**

- Lo, Mamaysky and Wang (2000): patterns carry some information. The abstract claims no trading profit.
- Bajgrowicz and Scaillet (2012), Dow Jones since 1897: nobody could have picked the good rules in advance, and low costs
  cancel even the in-sample gains.
- What holds up better is slow, such as momentum of gradual winners (Goyal and others, international). For the 52-week high I
  found no clean recent US figure.

## 3. What the null results of stage 1 mean

**They are about what careful studies predict** (mine).

- In the two fifths of stocks that are easiest to trade, the look-up study earns 14% and 21% a year between best and worst fifth.
  Half of that is 0.13 to 0.20 points a week for the buying side, and much has faded since.
- Our top tenths paid 0.14 to 0.17 points a week in costs. So about zero was to be expected.
- We could not have seen it: L1 needed about 0.3 points a week, and the planted effects were 0.5% or more.
- Ridge in front also fits. With many weak signals ridge beats "no forecast", lasso does not (Shen, Xiu 2025).
- Our lower returns after a broken resistance and after leads on heavy trading point the same way as the pressure story. They
  are observations and need fresh data.

## 4. Directions, ranked

Chances are mine: of a tradable result after costs, and of a clear answer.

| | Direction | Tradable | Clear answer |
|---|---|---|---|
| 1 | The engine in crypto, with true signed volume | 8% to 10% | high |
| 2 | Longer clean US history, one look-up model | 5% to 8% | very high |
| 3 | Price pressure instead of breakouts | 5% | medium |
| 4 | Slow, cost-aware mix, shrunk towards ridge | 5% | medium |
| 5 | A helper for trades already decided | 20%, a few basis points | medium |
| 6 | A "no trade" gate | nothing alone | high |

**1. Crypto.** *Build:* ridge first, then the engine, on 50 to 100 liquid coins, horizons of 4 hours to 20 days. *Why:* Binance's free
candles state the aggressive buy volume, so nothing is guessed. A student replication of the picture network on 662 coins, dead ones
included, reports a Sharpe of 1.09 before and 0.71 after 50 basis points a side (20-day holding, 2021 to mid-2026). Daily order
flow predicted coins in 2020 to 2022 (Anastasopoulos and others). *Against:* most of that profit came from selling short;
gains sit in small coins and complexity adds little (Cakici and others 2024); a known trend factor fell from a Sharpe of
2.08 to 0.01 once its errors were fixed (Wang, Pang 2026). *Test:* liquid coins, last two years locked (Bitcoin and Ether are not blind),
trend and reversal as baselines, buying side alone.

**2. Longer history.** *Build:* daily prices with dead companies. Norgate lists them from 1990, with past index members, for USD 630 a year;
its updater is said to need Windows. Train on the early 1990s, test once on 1995 to 2016. *Why:* many more weeks
without opening the locked years. With 1,100 weeks instead of 150 the smallest visible gain of a top tenth falls from about
0.30 to 0.11 points a week (mine). *Against:* the effect faded, so 2010 to 2016 must pass alone. *Needs:* the laptop, some days (mine).

**3. Price pressure.** *Build:* signed volume from minute bars, late-session share, earnings days left out; forecast the way back over 5 to
40 sessions; buy after forced selling. *Why:* Chen, Barardehi, and Dai and others (2024), who find reversal for
months in rarely traded stocks, not only in the smallest. *Against:* `resid_reversal_sp500`, `sector_rel_reversal_conditioned` and
`short_term_mix` failed. New are the signed flow and the smaller stocks. *Test:* it must beat plain reversal, not zero.

**4. Slow mix.** *Build:* 21 to 63 sessions, a blend in which the engine starts at zero weight, a wide holding band, small spreads only.
*Why:* one-month models earned about nothing after costs since 2004, longer targets did better (Blitz and others 2023); few
signals above 50% turnover a month survive (Novy-Marx, Velikov 2016). *Against:* `short_term_mix` followed this recipe: rank correlation 0.001.

**5. Helper.** When a book must buy anyway, the engine says today or tomorrow, limit order or closing auction. That adds no turnover.
Ten full turns a year at 3 basis points are 0.3 points a year (mine). Small, but the natural use of weak short forecasts (mine).

**6. Gate.** In one ranker uncertainty rose with signal strength, so sizing by it hurt, while a gate on the whole strategy helped
(Sanderink 2026). Only after something passes.

**What to expect.** Da, Nagel and Xiu (2024): the best feasible stock portfolios of 1965 to 2020 had a Sharpe below 0.7, although perfect knowledge
would have given more than 4.8. After costs, 0.2 to 0.4 would be good (mine).

## 5. Advanced designs, one by one

| Design | Evidence | Here (mine) |
|---|---|---|
| Attention across stocks | smaller pricing errors (Kelly and others 2025); no cost figure read | no: too few weeks |
| Graphs of firms | customer momentum no longer significant after its discovery (Pinchuk 2023) | no |
| Experts by regime | no convincing study found | no: five years hold few regimes |
| Quantiles, conformal bands | calibration, not returns | later |
| Meta-labelling | a replication: it filters and amplifies an existing edge, it creates none | after a pass |
| Ranking losses | about three times the Sharpe in a momentum demonstration (Poh and others 2020); costs not seen | cheap, try once |
| Averaging seeds and windows | best at 3 of 8 horizons; more history did not always help (Chalvatzis 2026) | keep |
| Shrinking towards ridge | Shen, Xiu 2025 | yes, as default |
| Very many parameters | disputed; can rebuild volatility-timed momentum (Nagel 2025) | no |

## 6. Free order-book data

"Own" means the provider's page was read, "others" that only third parties describe it.

| Source | What | Since | Terms and size | Read |
|---|---|---|---|---|
| **Binance archive** | trades, candles with aggressive buy volume; futures depth in 12 bands (0.2% to 5%) every 30 seconds | 2017; bands 2023 | own research and own trading allowed, scripts within limits, no redistribution | own; bands, dates: others |
| **OKX** | book by price level, trades | March 2023; trades Sept 2021 | no terms shown | own |
| **Bybit** | book, 500 levels, 200 since Aug 2025 | Jan 2023 | about 300 MB a day for Bitcoin | others; own page silent |
| **Kraken** | every trade with its side, no book | start of each pair | free files | own |
| **Hyperliquid** | book snapshots, fills | 2023 | reader pays transfer; monthly, gaps | own; start: others |
| **Tardis.dev** | full books of many venues | varies | **first day of each month free, no key** | own |
| CryptoHFTData | hourly book files | June 2025 | free; no licence or operator named | own |
| **Nasdaq ITCH samples** | every order, all Nasdaq stocks | about 20 days, 2019 to 2026 | 3.5 to 18 GB a day; no terms shown | own |
| **IEX HIST** | book of the IEX venue only | last 12 months (2017 notice) | free, no account; about 3 GB a day | own; size: others |
| **Alpaca** | best bid and ask, US stocks, no depth | 2016 | free if older than 15 minutes; 200 calls a minute | own |
| **Databento** | full Nasdaq and CME books | varies | pay by volume | own |
| LOBSTER, FI-2010 | samples; five Finnish stocks, ten days of 2010 | | academic; CC BY 4.0 | others |

- **Paid, closed or not confirmed:** CME (samples and a little free history), Kaiko, CoinDesk Data (free plan reportedly closed), Polygon, now
  Massive (quotes in the free plan not confirmed). Deutsche Börse's public set held one-minute trades and is no longer
  maintained. For Coinbase, Deribit and dYdX I found no free book archive. BitMEX's archive address leads to its home page.
- **USD 25 at Databento** buys about 2.4 months of best bid and ask of the S&P 500 future, or 6 to 7 months of trades in 199 Nasdaq
  stocks (mine, a fifth of its USD 125 examples). A cost query is free.
- **Nothing from these archives may go into this public repository.**

**What the literature finds**

- Order-flow imbalance explains the price move of the *same* moment (Cont, Kukanov, Stoikov 2014). As a forecast it fades within
  minutes, its out-of-sample fit was negative, and costs were not deducted (Cont, Cucuringu, Zhang 2023).
- DeepLOB (2019) reported stable accuracy. Of 15 deep models all dropped clearly on new data (Prata and others 2023). High accuracy does not
  mean usable signals (Briola and others 2025).
- Crypto: one small replication finds 0.04 to 0.3 basis points against a fee of 5. Known wallets on Hyperliquid improve forecasts for
  seconds, half a minute at most (Zhai 2026). Imbalance at quarter-hour openings predicts 4 to 12 hours; no result after costs (Kim, Hansen 2026).
- **So the resting book speaks about seconds. For hours and days the evidence is on signed trades** (mine). Without a machine next to
  the exchange only the second is usable.

**Fees read:** Kraken futures 2 basis points for waiting and 5 for immediate orders; Kraken spot 40 and 80 in the smallest class; Alpaca
coins 15 and 25. I did not check whether the owner may use these venues or products.

**Four ideas, ranked** (chances mine)

1. **Signed trades plus depth bands, 4 hours to 5 days.** Direction 1 on the free Binance files, about 50 coins. Some tens of GB; ridge in minutes,
   a small network overnight. Charge 5 basis points a side and double. **8%.**
2. **Do levels attract, hold or break?** The owner's hypothesis itself: the price nears an unusually large resting order; what follows
   in 15 minutes to one day, against a level without one? OKX or Bybit, two or three coins, about 100 GB a year for Bitcoin, cut to one-minute
   summaries. Same futures fees. Tradable **3%**, but the best chance of a clear answer.
3. **Is the sign of a minute bar right?** About USD 25 of Nasdaq trades with their true side, against the sign guessed from minute bars. A few GB, one
   evening. No strategy (**0%**); it decides whether direction 3 is worth starting.
4. **Limit order or closing auction?** Alpaca's bid and ask sizes at 15:30 to 15:40, for stock books that trade anyway. A few GB. **20%** for a saving of 1 to 3
   basis points; no source of return.

## 7. Testing without fooling ourselves

- **Plant the effect the literature reports,** about 0.1 points a week. If the design cannot see it, do not run it.
- **Replicate instead of slicing.** Combinatorial purged cross-validation beat walk-forward against overfitting on made-up markets (Arian and
  others 2024). It adds no new weeks (mine): use it to choose settings, never for the verdict.
- **Count every trial.** By the false strategy theorem the best of 91 worthless, independent strategies shows a yearly Sharpe of
  about 1.1 over five years (mine).
- **Baselines are five-day reversal and ridge,** as a paired difference.
- **Always show** large stocks alone, the buying side alone, a day of delay, and the last third of the period.
- **Artificial data** checks the machine. It is never evidence.

## 8. What not to do

- Bigger networks on the same five years: answered twice here.
- Ready-made time-series models for returns.
- Buying breakouts on accumulated volume: no source, and our own figures point the other way.
- Trading order-book signals of seconds.
- Moving to microcaps because the published numbers are there. So are the costs.
- Reading 2022 to 2026 "just to look".

## 9. Sources and how they were read

"Text": the paper itself, in part, often through a text reader. "Abstract": abstract or summary page. "Excerpt": only what a search result showed.

| Read | Sources |
|---|---|
| Text, for the desk's note `learned_models.md` | Jiang, Kelly, Xiu 2023, Journal of Finance; Nagel 2025, NBER 34104 |
| Text | Chen and others https://arxiv.org/abs/2611.23723 ; Guan, Li, Si https://afajof.org/management/viewp.php?n=261044 ; Rahimikia and others https://arxiv.org/abs/2511.18578 ; Shen, Xiu, NBER 33421; Da, Nagel, Xiu, NBER 33070; Dai and others, Financial Analysts Journal https://mysimon.rochester.edu/novy-marx/research/RRLP.pdf ; Osler https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf ; Barardehi and others https://microstructure.exchange/papers/Dog_s_Tail_02212022.pdf ; Anastasopoulos and others, EFMA 2025; López de Prado, Bailey 2021 (theorem) https://escholarship.org/uc/item/95t7k79q ; Zhai https://arxiv.org/abs/2608.04373 ; Cont, Cucuringu, Zhang https://arxiv.org/abs/2112.13213 ; Briola and others https://arxiv.org/abs/2403.09267 ; Kim, Hansen https://arxiv.org/abs/2607.09426 |
| Abstract | Upadhyay https://arxiv.org/abs/2611.12141 ; Chalvatzis https://arxiv.org/abs/2611.23126 ; Sanderink https://arxiv.org/abs/2603.13252 ; Wang, Pang https://arxiv.org/abs/2611.01951 ; Pinchuk https://arxiv.org/abs/2301.11394 ; Prata and others https://arxiv.org/abs/2308.01915 ; Cakici and others https://ideas.repec.org/a/eee/finana/v94y2024ics1057521924001765.html ; Chakrabarty and others https://ideas.repec.org/a/eee/finmar/v25y2015icp52-79.html ; Lo, Mamaysky, Wang https://web.mit.edu/Alo/www/Papers/techanal.html ; Blitz and others (the firm's summary) https://www.robeco.com/en-uk/insights/2023/07/the-term-structure-of-machine-learning-alpha |
| Excerpt | Kaczmarek, Pukthuanthong https://doi.org/10.1080/0015198X.2026.2762040 (page refused); Kronos https://arxiv.org/abs/2508.02739 ; Chordia, Subrahmanyam; Kavajecz, Odders-White; Llorente and others; Andersen, Bondarenko 2014; Bajgrowicz, Scaillet; Goyal and others; Kelly and others, NBER 33351; Novy-Marx, Velikov; Poh and others https://arxiv.org/abs/2012.07149 ; Arian and others; Cont, Kukanov, Stoikov https://arxiv.org/abs/1011.6402 ; DeepLOB https://arxiv.org/abs/1808.03668 |
| Project pages, not reviewed | github.com: ArjunDivecha/Pattern; yashk409/candlestick-cnn-crypto; DaruFinance/lopez-de-prado-work-review; gianleonardosalvemini-tech/hpc-lob-imbalance |
| Data, own pages | github.com/binance/binance-public-data and its terms; okx.com/en-us/historical-data; support.kraken.com; kraken.com/pro/fees; hyperliquid.gitbook.io; docs.tardis.dev; cryptohftdata.com; emi.nasdaq.com/ITCH; iextrading.com alert 2017/014; docs.alpaca.markets; databento.com/pricing; norgatedata.com |
| Data, others | aperiodic.io; manifoldbt.com; github.com/vargaconsulting/iex-download; registry.opendata.aws and further search excerpts |

**Not verified:** the full text behind every abstract and excerpt; the licences of OKX, Bybit, the Nasdaq samples and IEX; Norgate's
terms after a subscription ends.
