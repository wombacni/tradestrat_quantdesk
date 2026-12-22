# Small-cap quality, long-only: what the literature says

Written 22 Dec 2026. Evidence only: no backtest, no figure computed from return data by us. Numbers in brackets [n]
refer to the source table. "Judgement" marks our own reading; simple arithmetic on published figures is labelled.

**Short answer.** Quality sorts small stocks, and the sorting is stronger there than in large stocks. But most of
what it finds is *which stocks to avoid*. In the most relevant test we found (long-only, small caps, net of costs,
1963-2012), the good side beat its small-cap benchmark by 0% to 1.9% a year depending on the definition. That is in
sample. Halved, it is too small to prove on any history the desk can get. It is a defensible way to hold
small-cap market exposure, not a source of high return.

## 1. Core papers

| Paper | What it measures | Sample | Result | Small vs large, long vs short |
|---|---|---|---|---|
| Sloan 1996 [1] | Accruals / assets | US 1962-91 | 10.4% a year long-short, equal-weighted | Value-weighted replication: 0.27% a month (t 2.1) [11] |
| Piotroski 2000 [2] | 9 yes/no accounting signals, among cheap stocks | US | Picking strong firms adds at least 7.5% a year to a value portfolio | Gone in large, well-followed firms |
| Novy-Marx 2013 [3] | Gross profit / assets | US from 1963 | About as strong as book-to-market | See section 3 for long-only |
| Fama-French 2015 (RMW) [4] | Operating profit / book equity | US 1963-2018 in [8] | 3.1% a year long-short, Sharpe 0.41 [8] | Long leg 1.0%, short leg 2.1% a year [8] |
| Ball et al. 2015, 2016 [5, 6] | Operating profit / assets; then with accruals removed | US 1963-2013 | Cash version: top minus bottom decile alpha 0.90% a month (t 8.5); makes the accrual signal redundant | Holds in microcaps and all other stocks |
| Asness, Frazzini, Pedersen 2019 (QMJ) [7] | Average of profitability, growth, safety | US 1957-2016, 24 countries | 0.29% a month (t 3.6); four-factor alpha 0.60% | See below |
| Asness et al. 2018 [9] | Size premium after removing quality | US 1957-2012, 23 other markets | Size alpha rises from 0.14% (t 1.2) to 0.49% a month (t 4.9) | Junk stocks are mostly small |
| Greenblatt's formula [10] | Return on capital plus earnings yield | US | No peer-reviewed post-2005 US test found; student theses disagree | Return on capital alone, small caps: +0.2% a year net (t 0.2) [10] |
| Bouchaud et al. 2019 [12] | Why it lasts | US analyst forecasts | Forecasts adjust too slowly to high profits; stronger where profits persist | Explains persistence, not size |

QMJ by size (US, 1957-2016, before costs) [7]: the smallest tenth of stocks gave 0.67% a month (t 4.5), the largest
0.23% (t 2.2). Small high-quality stocks earned 0.88% a month above T-bills, small junk 0.46%. The small high-quality
leg had a four-factor alpha of 0.23% a month (t 5.7), the small junk leg -0.39% (t -6.7).

Caution on [9]: its size alpha comes from a regression that hedges out the junk exposure. A long-only investor avoids
junk but does not earn that hedge (judgement).

## 2. After publication

- **General decay.** Returns of published signals are 26% lower out of sample and 58% lower after publication
  (McLean, Pontiff 2016, quoted in [13]). Jensen, Kelly and Pedersen find a 47% fall after the original samples, but
  a replication rate of 82%, and 86% among small stocks [13]. That is before costs.
- **Definitions matter.** Hou, Xue and Zhang (2017 draft) [11]: gross profit over *current* assets earns 0.38% a
  month (t 2.6); over *lagged* assets 0.16% (t 1.0). Operating profit over book equity, the basis of RMW, earns
  0.25% (t 1.2). Cash-based operating profit survives best (alpha 0.69%, t 4.8 against their own model).
