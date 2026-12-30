# models-r05: price-and-volume effects left among liquid US shares after 2003 (scout, 30 December 2026)

VW = value weighted; LS = long best minus short worst; ex-micro = small shares excluded; %/m = percent a month; SR = yearly Sharpe ratio.
"full / part / abstract" = how much was read. Turnover is as each paper defines it.

## Table

| # | Effect or model (universe, weighting) | Older figure | After 2003 / 2005, gross %/m | Turnover; net %/m | Swing / SR | Source, table, read |
|---|---|---|---|---|---|---|
| 1 | ~200 published anomalies, median LS; top 3,000 and top 90% of market value | 0.26 (to 2005) | **0.07** (2006 on); top 1,000 about 0.07 | not given; below 0 by the authors' argument | SR 0.11 | S1, T1, part |
| 2 | Momentum family (17), same universe (mixes price and other momentum) | not found | mean **0.01**, median 0.05 | not given | not given | S1, T3 |
| 3 | Trading and liquidity family (13), same | not found | mean 0.09, median 0.11 | not given | not given | S1, T3 |
| 4 | Off-season momentum (other calendar months), same | not found | **0.54** (0.13 after their luck shrinkage); long leg minus market 0.05 | not given | not given | S1, T2 |
| 5 | Seasonal momentum, 16 years and more, same | not found | 0.48 (shrunk 0.21); long minus market 0.04 | not given | not given | S1, T2 |
| 6 | 12-month momentum, VW deciles, price >= $5, smallest NYSE size fifth out, **1993-2013** (straddles 2003) | - | about 0.96 CAPM alpha (0.98 overnight, -0.02 in the day; sum is mine) | not given | not given | S2, T2, part |
| 7 | One-month reversal, same universe and years | - | **no close-to-close effect** (stated in text) | - | - | S2, text to T2 |
| 8 | Low idiosyncratic volatility, same | - | about 1.02 CAPM alpha (2.48 day, -1.46 night; my sum) | not given | not given | S2, T2 text |
| 9 | Low share turnover (12 months), same | - | about 0.28 CAPM alpha (0.57 and -0.29; my sum) | not given | not given | S2, T2 text |
| 10 | Characteristics hedge portfolios, non-microcaps | 12 independent inputs 1980-2014 | since 2003 **not different from zero**; 2 inputs left | - | - | S3, abstract |
| 11 | Momentum, all shares, cost-reduced, 2006-2016 | - | - | net **0.16** | std. error 0.30-0.60 | desk note momentum-r03 (Chen-Velikov) |
| 12 | ML on ~320 anomaly inputs, VW deciles, NYSE breaks, 2005-2021: ensemble | - | **1.07** (t 3.3) | 130% two-sided; **0.83** (t 2.6), cost 0.24 | SR 0.80; monthly SD about 4.6 (my arithmetic) | S4, T1-2, part |
| 13 | same, best single model (LSTM1; picked after the fact from nine) | - | 1.63 (t 4.6) | 130%; 1.42; six-factor net alpha 1.20 | SR 1.11; SD about 5.1 | S4, T1-2 |
| 14 | same, weakest nets (linear OLS-Huber; five-layer network) | - | 0.48; 0.66 | net 0.29; 0.40 (t 0.8; 1.2) | SR 0.32; 0.47 | S4 |
| 15 | GKX network NN4, VW deciles, all shares, 1987-2016, **no split** | - | 2.26 (LS), SD 5.80 | 127%; net not given; FF5+momentum alpha 1.76 | SR 1.35 | S5, T7-8, part |
| 16 | Jensen et al., shares above the NYSE median size, 115 inputs, 1981-2020, **no split** | - | plain decile sort gross SR 1.10 | sum of weight changes 2.6 a month; net SR **-11.9** at $10bn. Cost-aware learner: turnover 0.32, gross SR 1.43, net 1.38 (leverage 3.6) | see left | S6, T2, part |
| 17 | Learned horizons 1 to 12 months, VW deciles, US | strong before 2004 | 1-month target: net "close to zero" 2004-2021; 3-12 months clearly better. **No figures** | - | - | S7, house summary only |

## Joint conditions (none has a verified post-2003 figure here)

