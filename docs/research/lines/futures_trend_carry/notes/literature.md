# Futures trend and carry: what the literature says

22 Dec 2026. Nothing was backtested. Sharpe ratios are as printed in the source; "gross" means before trading costs. Bracketed numbers refer to the source table. My own arithmetic and judgement are marked.

**Short answer.** The premium has very long evidence, but published Sharpe ratios above 1 are gross, in-sample and mostly from before 2009. Since then, trend has paid about 0.1 to 0.4. It helps in long equity declines, not in fast ones. For 15 to 25 markets I would plan with about 0.3 after costs: a modest diversifier, not a second engine.

## 1. Trend: what was measured

| Study | Setup | Result | Basis |
|---|---|---|---|
| Moskowitz, Ooi, Pedersen 2012 [1] | 58 futures and forwards, 12-month sign, volatility-scaled, monthly, 1985-2009 | Sharpe above 1; alpha 1.58% a month | Gross |
| Hurst, Ooi, Pedersen 2017 [2] | 67 markets, 1/3/12-month blend, 10% volatility target, 1880-2016 | 18.0% a year gross, 11.0% after costs, 7.3% after costs and 2/20 fees; Sharpe 0.76 | Last figure is net of costs and fees |
| Same, 2010-2016 | | 7.6%, 6.2%, 3.3%; Sharpe 0.41 | Same |
| Babu et al. 2020 [3] | 82 new markets, 16 equity factors | 1.34 new markets, 1.17 traditional | Gross |
| Levine, Pedersen 2016 [4] | 58 markets, time-series momentum against moving averages | 0.97 to 1.45; the two methods are near-equivalent | Gross |

Abstracts only: weak years after 2008 are blamed on rising correlations [5] and central bank intervention [6].

**The case against**

- Huang et al. 2020 [7]: market by market there is little evidence of predictability. The strategy earns about the same as one that uses each market's historical mean return, which needs no trend.
- Kim, Tse, Wald 2016 [8]: monthly alpha is 1.27% with volatility scaling and 0.41% without [9]. Unscaled, it resembles buy-and-hold. The advantage is gone in 2009-2013.
- Goyal, Jegadeesh 2018 [10]: across asset classes, similarly scaled cross-sectional rules beat time-series rules.

**Consequence for a test:** the benchmark must be the same markets, held long, with the same volatility scaling. The desk's `xa_trend` (long or cash) did this and led by only 0.03 to 0.13, which agrees with [7] and [8]. Its long-short version was worse in every sample; a new long-short proposal must answer that.

## 2. Carry

- Koijen et al. 2018 [11]: average Sharpe 0.78 per asset class, 1.20 combined, gross, up to September 2012 (starts vary by class). That includes options and credit. The parts usable here: equity indices 0.91, bonds 0.52 (level), commodities 0.60, currencies 0.68.
- Futures costs are small (commodities 0.60 to 0.58 at one half-spread). Smoothing the signal over 12 months cuts equity turnover from 6.2 to 1.4, and its Sharpe from 0.91 to 0.58.
- Baltas 2017 [12]: 52 futures, 1990 to 2016, gross Sharpe 0.79 to 1.04.
- Ilmanen et al. 2021 [13], a century of data: carry across all classes has Sharpe 0.72 before, 1.11 within and 0.73 after the original sample. Fixed income fell from 1.26 to 0.37. Their post-sample period starts in the 1980s, so it does not isolate the years after 2009.
- Currency carry factor: Sharpe 0.54 [14]. In commodities, roll yield rather than spot price change drives long-run returns, and it is not a safe income [15].

**Crash behaviour.** Currency carry is negatively skewed (-0.68), the global mix is not (-0.03) but has fat tails. Its large drawdowns fall in global recessions, including August 2008 to February 2009 [11]. So carry can lose together with equities. One practitioner review found no attractive carry return in any class from 2010 to 2020, and equity carry down 55% between 20 February and 23 March 2020 [16]. G10 currency carry was poor over the 15 years to 2022 [17].

## 3. After publication and after 2009

