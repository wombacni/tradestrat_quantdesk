# High-beta line: literature on stock-level momentum refinements (C1, C5, C8, C9)

23 Dec 2026. Stage 1, evidence only. Nothing was run. Every figure is quoted from a source; none is computed from
price data. Read depth is given in section 5. "Excerpt" means a search result or a secondary summary.

**Bottom line.** I found no refinement with published evidence that is at once in large caps, after 2010 and net
of costs. Most large-cap evidence ends before 2013 and is gross. Most of it is long-short, not long-only.

## 1. Evidence per signal

### Residual momentum (the core of C1)

- Blitz, Huij, Martens (2011). Rank on the 12-1 return left after removing factor exposures. In the thesis chapter
  version, large caps only (market value above USD 1 bn in 2007, deflated back in time; CRSP, sample ending 2007,
  long-short, gross): Sharpe **0.52 against 0.35** (1-month hold), **0.45 against 0.24** (3 months), 0.38 against
  0.24 (6 months), residual against total return. The large-cap cut is broad (about 70% of stocks pass it), so it
  is not a top-200 test.
- The same chapter: total-return momentum averaged only 0.35% a year in 2000 to 2007, insignificant.
- Gutierrez and Prinsky (2007) find that firm-specific return drifts longer than common return. I saw this only as
  cited by Blitz et al.
- Blitz, Hanauer, Vidojevic (2020): less crash risk and nearly double the Sharpe of plain momentum (excerpt). The
  headline long US test appears to be equal-weighted (excerpt). I found no post-publication large-cap figure.
- Chaves (2016): a market-only residual works in the US and 21 countries (excerpt).
- Relation to the radar. "Own move divided by residual volatility" is a one-factor, volatility-scaled residual
  momentum. It is this family, not a new one. The published form uses a multi-factor model, a 12-1 window and
  monthly re-estimation.
- **The 5- and 21-day horizons are not supported as continuation signals.** Short-term residual returns tend to
  *reverse*. Blitz et al. report residual reversal profits net of costs, also in large caps after 1990 (excerpt).

### Multi-horizon blends, the "echo", acceleration, trend factor

- Novy-Marx (2012): US momentum comes mainly from months 12 to 7, most clearly in the largest, most liquid stocks
  (excerpt of abstract).
- Goyal and Wahal (2015): the US echo exists, but there is no robust echo in 37 other countries. It may be a
  carry-over of short-term reversal from month 2 (excerpt).
- Han, Zhou, Zhu (2016): a "trend factor" over 3 to 1,000 day averages beats momentum (excerpt of abstract). A blog
  replication for 2015 to 2026 reports the monthly spread falling from 1.63% to 0.17%, gross; its author later
  corrected a price bug (about 4.8% a year, Sharpe about 0.5) and kept the conclusion. Anecdote, not evidence. The
  replication also has no size filter.
- Acceleration (Ardila, Forro, Sornette 2015): gross decile results, 1963 to 2013, better than momentum (excerpt).
  No large-cap test found. A separate price-path convexity paper finds a negative short-horizon relation (excerpt).
- **I found no study showing that blending 1, 3, 6 and 12 months beats one horizon in large caps out of sample.**

### Day and night momentum (C5): the sign

- **Formation: past intraday (open-to-close) returns predict continuation. Past overnight returns do not.**
  Barardehi, Bogousslavsky, Muravyev: intraday-signal portfolios show short-term reversal and momentum without
  long-term reversal; overnight-signal portfolios show only long-term reversal. US stocks, 1926 to 2019, monthly
  holding, NYSE breakpoints, long-short deciles, gross. The authors' slides report that the result survives
  value-weighting, dropping small stocks (bottom 20% of market value), dropping earnings windows, and using a
  9:45 midquote as the open (1985 to 2015). The alpha values are in figures I could not read.
- **This is not the same as Lou, Polk, Skouras (2019).** They ask *when* plain momentum's profit is earned. Answer:
  overnight. 1993 to 2013, CAPM alpha 0.98% a month overnight (t 3.84), -0.02% intraday. In large caps (above the
  NYSE median): 1.04% overnight (t 5.90), -0.24% intraday (appendix, three-factor).
- They also find that each component predicts *itself* and reverses in the other. One-month signals, value-weighted
  three-factor alphas, long winners and short losers, 1993 to 2013: past overnight winners earn +3.47% overnight and -3.02% intraday next month; past intraday
  winners +2.41% intraday and -1.77% overnight. A close-to-close holder gets only the small difference.
