# Literature: C2 (beta-targeted momentum), C4 (momentum when it is paid), C6 (levered calm winners)

23 Dec 2026. Nothing was run. All figures are quoted from the sources; I computed nothing from price data.
"WML" means winners minus losers (long-short). "Long leg" means the winners alone. Read depth per source is in section 4.

## 1. Evidence

### 1.1 Beta of momentum portfolios

**Winner leg** (Daniel and Moskowitz, "DM", 2014 working-paper version of JFE 2016; all US stocks, value-weighted deciles, 1927 to 2013, gross):

- Top decile: excess return 15.3% a year against 7.7% for the market, Sharpe 0.65 against 0.41, full-period beta 1.03, alpha 7.5%, monthly skew -0.82. WML beta is -0.58.
- The winner beta "is sometimes above 2 following large market rises" (126-day betas).
- Monthly regressions, winner decile: after a positive 24-month market, the beta coefficients are 0.754 + 0.670 (about 1.42), minus 0.251 in up months. After a negative 24 months they are 1.306 - 0.439 (about 0.87), minus 0.215 in up months. The sums are mine, from the paper's coefficients.
- So the mechanism C2 relies on is real in the long leg: high beta after rises, below 1 after falls.

**But the crash is mostly the loser leg.** July and August 1932: market +82%, winners +32%, losers +232%. March to May 2009: market +26%, losers +163%, winners +8%. The winners still lagged the market badly. From March 2009 to March 2013 winners "also underperform the market".

**Hedging beta in real time did not work, for WML.** DM show that Grundy and Martin's (2001) good hedged results used future betas, which biases them upward. With lagged 42-day betas, the hedged WML "performs no better than the unhedged". Barroso and Santa-Clara (JFE 2015): market beta explains only 23% of WML risk, and squared beta is the least predictable part (out-of-sample R2 5.33%). Their fix is volatility scaling (Sharpe 0.53 to 0.97, 1927 to 2011, gross, long-short), not beta targeting.

**Daniel, Jagannathan and Kim** (2019 version): a two-state hidden Markov model flags turbulent periods. The cause is leverage in the loser stocks. It is a short-leg story.

**Dobrynskaya** (2017 working paper, published 2019): switch to contrarian for three months after a large market fall. Long-short, 1927 to 2015. She says it survives a real-time crash definition. The crash-avoidance comes from holding past losers long, which C2 does not do.

**Long-only momentum lagging rebounds.** Beyond DM's 1932 and 2009 numbers I have only weak sources. MSCI USA Momentum 2009: 17.6% against 27.1% for the broad market (magazine article, search excerpt). MTUM 2021: 13.4% against 28.8% for an S&P 500 fund (news article, search excerpt); this was a style rotation, not a low-beta rebound. 2020 is not a clear failure in what I saw. I found nothing usable on 2023 beta.

**Not found:** any published test of a long-only momentum book held at a constant ex-ante beta, or of adding index exposure when winners are defensive. Absence in my search is not proof of absence.

### 1.2 State-dependence

**Market state** (Cooper, Gutierrez and Hameed, "CGH", JF 2004; NYSE and AMEX deciles, 1929 to 1995, long-short, gross).
- Six-month momentum: 0.93% a month after positive 36-month market returns, -0.37% after negative (not significant). 674 UP months and 124 DOWN months in one of their tables.
- They report a recursive out-of-sample test within their sample.
- The paper's tables that I read are not a clean winner-leg test.

**Out of sample, international** (Goyal, Jegadeesh and Subrahmanyam, "GJS", 2022 working paper, published RoF 2025).
- WML in UP states 14.16% a year, in DOWN states -1.94% (all ex-US).
- UP minus DOWN difference: losers -27.01% (significant), **winners -10.92% (not significant)**. Emerging markets: winners +2.17%.
- Low volatility against high volatility WML: 17.69% against 1.12% (ex-US). Difference for **winners only 2.01%** (ex-US), -0.02% (developed), -4.22% (emerging). Losers: 12 to 19%.
- Conclusion in their words: the volatility effect is "driven by losers".

This is the most decision-relevant finding for C4. The state effect replicates, but in the leg a long-only book does not hold.

**Market volatility** (Wang and Xu, J. Empirical Finance 2015): predictive power concentrated in the loser leg (abstract-level).