| Source | Period | Sharpe |
|---|---|---|
| Goulding et al. 2023 [18]: 43 markets, no currencies, 1/3/12 blend, gross | 1990-2008 | 0.90 |
| | 2009-2022 | **0.13** |
| | 2009-2019 | 0.05 |
| Kurth et al. 2026 [19], preprint, about 100 markets, fastest signal | 1995-2009, then 2009-2025 | 0.84, then 0.12 |
| Same, slowest signal | same | 0.70, then **0.40** (error 0.26) |
| SG Trend Index, net of fees [20] | 2010-2015 | 0.31 |
| | 2016-2020 | -0.06 |
| | 2010 to June 2025 | 0.14 |

I did not find how [19] treats costs in these figures. The index figures are approximate: the paper's stated Sharpe formula does not match its own table (2.9% return, 11.0% volatility).

**Recent years, SG Trend Index:** 2022 +27.4%, then -20.4% from May 2024 to May 2025, its second-largest drawdown [21]. 2025 +2.4% [22]; 2026 to end of May +7.3% [23].

**Why it weakened is disputed**

- AQR [24]: markets moved less; the ability to turn moves into profit is unchanged.
- Goulding et al. [18]: more trend breaks.
- Kurth et al. [19] (CFM authors): fast signals died, especially in equity indices and currencies. Bonds and commodities held up. They reject crowding, because industry assets peaked after profits had stopped.
- Hutchinson, O'Brien 2014 [25]: trend is typically weak for about four years after a financial crisis.

**Live against backtest.** Trading advisers earned 0.85% a year above T-bills after fees in 1994-2007 against 5.4% before fees [26]. The desk pays no such fees. Anecdote: one retail trader's own futures account since 2014 reports Sharpe 0.80 (cash not deducted) and years of -16.3% and +23.7% back to back [27].

## 4. Does it help an equity book when it matters?

**Slow declines: yes.** Trend gained in 8 of the 10 worst 60/40 drawdowns since 1880; these lasted 15 months on average [2]. In the worst 10% of quarters from 1990 to April 2025, trend funds made 6.8% while the S&P 500 lost 14.1% [28]. Hamill et al. 2016 [29] also find it strongest in the worst equity and bond periods. In 2022 a 60/40 mix of S&P 500 and trend lost about 0.8%, against 18.1% for the index [28].

**Fast declines and reversals: no.**

| Event | S&P 500 | SG Trend |
|---|---|---|
| 24-27 Feb 2020 | -10.7% | -4.5% [28] |
| 10-15 Mar 2023, banking stress | not the driver; bonds reversed | -10.3% [28] |
| 3-8 Apr 2025 | -12.1% | -6.1% [28] |

March 2020 as a whole was positive (+1.8%) [30]. In the worst 10% of weeks trend made only 0.4% on average [28]. CFM calls the convexity weak, a bonus and not the reason to hold trend [31].

**The awkward trade-off.** The 1- and 3-month signals did well in equity drawdowns. The 12-month signal lost money in the three most recent ones to 2018 [32]. But fast signals are exactly those that decayed after 2009 [19].

**In calm bull markets it adds nothing.** Putting 40% into trend funds changed the Sharpe of an S&P 500 holding as follows [28]:

| 1990-2000 | 2000-2015 | 2015 to April 2025 |
|---|---|---|
| 0.93 to 1.08 | 0.15 to 0.39 | **0.65 to 0.66** |

So the desk's result (no improvement after 2008, +0.44 before) is the normal finding, not a flaw of its test. The benefit comes in a few episodes.

**How much comes from breadth?** The sources disagree.

| Markets | Graham Capital 2017 [34], read off a chart | Carver 2016 [35], rule of thumb |
|---|---|---|
| 8-10 | about 0.65 | 0.61 (8 markets) |
| 15-20 | about 0.7 to 0.8 | 0.65 (15) |
| 37-50 | about 1.0 to 1.2 | 0.70 (37) |

