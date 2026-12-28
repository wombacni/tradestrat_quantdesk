# momentum-r01: concentration of a long-only momentum book (scout1, 28 Dec 2026)

Reading marks: FULL, EXCERPT, ABSTRACT, SEARCH (search-result summary only, not opened), MEMORY.

## S1. Andreu, Swinkels, Tjong-A-Tjoe (WP Jan 2011; journal 2013), "Can exchange traded funds be used to exploit country and industry momentum?" FULL (working paper, 23 pages)
https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2011-Braga/papers/0166.pdf
Rule: rank on past J months, long top 1 or 3, short bottom 1 or 3, hold K (overlapping). All figures winner MINUS loser, gross, % a month. No long-only figures.
- US 10 French industries 1926-2009, J=K=6: top/bottom 1: 0.43 (t 2.65); 3: 0.27 (t 2.61). J=K=12: 1: 0.12 (t 0.78); 3: 0.08 (t 0.84).
- US 30 industries 1926-2009, 3 v 3: 6/6 0.50 (t 3.35); 12/12 0.37 (t 2.52).
- 16 developed MSCI countries 1970-2009: 6/6: 1 country 0.73 (t 2.06), 3 countries 0.74 (t 3.13). 12/12: 1: 0.56 (t 1.69); 3: 0.34 (t 1.43).
- ETFs: 9 sector SPDRs 1998-2009, 6/6: top1 0.84 (t 1.29), top3 0.27 (t 0.76); 12/12 top3 -0.05 (t -0.14). 16 iShares countries 1996-2009, 6/6: top1 0.61 (t 1.14), top3 0.47 (t 1.37); 12/12: top1 0.05 (t 0.10), top3 -0.22 (t -0.63).
- Costs: not deducted from the tables. Average quoted spread 2001-2009 0.17% industry, 0.53% country ETFs (above 1% for country ETFs 2001-03).
- Reading for us: going from 3 to 1 adds nothing in countries (same return, lower t). Abstract's "about 5% a year" rests on insignificant ETF results. Their ETF country result with 12/12 is zero or negative.

## S2. Jorda, Knoll, Kuvshinov, Schularick, Taylor (2017 WP), "The Rate of Return on Everything 1870-2015". EXCERPT (text search: sec. 6.3, Table 10, appendix equity source tables)
https://www.frbsf.org/wp-content/uploads/wp2017-25.pdf ; JST documentation R6 (desk store, raw/JST_documentationR6.pdf; searched by text, excerpt)
- Authors state equity returns compare END-OF-YEAR prices, unlike their yearly-average house prices. Table 10 (MSCI, 16 countries, 1970-2015): year-end vs yearly-average construction: mean 8.77 vs 7.58, SD 27.6 vs 22.0.
- BUT the source tables show exceptions or unclear cases: US 1870-2015 = Shiller data, whose stock prices are MONTHLY AVERAGES of daily closes (statement on the shillerdata.com page saved in the desk store; pre-1926 Cowles, from memory also averages of high and low). So US annual returns are not clean year-end. Denmark 1923-1999 uses a share price index compiled from League of Nations/UN/IMF series (such series are often period averages: FROM MEMORY, not verified). Other long sources (Italy 1913-54 Rosania, Japan, Norway 1915-2000 Klovland) do not say in the table whether prices are year-end or averages: NOT VERIFIED.
- So the yearly-average trap is mostly absent by design, but not proven country by country. A check that needs no strategy return: first-order autocorrelation of annual returns per country and decade (Working 1960: averaging induces about +0.25 in a random walk; FROM MEMORY), or compare with monthly sources where both exist.
- Coverage 16 countries in the paper (18 in the R6 data). Exchange closures are interpolated (flags eq_tr_interp): such years cannot be traded and should be dropped. Delisting/survival bias acknowledged in the paper for some early series (excerpt).

