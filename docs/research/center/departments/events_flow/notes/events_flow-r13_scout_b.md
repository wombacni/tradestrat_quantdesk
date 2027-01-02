# events_flow-r13, scout B: causes and traces of a large day

2 January 2027. No backtest, no price data, no return computed. Read marks: **full** = first to last page; **part**; **abs** = abstract only; **sum** = search summary, page not opened. "mem" = from memory. Page numbers are PDF pages.

**Headline: no source found measures any price-only trace, read on the evening of a large day, for currencies or oil over four hours to three days.** What is measured is minutes to one hour (forced trades, single instruments), or the day after in share indices (weak).

## 1. Sources

| id | source | read |
|---|---|---|
| AMBB24 | Aubrun, Morel, Benzaquen, Bouchaud 2024, Riding wavelets: new classes of price jumps, https://arxiv.org/pdf/2404.16467 | full |
| BIS17 | BIS Markets Committee 2017, The sterling flash event of 7 October 2016, https://www.bis.org/publications/sterling-flash-event-7-october-2016.pdf | full |
| ZAK04 | Zawadowski, Andor, Kertesz 2004, Short-term market reaction after extreme price changes of liquid stocks, https://arxiv.org/pdf/cond-mat/0406696 | full |
| BLW26 | Boyarchenko, Larsen, Whelan 2026, The disappearing overnight drift, https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/ | full (text; charts not seen) |
| CP21 | Caporale, Plastun 2021, Abnormal returns and stock price movements, https://bura.brunel.ac.uk/bitstream/2438/24208/5/FullText.pdf | full (supplementary file not) |
| COR | Christensen, Oomen, Reno, The drift burst hypothesis, https://arxiv.org/pdf/2601.08974 (J. of Econometrics 2022 version not read) | part: pp. 1-5, 21-32 |
| BNP08 | Brunnermeier, Nagel, Pedersen, Carry trades and currency crashes, Feb 2008 draft, https://www.fmg.ac.uk/sites/default/files/2020-08/M-Brunnermeier.pdf | part: pp. 1-5, 13-14, 26-27 |
| BBBM | Barbon, Beckmeyer, Buraschi, Moerke, Liquidity provision to leveraged ETFs and equity options rebalancing flows, https://www.alexandria.unisg.ch/server/api/core/bitstreams/5a99db31-0d37-4f86-9502-8cb0f3bff4fe/content | part: pp. 4-10, 40-45 |
| BDLM21 | Baltussen, Da, Lammers, Martens 2021, Hedging demand and market intraday momentum, https://ideas.repec.org/a/eee/jfinec/v142y2021i1p377-403.html | abs |
| EL05 | Evans, Lyons 2005, Do currency markets absorb news quickly?, https://ideas.repec.org/a/eee/jimfin/v24y2005i2p197-217.html | abs |
| ABDV03 | Andersen, Bollerslev, Diebold, Vega 2003, Micro effects of macro announcements, https://ideas.repec.org/a/aea/aecrev/v93y2003i1p38-62.html | abs |
| CMRV14 | Chatrath, Miao, Ramchander, Villupuram 2014, Currency jumps, cojumps and the role of macro news, https://ideas.repec.org/a/eee/jimfin/v40y2014icp42-62.html | abs |
| S12 | Savor 2012, Stock returns after major price shocks, https://ideas.repec.org/a/eee/jfinec/v106y2012i3p635-659.html | sum |
| DGW14 | Da, Gurun, Warachka 2014, Frog in the pan | sum |
| N12 | Nagel 2012, Evaporating liquidity, https://econpapers.repec.org/RePEc:oup:rfinst:v:25:y:2012:i:7:p:2005-2039 | sum |
| CP-FX | Caporale, Plastun 2021, Daily abnormal price changes and trading strategies in the FOREX, https://econpapers.repec.org/RePEc:eme:jespps:jes-11-2019-0503 | sum |
| OIL | IAEE paper on informed trading around WTI inventory news (authors not seen), https://www.iaee.org/en/publications/download-view.aspx?id=3334 | sum |

Also opened and not used: Evans, Lyons 2001 "Why order flow explains exchange rates" (first page: not about days after); Lee, Wang 2019 "Tales of tails" (first pages: predicts jumps, not what follows).

## 2. Trace by trace

"Back" = comes back, "on" = goes on. All before cost unless said.

