# Small-cap quality: what practitioners and live products show

Practitioner note, 22 Dec 2026. No backtest. Figures are as published, per year unless stated; compare only within a row. "SI" is since inception; S# is the source table.

## 1. Live products

| Product | Published record: fund vs comparison | As of | Note |
|---|---|---|---|
| XSHQ, Invesco S&P SmallCap Quality ETF (US) | SI (6 Apr 2017) 7.92%; its index 8.27%; plain S&P SmallCap 600 **8.46%**. 5 years: 7.29% / 7.61% / 7.31% | 31 Dec 2025 (S1) | 120 names, turnover 59% |
| AVUV, Avantis US Small Cap Value (US) | SI (24 Sep 2019) 15.13%; Russell 2000 Value 8.55% | 31 Dec 2024 (S2) | turnover 6%, worst quarter -42.29% |
| AVUV, later | 1y 27.05% / 29.95%; 3y 17.36% / 17.93%; 5y 12.48% / 8.52% | 31 Aug 2026 (S3, third party) | |
| CALF, Pacer Small Cap Cash Cows (US) | SI (16 Jun 2017) 8.53%; own index 8.88%; Russell 2000 8.33%; S&P 600 8.25%. 1y 2.34% / Russell 2000 12.81% | 31 Dec 2025 (S4) | turnover 130%, 100 names |
| DFAS, Dimensional US Small Cap (with predecessor fund) | 3y 15.48% / 17.72%; 5y 8.16% / 6.34%; 10y 10.16% / 9.84% (Russell 2000) | 30 Sep 2026 (S5) | 1,932 companies |
| DFSV, Dimensional US Small Cap Value (same) | 3y 16.27% / 17.93%; 5y 10.97% / 7.80%; 10y 10.76% / 9.40% (R2000 Value) | 30 Sep 2026 (S6) | |
| MSCI USA Small Cap Quality index, net | 3y 13.41% / 16.68%; 5y 7.77% / 7.46%; 10y 11.18% / 10.22%; since Dec 2000 10.88% / 9.56% (parent) | 30 Nov 2026 (S7) | index launched Feb 2024: nearly all of it back-tested |

What this says:

- **The quality-only live record is weak.** XSHQ, closest to the idea, trails the plain S&P SmallCap 600 since 2017. S&P research says its quality index beat the 600 in 20 of 25 years (S8, excerpt), a history I take to be largely back-tested.
- **The better records add value to profitability** (AVUV, DFSV), yet both trailed over three years.
- The S&P 600 already requires positive GAAP earnings (latest quarter and last four) to enter (S9). It is itself a mild quality screen.

