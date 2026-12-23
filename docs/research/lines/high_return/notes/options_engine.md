# Options as the return engine: the buying and structuring side

Written 23 Dec 2026. No backtest and no performance figure of my own. Every number is quoted from the source
named; "(my arithmetic)" marks sums on published figures. [n] points to section 5.

Closest knowledge-base entries: `x_buy_write_funds`, `x_protective_put_index`, `x_iron_condor_index`,
`x_variance_risk_premium`, `idea_w2_15`, `idea_x4_16` (all on the selling side or on signals), and
`line_high_beta`, `x_core_leverage_drawdown` (leverage). Nothing on bought options or option financing exists.

**Short answer.** Bought options are not a return engine. Nobody pays the buyer. Short-dated and out-of-the-money
calls are the most expensive leverage there is. Long-dated, deep in-the-money index calls are roughly fairly
priced. That makes them a financing tool with a floor, not a source of return.

## 1. The evidence

**1.1 What a bought call earns, by moneyness and maturity**

Frazzini and Pedersen [1], OptionMetrics 1996 to 2010, delta-hedged return above T-bills in % **a month**, mid
quotes, calls and puts averaged, value-weighted. Index options (12 indices):

| | 1 month | 3 months | 6 months | 12 months | over 12 |
|---|---|---|---|---|---|
| Deep out of the money (delta 0 to 0.2) | -33.9 | -11.7 | -4.2 | -1.1 | -0.3 |
| At the money | -8.4 | -3.8 | -1.6 | -0.2 | +0.1 |
| Deep in the money (delta 0.8 to 1) | -1.9 | -0.6 | -0.1 | 0.0 | -0.1 (t -0.4) |
| Embedded leverage, deep in the money | 11.6 | 6.9 | 5.3 | 4.1 | 3.3 |

- Stock options show the same shape: -24.7 for one-month deep out-of-the-money, +0.3 (t 1.9) for deep
  in-the-money beyond 12 months, where embedded leverage is 2.4 [1].
- Reading: the price of leverage rises steeply with the leverage embedded. At 12 months and more, deep in the
  money, the cost above financing is indistinguishable from zero, before spreads.
- Constantinides, Jackwerth and Savov [2]: S&P 500 calls mixed with cash to a target beta of one, rebalanced
  daily, mid quotes, April 1986 to January 2012. The index earned 0.86% a month. The 30-day call portfolios
  earned 0.49% (10% in the money), 0.21% (at the money), 0.03% and -0.02% (5% and 10% out). The 90-day ones:
  0.51%, 0.37%, 0.31%, 0.21%. Realised betas were below one (as low as 0.56), so part of the gap is less
  exposure. Spreads were about 5% of price at and in the money and two to three times that out of the money.
- Israelov, Nielsen and Villalon [3], S&P 500 1986 to 2014: of 7.6% a year equity premium, the front-month
  at-the-money long call collected 3.1% and paid 1.8% of it as volatility premium. It kept 1.3%. The covered
  call kept the rest.
- Coval and Shumway [4]: in theory calls earn more than the index; in their data zero-beta straddles lost
  about 3% a week. Options carry a second priced risk, and the buyer pays for it.
- Single stocks are worse. Ni [5]: one-month calls more than 15% out of the money averaged -28%, 1996 to 2005,
  at mid. Boyer and Vorkink [6]: options sorted on expected skewness differ by 10% to 50% a week. Hu and Jacobs
  [7]: call returns fall as the stock's volatility rises. Byun and Kim [8]: calls on lottery-like stocks trail
  by 10% to 20% a month.
- Retail outcomes [9], November 2019 to June 2021: a loss of $2.1 billion at a 10-day horizon, $6.4 billion
  paid in spreads, losses concentrated in bought short-dated options. Quoted spread on weekly options 12.6%
  (effective 6.6%). Options on S&P 500 stocks: 17.2% average quoted spread (Muravyev and Pearson, quoted in [9]).
