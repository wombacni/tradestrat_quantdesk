# Literature: leverage on the index (C3), breadth as a dial (C7), instruments

Written 23 Dec 2026. No backtest and no own performance figure. Every number is quoted from the source named; [n] points to section 5, which gives URL and read depth.

## 1. What the published evidence says

**Trend-conditioned leverage.** Gayed and Bilello (2016) [1] hold 1.25x, 2x or 3x the S&P 500 (daily reset) above the 200-day average and T-bills below. Oct 1928 to Oct 2015:

| | Return a year | Volatility | Max drawdown | Beta |
|---|---|---|---|---|
| Buy and hold 1x | 9.1% | 18.9% | -86.2% | 1.00 |
| Constant 2x | 13.7% | 37.8% | -98.8% | 2.00 |
| Constant 3x | 15.3% | 56.7% | -99.9% | 3.00 |
| 200-day rule, 1.25x | 12.5% | 15.5% | -59.0% | 0.54 |
| 200-day rule, 2x | 19.1% | 24.9% | -78.7% | 0.87 |
| 200-day rule, 3x | 26.8% | 37.3% | -92.2% | 1.30 |

- About 5 trades a year. A 1% annual leverage fee is charged. I found **no borrowing interest** in the paper's cost assumptions. Switching costs and taxes are left out [1][2]. No execution lag is stated, so the desk's lag-1 rule is not met.
- **The 2x version has a beta of 0.87**, because it is often in cash. It does not give the owner's beta above 1 on average. Only 3x does.
- The comparison is with 1x and with constant leverage of the same multiple, not with constant leverage of the same average exposure.
- The unlevered rule lagged in bull markets: 2002 to 2007, 43% against 121% cumulative [1].
- The mechanism is volatility: it is higher below the average. That part is a description of volatility clustering, not by itself a return forecast.

**Faber (2007)** [3] is the unlevered 10-month rule. His 2018 update reports out-of-sample years; I saw only secondary coverage and no leverage test.

**Out of sample, after publication, Nasdaq-100.** I found **no peer-reviewed test** of the levered rule after 2016, none on the Nasdaq-100, and none covering 2022. What exists is blogs. One blog states that its own 2017 to 2026 test is entirely in sample and that only 4 of 9 neighbouring settings beat QQQ [4] (anecdote).

**Volatility-managed exposure.**
- Moreira and Muir (2017) [5]: scaling the US market by last month's inverse variance, 1926 to 2015, gave alpha 4.86% a year and Sharpe 0.51 against 0.42, gross. Leverage is large at times: 90th percentile weight 2.6, 99th 6.4. Capped at 1.5x, alpha was 3.10% gross and 2.91% at 10 bp costs. Capped at 1x, 2.12% and 1.93%. By 30-year block the market alpha was 8.11% (1926-55), 2.06% (1956-85) and 4.22% (1986-2015).
- Cederburg et al. (2020) [6]: those alphas need weights known only afterwards. In real time (cap 5x, gross) the market combination had Sharpe **0.42 against 0.46** for the unmanaged market. The in-sample strength sits around the Great Depression.
- Wang and Yan (2021) [7]: real-time market Sharpe 0.48 (total volatility) and 0.51 (downside volatility) against 0.46. Neither difference is significant (p 0.76 and 0.63). Gross.
- Liu, Tang and Zhou (2019) [8]: fixing the look-ahead in the scaling constant gives market drawdowns of 68% to 93% in most cases.
- Barroso and Detzel (2021) [9]: after costs only the **market** version survives among the factors, and mainly when investor sentiment is high.
- Harvey et al. (2018) [10]: US equities 1927 to 2017, volatility targeting raised Sharpe from 0.40 to 0.48-0.51, costs included (1 bp), and thinned the left tail. The exception was 1957-1987.
- Bongaerts, Kang and van Dijk (2020) [11]: plain targeting is inconsistent across equity markets; acting only in extreme volatility states did better, with less turnover and leverage.

**Verdict for the equity index:** smaller tails are well supported. Higher risk-adjusted return in real time is weak.

