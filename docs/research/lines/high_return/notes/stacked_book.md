# Stacked book: portable alpha, return stacking, capital-efficient portfolios (23 Dec 2026)

Evidence note, no backtest. Figures are quoted from sources or from the desk's records. Arithmetic of mine is
marked **(mine)**. Closest knowledge-base entries: `multi_premium`, `rb_core`, `x_core_leverage_drawdown`,
`x_core_hedged_residual`, `x_independent_bets`, `x_rebuilt_books`, `idea_t02`, `line_futures_trend_carry`,
`line_high_beta`. No entry on stacking or portable alpha exists.

**In short.** A stack holds two things with one unit of capital. It earns the second source's return above
T-bills, minus the financing in the first leg (0.3 to 0.8% a year, 1.4% at the 2024 peak). It is a container, not
an engine. With the desk's own book as second source it adds about 0.6 to 1.9 points a year to the index before
German tax. Its live relatives (PIMCO since 1995, the 90/60 fund since 2018, the stocks-plus-trend fund since
2023) all earned slightly less than the plain index, with deeper losses in 2008 or 2022.

## 1. The evidence

**Leverage aversion.** Asness, Frazzini, Pedersen (2012) [1]: US stocks and bonds 1926-2010, risk parity levered to
market risk beat the value-weighted market by 4.15% a year (t 2.95) when financed at T-bills. Their own table B1:
at LIBOR (62 bp above T-bills) the lead is 1.81% (t 1.29). In the broader sample 1973-2010 it is 1.84% (t 1.43)
at T-bills and 1.25% (t 0.97) at LIBOR.

**The critique.** Anderson, Bianchi, Goldberg (2012) [2], same period, table 1: levered risk parity earned 6.87%
above T-bills at 16.3% volatility (Sharpe 0.42) when financed at T-bills, 5.06% (0.31) at the Eurodollar rate, 4.15%
(0.25) after trading costs. 60/40 earned 4.77% at 11.7% (0.41). The lead over 60/40 goes from +2.10% (p 0.03) to
+0.29% (p 0.40) to -0.51%. In 1946-1982 the market and 60/40 beat risk parity. Their formula: a book levered
L times loses (L-1)/L x (borrowing spread / unlevered volatility) of Sharpe ratio.

**The oldest live stack.** PIMCO StocksPLUS (S&P 500 futures over an actively managed bond book, PSTKX) against
Vanguard's index fund, 23 Jan 1995 to 18 Dec 2026, both net: 10.70% against 10.91% a year. 2008: -45.3% against
-37.0%. 2009: +42.0% against +26.5%. 2022: -21.2% against -18.2%. Largest loss -62.6% against -55.3% [3]. No extra
return after fees in 32 years, and a deeper hole in both crises.

**2008.** Institutional Investor (2010) [4]: some portable alpha portfolios fell 30% or more; San Diego County
paid "hundreds of millions" to cover losses on the index leg; money markets froze, so cash that existed could not
be used. Man Group (2026) [5]: "Liquidity management was a major
contributor to the failure of portable alpha in 2008." In their model (S&P 500 plus the SG Trend index) free cash
fell to 7% in October 2008 and similarly in March 2020; a 20% buffer would not have survived. They ask for 10%
margin plus at least 30% free cash. Man (2020) [6]: margin on a 60/40 futures portfolio rose from about 10% to
nearly 40% within March 2020. AQR's two papers since 2020 [7] argue for portable alpha because index valuations
are high; I could read only the abstracts, which hold no figures.

**Capital-efficient funds, live.** WisdomTree 90/60 (US fund NTSX), 2 Aug 2018 to 18 Dec 2026: 11.64% a year
against 13.74% for the S&P 500 fund VOO. 2022: -25.8% against -18.2%. Largest loss -31.3% (Dec 2021 to Oct 2022)
against -34.0% (2020) [8]. Return Stacked US Stocks and Managed Futures (RSST, fee 0.99%), from 5 Sep 2023: 16.78% a
year to 30 Nov 2026 against 17.89% for the S&P 500 (two months earlier it led, 21.39% against 20.48%) [9]. Its
largest loss was -30.8% (10 Jul 2024 to 8 Apr 2025) against -18.7% for VOO; the trend fund DBMF lost 15.6% over
the same dates [10]. Both legs fell together. Its sibling with Treasuries (RSSB) also trails its benchmark [11].

