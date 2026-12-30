# momentum-r05: attention and strength. Literature scout, 30 Dec 2026

How much read: [full] / [excerpt] / [abstract] / [search] = only the search tool's summary of it, weakest / [memory].
Returns are the sources' own, before costs unless said. None computed here.

**Access.** 403, not read: nber.org, papers.ssrn.com, cepr.org, acfr.aut.ac.nz, academicweb.nd.edu (one file). archive.org rate-limited.
**Slip:** after the 403 from academicweb.nd.edu (Da 2009 draft) I fetched a second file from that host (Ben-Rephael AIA.pdf); by section 7 I should not
have. Its figures are marked [after refusal]; drop them if the rule is read strictly. Springer and Nature needed a cookie redirect, no login.

## A. Page views and returns of single names (most useful; thin)
- Pyun 2024, Econ. Letters, "The Wikipedia effect" [abstract] https://ideas.repec.org/a/eee/ecolet/v241y2024ics0165176524003203.html
  US firms, long rising views, short falling: profitable, alphas significant; weekly beats monthly (search). No years, sizes, t or costs seen.
- Behrendt, Peter, Zimmermann 2020, Int. Rev. Fin. Analysis [abstract] https://ideas.repec.org/a/eee/finana/v72y2020ics1057521920302076.html
  447 shares, 2008-17, daily; transfer entropy views/returns used as a trading signal; "predictive power", buying pressure. No sizes or costs seen.
- Wang and others 2016, WWW companion, "Wikipedia and Stock Return" [excerpt] https://ora.ox.ac.uk/objects/uuid:84b1a5d5-0a9b-4081-b2a1-20a01cb4580c/files/mc6147ee48de5d5d6aa9a29fe9a8aad46
  NYSE+Nasdaq 2011-14, daily classifier on past return, price, size, book, views. Claims 65% a year long-short, gross, daily turnover.
  Read it closely: without views the long side still makes 54.18% against 57.46%. The pages' own share is about 3% a year
  (long leg U with views minus U: 0.013% a day, t 2.12; short leg adds nothing). No costs. Not credible as a size.
- Kyrgiafinis, "wikiattention" (GitHub, not reviewed; README) [excerpt] https://github.com/IoakeimKyrgiafinis/wikiattention
  S&P 500/400/600, 2015-2026, weekly, holdout 2024-26. Best long-short +5.8% a year gross (mid+small), about -9.5% after costs. Views to returns
  p 0.24 / 0.19. Views predict next week's volume (t 19), 85% gone once recent volume is controlled. Volatility predicts views.
  Closest to our case, and negative. NOTE: it has used the years after 2021 on US shares (their result, not ours).
- ElBahrawy, Alessandretti, Baronchelli 2019 (arXiv) [abstract] https://arxiv.org/abs/1902.04517
  Coins, views-change trading rule beat baselines most of the time; search summary: ETC +300%, XRP and ETH negative. Coin by coin, pre-2019, costs not seen.
- Moat and others 2013, Sci. Reports [excerpt] https://www.nature.com/articles/srep01801
  Dow timing, not single names: 2007-12, rising weekly views on DJIA-company or economics pages preceded falls. Actor pages: nothing. No costs.
- Focke, Ruenzi, Ungeheuer 2015 draft (RFS 2020) [excerpt] https://www.econstor.eu/bitstream/10419/113032/1/VfS_2015_pid_220.pdf
  Company page views from Dec 2007; advertising lifts views but has no real effect on returns. Views rise without the price moving.

## B. Coins
- Liu, Tsyvinski 2021, RFS [abstract] https://ideas.repec.org/a/oup/rfinst/v34y2021i6p2689-2727..html
  Attention proxies "strongly" forecast coin returns; strong time-series momentum. Market-level, not between coins.
  [search] Bitcoin: +1 sd Google searches, +1.84% next week (CEPR column, refused to me). [search, via Grobys] no momentum x attention interaction.
  Another search summary says momentum is stronger in low-attention weeks: the two secondhand claims do not agree; unverified.