| Joint | Figure | Limit | Source, read |
|---|---|---|---|
| Last month's return x turnover: reversal at low, continuation at high | "as strong as 12-month momentum", strongest in the largest and most liquid, survives costs; **no number read** | sample, post-2005 size not verified | S8, abstract |
| Industry-relative reversal x low turnover (longer) / high volatility (faster) | direction only; reversal strongest in microcaps; plain reversal "fairly weak outside microcaps" | no figure | S9, slides of the authors, full |
| Within-industry reversal cleaned of analyst news, large covered shares (~75% of value) 1982-2009 | three-factor alpha 1.34 (t 9.3) against plain 0.33 (t 1.4); cost about 0.80, turnover about 90% a side | needs analyst forecasts, so **not price-only**; mostly before 2003 | S10, part |
| Momentum x smooth path ("frog in the pan") | gap smooth minus jumpy: 5.94 vs -2.07 per 6 months all shares (search excerpt); large 30% 4.92, small 30% 7.17, per 6 months | 1927-2007; post-2003 not found | S11, part |
| Short-term signals combined (reversal, short momentum, revisions, risk, seasonality) with buy/hold bands | net alpha above 6% a year at 25 bp a side; single signals net below -2%; decay after publication 18-40% | universe is **MSCI World**, 1985-2021, not US; includes revisions; secondary summaries only | S12, search excerpt |
| Learned non-linear function of past returns (charting) | "strong among the largest 500"; no number read | size of effect not verified | S13, abstract |

**Not found (no post-2003, liquid-universe figure):** 52-week high, residual momentum, volume shocks, MAX x sentiment or market state (no US large-share
study opened), momentum x path, same-month seasonality net of costs. One search excerpt (not opened) has a US 52-week-high strategy significantly
negative 2001-2014 (Lobao, Fernandes 2017); treat as unverified.

## The learned models: where the gain sits

- **Microcaps.** S4 already uses NYSE breakpoints and value weights; dropping the smallest 20% on top takes on average 0.10 %/m off the net (T3). Avramov,
  Cheng, Metzker (S14, abstract): gains fall considerably without microcaps, distressed shares or volatile periods, and further with costs.
- **Short side.** S14: deep-learning signals stay profitable on the long side and in recent years (abstract, no figure). S5 NN4: best tenth +1.75, worst
  -0.52 %/m excess return, so the spread over the market is not given in the table. A long-only figure after 2003 against the market: **not found**.
  S1 row 4-5: for single anomalies the long leg beats the market by only 0.04-0.05 %/m, which their method cannot tell from zero.
- **One-month turnover.** S4: 120-140% a month two-sided, cost 0.19-0.26 %/m. Holding 2 months instead of 1 changes net by +0.03, 3 months -0.18,
  4 months -0.15 (T3, averages over models). S7 says the opposite helps: **train** on a longer horizon, not only trade less. Not reconciled.
- **Inputs.** All learned results read use accounting inputs too. **None shows what price, volume and company actions alone give after 2003 net.**
  S6 Figure 6: net of costs the themes that matter for large shares are value, quality and momentum; short-term reversal and low risk (incl. MAX,
  past-month volatility) lose their weight because they turn over too fast. Two of the three themes that stay need accounts.

## Against

- S1: after 2005 in the top 90% of value the spread of t-values across ~170 anomalies is almost what luck alone gives (variance 1.09); momentum, value
  and intangibles "essentially dead". Draft of 8 July 2026, not peer reviewed; a median over single signals, so it does not rule out a gain from
  combining them.
- S3: since 2003 non-microcap hedge returns not different from zero.
- S4 is the friendliest and still weak in places: signals were used before their publication (the public version read does not restrict to published
  ones); the LSTM lead comes largely from 2008-09 (their Figure 3); ensemble t 2.6 net, weaker models t 0.8-1.8. A newer version (search excerpt of a
  summary page) says restricting to published anomalies costs about 46 bp a month, post-2005 34 bp, trading 23 bp. **Not verified; it would take most
  of the 0.83.**
- S5 and S6 have no subperiod split, so their large Sharpe ratios say nothing about 2003 on.
- S6: the plain monthly decile sort that our idea resembles is ruinous for a large investor. Our cost is far smaller than at $10bn, but turnover of
  130% two-sided at 10-20 bp a side is still 0.13-0.26 %/m (my arithmetic), about as much as S4 paid.

## Three joints with the best evidence after 2003 (weak, in this order)

1. A learned, non-linear combination of many inputs, VW and ex-micro, 2005-2021 (S4, net 0.83 ensemble). The only post-2005 net figure with a t-value,
   but with accounting inputs.
2. Last month's return x turnover (S8). Best-placed price-and-volume joint: claimed strongest in the largest shares. No figure read: **open a copy
   before building on it**.