## S3. Giannikos, Ji (2007), "Industry Momentum at the End of the 20th Century", IJBE 6(1) 29-46. FULL
https://ijbe.fcu.edu.tw/past_issues/NO.6-1/pdf/vol_6-1-3.pdf
Rule: inside each country, rank Datastream level-4 industries (39 in all; US: 20 two-digit groups) on past 6 months, skip 1 month, hold 6 (overlapping), winners = top 20% (avg about 4 industries; 3 minimum in small markets), equal weight across industries, value weight inside, LOCAL currency, gross of costs. 1970(71)-2000; US 1963-2000.
- Winner minus loser, % a month: US 0.40 (t 2.78); UK 0.15 (0.72); Japan 0.30 (0.96); Europe avg 0.53 (4.10); developed ex US 0.54 (4.44); emerging 0.14 (0.40).
- LONG side, winners minus own market: US 0.30 (t 2.59); UK 0.28 (2.19); Japan 0.54 (3.29); Europe 0.45 (5.43); developed ex US 0.49 (6.44).
- WARNING (my arithmetic on their Table 3): losers also sit near or above the market in several places (Japan losers +0.28, emerging +0.79, developed ex US -0.04). An equal-weighted industry book beats a cap-weighted market without any ranking, so the fair long-only momentum effect is winners minus the equal-weighted industries, roughly HALF of winners minus losers: developed ex US about 0.27 a month (about 3% a year), UK about 0.08.
- No post-publication years, no volatility of the long side, no costs. Datastream industry indices: dead-firm handling not stated.

## S4. Asness, Moskowitz, Pedersen (2013), "Value and Momentum Everywhere", J. Finance 68(3). EXCERPT (Table I panel B and data section by text extraction)
https://w4.stern.nyu.edu/facdir/lpederse/papers/ValMomEverywhere.pdf
Rule: 18 developed country index futures (at least 8), sorted into thirds (up to 6 countries) on 12 months skipping 1, monthly; Jan 1978 - Jul 2011; returns in excess of cash, gross.
- Momentum P1 / P2 / P3: 2.3% / 5.8% / 11.0% a year; stdev 16.2 / 15.4 / 16.8%; P3 t 3.72; P3 alpha on MSCI World 4.4% (t 4.00); P3-P1 8.7% (t 4.14), stdev 11.9%.
- Long side over the middle third: 5.2% a year; over the average of the three: about 4.6% (my arithmetic). Long side volatility is the market's: momentum among countries is not paid for by extra volatility here.
- Cap-weight caveat does not arise (all equal-weight thirds compared with each other).

## S5. Geczy, Samonov, "Two Centuries of Value and Momentum 1800-2014", conference slides (Oct 2017). FULL (6 slides)
https://knowledge.wharton.upenn.edu/wp-content/uploads/2017-11-03-two-centuries-of-value-and-momentum-everywhere-2.pdf
- Country equities (GFD total local returns, 47 countries, average 13 live, 1800-2014), rank t-12 to t-2: top 15% a year, bottom 7%, top minus bottom 8.1%. US industries 1871-2014 (avg 38): top 16%, bottom 9%, difference 6.5%. Arithmetic/holding/t not stated on the slide; no market or middle figure; gross.
- Rolling 10-year long-short chart for country equities: positive in most decades, negative stretches before 1870, lower at the end of the sample than around 1980-2000 (read from chart, approximate).
- Alpha Architect summary page of the underlying paper refused access (403). SSRN version not opened.