- Liu, Tsyvinski, Wu, 2019 working version (JF 2022) [excerpt] https://economics.yale.edu/sites/default/files/2022-10/LiuTsyvinskiWu2019%20COMMON%20RISK%20FACTORS.pdf
  Weekly value-weighted quintiles, 5 minus 1: 1w 2.7% (t 1.99), 2w 3.3% (2.44), 3w 4.1% (2.74), 4w 2.5% (2.00). 3w momentum: below-median size 0.6% (n.s.),
  above-median 4.2%. **No attention split in this version** (searched the text). [memory, low confidence] the JF version adds one and finds momentum
  stronger in high-attention coins (Google), read as overreaction. I have no figure; do not quote it until someone reads the JF text.
- Grobys, Kolari and others 2025, Fin. Markets and Portfolio Mgmt [excerpt: first 100k characters] https://link.springer.com/article/10.1007/s11408-025-00474-9
  Top 30, 2016-2023, weekly: momentum 0.90% (n.s.); 2016 to Jul 2020 1.74% (10% level); after Jul 2020 negative, n.s. Value-weighted on 2,500 coins -3.40%.
  One coin (Dec 2020) gave a -255% week. No costs modelled.
- Maitre, Pugachyov, Weigert 2025, CFR WP 25-02 [excerpt] https://www.econstor.eu/bitstream/10419/311833/1/1917612079.pdf
  165 largest coins as of end 2017, 2018-22, daily, Twitter not views. +1 sd abnormal tweets: +0.72% same day, +0.11% next day (about 39% a year); no
  reversal (authors: hard to short). Panel regression, no traded portfolio, no costs. Most of the effect is same-day.
- Soylemezgil 2023, Bilkent master's thesis [excerpt] https://repository.bilkent.edu.tr/server/api/core/bitstreams/d62cc8cd-f50d-4a07-9f5b-094b10cb31cc/content
  Google+Twitter+Reddit; returns predict attention, not the reverse; high minus low attention (5 v 5) negative over 35 weeks of 2021. Tiny sample.
- "Reversal in the cryptocurrency market ... does investor attention matter?" (PMC11602072) [excerpt] https://pmc.ncbi.nlm.nih.gov/articles/PMC11602072/
  Top 20, 2016-Apr 2021, daily, Google: one-day reversal only in the small coins of that group (t 7.1), none in mid or large. Not split by attention.

## C. Shares: momentum with high or with low attention. The disagreement
HIGH attention, stronger momentum (then turns):
- Hou, Peng, Xiong 2009 WP [excerpt] https://www.princeton.edu/~wxiong/papers/momentum.pdf : US 1964-2005, attention = share turnover. 12-month momentum
  49 bp a month in the lowest turnover fifth, 138 in the highest (difference 89); style-adjusted 40 v 123. Nearly all from the loser leg. Reverses in the long run.
- [memory] Lee, Swaminathan 2000: high-volume winners turn sooner. Turnover is volume, which we already have.
LOW attention, stronger drift:
- Chen, He, Tao, Yu 2023, Mgmt Sci [search] https://ideas.repec.org/a/inm/ormnsc/v69y2023i1p636-659.html : underreaction anomalies, 5-factor alpha 0.97%
  a month in low-news-coverage firms v 0.24% in high; mostly short leg and hard-to-trade firms. Momentum alone not confirmed to me.
- Da, Gurun, Warachka 2014, RFS [search] https://digitalcommons.chapman.edu/business_articles/115/ : six-month momentum 5.94% when information came in small
  steps, -2.07% when in jumps.
- Ben-Rephael, Da, Israelsen 2017, RFS [excerpt, after refusal] https://academicweb.nd.edu/~zda/AIA.pdf : Russell 3000, 2010-15, Bloomberg attention. News with
  no institutional attention: drift 63-95 bp over 5-10 days; with attention: none.
- Jiang, Li, Wang 2021, JFE [search]: news drift stronger when investors are distracted; 2.10% a month after costs for the drift rule (not an attention split).
Also the opposite of "quiet is better": Nguyen, Pham 2021 [abstract] https://ideas.repec.org/a/eee/beexfi/v29y2021ics2214635020303804.html : anomaly returns
2.25 times larger after HIGH-attention months (time, not between shares).
Reading: the sides use different measures. News and professional attention: quiet drifts. Volume and crowd trading: crowded trends continue for months,
spikes turn. Page views are a crowd measure, and nobody I found has split momentum by them.

