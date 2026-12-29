# masters-r03, scout B: new ground, searched by mechanism (29 December 2026)

Status: finished. No returns computed. **Answer: nothing found with a 2024-2026 record, after all costs, of 10% a year or 50 bp a trade that a private investor can carry out.** Three leads are worked out below; all three fail at least one part of the bar.

## Verdicts
| Mechanism | Verdict |
|---|---|
| 1 Companies selling their own shares | Large drift after deals, sample 2008-2021, gross. Short side eaten by borrow (inference). Use as an avoid filter. |
| 2 Lottery and attention buyers | Products lose against their promise; the simple other side needs borrow and a hedge. No net figure at the bar. |
| 3 Price-blind holders | Only Russell has enough cases; no evidence after 2024, older figure is gross. Fund closures, rule changes: nothing found. |
| 4 Competitions and live records | Nothing found that survives costs. |

## 1. Small companies selling their own shares (registered direct and overnight offerings)
**Evidence**
- Huang, Qian, 2024 (25 August), Registered Direct Offerings and Confidentially Marketed Public Offerings, https://www.kennesaw.edu/coles/research/docs/fall-2024/fall-24-04.pdf, excerpt (abstract, event-return text, tables 7 and 8). US, 2,589 deals 2008-2021 (1,170 RDO, 1,419 CMPO), PlacementTracker data. All before costs and borrow fees.
  - Announcement-day mean -8.0% (not catchable).
  - Market-adjusted buy-and-hold from the day after the deal: -14.3% at 252 days, -29.1% at 504, -36.5% at 757. Year one: RDO -16.4%, CMPO -12.6%; with warrants (733) -20.0%, without (1,856) -12.1%.
  - Calendar-time market-model alpha about -1.1% a month (t -2.4 to -2.8), three-factor about -0.8%.
  - Without issuers below USD 75m the three-year figures are still -34% (RDO) and -28% (CMPO).
  - Offerings bought by hedge funds only -57% over three years, by strategic buyers -12%.
- Huang, Qian, SSRN 7214258 (PIPEs, warrants and marketing), https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7214258, excerpt: warrants go with worse later returns.
- Billett, Floros, Garfinkel, 2019, At-the-Market Offerings, JFQA 54(3), https://www.biz.uiowa.edu/faculty/jgarfinkel/pubs/ATM.pdf, excerpt. ATMs were 63% of the SEO count in 2016. No long-run return result seen in the parts read, so **ATM programmes: nothing found on returns**.
- The response to share mispricing by issuing firms and short sellers, JFQA 2022, https://cambridge.org/core/services/aop-cambridge-core/content/view/85A431EBC8BC316D2C5829DDDDBB56F6/S0022109022000102a.pdf/response_to_share_mispricing_by_issuing_firms_and_short_sellers.pdf, excerpt, US 2006-2019: underperformance after offerings is small and insignificant for stocks that are **not** hard to borrow. This is the case against shorting.
- Muravyev, Pearson, Pollet, Anomalies and Their Short-Sale Costs (JF 2025 per search result), https://conference.nber.org/conf_papers/f184100/f184100.pdf, excerpt: 162 anomalies, 0.15% a month before borrow fees, -0.02% after. Not specific to issuers.
- Reverse splits: Kim, Klein, Rosenfeld, 2008, https://www.seoyoungkim.com/papers/kim_klein_rosenfeld_reversesplits.pdf, excerpt: three years of negative abnormal returns, short selling severely limited. Old. Blau and others, 2023, https://ideas.repec.org/a/eee/finmar/v65y2023ics1386418123000307.html, excerpt: short sellers not better informed there. No study of reverse split followed by offering found.

**Rule (avoid):** a company with a registered direct or overnight offering in the last 12 months (worse if warrants are attached) is not bought, or is sold the next day. **Short form:** short at the close of the day after the deal, hold months, market hedge.
**Who pays:** buyers of the stock in the market; the company sells because it needs cash (only 17% of issuers profitable) and placement buyers, mostly hedge funds, sell on.
**Data:** deal date, known at the filing. We lack 424B filings and 8-K text; item 1.01 with 8.01 is a noisy proxy (inference), 3.02 marks private sales only. XBRL share counts show the growth a quarter late.
**Cases:** about 185 a year on average (2,589 over 14 years), more in 2020-21.
**Size after publication and costs:** none. The sample ends 2021 (returns to 2022); no later replication found.
**What avoiding adds (my arithmetic, not a measurement):** if a share s of a small-company book had such a deal within a year, the gain is about s x 14 points a year; at s = 10% about 1.4 points. s must be counted first.
**Strongest objection:** the effect sits in hard-to-borrow names, where the fee can exceed it; RDO issuers are tiny (mean cap near USD 350m, median price USD 4.37 for the whole sample), much of it below our Russell 2000 universe.
**Desk:** no earlier entry. Related and failed: the avoid lists (`NC10`, `ev18`, `ev54`, `NC09 C`), which hardly touched the books. Count the overlap before testing.

## 2. Lottery and attention buyers
**Single-stock leveraged funds**
- Bessembinder, Rebalancing, Frictional Costs, and Returns to Levered Single-stock ETFs, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7383378, excerpt: 235 funds listed since April 2024 fall short of their promised multiple by 1.47% a month (0.42 rebalancing, 1.04 frictions). Another version says 0.79%, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5369417, excerpt.
- Murray, Sammon, 2026 (31 October), The Costs and Benefits of Leveraged ETFs, https://arxiv.org/html/2611.01392v1, excerpt: funding spread inside these funds 6.8% to 9.8% a year; launched on volatile recent winners. **Against the idea that buyers lose:** 71 long single-stock funds earned investors USD 13.1bn against 11.7bn had the same money been in the shares.

