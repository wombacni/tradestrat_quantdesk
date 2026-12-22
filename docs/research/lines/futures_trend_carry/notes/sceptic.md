# Sceptic's case: diversified futures trend plus carry as the modest part of the book

22 December 2026. Evidence only, no backtest. Figures marked "desk" come from the project's own result files.

**Position.** Do not fund this as a line that ends in a self-run futures book. The premium has weakened, the retail version is narrow, access is restricted, and the protocol's test cannot decide it.

## 1. This is a fourth look, not a new hypothesis

- `xa_trend` (desk): 31 funds. Adding it to stocks did not raise the Sharpe ratio after 2008 (-0.03 development, -0.10 locked). Falsified.
- The same frozen rule on 46 futures, 2008 to March 2024 (desk): 0.41 [-0.18, 0.99], only +0.13 above holding the mix without the signal, and **-0.10 when mixed with stocks**. Those futures earned almost nothing after mid-2013.
- `xs_premia` (desk): value, momentum and yield on 36 futures, 0.38, by thirds 0.70, 0.20, 0.12; 0.15 at double cost.
- To be fair: 19 futures 1984 to 2006 gave 0.92 and helped stocks (+0.44), but overlap the published samples.

Trend plus carry has not been run as one book. But both ingredients were read on the same futures file, so criterion 6 cannot be met honestly with it. Only the combination is new, chosen after seeing the parts.

## 2. Published decline

- SG Trend index (the ten largest trend managers, net of fees): 8.2% a year 2000-09, 1.8% 2010-19, 17.9% from 2020 to about late 2022 (AQR, via a search excerpt). Sharpe 0.05 for 2010-18 against 0.28 since 2000 (same excerpt route).
- Recent years: about -4% in 2023, +2.4% in 2024, +2.4% in 2025 (excerpts; sources differ slightly). They include interest on cash, so the excess over T-bills was negative.
- Kurth, Eisler, Rej and Bouchaud (2026), about 100 futures: trend Sharpe by signal speed fell from 0.70-0.84 (1995-2009) to 0.12-0.40 (2009-2025). The slowest signal fell from 0.70 to 0.40. They report that trend has "effectively vanished" in equity indices and currencies, while bonds and commodities held up. Gross or net: not seen.
- Huang, Li, Wang, Zhou (2020): asset-by-asset evidence for time-series momentum is weak, and the strategy performs much like one based on historical means. Kim, Tse, Wald (2016): much of the famous result comes from volatility scaling.
- Crowding: Baltas (2019) finds that momentum-type premia tend to underperform after crowded periods. No study I found shows crowding caused the trend decline.
- Carry: currency carry is negatively skewed with long, large drawdowns (Daniel, Hodrick, Lu 2017). Cross-asset carry is weak in global recessions (Koijen et al. 2018, excerpt in Team E). I found no post-2015 study of cross-asset carry after costs.

**Where this objection is weak:** AQR (Babu et al. 2020) argue that the 2010s lacked large moves and that the method did not decay. 2022 was very good for trend, and Koijen et al. find little crash skew in diversified carry.

## 3. Breadth: the retail version is a narrow copy

- Winton (republished by Macquarie): benefit flattens only from about 70 markets. Graham Capital: about 50. Quantica replicates the SG index with 97.
- Carver (2016), his backtests: 8 instruments about 0.61, 37 about 0.70; holding at most one contract in a market costs about 20% of the Sharpe. So breadth matters less than often claimed, **if** contracts are divisible enough.
- Plaintape (2026), one practitioner's simulation of a Carver-type book with micros: about **7 markets on an average day at 50,000 USD**, about 27 at 500,000 USD. Implied gross Sharpe share about 69% at 50,000 and 83% at 100,000 (an assumption, not a measurement); his hand-set cost case gives about 63% at 50,000. He says a micro-dependent book cannot honestly be backtested over 25 years.
- My inference, not tested: the micro menu leans to equity indices and currencies (MES, MNQ, M2K, M6E and similar), the two classes where Kurth et al. find trend gone. Rates and grains are where small accounts are worst served.

My prior for this desk is 0.2 to 0.4 net (judgement).

## 4. Does it protect an equity momentum book?

- SG Trend during S&P 500 drawdowns (AlphaSimplex 2025): COVID 2020 -2.4% (stocks -34%), Q4 2018 -3.3% (-19%), 2011 -5.0% (-19%). Their reading: drawdowns under about 12.5% have historically not been positive for trend.
- February 2018: trend was long equities and lost about 10% in a week (Quantica, excerpt). March 2023: -7.7% in the month, -10.8% in five days, mostly short bonds (Quantica).
- It helped in 2000-02 (+62%), 2007-09 (+32%) and 2022 (+36%).

