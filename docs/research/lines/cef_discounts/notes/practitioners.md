# Closed-end fund discounts: practitioner view

22 December 2026. No backtest, nothing computed. [S..] refers to the source table.

## 1. How practitioners do it

- **Z-score.** Today's discount minus the fund's own average, divided by the standard deviation, over 3 months, 1 year or 3 years. Below -2 is read as cheap, above +2 as expensive [S1]. The same source warns against trading on it alone.
- **Own history and peers.** A wide absolute discount alone is a known value trap. Compare with the fund's usual discount and with funds holding the same assets [S1].
- **Distributions.** Is the payout earned? For bond funds: earnings coverage and UNII (undistributed net investment income, the running balance of income not yet paid out). The trend can matter as much as the level; sponsors publish these files [S2, S3]. Return of capital that the fund did not earn shrinks NAV.
- **Leverage cost.** Most leveraged bond funds borrow at short-term rates. In 2022-23 borrowing costs rose while portfolio coupons did not, and muni funds cut payouts (PIMCO on 17 funds) [S4].
- **Tools.** CEFConnect, CEFData (z-scores, UNII, leverage, activist ownership) [S5], Morningstar, sponsor pages. I did not test them and found nothing on "CEFAnalyzer".
- **Specialists.** Saba (activism plus discounts, rate hedge), Matisse (discount-ranked fund of funds), RiverNorth (CEFs plus other assets), BlackRock and Nuveen (sponsor commentary). I found no usable public method material for Bulldog, Karpus, Herzfeld or XA Investments.

**Market state.** To 30 November 2026 the median discount was 9.5% against a 10-year median of 7.0%, per BlackRock [S2].

## 2. Reality check: did discount capture beat simple alternatives?

Average annual returns after fund fees, as published. Periods differ, so rows cannot be ranked against each other.

| Fund (type) | Period | Fund | Comparators as published |
|---|---|---|---|
| CEFS, Saba, active [S6] | 1 y / 5 y / since 20 Mar 2017, to 31 Dec 2025 | 15.53 / 13.35 / 11.28% | S&P 500: 17.88 / 14.42 / 14.72%. High-yield bond index: 8.83 / 4.34 / 4.98% |
| PCEF, passive CEF basket [S8] | 1 y / 5 y / 10 y to 31 Dec 2024 | 16.29 / 4.62 / 6.16% | CEF index: 16.58 / 4.75 / 6.46%. S&P 500: 25.02 / 14.53 / 13.10% |
| YYY, yield-weighted CEF index [S9] | 1 y / 5 y / 10 y to 31 Dec 2025 | 13.24 / 5.03 / 6.18% | Own index: 14.00 / 5.59 / 6.74%. S&P 500: 17.88 / 14.42 / 14.82% |
| MDCEX, Matisse, active [S10] | 1 y / 5 y / 10 y to 30 Sep 2026 | 8.72 / 13.32 / 11.21% | Global allocation index: 9.28 / 6.28 / 7.72%. CEF index: 4.73 / 4.61 / 6.81% |
| RiverNorth Core Opportunity, active [S11] | 1 y / 5 y / 10 y to 31 Mar 2025 | 7.79 / 13.70 / 6.96% | 60/40 stocks and bonds: 7.02 / 10.88 / 8.22%. S&P 500: 8.25 / 18.59 / 12.50% |
| FOF, Cohen & Steers [S12] | 1 y / 5 y / 10 y to 30 Jun 2025, NAV | 16.56 / 11.79 / 8.09% | 10-year benchmark figure not retrieved |

- **Passive CEF baskets did not add value.** PCEF and YYY trailed their own CEF indices and were far behind the S&P 500. They are not discount-capture strategies.
- **RiverNorth trailed a plain 60/40 over 10 years**, and beat it over 1 and 5. It became an ETF in August 2025 [S13].
- **CEFS and Matisse are the best cases.** Matisse is well ahead of its chosen benchmarks over 5 and 10 years, but lagged over 1 year, costs 3.20% a year and holds about 75 million USD. CEFS is below the S&P 500 and above high yield. It was 68% equity on 30 June 2026, with 72 holdings, an 11.2% average discount and 2.61% total expenses [S7]. **I found no published comparison with a matched mix of the underlying asset classes**, so "discount capture beat a plain mix after fees" is not established.
- Both are visible survivors and discretionary. Saba's activism cannot be copied by a small account.

## 3. Forum and blog experience (anecdote, not evidence)

I found little first-hand forum material. No Bogleheads, r/CEF or EliteTrader thread came up; Seeking Alpha refused automated reading.

- **Staying wide.** Some funds trade at a discount for years [S14]. No source gave a typical duration.
- **Value traps.** Payout cuts tend to widen discounts fast. Buying at a premium that then disappears is a commonly cited bad experience [S1].
- **March 2020.** The average discount reached 21.6% on 18 March and was back to 8.6% by late April (industry body figures) [S15]. Authors reported forced deleveraging that locked in losses and left funds with weaker assets [S16], and many payout cuts followed [S17].
- **2022.** Rates hit leveraged bond funds twice: NAV fell and borrowing got dearer. Bond fund discounts were 7.9% at year-end 2022 and 9.3% a year later [S18].
- **Trading.** The usual advice: limit orders only, work larger orders, avoid market orders [S19, S20]. One article's example: 6 cents on a 12 USD fund, 0.5%. I found no universe-wide spread statistic and no solid source on open versus close. Measure it from quotes.

