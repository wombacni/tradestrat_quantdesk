# Instruments: leverage and capital efficiency for a private investor in Germany

Written 23 Dec 2026. No backtest and no performance figure of my own. Marks: **[V]** read at the source (law, regulator, broker or issuer page); **[S]** secondary source or search excerpt; **[N]** not verified; **[A]** my arithmetic or inference. [n] points to section (d). This extends section 4 of `../../high_beta/notes/literature_leverage.md` and does not repeat its fund table. Closest knowledge base entries: `line_high_beta`, `x_core_leverage_drawdown`, `orb_dax_futures`, `x_buy_write_funds`.

## Three findings that change how strategies should be designed

1. **A futures overlay is not as capital-efficient here as in the US.** German retail futures come without extra payment obligations. At the IBKR route described by LYNX, initial margin must be covered by **free cash**; shares and ETFs do not count, no loan is given for futures margin, and only futures are liquidated to cover a futures shortfall [5] [S]. Holding 100% ETFs plus futures on top is therefore not possible there.
2. **Loan interest is not deductible; financing built into a price is.** A 4% loan costs about as much as 5.4% of pre-tax return [A] (4 / (1 - 0.26375)).
3. **There is no cheap, small, direct Nasdaq-100 instrument on a European exchange.** I found no Eurex Nasdaq-100 future, only one on the STOXX US Nexus 100 [8] [S]. The CME micro contract is about EUR 52,000 [A].

## (a) Comparison table

Cost is the yearly financing cost **above the overnight or 3-month rate of the same currency**, on the borrowed or notional amount.

| Instrument | All-in cost above risk-free | Max practical leverage | Loss beyond stake? | Forced liquidation | Gap risk borne by | Min. practical account | Tax in a phrase | Where |
|---|---|---|---|---|---|---|---|---|
| Index futures (CME micro, Eurex) | about 0.4-0.8% in the roll (S&P only) [S] | exchange about 13x [A]; use 1.5x or less | no beyond futures cash (BaFin) [V] | broker closes futures when free cash is short [S] | client up to earmarked cash, then broker [V] | MNQ about EUR 35k per contract at 1.5x [A] | flat tax; each roll realises | IBKR, LYNX, comdirect (Eurex), others [S] |
| Long deep in-the-money index call | box-like, about 0.3-0.7% [S], plus option spread [N] | about 3-6x [A] | no | none | option seller | one contract is large [A] | flat tax on gain or loss | Eurex via German brokers; US options via IBKR [N] |
| Box spread as borrowing | SOFR + 0.32% average, 0.69% in Aug 2026 [S] | margin rules | yes (it is a debt) [A] | broker margin call [A] | client | portfolio-margin size [N] | unclear, see (7) | IBKR; EU retail access [N] |
| Margin or securities loan | 1.1-4.9% (German), about 1.5% (IBKR first tier) [S][A] | about 1.5-2x | yes [A] | margin call, then sale of securities [N] | client | any | interest **not** deductible [V] | most brokers |
| Turbo, mini future | typically benchmark + 3% [V] | any; average 46x at issue [V] | no [V] | knock-out, immediate [V] | issuer beyond knock-out; client takes total loss [V] | small | flat tax; no partial exemption [A] | all German brokers |
| Factor certificate | [N] | 2-15x daily reset [N] | no [A] | adjustment threshold, can go near zero [S] | issuer | small | as above | all German brokers |
| Warrant | premium holds financing and implied volatility [N] | high | no | none | issuer | small | as above | all German brokers |
| CFD (index) | about 3% (CMC 0.0082% a day) [V][A] | 20:1 index, 5:1 single stock [S] | no, per account [S] | close-out at 50% of required margin [S] | client down to zero, then provider | EUR 1k | flat tax | CFD brokers |
| 2x daily UCITS fund | TER 0.6% on capital + swap financing [N] | 2x | no | none inside account | fund and swap bank | one share | 30% partial exemption (LQQ) [S] | any broker |
| 2x/3x ETP or ETC (debt security) | fee 0.75-0.98% + swap rate [S] | 3x | no | none | issuer and swap bank | one share | no partial exemption [A] | most brokers |
| Capital-efficient / managed futures UCITS ETF | TER 0.20% (90/60), 0.75% (managed futures) [S] | about 1.5x inside [A] | no | none | fund | one share | depends on equity quota [V] | most brokers |