## S6. MDPI Int. J. Financial Studies 14(12) 345 (2026), "Avoid the Winners? Momentum and Reversal Among Single-Market Equity ETFs". EXCERPT (first 200k of 295k characters, via summarising fetch; author names not captured)
https://www.mdpi.com/2227-7072/14/12/345
- 15 US-listed single-country ETFs (8 developed, 7 emerging), 2013-2025, top 5 equal weight, past week to year, quoted spread 3.84 bp (stress 25 bp).
- Winners' mean Sharpe 0.35 vs equal weight of the 15 0.40-0.41; no frequency significantly different. Annual: 0.33 vs 0.41, 8-factor alpha -2.8% a year (t -2.24). 2013-2019 pooled shortfall -0.14 (p 0.02); 2020-2025 nothing. Smallest detectable Sharpe gap about 0.25.
- Funds chosen as survivors, some picked with hindsight. This is the most recent post-publication read found: momentum among country ETFs did NOT work 2013-2025 (low power).

## S7. Zaremba, Umutlu, Maydybura (2020 J. Banking & Finance 121; WP on EFMA), "Where Have the Profits Gone? ..." EXCERPT (text extraction: abstract, data, sec. 3, Tables 3-5)
https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2020-Dublin/papers/EFMA%202020_stage-1301_question-Full%20Paper_id-125.pdf
Datastream country (64) and industry (19 sectors x countries, 793) indices, USD, 1976-2018, gross; "momentum" = composite of several momentum and trend variants, long-short top/bottom 20% (10% and 30% variants said not to change conclusions, for the decline). % a month (t):
| composite momentum | 1976-90 | 1991-2004 | 2005-2018 |
| countries, equal weight | 0.96 (3.29) | 0.77 (2.84) | 0.61 (2.42) |
| countries, cap weight | 0.69 (1.98) | 0.50 (1.56) | 0.02 (-0.27) |
| industries across countries, equal | 0.93 (3.39) | 0.85 (2.83) | 0.63 (3.11) |
| industries across countries, cap | 0.83 (2.51) | 0.74 (2.09) | 0.28 (1.02) |
- Decline 2005-18 against the rest: cap weight countries -0.58 (t -1.78), industries -0.51 (t -1.68). Strongest decline in large developed markets. So AFTER PUBLICATION: halved or gone when weighted by market size, two thirds left when small markets count as much as large ones.

## S8. Balvers, Wu (HKIMR WP 11/2002; related to J. Empirical Finance 2006). EXCERPT (abstract, forecast design, Tables 3-4 by text extraction)
https://www.aof.org.hk/uploads/publication/298/ub_full_0_2_37_wp200211_text.pdf
18 MSCI national markets, USD, forecast period Jan 1980 - Dec 1999, raw returns a year, gross. Pure momentum, watch J, hold K:
| J / K | best 1 | best 1 minus worst 1 | best 3 | best 3 minus worst 3 |
| 6 / 1 | 17.1% | -1.1% | 21.1% | 11.6% (t 2.29) |
| 6 / 12 | 14.8% | 5.0% (t 1.05) | 15.6% | 5.0% (t 1.54) |
| 12 / 1 | 18.4% | 9.5% (t 1.11) | 17.7% | 11.2% (t 2.11) |
| 12 / 12 | 13.1% | 2.0% (t 0.38) | 13.9% | 2.8% (t 0.76) |
- ONE-YEAR watch with ONE-YEAR hold: nothing provable among countries. Best 3 does as well as or better than best 1: no pay for concentration.

## S9. Bessembinder (2018 JFE), "Do Stocks Outperform Treasury Bills?" ABSTRACT / magazine summary only (ASU, 2018)
https://wpcarey.asu.edu/sites/default/files/2021-10/do-stocks-outperform-treasury-bills.pdf
US common stocks 1926-2016: 58% failed to beat T-bills over their life; about 4% of firms account for all net wealth creation. The median few-stock book lags the value-weighted market (positive skew). Not about momentum books.

## S10. van den Wall Bake (2023), bachelor thesis Erasmus, momentum in the S&P 500. EXCERPT; student work, weak
https://thesis.eur.nl/pub/67291/Final_Thesis_557604aw.pdf
2010-2021, 1 to 30 winners, long only. Sharpe ratio RISES with the number of positions, volatility falls (single stock 150% annualised as printed, implausible); author still favours 1-5 stocks on return. Short bull sample; data from Yahoo.