## 4. Events

| Event | How it plays out | Catch |
|---|---|---|
| Tender offer | BlackRock example: if the average discount exceeds 10% over a measurement period, a tender for at least 5% of shares at 98% of NAV [S21] | Pro-ration. Only the accepted part gets NAV. Brokers set their own earlier cut-offs |
| Rights offering | New shares below NAV; discounts often widen. One adviser's transcript: about 3% premium before, about 6.5% discount at completion [S22] | Holders who do not take part are diluted [S23] |
| Term maturity, liquidation | Discount tends to shrink towards a fixed end date; holders get NAV less costs | Terms get extended or replaced by a tender |
| Activist campaign | May force a tender or conversion | An industry body says the gain is often short-lived; activists dispute this [S15]. A June 2026 US Supreme Court ruling removed one of Saba's legal tools [S24] |
| Tax-loss selling | Discounts widen late in the year and recover in January. BlackRock: January market return exceeded NAV return by 0.9 points on average, 12/2016 to 11/2026 [S2] | Sponsor figure, before costs. The desk's `muni_cef_january` found the hedged gain much weaker since 2020 |

**Calendar.** SEC EDGAR (SC TO-I for tenders, N-2 for offerings; from general knowledge also N-14 for mergers), sponsor press releases, CEFConnect. I found no free, dated historical event file. My estimate, not sourced: 5 to 10 hours a month to read filings for a watch list, more in November to January.

## 5. Access from Germany (not advice)

- **US closed-end funds very likely fall under the EU key-information-document (PRIIPs) rule.** Closed-ended funds are within the rule's product scope, and US sponsors generally publish no EU document [S25]. Interactive Brokers says EEA retail clients may not buy US products without one [S26]. A German blog reports that German brokers and IBKR-based ones block new purchases of many US CEFs, while sales still work [S27]. I found **no regulator or broker statement naming US CEFs**. Check by entering one ticker order preview at the intended broker.
- Professional-client status removes the block and some protections.
- Alpaca paper trading says nothing about live access.
- Tax (not advice, not verified): US withholding tax applies to distributions; German treatment of return of capital can differ from the US label. Ask a tax adviser.

**London investment trusts.** Same structure, same discount problem. The average discount was 9.6% on 31 May 2026, the first month-end below 10% since August 2022 [S28]. Saba campaigns there, with mixed results [S29]. Two caveats: UK-listed trusts were exempted from the UK document rule, and I could not establish whether German brokers may sell them without an EU one [S30]; Many publish NAV less often than daily (general knowledge, not checked). A direct substitute exists: the Saba Capital Investment Trusts UCITS ETF, listed on Xetra since March 2026, total expense ratio 1.5% [S31]. It buys a manager's judgement and has under a year of record.

## 6. Judgement

**Mostly a discretionary craft with one mechanical core.** Specialists describe judging payout safety, reading event terms and forcing outcomes. Passive baskets show no edge, and the good records belong to active managers.

Mechanically testable in a daily, pre-registered workflow:

1. A cross-sectional rule: buy the widest discount z-scores within a peer group, monthly, with limit-order costs, against the same peer group held in full. The comparator must be the peer group, not the S&P 500.
2. A filter on payout coverage or recent cuts, if dated history exists.
3. Calendar rules around year-end (already tested for munis; do not retune).
4. Term-fund convergence from known end dates (small sample).

Not testable without heavy manual data work: tenders, rights offerings, activism.

**Stop conditions before any pre-registration:** (a) no history with dead funds and daily NAV; (b) the owner cannot buy US CEFs. If (b) holds, the line is research-only in its US form, and the choices are London trusts (new data problem) or closing the line. I would check (b) first: it takes minutes.

## Sources

"Excerpt" means a search result excerpt only. All accessed 22 December 2026.