**Dispersion** (Stivers and Sun, JFQA 2010): higher cross-sectional dispersion predicts a **lower** momentum premium. Note that C4 as written says momentum is paid in **high** dispersion. That has the sign wrong. GJS note that Wang and Xu find volatility absorbs the dispersion effect.

**Momentum gap** (Huang, RFS 2022, 35(7):3303; not JFQA): a one-standard-deviation wider formation-period winner-loser gap predicts 1.25% a month lower WML. US 1926 to 2016 and 21 markets, long-short. A secondary summary suggests avoiding months above the 80th percentile. I could not read the full text. I do not know whether it holds for the winner leg or large caps.

**Liquidity** (Avramov, Cheng and Hameed, JFQA 2016): momentum is stronger in liquid states, and illiquidity predicts better than market state or volatility. A 2014 draft: 1.09% a month liquid against -0.69% illiquid. Long-short.

**DM dynamic weighting**: about doubles the Sharpe of WML; it improves in all quarter-century subsamples. But the GARCH parameters are fitted on the full sample. It scales a long-short book, including to low weights; it does not choose between winners and the index.

**Factor momentum** (Ehsani and Linnainmaa, JF 2022): stock momentum is largely momentum in factors. It does not give a long-only state rule.

**Independent episodes.** DM: 14 of the 15 worst WML months follow a negative 24-month market. Their dates cluster in 1931-33, 1938-39, 1974, 2001-02 and 2009: about five episodes (my reading of their table). DM count 183 bear months of 1,035. I found no paper that states the number of separate state spells.

### 1.3 Betting against beta, low risk, leverage

- **Frazzini and Pedersen** (JFE 2014; 2013 draft read in part): US BAB Sharpe 0.78, 1926 to 2012, long-short, gross, financing near T-bill. By size decile, the **largest-decile** BAB has four-factor alpha 0.26% a month (t 2.46) and Sharpe 0.25, against 0.65 for the smallest.
- **Novy-Marx and Velikov** (JFE 2022): BAB puts on average $1.05 per dollar into the bottom 1% of market value. Value-weighted BAB: 56 bps a month gross, Sharpe 0.49 against 1.08; five-factor alpha 24 bps (t 1.63). Net of costs, BAB earns 48 bps a month but only 16 bps five-factor alpha (not significant). The return is largely profitability and investment exposure.
- **Cederburg and O'Doherty** (JF 2016): the beta anomaly goes away in a conditional CAPM (abstract). The direction of their bias argument is that unconditional alpha is understated; the conditional one is insignificant.
- **Asness, Frazzini, Pedersen** (FAJ 2012): levered risk parity beat the market by about 4% a year, 1926 to 2010. **Anderson, Bianchi, Goldberg** (FAJ 2012): with realistic borrowing and trading costs the ranking reversed (search excerpt).
- **Conservative formula** (Blitz and van Vliet 2018): 1,000 largest US stocks, lowest-volatility half, then 100 names by momentum and net payout yield. A Robeco page reports 2 to 3% a year above the low-volatility portfolios, 1866 to 2021, unlevered, with lags in bull markets. It includes payout, so it is not a momentum-only test.
- **2017 to 2025** (search excerpts of S&P and commentary): S&P 500 Low Volatility 17.4% against 21.8% (2017), 24.4% against 28.7% (2021), -4.6% against -18.1% (2022). A paywalled blog's summary: since 2010 S&P 500 High Beta +514% against Low Volatility +405%; low volatility lagged by 14% in 2025. S&P pages refused my direct access.

**Not found:** any test of a levered low-risk winners book against an unlevered high-beta winners book at the same beta, in large caps, net of T-bill plus 1.5 to 2.5%. Frazzini and Pedersen's results assume much cheaper money.

### 1.4 Beta estimation