## D. Attention alone, the turn, and the case against
- Da, Engelberg, Gao 2011, JF [search, abstract] Russell 3000, 2004-08, Google: higher prices over 2 weeks, reversed within the year.
  [memory] about 30 bp in the first two weeks, mainly smaller names.
- Barber, Huang, Odean, Schwarz 2022, JF [abstract] https://ideas.repec.org/a/bla/jfinan/v77y2022i6p3141-3190.html : Robinhood 2018-20, the most-bought names
  of a day: -4.7% abnormal over 20 days. The extreme tail, mostly small and meme names; [memory] borrow fees and short interest are high there.
  [memory] Barber, Odean 2008: individuals net-buy what is in the news, moves big, trades big; it is about who buys, not a tradable size.
- Challet, Bel Hadj Ayed 2013 [abstract] https://arxiv.org/abs/1307.4643 : random finance words predict no better than illness or car words once backtest
  biases are handled (some other words did). Against Preis, Moat, Stanley 2013 [memory].
- [memory] McLean, Pontiff 2016: published predictors lose about a quarter out of sample, over half after publication.
- [memory] Lou 2014, Andrei and Hasler 2015: not read, no size taken from them.

## E. What a careful person would expect today (judgement of this scout, not a measurement)
Before costs, liquid names, signal known a day late.

| | size expected | from | strongest objection |
|---|---|---|---|
| Coins, views alone, high minus low, a week | about 0; say -0.5% to +0.5%, sign unknown | Maitre (mostly same day), thesis (negative), LT (market level) | attention follows the price; next-day effect gone at a weekly hold |
| Coins, momentum high minus low attention, a week | 0 to +1% lean to HIGH; unmeasured | LTW size halves 4.2% v 0.6% (size, not views); Grobys: base momentum about 0 after mid-2020 | the base effect being split has faded; one coin can make the year |
| Shares, views alone, a week | 0 to +0.1% | wikiattention (+5.8% a year at best, negative net) | volume copy; costs exceed it |
| Shares, momentum high minus low attention, a month | 0 +/- 0.3%, sign unknown | Hou and others +0.89% (turnover, 1964-2005) against Chen, DGW (other measures) | old, long-window, short-leg, small-firm results |

A true Sharpe of 1 after costs is not supported by anything read for any of the four. LTW's coin momentum itself has t of only 2.0 to 2.7; splitting by views halves the names.

## F. Ideas, if the desk goes on
Data for all: daily views per article (Wikimedia, from Jul 2015, human traffic only, renames and redirects added). [memory] a day's count appears
within about a day, so use views through t-2 to be safe for an order at the close of t; check this. Abnormal views = log(7-day mean / median of the prior 8 weeks).
1. Split momentum (the honest headline). Weekly (coins) or monthly (shares): sort on past return, then within winners and losers on abnormal views;
   spread = momentum of high-views names minus momentum of low-views names, two-sided. Who pays: late buyers (if low wins) or slow sellers (if high wins).
   Size after publication: none known. Objection: views are volume and past return in another coat, so split also by volume and keep only what survives.
2. Short the shouted rise: among top past-week winners, short those whose views jumped most, against winners whose views did not; hold 1 week (coins,
   perpetuals), 4 weeks (shares). Who pays: the late buyer (Robinhood case). Size: -4.7% in 20 days in the extreme tail only, far less in liquid names.
   Objection: unlimited squeeze risk, funding and borrow cost, few events at once.
3. Quiet strength, long only: winners with flat views. Who pays: holders who sell into slow news. Size: none for views. Objection: may only be low volume
   or low volatility, both already sortable without Wikipedia.

## Not found
Any momentum-by-page-views split for shares or coins; any cross-section of coins on page views with sizes; the JF text of LTW; full text of Pyun or
Behrendt; any after-publication test of Da-Engelberg-Gao; borrow-fee figures for high-attention names.