**Published back-histories (promotional, gross, hypothetical).** Hoffstein (2026) [12]: Jan 2000 to Dec 2025, 100%
equities plus a 20% managed-futures overlay earned 8.7% a year against 7.7%. For 100% S&P 500 plus 100% SG Trend:
2008 -23.3% against -37.0%, 2022 +5.0% against -18.1% [13, excerpt only].

**The financing.** D. E. Shaw (2025) [14]: the spread implied in S&P 500 futures averaged about 0.3% in 2021-2023
and peaked above 1.4% in December 2024, because demand for levered long exposure met fixed dealer balance sheets.
CME reports 81 bp over SOFR for the June 2026 roll [15, excerpt, from round one]. Options: the rate implied in S&P 500 option prices was 31 to 34 bp above Treasuries in 2012-2019 and 21 to 26 bp
(12 months) in 2024-2025 [16]; another estimate is 34 bp over the overnight swap curve [17]. So the index leg costs
T-bills plus 0.3 to 0.8% in normal times and more exactly when everyone wants leverage.

**When bonds stop hedging.** AQR (2023) [18, excerpt]: the stock-bond correlation was negative in this century and
not in the last; it turns positive when inflation uncertainty dominates. The desk's own `rb_core` shows it: US
1979-2004 Sharpe 0.35 against 0.56 for 60/40 and a largest loss of 37% against T-bills, unlevered. In 2022 the SG
Trend index gained 27.4% (desk record) and gold was about flat in dollars and +6% in euros [19]. The retail
"Hedgefundie" mix (three-times funds on the S&P 500 and long Treasuries): 24.6% a year from May 2009 against 14.8%
for SPY, largest loss -70.6%, Sharpe 0.73 against 0.74 [20]. PIMCO's stocks-plus-long-bonds fund lost about 43% in
2022 [21, excerpt].

## 2. The case against