## 1. Index futures

**Contract sizes** (index levels from the local store, 11-21 Dec 2026; EUR/USD 1.0693, FRED, 18 Dec) [A]:

| Contract | Multiplier | Value in EUR |
|---|---|---|
| MNQ (Nasdaq-100) | USD 2 | about 52,000 |
| MES (S&P 500) | USD 5 | about 34,000 |
| M2K (Russell 2000) | USD 5 | about 12,600 |
| FDXS / FDXM (DAX) | EUR 1 / 5 [S] | about 25,300 / 126,600 |
| FSXE (Euro Stoxx 50) | EUR 1 [S] | about 6,100 |

- **Eurex MSCI** futures exist [8] [S]; a micro version [N].
- **Margin.** MNQ maintenance USD 4,211 long, Dec 2026 contract, 14 Dec 2026 [6] [S]; about 7.5% of value [A]. Brokers add their own. FDXS and MES margins: [N].
- **Implied financing.** CME: the June/September 2026 equity roll implied 3-month SOFR + 81 bp, against + 38 bp a year earlier, the richest June roll since at least 2007 [7] [S]. Nasdaq-100 figure: [N]. Hazelkorn, Moskowitz, Vasudevan (2023) show the basis moves with demand for leveraged exposure [9] [S].
- **Commissions.** LYNX, Eurex: EUR 2.00 a contract, Mini-DAX 1.50, Micro-DAX 0.99 [10] [S]. comdirect: index futures EUR 4.50, Mini-DAX 2.50, minimum EUR 9.90 an order [10] [S]. IBKR CME micro: USD 0.10-0.25 plus exchange fees [10] [S].

**BaFin general order of 30 Sep 2022, in force 1 Jan 2023** [4] [V]. It prohibits marketing, distributing and selling futures to retail clients domiciled in Germany, except when (a) the firm contractually excludes an additional payment obligation, meaning no claim on the client's other assets after forced liquidation, (b) the client confirms before each trade that it is a hedge, or (c) an old position is closed. Professional clients are not affected.

**Implementation at LYNX/IBKR** [5] [S]: only cash set aside for futures is at risk; margin from free cash only; margin above EUR 50,000 per underlying class is doubled on the excess; no intraday margin; an opt-in lets the whole free cash secure futures. Whether other brokers follow the same rules: [N].

## 2. Listed options

- EU access: PRIIPs covers options and a broker must block a product without a key information document [11] [S]. Eurex options are offered by German brokers (comdirect: stock options EUR 1.50 a contract, minimum 9.90 [10] [S]). Whether US **index** options (SPX, NDX) and QQQ options are open to a German retail client at IBKR: [N], sources conflict.
- **Box spreads:** implied rate on SPX averaged about 32 bp over SOFR and reached 69 bp in August 2026 [12] [S] (Cboe commentary, a party with an interest). Van Binsbergen, Diamond, Grotteria (2022) find box rates above Treasury yields, about 10-30 bp by a NY Fed summary [13] [S]. A retail client pays spreads on four legs on top: [N]. Eurex box rates: [N].
- Long options need no margin. Embedded leverage as in options earns lower risk-adjusted returns (Frazzini, Pedersen 2022) [14] [S].
- **Typical spreads for long-dated deep in-the-money index calls:** [N]. I found no study. This is the largest gap for any option-based candidate; check live quotes.

## 3. Securities-backed loans

Brokerexperte, "last updated December 2026" [15] [S]. Spread over 3-month Euribor of about 2.68% implied by the same table [A].

| Broker | Nominal rate | Spread [A] | Loan-to-value, stocks |
|---|---|---|---|
| Scalable (PRIME+ / FREE) | 3.75% / 4.75% | 1.1 / 2.1% | 75% |
| DEGIRO (interest on the full approved line) | 4.75% | 2.1% | 33-70% by profile |
| Traders Place, Finanzen Invest | 5.68% (Euribor + 3%) | 3.0% | [N] |
| flatex | 6.25% | 3.6% | 50% |
| comdirect | 6.55% | 3.9% | 70% |
| Consorsbank | 7.55% | 4.9% | 70% |