- **Net of costs.** The average of 120 anomalies nets about 0.08% a month after publication and after 2005 [14].
- **Most recent and most important.** Chen and Welch (July 2026) [15] test about 170 signals after 2005 in the top 90%
  of market value. Profitability is the only group with a healthy median (0.24% a month, long-short). Cash-based
  operating profitability is first: 0.66% long-short, 0.40% for the long leg minus the market. But the spread of the
  long-leg results looks like pure chance, and their luck-adjusted long-leg estimate is zero for every signal.
  - Limit: this universe leaves out much of our range. In 2012 the largest 1,000 stocks were 86% of the market and
    the next 2,000 another 12% [10], so a 90% cut removes most small caps (judgement).
- **Accruals** were no longer reliably positive in the US by 2011 [16].
- **One theme, not many.** Novy-Marx and Medhat (2025) argue that profitability explains all other quality
  strategies [17]. Hsu, Kalesnik and Kose (2019) find premia for profitability, accounting quality, payout and
  investment, and **none** for leverage, earnings stability or profit growth [18]. So low
  leverage and stable earnings, both in our idea, lack support as return signals.

**S&P 600 against Russell 2000.** The S&P 600 admits only companies with positive earnings.
- S&P, which sells the index, reports a lead of about 1.6% a year over 25 years and no unexplained alpha once quality
  is included [19].
- This is not a clean test. The Russell 2000 also loses an estimated 1.3% to 2% a year to its
  predictable June reshuffle [20], as large as the whole gap. So the gap cannot be credited to quality alone (judgement).
- In November 2025 the S&P 600 was about 9 points behind for the year, its worst since 1994 [21].

**2018 to 2026.** From about 2017 to 2020, unprofitable small growth stocks beat other small caps for four years; in
2021 they collapsed [22]. From the April 2025 low they led again, by about 20 points [23]; 85-90% of small-cap managers
trailed [23]. By November 2026 profitable companies led by about 18 points for the year (press report) [24].

## 3. Long leg or short leg, and what is left after costs

The best evidence is Novy-Marx's test of quality **alone**: top 30% by signal, value-weighted, yearly in June, ranks
1,001 to 3,000 by size, no financials, July 1963 to December 2012, net of estimated spreads [10, table A1].

| Signal, small caps | Long side, net, against small-cap benchmark | Information ratio | Short side against benchmark | Worst cumulative lag |
|---|---|---|---|---|
| Piotroski F-score | **+1.9% a year (t 3.3)** | 0.46 | -3.1% | -12% |
| Low accruals | +1.8% (t 2.3) | 0.32 | -3.2% | -29% |
| Gross profit / assets | +1.5% (t 1.4) | 0.19 | -1.5% | -45% |
| Return on invested capital | +0.2% (t 0.2) | 0.03 | -2.9% | -30% |
| High and stable ROE, low debt | 0.0% (t 0.0) | 0.00 | -1.0% | -42% |
| Graham score | 0.0% (t 0.0) | 0.00 | -1.1% | -48% |

- For five of the six the avoided side lost more than the good side gained; for gross profitability they are equal.
  The best of six signals should not be read at face value.
- Blitz et al. [8] find the opposite for five factors combined (small-cap Sharpe 1.13 long, 0.94 short). But for
  profitability alone the short leg pays twice as much as the long leg.
- Muravyev et al. [25] find that average anomaly returns come from the short leg and vanish after borrow fees.

**Costs.** Quality changes slowly. Yearly turnover of the small-cap long side is 12% (gross profitability) to 56%
(F-score), costing 0.2% to 0.6% a year [10]. A stricter
assumption is 0.5% per trade for companies of 500m-1bn USD and 1% for 100-500m [26]. One large institution's real
small-cap impact averaged about 0.19% [27].

**Capacity.** Gross profitability could take more than 100bn USD a side (2012, all sizes) [28]. That
**weakens the small-account argument**: the signal itself is not capacity-limited. Only the smallest names are, and
those cost most (judgement).

## 4. The case against

1. **Junk rallies.** 2017-2020 and 2025 each brought long stretches of lagging. A gross-profitability portfolio lagged
   small caps by up to 45% cumulatively and trailed over 37% of five-year windows, in sample [10].
2. **Definition mining.** Dozens of definitions exist, and the deflator alone can remove the result (section 2). The
   desk's two data sources disagreed as well, in `eq_composite` and in Team G's scan.
3. **Price of quality.** A high price of quality predicts lower later returns; it was lowest in February 2000 [7]. We
   found no reliable 2026 reading for small caps.