My arithmetic, assuming a correlation of 0.1 between single-market trend returns: 20 markets give 90% of the Sharpe of 50, 10 markets 79%. Fair reading: 15 to 25 markets keep two thirds to nine tenths, if all four asset classes are present. Breadth does not explain the desk's own failure: 12 funds beat 31, and 19 futures before 2007 beat 46 after 2008. **The period mattered more than the number of markets.**

## 5. Design choices and defaults

| Choice | Settled? | Default for a pre-registration |
|---|---|---|
| Lookback | No single best. After 2009 slow beat fast in [19], but the blend (0.13) beat 12 months alone (0.06) in [18] | Equal blend of 1, 3 and 12 months, as in [2]. Dropping 1 month now would be hindsight |
| Signal form | Yes: momentum and moving averages are near-equivalent [4] | Sign of past excess return |
| Volatility scaling | Standard, but it does much of the work [8] | Equal risk per market, trailing estimate, 10% portfolio target, leverage cap. Report the scaled long-only version next to it |
| Rebalancing | Monthly is the academic norm | Monthly, signal to t-1, fill at t |
| Carry signal | 12-month average costs less, loses some Sharpe in equities [11] | 12-month average, which also removes seasonality; ranked within class |
| Trend and carry weights | Not settled. Both are better together: positive carry plus positive trend beat the opposite in almost all of 20 markets, gross [36] | 50/50 by risk. Do not use carry as a filter: it blocked short bonds in 2022 [37] |
| Sector budgets | Convention, not proof | Equal risk to equities, bonds, currencies, commodities |
| Long equity positions | Capping them at zero helps in crises, costs about 1% a year [32] | Uncapped headline; the cap as one named secondary variant |

## 6. Realistic expectations

**Return (judgement, not an estimate from data).** After 2009, broad trend shows 0.1 to 0.4. Trend at 0.2 to 0.3 and carry at 0.1 to 0.3, imperfectly correlated, suggest **about 0.3 after costs, plausible range 0 to 0.5**. At 10% volatility that is roughly 3% a year above T-bills. Expect drawdowns of 20%: the index of ten managers had them. A manager puts the trading costs of a 3-month rule at 0.6% to 0.8% a year [32]; a small account should assume at least 1%.

**Effect on the book (my arithmetic).** A partner with Sharpe 0.8 and an uncorrelated 0.3 sleeve combine to at most 0.85. No test can prove a gain of 0.05; at a true Sharpe of 0.3, even a t-value of 2 needs about 44 years. The pre-registration should judge drawdown and long equity declines, and say beforehand that it cannot prove the Sharpe gain.

**Account size.**

- Carver 2016 [35], at the time without most micro contracts: USD 100,000 for 8 markets, 300,000 for 15. Holding at most one contract costs about 20% of the Sharpe, at most two about 5%. In 2021, with micros, his selection method picked 16 markets for USD 100,000 [38].
- My arithmetic for 20 markets, 10% target, diversification multiplier 2, one contract per market on average, with illustrative prices: Micro EUR/USD needs about USD 100,000, Micro WTI 210,000, Micro S&P 500 560,000, Micro Gold 640,000.
- **Reading (judgement):** below USD 100,000 it is not a diversified portfolio. USD 250,000 to 500,000 is a sensible minimum at 10% volatility.

## Strongest points

- **For:** 137 years of evidence, near-zero equity correlation overall (-0.34 to 0.33 by decade), and gains in most long equity declines, including 2008 and 2022.
- **Against:** since 2009 broad trend has earned little (0.13 to 0.14 in [18] and [20]), it added nothing next to equities in 2015-2025, and retail size makes breadth hard to buy.