- IBKR Pro: benchmark + 1.5% on the first tier; EUR about 3.8-4.1%, USD about 5.4-5.6%, snapshots disagree [16] [S]. The page refuses automated reading. Trade Republic: nothing found [N].
- Loss beyond the account is possible: it is a loan [A]. Margin-call deadlines and sale order are in each broker's terms: [N]. A lender can cut loan-to-value in a crisis [N].

## 4. Knock-outs, factor certificates, warrants

- **Financing:** the issuer adds benchmark plus a margin to the financing level each day, for example Euribor + 3%, and may change the rate [1] [V]. Short turbos can carry a negative rate. One issuer shows 4.00% p.a. on bond-future turbos [17] [S].
- **Knock-out:** the product expires at once when the barrier is touched; residual value is minimal [1] [V]. A later recovery does not help. The client bears no more than the stake; the issuer bears the gap beyond the barrier.
- **Other risks** [1] [V]: unsecured issuer credit risk; the issuer is usually the only counterparty and need not quote; in July 2024 pricing was suspended for about 37% of actively traded turbos, on average 382 seconds; issuers can terminate.
- **Costs:** issuers' own average total cost in key information documents 8.2% (spread, premium, financing); under 5% for 56% of turbos [1] [V].
- **Outcomes** [1] [V]: 543,000 German retail clients, 2019-2023: **74.2% lost money**, average EUR 6,358, total over EUR 3.4 billion. The loss share rose with trade count, from 70% to 91%. Average holding period 8 days. Dutch AFM: 68% lost, 2017-2018; losses rise with leverage [18] [S].
- **BaFin rules since 16 June 2026** [1] [V] for the measures, [19] [S] for the date: warning "7 out of 10 lose", no incentives, a knowledge test (six of six, valid six months). No leverage limit; ESMA says it may not be enough.
- **Pricing:** Entrop, Scholz, Wilkens (2009) find the open-end certificate formula favours the issuer [20] [S]. Newer issuer-margin estimates for knock-outs: [N].
- **Factor certificates:** daily reset, so path dependence as with leveraged funds; BaFin found retail holders keep them for months and often lose everything [21] [S]. Current fees and spreads: [N].

## 5. CFDs

- ESMA 2018, now national: 30:1 to 2:1, 20:1 major indices, 5:1 single stocks, close-out at 50% of required margin, negative-balance protection per account, standard loss warning [22] [S]. ESMA confirmed the scope in Feb 2026 [S].
- Index holding cost at CMC: reference rate + 0.0082% a day for long positions [23] [V], about 3.0% a year [A]. German brokers commonly charge a 2-3% markup [S].
- Loss share: 70% of retail accounts at CMC lose money [23] [V]. Counterparty risk: the CFD is a claim on the provider [A].

## 6. Exchange-traded products

- **WisdomTree US Efficient Core UCITS** (90% US equity, 60% bond futures), IE000KF370H3: TER 0.20%, about EUR 20m [24] [S]. Small; closure risk.
- **Managed futures UCITS:** iMGP DBi, LU2951555403 (EUR) and LU2951555585 (USD): 0.75%, about USD 698m in Sep 2026. BNP Easy Managed Futures 0.60% [25] [S].
- **Gold:** WisdomTree Gold 2x ETC, JE00B2NFTL95: 0.98% plus swap costs [N], about EUR 50m [26] [S]. It is a debt security, not UCITS.

## 7. Tax (private investor, private assets)