**Where this is weak:** the losses in fast selloffs were small next to equity losses, and the desk's ETF trend book fell only 0.05 times as much as SPY on SPY's worst days. But cash does that too. The desk's own `multi_premium` lowered the paper account's risk "roughly as holding more cash would". The diversifier must beat cash by enough to matter, and in 2010-19 it barely did.

## 5. Access and friction from Germany

- **BaFin order of 30 September 2022, in force since 1 January 2023** (read): firms may sell futures to German retail clients only if additional payment obligations are contractually excluded, or the client confirms before each trade a hedging purpose only, or to close old positions. A trend book is not a hedge. I found **no verified broker** that offers micro futures to German retail clients on these terms. This alone can end the line. Professional status (not checked) is a different regime.
- **CFDs** as substitute: 74 to 89% of retail accounts lose money (ESMA 2018, excerpt). Financing carries a markup; IG quotes a 3% a year admin fee on commodity CFD funding (excerpt). Arithmetic on assumptions: a 2.5% markup on 200% gross notional is 5% a year, more than the 4% excess return of a 10%-volatility book with Sharpe 0.4.
- **Tax:** this objection is **gone**. The 20,000 euro cap on derivative losses was removed by the Jahressteuergesetz 2024, retroactively. Yearly tax on realised roll gains remains (not analysed).
- **Data:** also weak. Norgate futures is 270 USD a year. Margins and broker fees were not checked. Rolls in many markets are a standing manual task, and one missed roll can mean delivery or a forced close (judgement).
- **The fund alternative:** UCITS managed-futures products listed in search excerpts charge 0.60% (BNP Paribas), 0.75% (iMGP DBi) and 1.70% (Mandatum, on Xetra). They have or replicate broad exposure, limit loss to the stake and need no rolls. What is left to build is a narrower copy.

## 6. Power: the test is not decidable

Approximation: standard error of an annual Sharpe is about 1/sqrt(years), with no decay or trial penalty.

| True Sharpe | Years for 95% interval above zero (50% / 80% chance) |
|---|---|
| 0.3 | 43 / 87 |
| 0.4 | 24 / 49 |
| 0.5 | 15 / 31 |

**Diversifier route** (paired improvement of a SPY/T-bill portfolio). I assume stocks at 0.6, the best possible weight (generous), and the Memmel form of the Jobson-Korkie variance.

| Correlation / Sharpe of the book | Sharpe gain | Years (50% / 80%) |
|---|---|---|
| 0 / 0.3 | +0.07 | 225 / 460 |
| 0 / 0.4 | +0.12 | 125 / 255 |
| 0 / 0.5 | +0.18 | 79 / 161 |
| -0.2 / 0.4 | +0.20 | 70 / 142 |

The diversifier route is **harder** than standalone. The futures data span about 40 years (1984 to March 2024), read, and much of it before the decline. A pass would rest on old decades; a fail would prove little.

## 7. What would convince me, and the cheapest kill

No backtest needed:

1. **Access (days, free).** The owner gets written confirmation from one broker: which CME and Eurex micro contracts a German retail account may trade, with loss limited to the deposit, and the margin. No confirmation: stop.
2. **Breadth count (half a day, data description only).** For 50,000, 100,000 and 150,000 USD at a stated risk target, count markets that can hold at least 3 to 4 contracts, by asset class. Proposed stop rule, set now: fewer than 15 markets, or fewer than 3 in rates plus commodities: stop.
3. **State the power table in any pre-registration.** If the result cannot change a decision, do not run it.
4. **Price the fund.** Name one UCITS managed-futures fund as the benchmark the self-run book must beat after all costs.

I would change my view if 1 and 2 pass, the claim becomes "we hold a known, weak premium as insurance, with a stated loss budget" instead of "we will show an edge", and own book against fund is decided on cost and breadth. An unread market set with a frozen rule would help; the years after March 2024 are too short.

My recommendation now: treat trend as an **allocation decision** (a small UCITS position, or nothing), not as a research line.

## Sources

"Full" = text read; "part" = part read, or read through a fetch tool's summary; "excerpt" = search result excerpt only.