**Constant leverage.**
- Daily reset makes the result depend on the path and on realised variance [12]. Decay is not automatic: trending markets help and mean-reverting markets hurt [13] (S&P 500 and Nasdaq-100 ETFs, about 20 years).
- Long run: see the table. Returns rose with leverage, Sharpe fell (0.30, 0.27 at 2x, 0.21 at 3x), and drawdowns approached total loss. After 2000-02 and after 2007-09 constant 3x had not regained its peak by 2015 [1].
- Murray and Sammon (2026) [14]: long leveraged index ETFs earned investors about $40 billion more than the underlying, helped by rising markets.
- Peters [15]: growth-optimal leverage for the S&P 500, 1927 to 2020, is empirically close to 1.
- Ayres and Nalebuff [16] argue for up to 2x when young. Their case rests on future savings, which is not the case of a fixed trading book.
- Nasdaq-100 through 2000-02: I found only blogs; they report near-total losses at 3x [17] (anecdote).

**Breadth, dispersion, correlation.**
- Goyal, Welch and Zafirov (2024) [18] retest published market predictors. **Average correlation** (Pollet and Wilson 2010 [19]): out-of-sample R² -0.18 and in-sample t 0.82 on the extended monthly sample (1926-2021); poor investment results, weak since the mid-2000s. Note the sign: the original says high correlation predicts **higher** returns, which is the opposite of the usual de-risking use.
- **Cross-sectional dispersion** (Maio 2016): dismissed; out-of-sample R² -0.99 [18].
- **Technical indicators** (moving averages, momentum, volume): out-of-sample R² positive, but the plain strategy still trailed buy and hold [18].
- **Breadth:** Zaremba et al. (2021) [20] find that breadth ranks **countries** against each other (64 markets). That is not a timing dial for one index. Yu, Webb and Lin (2025) [21] say some breadth and above-average measures "may be effective"; I could not see numbers.
- Share above the 50- or 200-day average, new highs minus lows, advance-decline and Zweig thrust: **mostly practitioner anecdote**. The Zweig thrust rests on under 20 events and no significance test [22].
- I found no study showing that breadth adds to a plain index trend rule out of sample, net of costs.

## 2. The case against

1. **The headline result is gross.** No financing interest, no switching cost, no tax, no lag [1]. Zakamulin finds that moving-average timing results are highly overstated out of sample with costs [23], and that one published "too good" result came from look-ahead [24].
2. **Choice of average length** is a setting picked on the same history (desk lesson 2).
3. **Whipsaw and fast crashes.** Unlevered moving-average rules (average of 10 to 200 days) beat buy and hold in only 49% of rolling 3-year periods [1]. A close-based rule cannot act inside a one-day crash.
4. **Leverage that changes over time has its own cost.** Anderson, Bianchi and Goldberg (2014) [25] show a covariance between leverage and excess return that cost volatility-targeted risk parity and bond strategies 0.64% to 4.23% a year (1929-2013). These were not equity-only books.
5. **Financing is dear now.** CME reports the June 2026 S&P 500 futures roll at 81 bp over 3-month SOFR, the richest since at least 2007, against 38 bp a year earlier [26].
6. **Volatility management in real time** does not clearly beat the plain market [6][7][8].
7. **Breadth** adds settings and a weak literature. Two neighbouring measures failed retests [18]. It also repeats desk lesson 5.
8. **Tax (Germany).** Actual investment costs, including margin interest, are not deductible for private investors (§20(9) EStG) [27]. Selling a fund to leave the market realises gains (general knowledge, not checked here).

## 3. What a test on the desk's data could decide

**Could decide (as description, not as proof of skill):**
- Whether a trend and volatility rule beats **constant leverage of the same average exposure** on growth, worst drawdown and worst months, at lag 1, with T-bill plus a stated spread, fund fees and switching costs.
- Whether the gain survives a grid of average lengths and volatility windows.
- Whether it holds across about 50 indices, above all outside the US and in 2000-02, 2008, 2020 and 2022.
- Whether breadth adds anything over the index rule on the Nasdaq-100 members (only since point-in-time membership exists).
- What beta the rule really delivers, on average and by state.

**Could not decide:**
- A small Sharpe gain. Seeing 0.3 with 80% power takes 87 years (desk lesson 8). Indices move together, so 50 markets are far fewer than 50 samples.
- Anything on unseen data. All US years have been looked at.
- The Nasdaq-100 case: one dot-com crash since 1985.
- Future financing spreads, swap costs, or an overnight gap larger than history.
- Caveats on the data: price indices lack dividends, and local cash rates are needed for financing.

A useful pre-registration would state the comparator (same average exposure), the loss measure, and that higher return from more exposure is not counted as a finding.

## 4. Instruments and costs (German retail)