4. **Delisting.** Leaving out failures flatters small caps. Shumway's convention is -30% for performance
   delistings with a missing return [7, citing 29]; for Nasdaq, -55%, after which the size effect there disappears [30].
   Survivorship helps junk most, so it can also *understate* a quality spread. Its sign must be checked, not assumed.
5. **Look-ahead.** Database vendors rewrite history. Re-standardised Compustat data flips the sign of annual accruals
   about 8% of the time, mostly not because of restatements [31]. Accrual signals are the most exposed.
6. **Overlap with what failed.** This line differs from `eq_composite` only if it uses small caps, its own
   construction and a single theme.

## 5. Realistic expectations (judgement, from the figures above)

| | In sample, net | After a 50% haircut |
|---|---|---|
| Lead over a matched small-cap benchmark | 0% to 1.9% a year | **0% to 1% a year** |
| Information ratio | 0 to 0.46 | **0 to 0.25** |
| Sharpe above T-bills, whole portfolio | 0.38 to 0.49 (1963-2012) | mostly the small-cap market; no separate haircut |

- **It cannot be proven.** Arithmetic: a t of 2 needs (2 / information ratio) squared years. At 0.25 that is 64 years,
  at 0.46 it is 19. The desk's usual bar would most likely reject a real effect of this size.
- **Risk is that of small caps.** Volatility was 20% to 22% a year and beta to small caps about 1 [10].
- **Rebalancing.** Yearly or quarterly with a buy/hold band (stricter to enter than to stay) is the best-supported
  cost control [28]. Anomaly returns cluster in the first month after filings, and June-only sorting uses stale data
  [32]. Quarterly is the compromise. Hold one year or longer.
- **Momentum.** The small high-quality leg has almost no momentum exposure (loading -0.01) [7], so it does not repeat
  the desk's bet, though both carry stock-market risk. Adding momentum to value plus profitability in small caps
  left the long-only information ratio unchanged (0.80 to 0.82, net) [10].
- **Quality with value is better supported than quality alone.** Small-cap value plus gross profitability: +3.9% a year
  net, information ratio 0.80, 1963-2012 [10]. That is a different hypothesis, from years when value paid.

## 6. Choices a pre-registration must fix first

| Choice | Default | Why |
|---|---|---|
| **1. Signal** | One: cash-based operating profit (before R&D) over **lagged** total assets. No composite of ten. | Strongest in [6], [11] and [15]; already includes low accruals. Leverage and earnings stability have no support as return signals [18]; use them, if at all, as a stated risk filter. |
| **2. Universe and benchmark** | US common stocks ranked about 1,001 to 3,000 by size, minimum price and dollar volume, dead companies included, no financials. Benchmark: the **same universe**, value-weighted. S&P 600 fund as second benchmark; Russell 2000 for information only. | Matches [10]. Avoids the reshuffle drag and microcaps. |
| **3. Portfolio** | Top 30%, value-weighted with a cap per name; enter in the top 30%, leave below the top 50%. | Equal weights cost two to three times more [28]. The 50% exit is our judgement. |
| **4. Timing and data** | Quarterly. Figures as first reported, used from the filing date plus one trading day; if filing dates are missing, a six-month lag. | [31, 32]; June convention in [7, 10]. |
| **5. Failures and costs** | Real delisting returns; if missing, -30% (NYSE) and -55% (Nasdaq). Costs 0.5% per trade, and double. | [26, 29, 30] |

Also fix whether the claim is "beats its benchmark" or "a better way to hold small caps"; the literature supports the
second more. Name the cheap alternative: an S&P 600 fund already screens for profits (access from Germany is open).

## What we could not check

- NBER, S&P, WisdomTree and Alpha Architect pages refused automated reading. S&P figures come from search excerpts.
- No independent, net-of-cost, long-only small-cap quality test on data after 2012 was found. **This is the biggest gap.**
- No final 2025 calendar-year returns for the S&P 600 and Russell 2000, and no usable MSCI small-cap quality figures.
- Authors of [7, 8, 9, 23] work for firms that sell such products; Novy-Marx consults for Dimensional.

## Sources

"Sections" means the paper was opened and the relevant tables and passages read, not every page. "Excerpt" means search excerpt only.