3. Industry-relative reversal conditioned on turnover and volatility (S9, S10). Direction supported; size after 2003 in large shares unknown.
Candidate single input, not a joint: same-calendar-month / off-season seasonality, the best price effect left in S1 (0.5 %/m gross, about 0.1-0.2 after
shrinkage).

## Three inputs to leave out

1. Plain last-month return on its own: no effect VW ex-micro 1993-2013 (S2), 0.33 (t 1.4) in large covered shares 1982-2009 (S10).
2. MAX and past-month volatility as fast inputs: decay within weeks, lose their weight net of costs (S6). (Low volatility as a slow input is another matter.)
3. Volume shocks (high-volume premium): no post-2003 large-share evidence found. Leaving it out is a choice for lack of evidence, not a disproof.
Overnight against daytime return: huge gross persistence (decile spread 3.47 %/m in the next month's nights, offset by -3.24 in its days, S2 T1), so
almost nothing is left close to close; do not add it for a strategy that holds through both.

## Sources

- S1 Chen, Welch, 2026, What useful alphas? draft 8 July 2026. https://arxiv.org/pdf/2607.06502 (part)
- S2 Lou, Polk, Skouras, 2019, JFE 134, A tug of war. https://personal.lse.ac.uk/polk/research/TugOfWar.pdf (part)
- S3 Green, Hand, Zhang, 2017, RFS 30. https://ideas.repec.org/a/oup/rfinst/v30y2017i12p4389-4436..html (abstract; an older 2014 draft was opened, not used)
- S4 Azevedo, Hoegner, Velikov, The expected returns on machine-learning strategies. https://afajof.org/management/viewp.php?n=75544 (part)
- S5 Gu, Kelly, Xiu, 2020, RFS 33. https://www.aqr.com/-/media/AQR/Documents/Journal-Articles/Empirical-Asset-Pricing-in-Machine-Learning.pdf (part)
- S6 Jensen, Kelly, Malamud, Pedersen, Machine learning and the implementable efficient frontier, version of 2023. https://afajof.org/management/viewp.php?n=32368 (part)
- S7 Blitz, Hanauer, Hoogteijling, Howard, 2023, J. Financial Data Science. https://www.robeco.com/en-uk/insights/2023/07/the-term-structure-of-machine-learning-alpha (the house's summary only; they sell this)
- S8 Medhat, Schmeling, 2022, RFS 35, Short-term momentum. https://ideas.repec.org/a/oup/rfinst/v35y2022i3p1480-1526..html (abstract)
- S9 Dai, Medhat, Novy-Marx, Rizova, talk slides. https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2023/09/Novy-Marx-Presentation.pdf (full; paper not opened; fund house)
- S10 Da, Liu, Schaumburg, 2011, NY Fed staff report 513. https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr513.pdf (part)
- S11 Da, Gurun, Warachka, 2014, RFS, Frog in the pan. https://academicweb.nd.edu/~zda/Frog.pdf (part)
- S12 Blitz et al., 2023, FAJ 79, Beyond Fama-French factors. https://rpc.cfainstitute.org/research/financial-analysts-journal/2023/beyond-fama-french-factors-alpha-from-short-term-signals (search excerpts only)
- S13 Murray, Xia, Xiao, 2024, JFE 153, Charting by machines. https://ideas.repec.org/a/eee/jfinec/v153y2024ics0304405x2400014x.html (abstract)
- S14 Avramov, Cheng, Metzker, 2023, Management Science 69. https://ideas.repec.org/a/inm/ormnsc/v69y2023i5p2587-2619.html (abstract)
- Not used from the list: McLean-Pontiff, Novy-Marx-Velikov (see momentum-r03); Leung et al., Heston-Sadka, Keloharju (2014 draft fetched, no size or post-2003 split found by text search), Gervais, Bali et al. (not read).

## Access

- Refused or closed, one try each, then left: openaccess.city.ac.uk (bot wall), repec.cepr.org (robots disallows all and 403; my one request went out
  before the robots rule was built into my fetch), nber.org (403), dachxiu.chicagobooth.edu (bot challenge), papers.ssrn.com (403), alphaarchitect.com
  (403), webarchive.lib.cuhk.edu.hk (captcha page). mysimon.rochester.edu: robots disallows all, not fetched (**the earlier desk note momentum-r03 cites a
  PDF from it**). mro.massey.ac.nz reset the connection.
- No page carried instructions that I noticed. No returns computed, no market data opened. Figures from PDFs were read from text I extracted with a small
  script; table columns were matched by their printed order.