**Rule:** short the 2x fund, hold twice its notional in the share, rebalance weekly. **Who pays:** buyers paying frictions for leverage without a margin account. **Data:** prices of fund and share (daily bars); borrow fee (we have none). **Cases:** a few hundred funds, not independent. **Size after costs:** none found; 1 to 1.5% a month of fund notional is measured against the promise, before borrow. The hedge needs two units of shares for one short, so it needs leverage or yields well under 10% on paid-in capital (inference). Shorting long and inverse funds together is knowledge base `idea_w2_12` (rejected, never tested). **Strongest objection:** borrow fee and recall.

**Thematic funds after launch:** Ben-David, Franzoni, Kim, Moussawi, 2023, Competition for Attention in the ETF Space, RFS; summary https://aeaweb.org/conference/2021/preliminary/paper/kntQsKDS, excerpt: about -3.1% a year risk-adjusted, 1993-2019. No later cohort test found. Too small for a short.
**Option-income funds (YieldMax):** trade-press counts only (https://www.etf.com/sections/features/yieldmaxs-income-illusion, excerpt): most lag their shares. No study with borrow cost.
**Social-media names:** Chacon, Morillon, Wang, 2023, excerpt via https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10111308/ (result of the search, page not opened): mixed, no robust long-short. James and others, https://russelljame.com/wsb_4_14_23.pdf, excerpt: predictability of WallStreetBets research gone after January 2021.
**Zero-day options:** not searched in depth; we have no option prices.

## 3. Holders with a price-blind mandate
**Russell 2000 additions** (the only case found with well over 100 cases and a known date)
- Greenwood, Sammon, The Disappearing Index Effect, JF 80(2), 2025, https://www.hbs.edu/ris/Publication%20Files/23-025_563e45c6-df92-4d9c-ae05-608d4d0acab1.pdf, excerpt only (the PDF text could not be extracted): Russell 2000 additions, abnormal return over days -20 to -1: 1.54% in the 1990s, 2.35% in the 2010s (change not significant; another version 2.15% and 2.47%). S&P 500 addition effect meanwhile 7.4% to 0.3%.
- Counter: FTSE Russell, https://www.ftserussell.com/research/russell-2000-reconstitution-effects-revisited, excerpt: the drag on the whole index after reconstitution was about -3% in 2000-02 and about -0.05% in 2003-15.
- From December 2026 the reconstitution is twice a year (LSEG, https://www.lseg.com/en/ftse-russell/russell-reconstitution, excerpt); June 2026 had 244 additions, December about 121 (trade sites, excerpt).

**Rule:** buy the names on the preliminary addition list the day after it appears, sell at the close before the effective day, hedge with IWM. **Who pays:** index funds that must buy at the effective close. **Data:** preliminary list and its date (public; not in the store; our membership history gives the final additions, which differ a little and would look ahead). **Cases:** about 200 a time, but only about 12 event dates since 2016, so the independent sample is small. **Size after costs, after 2024:** unknown; 2.35% gross is the 2010s. **Strongest objection:** the window is defined with hindsight and additions are recent winners, so part of it may be momentum; all cases share one date. **Desk:** `idea_w4_06` rejected from literature, never tested.
**Fund closures:** nothing found on price pressure in small stocks. Capping, free-float, share-class, tax rules: not searched one by one; nothing turned up.

## 4. Competitions and live records
- Makridakis and others, M6, live 2022-23, 100 assets, https://arxiv.org/abs/2310.13357, abstract: beating the market consistently very hard; per search excerpt one team beat the equal-weight benchmark in all four quarters.
- JPX/Kaggle 2022: no private-leaderboard record with costs found. Numerai: only press figures of its own fund (not a rule). CrunchDAO, Quantiacs: nothing found.
- Practitioners with code, costs and later results on small stocks or coins: **none found**.
- Coins: CTREND (Fieberg and others, JFQA) is already in the desk's list as `LT17`; no post-publication figures found.
- Anomalies net of costs after publication: Chen, Velikov, JFQA, https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/zeroing-in-on-the-expected-returns-of-anomalies/945133D5A3ECEEAF466AEE91551FD225, excerpt: about 4 bp a month for the average one.

## Access table
| Site | robots.txt | Terms | Decision |
|---|---|---|---|
| kennesaw.edu | allows the folder | no term on programs found by search | one paper read |
| biz.uiowa.edu | bars only /wp-admin/ | none found by search | one paper read |
| arxiv.org | allows /abs, /html, delay 15s | lead lists it as open | three pages, 15s apart |
| marcosammon.com | 404 (none) | none seen (not searched) | one PDF fetched, text not readable; nothing used from it |
| financialfilings.com | allows | restricts passing its data to AI services | not opened beyond the terms page |
| alphanume.com | allows | terms page 404 | not opened |
| alphaarchitect.com | 403 bot check | not read | **closed for the whole site** |
| eprints.lancs.ac.uk | timed out | not read | not opened |
| efmaefm.org, wpcarey.asu.edu, faculty.haas.berkeley.edu | robots requested only | not read | not opened |
| SSRN, cambridge.org, sciencedirect, nber, substack | not requested | | search excerpts only |

Search excerpts above from sites on the closed list (pmc) were seen in search results only. No page carried instructions to the reader that I noticed.