- Frazzini-Pedersen practice: volatility over one year of daily data, correlation over five years (3-day returns), then shrink toward 1 with weight 0.6 on the estimate (they say Vasicek's factor averages 0.61 on US stocks).
- **Welch** (CFR 2022): for single stocks, one year of daily data gives simulated RMSE of about 0.18 to 0.19 for OLS and 0.18 to 0.20 for Vasicek; five years of monthly data about 0.33. Winsorising daily returns at -2 and +4 times the market return does better (0.17 to 0.18). Weighting with a half-life of three to five months helps further.
- DM's betas sum the current and 10 lagged daily market returns; this matters for losers and old data.
- **Not found:** a measured realised-minus-target beta error for a 5 to 30 stock momentum book. Diversification shrinks independent estimation noise, but a momentum book's beta drifts together (sector bets), so that does not settle it.

## 2. The case against

- **Large caps, long leg** (Israel and Moskowitz, JFE 2013; 1927 to 2011, value-weighted, gross): long-side CAPM alpha is 9.30% a year in the smallest size quintile and **3.92% (t 3.83) in the largest**. Momentum does survive in large caps and after 1990. But the long side supplies only 38% of large-cap momentum alpha, and long-only alpha is weakest there. The winner portfolio's beta was 1.08.
- **Costs**: these alphas are gross. Lesmond, Schill and Zhou (2004) argue costs remove relative-strength profits; AQR's work says large-cap momentum survives costs. An unrefereed 2025 SSRN paper on S&P 500 members (2006 to 2024) reports a negative net alpha for WML (search excerpt only).
- **State rules**: GJS show the winner leg barely changes with market state or volatility. A long-only switch to the index would mostly swap one equity exposure for another.
- **Beta hedging** has failed out of sample for WML. A target beta adds leverage exactly after falls, when volatility is high. That is the opposite of volatility scaling, which has the better record.
- **Low risk**: much of the paper result is small stocks, construction, and other factors. Levering it costs money. Recent large-cap experience favoured high beta.
- **The universe**: no source studies momentum inside the Nasdaq-100.

## 3. Verdicts

### C2, beta-targeted momentum
- **Mechanism documented:** yes. Winner beta varies with the market's past, about 0.9 after bear markets and 1.4 after bull markets in DM.
- **Long leg, large caps:** beta variation yes for the long leg, but in all-stock value-weighted deciles. Not shown for Nasdaq-100. The **benefit of correcting it is not documented at all**.
- **Episodes:** DM count only four or five distinct bear-and-rebound episodes (1932, 1938-39, 2001-02, 2009). A Nasdaq-100 sample from 2005 holds about one large one, plus the short 2020 one.
- **Baseline:** the same winners book at constant leverage with the same average beta; and QQQ levered to that beta. Treat it as risk control with stated beta, not as a return source.

### C4, momentum when it is paid
- **Mechanism documented:** yes for WML, and replicated abroad for market state and volatility.
- **Long leg, large caps:** **no**. GJS find the effect mainly in losers. The dispersion sign in the candidate text is wrong.
- **Episodes:** about five crash clusters in 90 years; very few inside any Nasdaq-100 sample.
- **Baseline:** always-on winners at the same average beta; and the index at that beta. Prior: low.

### C6, levered calm winners
- **Mechanism documented:** leverage aversion and low-beta alpha, yes; contested on size, construction and costs.
- **Long leg, large caps:** weak. Largest-decile BAB alpha is modest. No test of this exact comparison.
- **Episodes:** not an episode effect. It rests on a long-run premium that lagged in strong up years (2017, 2021, and 2025 per commentary).
- **Baseline:** raw winners (high-beta names) at the same beta, net of the actual financing rate on all borrowed money; and QQQ levered to the same beta. The financing spread is charged on C6's extra borrowing, so it must be in the headline.

## 4. Sources and read depth

"Full text, parts" means I had the full PDF and read the relevant passages, not every page.

| Source | URL | Depth |
|---|---|---|
| Daniel, Moskowitz, "Momentum crashes", 2014 draft of JFE 2016 | https://business.columbia.edu/sites/default/files-efs/pubfiles/4607/mom11.pdf | full text, parts |
| Grundy, Martin, RFS 2001 | https://econpapers.repec.org/RePEc:oup:rfinst:v:14:y:2001:i:1:p:29-78 | excerpt and DM's account |
| Barroso, Santa-Clara, JFE 2015 (2014 draft) | http://www.snifferquant.com/gyantal/Incode/papers/Momentum%20Has%20Its%20Moments(scaling%20Momentum%20by%20vol),2014.pdf | full text, parts |
| Daniel, Jagannathan, Kim, 2019 | https://business.columbia.edu/sites/default/files-efs/pubfiles/26325/djk_20190217.pdf | full text, small parts |
| Dobrynskaya, HSE WP 2017; JIFMIM 2019 | https://wp.hse.ru/data/2017/09/22/1173030994/61FE2017.pdf | full text of WP, parts |
| Cooper, Gutierrez, Hameed, JF 2004 | http://home.business.utah.edu/finea/marketstates_112603.pdf | full text of draft, parts |
| Goyal, Jegadeesh, Subrahmanyam, 2022; RoF 2025 | https://www.bwl.uni-mannheim.de/media/Lehrstuehle/bwl/Area_Finance/Finance_Area_Seminar/FSS_2022/Goyal_Paper.pdf | full text of WP, parts |
| Wang, Xu, J. Empirical Finance 2015 | https://ideas.repec.org/a/eee/empfin/v30y2015icp79-91.html | excerpt |
| Stivers, Sun, JFQA 2010 | https://ideas.repec.org/a/cup/jfinqa/v45y2010i04p987-1014_00.html | excerpt of abstract |
| Huang, RFS 2022 | https://econpapers.repec.org/RePEc:oup:rfinst:v:35:y:2022:i:7:p:3303-3336. | excerpt |
| Avramov, Cheng, Hameed, JFQA 2016 | https://ideas.repec.org/a/cup/jfinqa/v51y2016i06p1897-1923_00.html | excerpt |
| Ehsani, Linnainmaa, JF 2022 | https://www.nber.org/papers/w25551 | excerpt |
| Israel, Moskowitz, JFE 2013 (2012 proof) | https://gritcap.com/enoalroa/2020/10/Israel-and-Moskowitz-The-role-of-shorting-firm-size-and-time-on-market-anomalies-2012.pdf | full text, parts |
| Frazzini, Pedersen, "Betting against beta", 2013 draft | https://pages.stern.nyu.edu/~lpederse/papers/BettingAgainstBeta.pdf | full text, small parts |
| Novy-Marx, Velikov, JFE 2022 | https://mysimon.rochester.edu/novy-marx/research/BABAB.pdf | full text, parts |
| Cederburg, O'Doherty, JF 2016 | https://experts.arizona.edu/en/publications/does-it-pay-to-bet-against-beta-on-the-conditional-performance-of/ | excerpt |
| Asness, Frazzini, Pedersen, FAJ 2012 | https://www.aqr.com/insights/research/journal-article/leverage-aversion-and-risk-parity | excerpt |
| Anderson, Bianchi, Goldberg, FAJ 2012 | https://cdar.berkeley.edu/sites/default/files/Anderson2012-01revised.pdf | excerpt |
| Robeco, "Conservative investing stands the test of time", 2022 (Blitz, van Vliet 2018 formula) | https://robeco.com/en-uk/insights/2022/05/conservative-investing-stands-the-test-of-time | web page (vendor); the 2018 paper not read |
| Welch, "Simply better market betas", CFR 2022 | https://cfr.ivo-welch.info/published/papers/welch2022simply.pdf | full text, parts |
| S&P 500 Low Volatility, 15 years live | https://www.spglobal.com/spdji/en/documents/education/education-sp-500-low-volatility-index-15-years-of-live-performance.pdf | excerpt (direct access refused) |
| Price Action Lab, 2025 | https://www.priceactionlab.com/Blog/2025/01/highs-beta-low-volatility-large-caps-largest-divergence/ | excerpt, paywalled; anecdote |
| UCLA Anderson Review, momentum | https://anderson-review.ucla.edu/momentum/ | excerpt |
| MTUM 2021, Advisor Perspectives | https://www.advisorperspectives.com/articles/2021/07/15/a-15-3-billion-quant-etf-loses-out-in-badly-timed-rebalance | excerpt |
| Lesmond, Schill, Zhou, JFE 2004 | https://www.bauer.uh.edu/rsusmel/phd/Lesmond_et%20al%20_2004_JFE.pdf | excerpt |
| Kumar, SSRN 5367656, 2025 (unrefereed) | https://papers.ssrn.com/sol3/Delivery.cfm/5367656.pdf?abstractid=5367656 | excerpt |