| Instrument | Terms quoted | Notes |
|---|---|---|
| Alpaca margin loan | 6.75% a year (5.25% "elite"), /360, on overnight debit; 2x overnight; maintenance 30% stocks, 50% 2x ETFs, 75% 3x [28] | Terms for a German live account not verified |
| IBKR Pro margin | First tier benchmark + 1.5%: EUR about 3.7-3.9% (to 90k), USD about 5.4-5.6% (to 100k); EUR above 90k benchmark + 1% [29] | Undated, conflicting snapshots; the page refused my fetch |
| Amundi Nasdaq-100 Daily 2x UCITS, FR0010342592 (LQQ, L8I7) | TER 0.60%; unfunded swap (Société Générale); EUR 1,337m; accumulating [30] | Daily reset; financing sits in the index or swap, not in the TER |
| Xtrackers S&P 500 2x Daily Swap UCITS, LU0411078552 (DBPG, XS2D) | TER 0.60%; EUR 535m [31]; a tracking site reports average divergence 1.11% a year since 2011 [32] | Daily reset; benchmark of that divergence not checked |
| Amundi MSCI USA Daily 2x, FR0010755611 | Fee 0.50% [33] | MSCI USA, not S&P 500 |
| WisdomTree Nasdaq-100 3x ETP, IE00BLRPRL42 (QQQ3) | Fee 0.75%; daily swap rate 0.0065% [34] | ETP with collateral, not a UCITS fund; issuer and swap risk |
| WisdomTree S&P 500 3x ETP, IE00B7Y34M31 (3USL) | Fee 0.75%; daily swap rate 0.00136% [35] | Snapshot; gap to the QQQ3 rate unexplained, check before use |
| Micro futures MNQ ($2 x index), MES ($5 x index) | Financing is implied in the roll; see 81 bp over SOFR for the S&P in June 2026 [26][36] | No Nasdaq roll figure found. Contract size is large for a small account. Since 2023 BaFin bans extra payment obligations on retail futures [37]; which brokers still offer them is not verified |
| US ETFs QLD, TQQQ, SSO, UPRO | EEA retail clients cannot buy them: no PRIIPs KID [38] | Exception: professional-client status. Paper trading is not proof of live access |