| # | Source | Year, venue | URL | Read | Relevance |
|---|---|---|---|---|---|
| 1 | Sloan, accruals and future earnings | 1996, Accounting Review | second-hand, via [11] | Not opened | Origin of the accrual signal |
| 2 | Piotroski, Value Investing | 2000, J. Accounting Research 38 | https://econpapers.repec.org/RePEc:bla:joares:v:38:y:2000:i::p:1-41 | Abstract (excerpt) | F-score works in neglected small value stocks |
| 3 | Novy-Marx, The Other Side of Value | 2013, J. Financial Economics 108 | https://www.nber.org/papers/w15940 | Abstract (excerpt) | Gross profitability |
| 4 | Fama, French, A five-factor model | 2015, J. Financial Economics 116 | https://econpapers.repec.org/RePEc:eee:jfinec:v:116:y:2015:i:1:p:1-22 | Abstract (excerpt) | RMW; figures here come from [8] |
| 5 | Ball et al., Deflating profitability | 2015, J. Financial Economics 117 | https://papers.ssrn.com/abstract=2414543 | Abstract (excerpt) | The deflator drives the result |
| 6 | Ball et al., Accruals, cash flows, operating profitability | 2016, J. Financial Economics 121 | https://www.ivey.uwo.ca/media/3775325/gerakos.pdf | Sections (2015 draft) | Cash-based measure replaces accruals |
| 7 | Asness, Frazzini, Pedersen, Quality minus junk | 2019, Review of Accounting Studies 24 | https://research-api.cbs.dk/ws/portalfiles/portal/60211462/lasse_heje_pedersen_et_al_quality_minus_junk_publishersversion.pdf | Sections | Small and large, long and short legs |
| 8 | Blitz, Baltussen, van Vliet, When Equity Factors Drop Their Shorts | 2020, Financial Analysts J. 76(4) | https://repub.eur.nl/pub/130144/Repub_130144_O-A.pdf | Sections | Long against short legs |
| 9 | Asness et al., Size matters, if you control your junk | 2018, J. Financial Economics 129 | https://research-api.cbs.dk/ws/files/57307999/lasse_heje_pedersen_et_al_size_matters_if_you_control_your_junk_publishersversion.pdf | Sections | Small junk hides the size premium |
| 10 | Novy-Marx, The Quality Dimension of Value Investing | c. 2013, working paper | https://www.ivey.uwo.ca/media/3775548/novy-marx.pdf | Sections | **Key source:** long-only, small-cap, net |
| 10b | Theses on the magic formula (Erasmus) | to 2021 | https://thesis.eur.nl/pub/65582/MasterThesis_MartijnKreft_474788.pdf ; https://thesis.eur.nl/pub/38619/Hoor-C.-ten-409680-.pdf | Excerpt | One finds no alpha after 2010, one no change |
| 11 | Hou, Xue, Zhang, Replicating Anomalies | 2020, Review of Financial Studies 33(5) | https://conference.nber.org/conf_papers/f102921/f102921.pdf | Sections (2017 draft; final figures may differ) | Which definitions survive |
| 12 | Bouchaud et al., Sticky Expectations | 2019, J. Finance 74(2) | https://econpapers.repec.org/RePEc:bla:jfinan:v:74:y:2019:i:2:p:639-674 | Abstract (excerpt) | Why it persists |
| 13 | Jensen, Kelly, Pedersen, Is There a Replication Crisis | 2023, J. Finance 78(5) | https://research-api.cbs.dk/ws/portalfiles/portal/95651880/theis_ingerslev_jensen_et_al_is_there_a_replication_crisis_in_finance_publishersversion.pdf | Sections | Replication by size; quotes McLean, Pontiff (2016) |
| 14 | Chen, Velikov, Zeroing in | 2023, JFQA 58(3) | https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf | Sections (2020 draft; [15] quotes about 0.04% from the later version) | Net of costs, near zero |
| 15 | Chen, Welch, What Useful Alphas? (uses the Chen-Zimmermann data) | 2026, arXiv | https://arxiv.org/abs/2607.06502 | Full text | **Key source:** long legs after 2005 |
| 16 | Green, Hand, Soliman, Going, Going, Gone? | 2011, Management Science 57(5) | https://econpapers.repec.org/RePEc:inm:ormnsc:v:57:y:2011:i:5:p:797-816 | Abstract (excerpt) | Decay of accruals |
| 17 | Novy-Marx, Medhat, Profitability Retrospective | 2025, NBER 33601 | https://www.nber.org/papers/w33601 | Abstract (excerpt) | Profitability explains quality |
| 18 | Hsu, Kalesnik, Kose, What Is Quality? | 2019, Financial Analysts J. 75(2) | https://rpc.cfainstitute.org/research/financial-analysts-journal/2019/ip-what-is-quality | Excerpt of summary | Which components pay |
| 19 | S&P Dow Jones Indices, SmallCap 600 studies | 2019-2020 | https://www.spglobal.com/spdji/en/education/article/index-construction-matters-the-sp-smallcap-600 | Excerpt | Index gap; seller's view |
| 20 | Institutional Investor, Big Things in a Small-Cap Package | 2018, trade press | https://www.institutionalinvestor.com/article/2bsxh0fonccwwte7864g0/innovation/big-things-in-a-small-cap-package | Page summary | Russell reshuffle drag, second-hand |
| 21 | Still Quality By Design (S&P authors) | Nov 2025, Seeking Alpha | https://seekingalpha.com/article/4847771-quality-by-design-deep-dive-into-recent-performance-of-sp-smallcap-600 | Excerpt | 2025 lag |
| 22 | Dimensional, The Small Caps That May Be Holding Back | 2022, manager note | https://www.dimensional.com/us-en/insights/the-small-caps-that-may-be-holding-back-your-portfolios-returns | Page summary | Junk run and 2021 reversal |
| 23 | Russell Investments, Quality stocks mispriced | Dec 2025, manager note | https://russellinvestments.com/content/ri/us/en/insights/russell-research/2025/12/quality-stocks-mispriced.html | Page summary | 2025 junk rally |
| 24 | 24/7 Wall St., The Russell 2000 Is Splitting in Two | Nov 2026, press | https://247wallst.com/investing/2026/11/30/the-russell-2000-is-splitting-in-two-and-wall-streets-top-strategists-are-picking-sides/ | Page summary | 2026 reversal; one strategist's figures |
| 25 | Muravyev, Pearson, Pollet, Anomalies and Their Short-Sale Costs | 2025, J. Finance (venue as listed by Team G) | https://conference.nber.org/conf_papers/f184100/f184100.pdf | Excerpt | Returns sit in the short leg |
| 26 | Factor Investing in Micro and Small Caps | 2018, CFA Institute blog | https://rpc.cfainstitute.org/blogs/enterprising-investor/2018/factor-investing-in-micro-and-small-caps | Page summary | Cost assumptions |
| 27 | Frazzini, Israel, Moskowitz, Trading Costs | 2018, working paper | https://papers.ssrn.com/abstract=3229719 | Excerpt, partly second-hand | Real small-cap impact |
| 28 | Novy-Marx, Velikov, A Taxonomy of Anomalies | 2016, Review of Financial Studies 29(1) | https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf | Sections (2015 draft) | Costs, capacity, buy/hold band |
| 29 | Shumway, The Delisting Bias in CRSP Data | 1997, J. Finance 52(1) | https://econpapers.repec.org/RePEc:bla:jfinan:v:52:y:1997:i:1:p:327-40 | Abstract (excerpt); -30% via [7] | Delisting returns |
| 30 | Shumway, Warther, Delisting Bias in Nasdaq Data | 1999, J. Finance 54(6) | https://econpapers.repec.org/RePEc:bla:jfinan:v:54:y:1999:i:6:p:2361-2379 | Abstract (excerpt) | -55% for Nasdaq |
| 31 | (Re-)Standardized Financial Statement Data; see also Lyle, Siano, Yohn 2024 | 2024, working papers | https://som.yale.edu/sites/default/files/2024-07/Re-Standardized%20Financial%20Statement%20Data.pdf | Excerpt | Vendor data rewrites history |
| 32 | Bowles, Reed, Ringgenberg, Thornock, Anomaly Time | 2024, J. Finance 79(5) | https://scholarsarchive.byu.edu/facpub/8579 | Abstract (excerpt) | Freshness of filings |