- So C5 should rank on the **intraday** part and hold close to close. Ranking on overnight return would be wrong.
- Publication: listed as accepted or forthcoming at the Review of Financial Studies. Year, volume and pages differ
  between sources, so treat them as unverified. I found no replication on data after 2019 with large caps and costs.
  An Indian test (StockViz, excerpt) found intraday ranking below ordinary ranking; anecdote.
- Bogousslavsky (2021, JFE) studies when anomaly returns accrue within the day. It does not give a ranking rule.

### Earnings-backed momentum (C8)

- Chan, Jegadeesh, Lakonishok (1996) is the classic result that price and earnings news each add drift. I did not
  reopen it.
- Novy-Marx (2015): earnings momentum subsumes price momentum, also in large caps. Value-weighted, 1975 to 2012,
  top against bottom 30%, gross, largest NYSE size quintile: price momentum 0.35% a month (t 1.48), surprise (SUE)
  0.26% (t 2.46), announcement-window return (CAR3) 0.20% (t 2.12).
- The same paper, above-median stocks: the price-momentum slope falls from 0.83 (t 3.02) in 1975 to 1993 to
  **0.20 (t 0.50) in 1994 to 2012**. The announcement-return slope stays significant.
- Brandt et al. (2008): sorting on the announcement-window return works in the largest 1,000 stocks, but the spread
  is much smaller (0.89 to 1.4% a quarter against at least 2.5% in all stocks). 1987 to 2004, gross. Most of the
  return arrives around the *next* announcements.
- Martineau (2022): post-announcement drift is **absent in large stocks since 2006** (abstract, via index page). One
  2025 student thesis reports large-cap drift returning after 2020 (excerpt; weak).
- Lou et al.: earnings momentum profits are also earned overnight.

### Volume-conditioned momentum (C9)

- Lee and Swaminathan (2000): NYSE and AMEX only, 1965 to 1995. **Nasdaq stocks were excluded**, partly because
  Nasdaq volume is counted differently. Low-volume stocks beat high-volume stocks. But the momentum *spread* is
  larger in high-volume stocks. In the largest half of stocks both effects are weaker: momentum spread 0.95% a month
  for high volume against 0.24% for low volume.
- So "prefer quiet winners" is a statement about long-horizon life cycle, not a proven filter for a monthly book.
- Medhat and Schmeling (2022, RFS): in high-turnover stocks, last month's winners keep winning. It survives costs
  and is strongest in the largest, most liquid stocks (excerpt of abstract). A secondary summary gives 0.62% a month
  in large caps (t 3.01). This runs opposite to the life-cycle reading. It is a one-month signal with full monthly
  turnover. The desk's entry `idea_b17` notes a crude large-cap rebuild as flat since 2018.

### Momentum in mega caps, the Nasdaq-100, and live funds

- Israel and Moskowitz (2013): no reliable link between momentum and size over 86 years; about half of the profit
  is on the long side (excerpt of abstract).
- Against it: the Novy-Marx large-cap figures above.
- **I found no peer-reviewed momentum study of the Nasdaq-100.** A Tartu thesis reports 75% of tested strategies
  behind the index (excerpt, weak). An S&P 100 study reports significant profits to 2006 or so, another older study
  none for 2000 to 2006 (excerpts).
- Live, published: S&P 500 Momentum index 17.17% a year against 14.22% for the S&P 500 since October 2015 (Invesco
  figure via excerpt; end date not shown). QMOM, a concentrated equal-weight momentum fund, 9.82% a year from
  Dec 2015 to 30 Nov 2026 (issuer page, no index shown). Reviews say it trails broad large caps (excerpt). MTUM
  against its index: not verified. The periods differ, so these figures are not directly comparable.

### Concentration

- Alpha Architect backtests (vendor, gross): fewer names and faster rebalancing raised returns.
- I found **no peer-reviewed large-cap study of 5 against 30 names**.
- Bessembinder (2018): most US stocks since 1926 returned less over their life than T-bills; 4% of firms produced
  all net wealth creation (excerpt of abstract). With 5 names, the result depends on catching rare big winners. The
  spread of possible outcomes is very wide. The desk's own book already shows this.

## 2. The case against

- **Decay.** McLean and Pontiff (2016): returns of 97 predictors are 26% lower out of sample and 58% lower after
  publication. Chordia, Subrahmanyam, Tong (2014): anomaly returns about halved with higher liquidity (excerpt).