- Flat tax 25% plus solidarity surcharge, 26.375% before church tax [N, not re-read].
- EUR 1,000 allowance (2,000 joint); actual expenses, including loan interest, are excluded, §20(9) EStG [2] [V].
- Futures and other forward deals are capital income, §20(2) no. 3 [2] [V].
- **Loss offsetting:** the Annual Tax Act 2024 removed the EUR 20,000 yearly cap on derivative losses and on worthless positions [27] [S]; the current text shows no such cap [2] [V]. Still: losses on **shares** offset only share gains; capital losses never offset other income [2] [V]. The statute page notes the share-loss rule was found unconstitutional and applies until replaced, at the latest end 2027 [2] [S, via a page summary; check].
- **Partial exemption:** equity fund = more than 50% in equity holdings under its investment terms, §2(6) InvStG [3] [V]; then 30% exempt (mixed fund, at least 25%: 15%). Swaps give no equity quota by themselves; a swap fund qualifies only if its own basket does. justETF shows 30% for LQQ [28] [S]; check the other 2x funds one by one. ETPs, certificates and ETCs are not funds: no exemption [A].
- **Financing deductibility:** swap, roll and turbo financing lower the price and so the taxable gain; loan interest does not [A].
- **Short options** (incl. a short box): premiums are taxed when received, §20(1) no. 11; legs closed in a later year may not net in the same year [29] [S]. Tax treatment of a box as borrowing: [N].
- **Vorabpauschale** (accumulating funds): base rate 2026 3.20% [30] [S], times 70% = 2.24% of the start value, capped at the year's gain. For an equity fund about 0.41% of value in tax [A] (2.24 x 0.7 x 0.26375). Later credited against the sale gain.

## 8. Currency for a euro investor [A]

| Instrument (USD underlying) | What is exposed to EUR/USD |
|---|---|
| Future, CFD | only profit, loss and USD margin cash, not the notional. You pay the **USD** rate in the financing |
| 2x UCITS fund, unhedged | your invested amount once, not twice |
| USD margin loan against USD stocks | your equity only |
| EUR loan buying USD stocks | the whole position |
| Long option | the premium's value |
| Turbo, factor (not quanto) | the stake; quanto versions charge for the hedge [N] |

USD rates are above EUR rates. Do not compare a USD futures cost with a EUR loan rate without this.

## (b) What fits which strategy

| Strategy | Cheapest | Safest | Note |
|---|---|---|---|
| Index exposure held for months | futures (roll about 0.4-0.8% over SOFR, commissions small) | unlevered ETF plus a slice in a 2x UCITS fund | futures only if the account takes about EUR 35k+ per contract and keeps free cash |
| Exposure switched monthly | futures (finest costs; step size is coarse) | switch between a 2x UCITS fund, a 1x ETF and cash | monthly sales realise tax in both |
| Stock book of 10 to 30 names | IBKR or Scalable loan (round-one limits forbid this for single stocks) | shares fully paid; add beta with a 2x index fund | 10-30 turbos or CFDs: not recommended |
| Diversified multi-asset book | micro and Eurex futures, but sizes need a six-figure account | UCITS funds: capital-efficient, managed futures, 2x gold ETC | the UCITS menu is narrow and partly small |


Round one's 1.5x limit suffices for all four. None needs turbos, factor certificates or CFDs.

## (c) Three facts most likely to be wrong or outdated, and a ten-minute check

1. **Loan rates** (aggregators, IBKR snapshots disagree). Open the broker's own price list and the IBKR margin page; note the date, tier and benchmark.
2. **Futures conditions at the broker** (from one LYNX page: free cash only, doubling above EUR 50,000). Ask the broker's support or read its "BaFin futures" page: what counts as margin, which positions are liquidated, what one MNQ costs in margin today.
3. **Futures financing** (81 bp is one rich S&P quarter; no Nasdaq figure). Open CME's Quarterly Roll Analyzer before the March 2027 roll and read the Nasdaq-100 implied rate against 3-month SOFR.