- After 2010 the insurance premium shrank. The desk's own PPUT rerun found alpha +1.6% a year (t 0.7), and
  Dew-Becker and Giglio (2025, in the team E report) find option alphas near zero. So the floor is priced about
  fairly now. Fair, not cheap.

**1.2 Stock replacement with long-dated deep in-the-money calls**

By put-call parity a European call equals the index, minus a loan of the strike, minus dividends, plus a put at
the strike. The holder pays two things.

- **Interest at the option-implied rate.** The "box rate" from SPX options averaged about 35 bp above Treasuries
  at one year, January 1996 to April 2023, nearly flat from six months to three years, about 130 bp at the peak
  of October 2008, 20 to 40 bp in recent years [10]. The desk charges T-bill plus 2.5% for a margin loan
  (amendment A1). At 1.5 times exposure the difference is about 1.1 points a year on capital (my arithmetic:
  0.5 x 2.15).
- **The put, which is the floor.** Table above: about zero excess cost at 12 months and more.
- **Roll rule the table supports:** buy 12 months or longer, roll before about 6 months remain. The loss rate
  goes from -0.1 at six months to -0.6 at three and -1.9 at one.
- **Published tests of LEAPS against a leveraged fund or a margin loan: none found.** One extended search
  returned broker blogs only.
- **German tax.** Gains on options are taxed when realised, so every roll is taxed, with no partial exemption.
  Equity funds have 30% of income exempt (§ 20(1) InvStG) [11]. The 20,000 euro cap on derivative losses was
  repealed back to 2021 [12]. The expiry of a bought option is a deductible loss (BFH 2016, BMF letter of
  12 April 2018) [13].

**1.3 Options on momentum stocks**

- "Option momentum" (Heston, Jones, Khorram, Li, Mo 2023 [14]) is about delta-neutral straddles, 1996 to 2019.
  It is a volatility trade that needs written options. A related working paper [15] states a median spread of
  14% on its option portfolios: profitable at half the quoted spread, losing at the full spread.
- Goyal and Saretto [16]: the short-straddle leg falls to 4.1% a month at the full quoted spread. Again selling.
- An, Ang, Bali and Cakici [17]: stocks whose call implied volatility rose earn about 1% a month more. That is
  a stock signal that needs option data (`idea_w2_15`), not a reason to buy calls.
- I found no paper showing that calls on past winners earn more than the stocks. Section 1.1 points the other
  way: momentum leaders are volatile, lottery-like names, where calls are dearest and spreads widest.

**1.4 Structures in the Cboe family**

- In the store: BXM, BXY, BXMD, BXMW, PUT, WPUT, PUTR, BXRD, CMBO, CNDR, BFLY, PPUT, PPUT3M, CLL (unreliable),
  CLLZ, VXTH. **None buys calls for exposure.**
- Not in the store: RXM buys a 25-delta monthly SPX call, writes a 25-delta put, holds T-bills [18]. SPEN gives
  twice the S&P 500 gain up to a cap and the full loss, over one year, at no premium [19]. Nasdaq-100: only
  buy-write indices (BXNT, BXNH) [20].
- Collars: CLL earned 3.2% a year above cash against 7.3% for the index, 1986 to 2014, beta 0.62 [21].

**1.5 Financing through options**

- A sold box is a loan at the box rate. It must use European, cash-settled index options [22].
- The retail accident: in January 2019 a Robinhood client sold boxes on American-style options, was assigned
  early and lost more than $57,000 on $5,000 [23].
- A practitioner reports that at Interactive Brokers a box needs portfolio margin in practice and counts like a
  margin loan; about 10 to 30 bp over Treasuries in his trades [24] (anecdote).
- A synthetic long (long call, short put) has no floor and needs margin for the put. A bought call is paid in
  full and needs none. **The deep in-the-money call is the box rate without a margin account.**

**1.6 Access and data**