| No. | Source, date | URL | Type | Read |
|---|---|---|---|---|
| S1 | Fidelity, relative and absolute discounts, undated | https://www.fidelity.com/learning-center/investment-products/closed-end-funds/relative-discounts-premiums | Broker education | Excerpt |
| S2 | BlackRock, CEF Market Insights, Dec 2026 | https://www.blackrock.com/us/individual/literature/fund-commentary/cef-market-update.pdf | Sponsor commentary | Full (7 pages) |
| S3 | Nuveen, understanding UNII balances, undated | https://www.nuveen.com/en-us/insights/closed-end-funds/understanding-unii-balances | Sponsor education | Excerpt |
| S4 | AAII, Rotblut, 19 Jan 2023 | https://www.aaii.com/investor-update/article/34239-closed-end-muni-bond-funds-are-cutting-their-payouts | Article | Full (tool summary) |
| S5 | CEFData, site | https://cefdata.com/ | Vendor | Excerpt |
| S6 | CEFS prospectus filing (485BPOS), 2026 | https://www.sec.gov/Archives/edgar/data/1547950/000121390026091338/ea0301589-01_485bpos.htm | SEC filing | Performance part |
| S7 | CEFS fact sheet, 30 Jun 2026 | https://cdn-webmaker1.nyc3.digitaloceanspaces.com/CEFS_Fact_Sheet_June_2026_0951599b8a.pdf | Fact sheet | Full |
| S8 | PCEF summary prospectus, Dec 2025 | https://www.sec.gov/Archives/edgar/data/1378872/000119312525325627/d54028d497k.htm | SEC filing | Performance and fees |
| S9 | YYY summary prospectus, 28 Jan 2026 | https://amplifyetfs.com/wp-content/uploads/files/Amplify_YYY_Summary_Prospectus.pdf | SEC filing | Full |
| S10 | Matisse, MDCEX page, 30 Sep 2026 | https://www.matissecap.com/funds/our-funds/mdcex | Manager page | Performance (tool summary) |
| S11 | RiverNorth shareholder report, 31 Mar 2025 | https://www.sec.gov/Archives/edgar/data/1370177/000139834425011450/fp0093144-1_ncsrsixbrl.htm | SEC filing | Return table |
| S12 | FOF semiannual report, 30 Jun 2025 | https://www.sec.gov/Archives/edgar/data/1375340/000119312525196847/d157481dncsrs.htm | SEC filing | Return table |
| S13 | RiverNorth, RNCOX page | https://www.rivernorth.com/investments/rncox/ | Manager page | Full (tool summary) |
| S14 | Morningstar UK, discounts explained, undated | https://morningstar.co.uk/uk/news/65116/closed-end-fund-discounts-explained.aspx | Article | Excerpt |
| S15 | ICI, CEF activism papers, 2020-2024 | https://ici.org/files/2024/cef-activism.pdf | Industry body (interested) | Excerpt |
| S16 | ADS Analytics, 22 Mar 2020 | https://seekingalpha.com/article/4333483-gauging-cef-deleveraging-moves | Blog (anecdote) | Excerpt |
| S17 | Systematic Income, Jun 2020 | https://seekingalpha.com/article/4353313-cef-market-distribution-update | Blog (anecdote) | Excerpt |
| S18 | ICI, The Closed-End Fund Market 2023 | https://www.ici.org/files/2024/per30-05.pdf | Industry statistics | Excerpt |
| S19 | Morningstar UK, know your limits, undated | https://www.morningstar.co.uk/uk/news/67928/investing-in-cefs-know-your-limits.aspx | Article | Excerpt |
| S20 | Dividend.com, how to trade CEFs, undated | https://www.dividend.com/closed-end-funds-channel/how-to-trade-closed-end-funds/ | Blog | Excerpt |
| S21 | BlackRock discount management update, 1 Jul 2026 | https://www.blackrock.com/us/individual/literature/press-release/7-1-2026-dmp-mid-year-update.pdf | Press release | Excerpt |
| S22 | CEF Advisors, Q2 2026 transcript | https://www.cefadvisors.com/Download/2Q2026CEFBDCIFTranscript.pdf | Adviser commentary | Excerpt |
| S23 | StockTitan, CEF rights offerings, 2026 | https://www.stocktitan.net/articles/rights-offering-closed-end-fund-how-it-works | Blog, unverified | Full (tool summary) |
| S24 | Elsberg Baker & Maruri, 2026 | https://www.elsberglaw.com/news/supreme-court-narrows-activist-toolkit-against-closed-end-funds | Law firm note | Excerpt |
| S25 | ESAs, consolidated PRIIPs Q&A | https://www.esma.europa.eu/sites/default/files/2023-05/JC_2023_22_-_Consolidated_JC_PRIIPs_Q_As.pdf | Regulator | Excerpt |
| S26 | Interactive Brokers, PRIIPs FAQ | https://www.interactivebrokers.com/support/faq/content/priips-overview-1117389637 | Broker | Excerpt (page refused fetch) |
| S27 | p2p-game.com, CEF basics, undated | https://p2p-game.com/closed-end-funds-grundlagen-cefs | German blog (anecdote) | Full (tool summary) |
| S28 | AIC, average discount in single digits, Jun 2026 | https://www.theaic.co.uk/aic/news/press-releases/average-investment-trust-discount-hits-single-digits | Industry body | Excerpt |
| S29 | AJ Bell, trusts versus activists, Jan 2026 | https://www.ajbell.co.uk/sites/ajbell/files/Investment-trusts-versus-activists_report.pdf | Broker report | Excerpt |
| S30 | AIC written evidence to UK Parliament | https://committees.parliament.uk/writtenevidence/21721/pdf/ | Industry body | Excerpt |
| S31 | ETFWorld, Saba/HANetf ETF, 5 Mar 2026 | https://etfworld.co.uk/saba-capital-and-hanetf-launch-active-etf-targeting-uk-investment-trust-discounts/ | News | Full (tool summary) |
