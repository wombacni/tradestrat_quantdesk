# Small and mid-cap quality, long-only: the case against

Sceptic's note, 22 December 2026. Evidence only. No backtest was run. Numbers in [n] point to the source table. "Arithmetic" means my own calculation from the stated inputs, not a test.

## Bottom line

As an **alpha** line, do not fund it in this form: the expected edge is too small to detect, and the closest live product has trailed its plain index. As **market exposure** it needs no research: a cheap index fund does most of it.

## 1. The desk's own evidence

- Quality was the best of 13 themes (long leg minus market, Sharpe 0.65, t 2.7, +1.6% a year, 2005-21), not significant once the choice is counted [1].
- That is **not a small-cap figure**: a top tercile of published portfolios, gross, against the whole market [1].
- The second source disagreed: in 176 value-weighted top deciles the median trailed the market and 5 reached t 2, about chance [1].
- `eq_composite` split the same way: fundamental groups +1.1% a year (t 2.6) on JKP, +0.4% (t 0.0) on OSAP, in development [2].
- `mom_div`: the broad stock book earned what the market earned, correlation 0.92 with SPY [3]. The programme review advised stopping stock-level screens unless survivor-free data arrives [4].

**Why should a new test differ?** Survivor-free prices, filing-date fundamentals, lag-1 fills and a small-cap universe are real improvements. But the hypothesis was chosen after seeing 2005-21, and JKP to 2025 has been read [1]. Those years are not fresh. And repairing a bias that flattered results should lower the expected number.

## 2. Published evidence of decay and failure

- **Size is weak.** Even AQR authors find neither strong evidence nor robust theory for a size premium [5]. After correcting missing delisting returns, Nasdaq shows no size effect [6].
- **The quality rescue sits on the short side.** A size premium appears once "junk" is controlled for [7], but Blitz and Hanauer find it driven entirely by quality's short leg; controlling for the long leg there is none, and outside the US it is not different from zero [8]. In fairness, they say small caps can strengthen *other* factors [8].
- **Decay.** Anomaly returns fall about 26% out of sample and 58% after publication [9]. Profitability and quality have been public since about 2013.
- **Paper against live.** Median Sharpe of 215 bank strategy indices fell 73% from backtest to live [10]; fund managers captured much less of several factor premia than paper portfolios show [11]. Neither tests long-only quality.
- **Many definitions.** The premium sits mainly in profitability and investment, much less in leverage and earnings stability [12]. Each definition is a trial.
- **The benchmark already screens for quality.** The S&P SmallCap 600 requires positive earnings and beat the Russell 2000 by about 1.7% a year, 1994-2019, which S&P puts largely down to quality [13]. A test against IWM would credit us with what an index gives away.
- **Live funds.** 89.9% of US small-cap funds trailed the S&P 600 over 15 years to 2025 [14]. Invesco XSHQ (120 highest-quality S&P 600 stocks) returned 8.08% a year, April 2017 to 30 November 2026, against 9.26% for the S&P 600; over 5 years 5.12% against 6.29% [15]. Caveats: search excerpt only; one definition; an index change in 2019, after which it was slightly ahead up to September 2024 [15].
- **2025 and early 2026** were very bad for quality [16]. This cuts both ways and proves little.

## 3. Beta in disguise

- XSHQ: the index explains **more than all** of the fund's return since inception; the own part was about -1.2% a year [15].
- Arithmetic (assumed beta 1, index volatility 22%, tracking error 5%): the index accounts for about 95% of the variance.

The owner accepts named market exposure. The honest name is "small-cap beta with a quality screen", and only the screen is worth researching.

## 4. Power: is the test decidable?

Arithmetic: annual information ratio (IR) against a small-cap index, independent returns, 80% power. Minimum detectable IR = (t needed + 0.84) / sqrt(years).

| Years | t 1.96 (two-sided 5%) | t 2.0 (bar, criterion 3) | t 3.0 (no published evidence) |
|---|---|---|---|
| 15 | 0.72 | 0.73 | 0.99 |
| 20 | 0.63 | 0.64 | 0.86 |

