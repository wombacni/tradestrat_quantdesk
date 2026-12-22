# Appendix: scores, first tests, sources

## A. All 17 areas (1 to 5, 5 = best; decay 5 = little decay)
| area | evidence | decay | reachability | data | fit | independence | total | reason |
|---|---|---|---|---|---|---|---|---|
| Futures trend + carry (micro contracts) | 4 | 3 | 3 | 3 | 5 | 5 | 23 | SG CTA Index net Sharpe 0.56 since 2000; the desk's own futures checks gave 0.41 (trend) and 0.38 (value/momentum/yield) |
| Small-cap quality / profitability, long-only | 3 | 3 | 4 | 4 | 5 | 1 | 20 | only theme with t>2 in step 3; institutions are size-limited, but the desk stays long equity |
| Crypto funding / cash-and-carry | 2 | 1 | 2 | 5 | 4 | 5 | 19 | averaged above 10% a year, now 3 to 5%, about the T-bill; no crypto shorting at Alpaca |
| Closed-end fund discounts, tenders, rights | 3 | 3 | 2 | 3 | 4 | 3 | 18 | strong gross evidence to 2011, capacity-limited; NAV history and EU access unsolved |
| Insider purchases (Form 4) | 2 | 2 | 4 | 4 | 4 | 2 | 18 | reaction lasts 2 to 3 sessions; portfolio skipping day 1 has no significant alpha |
| Short interest / borrow fee as a long-only exclusion | 3 | 3 | 4 | 3 | 4 | 1 | 18 | real, but earned on the short leg and lost to fees; only avoidance is usable |
| Odd-lot tenders, small corporate actions | 1 | 4 | 3 | 3 | 2 | 5 | 18 | true small-account priority; evidence is anecdotal, few events, tiny money |
| FX carry (G10) | 2 | 2 | 3 | 5 | 4 | 2 | 18 | free data, equity-like crash risk; no clean post-2008 net evidence found |
| Post-earnings drift, earnings-day effects | 2 | 2 | 4 | 3 | 4 | 2 | 17 | gone in large caps since 2006, in microcaps since about 2016; disputed |
| Micro-cap anomalies in general (<200m USD) | 2 | 3 | 3 | 4 | 3 | 2 | 17 | returns sit here but so do 1% a side costs |
| Merger arbitrage | 3 | 2 | 4 | 2 | 2 | 4 | 17 | spread fell more than 400 bp after 2002; needs a hand-built deal file |
| Spin-offs | 2 | 3 | 4 | 3 | 4 | 1 | 17 | mostly theses; sign depends on holding period |
| Index changes, Russell reconstitution | 1 | 1 | 3 | 4 | 4 | 3 | 16 | S&P addition effect from 7.4% (1990s) to under 1% |
| Seasonal commodity spreads | 1 | 2 | 2 | 3 | 3 | 5 | 16 | no net evidence found; commodity rules weakened after financialisation |
| ETF flows, leveraged-ETF rebalancing | 2 | 1 | 2 | 3 | 1 | 4 | 13 | effect shrinking, intraday, reverts next open |
| Analyst revisions | 2 | 1 | 4 | 1 | 3 | 2 | 13 | drift about zero 2003-2010; estimate history probably costs more than the budget |
| Prediction markets | 1 | 2 | 1 | 3 | 1 | 5 | 13 | German regulator: not licensable, participation prohibited |

Excluded because already tested here: Treasury month-end (`tsy_eom`, falsified), long-or-cash ETF trend, municipal funds in January, crypto trend. Left to Team E: options.

## B. First pre-registered test for the top five
The sixth to eighth areas tie with the fourth and fifth at 18; closed-end funds and insider purchases were chosen because a clear test exists. Sharpe ranges are judgements: the literature figure cut by about half, then lowered for costs. Effort in working days.