**Not found or not checked:** official SG Trend returns for 2023 and 2024; live multi-asset carry after 2020; a peer-reviewed study of Sharpe by number of markets ([34] is a manager's simulation); net Sharpe ratios in [3] and [12]; access for a German retail account (other notes in this folder).

## Sources

"Sections" means the full PDF was opened and the relevant tables and passages were read. "Summary" means the page was read through a tool that summarises it. "Excerpt" means search result only.

| # | Source | Year, venue | URL | Read | Relevance |
|---|---|---|---|---|---|
| 1 | Moskowitz, Ooi, Pedersen, Time series momentum | 2012, JFE | https://fairmodel.econ.yale.edu/ec439/jpde.pdf | Sections | Founding study |
| 2 | Hurst, Ooi, Pedersen, A century of evidence | 2017, JPM | https://fairmodel.econ.yale.edu/ec439/hurst.pdf | Sections | Costs, fees, decades, crises |
| 3 | Babu et al., Trends everywhere | 2020, JOIM | https://quantpedia.com/time-series-momentum-works-everywhere/ ; https://www.aqr.com/Insights/Research/Journal-Article/Trends-Everywhere | Summary | New markets, gross |
| 4 | Levine, Pedersen, Which trend is your friend? | 2016, FAJ | https://research-api.cbs.dk/ws/files/60084063/lasse_heje_pedersen_et_al_which_trend_is_your_friend_publishersversion.pdf | Sections | Signal forms equivalent |
| 5 | Baltas, Kosowski, Demystifying time-series momentum | 2013-2019, SSRN | https://papers.ssrn.com/abstract=2140091 | Excerpt of abstract | Turnover, correlations |
| 6 | Georgopoulou, Wang, The trend is your friend | 2017, Review of Finance | https://www.research.lancs.ac.uk/portal/en/publications/the-trend-is-your-friend(463a1ede-fa69-47de-88ba-dcde9b809b9b).html | Excerpt of abstract | Central bank effect |
| 7 | Huang, Li, Wang, Zhou, Is it there? | 2020, JFE | https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:3:p:774-794 | Excerpt of abstract | Main critique |
| 8 | Kim, Tse, Wald, Volatility scaling | 2016, J. Financial Markets | https://econpapers.repec.org/RePEc:eee:finmar:v:30:y:2016:i:c:p:103-124 | Abstract | Scaling does the work |
| 9 | Quantpedia on [8] | web | https://quantpedia.com/deconstructing-the-time-series-momentum-strategy/ | Summary | The two alphas |
| 10 | Goyal, Jegadeesh | 2018, RFS | https://ideas.repec.org/a/oup/rfinst/v31y2018i5p1784-1824..html | Abstract | Net long exposure |
| 11 | Koijen, Moskowitz, Pedersen, Vrugt, Carry | 2018, JFE | https://research-api.cbs.dk/ws/files/57294842/lasse_heje_pedersen_et_al_carry_acceptedmanuscript.pdf | Sections | Carry by class, costs, crashes |
| 12 | Baltas, Optimising cross-asset carry | 2017, book chapter | https://www.cxoadvisory.com/value-premium/carry-trade-across-futures-asset-classes | Summary by third party | Carry design |
| 13 | Ilmanen, Israel, Moskowitz, Thapar, Lee | 2021, JOIM | https://www.aqr.com/-/media/AQR/Documents/Journal-Articles/JOIM_How-Do-Factor-Premia-Vary-Over-Time.pdf | Sections | Decay out of sample |
| 14 | Lustig, Roussanov, Verdelhan, Common risk factors | NBER 14082 | https://www.nber.org/papers/w14082.pdf | Excerpt | Currency carry |
| 15 | Erb, Harvey, commodity futures | 2016, summary | https://alphaarchitect.com/2016/12/21/commodity-investing-is-complex-and-volatile-but-unique/ | Excerpt | Roll yield |
| 16 | Rabener, Don't get carried away by carry | 2020, blog | https://hedgefundalpha.com/strategies/dont-get-carried-away-by-carry/ | Summary | Carry after 2010 |
| 17 | GMO, Let's not get carried away | 2022, manager note | https://www.gmo.com/globalassets/articles/insights/alternatives/2022/gmo_lets-not-get-carried-away_8-22.pdf | Sections | Currency carry |
| 18 | Goulding, Harvey, Mazzoleni, Breaking bad trends | 2023, FAJ | https://people.duke.edu/~charvey/Research/Published_Papers/P167_Breaking_bad_trends.pdf | Sections | Weak years after 2009 |
| 19 | Kurth, Eisler, Rej, Bouchaud, Is trend still your friend? | 2026, arXiv 2607.01550 | https://arxiv.org/pdf/2607.01550 | Sections | Decay by speed |
| 20 | CTA replication, short and long trend factors | 2025, arXiv 2507.15876 | https://arxiv.org/html/2507.15876v1 | Summary | Index Sharpe by period |
| 21 | Cambridge Associates | 2025 | https://publishedresearch.cambridgeassociates.com/?p=19140 | Summary | 2024-25 drawdown |
| 22 | Top Traders Unplugged, December 2025 report | 2026 | https://www.toptradersunplugged.com/trend-following-performance-report-december-2025/ | Summary | 2025 return |
| 23 | Wisdom Trading, May 2026 recap | 2026 | https://wisdomtrading.com/insights/managed-futures-may-2026-trend-recap/ | Excerpt | 2026 to May |
| 24 | Babu et al., You can't always trend when you want | 2020, JPM | https://www.aqr.com/Insights/Research/White-Papers/You-Cant-Always-Trend-When-You-Want | Excerpt | Smaller moves |
| 25 | Hutchinson, O'Brien, Is this time different? | 2014, J. Alternative Investments | https://www.ucc.ie/en/media/research/centreforinvestmentresearch/wp/TrendFollowingFeb2014.pdf | Sections; sponsored by a trend manager | Weakness after crises |
| 26 | Bhardwaj, Gorton, Rouwenhorst | 2008, NBER 14424 (later RFS 2014) | https://ideas.repec.org/p/nbr/nberwo/14424.html | Abstract | Live funds, fees |
| 27 | Carver, annual update year 12 | 2026, blog | https://qoppac.blogspot.com/2026/04/annual-performance-update-year-12.html | Summary; anecdote | Live retail account |
| 28 | Quantica Capital, Q2 2025 | 2025, manager note | https://quantica-capital.com/publications/pdf/2025Q2_QuanticaQuarterlyInsights.pdf | Sections | Trend next to equities |
| 29 | Hamill, Rattray, Van Hemert, Equity and bond crisis alpha | 2016, Man AHL | https://www.man.com/insights/trend-following-equity-and-bond-crisis-alpha | Summary; paper not opened | Crisis alpha |
| 30 | Opalesque on SG indices | 2020 | https://www.opalesque.com/industry-updates/5942/ctas-resilient-in-march-markets-crisis.html | Excerpt | March 2020 |
| 31 | CFM, The convexity of trend following | web | https://cfm.com/the-convexity-of-trend-following/ | Summary | Limits of convexity |
| 32 | Harvey et al., The best of strategies for the worst of times | 2019, JPM | https://people.duke.edu/~charvey/Research/Published_Papers/P140_The_best_of.pdf | Sections | Speed, equity cap, costs |
| 33 | CFM, Lucking up (also finds no benefit in 2010-2020) | 2020, manager note | https://www.cfm.com/wp-content/uploads/2022/12/187-Lucking-Up.pdf | Sections | 2010-2020 |
| 34 | Graham Capital, Market diversification | 2017, manager note | https://www.grahamcapital.com/wp-content/uploads/2023/12/Market-Diversification_Graham-Research_August-2017.pdf | Full text | Breadth |
| 35 | Carver, Diversification and small account size | 2016, blog | https://qoppac.blogspot.com/2016/03/diversification-and-small-account-size.html | Summary; practitioner | Account size |
| 36 | Bhansali et al., Carry and trend in lots of places | 2015, PIMCO | https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2015/05/Carry-and-Trend-in-Lots-of-Places.pdf | Sections | Combination, 20 markets |
| 37 | Research Affiliates, Should trend follow carry? | 2026 | https://www.advisorperspectives.com/commentaries/2026/02/26/trend-follow-carry-lessons-bonds-gold-2022 | Excerpt | Carry filter in 2022 |
| 38 | Carver, Static optimisation of the best set of instruments | 2021, blog | https://qoppac.blogspot.com/2021/06/static-optimisation-of-best-set-of.html | Summary; practitioner | 16 markets at USD 100,000 |

Kaminski's original "crisis alpha" text was seen only as quoted by others, so it carries no claim here.