| True IR | Chance of t 2 in 15 years | in 20 years | Years needed for 80% |
|---|---|---|---|
| 0.2 | 11% | 13% | about 200 |
| 0.3 | 20% | 25% | about 90 |
| 0.4 | 33% | 42% | about 50 |

- Team G expected **0.1 to 0.3** net against benchmark [1], so these rows are generous.
- They are upper limits. The bar [17] also asks for deflated Sharpe 0.95, a locked period at half the development value, replication (t 1.5) and concentration limits.
- At a true IR of 0.2, a 5-year locked period has the right sign only about 67% of the time.
- Even 27 years (fundamentals from about 1998; not verified) reaches only 0.55. The diversifier route of criterion 3 does not apply.

A "fail" would not show there is no edge; a "pass" would more likely be luck or bias. The programme review's rule was: state power first, and drop what the sample cannot detect [4].

## 5. Practical killers

- **Delisting.** Missing delisting returns can create a small-cap effect by themselves [6]. The desk's delisted store starts in 2011, has no fundamentals and covers about 78% of S&P 500 members that year [1].
- **Costs.** Institutional impact is about 19 basis points in small caps against 9 in large (second-hand) [18]. **Weak objection** for a small quarterly book above 200m USD market value; I found no recent spread figure.
- **Germany, funds.** US-listed ETFs are generally closed to EU retail [1], but a UCITS S&P 600 ETF exists (TER 0.30 to 0.40%, sources differ) [19]. One search found no UCITS small-cap *quality* equivalent.
- **Germany, tax.** Equity funds get a 30% partial exemption, directly held shares do not [20], and direct rebalancing realises gains as it goes. The share-loss ring-fence was ruled unconstitutional (published 8 December 2026) but applies until changed, at latest end 2027 [21]. A home-built book starts behind a fund.
- **Leverage.** The S&P 600 fell 59% in 2007-09 and 46% in 2020 [22]; the Russell 2000 about 59% [23]. Arithmetic: 1.5 times, borrowed once and not rebalanced, turns a 59% fall into about 89% before financing (T-bill plus 2.5% [17]). Margin calls come first. **Do not lever this.**

## 6. What would change my mind

I would withdraw the objection to an alpha claim if a pre-registered test, with one definition fixed in advance, showed all of:

1. Survivor-free data with delisting returns, filing-date fundamentals, lag 1, net of costs.
2. Alpha against the **S&P 600 total return** (not SPY, not IWM) with t of at least 2 over 17 or more development years. In practice that means an IR near 0.7.
3. Still positive against the S&P 600 Quality index, at double cost, and from 2014 on.
4. Same sign with t 1.5 or more in non-US small caps that nobody here has used.

I do not expect this. If the owner wants the exposure without proof, call it an allocation choice and buy the fund.

**Cheapest check before buying data** (needs the owner's approval, as it computes performance): on free published size-by-profitability portfolios (for example Kenneth French's library; not checked by me), compare value-weighted small high-profitability stocks with all small stocks, after a stated cost, from 2014 and on earlier unused years. **Kill rule, fixed first:** stop if the excess from 2014 is below 1% a year, or a second source disagrees in sign. The sample cannot prove anything but can justify not spending. Also free: the published S&P 600 Quality index against the S&P 600, live years only.

## Sources

"Excerpt" = search result text only. "Desk" = project file, read in full or in the relevant part.