### 2.1 Steep, fast move (burst) against slow walk
- COR pp.26-27, Tables 4, CME futures 2012-2017 (ES from 2010), mid quotes, 01:00-15:15 Chicago. After a 5-minute "drift burst" the next **5 minutes** go back: slope -0.23 pooled (t -34, n=2,101 at critical 4.5), 71% reversals; euro futures -0.23 (t -15.7, n=615, 66%), crude -0.23 (t -20.5, n=667, 70%), gold -0.17 (78%). About one a week over six markets; moves mostly 25-200 bp (p.5). Without the top tenth: slope -0.19. Rising count over the years (t 2.5).
- Against: the event time is the local peak of the test statistic over a window, which is known only afterwards, so the 5-minute figure is flattered for a live entry (our reading of p.22 note 24 and p.26). Nothing on hours or days. Mid quotes, not bid.
- COR pp.28-30, E-mini: the give-back is stronger after falls (next 5 min +8.0 bp after -37 bp) than after rises (-5.4 after +36), and with high volume (not in our data).
- ZAK04 Table 5 (US stocks 2000-02, move of at least 4% and 8x usual volatility): 0-60 min after a fall, the give-back is **larger when the fall was spread over 90-120 min** (NASDAQ +2.3 to +3.15%) than over 10-20 min (+0.6 to +0.8%); NYSE 1.30-1.32 against 0.68-0.70. This speaks against "one burst reverts more"; the filter thresholds differ by window, so it is no clean test.
- AMBB24 p.6-7: 60% of 37,452 one-minute jumps in 301 US stocks 2015-2022 show a sign change around the jump minute; the measure is +/- 1 minute, window +/- 1 hour. Nothing at our horizon.
- Continuing information / path smoothness (DGW14, sum): in single shares, many small steps continue longer than a few large ones, over months. **No currency, index or oil test found.** Not usable as day evidence.

### 2.2 News minute against out of nothing
- AMBB24 pp.6-7: mean reversion within minutes is near zero only for the most news-like volatility shape (quiet before, busy after), positive for all others. Only 4.3% of jumps were within 3 minutes of a news item (p.3).
- CMRV14 (abs): currencies 2005-10, 5-minute jumps; 9-15% linked to US announcements. Says nothing on after.
- ABDV03 (abs): announcement surprises move dollar rates at once (a jump in the mean). No drift claimed in the abstract; "nothing left afterwards" is my memory of the paper, not read.
- EL05 (abs): the other side: after news, end-user trading stays changed **for days** and that flow has lasting price effects. Needs order flow; no price-only rule; one dealer's data, 1990s (mem).
- S12 (sum): single US shares, +/-10% abnormal days: with an analyst report the price drifts on, without it comes back; horizon weeks to a month. Chan 2003, Tetlock 2010 the same direction (mem). Single shares only.
- BBBM Table 13: last-half-hour hedging pressure works about equally on news and no-news stock days (2012-19).
- BIS17 table p.28: CHF, 15 January 2015, a pure news move, still gave back over 60% within 20 minutes. "News stays" is not safe in the first hour.
- OIL (sum): WTI overshoots on inventory news and part comes back within hours. No size seen.
- **For currency, index or oil over 4 h to 3 days, news against no news: nothing found, either way.**

### 2.3 Ends at the extreme against half given back (close near high or low)
- Nothing academic found for index futures, currencies or oil. IBS (internal bar strength) work is on share ETFs (sum: Quantpedia blog claims it survived 2013-2026 on country ETFs, weaker on S&P; not opened). **Untested for our question.**

### 2.4 The day after in share indices and currencies (size only, no cause)
- CP21 Tables 2-4, S&P 500, FTSE, Nikkei, SSE, Sensex 2010-2019, day beyond mean +/- 2 sd, no costs. Same day: "on", 2 hours to close, win rates 72-100%, **but the day is picked by its own full-day return and the entry hour was chosen in sample: look-ahead, not usable**. Next day, after a down day: S&P futures "on" rule 70 trades, 66% wins, +0.57% a trade, t 2.48; S&P cash, FTSE, Nikkei contrarian t 0.3-1.8; after an up day all t below 1.4 except SSE 2.2. Authors: next-day trades are not distinguishable from random (p.9). The S&P futures and the S&P cash index point opposite ways after a down day (Tables 2, 4).
- CP-FX (sum): currencies 2008-2018: "on" during the abnormal day (same look-ahead design); their 2018 paper (sum): fading the day after does not pay in FX or commodities. Parikakis, Syriopoulos 2008 (sum) say it does.

### 2.5 Thin hours
- BIS17 pp.15, 21, table pp.28-29: flash moves cluster in thin hours (GBP 00:07 London in an Asian holiday; ZAR 00:10 local; NZD/JPY 01:10 local). Giving back: ZAR 75% within 4 h; NZD/JPY about 100% within 35 min; sterling fell about 9% at the low and was 2.2% down after 13 minutes, 1.7% down at London close: **the first 2% stayed**.
- Against: the episodes are a list of famous reversals, chosen because they reversed; no base rate. Bid-only bars show the low as a spread artefact (bid falls alone when spreads widen; BIS17 p.13 reports wide spreads).

### 2.6 Alone against with its relatives
- BIS17 pp.6, 8: the sterling crash hardly spilled to other currencies and reversed; sterling's fall the week before was also its own and did not reverse. One case.
- AMBB24 p.8-10: many large joint jumps of stocks seem self-made too, so "together = news" is not safe.
- No test found for currency against the dollar as a whole.

### 2.7 After a long trend, against it
- Nothing measured found. BIS17: sterling fell with the trend, and speculators were already short, so no crowded unwind (p.15). BNP08 p.4, p.13: after carry gains crash risk is higher, after losses lower; quarterly, not daily.

### 2.8 Through an old high, low or round figure
- BIS17 p.16: selling rose exactly at the break of 1.26 and again at 1.24 (barrier options, stops). Osler SR 150 (read by the lead): minutes to hours. Nothing for days, nothing on old highs or lows.