| Source | Year | URL | Read |
|---|---|---|---|
| Desk results `xa_trend`, `xs_premia`, `multi_premium`; review teams B, D, E, G | 2026 | docs/research/ | full |
| Kurth, Eisler, Rej, Bouchaud, "Is Trend Still Your Friend?", arXiv | 2026 | https://arxiv.org/html/2607.01550 | part |
| AQR, "Trend-Following: Why Now?" (figures via Institutional Investor) | 2022 | https://www.institutionalinvestor.com/article/2bstmmn7nssoo5ofs5nuo/portfolio/aqr-its-not-too-late-to-bet-on-managed-futures | excerpt |
| Babu, Hoffman, Levine, Ooi, Schroeder, Stamelos, "You Can't Always Trend When You Want", JPM | 2020 | https://www.belmontinvestments.com/cimg/file/articles/53/pdf/190425aqrtrendfollowing.pdf | part (0.05 figure from excerpt) |
| SG Trend 2023-2025 (Top Traders Unplugged; Fundmonitors) | 2025 | https://www.toptradersunplugged.com/trend-following-performance-report-december-2025/ | excerpt |
| Huang, Li, Wang, Zhou, "Time series momentum: is it there?", JFE 135 | 2020 | https://ideas.repec.org/a/eee/jfinec/v135y2020i3p774-794.html | excerpt |
| Kim, Tse, Wald, J. Financial Markets 30 | 2016 | https://econpapers.repec.org/RePEc:eee:finmar:v:30:y:2016:i:c:p:103-124 | excerpt |
| Baltas, "Crowding in alternative risk premia", FAJ 75(3) | 2019 | https://rpc.cfainstitute.org/research/financial-analysts-journal/2019/0015198x-2019-1600955 | excerpt |
| Daniel, Hodrick, Lu, "The carry trade: risks and drawdowns", Critical Finance Review | 2017 | https://www.nber.org/papers/w20433 | excerpt |
| Koijen, Moskowitz, Pedersen, Vrugt, "Carry", JFE | 2018 | https://pages.stern.nyu.edu/~lpederse/papers/Carry.pdf | excerpt |
| Winton research, republished by Macquarie | 2024 | https://www.macquarie.com/au/en/about/company/macquarie-asset-management/financial-advisor/insights/2024/why-diversify-lessons-from-cocoa.html | excerpt |
| Graham Capital, "Market diversification" | n.d. | https://www.grahamcapital.com/blog/market-diversification/ | excerpt |
| Carver, "Diversification and small account size" (practitioner) | 2016 | https://qoppac.blogspot.com/2016/03/diversification-and-small-account-size.html | part |
| Carver, annual performance update, year 12 (anecdote: Sharpe 0.80 at zero rate against 0.54 for SG CTA; -16.3% the year before last) | 2026 | https://qoppac.blogspot.com/2026/04/annual-performance-update-year-12.html | part |
| Garcia (Plaintape), small futures account (practitioner simulation) | 2026 | https://plaintape.substack.com/p/what-a-small-managed-futures-account | part |
| Kaminski, Zhao (AlphaSimplex), "Crisis or correction" | 2025 | https://www.alphasimplex.com/assets/files/2025.04.07---crisis-or-correction---kaminski-and-zhao.pdf | full text extracted, main part read |
| Quantica, "When trends end in a rush" | 2023 | https://quantica-capital.com/publications/pdf/2023Q1_QuanticaQuarterlyInsights.pdf | part |
| BaFin, Allgemeinverfügung on futures | 2022 | https://www.bafin.de/SharedDocs/Veroeffentlichungen/DE/Aufsichtsrecht/Verfuegung/vf_20220930_Allgemeinverfuegung_Produktintervention_bezueglich_Futures.html | part |
| ESMA CFD measures | 2018 | https://eur-lex.europa.eu/eli/dec/2018/796/oj/eng | excerpt |
| IG, CFD overnight funding | n.d. | https://www.ig.com/en/help-and-support/cfds/fees-and-charges/why-is-overnight-funding-charged-and-how-is-it-calculated- | excerpt |
| CMS, repeal of the derivative loss cap | 2024 | https://cms.law/de/deu/legal-updates/verlustverrechnungsbeschraenkung-bei-termingeschaeften-gesetzgeber-schafft-vorschrift-ab | excerpt |
| Norgate futures price | 2026 | https://norgatedata.com/futurespackage.php | part |
| UCITS fees: ETF Express, ETF Stream (Mandatum, others) | 2026 | https://etfexpress.com/2026/12/09/mandatum-launches-first-etf-through-waystone-platform-with-northern-trust-support/ | excerpt; check fund documents |