## Seen only as abstract or search summary (not to be relied on)
- Baltussen, Swinkels, van Vliet (2021 JFE), ABSTRACT (repub.eur.nl/pub/133359): 24 premiums 1800-2016; most persist out of sample, largely unrelated to market, downside and macro risk. Country momentum figures not read.
- Nijman, Swinkels, Verbeek (2004), SEARCH/abstract: in Europe industry explains momentum, country hardly. Body text did not extract.
- O'Neal (2000), as reported in S1 (secondhand): US sector funds 1989-99, winners minus losers 7.5% a year after loads; long-only no risk-adjusted gain.
- Verdad, "Concentrating on the Best" (mailchi.mp/verdadcap/...), text only, figures are images: US top 500, 1995-2022, value/quality/growth/size (NOT momentum): return peaks near 15-20 names, relative Sharpe best at 200-300.
- Piras, SSRN 3695892, SEARCH only (page refused): 10 sector-neutral momentum stocks Sharpe 0.59 vs MSCI USA 0.24; fewer better; depends on universe.
- Alpha Architect (sells concentrated factor funds), SEARCH only (pages refused): concentration raised gross momentum returns.

## Not opened
Moskowitz-Grinblatt 1999 itself (figures only via S1 and S3; FROM MEMORY: much of its industry profit is long side, and concentrated in 1-month horizon), Grundy-Martin 2001 (S3 reports: depends on the month between watching and holding), Chordia-Shivakumar, Novy-Marx, Asness-Liew-Stevens, Richards, Bhojraj-Swaminathan (figure 0.7% a month via S1), O'Neal, Liu-Zhang, Geczy-Samonov papers, Baltussen full text. Refused: aqr.com (not found), alphaarchitect (403), SSRN (403), core.ac.uk (403), run.unl.pt (bot check, not circumvented), Stern copy of the Geczy slides not needed.

## Table: source / rule / holdings / effect / t / period / costs / read
| source | rule | holdings | effect | t | period | costs | read |
|---|---|---|---|---|---|---|---|
| S1 US 10 ind, W-L | 6/6 | 1 / 3 | 0.43 / 0.27 %/m | 2.65 / 2.61 | 1926-2009 | gross | full |
| S1 US 30 ind, W-L | 12/12 | 3 | 0.37 %/m | 2.52 | 1926-2009 | gross | full |
| S1 sector ETFs, W-L | 6/6 | 3 | 0.27 %/m | 0.76 | 1998-2009 | gross | full |
| S1 16 countries, W-L | 6/6 | 1 / 3 | 0.73 / 0.74 %/m | 2.06 / 3.13 | 1970-2009 | gross | full |
| S1 16 countries, W-L | 12/12 | 3 | 0.34 %/m | 1.43 | 1970-2009 | gross | full |
| S1 country ETFs, W-L | 6/6 ; 12/12 | 3 | 0.47 ; -0.22 %/m | 1.37 ; -0.63 | 1996-2009 | gross | full |
| S3 industries in country, W - market | 6/1/6 | about 4 | dev. ex US 0.49 %/m (long) | 6.44 | 1971-2000 | gross | full |
| S3 same, W-L | 6/1/6 | about 4 | 0.54 ; US 0.40 %/m | 4.44 ; 2.78 | to 2000 | gross | full |
| S4 18 countries, top third | 12-2, monthly | up to 6 | 11.0%/y excess of cash; alpha 4.4%; about 4.6 over average | 3.72 ; alpha 4.00 | 1978-2011 | gross | excerpt |
| S5 about 13 countries, W-L | 12-2 | n/s | 8.1%/y | n/s | 1800-2014 | gross | full slides |
| S6 country ETFs, top 5 v equal weight | week to year | 5 of 15 | Sharpe 0.33-0.35 v 0.41 | alpha t -2.24 (annual) | 2013-2025 | spreads | excerpt |
| S7 country indices W-L, equal / cap | composite | 20% | 2005-18: 0.61 / 0.02 %/m | 2.42 / -0.27 | 2005-2018 | gross | excerpt |
| S7 industries across countries | composite | 20% | 2005-18: 0.63 / 0.28 %/m | 3.11 / 1.02 | 2005-2018 | gross | excerpt |
| S8 18 countries, best 3 - worst 3 | 12/12 | 3 | 2.8%/y | 0.76 | 1980-99 | gross | excerpt |