- **Data mining.** Hou, Xue, Zhang (2020): 65% of 447 anomalies fail |t| > 1.96 with NYSE breakpoints and value
  weights; 85% fail t > 3. Harvey, Liu, Zhu (2016) ask for t > 3. None of the large-cap figures above is a
  post-2010 result that clears t = 3.
- **Costs.** Novy-Marx and Velikov (2016): strategies above 50% turnover a month rarely survive costs; a buy/hold
  band helps most. This supports the hysteresis in C1. Large Nasdaq names are cheap, so decay matters more.
- **Momentum may not be its own thing.** Ehsani and Linnainmaa (2022) find it is factor momentum (excerpt).
- **The desk's own record.** Eight signals, residual among the weakest (+0.13 in the design window against +0.46
  for 6-1), differences inside noise. Three time frames that must agree were worse than plain momentum.
- **Long-only, few names, one sector-heavy index.** All published evidence is on broad universes with deciles of
  hundreds of stocks. A top-10 of 100 names is a different, much noisier object. None of it shows that a signal
  difference could be detected there.

## 3. Ranking of refinements by large-cap evidence

1. **Residual, volatility-scaled 12-1 momentum (C1, long horizon only).** Clearest large-cap comparison against
   plain momentum, about double the Sharpe; but ends 2007, gross, and the desk's small test did not show it.
2. **Announcement-return confirmation (C8).** Holds in large caps to 2012 and subsumes price momentum there; but
   drift in large stocks is reported gone since 2006, and the return is small.
3. **Intraday-formation momentum (C5).** Recent, top-journal, clear sign, rarely used; but I saw no large-cap
   magnitude, nothing after 2019, nothing net of costs.
4. **High-turnover short-term momentum (part of C9).** Claimed strongest in large caps and net of costs; but I have
   only excerpts, turnover is very high, and the desk's rough check was flat.
5. **Multi-horizon blend, acceleration, trend factor.** No convincing large-cap out-of-sample evidence.
6. **Low-turnover winners (C9, life-cycle form).** Old, excludes Nasdaq, and weaker in large firms.

C1's honest description: a sensible construction (one scaled score, hysteresis) with weak evidence that it beats
6-1. Its 5- and 21-day parts should be dropped or treated as reversal. If C5 or C8 is tested, test one fixed
definition against plain momentum and expect that the difference cannot be told from noise on 100 names.

## 4. Data needed

| Candidate | Needs | Status and traps |
|---|---|---|
| C1 | daily close, benchmark, member lists | available. Members without prices before about 2015 |
| C5 | open and close, splits and dividends | available. Check open quality (stale or missing opens). Put the dividend into the overnight part |
| C8 | announcement date and time of day; SUE optional | earnings dates "in work". SEC 8-K item 2.02 filing times are a free route (from my knowledge, not checked). Before or after market decides which day is the reaction. SUE needs first-reported, not restated, figures. Analyst consensus is not free |
| C9 | volume, shares outstanding | volume available; shares from SEC filings, point in time. Nasdaq volume is not comparable with NYSE volume in early years; rank within one venue |

Timing: all signals use data to t-1 and fill at the close of t (desk lag 1).

## 5. Sources and read depth

"Text" = I extracted the PDF text and read the relevant passages (figures and some table layout lost).