| | 1. Futures trend + carry | 2. Small-cap quality | 3. Crypto carry (watch list) | 4. Closed-end fund discounts | 5. Insider purchases |
|---|---|---|---|---|---|
| Universe | 15 to 25 liquid micro or small contracts in four sectors, fixed for economic reasons | US stocks, 200m to 2bn USD, price above 5 USD, delisted names included | BTC and ETH, spot against dated future or perpetual | US funds with NAV history, dead funds included | US stocks 200m to 5bn USD, open-market purchases (code P) |
| Signal | average of 3, 6 and 12-month return sign, plus carry from the curve; equal risk | profitability, cash-flow quality and low issuance; equal ranks; filing date plus one day | basis above T-bill plus round-trip cost | discount against its own one-year average | two or more insiders buying within 30 days |
| Holding | weekly check, buffered | quarterly, with a buy/hold band | until the basis closes | 3 to 6 months | 3 to 6 months, entry at lag 1 |
| Benchmark | T-bill, and gain beside SPY | same-size universe, not SPY | T-bill | matching asset-class ETF | same-size universe |
| Data, price | ext/futures_proxies to 2024-03, free; later data: price not checked | Sharadar bundle, 69 USD a month or 499 USD a year | exchange archives, free | CEF Connect or Yahoo NAV symbols, free, history not verified | in the same Sharadar bundle, or EDGAR |
| Main bias | roll errors; the sets were already read for `xa_trend` and `xs_premia` | survivorship; restated figures; JKP and OSAP already seen | exchange failure, liquidation of the short leg | dead funds missing; stale NAVs | micro-cap spreads; the day-1 jump cannot be had |
| Expected net Sharpe | 0.3 to 0.4 | 0.1 to 0.3 against benchmark | about 0 today | 0.2 to 0.5 | 0 to 0.2 against benchmark |
| Effort | 10 to 15 | 10 to 15 | 3 | 2 to 3 probe, then 8 | 5 after the data is in |

The futures account must exclude further payment obligations (BaFin). Whether a given broker does so was not checked.

## C. What the store already holds
- `osap`, `jkp`: published portfolios only; good for a cheap first look, not for a tradable test.
- `us_stocks_delisted`: 22,115 symbols from 2011, but S&P 500 member coverage in 2011 is about 78% (`clean/measure.json`). Prices, splits and dividends only, no fundamentals.
- `futures_proxies`: samples to March 2024. `crypto`: spot prices; no funding-rate file seen. `muni_cef`: no NAV file seen.

## D. Sources
"Page" = page or abstract opened through a fetch tool that summarises. "Search" = search-result excerpts only, not opened. None was read in full; check before quoting in print.