| n | Source (author, year, venue) | URL or path | How much read |
|---|---|---|---|
| 1 | Desk, 2026, Team G report and appendix | docs/research/department-review-2026-12/teams/G_scan/ | full |
| 2 | Desk, 2026, eq_composite result | docs/research/next-level/results/eq_composite/RESULT.md | full |
| 3 | Desk, 2026, mom_div result | docs/research/next-level/results/mom_div/RESULT.md | full |
| 4 | Desk, 2026, Team B report | docs/research/department-review-2026-12/teams/B_programme/REPORT.md | full |
| 5 | Alquist, Israel, Moskowitz 2018, J. Portfolio Management | https://alphaarchitect.com/fact-fiction-and-the-size-effect/ | excerpt of a summary |
| 6 | Shumway, Warther 1999, J. Finance | https://econpapers.repec.org/RePEc:bla:jfinan:v:54:y:1999:i:6:p:2361-2379 | excerpt of abstract |
| 7 | Asness, Frazzini, Israel, Moskowitz, Pedersen 2018, J. Financial Economics | https://www.aqr.com/insights/research/working-paper/size-matters-if-you-control-your-junk | excerpt |
| 8 | Blitz, Hanauer 2020, Robeco, "Settling the Size Matter" (SSRN 3686583) | https://quantpedia.com/settling-the-size-matter/ | excerpt and summary |
| 9 | McLean, Pontiff 2016, J. Finance (figures as in [1]) | https://rpc.cfainstitute.org/research/cfa-digest/2016/06/does-academic-research-destroy-stock-return-predictability-digest-summary | desk citation and excerpt |
| 10 | Suhonen, Lennkh, Perez 2017, J. Portfolio Management | https://alphaarchitect.com/looking-at-alternatives-avoid-complexity-and-magical-backtests/ | excerpt of a summary |
| 11 | Arnott, Kalesnik, Wu 2017, Research Affiliates | https://originpreprod.researchaffiliates.com/publications/articles/601-the-incredible-shrinking-factor-return | excerpt |
| 12 | Hsu, Kalesnik, Kose 2019, Financial Analysts Journal | https://econpapers.repec.org/RePEc:taf:ufajxx:v:75:y:2019:i:2:p:44-61 | excerpt of abstract |
| 13 | S&P DJI 2019, "A Tale of Two Small-Cap Benchmarks: 10 Years Later" (index vendor) | https://www.spglobal.com/spdji/en/research/article/a-tale-of-two-small-cap-benchmarks-10-years-later | excerpt |
| 14 | S&P DJI, SPIVA US year-end 2025, seen in a third-party copy | https://cargopantsfinance.com/investing/spiva-reports/ | excerpt, not confirmed in the S&P PDF |
| 15 | Invesco 2026, XSHQ product and tax-strategy pages | https://www.invesco.com/us/en/financial-products/etfs/invesco-sp-smallcap-quality-etf.html | excerpt; page fetch showed no table |
| 16 | Eastspring 2026 (asset manager commentary) | https://www.eastspring.com/insights/deep-dives/factor-narratives-quality-under-pressure-but-the-investment-case-remains-intact | excerpt |
| 17 | Desk, 2026, PROTOCOL section 6 and amendment A1 | docs/research/next-level/PROTOCOL.md | section 6, start of A1 |
| 18 | Frazzini, Israel, Moskowitz 2018, "Trading Costs" (SSRN 3229719), via Swedroe | https://www.etf.com/sections/index-investor-corner/swedroe-trading-cost-truths | excerpt |
| 19 | justETF and TradingView, iShares S&P SmallCap 600 UCITS | https://www.justetf.com/uk/etf-profile.html?isin=IE00B2QWCY14 | excerpt |
| 20 | InvStG section 20 (German law) | https://www.gesetze-im-internet.de/invstg_2018/__20.html | excerpt |
| 21 | PwC 2026 on BVerfG 2 BvL 3/21 | https://blogs.pwc.de/de/steuern-und-recht/article/258290/verlustverrechnungsbeschraenkung-fuer-aktien-bundesverfassungsgericht-erklaert-regelung-fuer-verfassungswidrig/ | page summary via fetch tool |
| 22 | PortfoliosLab, S&P 600 drawdowns (third party) | https://portfolioslab.com/symbol/%5ESP600 | excerpt |
| 23 | ChartRow, Russell 2000 drawdown (third party) | https://chartrow.com/russell-2000/drawdown | excerpt |

Not checked: tax advice on the owner's own case, current small-cap spreads, how far back survivor-free fundamentals reach, and any vendor price.