## Against
1. Concentration among countries earns nothing extra: 3 vs 1 gives the same return with a smaller error (S1: 0.74 v 0.73; S8). US 10 industries give more with 1 than 3 (0.43 v 0.27) at the same t: a stronger dose, not a better bet.
2. No source read shows the extra return of few holdings to be payment for a named risk. Country winners have ordinary volatility (S4: 16.8 v 16.2%); premiums are reported unrelated to market, downside, macro risk (Baltussen, abstract). So: not a nameable risk premium; a narrow book only adds uncompensated noise around whatever the signal earns. For single stocks skewness makes the typical narrow book lag (S9).
3. Decay after publication: cap-weighted country momentum about zero 2005-18 (S7); country ETFs did not work 2013-2025 (S6); sector ETFs never significant (S1).
4. A long side "beats the market" partly by equal weighting, not by ranking (S3 losers also beat it; S6 says the same). Benchmark must be the equal weight of the same universe, and beside it the cap-weighted index.
5. One year watching + one year holding is the weakest cell (S1 Table 4 and 6, S8). Monthly momentum at month 7-12 of the hold fades; long-run reversal follows.
6. Industry books inside small countries hold few stocks: a "best 3 industries" there is partly a few single stocks (FROM MEMORY / reasoning).
7. Survivors: chosen country funds and countries with unbroken history (S6 says so; JST has closures interpolated).

## Ideas and what to expect (judgement of scout1, before costs, long side over the equal weight of the same universe)
(a) Best 3-5 of about 40 country markets, monthly, JKP since the 1980s. Exact rule: rank 12-2, equal weight, monthly. Who pays: slow money moving between countries, benchmark-bound allocators (FROM MEMORY, not tested). Data: month-end values known at month end; trade at next close; JKP countries enter as data begin; watch currency (USD) and excess-of-cash convention. Frequency: monthly, turnover high. History about 4-5% a year (S4); today believe 0 to 3, central about 2; less against cap-weighted and after fund costs. Strongest objection: the published decline is exactly where one can trade (large markets, cap weight), and the 2013-2025 ETF read is negative. Power: if tracking error against equal weight is 8-10% a year (assumption), 40 years detect about 2.5-3.2% at t = 2; the recent 20 years only about 4%.
(b) Last year's best 3 of 16 countries, held one year, JST 1871-2020. Expect 0 to 2% a year. Data: annual total returns, mostly year-end (S2) but US is built from monthly-average prices and some series unverified; drop interpolated closure years; a return is known only after year end, so entry at the January close is an idealisation (and capital controls and war years were not investable). Objection: the two monthly-data studies find nothing at 12/12 (S8 t 0.76; S1 t 1.43). Value of the test: 150 years is new, one trade a year, cheap. Pre-1970 evidence at one-year hold: NONE FOUND.
(c) Best 3 industries inside each of about 20 foreign countries, 6/1/6, then averaged over countries (that is a book of 60 lines, not 3). History about 3% a year long side over equal weight (S3, 1971-2000, my halving); after 2000 believe 1 to 2, more in small markets. Data: JKP industry files by country (not in store; request) or Datastream (not free). Objection: no post-2000 within-country evidence read; S7 (across countries) shows cap-weighted industries at 0.28, t 1.02; trading 20 countries' industries is not feasible in a private account for most of them (few industry funds) (FROM MEMORY).