| Source | Depth | URL |
|---|---|---|
| Barardehi, Bogousslavsky, Muravyev, slides of the day/night paper (Jacobs Levy Center, 2022) | slides, text | https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2022/09/Bogousslavsky.pdf |
| Same paper, abstract (SSRN 4069509; RFS) | excerpt (SSRN refused the fetch) | https://doi.org/10.2139/ssrn.4069509 ; https://sfs.org/rfs-forthcoming-paper-95/ |
| Lou, Polk, Skouras 2019, JFE 134 | text, parts | https://personal.lse.ac.uk/polk/research/TugOfWar.pdf |
| Lou, Polk, Skouras, internet appendix 2018 | text, parts | https://personal.lse.ac.uk/polk/research/ATugofWar_appendix_20180508.pdf |
| Bogousslavsky 2021, JFE 141 | excerpt | https://econpapers.repec.org/RePEc:eee:jfinec:v:141:y:2021:i:1:p:172-194 |
| Blitz, thesis "Benchmarking Benchmarks" 2011, ch. 2 (residual momentum, based on Blitz, Huij, Martens) | text, parts | https://repub.eur.nl/pub/22624/EPS2011225F&A9789058925687.pdf |
| Blitz, Huij, Martens 2011, J. Empirical Finance 18 | excerpt (article not opened) | https://www.cxoadvisory.com/momentum-investing/stripping-risks-from-a-stock-momentum-strategy/ |
| Blitz, Hanauer, Vidojevic 2020, IREF 69 | excerpt | https://ideas.repec.org/a/eee/reveco/v69y2020icp932-957.html |
| Chaves 2016 | excerpt | https://alphaarchitect.com/swedroe-spotlight-enhancing-momentum-strategies-via-idiosyncratic-momentum/ |
| Novy-Marx 2012, JFE 103 | excerpt | https://econpapers.repec.org/RePEc:eee:jfinec:v:103:y:2012:i:3:p:429-453 |
| Goyal, Wahal 2015, JFQA 50 | excerpt | https://econpapers.repec.org/RePEc:cup:jfinqa:v:50:y:2015:i:06:p:1237-1267_00 |
| Han, Zhou, Zhu 2016, JFE 122 | excerpt | https://ideas.repec.org/a/eee/jfinec/v122y2016i2p352-375.html |
| Blog replication of the trend factor | full page (summary), anecdote | https://thereplication.substack.com/p/i-replicated-a-famous-factor-paper |
| Ardila, Forro, Sornette 2015, SFI 15-30 | excerpt | https://ideas.repec.org/p/chf/rpseri/rp1530.html |
| Novy-Marx 2015, "Fundamentally, momentum is fundamental momentum" (NBER 20984) | text, parts | https://mysimon.rochester.edu/novy-marx/research/FMFM.pdf |
| Brandt, Kishore, Santa-Clara, Venkatachalam 2008, working paper | text, parts | https://www.anderson.ucla.edu/documents/areas/fac/finance/ear.pdf |
| Martineau 2022, Critical Finance Review 11 | abstract as summarised from the index page | https://econpapers.repec.org/article/nowjnlcfr/104.00000122.htm |
| Lee, Swaminathan 2000, J. Finance 55 | text, parts | https://www.johnhcochrane.com/s/lee_swaminathan_returns_volume_JF.pdf |
| Medhat, Schmeling 2022, RFS 35 | excerpt (PDF access refused) | https://econpapers.repec.org/RePEc:oup:rfinst:v:35:y:2022:i:3:p:1480-1526. |
| Israel, Moskowitz 2013, JFE 108 | excerpt | https://ideas.repec.org/a/eee/jfinec/v108y2013i2p275-301.html |
| McLean, Pontiff 2016, J. Finance | excerpt | https://www.gwern.net/doc/economics/2016-mclean.pdf |
| Chordia, Subrahmanyam, Tong 2014 | excerpt, secondary | https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf |
| Hou, Xue, Zhang 2020, RFS; Harvey, Liu, Zhu 2016, RFS | excerpt | https://www.nber.org/papers/w23394 ; https://nber.org/papers/w20592 |
| Novy-Marx, Velikov 2016, RFS | excerpt | https://www.nber.org/papers/w20721 |
| Ehsani, Linnainmaa 2022, J. Finance 77 | excerpt | https://www.nber.org/papers/w25551 |
| Bessembinder 2018, JFE 129 | excerpt | https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:3:p:440-457 |
| Nyllinge, Oldenburg 2025 (thesis); Tartu thesis; S&P 100 studies | excerpt, weak | https://core.ac.uk/download/479160720.pdf ; https://link.springer.com/article/10.1057/jam.2010.22 |
| Alpha Architect on construction (vendor) | excerpt | https://alphaarchitect.com/how-portfolio-construction-affects-momentum-funds/ |
| Invesco SPMO page; Alpha Architect QMOM page | excerpt; page fetched | https://www.invesco.com/us/en/financial-products/etfs/invesco-sp-500-momentum-etf.html ; https://funds.alphaarchitect.com/qmom |
| Gutierrez, Prinsky 2007, J. Financial Markets 10 | not read; cited via Blitz | https://ideas.repec.org/a/eee/finmar/v10y2007i1p48-75.html |
| StockViz, "Day vs. night momentum" 2026 | excerpt, anecdote | https://stockviz.biz/2026/07/14/day-vs-night-momentum/ |