German tax: the 20,000 euro cap on offsetting losses from futures and other derivatives was removed by the Annual Tax Act 2024 [39]. Margin interest not deductible [27]. **Unverified:** whether leveraged swap ETFs get the 30% equity-fund partial exemption (it depends on the fund's investment terms [40]).

## 5. Sources (read depth: full = text read; part = relevant pages of the full PDF; abstract; excerpt = search snippet only)

1. Gayed, Bilello 2016, Leverage for the Long Run, Dow Award, https://cmtassociation.org/wp-content/uploads/2025/08/2016-gayed-bilello.pdf, full
2. CXO Advisory review, https://www.cxoadvisory.com/volatility-effects/leveraging-the-u-s-stock-market-based-on-sma-rules/, full (free part)
3. Faber 2007, J. of Wealth Management, https://www.scribd.com/doc/116881446/SSRN-id962461, excerpt
4. FinLab blog, https://finlab.finance/en/blog/leveraged-etf-timing-backtest, excerpt
5. Moreira, Muir 2017, J. of Finance, https://amoreira2.github.io/alan-moreira.github.io/VolPortfolios_published.pdf, part
6. Cederburg, O'Doherty, Wang, Yan 2020, JFE, https://www.lehigh.edu/~xuy219/research/COWY.pdf, part
7. Wang, Yan 2021, J. of Banking and Finance, https://www.lehigh.edu/~xuy219/research/Downside.pdf, part
8. Liu, Tang, Zhou 2019, J. of Portfolio Management, https://profiles.wustl.edu/en/publications/volatility-managed-portfolio-does-it-really-work/, excerpt
9. Barroso, Detzel 2021, JFE, https://econpapers.repec.org/RePEc:eee:jfinec:v:140:y:2021:i:3:p:744-767, excerpt
10. Harvey et al. 2018, J. of Portfolio Management, https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf, part
11. Bongaerts, Kang, van Dijk 2020, Financial Analysts Journal, https://repub.eur.nl/pub/130215, excerpt
12. Avellaneda, Zhang 2010, https://math.nyu.edu/~avellane/LeveragedETF20090515.pdf; Cheng, Madhavan 2009, J. of Investment Management, excerpt (originals not opened; no link for the second)
13. Hsieh, Chang, Chen 2025, arXiv, https://arxiv.org/abs/2504.20116, abstract
14. Murray, Sammon 2026, arXiv, https://arxiv.org/abs/2611.01392, abstract
15. Peters, Adamou, Leverage efficiency, arXiv, https://ar5iv.labs.arxiv.org/html/1101.4548, excerpt
16. Ayres, Nalebuff, Diversification Across Time, https://papers.ssrn.com/abstract=1149340, excerpt
17. Blog, https://henriquecentieiro.substack.com/p/dont-invest-in-leveraged-etfs-wait and similar, excerpt
18. Goyal, Welch, Zafirov 2024, Review of Financial Studies, https://www.ivo-welch.org/research/journalcopy/goyal2024comprehensive.pdf, part
19. Pollet, Wilson 2010, JFE, https://econpapers.repec.org/RePEc:eee:jfinec:v:96:y:2010:i:3:p:364-380, excerpt
20. Zaremba, Szyszka, Karathanasopoulos, Mikutowski 2021, Economic Modelling, https://econpapers.repec.org/article/eeeecmode/v_3a97_3ay_3a2021_3ai_3ac_3ap_3a348-364.htm, excerpt
21. Yu, Webb, Lin 2025, J. of Investing, https://researchwith.montclair.edu/en/publications/the-use-of-index-specific-market-breadth-and-index-over-moving-av/, excerpt of abstract
22. Practitioner posts, https://realinvestmentadvice.com/resources/blog/a-rare-zweig-breadth-thrust-provides-optimism/, excerpt
23. Zakamulin 2014, J. of Asset Management, https://link.springer.com/article/10.1057/jam.2014.25, excerpt
24. Zakamulin 2018, International Review of Finance, https://econpapers.repec.org/RePEc:bla:irvfin:v:18:y:2018:i:2:p:317-327, excerpt
25. Anderson, Bianchi, Goldberg 2014, Financial Analysts Journal (working copy), https://eml.berkeley.edu/~anderson/Lever%20Current.pdf, part
26. CME Group 2026, https://www.cmegroup.com/articles/2026/funding-the-us-equity-market-to-new-heights.html, excerpt (a marketing piece by the exchange)
27. BFH VIII R 53/12 and others, https://rewis.io/urteile/urteil/d3q-01-07-2014-viii-r-5312/ and https://www.iww.de/astw/einkommensteuer/20-estg-abgeltungsteuer-und-das-werbungskostenabzugsverbot-f137171, excerpt
28. Alpaca docs, https://docs.alpaca.markets/us/docs/margin-and-short-selling, full
29. IBKR margin rates, https://www.interactivebrokers.com/en/trading/margin-rates.php, excerpt
30. justETF, https://www.justetf.com/en/etf-profile.html?isin=FR0010342592, full
31. justETF, https://www.justetf.com/en/etf-profile.html?isin=LU0411078552, full
32. https://www.trackingdifferences.com/ETF/ISIN/LU0411078552, excerpt
33. Amundi factsheet, https://www.amundietf.de/pdfDocuments/monthly-factsheet/FR0010755611/DEU/DEU/INSTITUTIONNEL/ETF/20260630, excerpt
34. WisdomTree, https://www.wisdomtree.com/ie/products/equities/wisdomtree-nasdaq-100-3x-daily-leveraged, excerpt
35. WisdomTree, https://www.wisdomtree.com/ie/products/equities/wisdomtree-sp-500-3x-daily-leveraged, excerpt
36. CME Micro E-mini FAQ, https://www.cmegroup.com/articles/faqs/frequently-asked-questions-micro-e-mini-equity-index-futures.html, excerpt
37. BaFin general order of 30 Sep 2022, https://bafin.de/SharedDocs/Veroeffentlichungen/EN/Aufsichtsrecht/Verfuegung/vf_20220930_Allgemeinverfuegung_Produktintervention_bezueglich_Futures_en.html, excerpt
38. IBKR PRIIPs overview, https://www.interactivebrokers.com/support/faq/content/1117389637; EU Parliament question E-004745/2021, https://www.europarl.europa.eu/doceo/document/E-9-2021-004745_EN.html, excerpt
39. KPMG, https://kpmg.com/de/de/home/themen/2024/12/steuertipp-termingeschaeftsverluste-der-fiskus-gibt-nach.html, excerpt
40. https://www.capitalo.de/lexikon/teilfreistellung, excerpt