1. McLean, Pontiff 2016, J. Finance 71(1). Page (CFA digest): https://rpc.cfainstitute.org/research/cfa-digest/2016/06/does-academic-research-destroy-stock-return-predictability-digest-summary (the digest says "percentage points"; the figures are normally read as percent)
2. Hou, Xue, Zhang 2020, Review of Financial Studies 33(5). Search: https://academic.oup.com/rfs/article-abstract/33/5/2019/5236964
3. Jensen, Kelly, Pedersen 2023, J. Finance. Search, second-hand figure: https://systematicallybiased.substack.com/p/pockets-of-replicability-post5
4. Chen, Velikov 2023, JFQA 58(3). Search: https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf
5. Novy-Marx, Velikov 2016, Review of Financial Studies 29(1). Search: https://www.nber.org/papers/w20721
6. Chen, Welch 2026, What Useful Alphas?, uses the Chen-Zimmermann (2022) signals. Page: https://arxiv.org/abs/2607.06502
7. Muravyev, Pearson, Pollet 2025, J. Finance: average of 162 anomalies 0.15% a month before borrow fees, about zero after. Search: https://conference.nber.org/conf_papers/f184100/f184100.pdf
8. Bowles, Reed, Ringgenberg, Thornock 2024, J. Finance 79(5): anomaly returns cluster in the first month after filings. Search: https://scholarsarchive.byu.edu/facpub/8579
9. Martineau 2022, Critical Finance Review 11: no drift in large caps since 2006. Search: https://cfr.ivo-welch.info/published/papers/martineau2021rest.pdf
10. UCLA Anderson Review on Subrahmanyam 2025 (drift t 2.18 with micro-caps, 1.43 without). Search: https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again
11. Meursault and others 2023, PEAD.txt, JFQA 58(6): text-based drift persists. Search: https://www.philadelphiafed.org/-/media/FRBP/Assets/working-papers/2021/wp21-07.pdf
12. Greenwood, Sammon 2025, J. Finance 80(2). Search: https://www.nber.org/system/files/working_papers/w30748/w30748.pdf
13. Schmeling, Schrimpf, Todorov 2023, BIS Working Paper 1087. Page: https://www.bis.org/publ/work1087.pdf
14. Bitcoin basis in 2026, 3 to 5%. Search, trade press: https://www.fxstreet.com/cryptocurrencies/news/the-bitcoin-futures-yield-collapse-once-over-20-now-less-than-treasury-notes-202608031149
15. ESMA on perpetuals, February 2026. Page, trade press: https://www.financemagnates.com/forex/regulation/esma-tells-firms-perpetual-futures-fall-under-eu-cfd-rules/
16. BaFin general administrative act on futures, 30 Sept 2022. Page, first part: https://bafin.de/SharedDocs/Veroeffentlichungen/EN/Aufsichtsrecht/Verfuegung/vf_20220930_Allgemeinverfuegung_Produktintervention_bezueglich_Futures_en.html
17. German regulator on prediction markets. Search, trade press: https://lcb.org/news/germany-rules-out-prediction-market-licenses
18. US ETFs and EU retail investors. Search: https://www.europarl.europa.eu/doceo/document/E-9-2021-004745_EN.html
19. Alpaca crypto documentation: no margin, no shorting. Page: https://docs.alpaca.markets/docs/crypto-trading
20. Patro, Piccotti, Wu 2017, J. Financial Research 40(2): 14.9% a year for buying large and shorting small discounts, 1984 to 2011; a Sharpe of 1.5 appears only in a search excerpt. Page: https://www.cxoadvisory.com/mutual-hedge-funds/enhanced-exploitation-of-closed-end-fund-discounts/
21. Jetley, Ji 2010, Financial Analysts Journal 66(2). Search: https://rpc.cfainstitute.org/research/financial-analysts-journal/2010/the-shrinking-merger-arbitrage-spread-reasons-and-implications
22. Zhao 2026, insider purchases in micro-caps, v2. Page: https://arxiv.org/abs/2602.06198
23. Enterprising Investor 2018, micro-cap factors, 1% cost a side, quality best. Page: https://rpc.cfainstitute.org/blogs/enterprising-investor/2018/factor-investing-in-micro-and-small-caps
24. CFM on the SG CTA Index, Sharpe 0.56 since 2000. Search: https://www.cfm.com/steady-trends-the-reality-of-cta-return-dispersion/
25. Hurst, Ooi, Pedersen 2017, J. Portfolio Management: net Sharpe 0.76 since 1880, authors sell the product. Search: https://fairmodel.econ.yale.edu/ec439/hurst.pdf
26. Yara, Bondatti, Commodity Returns: Lost in Financialization. Search: https://caia.org/node/7363
27. Barbon and others 2022, leveraged-ETF flows: effect has decreased. Search: https://papers.ssrn.com/abstract=3925725
28. Analyst revisions, drift near zero 2003 to 2010. Search: https://rpc.cfainstitute.org/research/cfa-digest/2016/08/can-analysts-pick-stocks-for-the-long-run-digest-summary
29. Sharadar prices and coverage. Page: https://sharadar.com/subscribe and https://www.sharadar.com/ ; Norgate Platinum with delisted US stocks, 630 USD a year. Page: https://norgatedata.com/stockmarketpackages.php

No usable source was found for odd-lot tender returns, seasonal commodity spreads or the cost of analyst-estimate history; those scores rest on judgement.