- Interactive Brokers states that listed options have key information documents and are open to EEA retail
  clients [25]. Options on US-listed ETFs (SPY, QQQ): the page was refused, not verified.
- Eurex lists options on iShares UCITS ETFs, including iShares Core S&P 500: physical delivery, American
  style [26].
- Alpaca paper: options on, SPX and XSP since July 2026, history from February 2024 (team E report).

| Free source | What the pages say |
|---|---|
| DoltHub `post-no-preference/options` | From February 2019, greeks and volatility history, daily updates, clone without account [27]. Symbols, bid and ask fields and licence not seen (page did not render). |
| OptionsDX | Title says free; SPX, VIX, SPY, BTC, up to 1-minute; a shop with cart and account links. Years, terms and whether free files need an account are not stated on the front page [28]. |
| Others | Cboe DataShop: end-of-day quotes from January 2012, paid. QuantConnect: index options free inside its cloud only, account needed [29]. Kaggle: nothing found. |

## 2. The case against

1. **No engine.** The best case for the buyer is a fair price. All return is market exposure.
2. **The fair-price evidence is at mid quotes and ends in 2010 or 2012.** I found no published spread for
   12-month deep in-the-money index calls.
3. **Tax can cancel the financing saving.** A yearly roll gives up deferral and the 30% exemption (my reading
   of [11]; whether a leveraged UCITS fund qualifies was already open in round one).
4. **The floor holds per option life, not across rolls.** A second bad year loses a second premium.
5. **Exposure falls after a loss** (delta falls). That is the pattern the desk's five drawdown-rule records
   describe: protected, then under-invested in the rebound.
6. **Leverage lowers the Sharpe ratio** (round one). Options do not change that.
7. **Poor fit with a monthly switching rule** (round-one P1): each switch pays the option spread.
8. **Operations:** expiry dates, strikes, contract size (SPX multiplier 100), one wrong order.
9. **Power.** Raw 30-day at-the-money call returns: -3.9% a month with a standard error of 8.5 over 26 years
   [2]. Option return samples decide little [30].

## 3. Candidates

**C1. Index call replacement ("leverage with a floor").**
- Engine: market exposure, financed at the option-implied rate, with the loss capped at the premium. Nobody
  pays; it is cheaper borrowing plus insurance at about fair value.
- Holding: European index calls, 12 to 24 months, delta 0.8 or more, on XSP or SPX (or the Nasdaq-100 or
  Eurex equivalents), rolled at about 6 months; the rest in a money-market fund. Through Interactive Brokers.
- Expected return: that of the index at the chosen exposure, less Treasury plus about 0.35% on the borrowed
  part [10], less spread and tax. Against the desk's loan assumption: about +1.1 points a year at 1.5 times (my
  arithmetic). All of it is market exposure. Volatility: about 1.5 times the index at the start, lower after
  falls.
- Worst loss: the premium. With embedded leverage 3.3 [1], 1.5 times exposure puts 46% of capital in calls, 2
  times puts 61% (my arithmetic). That is the loss if the index ends about 30% lower. Over several rolls there
  is no bound.
- Must beat: a 2x daily UCITS fund blended to the same exposure, and a margin loan, after tax.
- Data: quoted spreads can be read live for free. History: DoltHub from 2019 if it holds index or ETF chains
  (not verified); otherwise rebuilt by parity from index, T-bill and VIX1Y in the store, with model error.
- What a sample can decide: the cost difference between three ways of holding the same index is a paired
  comparison with little noise; seven years can show a gap of a point a year. It cannot show that leverage
  pays.
- Limit: this direction suggests stating the round-one limit as premium at risk (for example at most 45% of
  capital per option life) next to the 1.5 times exposure cap.

**C2. Box loan for the existing book.**
- Engine: none; a cheaper loan (Treasury plus 0.2% to 0.4% [10][24]) for index exposure up to the agreed 1.5
  times.