Also worth a check: the tax status of each leveraged fund (issuer tax data or the broker's security page).

## Could not verify

US index options for German retail; deep in-the-money call spreads; box access and tax; Nasdaq-100 roll spread; MES and FDXS margins; factor certificate and warrant costs; leveraged bond products; loan margin-call terms; swap spreads in 2x funds; Trade Republic lending; futures rules at brokers other than LYNX/IBKR.

## (d) Sources (read depth: full, part, summary = page read through an automated summary, excerpt = search snippet)

1. ESMA opinion on BaFin turbo measures, 24 Nov 2025, https://www.esma.europa.eu/sites/default/files/2025-11/ESMA35-243228190-7836_ESMA_opinion_on_BaFin_PI_measures_on_turbos.pdf, full
2. §20 EStG, https://www.gesetze-im-internet.de/estg/__20.html, summary with quotes
3. §2 InvStG, https://www.gesetze-im-internet.de/invstg_2018/__2.html, summary with quotes
4. BaFin general order on futures, 30 Sep 2022, https://bafin.de/SharedDocs/Veroeffentlichungen/EN/Aufsichtsrecht/Verfuegung/vf_20220930_Allgemeinverfuegung_Produktintervention_bezueglich_Futures_en.html, part
5. LYNX, futures for retail clients, https://www.lynxbroker.de/service/produkte-und-regularien/regularien/futureshandel-kleinanleger/, summary
6. CME MNQ margins, https://www.cmegroup.com/markets/equities/nasdaq/micro-e-mini-nasdaq-100/margins, excerpt
7. CME 2026, https://www.cmegroup.com/articles/2026/funding-the-us-equity-market-to-new-heights.html and https://www.cmegroup.com/newsletters/quarterly-equity-index-recap/2026-july-equity-index-recap.html, excerpt
8. Eurex, STOXX US and MSCI futures, https://www.eurex.com/ex-en/markets/idx/stx/stoxx-us, https://www.eurex.com/ex-en/markets/idx/micro-product-suite, excerpt
9. Hazelkorn, Moskowitz, Vasudevan, J. of Finance 2023, https://www.nber.org/papers/w26773, excerpt
10. https://www.lynxbroker.de/wissen/boersenplaetze-in-deutschland/eurex-handel, https://www.comdirect.de/wertpapierhandel/options-and-futures-trading-vorteile.html, https://www.interactivebrokers.com/en/trading/micro-futures-comparison.php, excerpt
11. IBKR PRIIPs FAQ, https://www.interactivebrokers.com/support/faq/content/priips-overview-1117389637, excerpt
12. Cboe, week of 3 Aug 2026, https://www.cboe.com/insights/posts/week-of-8-3-2026-the-fed-holds-but-bond-volatility-breaks-higher, summary
13. Van Binsbergen, Diamond, Grotteria, JFE 2022, https://lbsresearch.london.edu/1821, excerpt, and https://libertystreeteconomics.newyorkfed.org/?p=24920, excerpt
14. Frazzini, Pedersen, Embedded Leverage, https://www.nber.org/papers/w18558, excerpt
15. https://www.brokerexperte.de/bester-broker-fuer-wertpapierkredit/, summary
16. https://www.interactivebrokers.com/en/trading/margin-rates.php, excerpt
17. https://zertifikate.morganstanley.com (product pages), excerpt
18. AFM 2020, https://www.afm.nl/~/profmedia/files/onderwerpen/turbo/afm-turbos-report-eng.pdf, excerpt
19. https://gomoll.legal/blog/turbo-zertifikate-bafin-allgemeinverfuegung and search results on the effective date, excerpt
20. Entrop, Scholz, Wilkens, J. of Banking and Finance 2009, https://cris.fau.de/publications/114112944/, excerpt
21. BaFin 2020, https://www.bafin.de/ref/19619610, excerpt
22. ESMA 27 Mar 2018, https://www.esma.europa.eu/press-news/esma-news/esma-agrees-prohibit-binary-options-and-restrict-cfds-protect-retail-investors, excerpt
23. CMC Markets, https://www.cmcmarkets.com/de-de/cfd-trading/cfd-haltekosten, summary
24. https://www.justetf.com/en/etf-profile.html?isin=IE000KF370H3, excerpt
25. https://www.justetf.com/en/etf-profile.html?isin=LU2951555403, https://www.etfstream.com/articles/managed-futures-etfs-spring-to-life-in-europe, excerpt
26. https://www.justetf.com/en/etf-profile.html?isin=JE00B2NFTL95, excerpt
27. https://ecovis-kso.com/blog/verlustverrechnung-termingeschaefte-2024/, https://www.haufe.de/id/beitrag/einkuenfte-aus-kapitalvermoegen-1114-verluste-aus-termingeschaeften-HI9285888.html, excerpt
28. https://www.justetf.com/de/etf-profile.html?isin=FR0010342592, summary
29. https://www.ast-tax.de/blog-2026-optionen-stillhalter.html, excerpt
30. https://www.haufe.de/steuern/finanzverwaltung/18-abs-4-invstg-basiszins-zur-berechnung-der-vorabpauschale_164_481896.html, excerpt