**What a German retail investor can buy.** US-listed ETFs are generally not sold to EU retail clients (no PRIIPs information document; desk's Team G). UCITS funds are (justETF, S10; returns in EUR to 30 Nov 2026):

| UCITS fund | ISIN | TER | Published return |
|---|---|---|---|
| L&G Russell 2000 US Small Cap Quality | IE00B3CNHJ55 | 0.30% | 1y 21.15%, 3y cumulative 56.04% |
| SPDR Russell 2000 (plain, for comparison) | IE00BJ38QD84 | 0.30% | 1y 17.82%, 3y cumulative 56.96% |
| Invesco S&P SmallCap 600 | IE00BH3YZ803 | 0.14% | 1y 22.57%, 3y cumulative 50.22% |
| Avantis Global Small Cap Value (AVWS, global, value plus profitability) | IE0003R87OG3 | 0.39% | since 25 Sep 2024 +38.47% cumulative (S11) |

I found no US small-cap-only UCITS from Avantis or Dimensional. **Plainly: cheap funds already deliver most of this tilt.** AVWS gives value plus profitability for 0.39% a year. That is a serious argument against building it by hand.

## 2. What people report (anecdote unless stated)

- **Backtests predict little.** Quantopian's study of 888 user algorithms: backtest Sharpe explained under 2.5% of out-of-sample variation, and more backtesting meant a larger gap (Wiecki et al. 2016, a study, S12).
- **Portfolio123 users** (S13-S15): one thread cites a designer model at 27.4% a year simulated from start and 8.7% since launch. A user's weekly small-cap system lost its edge in the backtest once variable instead of fixed 0.10% slippage was used; the founder quoted up to 5% slippage for stocks trading under 50,000 USD a day. In August 2026 one reported about 90% of his 20-stock micro-cap strategies in drawdown; another saw no problem.
- **AAII screens** (S16): 60 screens, 1998 to March 2018, averaged 12.1% a year gross and 9.4% after an assumed 0.5% friction, against 7.0-8.5% for benchmarks. Paper portfolios, not live money.
- **Bogleheads** (S17, excerpt): a poster estimated slightly negative live alpha (-0.68% a year, late 2014 to mid-2020) for the QVAL value-quality ETF, against positive alpha in the backtest period of a comparable fund.
- **Spells of underperformance:** Dimensional states that small value with high profitability has at worst trailed the market by over 72 percentage points in 36 months (S18). Quality lagged from 2021 and much more sharply in the April 2025 junk rally (S19, asset-manager commentary with an interest).
- **Practitioner research:** AQR finds a size premium only after controlling for junk (Asness et al. 2018, S20), as a long-short factor, not a retail book. O'Shaughnessy argues the edge is in capacity-limited micro-caps (S21).
- Not found or not reachable: r/algotrading (blocked to the search tool), EliteTrader or Wilmott reports on this idea, Robeco notes, Verdad live results.

## 3. Implementation

- **Costs.** I found no reliable published quoted spread for 300 m to 3 bn USD stocks today. AQR's live institutional trades showed about 21 basis points of market impact for small caps against 11 for large (S22, excerpt); retail size moves prices little but pays the spread. My planning assumption, not a measurement: 10 to 50 basis points per side. Measure it from quotes on the actual candidate names before any pre-registration.
- **Closing auction.** Alpaca market-on-close and limit-on-close orders must arrive by 15:50 ET (21:50 German time in most weeks). Fractional orders cannot use them; they are day orders only (S23). So use whole shares in the auction. I found no small-cap auction depth figure.
- **Names and caps.** No study found that fixes a number for this case. Stock returns are very skewed, most so in small caps, and thin portfolios usually trail the average (Bessembinder, S24). Funds hold 100 to 2,000; forum users often 20. My judgement: at least 50, preferably 100; single name at most 2-3%; sector at most about 25%.
- **Turnover control.** A wider threshold to sell than to buy (a band) is the most effective simple cost reducer (Novy-Marx and Velikov 2016, S25). Rebalance quarterly; momentum, if added, mainly as a buy and sell filter.
- **Mergers, delistings, bankruptcies.** Alpaca books cash and stock mergers and symbol changes through corporate-action events (S26). I found nothing on how it treats bankruptcy or OTC-only names; a forum user needed support to remove a dead ticker. A live book needs a weekly check of asset status and a written rule (sell on announced delisting; take merger cash).
- **Broker.** Alpaca has EEA passporting including Germany, but I could not confirm that a German resident can open a live retail account now (S27).
- **Tax (partly verified).** Equity funds get a 30% partial exemption for private investors (S28). Single stocks do not, and each rebalance realises gains. Check with a tax adviser.

## 4. Leverage

Alpaca: up to 2x overnight, margin interest 6.75% a year (5.25% elite tier), maintenance 30% for stocks above 6 USD, 50% from 2.50 to 6, 100% below (S29).

Published falls, unlevered:

| Period | Figure |
|---|---|
| 2007-09 | MSCI USA Small Cap Quality -54.5%, parent -59.8% (month-end, back-tested, S7); S&P 600 Value ETF -61.3%, price only (S30, excerpt) |
| 2018 Q4 | Russell 2000 -20.2% (S31, excerpt). Year 2018: DFSV -15.13%, DFAS -13.13% |
| 2020 Q1 | worst quarter AVUV -42.29%, CALF -35.46%, XSHQ -25.29% |
| 2022 (year) | DFAS -13.53% (R2000 -20.44%), DFSV -3.52% (R2000 Value -14.48%), MSCI SC Quality -13.60% (parent -17.55%) |

Quality softened some falls; it prevented none. Margin arithmetic (not a backtest): at 1.5 times without rebalancing, a 55% fall in the stocks destroys about 82% of equity before interest and breaches a 30% maintenance requirement. I found no practitioner report of a levered small-cap long-only book. Verdad's "leveraged small value" means indebted companies, not a margin account. My view: no leverage on this sleeve; take market exposure elsewhere if wanted.

## 5. Five common mistakes in private quality screens

| Mistake | Professional guard |
|---|---|
| Look-ahead: restated or not-yet-filed fundamentals | Point-in-time data keyed on filing date, plus a lag |
| Survivorship: today's list of companies | Universe includes dead securities as of each date |
| Illiquid fills at the close with no spread | Minimum price and dollar volume, size as a share of volume, spread-based costs, double-cost test |
| Overfit composite (metrics and weights picked on results) | Fix a published definition in advance, count every trial, equal weights |
| Ignoring delisting returns | Apply recorded delisting returns; where missing, a stated penalty. Shumway (1997) and Shumway and Warther (1999) show the omission matters; the latter use -55% for missing Nasdaq performance delistings (S32) |

## 6. Judgement

**Buy a fund for the exposure; do not build by hand now.** The live quality-only products (XSHQ, L&G) have not clearly beaten plain small caps, the better records need value as well as profitability, and a hand-built book adds spreads, tax drag, delisting work and an unconfirmed broker, for an expected edge I cannot source. "Drop" would go too far: a cheap data test is still informative, because it also repairs the survivorship bias of the desk's stock records.

**Cheapest investable benchmark a by-hand version must beat:** the Invesco S&P SmallCap 600 UCITS ETF (IE00BH3YZ803, 0.14%), after costs and German tax, in the same currency. It should also beat the Avantis Global Small Cap Value UCITS (0.39%), or hand work is not justified.

## Sources

"Full" means I read the document's relevant content (often machine-extracted tables); "excerpt" means search summary only. All read 22 Dec 2026.

| # | Source, date | URL | Type | Read |
|---|---|---|---|---|
| S1 | Invesco XSHQ summary prospectus, 2026 | https://www.sec.gov/Archives/edgar/data/0001378872/000119312526502887/d883237d497k.htm | fund document | extracted tables |
| S2 | Avantis AVUV summary prospectus (figures to 2024) | https://www.sec.gov/Archives/edgar/data/1710607/000171060725000416/acetftavuv497k.htm | fund document | extracted tables |
| S3 | WealthyPot, AVUV vs VBR, 2026 | https://wealthypot.com/avuv-vs-vbr/ | third-party article | extracted table |
| S4 | Pacer CALF summary prospectus, 2026 | https://www.sec.gov/Archives/edgar/data/0001616668/000089418926024256/summary-pacerussmallcapcas.htm | fund document | extracted tables |
| S5 | Dimensional DFAS fact sheet, 30 Sep 2026 | https://www.dimensional.com/chmedia/73530/source/download/us-small-cap-etf.pdf | fund document | full |
| S6 | Dimensional DFSV fact sheet, 30 Sep 2026 | https://www.dimensional.com/chmedia/82775/source/download/us-small-cap-value-etf.pdf | fund document | full (some digits garbled, decoded by cross-check) |
| S7 | MSCI USA Small Cap Quality factsheet, 30 Nov 2026 | https://www.msci.com/documents/10199/eff1da35-a6c3-4bf9-46d9-131d39ca89b3 | index document | full |
| S8 | S&P DJI, quality premium research | https://www.spglobal.com/en/research-insights/market-insights/quality-premium-needs-long-term-investment-horizon | practitioner paper | excerpt |
| S9 | S&P US indices methodology | https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-us-indices.pdf | index document | excerpt |
| S10 | justETF, US small-cap ETFs, Dec 2026 | https://www.justetf.com/en/how-to/small-cap-etfs-usa.html | fund database | extracted table |
| S11 | justETF, AVWS profile | https://www.justetf.com/en/etf-profile.html?isin=IE0003R87OG3 | fund database | extracted |
| S12 | Wiecki et al., "All that glitters is not gold", 2016 | https://quantpedia.com/quantopians-academic-paper-about-in-vs-out-of-sample-performance-of-trading-alg/ | paper | excerpt |
| S13 | P123 forum, poor live results, July (year not shown) | https://community.portfolio123.com/t/why-the-poor-live-results-versus-backtesting/76642 | forum anecdote | extracted thread |
| S14 | P123 forum, turnover, May 2026 | https://community.portfolio123.com/t/is-high-turnover-realistic-for-a-weekly-small-cap-p123-strategy/76518 | forum anecdote | extracted thread |
| S15 | P123 forum, failing microcap, Aug 2026 | https://community.portfolio123.com/t/failing-us-microcap-strategies-ytd/76718 | forum anecdote | extracted thread |
| S16 | CXO Advisory on AAII screens, 2 May 2018 | https://www.cxoadvisory.com/investing-expertise/aaii-stock-screens/ | practitioner note | free part only |
| S17 | Bogleheads, small-cap value threads | https://www.bogleheads.org/forum/viewtopic.php?t=347266 | forum anecdote | excerpt |
| S18 | Dimensional, "Can you handle the tracking error?", 2026 | https://www.dimensional.com/us-en/insights/can-you-handle-the-tracking-error | practitioner note | extracted |
| S19 | RBC GAM, Russell Investments, Wellington on quality 2025 | https://institutional.rbcgam.com/en/us/research-insights/article/quality-headwinds/detail | practitioner note | excerpt |
| S20 | Asness et al., "Size matters, if you control your junk", JFE 2018 | https://www.aqr.com/library/working-papers/size-matters-if-you-control-your-junk | paper | excerpt |
| S21 | OSAM, "A true microcap strategy" | https://osam.com/Commentary/a-true-microcap-strategy | practitioner note | excerpt |
| S22 | Frazzini, Israel, Moskowitz, "Trading costs" | https://pages.stern.nyu.edu/~afrazzin/pdf/Trading%20Cost%20of%20Asset%20Pricing%20Anomalies%20-%20Frazzini,%20Israel%20and%20Moskowitz.pdf | paper | excerpt (figure varies by version) |
| S23 | Alpaca docs, orders | https://docs.alpaca.markets/us/docs/orders-at-alpaca | broker document | extracted |
| S24 | Bessembinder, "Do stocks outperform Treasury bills?", JFE 2018 | https://wpcarey.asu.edu/department-finance/faculty-research/do-stocks-outperform-treasury-bills | paper | excerpt |
| S25 | Novy-Marx and Velikov, RFS 2016 | https://www.nber.org/papers/w20721 | paper | excerpt |
| S26 | Alpaca docs, mandatory corporate actions | https://docs.alpaca.markets/us/docs/mandatory-corporate-actions | broker document | excerpt |
| S27 | Alpaca, EEA passporting; non-US live accounts | https://alpaca.markets/blog/alpaca-completes-eea-passporting-to-29-countries-expanding-access-to-regulated-investment-services-across-europe/ | broker document | excerpt |
| S28 | German fund taxation (Teilfreistellung) | https://brokerchooser.com/etf/etf-taxes-in-germany | guide | excerpt |
| S29 | Alpaca docs, margin | https://docs.alpaca.markets/us/docs/margin-and-short-selling | broker document | extracted |
| S30 | ChartRow, IJS drawdowns | https://chartrow.com/quote/ijs/drawdown | data site | excerpt |
| S31 | Royce annual letter 2018, via GuruFocus | https://www.gurufocus.com/news/815173/chuck-royces-annual-letter-using-the-downturn-to-find-opportunities/r/4bf001661e6fdd88d0cd7a5659ff9748 | practitioner note | excerpt |
| S32 | Shumway, JF 1997; Shumway and Warther, JF 1999 | https://econpapers.repec.org/RePEc:bla:jfinan:v:54:y:1999:i:6:p:2361-2379 | paper | excerpt |