- Saving: 0.35 to 1.1 points a year on capital at 1.5 times, depending on the loan it replaces (my arithmetic).
- Worst loss: that of the levered book, with margin calls, and no floor.
- Open: whether an EU retail account gets the margin treatment. If not, C2 does not exist.

**C3. Twice the upside to a cap (the SPEN structure).**
- Engine: gives up gains above the cap for double gains below it; who pays is unclear, probably nobody.
- Expected return: near the index, less in strong years. The upside is the poorly paid part of equity risk [3].
- Worst loss: the index's own.
- Test: Cboe index history if the file is served like the others (not verified); launched July 2016, earlier
  values back-calculated. It joins a family where the desk found nothing (team E2).

## 4. Ranking

1. **C1**, as an instrument choice for index leverage, not as a strategy. It needs a cost measurement, not a
   backtest.
2. **C2**, if access exists.
3. **C3: drop first.** The cap binds in exactly the years that make a Nasdaq investor's return.

Not proposed: calls on momentum stocks or on the leaders board (1.1, 1.3), any short-dated or out-of-the-money
call, RXM (the closed selling family plus an expensive call), collars.

## 5. Sources and read depth

1. Frazzini, Pedersen, "Embedded Leverage", NBER WP 18558 (2012; RAPS 2022), https://w4.stern.nyu.edu/facdir/lpederse/papers/EmbeddedLeverage.pdf, working paper: abstract, sections 1 and 2, Tables III and IV read
2. Constantinides, Jackwerth, Savov, "The Puzzle of Index Option Returns" (RAPS 2013), Konstanz WP 2012-35, http://www.uni-konstanz.de/FuF/wiwi/workingpaperseries/WP_Constantinides-Jackwerth-Savov_35-12.pdf, data section, Tables III and A.2 read
3. Israelov, Nielsen, Villalon, "Embracing Downside Risk", J. of Alternative Investments 2017, https://www.aqr.com/-/media/AQR/Documents/Journal-Articles/JoAI-Embracing-Downside-Risk.pdf, equity section read
4. Coval, Shumway 2001, J. of Finance, https://econpapers.repec.org/RePEc:bla:jfinan:v:56:y:2001:i:3:p:983-1009, abstract
5. Ni, "Stock Option Returns: A Puzzle" (2008), via https://www.cxoadvisory.com/equity-options/returns-for-call-options-on-individual-stocks/, secondary summary
6. Boyer, Vorkink 2014, J. of Finance, https://scholarsarchive.byu.edu/facpub/8927, abstract
7. Hu, Jacobs 2020, JFQA, https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/volatility-and-expected-option-returns/EE41728DD4BDD83E333298737A28E02F, abstract
8. Byun, Kim 2016, JFE, https://econpapers.repec.org/RePEc:eee:jfinec:v:122:y:2016:i:1:p:155-174, excerpt
9. Bryzgalova, Pavlova, Sikorskaya 2023, J. of Finance, https://lbsresearch.london.edu/id/eprint/2827/, introduction and section on maturities read
10. van Binsbergen, Diamond, Van Tassel, "Options for Calculating Risk-Free Rates", Liberty Street Economics, 2 Oct 2023, https://libertystreeteconomics.newyorkfed.org/2023/10/options-for-calculating-risk-free-rates, full post; the JFE 2022 paper behind it not opened
11. § 20 InvStG, https://www.gesetze-im-internet.de/invstg_2018/__20.html, paragraph 1 read
12. KPMG tax note, December 2024, https://kpmg.com/de/de/home/themen/2024/12/steuertipp-termingeschaeftsverluste-der-fiskus-gibt-nach.html, full page
13. Search excerpts on BFH IX R 48/14 and the BMF letter of 12 April 2018, e.g. https://www.iww.de/gstb/steuerrecht-aktuell/kapitalvermoegen-verluste-aus-dem-verfall-von-optionen-steuerlich-abziehbar-n93262, excerpt
14. Heston, Jones, Khorram, Li, Mo 2023, J. of Finance, https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.13279, abstract and excerpts
15. Heston, Li, "Option Momentum", working paper, https://www.aeaweb.org/conference/2021/preliminary/paper/7BbeeRs6, abstract and section 5 read
16. Goyal, Saretto 2009, JFE, https://econpapers.repec.org/RePEc:eee:jfinec:v:94:y:2009:i:2:p:310-326, excerpt
17. An, Ang, Bali, Cakici 2014, J. of Finance, https://www.nber.org/papers/w19590.pdf, excerpt
18. Cboe, RXM methodology, https://cdn.cboe.com/resources/indices/governance/RXM_Methodology.pdf, objective read
19. Cboe, SPEN methodology, https://cdn.cboe.com/resources/indices/documents/SPEN_Methodology.pdf, pages 1 to 3 read; launch from https://ir.cboe.com/news/news-details/2016/CBOE-Launches-Second-Index-Series-That-Targets-Investment-Outcomes-07-06-2016/default.aspx, excerpt
20. Cboe benchmark index list, https://www.cboe.com/us/indices/benchmark_indices, list read (names only)
21. Israelov, Klein 2016, J. of Alternative Investments, figures via https://www.cxoadvisory.com/?p=27965, secondary
22. Options Industry Council, "Option Box Spreads for Investors" (2025), https://www.optionseducation.org/getmedia/1dcd759e-d52b-4323-8095-c3a343cab824/Box-Spreads-Paper_2025.pdf, full; Cboe, https://www.cboe.com/insights/posts/spx-box-spreads-what-every-advisor-should-know, full
23. Wikipedia "Box spread", citing MarketWatch, 22 Jan 2019, https://www.wikipedia.org/wiki/Box_spread, excerpt
24. Blog, https://earlyretirementnow.com/2021/12/09/low-cost-leverage-box-spread/, full (anecdote)
25. Interactive Brokers knowledge base, PRIIPs, https://ibkb.interactivebrokers.com/node/2993, excerpt (page refused)
26. Eurex ETF options factsheet, https://www.eurex.com/resource/blob/2653532/4abbb387916fd2cb3f377888332de0fc/data/factsheet-ETF-Options.pdf, excerpt
27. DoltHub blog, http://www.dolthub.com/blog/2020-09-30-september-dataset-spotlight/ and https://www.dolthub.com/blog/2024-09-27-dolt-post-no-preference/, both read
28. https://www.optionsdx.com/, front page read
29. Search excerpts: https://datashop.cboe.com/option-quotes-end-of-day-with-calcs, https://www.quantconnect.com/data/algoseek-us-index-options
30. Broadie, Chernov, Johannes 2009, RFS, https://papers.ssrn.com/abstract=965739, abstract and excerpt

**Could not verify**

- Quoted spreads of 12 to 24 month deep in-the-money calls on SPX, XSP, NDX or Eurex indices.
- Any published comparison of LEAPS with a leveraged fund or a margin loan.
- Margin rules for a sold box, a synthetic long or a short index put for an EU retail client; whether portfolio
  margin is offered to such a client (broker pages returned 403).
- Whether EU retail clients may trade options on SPY or QQQ, and what happens on exercise.
- Access to Eurex index options (OESX, ODAX) through German brokers, their key information documents and
  available maturities; XSP and Nasdaq-100 mini contracts and their longest expiries.
- Tax treatment of the four legs of a box in Germany; whether option interest is in effect deductible where
  margin interest is not. Not tax advice in any part.
- DoltHub options: symbols, index or ETF chains, bid and ask, licence. OptionsDX: years, terms, account.
- Whether Cboe serves RXM and SPEN history files like those in the store.
- Frazzini and Pedersen's published version (2022) and the published text of [2], [4] to [8], [14], [16], [17].
- Boyer and Vorkink, Ni and Byun and Kim by moneyness of calls: abstracts or summaries only.