### 2.9 Days of high fear
- BNP08 Table 4 (p.27), weekly 1992-2006, six currencies: a week with rising VIX costs the carry trade (-0.43, s.e. 0.11) and **the week after shows nothing** (+0.01, s.e. 0.11): neither on nor back. This is a null at our horizon.
- N12 (sum): the pay for short-term reversal in US shares rises strongly with VIX (sample to 2010, mem). Single shares, portfolio of many.

### 2.10 Last-half-hour hedging (a trace: move that speeds up into the close)
- BDLM21 (abs): 60+ futures 1974-2020: the last 30 minutes continue the day's move, and that **reverts over the next days**. Size and t of the reversion not read. The cleanest statement found on days, but the trace is the last half hour, not the whole day.
- BBBM pp.40-42: US single stocks 2012-2019: by 10:00 next day 82% of the option-hedging part and 32% of the leveraged-ETF part of the closing move is back. Needs options data to separate; not price alone. Leveraged-ETF effect flat, hedging effect larger over time (p.8).
- momentum-r12 notes: a vendor blog finds the S&P last half hour flat 2022-26.

### 2.11 Selling into the close, back overnight
- BLW26: S&P futures 02:00-03:00 NY, about 3.7% a year 1998-2020, after heavy closing sales; **about zero 2021-2025**, same for Nasdaq and Dow futures. Cause named: closing imbalance spread fell from 6.5% to 2.9%; VIX and night liquidity unchanged. Two funds built on it closed after 14 months.

## 3. Who is forced, how one sees it, how long

| forced party | source | visible in price alone? | until back |
|---|---|---|---|
| stop-loss orders, automatic margin stop-outs (retail) | BIS17 p.16; Osler | speed-up and gaps at round figures; cannot be told from news by price | minutes; part may stay |
| option dealers short gamma, barrier options | BIS17 p.16-17; BBBM; BDLM21 | acceleration at a level or into the close; position not seen | next open to next days |
| leveraged funds at the close | BBBM | move in the last half hour in the day's direction | partly by next open |
| carry trades unwound | BNP08; BIS17 table (NZD/JPY, ZAR) | funding currency up, high-rate currency down together | flash cases 35 min to 4 h; weekly data show no return |
| immediacy demanders in futures generally | COR | drift-burst statistic (needs ticks; a 1-minute version is untested) | about 5 minutes measured |
| market makers withdrawing (thin hours) | BIS17 p.17 | wide spread, gaps; on bid bars a false low | minutes to hours |

## 4. Pay for standing against the crowd
- Rises with fear: N12 (sum, single shares); COR pp.28-30 (bigger give-back after falls); BIS17 p.23: nobody is obliged to quote in currencies.
- After 2012: BLW26: the overnight pay for absorbing closing sales is gone since 2021 although VIX was the same; imbalances simply became small. ZAK04 p.2 quotes Cox and Peterson 1994: the rebound after large daily falls on the NYSE had gone by 1987-91. ZAK04 pp.15-17: on the NYSE the spread widened sixfold and ate most of the hour's reversal (60-min trade +0.44%, t 1.53, not significant), on NASDAQ not (+1.6%, t 3.9), 2000-02.
- Flash-event buyers: BIS17 p.22: many firms say they were content to stay out despite the incentive.
- No measurement found of the pay for fading large currency or oil moves after 2012.

## 5. Not established
- Any price-only trace for currencies or oil that predicts the next 4 hours to 3 days. Neither for nor against.
- News against no news for currencies, indices, oil at that horizon.
- Close-at-extreme, path straightness, jump share, thin hours, alone/together, prior trend, old highs: no test at that horizon read.
- That a large day splits into "news goes on, forced comes back": it is a mechanism with minute-scale support for the second half only.
- Not obtained: full text of BDLM21 (repub.eur.nl page shows no file link; the nd.edu copy is closed), Evans-Lyons 2005, Love-Payne 2008 (LSE repository barred), Nagel 2012, Savor 2012. Brunel working paper "Price overreactions in the Forex" and the Drechsler-Moreira-Savov PDF gave 404.
- Figures in COR, BIS17 are from mid quotes or trades; ours are bid bars.

## 6. Refusals and care
- No new refusal, no 403, 429 or captcha. Two 404s (www.brunel.ac.uk 1909-Mar PDF; pages.stern.nyu.edu Savov PDF).
- robots.txt read alone before new hosts: bis.org, georgetown (none, 404), brunel (bura and www), pages.stern, alexandria, repub, ideas, scheller, libertystreeteconomics. **Slip:** terms pages were read only for bis.org (non-commercial use allowed); for the other university hosts not looked for. www.fmg.ac.uk was used on the earlier clearance without a new robots read.
- No page held instructions to the reader.

**If the round still wants to test something**, the honest reading is that it would be exploration, not replication: (a) last-half-hour move then 1-3 days against it (BDLM21, size unknown), (b) a fast spike in thin hours then 4 h against it (BIS17 cases and COR minutes only), (c) index day after a large fall (CP21, weak and in sample).