1. **No live stack has beaten its index**: PSTKX (32 years), NTSX (8 years), RSST (3 years) all trail.
2. **The second source is small.** Excess return is Sharpe ratio times volatility. `multi_premium` has 5.5%
   volatility. Arithmetic on the recorded figures **(mine)**, financing 0.5%:

   | Sharpe assumed | Book above T-bills | 100% stacked, after financing | 60% stacked, 40% cash, after financing and 0.2% cash drag |
   |---|---|---|---|
   | 0.78 (locked years, not blind) | 4.3% | +3.8 | +1.9 |
   | 0.57 (0.78 x 0.73, the desk's lesson 4) | 3.1% | +2.6 | +1.2 |
   | 0.39 (halved) | 2.1% | +1.6 | +0.6 |

3. **German tax takes most of the rest (mine, not checked by a tax source).** Futures gains are taxed at 26.4%
   when realised, at every roll. Gains in an accumulating equity fund are taxed at 70% of that and mostly on sale.
   On an 8% index year that is 0.6 points a year plus the lost deferral. At the halved Sharpe the futures stack is
   then about level with holding the index fund.
4. **Margin.** At Interactive Brokers through LYNX, a German retail client must meet futures margin from free
   cash, without a margin loan; other holdings cannot cover a shortfall, only the futures are sold [22]. So the book
   is no collateral. With 40% cash the futures leg survives an index fall of about 35% **(mine, margin 6.4%, no
   margin increase)**. In 2008 the owner would have sold the book to feed the margin or been closed out near the
   low.
5. **The book as tested cannot be bought from Germany.** It holds US-listed ETFs, a short in MUB and municipal
   closed-end funds. A German retail account needs UCITS substitutes; their tracking is unverified.
6. **Tail behaviour.** On the worst 5% of SPY days the paper core book (`portfolio_core`) falls 0.65 times as
   much, trend 0.05 (`x_independent_bets`). A stack on that book is mostly more equity. The figure for
   `multi_premium` is not on record.
7. **Levering the best book to equity risk fails on the desk's own numbers (mine).** To reach SPY's 19.3%
   volatility `multi_premium` needs 3.5 times. By the Anderson formula the Sharpe falls by 0.07 at futures-like
   financing, 0.19 at a 1.5% margin spread, 0.32 at the 2.5% of amendment A1. Recorded 0.78 becomes 0.59 at 1.5%,
   below SPY's 0.70 in the same years; halved 0.39 becomes 0.20. The book cannot be held through futures.
8. **Power.** The book's lead over 60/40 is +0.15 (-0.20 to 0.48). No sample the desk has can show that a stack
   beats the index per unit of risk.

## 3. Access from Germany

- **Futures.** Allowed since 2023 only where the broker excludes additional payments (BaFin, verified by the
  futures line) [22]. Contract sizes at index levels of 18 to 21 Dec 2026 **(mine)**: CME Micro S&P 500 (MES, USD 5
  a point) USD 36,700; Micro Nasdaq-100 (MNQ, USD 2) USD 55,800; Eurex Micro-DAX (FDXS, EUR 1) EUR 25,500;
  Micro-EURO STOXX 50 (FSXE, EUR 1) EUR 6,100; Mini-DAX (FDXM, EUR 5) EUR 127,300 [23]. I found no Eurex future on
  the Nasdaq-100 or S&P 500. On a 100,000 account one MNQ is a step of 56%.
- **Currency.** A US index future exposes only margin and running profit to the dollar, not the notional. With
  euro cash it behaves like a euro-hedged index fund. The gap can be large: in 2025 the US 90/60 fund made +18.8%
  in dollars and its unhedged UCITS twin +4.0% [8, 24] (I assume the second figure is in euros).
- **Without futures.** A UCITS fund with twice the daily index move on half the capital (Amundi Nasdaq-100 2x
  FR0010342592, Xtrackers S&P 500 2x LU0411078552, 0.60%; round one) gives 100% index exposure, no margin call,
  loss limited to the holding. Options on US ETFs are open to EU retail clients [25, excerpt]; I found no source
  for the retail cost of deep in-the-money calls.
- **Ready-made UCITS.** WisdomTree US Efficient Core (IE000KF370H3, Xetra WTEF, 0.20%, EUR 19m, from Oct 2023) and
  Global Efficient Core (IE00077IIPQ8, Xetra NTSG, 0.25%, EUR 96m, from Nov 2024) [24]. I found no UCITS fund that
  stacks equities with trend [26, excerpt]. Trend alone: iMGP DBi Managed Futures UCITS (LU2951555403; euro-hedged
  LU3359622902 on Xetra, 0.75%; desk record).
- **Limit.** Round one's 1.5 times was set for index leverage. A stack needs two limits, because its second leg is
  not equity until a year like 2022: equity beta (I suggest at most 1.3) and gross exposure (at most 1.6, with 40%
  cash against futures).

## 4. Candidates

**S1. Index plus the desk's premia book.**
- *Engine:* the equity premium, plus bond, gold, trend and momentum premia, paid by investors who will not borrow
  and so overpay for risky assets [1]. No skill claimed.
- *Holding:* 100% S&P 500 or Nasdaq-100 through micro futures with 40% cash and 60% in a UCITS version of
  `multi_premium`; or half in a 2x UCITS index fund and half in the book.
- *Expected (mine):* index plus 0.6 to 1.9 points a year before tax; volatility 1 to 2 points above the index if
  the book's correlation with it is 0.3 to 0.5 (not on record). All market exposure and known premia.
- *Worst loss (mine, simple addition, troughs may not coincide):* a 2022-type year about -23% against -18%
  (T-bills taken as 2%); index -34% (2020) with the book's -9.6% gives up to -40%; a 2008-type fall (-55%) with
  `rb_core`'s -15% up to -64%, and the cash buffer is gone before that.
- *Must beat:* the index fund alone after tax, and the index at the same volatility (round one's P0 at about 1.15).
- *Data:* daily paths of `multi_premium` and `rb_core`, index, T-bill and futures files: all in the store, all read
  before. No free history of exchange margins.
- *Decidable:* whether a 40% buffer survived March 2020 and 2022, the joint drawdown, the book's tail beta, the
  financing paid. *Not decidable:* a higher Sharpe than the index. A measurement, no tier.

**S2. Index plus trend fund.**
- *Engine:* equity premium plus trend, paid by hedgers and slow money; weak after 2009 (Sharpe 0.13 to 0.21, desk
  line).
- *Holding:* half in a 2x UCITS index fund, half in the DBi UCITS trend fund. No futures account.
- *Expected (mine):* index plus 0.2 to 0.9 points (half of 1.3 to 2.5%, less about 0.4% extra fund cost and
  financing, unverified). The gain is in long declines: half of the published 2008 and 2022 offsets [13].
- *Worst loss:* RSST live: -30.8% against -18.7%. In a fast fall trend does not help: the index's own -34% or -55%.
- *Must beat:* the index alone, and 70% index plus 30% trend fund bought with cash.
- *Data:* DBMF from May 2019 and the SG Trend index in the store; 2x UCITS fund prices.
- *Decidable:* tracking of the built stack against its parts. Not the trend premium (40 years detect 0.44).
- The owner closed trend research on 22 Dec. This is an allocation choice, not a test.

**S3. The premia book levered to equity risk, in place of high-beta assets.**
- *Holding:* `multi_premium` at about 3.5 times on a margin loan.
- *Expected (mine):* Sharpe 0.59 at the recorded figure and 0.20 halved, against 0.70 for SPY in the same years.
- *Worst loss:* about -34% by scaling the recorded -9.6%; `rb_core` unlevered lost 37% in 1979-2004; Hedgefundie
  -70.6%.
- *Must beat:* SPY. On the desk's own figures it does not.

## 5. Ranking

1. **S1**, as a measurement only: it uses the book the desk knows best and has the largest arithmetic gain.
2. **S2**: simplest to hold, best published crisis record, negative live record, and outside what the owner
   wants researched now.
3. **S3: drop first.** Financing at retail rates costs more than the diversification earns.

None of the three is a high-return strategy. The stack pays once the desk has a second source with a Sharpe ratio
near 0.5 at 10% volatility or more. Until then it is a way to hold such a source on top of the index, not a
source itself.

## 6. Sources and read depth

full = I read the text; part = the deciding pages or tables; page = web page read through the fetch tool's extract;
abstract; excerpt = search snippet only.

1. Asness, Frazzini, Pedersen 2012, Financial Analysts Journal 68(1), https://www.aqr.com/-/media/AQR/Documents/Insights/Journal-Article/Leverage-Aversion-and-Risk-Parity.pdf, part (appendix B, table B1)
2. Anderson, Bianchi, Goldberg 2012, Financial Analysts Journal 68(6), working copy https://escholarship.org/content/qt23t2s950/qt23t2s950.pdf, part (sections 1, 2, 5, 6, table 1). Their 2014 paper was read in part by round one.
3. totalrealreturns.com, PSTKX and VFINX, https://totalrealreturns.com/n/PSTKX,VFINX, page (third-party price data)
4. Rose-Smith 2010, Institutional Investor, https://www.institutionalinvestor.com/article/2btg9q9g36fylzuwr2nsw/corner-office/easy-money-the-temptation-of-portable-alpha-strategies, page
5. Moore, Smith, Pye, Ferry 2026, Man Group, https://www.man.com/insights/portable-alpha-ask-the-hard-questions, page
6. Man Group 2020, https://www.man.com/insights/managing-beta-exposures, page
7. AQR 2024 and 2025, https://www.aqr.com/Insights/Research/White-Papers/Portable-Alpha-Why-Now, abstract
8. totalrealreturns.com, NTSX, VOO, https://totalrealreturns.com/n/NTSX,VOO,PSTKX,PSLDX, page (its PSLDX series is faulty and not used)
9. Return Stacked ETFs, RSST, https://www.returnstackedetfs.com/rsst-return-stacked-us-stocks-managed-futures/, page (issuer)
10. totalrealreturns.com, https://totalrealreturns.com/n/RSST,VOO,DBMF, page
11. Return Stacked ETFs, RSSB, https://www.returnstackedetfs.com/rssb-return-stacked-global-stocks-bonds/, page (issuer)
12. Hoffstein 2026, HedgeNordic guest piece, https://hedgenordic.com/2026/04/stop-making-room-for-managed-futures/, page
13. The Wealth Advisor, https://www.thewealthadvisor.com/article/return-stacked-portable-alpha-managed-futures-diversification-overlay, excerpt (page returned 404)
14. D. E. Shaw 2025, Imbalance Sheet, https://www.deshaw.com/library/imbalance-sheet, page
15. CME Group 2026 and 2012, https://www.cmegroup.com/articles/2026/funding-the-us-equity-market-to-new-heights.html, excerpt (not fetched: the desk does not touch that site)
16. Federal Reserve Bank of St. Louis 2025, https://www.stlouisfed.org/on-the-economy/2025/oct/are-u-s-treasuries-still-convenient, page; method of van Binsbergen, Diamond, Grotteria 2022, Journal of Financial Economics, excerpt
17. Azzone, Baviera 2020, https://arxiv.org/abs/2011.03795, abstract
18. Brixton et al. 2023, Journal of Portfolio Management, https://www.aqr.com/insights/research/journal-article/a-changing-stock-bond-correlation, excerpt
19. World Gold Council, year-end prices 2021 and 2022, https://www.gold.org/goldhub/research/gold-market-commentary-december-2022, excerpt
20. ETF Portfolio Blueprint 2024, https://etfportfolioblueprint.com/posts/hedgefundie-s-excellent-adventure-a-3x-leveraged-etf-portfolio, page (a blog: an anecdote, not evidence)
21. mutualfunds.com, PSLDX, https://www.mutualfunds.com/funds/psldx-pimco-stocksplus-long-duration-instl/, excerpt
22. LYNX, https://www.lynxbroker.de/service/produkte-und-regularien/regularien/futureshandel-kleinanleger/, page; BaFin order as verified in `docs/research/lines/futures_trend_carry/EVIDENCE.md`
23. Eurex, https://www.eurex.com/ex-en/markets/idx/micro-product-suite, page; index levels from the store's index file
24. justETF, https://www.justetf.com/en/etf-profile.html?isin=IE000KF370H3 and ?isin=IE00077IIPQ8, page
25. Interactive Brokers FAQ, https://www.interactivebrokers.com/support/faq/content/trade-option-having-underlying-restricted-40360001, excerpt
26. ETF Stream, https://www.etfstream.com/news/return-stacked-targets-hedge-fund-flavoured-etfs-in-europe, excerpt (403)

**Not verified:**
- PIMCO's own figures; the fund's record before 1995; what its bond book held in 2008.
- The Asness, Frazzini, Pedersen main tables beyond table B1.
- Hazelkorn, Moskowitz, Vasudevan 2023 and the Anderson, Bianchi, Goldberg paper on the futures-implied rate (not reachable).
- Any financing figure for Nasdaq-100, DAX or EURO STOXX 50 futures, or inside the 2x UCITS swaps.
- Current exchange margins (the 6.4% for MES is from an undated third-party page).
- Every German tax statement here, and whether 2x swap funds get the equity-fund exemption.
- Which UCITS funds could replace the US ETFs of `multi_premium`.
- The beta and tail beta of `multi_premium` to SPY, and the date of its -9.6% loss.
- Whether index options such as XSP are open to German retail clients, and the cost of deep in-the-money calls.
- The 2008 and March 2020 path of a stack on the desk's own book (the book starts in 2009).
- Interest paid on broker cash; I assumed T-bills minus 0.5%.
